"""Lo que falla de verdad se ve como un error: llega a Sentry, y el log dice qué.

Lo esperado y manejado (un servicio caído, que la página ya resuelve) va como WARNING de una
línea; lo inesperado, como ERROR con su traza, que es lo que Sentry convierte en un evento:
un WARNING no le llega como evento, y con traza solo ensucia el log. El buscador no convierte
un error de programación en «sin resultados». Un archivo que no se puede borrar va como ERROR sin
traza, porque la traza citaría su ruta (tests/config/test_undeleted_files.py).
"""

import pytest
from django.core.files.storage import FileSystemStorage
from django.db import OperationalError, ProgrammingError
from django.urls import reverse

from apps.media.models import UndeletedFile
from config import cache as resilient
from tests.factories import make_image

pytestmark = pytest.mark.django_db


def _search(client, monkeypatch, error):
    def broken(*args, **kwargs):
        raise error

    monkeypatch.setattr("apps.site.views.coincidencias_por_nombre", broken)
    client.raise_request_exception = False
    return client.get(reverse("site:search"), {"q": "umbral"})


def test_a_programming_error_in_search_reaches_sentry_as_an_error(
    sentry_events, client, monkeypatch
):
    """Un error de programación en el buscador no se disfraza de «sin resultados»: responde un 500 y
    llega a Sentry como error, con su tipo. Si se tragara, el buscador dejaría de encontrar nada sin
    que nadie del equipo se enterara."""
    response = _search(client, monkeypatch, ProgrammingError('column "titulo" does not exist'))
    assert response.status_code == 500
    events = sentry_events()
    assert events and {event["level"] for event in events} == {"error"}
    assert "ProgrammingError" in {e["exception"]["values"][-1]["type"] for e in events}


def test_a_dropped_connection_in_search_shows_no_results_and_is_an_error(
    sentry_events, client, monkeypatch
):
    """Una conexión caída en mitad de la búsqueda deja a quien busca una página sin resultados, y no
    un 500, y a Sentry le llega un solo evento de error con su tipo: la página sigue en pie y el
    equipo se entera de la caída."""
    response = _search(client, monkeypatch, OperationalError("server closed the connection"))
    assert response.status_code == 200
    (event,) = sentry_events()
    assert event["level"] == "error"
    assert event["exception"]["values"][-1]["type"] == "OperationalError"


def test_the_cache_reports_one_error_per_interval(monkeypatch, caplog):
    """Con Redis caído, la caché responde como una vacía, y el primer fallo del intervalo va como
    ERROR con su traza, que llega a Sentry; los siguientes, como un WARNING de una línea: el equipo
    se entera de la caída sin que cada visita gaste la cuota de Sentry."""
    monkeypatch.setattr(resilient._error_due, "last", None)
    store = resilient.ResilientRedisCache("redis://127.0.0.1:1/0", {})
    assert store.get("clave", "por defecto") == "por defecto"
    assert store.get("clave") is None
    records = [r for r in caplog.records if r.name == "config.cache"]
    assert [(r.levelname, bool(r.exc_info)) for r in records] == [
        ("ERROR", True),
        ("WARNING", False),
    ]


def test_a_file_that_cannot_be_deleted_is_an_error_naming_its_row(
    monkeypatch, caplog, django_capture_on_commit_callbacks
):
    """Si el disco no deja borrar el archivo de una imagen borrada, el fallo va como ERROR, que
    llega a Sentry, y nombra la fila, y el archivo queda anotado para que la purga lo vuelva a
    intentar: seguiría servido en /media/, y sin el aviso nadie arreglaría el disco, ni sin la
    anotación sabría cuál quitar."""
    asset = make_image("huerfana")
    pk, name = asset.pk, asset.file.name

    def refuse(self, name):
        raise OSError("disco de solo lectura")

    monkeypatch.setattr(FileSystemStorage, "delete", refuse)
    with django_capture_on_commit_callbacks(execute=True):
        asset.delete()
    records = [r for r in caplog.records if r.name == "apps.media.filecleanup"]
    assert records and all(r.levelname == "ERROR" and not r.exc_info for r in records), (
        "El fallo al borrar el archivo no llegó como ERROR sin traza: un WARNING no llega a Sentry, "
        "y la traza citaría la ruta del archivo. Regístralo con logger.error, sin exc_info."
    )
    assert all(f"de media.MediaAsset pk={pk}," in r.getMessage() for r in records), (
        f"El ERROR no nombra la fila (media.MediaAsset pk={pk}): nadie sabría de qué era el archivo."
    )
    assert UndeletedFile.objects.filter(field="media.MediaAsset.file", name=name).exists(), (
        "El archivo que no se pudo borrar no quedó anotado: la purga no volvería a intentarlo. Lo "
        "anota config.undeleted_files.record(), desde apps/media/filecleanup.py."
    )
