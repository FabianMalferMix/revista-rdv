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
"""

import logging
from contextvars import ContextVar
from dataclasses import dataclass
from functools import partial

from django.core.files.storage import FileSystemStorage
from django.db import transaction

logger = logging.getLogger(__name__)

# Lo que lleva escrito la petición en curso; None fuera de una petición.
_written = ContextVar("written_files", default=None)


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


class DiscardUncommittedFilesMiddleware:
    """Al terminar la petición, borra lo que escribió un guardado que se deshizo."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        written = []
        token = _written.set(written)
        try:
            return self.get_response(request)
        finally:
            _written.reset(token)
            if written:
                if transaction.get_connection().in_atomic_block:
                    transaction.on_commit(partial(_discard_uncommitted, written))
                else:
                    _discard_uncommitted(written)


def _discard_uncommitted(written):
    discarded = 0
    for entry in written:
        # Lo que ya no está lo borró o lo movió quien lo escribió: la copia sin metadatos de una
        # imagen ocupa el lugar del original.
        if entry.committed or not entry.storage.exists(entry.name):
            continue
        try:
            entry.storage.delete(entry.name)
        except Exception:
            logger.exception(
                "No se pudo borrar un archivo de un guardado que se deshizo",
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
