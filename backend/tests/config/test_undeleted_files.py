"""Un archivo que no se puede borrar no deja su nombre en el registro, y la purga vuelve a
intentarlo (config/undeleted_files.py).

El nombre del adjunto de una propuesta lo puso quien la envió, y puede llevar su nombre o su RUT. Si
el disco no deja borrar un archivo, al borrar su fila (apps/media/filecleanup.py) o al deshacerse el
guardado que lo escribió (config/uncommitted_files.py), el ERROR dice de qué fila o de qué campo
era, su carpeta y la causa, y no el nombre ni la traza, que lo repite con la ruta entera: lo que
lleva el registro sale al log JSON de producción y a Sentry. El nombre queda anotado en la base, y
la purga semanal vuelve a intentar el borrado.

Las que pasan por el formulario o por la purga son transaccionales, como las de
tests/config/test_uncommitted_files.py: el borrado ocurre al confirmar.
"""

import contextlib
import errno
import json
import logging
import os
import re

import pytest
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import OperationalError, connection, transaction
from django.http import HttpResponse
from django.urls import reverse

from apps.media.models import UndeletedFile
from apps.submissions.models import Submission
from config.logformat import JsonFormatter, PlainFormatter
from config.uncommitted_files import (
    DiscardUncommittedFilesMiddleware,
    TransactionalFileSystemStorage,
)
from tests.factories import make_submission

# El nombre que le da a su adjunto quien envía una propuesta: el suyo y su RUT.
ATTACHMENT = "poemas-de-ana-perez-rut-12345678-9.txt"
CHOSEN = ATTACHMENT.removesuffix(".txt")
FIELD = "submissions.Submission.file"
EACCES = "errno 13 (EACCES"


def _refuse(monkeypatch, storage):
    """El almacenamiento no deja borrar, como un volumen sin permisos, y la excepción cita la ruta
    entera, como la del sistema. Se cambia en la instancia, que es la que usan el borrado y la
    purga."""

    def delete(name):
        raise PermissionError(errno.EACCES, os.strerror(errno.EACCES), storage.path(name))

    monkeypatch.setattr(storage, "delete", delete)


def _repair(monkeypatch, storage):
    """El disco vuelve a dejar borrar: sin el cambio de `_refuse`, el almacenamiento borra como
    siempre. Solo se quita ese cambio, y no los de las demás fixtures."""
    monkeypatch.delattr(storage, "delete")


def _outputs(record):
    """Lo que sale de un registro: su mensaje, la línea JSON del log de producción, la del log de
    desarrollo y la de un formateador que añade la traza, si la lleva."""
    return {
        "el mensaje": record.getMessage(),
        "la línea JSON": JsonFormatter().format(record),
        "la línea de desarrollo": PlainFormatter().format(record),
        "el texto con la traza": logging.Formatter().format(record),
    }


def _message_without_the_name(records, code):
    """El mensaje del ERROR de `code`, tras comprobar que no lleva traza y que ningún registro trae
    el nombre del adjunto."""
    found = [record for record in records if getattr(record, "event", None) == code]
    assert len(found) == 1, f"control: se esperaba un registro de {code}, y hay {len(found)}"
    (record,) = found
    assert record.levelno == logging.ERROR, (
        f"{code} se registró como {record.levelname}, y config/events.py lo declara ERROR: así "
        "llega a Sentry. Regístralo con logger.error."
    )
    assert record.exc_info is None and record.stack_info is None, (
        f"El registro de {code} lleva la traza, y la de un borrado que falla cita la ruta entera "
        "del archivo, con el nombre que le puso quien envió la propuesta: la recibirían el log JSON "
        "y Sentry. Regístralo con logger.error, sin exc_info, y la causa con "
        "config.undeleted_files.cause(), que da la clase y el errno sin la ruta."
    )
    for each in records:
        for where, text in _outputs(each).items():
            assert CHOSEN not in text, (
                f"{where} de un registro de {each.name} trae el nombre del adjunto («{CHOSEN}»), "
                "que eligió quien envió la propuesta y puede llevar su nombre o su RUT: saldría al "
                "log JSON y a Sentry. El registro dice la fila o el campo, la carpeta "
                "(config.undeleted_files.folder()) y la causa; el nombre va solo a la anotación."
            )
    return record.getMessage()


def _the_note():
    """La anotación del adjunto que no se pudo borrar, tras comprobar que es la única."""
    notes = list(UndeletedFile.objects.all())
    assert len(notes) == 1, (
        f"Tras el fallo hay {len(notes)} anotaciones, y se esperaba la del adjunto: sin ella, la "
        "purga no sabría que tiene que volver a borrarlo. La escribe config.undeleted_files.record(), "
        "con el campo que escribió el archivo, desde apps/media/filecleanup.py y "
        "config/uncommitted_files.py."
    )
    return notes[0]


def _assert_says(message, *expected):
    """El control positivo: el mensaje dice de dónde era el archivo y por qué no se borró."""
    for text in expected:
        assert text in message, (
            f"El mensaje no dice «{text}»: sin la fila o el campo, la carpeta y el errno, nadie "
            f"sabría qué arreglar. Mensaje: {message}"
        )


def _times_out(statement):
    """Para `connection.execute_wrapper`: la consulta que empieza por `statement` falla como la que
    PostgreSQL cancela al pasar de `statement_timeout`."""

    def wrapper(execute, sql, params, many, context):
        if sql.startswith(statement):
            raise OperationalError("canceling statement due to statement timeout")
        return execute(sql, params, many, context)

    return wrapper


def _submission_form():
    return {
        "author_name": "Ana Pérez",
        "author_email": "ana@example.com",
        "type": "poesia",
        "title": "Mi propuesta",
        "body": "Un poema.",
        "apodo": "",
        "file": SimpleUploadedFile(ATTACHMENT, b"Un poema."),
    }


def _row_deleted(monkeypatch, client):
    """Una propuesta borrada cuyo adjunto el disco no deja borrar. Devuelve su almacenamiento."""
    submission = make_submission(file=SimpleUploadedFile(ATTACHMENT, b"Un poema."))
    storage = submission.file.storage
    _refuse(monkeypatch, storage)
    submission.delete()
    return storage


def _save_undone(monkeypatch, client):
    """Una propuesta del formulario que no se guarda, y cuyo adjunto, ya escrito, el disco no deja
    borrar. Devuelve su almacenamiento."""
    storage = Submission._meta.get_field("file").storage
    _refuse(monkeypatch, storage)
    client.raise_request_exception = False
    with connection.execute_wrapper(_times_out('INSERT INTO "submissions_submission"')):
        assert client.post(reverse("submissions:submit"), _submission_form()).status_code == 500
    assert not Submission.objects.exists(), "control: la propuesta no se guardó"
    return storage


@pytest.mark.django_db
def test_an_attachment_that_cannot_be_deleted_logs_its_row_and_folder_not_its_name(
    monkeypatch, caplog, sentry_events, django_capture_on_commit_callbacks
):
    """Si el disco no deja borrar el adjunto de una propuesta borrada, el ERROR dice la fila, la
    carpeta y el errno, y nada del nombre que le puso quien la envió: ni en el mensaje, ni en la
    traza, ni en la línea JSON ni en el evento de Sentry. Si lo llevara, su nombre o su RUT
    quedarían en el log y en Sentry, adonde no llega ninguna petición de supresión."""
    submission = make_submission(file=SimpleUploadedFile(ATTACHMENT, b"Un poema."))
    pk, storage, name = submission.pk, submission.file.storage, submission.file.name
    folder = name.removesuffix(f"/{ATTACHMENT}")
    assert re.fullmatch(r"submissions/\d{4}/\d{2}", folder), f"control: el adjunto es {name}"
    _refuse(monkeypatch, storage)

    with django_capture_on_commit_callbacks(execute=True):
        submission.delete()

    assert storage.exists(name), "control: el adjunto sigue en el disco"
    message = _message_without_the_name(caplog.records, "media.file_not_deleted")
    _assert_says(message, f"submissions.Submission pk={pk}", folder, EACCES)
    events = sentry_events()
    assert [event["tags"].get("event") for event in events] == ["media.file_not_deleted"], (
        "control: el ERROR llega a Sentry como un evento, con su código"
    )
    assert CHOSEN not in json.dumps(events, default=str), (
        "El evento de Sentry trae el nombre del adjunto, que eligió quien envió la propuesta: "
        "el registro no tiene que llevarlo, ni en su mensaje ni en sus campos."
    )


@pytest.mark.django_db(transaction=True)
def test_an_attachment_left_by_an_undone_save_logs_its_field_and_folder_not_its_name(
    client, monkeypatch, caplog
):
    """Si se deshace el guardado de una propuesta enviada desde el formulario y el disco no deja
    borrar el adjunto que ya escribió, el ERROR dice el campo, la carpeta y el errno, y nada del
    nombre, ni en la traza: lo enviaría a Sentry. Y el adjunto queda anotado con su campo, que es lo
    que le dice a la purga dónde buscarlo."""
    storage = _save_undone(monkeypatch, client)

    undeleted = _the_note()
    assert undeleted.field == FIELD, (
        f"La anotación dice que el adjunto es de {undeleted.field}, y lo escribió {FIELD}: la purga "
        "lo buscaría en otro almacenamiento. El campo sale de la fila que nombra el archivo "
        "(config.uncommitted_files._field_of)."
    )
    assert storage.exists(undeleted.name), "control: el adjunto sigue en el disco"
    message = _message_without_the_name(caplog.records, "files.rollback_cleanup_failed")
    _assert_says(message, FIELD, undeleted.name.removesuffix(f"/{ATTACHMENT}"), EACCES)


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize("failure", [_row_deleted, _save_undone], ids=["borrado", "deshecho"])
def test_the_purge_deletes_the_noted_file_once_the_disk_lets_it(failure, client, monkeypatch):
    """Tras el fallo, el adjunto queda anotado con su campo y su nombre, y con el disco arreglado,
    la purga semanal lo borra y quita la anotación. Sin ella, el adjunto se quedaría en el disco y
    en cada respaldo sin que nadie supiera cuál es, y una petición de supresión no se cumpliría."""
    storage = failure(monkeypatch, client)
    undeleted = _the_note()
    assert (undeleted.field, undeleted.name.rpartition("/")[2]) == (FIELD, ATTACHMENT), (
        f"La anotación es de {undeleted.field}, y se esperaba la del adjunto de {FIELD}: la purga "
        "no encontraría el archivo."
    )
    assert storage.exists(undeleted.name), "control: el adjunto sigue en el disco"

    _repair(monkeypatch, storage)
    call_command("purge_stale_data", verbosity=0)

    assert not storage.exists(undeleted.name), "la purga no borró el adjunto anotado"
    assert not UndeletedFile.objects.exists(), "la purga borró el adjunto y dejó su anotación"


@pytest.mark.django_db(transaction=True)
def test_a_purge_that_still_cannot_delete_keeps_the_note_and_counts_it_without_names(
    client, monkeypatch, caplog
):
    """Si el disco sigue sin dejar borrar, la purga conserva el adjunto y su anotación, registra un
    ERROR con su código, cuántos quedan, de qué campo y por qué, sin el nombre, y termina con error:
    el equipo lo ve cada semana en Sentry hasta arreglar el disco, y el nombre no sale del sistema."""
    storage = _row_deleted(monkeypatch, client)
    undeleted = _the_note()
    caplog.clear()

    with pytest.raises(CommandError, match="1 archivos sin borrar") as failed:
        call_command("purge_stale_data", verbosity=0)

    assert CHOSEN not in str(failed.value), f"El error de la purga trae el nombre: {failed.value}"
    assert storage.exists(undeleted.name), "control: el adjunto sigue en el disco"
    assert list(UndeletedFile.objects.all()) == [undeleted], (
        "La purga quitó la anotación de un adjunto que sigue en el disco: nadie volvería a "
        "intentarlo. Solo se quita cuando el archivo ya no está."
    )
    message = _message_without_the_name(caplog.records, "files.deletion_retry_failed")
    _assert_says(message, "Siguen sin borrar archivos anotados (1)", f"{FIELD}: 1", EACCES)


@pytest.mark.django_db(transaction=True)
def test_a_file_that_no_field_wrote_is_not_noted_and_still_leaves_no_name(rf, monkeypatch, caplog):
    """Un archivo que una petición escribió sin un campo de archivo, y que no se pudo borrar al
    deshacerse su guardado, no se anota, porque la purga no sabría en qué almacenamiento buscarlo:
    el ERROR dice que no se anotó, y tampoco entonces trae el nombre."""
    storage = TransactionalFileSystemStorage()
    _refuse(monkeypatch, storage)
    written = []

    def view(request):
        with contextlib.suppress(RuntimeError), transaction.atomic():
            written.append(storage.save(f"assets/{ATTACHMENT}", ContentFile(b"Un poema.")))
            raise RuntimeError("el guardado se deshace")
        return HttpResponse()

    DiscardUncommittedFilesMiddleware(view)(rf.get("/"))

    assert written and storage.exists(written[0]), "control: el archivo se escribió y sigue"
    assert not UndeletedFile.objects.exists(), (
        "Se anotó un archivo que no escribió ningún campo: la purga lo buscaría en el "
        "almacenamiento de un campo que no es el suyo. Sin campo, el registro dice que no se anotó."
    )
    message = _message_without_the_name(caplog.records, "files.rollback_cleanup_failed")
    _assert_says(message, "campo desconocido", "Tampoco se pudo anotar", "assets", EACCES)
