"""Entrada HTTP e WebSocket das entrevistas, protegida pela sessão do Clerk."""

import asyncio
import logging
from contextlib import asynccontextmanager, suppress
from functools import lru_cache

import jwt
from asgiref.sync import sync_to_async
from django.conf import settings
from django.db import close_old_connections
from fastapi import APIRouter, HTTPException, Query, Request, Response, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse

from users.models import UserProfile

from . import kokoro
from .coach import run_call
from .interview import Interview, MAX_MESSAGE_LENGTH
from .providers import public_error, text_service
from .serializers import PlanSerializer


router = APIRouter(prefix="/api/voice")
active_calls = set()
logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def signing_keys(issuer):
    return jwt.PyJWKClient(f"{issuer}/.well-known/jwks.json", timeout=5)


def verify_session(token, origin):
    issuer = settings.CLERK_ISSUER
    if not issuer.startswith("https://"):
        raise HTTPException(503, "Configure CLERK_ISSUER no backend.")
    if not token:
        raise HTTPException(401, "Entre novamente para continuar.")
    try:
        key = signing_keys(issuer).get_signing_key_from_jwt(token)
        claims = jwt.decode(
            token, key.key, algorithms=["RS256"], issuer=issuer,
            options={"require": ["exp", "nbf", "iat", "sub", "sid", "azp"]},
        )
    except jwt.PyJWKClientConnectionError:
        raise HTTPException(503, "Não foi possível consultar o Clerk.") from None
    except jwt.PyJWTError:
        raise HTTPException(401, "Sua sessão expirou. Entre novamente.") from None

    if (claims["azp"] not in settings.VOICE_ORIGINS
            or (origin and claims["azp"] != origin)
            or claims.get("sts") == "pending"):
        raise HTTPException(403, "Sessão ou origem não autorizada.")
    return claims["sub"]


@sync_to_async
def get_profile(connection):
    close_old_connections()
    try:
        clerk_id = verify_session(connection.cookies.get("__session"), connection.headers.get("origin"))
        return UserProfile.objects.get(clerk_id=clerk_id, user__is_active=True)
    except UserProfile.DoesNotExist:
        raise HTTPException(409, "Seu perfil ainda não foi sincronizado com o Mamute IA.") from None
    finally:
        close_old_connections()


def check_available(profile):
    keys = {"gemini": settings.GEMINI_API_KEY, "openai": settings.OPENAI_API_KEY}
    if settings.AI_PROVIDER not in keys:
        raise HTTPException(503, "O provedor de IA configurado não é compatível.")
    if not keys[settings.AI_PROVIDER]:
        raise HTTPException(503, "O serviço de IA ainda não foi configurado no Mamute IA.")
    if profile.pk in active_calls:
        raise HTTPException(409, "Você já tem uma entrevista em andamento.")


@router.get("/status")
async def status(request: Request):
    profile = await get_profile(request)
    check_available(profile)
    return JSONResponse(
        {"ready": True, "provider": settings.AI_PROVIDER}, headers={"Cache-Control": "no-store"}
    )


def saved_plans(profile):
    return profile.plans.filter(is_active=True).order_by("-created_at", "-pk")


@router.get("/plans")
async def plan_history(request: Request, response: Response):
    """Carrega o programa mais recente e apenas os títulos e datas dos demais."""
    profile = await get_profile(request)
    plans = saved_plans(profile)
    history = [row async for row in plans.values("id", "name", "created_at")]
    current = await plans.filter(pk=history[0]["id"]).afirst() if history else None
    response.headers["Cache-Control"] = "private, no-store"
    return {"plans": history, "current": PlanSerializer(current).data if current else None}


@router.get("/plan")
async def current_plan(
    request: Request, response: Response,
    plan_id: int | None = Query(default=None, gt=0, le=2**63 - 1),
):
    profile = await get_profile(request)
    plans = saved_plans(profile)
    if plan_id is not None:
        plans = plans.filter(pk=plan_id)
    plan = await plans.afirst()
    if plan_id is not None and plan is None:
        raise HTTPException(404, "Programa não encontrado.")
    response.headers["Cache-Control"] = "private, no-store"
    return PlanSerializer(plan).data if plan else None


async def stream_speech(websocket, text):
    """PCM mono de 16 bits. O navegador só abre o microfone após o último trecho."""
    try:
        async for pcm in kokoro.chunks(text):
            await websocket.send_bytes(pcm)
    except WebSocketDisconnect:
        raise
    except Exception as exc:
        logger.warning("Falha na voz local (%s)", type(exc).__name__)
        await websocket.send_json({"type": "audio-end", "ok": False})
        return
    await websocket.send_json({"type": "audio-end", "ok": True})


@asynccontextmanager
async def interview_messages(websocket, audio):
    """A transcrição chega de imediato e uma resposta digitada interrompe a fala."""
    pending = None

    async def stop():
        nonlocal pending
        if pending is None:
            return
        pending.cancel()
        with suppress(asyncio.CancelledError, WebSocketDisconnect):
            await pending
        pending = None

    async def send(message):
        nonlocal pending
        await stop()
        if not audio or message["type"] != "coach":
            await websocket.send_json(message)
            return
        await websocket.send_json(message | {"audioRate": kokoro.RATE})
        pending = asyncio.create_task(stream_speech(websocket, message["text"]))
        if message["stage"] == "encerrada":
            await pending

    try:
        yield send
    finally:
        await stop()


async def run_chat(websocket, profile, *, audio=False):
    """Uma entrevista por conexão. O navegador envia somente o texto da resposta."""
    interview = Interview.for_profile(profile)
    async with text_service() as ask, interview_messages(websocket, audio) as send:
        await send(interview.message())
        while interview.stage != "encerrada":
            try:
                event = await asyncio.wait_for(websocket.receive(), timeout=600)
            except TimeoutError:
                await websocket.close(code=1000, reason="idle")
                return
            if event["type"] == "websocket.disconnect":
                return
            text = event.get("text")
            if not text or not text.strip() or len(text) > MAX_MESSAGE_LENGTH:
                await send({"type": "error", "error": "invalid_message"})
                continue
            text = text.strip()
            await send({"type": "user", "text": text})
            question = interview.question
            try:
                await interview.respond(ask, text)
                plan_id = None
                if interview.stage == "gerando":
                    await send(interview.message())
                    plan_id = await interview.generate(ask, profile)
            except WebSocketDisconnect:
                raise
            except Exception as exc:
                # Um erro temporário não deve apagar as respostas nem confirmar de novo.
                if interview.stage == "gerando":
                    interview.stage = "revisão"
                    interview.question = question
                await send({
                    "type": "error", "error": public_error(exc), "stage": interview.stage,
                })
                continue
            await send(interview.message(plan_id))
    await websocket.close()


@router.websocket("/chat")
async def chat(websocket: WebSocket):
    await serve_interview(websocket, run_chat)


@router.websocket("/call")
async def call(websocket: WebSocket):
    await serve_interview(websocket, guided_call if settings.AI_PROVIDER == "gemini" else run_call)


async def guided_call(websocket, profile):
    # Clientes sem Web Audio continuam recebendo apenas as mensagens JSON.
    audio = websocket.query_params.get("audio") == "kokoro" and kokoro.available()
    await run_chat(websocket, profile, audio=audio)


async def serve_interview(websocket, run):
    if websocket.headers.get("origin") not in settings.VOICE_ORIGINS:
        await websocket.close(code=1008)
        return
    try:
        profile = await get_profile(websocket)
        check_available(profile)
    except HTTPException:
        await websocket.close(code=1008)
        return

    active_calls.add(profile.pk)
    try:
        await websocket.accept()
        await run(websocket, profile)
    except WebSocketDisconnect:
        pass
    finally:
        active_calls.discard(profile.pk)
