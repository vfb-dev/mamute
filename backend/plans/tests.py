import asyncio
import json
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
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

from . import kokoro
from .interview import Answers, Interview, Program, QUESTIONS, Turn, save_program
from .models import Plan
from .providers import gemini_response, public_error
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


class KokoroTests(SimpleTestCase):
    @override_settings(KOKORO_SPEED=1.0)
    async def test_fixed_prompt_uses_prepared_audio_only_at_matching_speed(self):
        text = QUESTIONS["age"]
        with (
            TemporaryDirectory() as directory,
            patch.object(kokoro, "DIRECTORY", Path(directory)),
            patch.object(kokoro, "synthesize", return_value=iter([b"novo"])) as synthesize,
        ):
            kokoro.prompt_path(text, 1.0).write_bytes(b"pronto")
            self.assertEqual([part async for part in kokoro.chunks(text)], [b"pronto"])
            synthesize.assert_not_called()
            with override_settings(KOKORO_SPEED=0.95):
                self.assertEqual([part async for part in kokoro.chunks(text)], [b"novo"])
                synthesize.assert_called_once_with(text, 0.95)

    async def test_personalized_speech_never_uses_files(self):
        with (
            patch.object(kokoro, "prompt_path") as path,
            patch.object(kokoro, "synthesize", return_value=iter([b"um", b"dois"])),
        ):
            parts = [part async for part in kokoro.chunks(Interview("Ana").question)]
            self.assertEqual(parts, [b"um", b"dois"])
            path.assert_not_called()


class InterviewTests(SimpleTestCase):
    def test_invitation_missing_fields_and_corrections(self):
        interview = Interview("Ana")
        self.assertTrue(interview.question.startswith("Olá, Ana! Eu sou Ayla."))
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

    @override_settings(AI_PROVIDER="gemini")
    async def test_guided_height_units_and_speech(self):
        for text in ("1,71", "1.71 m", "171 cm", "1m71", "um metro e setenta e um",
                     "um e setenta e um", "cento e setenta e um centímetros"):
            with self.subTest(text=text):
                interview = Interview("")
                interview.advance(turn("iniciar", age=31, weight=72.5))
                for invalid in ("1,71 cm", "171 m", "350", "não sei"):
                    await interview.respond(None, invalid)
                    self.assertNotIn("height", interview.answers)
                await interview.respond(None, text)
                self.assertEqual(interview.answers["height"], 171)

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


def reply(ws, text):
    ws.send_text(text)
    assert ws.receive_json() == {"type": "user", "text": text}
    return ws.receive_json()


def complete_interview(ws):
    assert ws.receive_json()["stage"] == "convite"
    assert reply(ws, "Vamos começar")["text"] == QUESTIONS["age"]
    for text in ("31", "72,5", "171", "nenhuma", "ganhar força", "1", "iniciante", "sem leite"):
        question = reply(ws, text)
    assert question["stage"] == "revisão"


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

    @patch("plans.voice.verify_session", return_value="user_1")
    def test_history_keeps_each_dated_workout_and_its_meals(self, _verify):
        client = TestClient(application)
        save = async_to_sync(save_program)
        first = save(self.profile, PROGRAM, 1)
        second = save(self.profile, PROGRAM, 1)
        latest = save(self.profile, Program(
            name="Novo programa",
            exercises=[{"day": "Sábado", "routines": [
                {"name": "Caminhada", "description": "Dez minutos."},
            ]}],
            meals=[{"name": "Lanche", "foods": ["Banana"]}],
        ), 1)
        # Mesmo com nomes ou horários iguais, cada programa tem seu próprio ID.
        now = datetime(2026, 4, 13, 15, 30, tzinfo=UTC)
        yesterday = now - timedelta(days=1)
        Plan.objects.filter(pk=first).update(created_at=yesterday)
        Plan.objects.filter(pk__in=[second, latest]).update(created_at=now)

        with override_settings(OPENAI_API_KEY=""):
            response = client.get("/api/voice/plans")
            self.assertIn("private, no-store", response.headers["Cache-Control"])
            history = response.json()
            self.assertEqual([p["id"] for p in history["plans"]], [latest, second, first])
            self.assertEqual(set(history["plans"][0]), {"id", "name", "created_at"})
            self.assertEqual(datetime.fromisoformat(history["plans"][2]["created_at"]), yesterday)
            self.assertEqual(history["current"]["id"], latest)
            self.assertEqual(history["current"]["workout_plan"]["schedule"], ["Sábado"])
            self.assertEqual(history["current"]["diet_plan"]["meals"][0]["foods"], ["Banana"])

            saved = client.get("/api/voice/plan", params={"plan_id": first})
            self.assertIn("private, no-store", saved.headers["Cache-Control"])
            self.assertEqual(saved.json()["id"], first)
            self.assertEqual(saved.json()["workout_plan"]["schedule"], ["Terça-feira"])
            self.assertEqual(saved.json()["diet_plan"]["meals"][0]["foods"], ["Arroz", "Feijão"])
            self.assertEqual(client.get("/api/voice/plan").json(), history["current"])

    @patch("plans.voice.verify_session", return_value="user_1")
    def test_history_excludes_other_users_and_disabled_plans(self, _verify):
        client = TestClient(application)
        user = get_user_model().objects.create_user(username="user_2")
        other = UserProfile.objects.create(user=user, clerk_id="user_2", name="João")
        private = async_to_sync(save_program)(other, PROGRAM, 1)
        disabled = Plan.objects.create(user=self.profile, name="Desativado", is_active=False)
        self.assertEqual(client.get("/api/voice/plans").json(), {"plans": [], "current": None})
        for pk in (private, disabled.pk, disabled.pk + 1):
            response = client.get("/api/voice/plan", params={"plan_id": pk})
            self.assertEqual(response.status_code, 404)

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

    @override_settings(GEMINI_API_KEY="fake-key")
    async def test_gemini_invalid_or_blocked_response(self):
        with patch.object(AsyncModels, "generate_content") as generate:
            generate.return_value = gemini_result({"name": ""})
            with self.assertRaises(ValidationError):
                await gemini_response("Teste", {}, Program, 100)
            generate.return_value = types.GenerateContentResponse(candidates=[])
            with self.assertRaises(ValueError):
                await gemini_response("Teste", {}, Program, 100)
        self.assertFalse(await Plan.objects.aexists())

    def test_gemini_quota_error_is_safe(self):
        self.assertEqual(public_error("429 RESOURCE_EXHAUSTED: informação privada"), "quota_exceeded")
        self.assertEqual(public_error("detalhes da API"), "voice_unavailable")

    @override_settings(AI_PROVIDER="gemini", GEMINI_API_KEY="fake-key", GEMINI_USE_PROFILE_NAME=False)
    @patch("plans.voice.verify_session", return_value="user_1")
    def test_browser_voice_only_sends_reviewed_data_to_gemini_once(self, _verify):
        with (
            patch.object(AsyncModels, "generate_content", return_value=gemini_result(PROGRAM.model_dump())) as generate,
            patch.object(AsyncModels, "generate_content_stream") as speech,
            patch("plans.providers.AsyncOpenAI") as openai,
            TestClient(application).websocket_connect("/api/voice/call", headers={"origin": ORIGIN}) as ws,
        ):
            self.assertNotIn("Ana", ws.receive_json()["text"])
            ws.send_bytes(b"audio")
            self.assertEqual(ws.receive_json()["error"], "invalid_message")
            self.assertEqual(reply(ws, "Sim.")["text"], QUESTIONS["age"])
            for invalid in ("Gerar e salvar", "-31", "31 ou 32", "121"):
                self.assertEqual(reply(ws, invalid)["count"], 0)
            self.assertEqual(reply(ws, "Tenho trinta e um anos.")["text"], QUESTIONS["weight"])
            self.assertEqual(reply(ws, "Peso 72,5 kg")["text"], QUESTIONS["height"])
            self.assertEqual(reply(ws, "Um metro e setenta e um")["text"], QUESTIONS["injuries"])
            self.assertEqual(reply(ws, "Sim")["count"], 3)
            self.assertEqual(reply(ws, "Não.")["text"], QUESTIONS["fitness_goal"])
            self.assertEqual(reply(ws, "ganhar força")["text"], QUESTIONS["workout_days"])
            self.assertEqual(reply(ws, "8 dias")["count"], 5)
            self.assertEqual(reply(ws, "um dia por semana")["text"], QUESTIONS["fitness_level"])
            self.assertEqual(reply(ws, "iniciante")["text"], QUESTIONS["dietary_restrictions"])
            self.assertEqual(reply(ws, "sem leite")["stage"], "revisão")
            self.assertEqual(reply(ws, "Sim, mas espere")["stage"], "revisão")
            self.assertIn("Peso", reply(ws, "Não")["choices"])
            self.assertEqual(reply(ws, "Peso")["text"], QUESTIONS["weight"])
            self.assertEqual(reply(ws, "0")["stage"], "correção")
            self.assertIn("73 quilos", reply(ws, "73")["text"])
            self.assertIn("72,5 quilos", reply(ws, "Peso 72,5 kg")["text"])
            generate.assert_not_called()
            self.assertFalse(Plan.objects.exists())
            self.assertEqual(reply(ws, "Sim, pode salvar.")["stage"], "gerando")
            done = ws.receive_json()
            self.assertEqual(done["stage"], "encerrada")
            self.assertEqual(Plan.objects.get(user=self.profile).pk, done["planId"])
            generate.assert_awaited_once()
            parts = generate.await_args.kwargs["contents"][0].parts
            self.assertEqual(len(parts), 1)
            self.assertIsNone(parts[0].inline_data)
            self.assertEqual(json.loads(parts[0].text), ALL)
            speech.assert_not_called()
            openai.assert_not_called()
        self.assertNotIn(self.profile.pk, active_calls)

    @override_settings(AI_PROVIDER="gemini", GEMINI_API_KEY="fake-key")
    @patch("plans.voice.verify_session", return_value="user_1")
    def test_gemini_chat_cancel_is_free(self, _verify):
        with (
            patch("plans.providers.genai.Client") as gemini,
            TestClient(application).websocket_connect("/api/voice/chat", headers={"origin": ORIGIN}) as ws,
        ):
            complete_interview(ws)
            self.assertEqual(reply(ws, "Corrigir dados")["stage"], "correção")
            self.assertEqual(reply(ws, "Gerar e salvar")["stage"], "correção")
            self.assertIn("175 centímetros", reply(ws, "altura 1,75 m")["text"])
            self.assertEqual(reply(ws, "Encerrar")["stage"], "encerrada")
            gemini.assert_not_called()
            self.assertFalse(Plan.objects.exists())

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
                RuntimeError("429 RESOURCE_EXHAUSTED"),
                gemini_result(PROGRAM.model_dump()),
            ]) as ask,
            TestClient(application).websocket_connect("/api/voice/chat", headers={"origin": ORIGIN}) as ws,
        ):
            complete_interview(ws)
            ask.assert_not_called()
            self.assertEqual(reply(ws, "Gerar e salvar")["stage"], "gerando")
            self.assertEqual(ws.receive_json(), {
                "type": "error", "error": "quota_exceeded", "stage": "revisão",
            })
            self.assertFalse(Plan.objects.exists())
            ask.assert_awaited_once()
            self.assertEqual(reply(ws, "Gerar e salvar")["stage"], "gerando")
            self.assertEqual(ws.receive_json()["planId"], Plan.objects.get().pk)
            self.assertEqual(ask.await_count, 2)

    @override_settings(AI_PROVIDER="gemini", GEMINI_API_KEY="test-key")
    @patch("plans.voice.verify_session", return_value="user_1")
    @patch("plans.kokoro.available", return_value=True)
    def test_kokoro_only_reads_coach_messages_and_finishes_before_close(self, _available, _verify):
        spoken = []

        async def chunks(text):
            spoken.append(text)
            yield b"primeiro"
            yield b"segundo"

        with (
            patch("plans.kokoro.chunks", chunks),
            TestClient(application).websocket_connect(
                "/api/voice/call?audio=kokoro", headers={"origin": ORIGIN},
            ) as ws,
        ):
            for stage in ("convite", "encerrada"):
                message = ws.receive_json()
                self.assertEqual(message["stage"], stage)
                self.assertEqual(message["audioRate"], 24000)
                self.assertEqual(ws.receive_bytes(), b"primeiro")
                self.assertEqual(ws.receive_bytes(), b"segundo")
                self.assertEqual(ws.receive_json(), {"type": "audio-end", "ok": True})
                self.assertEqual(spoken[-1], message["text"])
                if stage == "convite":
                    ws.send_text("Encerrar")
                    self.assertEqual(ws.receive_json()["type"], "user")
            self.assertEqual(ws.receive()["type"], "websocket.close")
        self.assertEqual(len(spoken), 2)

    @override_settings(AI_PROVIDER="gemini", GEMINI_API_KEY="test-key")
    @patch("plans.voice.verify_session", return_value="user_1")
    @patch("plans.kokoro.available", return_value=True)
    def test_kokoro_interruption_and_private_failure(self, _available, _verify):
        cancelled = []

        async def chunks(text):
            if text == QUESTIONS["age"]:
                raise ValueError("informação privada")
            try:
                yield b"inicio"
                await asyncio.Event().wait()
            finally:
                cancelled.append(text)

        with (
            patch("plans.kokoro.chunks", chunks),
            TestClient(application).websocket_connect(
                "/api/voice/call?audio=kokoro", headers={"origin": ORIGIN},
            ) as ws,
        ):
            greeting = ws.receive_json()["text"]
            self.assertEqual(ws.receive_bytes(), b"inicio")
            with self.assertLogs("plans.voice", level="WARNING") as logs:
                self.assertEqual(reply(ws, "Sim")["text"], QUESTIONS["age"])
                self.assertEqual(ws.receive_json(), {"type": "audio-end", "ok": False})
            self.assertNotIn("informação privada", str(logs.output))
            self.assertEqual(cancelled, [greeting])
            self.assertEqual(reply(ws, "31")["text"], QUESTIONS["weight"])

    @override_settings(AI_PROVIDER="gemini", GEMINI_API_KEY="test-key")
    @patch("plans.voice.verify_session", return_value="user_1")
    def test_chat_and_calls_without_model_remain_text_only(self, _verify):
        for path, available in (("chat", True), ("call", False)):
            with (
                patch("plans.kokoro.available", return_value=available),
                patch("plans.kokoro.chunks") as chunks,
                TestClient(application).websocket_connect(
                    f"/api/voice/{path}?audio=kokoro", headers={"origin": ORIGIN},
                ) as ws,
            ):
                self.assertNotIn("audioRate", ws.receive_json())
                self.assertEqual(reply(ws, "Encerrar")["stage"], "encerrada")
                chunks.assert_not_called()

    @patch("plans.kokoro.available", return_value=True)
    async def test_kokoro_pipecat_call(self, _available):
        spoken = []

        async def chunks(text):
            spoken.append(text)
            yield b"\x00\x20" * 1200
            yield b"\x00\x20" * 1200

        with patch.object(kokoro, "chunks", chunks):
            await self.run_voice_interview()
        self.assertEqual(len(spoken), 5)
        self.assertIn("Eu sou Ayla", spoken[0])

    @override_settings(KOKORO_ENABLED=False)
    async def test_voice_call(self):
        await self.run_voice_interview()

    async def run_voice_interview(self):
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

    async def exercise_call(self, utterances):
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
