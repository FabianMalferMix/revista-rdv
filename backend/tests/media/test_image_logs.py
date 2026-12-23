"""Los registros de las imágenes de «Recursos» no llevan el nombre de su archivo.

El nombre de una imagen lo pone quien la sube, y puede llevar el nombre de una persona o delatar
algo que aún no se publica. Lo que lleva un registro sale al log JSON de producción y a Sentry: el
ERROR, como evento; los WARNING, como migas del siguiente error. Por eso cada registro de una imagen
dice el número del recurso, si ya existe, la carpeta y la causa (la clase y el errno del error), y
no el nombre ni el texto del error, que lo repite con la ruta entera.
"""

import errno
import json
import logging
import os
import re

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from apps.media.models import ImageCleanupError, MediaAsset
from apps.media.services import process_image
from tests.factories import image_bytes
from tests.log_outputs import outputs

pytestmark = pytest.mark.django_db

# El nombre que le pone a su foto quien la sube: el de la persona retratada.
PHOTO = "retrato-de-ana-perez.jpg"
CHOSEN = PHOTO.removesuffix(".jpg")
ENOENT = "errno 2 (ENOENT"


def _photo(**fields):
    """La foto de un recital subida a «Recursos», ya limpia de metadatos, sin sus copias."""
    return MediaAsset.objects.create(
        file=SimpleUploadedFile(PHOTO, image_bytes(size=(1200, 800))), alt_text="Retrato", **fields
    )


def _folder(asset):
    """La carpeta de la foto, que fija el `upload_to` del campo y no quien la sube."""
    folder = asset.file.name.removesuffix(f"/{PHOTO}")
    assert re.fullmatch(r"assets/\d{4}/\d{2}", folder), f"control: la foto es {asset.file.name}"
    return folder


def _messages_without_the_name(records, code, level):
    """Los mensajes de `code`, tras comprobar que hay alguno, su nivel, que ninguno lleva la traza y
    que ningún registro trae el nombre de la foto, en ninguna de las formas en que sale."""
    found = [record for record in records if getattr(record, "event", None) == code]
    assert found, f"control: no hay ningún registro de {code}"
    for record in found:
        assert record.levelno == level, (
            f"{code} se registró como {record.levelname}, y config/events.py lo declara "
            f"{logging.getLevelName(level)}."
        )
        assert record.exc_info is None, (
            f"El registro de {code} lleva la traza, y la de un error con el archivo cita su ruta "
            "entera, con el nombre que le puso quien subió la imagen: la recibirían el log JSON y "
            "Sentry. La causa va con config.undeleted_files.cause(), que da la clase y el errno "
            "sin la ruta."
        )
    for each in records:
        for where, text in outputs(each).items():
            assert CHOSEN not in text, (
                f"{where} de un registro de {each.name} trae el nombre de la foto («{CHOSEN}»), que "
                "le puso quien la subió y puede llevar el de una persona: saldría al log JSON y a "
                "Sentry. El registro dice el número del recurso, la carpeta "
                "(config.undeleted_files.folder()) y la causa, sin el texto del error."
            )
    return [record.getMessage() for record in found]


def _assert_says(message, *parts):
    """El mensaje dice cada una de `parts`: lo que quien opera necesita para seguir."""
    missing = [part for part in parts if part not in message]
    assert not missing, f"El registro dice «{message}», y le falta {missing}."


def test_an_image_that_cannot_be_read_logs_its_asset_and_folder_not_its_name(caplog):
    """Si la imagen de un recurso ya no se puede leer, porque su archivo falta del disco, el WARNING
    dice el recurso, la carpeta y la causa, y nada del nombre que le puso quien la subió: ni en el
    mensaje ni en las líneas del log. El texto del error lo trae con la ruta entera, así que
    tampoco va."""
    asset = _photo()
    os.remove(asset.file.path)
    # Sin el color del borde, process_image abre el archivo para medirlo.
    MediaAsset.objects.filter(pk=asset.pk).update(border_color="", derivatives={})
    caplog.set_level(logging.WARNING)

    assert process_image(asset.pk) is False

    (message,) = _messages_without_the_name(
        caplog.records, "media.image_unreadable", logging.WARNING
    )
    _assert_says(message, f"recurso {asset.pk}", _folder(asset), ENOENT)


def test_a_copy_that_cannot_be_encoded_logs_its_asset_and_width_not_its_name(caplog, monkeypatch):
    """Si una copia de la imagen no se puede codificar, el WARNING dice el formato, el ancho de la
    copia, el recurso y la causa, y no el nombre de la copia, que sale del que le puso a la foto
    quien la subió. El control: la causa es la del codificador."""
    asset = _photo()
    save = Image.Image.save

    def encoder_fails(image, fp, format=None, **params):
        if format == "JPEG":
            raise OSError("encoder error -2 when writing image file")
        return save(image, fp, format=format, **params)

    monkeypatch.setattr(Image.Image, "save", encoder_fails)
    caplog.set_level(logging.WARNING)

    process_image(asset.pk)

    messages = _messages_without_the_name(
        caplog.records, "media.derivative_not_encoded", logging.WARNING
    )
    for message in messages:
        _assert_says(message, "en JPEG", f"recurso {asset.pk}", "OSError sin errno")
        assert re.search(r"la copia de \d+ px", message), f"El registro dice «{message}»."


def test_a_published_image_that_cannot_be_cleaned_logs_its_asset_and_folder_not_its_name(caplog):
    """Si una imagen ya publicada no se puede limpiar de metadatos, porque su archivo falta del
    disco, el WARNING dice el recurso, la carpeta y la causa, y nada del nombre que le puso quien
    la subió."""
    # Leída de la base, como la lee la tarea: la instancia que la subió guarda el archivo subido.
    asset = MediaAsset.objects.get(pk=_photo().pk)
    os.remove(asset.file.path)
    caplog.set_level(logging.WARNING)

    assert asset.strip_metadata() is False

    (message,) = _messages_without_the_name(
        caplog.records, "media.image_not_cleaned", logging.WARNING
    )
    _assert_says(message, f"recurso {asset.pk}", _folder(asset), ENOENT)


def test_an_upload_that_cannot_be_cleaned_logs_its_folder_and_cause_not_its_name(
    caplog, monkeypatch, sentry_events
):
    """Si la foto recién subida no se puede reescribir sin metadatos, porque el disco se llena al
    reemplazar el original, el ERROR dice la carpeta, la causa, en qué línea saltó y que no se
    guardó. No trae el nombre que le puso quien la subía, ni la traza, que lo repite con la ruta,
    ni en el log ni en el evento de Sentry. Tampoco el número de la fila, que la transacción
    deshace: llevaría a buscar en el panel un recurso que no existe."""

    def disk_full(src, dst):
        raise OSError(errno.ENOSPC, os.strerror(errno.ENOSPC), dst)

    monkeypatch.setattr(os, "replace", disk_full)

    with pytest.raises(ImageCleanupError) as rejected:
        MediaAsset.objects.create(
            file=SimpleUploadedFile(PHOTO, image_bytes(size=(600, 400), gps=True)),
            alt_text="Retrato",
        )

    (message,) = _messages_without_the_name(
        caplog.records, "media.upload_not_cleaned", logging.ERROR
    )
    _assert_says(message, "errno 28 (ENOSPC", "No se guardó ni se publica")
    assert re.search(r"a la carpeta assets/\d{4}/\d{2} ", message), f"El registro dice «{message}»."
    assert re.search(r", en \S+\.py:\d+ \(disk_full\)\.", message), (
        f"El registro dice «{message}», y no en qué línea saltó el error: sin la traza, es lo que "
        "distingue el disco, Pillow o un fallo del código (_raised_at, en apps/media/models.py)."
    )
    assert "recurso" not in message, (
        f"El registro dice «{message}»: no puede nombrar la fila, que la transacción deshace."
    )
    assert CHOSEN not in str(rejected.value) and rejected.value.__cause__ is None, (
        "ImageCleanupError lleva el nombre de la foto, en su texto o en el error encadenado: una "
        "traza que la alcanzara lo llevaría al log."
    )
    events = sentry_events()
    assert [event["tags"].get("event") for event in events] == ["media.upload_not_cleaned"], (
        "control: el ERROR llega a Sentry como un evento, con su código"
    )
    assert CHOSEN not in json.dumps(events, default=str), (
        "El evento de Sentry trae el nombre de la foto, que le puso quien la subía: el registro "
        "no tiene que llevarlo, ni en su mensaje ni en sus campos."
    )
