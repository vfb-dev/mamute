"""Uma instância do Kokoro-82M por processo para as duas modalidades de chamada."""

import asyncio
import hashlib
import logging
import os
from concurrent.futures import ThreadPoolExecutor
from functools import cache
from importlib.util import find_spec
from pathlib import Path

from django.conf import settings

from .guided import EXAMPLES, QUESTIONS, invitation


DIRECTORY = Path(__file__).resolve().parents[1] / "models" / "kokoro"
MODEL = DIRECTORY / "kokoro-v1.0.onnx"
VOICES = DIRECTORY / "voices-v1.0.bin"
VOICE = "pf_dora"
RATE = 24000
FIXED_PROMPTS = (invitation(), *QUESTIONS.values(), *EXAMPLES.values())
# O próprio ONNX paraleliza a inferência. Serialize as chamadas sem bloquear o ASGI.
worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="kokoro")


def available():
    return (
        settings.KOKORO_ENABLED and 0.5 <= settings.KOKORO_SPEED <= 2.0
        and MODEL.is_file() and VOICES.is_file() and find_spec("kokoro_onnx") is not None
    )


@cache
def engine():
    import onnxruntime as ort
    from kokoro_onnx import Kokoro

    # O log de depuração da biblioteca pode conter os fonemas da revisão pessoal.
    logging.getLogger("kokoro_onnx").setLevel(logging.WARNING)
    options = ort.SessionOptions()
    options.intra_op_num_threads = min(4, os.process_cpu_count() or 1)
    session = ort.InferenceSession(str(MODEL), options, providers=["CPUExecutionProvider"])
    return Kokoro.from_session(session, str(VOICES))


def prompt_path(text, speed):
    key = hashlib.sha256(text.encode()).hexdigest()
    return DIRECTORY / f"v1-{VOICE}-{speed}-{key}.pcm"


def synthesize(text, speed):
    from kokoro_onnx.chunker import split_phonemes

    sounds = engine().tokenizer.phonemize(" ".join(text.split()), lang="pt-br")
    parts = split_phonemes(sounds, max_length=165)
    if not parts:
        raise ValueError("Fala vazia")
    for index, part in enumerate(parts):
        samples, rate = engine().create(part, voice=VOICE, speed=speed, is_phonemes=True)
        if rate != RATE or not samples.size:
            raise ValueError("Áudio inválido")
        pcm = (samples.clip(-1, 1) * 32767).astype("<i2").tobytes()
        if index:
            pause = 0.25 if parts[index - 1].endswith((".", "!", "?")) else 0.1
            pcm = bytes(int(RATE * pause) * 2) + pcm
        yield pcm


async def chunks(text):
    speed = settings.KOKORO_SPEED
    # Somente as frases fixas são pré-geradas. Nomes e resumos nunca vão ao disco.
    if text in FIXED_PROMPTS:
        path = prompt_path(text, speed)
        if path.is_file():
            yield await asyncio.to_thread(path.read_bytes)
            return

    # Uma resposta digitada ou o fim da chamada cancela os trechos restantes.
    loop = asyncio.get_running_loop()
    parts = synthesize(text, speed)
    while pcm := await loop.run_in_executor(worker, next, parts, None):
        yield pcm
