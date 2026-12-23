"""Transporte de áudio, detecção de fala e diálogo de uma chamada do Mamute."""

import asyncio
import logging

from django.conf import settings
from pipecat.audio.vad.silero import SileroVADAnalyzer
from pipecat.audio.vad.vad_analyzer import VADParams
from pipecat.frames.frames import (
    BotStoppedSpeakingFrame,
    ErrorFrame,
    InputAudioRawFrame,
    InputTransportMessageFrame,
    TranscriptionFrame,
    TTSSpeakFrame,
)
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.worker import PipelineWorker
from pipecat.processors.audio.vad_processor import VADProcessor
from pipecat.processors.frame_processor import FrameProcessor
from pipecat.processors.frameworks.rtvi import RTVIObserverParams, RTVIProcessor
from pipecat.serializers.protobuf import ProtobufFrameSerializer
from pipecat.transports.websocket.fastapi import FastAPIWebsocketParams, FastAPIWebsocketTransport
from pipecat.workers.runner import WorkerRunner

from .interview import EXTRACT, Interview, QUESTIONS, Turn
from .providers import public_error, voice_services


logger = logging.getLogger(__name__)


class CallRTVI(RTVIProcessor):
    async def process_frame(self, frame, direction):
        if isinstance(frame, ErrorFrame):
            frame.error = public_error(frame.error)
        await super().process_frame(frame, direction)


class CallSerializer(ProtobufFrameSerializer):
    """Recebe apenas áudio do microfone e a abertura da sessão RTVI."""

    listening = False
    ready = False

    async def deserialize(self, data):
        if not isinstance(data, bytes) or len(data) > 32768:
            return []
        for frame in await super().deserialize(data):
            if isinstance(frame, InputAudioRawFrame):
                if self.listening and frame.sample_rate == 16000 and frame.num_channels == 1:
                    return [frame]
            elif isinstance(frame, InputTransportMessageFrame) and not self.ready:
                if isinstance(frame.message, dict) and frame.message.get("type") == "client-ready":
                    self.ready = True
                    return [frame]
        return []


class Coach(FrameProcessor):
    def __init__(self, profile, interview, ask, rtvi, audio):
        super().__init__()
        self.profile = profile
        self.interview = interview
        self.ask = ask
        self.rtvi = rtvi
        self.audio = audio
        self.speech_done = asyncio.Event()

    async def speak(self, plan_id=None):
        self.speech_done.clear()
        await self.rtvi.send_server_message({
            "type": "coach",
            "text": self.interview.question,
            "stage": self.interview.stage,
            "count": len(self.interview.answers),
            "total": len(QUESTIONS),
            "planId": plan_id,
        })
        await self.push_frame(TTSSpeakFrame(text=self.interview.question))

    async def process_frame(self, frame, direction):
        await super().process_frame(frame, direction)
        if isinstance(frame, BotStoppedSpeakingFrame):
            self.speech_done.set()
            self.audio.listening = self.interview.stage not in ("gerando", "encerrada")
        if not isinstance(frame, TranscriptionFrame):
            await self.push_frame(frame, direction)
            return

        # Só aceitamos respostas depois que a pergunta terminar de tocar.
        if not self.audio.listening or not frame.text.strip():
            return
        self.audio.listening = False
        await self.rtvi.send_server_message({"type": "user", "text": frame.text})
        try:
            turn = frame.result
            if not isinstance(turn, Turn):
                # A transcrição da OpenAI chega sem os campos estruturados.
                data = {**self.interview.context(), "fala": frame.text}
                turn = await self.ask(EXTRACT, data, Turn, 650)
            self.interview.advance(turn)
            await self.speak()
            if self.interview.stage == "gerando":
                plan_id = await self.interview.generate(self.ask, self.profile)
                # A geração pode acabar antes do aviso falado. Não encerre a
                # chamada no meio do aviso nem corte a despedida.
                await asyncio.wait_for(self.speech_done.wait(), timeout=30)
                await self.speak(plan_id)
        except Exception as exc:
            # Nem os dados da entrevista nem a resposta do provedor devem ir para os logs.
            logger.error("Falha ao processar entrevista (%s)", type(exc).__name__)
            await self.push_error(public_error(exc))


async def run_call(websocket, profile):
    audio = CallSerializer()
    transport = FastAPIWebsocketTransport(
        websocket=websocket,
        params=FastAPIWebsocketParams(
            serializer=audio, audio_in_enabled=True, audio_out_enabled=True,
            allowed_origins=settings.VOICE_ORIGINS, session_timeout=900,
        ),
    )
    # Respostas como “sim” podem acabar antes do primeiro cálculo de volume (400 ms).
    # O Silero já classifica a fala em blocos de 32 ms.
    vad = VADProcessor(vad_analyzer=SileroVADAnalyzer(
        params=VADParams(start_secs=0.13, stop_secs=0.8, min_volume=0),
    ))
    name = profile.name.strip() if profile.name != profile.clerk_id else ""
    if settings.AI_PROVIDER == "gemini" and not settings.GEMINI_USE_PROFILE_NAME:
        name = ""
    interview = Interview(name[:80])
    rtvi = CallRTVI()
    async with voice_services(interview) as (stt, tts, ask):
        coach = Coach(profile, interview, ask, rtvi, audio)
        worker = PipelineWorker(
            Pipeline([transport.input(), vad, stt, coach, tts, transport.output()]),
            rtvi_processor=rtvi,
            rtvi_observer_params=RTVIObserverParams(
                vad_user_speaking_enabled=True, metrics_enabled=False,
                bot_output_enabled=False, bot_tts_enabled=False, user_input_enabled=False,
            ),
            idle_timeout_secs=120,
        )

        @rtvi.event_handler("on_client_ready")
        async def greet(_rtvi):
            await coach.speak()

        @transport.event_handler("on_client_disconnected")
        @transport.event_handler("on_session_timeout")
        async def hang_up(_transport, _socket):
            await worker.cancel()

        @worker.event_handler("on_pipeline_error")
        async def failed(_worker, frame):
            await worker.cancel()

        runner = WorkerRunner(handle_sigint=False)
        await runner.add_workers(worker)
        await runner.run()
