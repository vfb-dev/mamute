"""Serviços da entrevista. Uma chamada usa o mesmo provedor do início ao fim."""

import json
import logging
from contextlib import asynccontextmanager
from functools import partial

from django.conf import settings
from google import genai
from google.genai import types
from openai import AsyncOpenAI
from pipecat.frames.frames import ErrorFrame, TTSAudioRawFrame
from pipecat.services.openai.stt import OpenAISTTService
from pipecat.services.openai.tts import OpenAIRealtimeTTSService
from pipecat.services.settings import TTSSettings
from pipecat.services.tts_service import TTSService
from pipecat.transcriptions.language import Language

from . import kokoro


logger = logging.getLogger(__name__)


class AylaTTS(TTSService):
    """Adaptador para a pipeline Pipecat, com a mesma voz e sessão ONNX do Gemini."""

    def __init__(self):
        super().__init__(
            push_start_frame=True, push_stop_frames=True,
            settings=TTSSettings(model="Kokoro-82M", voice=kokoro.VOICE, language=Language.PT_BR),
        )

    async def run_tts(self, text, context_id):
        try:
            # Uma pausa de inferência no meio do resumo abriria o microfone cedo.
            audio = b"".join([chunk async for chunk in kokoro.chunks(text)])
            yield TTSAudioRawFrame(audio, kokoro.RATE, 1, context_id=context_id)
        except Exception as exc:
            logger.warning("Falha na voz local (%s)", type(exc).__name__)
            yield ErrorFrame(error="voice_unavailable")


def public_error(error):
    # Erros dos SDKs podem conter trechos da requisição. Só exponha uma categoria.
    message = str(error)
    if "429" in message or "RESOURCE_EXHAUSTED" in message or "quota_exceeded" in message:
        return "quota_exceeded"
    return "voice_unavailable"


def gemini_schema(schema):
    # O Gemini aceita um subconjunto do JSON Schema. O Pydantic continua
    # validando todas as restrições quando a resposta chega.
    def supported(value):
        if isinstance(value, list):
            return [supported(item) for item in value]
        if isinstance(value, dict):
            return {
                key: supported(item) for key, item in value.items()
                if key not in {"minLength", "maxLength", "exclusiveMinimum"}
            }
        return value

    return supported(schema.model_json_schema())


async def gemini_response(instructions, data, schema, limit):
    parts = [types.Part.from_text(text=json.dumps(data, ensure_ascii=False))]
    # A entrevista pode ser cancelada sem sequer abrir o cliente do Gemini.
    async with genai.Client(
        api_key=settings.GEMINI_API_KEY, http_options=gemini_options(),
    ).aio as client:
        response = await client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=[types.Content(role="user", parts=parts)],
            config=types.GenerateContentConfig(
                system_instruction=instructions,
                response_mime_type="application/json",
                response_json_schema=gemini_schema(schema),
                max_output_tokens=limit,
                thinking_config=types.ThinkingConfig(thinking_level="MINIMAL"),
            ),
        )
    if not response.candidates or response.candidates[0].finish_reason != "STOP":
        raise ValueError("Resposta do Gemini bloqueada ou incompleta")
    return schema.model_validate_json(response.text or "")


async def openai_response(client, instructions, data, schema, limit):
    response = await client.responses.parse(
        model=settings.VOICE_MODEL,
        instructions=instructions,
        input=json.dumps(data, ensure_ascii=False),
        text_format=schema,
        max_output_tokens=limit,
        store=False,
    )
    if response.output_parsed is None:
        raise ValueError("Resposta ausente ou incompleta")
    return response.output_parsed


def gemini_options():
    return types.HttpOptions(
        api_version="v1beta", timeout=45_000,
        retry_options=types.HttpRetryOptions(attempts=1),
    )


@asynccontextmanager
async def text_service():
    """No modo Gemini, somente a geração do programa usa este cliente."""
    if settings.AI_PROVIDER == "gemini":
        yield gemini_response
    elif settings.AI_PROVIDER == "openai":
        async with AsyncOpenAI(api_key=settings.OPENAI_API_KEY, timeout=45, max_retries=1) as client:
            yield partial(openai_response, client)
    else:
        raise ValueError("Provedor de IA inválido")


@asynccontextmanager
async def voice_services():
    """Apenas as chamadas da OpenAI usam a pipeline de áudio do servidor."""
    if settings.AI_PROVIDER != "openai":
        raise ValueError("Áudio no servidor indisponível para este provedor")
    async with text_service() as ask:
        key = settings.OPENAI_API_KEY
        stt = OpenAISTTService(
            api_key=key,
            settings=OpenAISTTService.Settings(
                model="gpt-transcribe", language=Language.PT,
                prompt="Entrevista em português do Brasil sobre treinos, peso, altura e alimentação.",
            ),
        )
        tts = AylaTTS() if kokoro.available() else OpenAIRealtimeTTSService(
            api_key=key,
            settings=OpenAIRealtimeTTSService.Settings(
                voice="marin",
                instructions="Use sempre a mesma voz feminina adulta. Leia exatamente o texto "
                             "em português do Brasil, com sotaque brasileiro, "
                             "em tom natural e acolhedor. Leia os números por extenso.",
            ),
        )
        yield stt, tts, ask
