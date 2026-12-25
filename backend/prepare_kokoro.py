"""Instala os pesos do Kokoro-82M v1.0 antes de iniciar o servidor."""

import hashlib
from pathlib import Path
from shutil import copyfileobj
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

from decouple import config

from plans.kokoro import DIRECTORY, FIXED_PROMPTS, MODEL, VOICES, prompt_path, synthesize


RELEASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0"
FILES = {
    MODEL: "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5",
    VOICES: "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
}


def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def prepare():
    DIRECTORY.mkdir(parents=True, exist_ok=True)
    for path, expected in FILES.items():
        if path.is_file() and digest(path) == expected:
            continue
        print(f"Baixando {path.name}…", flush=True)
        with NamedTemporaryFile(dir=DIRECTORY, delete_on_close=False) as temp:
            with urlopen(f"{RELEASE}/{path.name}", timeout=120) as source:
                copyfileobj(source, temp)
            temp.close()
            download = Path(temp.name)
            if digest(download) != expected:
                raise ValueError(f"Arquivo inválido: {path.name}")
            download.replace(path)

    speed = config("KOKORO_SPEED", default=1.0, cast=float)
    for text in FIXED_PROMPTS:
        path = prompt_path(text, speed)
        if path.is_file():
            continue
        with NamedTemporaryFile(dir=DIRECTORY, delete_on_close=False) as temp:
            temp.writelines(synthesize(text, speed))
            temp.close()
            Path(temp.name).replace(path)


if __name__ == "__main__":
    prepare()
