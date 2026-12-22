"""Los archivos que no se pudieron borrar: qué dice de ellos el registro, su anotación y su reintento.

Cuando el almacenamiento no deja borrar un archivo que ya no es de nadie, el de una fila borrada o
reemplazada (apps/media/filecleanup.py) o el que escribió un guardado que se deshizo
(config/uncommitted_files.py), el registro dice de qué fila o de qué campo era, su carpeta y la
causa: la clase del error y su `errno`. No dice el nombre, que en un adjunto puso quien envió la
propuesta, ni lleva la traza, que lo repite con la ruta entera. El nombre se anota en la base, en
`media.UndeletedFile`, y la purga semanal (`purge_stale_data`) vuelve a intentar el borrado.
"""

import errno
import logging
import os
import posixpath
from collections import Counter

from django.apps import apps

logger = logging.getLogger(__name__)

# Cómo se arregla, en el registro de un archivo que no se pudo borrar: casi siempre es el volumen.
CHECK_VOLUME = "Revisa los permisos del volumen de los medios y si quedó en solo lectura."
RETRY = (
    "La purga de los lunes lo vuelve a intentar; para no esperar, córrela en el contenedor web: "
    "python manage.py purge_stale_data."
)


def folder(name):
    """La carpeta del archivo, que fija el `upload_to` de su campo (`submissions/2026/12`): de lo
    que puso quien lo subió, Django solo guarda la última parte del nombre."""
    return posixpath.dirname(name) or "."


def cause(exc):
    """Por qué falló, sin el texto de la excepción, que lleva la ruta: su clase y su `errno`."""
    number = exc.errno if isinstance(exc, OSError) else None
    if not isinstance(number, int):
        return f"{type(exc).__name__} sin errno"
    symbol = errno.errorcode.get(number, "?")
    return f"{type(exc).__name__} con errno {number} ({symbol}, {os.strerror(number)})"


def _model():
    return apps.get_model("media", "UndeletedFile")


def record(field, name):
    """Anota el archivo de `field` (`app.Modelo.campo`) para que la purga lo vuelva a intentar, y
    devuelve qué pasará con él, para el mensaje del registro."""
    try:
        _model().objects.get_or_create(field=field, name=name)
    except Exception as exc:  # noqa: BLE001 - quien llama lo registra, con la clase del error
        return f"{not_recorded(type(exc).__name__)} {CHECK_VOLUME}"
    return f"Quedó anotado. {CHECK_VOLUME} {RETRY}"


def not_recorded(reason):
    """Lo que dice el registro de un archivo que no se pudo anotar."""
    return (
        f"Tampoco se pudo anotar ({reason}): la purga no lo volverá a intentar, y la entrada de "
        "este código en docs/errores.md dice cómo encontrarlo."
    )


def pending():
    """Cuántos archivos anotados esperan a la purga."""
    return _model().objects.count()


def _storage(field):
    """El almacenamiento del campo de origen, `app.Modelo.campo`."""
    model, name = field.rsplit(".", 1)
    return apps.get_model(model)._meta.get_field(name).storage


def _tally(counter):
    return "; ".join(f"{key}: {count}" for key, count in counter.most_common())


def retry():
    """Vuelve a borrar los archivos anotados, y quita la anotación de los que ya no están. Si alguno
    sigue, lo registra con la cuenta y las causas, sin nombres. Devuelve cuántos se borraron y
    cuántos siguen."""
    deleted, fields, causes = 0, Counter(), Counter()
    for undeleted in _model().objects.order_by("pk"):
        try:
            storage = _storage(undeleted.field)
            storage.delete(undeleted.name)
            gone = not storage.exists(undeleted.name)
        except Exception as exc:  # noqa: BLE001 - uno que falla no frena a los demás
            reason = cause(exc)
        else:
            if gone:
                undeleted.delete()
                deleted += 1
                continue
            reason = "sigue en el disco tras borrarlo"
        fields[undeleted.field] += 1
        causes[reason] += 1
    left = fields.total()
    if left:
        logger.error(
            "Siguen sin borrar archivos anotados (%d). Por campo: %s. Por causa: %s. %s %s",
            left,
            _tally(fields),
            _tally(causes),
            CHECK_VOLUME,
            RETRY,
            extra={"event": "files.deletion_retry_failed"},
        )
    return deleted, left
