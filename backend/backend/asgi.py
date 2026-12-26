"""Serve as chamadas Pipecat e as rotas Django no mesmo processo ASGI."""

import os

from django.conf import settings
from django.contrib.staticfiles.handlers import ASGIStaticFilesHandler
from django.core.asgi import get_asgi_application
from django.db import DatabaseError, connection
from fastapi import FastAPI, Response

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "backend.settings")
# O nível DEBUG do Pipecat inclui as transcrições das falas.
os.environ.setdefault("LOGURU_LEVEL", "WARNING")
django_app = get_asgi_application()

from plans.voice import router  # noqa: E402 - os modelos exigem o Django inicializado

application = FastAPI(openapi_url=None, docs_url=None, redoc_url=None)
application.include_router(router)


@application.get("/healthz")
def health():
    """Sonda interna do Docker, sem sessão Clerk nem chamadas ao provedor de IA."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except DatabaseError:
        return Response(status_code=503)
    finally:
        connection.close()
    return Response(status_code=204)


application.mount("/", ASGIStaticFilesHandler(django_app) if settings.DEBUG else django_app)
