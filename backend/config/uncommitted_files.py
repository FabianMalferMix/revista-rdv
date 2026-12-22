"""Lo que escribe un guardado que se deshace no se queda en el disco.

Django escribe el archivo de un `FileField` antes que la fila que lo nombra, al preparar el INSERT
o el UPDATE. Si después la transacción se deshace (una consulta que pasa de `statement_timeout`,
otra parte del formulario que falla), la fila desaparece y el archivo queda en el volumen sin dueño,
y en cada respaldo; si es el adjunto de un envío, ninguna petición de supresión llega a él.

Mientras dura una petición, el almacenamiento anota cada archivo que escribe y lo da por bueno
cuando confirma la transacción en la que lo escribió (`transaction.on_commit`). Al terminar la
petición, el middleware borra los que no se confirmaron. Si la petición corre dentro de una
transacción que no abrió ella (la de una prueba), lo decide cuando esa confirma.

Fuera de una transacción no hay nada que deshacer: lo escrito se da por bueno al escribirse. Por eso
un guardado que escribe un archivo va en `transaction.atomic()`, como los del panel. Fuera de una
petición (una tarea, un comando) no se anota nada.

Un archivo que el almacenamiento no deja borrar se anota con el campo que lo escribió, y la purga
semanal lo vuelve a intentar (config/undeleted_files.py). El campo sale de las filas que la petición
fue a guardar: tras un guardado que se deshizo, la fila sigue nombrando el archivo que escribió.
"""

import logging
from contextvars import ContextVar
from dataclasses import dataclass
from functools import partial

from django.core.files.storage import FileSystemStorage
from django.db import transaction
from django.db.models import FileField

from config import undeleted_files

logger = logging.getLogger(__name__)

# Lo que lleva escrito la petición en curso; None fuera de una petición.
_written = ContextVar("written_files", default=None)
# Las filas con archivos que la petición en curso fue a guardar; None fuera de una petición.
_saving = ContextVar("rows_being_saved", default=None)


@dataclass
class _Written:
    storage: FileSystemStorage
    name: str
    committed: bool = False

    def commit(self):
        self.committed = True


class TransactionalFileSystemStorage(FileSystemStorage):
    """El almacenamiento de lo que se sube: en una petición, anota cada archivo que escribe."""

    def _save(self, name, content):
        name = super()._save(name, content)
        written = _written.get()
        if written is not None:
            entry = _Written(self, name)
            written.append(entry)
            transaction.on_commit(entry.commit)
        return name


def note_saving(sender, instance, **kwargs):
    """Receptor de `pre_save` (lo conecta apps/media/filecleanup.py para cada modelo con archivos):
    en una petición, anota la fila que se va a guardar."""
    saving = _saving.get()
    if saving is not None:
        saving.append(instance)


class DiscardUncommittedFilesMiddleware:
    """Al terminar la petición, borra lo que escribió un guardado que se deshizo."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        written, saving = [], []
        tokens = _written.set(written), _saving.set(saving)
        try:
            return self.get_response(request)
        finally:
            _written.reset(tokens[0])
            _saving.reset(tokens[1])
            if written:
                discard = partial(_discard_uncommitted, written, saving)
                if transaction.get_connection().in_atomic_block:
                    transaction.on_commit(discard)
                else:
                    discard()


def _field_of(entry, saving):
    """El campo que escribió el archivo, `app.Modelo.campo`: el de la fila que lo nombra entre las
    que la petición fue a guardar. None si ninguna lo nombra."""
    for instance in saving:
        for field in instance._meta.concrete_fields:
            if not isinstance(field, FileField):
                continue
            fieldfile = getattr(instance, field.attname)
            if fieldfile.name == entry.name and fieldfile.storage == entry.storage:
                return f"{instance._meta.label}.{field.name}"
    return None


def _discard_uncommitted(written, saving):
    discarded = 0
    for entry in written:
        # Lo que ya no está lo borró o lo movió quien lo escribió: la copia sin metadatos de una
        # imagen ocupa el lugar del original.
        if entry.committed or not entry.storage.exists(entry.name):
            continue
        try:
            entry.storage.delete(entry.name)
        except Exception as exc:  # noqa: BLE001 - los demás archivos se borran igual
            field = _field_of(entry, saving)
            if field is None:
                next_step = undeleted_files.not_recorded("no se sabe qué campo lo escribió")
            else:
                next_step = undeleted_files.record(field, entry.name)
            logger.error(
                "No se pudo borrar un archivo que escribió un guardado que se deshizo (%s), en la "
                "carpeta %s: %s. %s",
                field or "campo desconocido",
                undeleted_files.folder(entry.name),
                undeleted_files.cause(exc),
                next_step,
                extra={"event": "files.rollback_cleanup_failed"},
            )
        else:
            discarded += 1
    if discarded:
        # Sin los nombres: el de un adjunto lo puso quien envió la propuesta.
        logger.warning(
            "Se borraron los archivos que escribió un guardado que se deshizo (%d)",
            discarded,
            extra={"event": "files.rollback_cleaned"},
        )
