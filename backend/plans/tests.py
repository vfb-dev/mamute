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
from google.genai import types
from google.genai.models import AsyncModels
from pydantic import ValidationError

from backend.asgi import application
from pipecat.frames.frames import TTSAudioRawFrame, TTSStoppedFrame
from pipecat.frames.protobufs.frames_pb2 import Frame
from pipecat.services.openai.stt import OpenAISTTService
from pipecat.services.openai.tts import OpenAIRealtimeTTSService
from users.models import UserProfile

from .interview import Answers, Interview, Program, QUESTIONS, Turn, save_program
from .models import Plan
from .providers import GeminiInterviewSTT, gemini_response, public_error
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
        for path in ("call", "chat"):
            for origin in ("https://other.test", ORIGIN):
                connection = socket(origin, path)
                await connection.send_input({"type": "websocket.connect"})
                self.assertEqual((await connection.receive_output())["type"], "websocket.close")
                await connection.wait()


def socket(origin, path="call"):
    return ApplicationCommunicator(application, {
        "type": "websocket", "path": f"/api/voice/{path}", "scheme": "ws",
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


def gemini_result(payload):
    return types.GenerateContentResponse(candidates=[types.Candidate(
        finish_reason="STOP",
        content=types.Content(parts=[types.Part.from_text(text=json.dumps(payload))]),
    )])


async def gemini_audio():
    part = types.Part.from_bytes(data=b"\x00\x20" * 4800, mime_type="audio/L16;rate=24000")
    yield types.GenerateContentResponse(candidates=[
        types.Candidate(content=types.Content(parts=[part]), finish_reason="STOP")
    ])


@override_settings(AI_PROVIDER="openai", OPENAI_API_KEY="test-key", VOICE_ORIGINS=[ORIGIN])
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

    @override_settings(AI_PROVIDER="gemini", GEMINI_API_KEY="")
    @patch("plans.voice.verify_session", return_value="user_1")
    def test_gemini_requires_own_key(self, _verify):
        client = TestClient(application)
        # A chave da OpenAI está configurada, mas o Gemini não pode usar outro provedor.
        self.assertEqual(client.get("/api/voice/status").status_code, 503)
        with override_settings(GEMINI_API_KEY="fake", OPENAI_API_KEY=""):
            self.assertEqual(client.get("/api/voice/status").json(),
                             {"ready": True, "provider": "gemini"})
        with override_settings(AI_PROVIDER="unknown"):
            self.assertEqual(client.get("/api/voice/status").status_code, 503)

    async def test_gemini_invalid_or_blocked_response(self):
        with patch.object(AsyncModels, "generate_content") as generate:
            client = SimpleNamespace(models=SimpleNamespace(generate_content=generate))
            generate.return_value = gemini_result({"name": ""})
            with self.assertRaises(ValidationError):
                await gemini_response(client, "Teste", {}, Program, 100)
            generate.return_value = types.GenerateContentResponse(candidates=[])
            with self.assertRaises(ValueError):
                await gemini_response(client, "Teste", {}, Program, 100)
        self.assertFalse(await Plan.objects.aexists())

    async def test_gemini_quota_error_is_safe(self):
        async def quota(*args, **kwargs):
            raise RuntimeError("429 RESOURCE_EXHAUSTED: informação privada")

        stt = GeminiInterviewSTT(quota, Interview(""))
        frames = [frame async for frame in stt.run_stt(b"test")]
        self.assertEqual(frames[0].error, "quota_exceeded")
        self.assertEqual(public_error("detalhes da API"), "voice_unavailable")

    @override_settings(
        AI_PROVIDER="gemini", GEMINI_API_KEY="fake-key", OPENAI_API_KEY="",
        GEMINI_USE_PROFILE_NAME=False, GEMINI_MODEL="gemini-3.1-flash-lite",
        GEMINI_TTS_MODEL="gemini-3.8-flash-lite-tts",
    )
    async def test_gemini_call(self):
        utterances = ["Sim", "Meus dados", "Pode salvar"]
        turns = [turn("iniciar"), turn("responder", **ALL), turn("confirmar")]
        responses = [
            gemini_result({**answer.model_dump(), "transcript": text})
            for answer, text in zip(turns, utterances, strict=True)
        ]
        responses.append(gemini_result(PROGRAM.model_dump()))
        with (
            patch.object(AsyncModels, "generate_content", side_effect=responses) as generate,
            patch.object(AsyncModels, "generate_content_stream",
                         side_effect=lambda **kwargs: gemini_audio()) as speech,
            patch("plans.providers.AsyncOpenAI") as openai,
        ):
            await self.exercise_call(utterances)
            openai.assert_not_called()
        self.assertEqual(generate.await_count, 4)
        for call in generate.await_args_list[:3]:
            self.assertEqual(call.kwargs["model"], "gemini-3.1-flash-lite")
            parts = call.kwargs["contents"][0].parts
            self.assertEqual(parts[1].inline_data.mime_type, "audio/wav")
            self.assertTrue(parts[1].inline_data.data.startswith(b"RIFF"))
            self.assertNotIn("Ana", parts[0].text)
        plan_parts = generate.await_args.kwargs["contents"][0].parts
        self.assertEqual(len(plan_parts), 1)
        self.assertEqual(json.loads(plan_parts[0].text), ALL)
        self.assertEqual(speech.await_count, 5)
        for call in speech.await_args_list:
            self.assertEqual(call.kwargs["model"], "gemini-3.8-flash-lite-tts")
            self.assertEqual(call.kwargs["config"].speech_config.language_code, "pt-BR")
            self.assertNotIn("Ana", call.kwargs["contents"][0].parts[0].text)

    @override_settings(AI_PROVIDER="gemini", GEMINI_API_KEY="fake-key", GEMINI_USE_PROFILE_NAME=False)
    @patch("plans.voice.verify_session", return_value="user_1")
    def test_text_chat_reviews_corrects_and_saves_without_audio(self, _verify):
        responses = [
            gemini_result(turn("responder", **ALL).model_dump()),
            gemini_result(turn("responder", weight=73).model_dump()),
            gemini_result(PROGRAM.model_dump()),
        ]
        with (
            patch.object(AsyncModels, "generate_content", side_effect=responses) as generate,
            patch("plans.providers.GeminiTTSService") as tts,
            patch("plans.providers.GeminiInterviewSTT") as stt,
            TestClient(application).websocket_connect("/api/voice/chat", headers={"origin": ORIGIN}) as ws,
        ):
            def reply(text):
                ws.send_text(text)
                self.assertEqual(ws.receive_json(), {"type": "user", "text": text})
                return ws.receive_json()

            greeting = ws.receive_json()
            self.assertEqual(greeting["stage"], "convite")
            self.assertNotIn("Ana", greeting["text"])
            self.assertEqual(reply("Vamos começar")["text"], QUESTIONS["age"])
            self.assertEqual(reply("Meus dados")["stage"], "revisão")
            self.assertEqual(reply("Corrigir dados")["stage"], "correção")
            self.assertIn("73 quilos", reply("Peso 73 kg")["text"])
            self.assertFalse(Plan.objects.exists())
            self.assertEqual(reply("Gerar e salvar")["stage"], "gerando")
            done = ws.receive_json()
            self.assertEqual(done["stage"], "encerrada")
            self.assertEqual(Plan.objects.get(user=self.profile).pk, done["planId"])
            self.assertEqual(generate.await_count, 3)
            for call in generate.await_args_list:
                parts = call.kwargs["contents"][0].parts
                self.assertEqual(len(parts), 1)
                self.assertIsNone(parts[0].inline_data)
            self.assertEqual(json.loads(parts[0].text)["weight"], 73)
            tts.assert_not_called()
            stt.assert_not_called()
        self.assertNotIn(self.profile.pk, active_calls)

    @patch("plans.voice.verify_session", return_value="user_1")
    def test_chat_rejects_invalid_input_recovers_from_quota_and_releases_session(self, _verify):
        with (
            patch("openai.resources.responses.AsyncResponses.parse", side_effect=[
                RuntimeError("429 RESOURCE_EXHAUSTED: private"),
                SimpleNamespace(output_parsed=turn("encerrar")),
            ]) as ask,
            TestClient(application).websocket_connect("/api/voice/chat", headers={"origin": ORIGIN}) as ws,
        ):
            self.assertEqual(ws.receive_json()["stage"], "convite")
            self.assertEqual(TestClient(application).get("/api/voice/status").status_code, 409)
            for invalid in (" ", "a" * 1001):
                ws.send_text(invalid)
                self.assertEqual(ws.receive_json()["error"], "invalid_message")
            ws.send_bytes(b"invalid")
            self.assertEqual(ws.receive_json()["error"], "invalid_message")
            ask.assert_not_called()
            ws.send_text("Oi")
            self.assertEqual(ws.receive_json()["type"], "user")
            self.assertEqual(ws.receive_json(), {
                "type": "error", "error": "quota_exceeded", "stage": "convite",
            })
            ws.send_text("Quero encerrar")
            self.assertEqual(ws.receive_json()["type"], "user")
            self.assertEqual(ws.receive_json()["stage"], "encerrada")
        self.assertNotIn(self.profile.pk, active_calls)
        self.assertFalse(Plan.objects.exists())

    @override_settings(AI_PROVIDER="gemini", GEMINI_API_KEY="fake-key")
    @patch("plans.voice.verify_session", return_value="user_1")
    def test_chat_can_retry_generation_without_repeating_answers(self, _verify):
        with (
            patch.object(AsyncModels, "generate_content", side_effect=[
                gemini_result(turn("responder", **ALL).model_dump()),
                RuntimeError("429 RESOURCE_EXHAUSTED"),
                gemini_result(PROGRAM.model_dump()),
            ]) as ask,
            TestClient(application).websocket_connect("/api/voice/chat", headers={"origin": ORIGIN}) as ws,
        ):
            self.assertEqual(ws.receive_json()["stage"], "convite")
            for text, stage in (("Vamos começar", "perguntas"), ("Meus dados", "revisão"),
                                ("Gerar e salvar", "gerando")):
                ws.send_text(text)
                self.assertEqual(ws.receive_json()["type"], "user")
                self.assertEqual(ws.receive_json()["stage"], stage)
            self.assertEqual(ws.receive_json(), {
                "type": "error", "error": "quota_exceeded", "stage": "revisão",
            })
            self.assertFalse(Plan.objects.exists())
            ws.send_text("Gerar e salvar")
            self.assertEqual(ws.receive_json()["type"], "user")
            self.assertEqual(ws.receive_json()["stage"], "gerando")
            self.assertEqual(ws.receive_json()["planId"], Plan.objects.get().pk)
            self.assertEqual(ask.await_count, 3)

    @override_settings(AI_PROVIDER="gemini", GEMINI_API_KEY="fake-key")
    async def test_gemini_voice_and_keyboard_share_the_same_interview(self):
        responses = [
            gemini_result({**turn("iniciar").model_dump(), "transcript": "Sim"}),
            gemini_result(turn("responder", **ALL).model_dump()),
            gemini_result({**turn("confirmar").model_dump(), "transcript": "Pode salvar"}),
            gemini_result(PROGRAM.model_dump()),
        ]
        with (
            patch.object(AsyncModels, "generate_content", side_effect=responses) as generate,
            patch.object(AsyncModels, "generate_content_stream", side_effect=lambda **kwargs: gemini_audio()),
        ):
            await self.exercise_call(["Sim", "Meus dados", "Pode salvar"], typed_at=2)
        content = generate.await_args_list[1].kwargs["contents"][0]
        self.assertEqual(len(content.parts), 1)
        self.assertEqual(json.loads(content.parts[0].text)["fala"], "Meus dados")

    async def test_voice_call(self):
        """WebSocket, pipeline Pipecat e banco reais, sem enviar áudio à OpenAI."""
        responses = [turn("iniciar"), turn("responder", **ALL), turn("confirmar"), PROGRAM]
        utterances = ["Sim", "Meus dados", "Pode salvar"]
        with (
            patch.object(OpenAISTTService, "_transcribe",
                         side_effect=[SimpleNamespace(text=s) for s in utterances]),
            patch.object(OpenAIRealtimeTTSService, "_connect"),
            patch.object(OpenAIRealtimeTTSService, "run_tts", synthesize),
            patch("openai.resources.responses.AsyncResponses.parse",
                  side_effect=[SimpleNamespace(output_parsed=r) for r in responses]),
        ):
            await self.exercise_call(utterances)

    async def exercise_call(self, utterances, typed_at=None):
        connection = socket(ORIGIN)
        with (
            patch("plans.voice.verify_session", return_value="user_1"),
            patch("plans.coach.SileroVADAnalyzer.voice_confidence", lambda _, buf: float(any(buf))),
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
                        if len(stages) == typed_at:
                            message = Frame()
                            message.message.data = json.dumps({
                                "label": "rtvi-ai", "type": "send-text", "id": "2",
                                "data": {"content": utterances[typed_at - 1], "options": {}},
                            })
                            await connection.send_input({
                                "type": "websocket.receive", "bytes": message.SerializeToString(),
                            })
                        elif len(stages) <= 3:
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
