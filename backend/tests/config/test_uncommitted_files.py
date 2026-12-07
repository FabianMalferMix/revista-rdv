"""Un guardado que falla no deja archivos sin dueño.

El archivo se escribe antes que la fila que lo nombra: si después la transacción se deshace, se
borra al terminar la petición (config/uncommitted_files.py). Aquí falla una consulta del guardado,
como la que PostgreSQL cancela al pasar de `statement_timeout`, después de que el archivo ya está
en el disco: la copia de una imagen de otro sitio, una imagen subida al panel y el adjunto de un
envío. Cada prueba repite después el mismo guardado sin el fallo, que deja la fila y su archivo.

Son transaccionales: dentro de la transacción de una prueba, nada confirma ni se deshace de verdad.
"""

import logging

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import OperationalError, connection
from django.urls import reverse

from apps.content.models import Article
from apps.media.models import MediaAsset
from apps.submissions.models import Submission
from config.uncommitted_files import TransactionalFileSystemStorage
from tests.factories import admin_form_fields, image_bytes, make_article
from tests.remote_sites import response

pytestmark = pytest.mark.django_db(transaction=True)

FOTO = "https://fotos.example/ensayo.jpg"
DISCARDED = "Se borraron los archivos que escribió un guardado que se deshizo (1)"


@pytest.fixture
def written(monkeypatch):
    """Lo que escribe el almacenamiento durante la prueba, como (almacenamiento, nombre)."""
    names = []
    save = TransactionalFileSystemStorage._save

    def spy(storage, name, content):
        name = save(storage, name, content)
        names.append((storage, name))
        return name

    monkeypatch.setattr(TransactionalFileSystemStorage, "_save", spy)
    return names


@pytest.fixture
def client(client):
    """El panel y el formulario contestan con un 500, como en producción."""
    client.raise_request_exception = False
    return client


def _times_out(statement):
    """Para `connection.execute_wrapper`: la consulta que empieza por `statement` falla como la
    que PostgreSQL cancela al pasar de `statement_timeout`."""

    def wrapper(execute, sql, params, many, context):
        if sql.startswith(statement):
            raise OperationalError("canceling statement due to statement timeout")
        return execute(sql, params, many, context)

    return wrapper


def _still_there(written):
    return [name for storage, name in written if storage.exists(name)]


def test_a_text_whose_save_fails_after_copying_its_images_leaves_no_copy(
    client, editor, remote_sites, written
):
    remote_sites.serve(FOTO, response(image_bytes(), headers={"Content-Type": "image/jpeg"}))
    article = make_article(title="Antes", owner=editor)
    url = reverse("admin:content_article_change", args=[article.pk])
    client.force_login(editor)
    data = admin_form_fields(client.get(url).content, "article_form")
    data.update(title="Después", body=f'<p>Texto.</p><img src="{FOTO}" alt="Foto del ensayo">')

    with connection.execute_wrapper(_times_out('UPDATE "content_article"')):
        answer = client.post(url, data)

    assert answer.status_code == 500
    assert [target for _, target, _ in remote_sites.requests] == ["/ensayo.jpg"]
    assert written, "control: la copia se escribió antes de que fallara el guardado"
    assert _still_there(written) == []
    assert not MediaAsset.objects.exists()
    assert Article.objects.get(pk=article.pk).title == "Antes"

    written.clear()
    assert client.post(url, data).status_code == 302
    (copy,) = MediaAsset.objects.all()
    assert copy.file.name in _still_there(written)
    assert Article.objects.get(pk=article.pk).body.count(copy.file.url) == 1


def test_an_image_whose_upload_fails_leaves_no_file(client, editor, written):
    url = reverse("admin:media_mediaasset_add")
    client.force_login(editor)
    data = admin_form_fields(client.get(url).content, "mediaasset_form")

    def upload():
        photo = SimpleUploadedFile("ensayo.jpg", image_bytes(), content_type="image/jpeg")
        return {**data, "alt_text": "Foto del ensayo", "file": photo}

    with connection.execute_wrapper(_times_out('INSERT INTO "media_mediaasset"')):
        answer = client.post(url, upload())

    assert answer.status_code == 500
    assert written, "control: la imagen se escribió antes de que fallara el guardado"
    assert _still_there(written) == []
    assert not MediaAsset.objects.exists()

    written.clear()
    assert client.post(url, upload()).status_code == 302
    (image,) = MediaAsset.objects.all()
    assert image.file.name in _still_there(written)


def test_a_submission_that_is_not_saved_leaves_no_attachment(client, written, caplog):
    url = reverse("submissions:submit")

    def submission():
        return {
            "author_name": "Ana",
            "author_email": "ana@example.com",
            "type": "resena",
            "title": "Mi propuesta",
            "body": "cuerpo",
            "apodo": "",
            "file": SimpleUploadedFile("poemas-de-ana.txt", b"Un poema."),
        }

    with connection.execute_wrapper(_times_out('INSERT INTO "submissions_submission"')):
        answer = client.post(url, submission())

    assert answer.status_code == 500
    assert written, "control: el adjunto se escribió antes de que fallara el guardado"
    assert _still_there(written) == []
    assert not Submission.objects.exists()
    # El registro dice cuántos se borraron, sin el nombre que puso quien envía.
    logged = [(record.levelno, record.getMessage()) for record in caplog.records]
    assert (logging.WARNING, DISCARDED) in logged
    assert not [message for _, message in logged if "poemas-de-ana" in message]

    written.clear()
    assert client.post(url, submission()).status_code == 302
    (sent,) = Submission.objects.all()
    assert sent.file.name in _still_there(written)
    with sent.file.open("rb") as attachment:
        assert attachment.read() == b"Un poema."
