import asyncio
import json
import time
from types import SimpleNamespace
from unittest.mock import patch

import jwt
from asgiref.sync import async_to_sync
from asgiref.testing import ApplicationCommunicator
from cryptography.hazmat.primitives.asymmetric import rsa
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TransactionTestCase, override_settings
from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.asgi import application
from pipecat.frames.frames import TTSAudioRawFrame, TTSStoppedFrame
from pipecat.frames.protobufs.frames_pb2 import Frame
from pipecat.services.openai.stt import OpenAISTTService
from pipecat.services.openai.tts import OpenAIRealtimeTTSService
from users.models import UserProfile

from .interview import Answers, Interview, Program, QUESTIONS, Turn, save_program
from .models import Plan
from .voice import active_calls, verify_session


ORIGIN = "http://localhost:5173"
ISSUER = "https://test.clerk.accounts.dev"
ALL = dict(
    age=31, weight=72.5, height=171, injuries="nenhuma", fitness_goal="ganhar força",
    workout_days=1, fitness_level="iniciante", dietary_restrictions="sem leite",
)
PROGRAM = Program(
    name="Força para começar",
    exercises=[{"day": "Terça-feira", "routines": [
        {"name": "Remada", "description": "Duas séries de oito repetições."},
    ]}],
    meals=[{"name": "Almoço", "foods": ["Arroz", "Feijão"]}],
)


def turn(intent, **answers):
    data = dict.fromkeys(QUESTIONS)
    data.update(answers)
    return Turn(intent=intent, answers=Answers(**data))


class InterviewTests(SimpleTestCase):
    def test_invitation_missing_fields_and_corrections(self):
        interview = Interview("Ana")
        self.assertIn("Olá, Ana!", interview.question)
        interview.advance(turn("responder", age=32))
        self.assertEqual(interview.answers, {})
        interview.advance(turn("iniciar", age=31, height=171))
        self.assertEqual(interview.question, QUESTIONS["weight"])
        interview.advance(turn("confirmar", weight=72.5))
        self.assertEqual(interview.question, QUESTIONS["injuries"])
        interview.advance(turn("responder", **ALL))
        self.assertIn("72,5", interview.question)
        self.assertEqual(interview.stage, "revisão")
        interview.advance(turn("corrigir"))
        interview.advance(turn("confirmar"))
        self.assertEqual(interview.stage, "correção")
        interview.advance(turn("confirmar", weight=73))
        self.assertEqual(interview.stage, "revisão")
        self.assertIn("73 quilos", interview.question)
        interview.advance(turn("confirmar"))
        self.assertEqual(interview.stage, "gerando")

    async def test_cancel_never_saves(self):
        interview = Interview("")
        interview.advance(turn("iniciar", **ALL))
        interview.advance(turn("encerrar"))
        interview.advance(turn("confirmar"))
        self.assertEqual(interview.stage, "encerrada")
        with self.assertRaises(ValueError):
            await interview.generate(None, None)

    def test_invalid_answers(self):
        for invalid in ({"age": -1}, {"height": 1.7}, {"workout_days": 8}, {"injuries": " "}):
            with self.subTest(invalid), self.assertRaises(ValidationError):
                turn("responder", **invalid)


@override_settings(CLERK_ISSUER=ISSUER, VOICE_ORIGINS=[ORIGIN])
class SessionTests(SimpleTestCase):
    @patch("plans.voice.signing_keys")
    def test_signature_expiration_and_origin(self, keys):
        private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        keys.return_value.get_signing_key_from_jwt.return_value.key = private.public_key()
        now = int(time.time())
        claims = dict(
            iss=ISSUER, azp=ORIGIN, sub="user_1", sid="session_1",
            exp=now + 60, iat=now, nbf=now,
        )

        def signed(**edits):
            return jwt.encode(claims | edits, private, algorithm="RS256")

        self.assertEqual(verify_session(signed(), ORIGIN), "user_1")
        for token in (None, "invalid", signed(exp=now - 60), signed(iss="https://other.test"),
                      signed(sts="pending"), signed(azp="https://other.test")):
            with self.assertRaises(HTTPException):
                verify_session(token, ORIGIN)
        with self.assertRaises(HTTPException):
            verify_session(signed(), "https://other.test")

    async def test_websocket_rejects_invalid_origin_or_missing_session(self):
        for origin in ("https://other.test", ORIGIN):
            connection = socket(origin)
            await connection.send_input({"type": "websocket.connect"})
            self.assertEqual((await connection.receive_output())["type"], "websocket.close")
            await connection.wait()


def socket(origin):
    return ApplicationCommunicator(application, {
        "type": "websocket", "path": "/api/voice/call", "scheme": "ws",
        "query_string": b"", "headers": [(b"origin", origin.encode())],
    })


async def synthesize(service, text, context_id):
    yield TTSAudioRawFrame(b"\x00\x20" * 2400, 24000, 1, context_id=context_id)
    yield TTSStoppedFrame(context_id=context_id)


async def send_speech(connection):
    # PCM mono de 16 kHz, seguido de uma pausa para a detecção do fim da fala.
    tone = (b"\x00\x20" * 16 + b"\x00\xe0" * 16) * 16
    for sample in [tone] * 10 + [bytes(1024)] * 34:
        frame = Frame()
        frame.audio.audio = sample
        frame.audio.sample_rate = 16000
        frame.audio.num_channels = 1
        await asyncio.sleep(0)
        await connection.send_input({"type": "websocket.receive", "bytes": frame.SerializeToString()})


@override_settings(OPENAI_API_KEY="test-key", VOICE_ORIGINS=[ORIGIN])
class CallTests(TransactionTestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(username="user_1")
        self.profile = UserProfile.objects.create(user=user, clerk_id="user_1", name="Ana")

    @patch("plans.voice.verify_session", return_value="user_1")
    def test_profile_only_returns_own_plan(self, _verify):
        client = TestClient(application)
        other = get_user_model().objects.create_user(username="user_2")
        profile = UserProfile.objects.create(user=other, clerk_id="user_2", name="João")
        Plan.objects.create(user=profile, name="Privado")
        self.assertIsNone(client.get("/api/voice/plan").json())
        self.assertEqual(client.get("/api/voice/status").status_code, 200)
        pk = async_to_sync(save_program)(self.profile, PROGRAM, 1)
        response = client.get("/api/voice/plan")
        self.assertEqual(response.json()["id"], pk)
        self.assertEqual(response.json()["diet_plan"]["meals"][0]["name"], "Almoço")
        self.assertIn("no-store", response.headers["Cache-Control"])
        with override_settings(OPENAI_API_KEY=""):
            self.assertEqual(client.get("/api/voice/status").status_code, 503)

    async def test_wrong_number_of_days_not_saved(self):
        with self.assertRaises(ValueError):
            await save_program(self.profile, PROGRAM, 2)
        self.assertFalse(await Plan.objects.aexists())

    async def test_voice_call(self):
        """WebSocket, pipeline Pipecat e banco reais, sem enviar áudio à OpenAI."""
        connection = socket(ORIGIN)
        responses = [turn("iniciar"), turn("responder", **ALL), turn("confirmar"), PROGRAM]
        utterances = ["Sim", "Meus dados", "Pode salvar"]
        with (
            patch("plans.voice.verify_session", return_value="user_1"),
            patch("plans.coach.SileroVADAnalyzer.voice_confidence", lambda _, buf: float(any(buf))),
            patch.object(OpenAISTTService, "_transcribe",
                         side_effect=[SimpleNamespace(text=s) for s in utterances]),
            patch.object(OpenAIRealtimeTTSService, "_connect"),
            patch.object(OpenAIRealtimeTTSService, "run_tts", synthesize),
            patch("openai.resources.responses.AsyncResponses.parse",
                  side_effect=[SimpleNamespace(output_parsed=r) for r in responses]),
        ):
            await connection.send_input({"type": "websocket.connect"})
            self.assertEqual((await connection.receive_output())["type"], "websocket.accept")
            ready = Frame()
            ready.message.data = json.dumps({
                "label": "rtvi-ai", "type": "client-ready", "id": "1", "data": {"version": "2.5.0"},
            })
            await connection.send_input({"type": "websocket.receive", "bytes": ready.SerializeToString()})
            events, stages, heard = [], [], []
            audio = False
            try:
                while True:
                    output = await connection.receive_output(timeout=8)
                    self.assertEqual(output["type"], "websocket.send", (events, stages))
                    frame = Frame.FromString(output["bytes"])
                    if frame.HasField("audio"):
                        audio = True
                        continue
                    event = json.loads(frame.message.data)
                    events.append(event["type"])
                    self.assertNotEqual(event["type"], "error", event)
                    if event["type"] == "server-message":
                        data = event["data"]
                        if data["type"] == "user":
                            heard.append(data["text"])
                        else:
                            stages.append(data["stage"])
                    if event["type"] == "bot-stopped-speaking":
                        if len(stages) <= 3:
                            await send_speech(connection)
                        elif stages[-1] == "encerrada":
                            break
            finally:
                if not connection.future.done():
                    await connection.send_input({"type": "websocket.disconnect", "code": 1000})
                    await connection.wait(timeout=5)

        self.assertIn("bot-ready", events)
        self.assertIn("vad-user-started-speaking", events)
        self.assertTrue(audio)
        self.assertEqual(events.count("bot-stopped-speaking"), 5)
        self.assertEqual(heard, utterances)
        self.assertEqual(stages, ["convite", "perguntas", "revisão", "gerando", "encerrada"])
        self.assertNotIn(self.profile.pk, active_calls)
        plan = await Plan.objects.aget()
        self.assertEqual(plan.pk, data["planId"])
        self.assertEqual(plan.user_id, self.profile.pk)
        self.assertEqual(plan.workout_plan["schedule"], ["Terça-feira"])
        self.assertEqual(plan.diet_plan["meals"][0]["name"], "Almoço")
