"""Los códigos de los avisos y los errores de operación del proyecto.

Cada `logger.warning`, `logger.error` y `logger.exception` de backend/apps y backend/config lleva
el suyo en `extra={"event": …}`, y no en el texto: así el mensaje puede cambiar sin romper una
búsqueda en el registro o en Sentry. El registro JSON lo saca como campo `event`, el de
desarrollo lo pone entre corchetes delante del mensaje y `sentry_before_send` lo copia a la
etiqueta `event`, que es por donde Sentry filtra.

Los códigos van en inglés, con la forma `<área>.<qué pasó>`, y nunca llevan datos de nadie. El
mensaje tampoco lleva lo que no se redacta: `config/redaction.py` tapa los tokens y las
direcciones de correo, y nada más, así que el nombre de un archivo que eligió quien lo subió no va
en el registro (config/undeleted_files.py). Los avisos de `/readyz/` tienen uno por comprobación,
`readyz.<nombre>`, con los nombres de `config.health.CHECKS`.

backend/tests/config/test_events.py rechaza una llamada sin código, o con uno que no está aquí o
con otro nivel.
"""

from logging import ERROR, WARNING
from typing import NamedTuple


class Event(NamedTuple):
    levels: tuple[int, ...]  # los niveles con que se registra: logger.exception es ERROR
    summary: str  # qué pasó, en una línea


EVENTS = {
    "content.image_not_copied": Event(
        (WARNING,),
        "Una imagen de otro sitio no se copió al guardar un texto desde el panel.",
    ),
    "content.image_copy_failed": Event(
        (ERROR,),
        "La copia de una imagen de otro sitio falló por un error inesperado.",
    ),
    "community.confirmation_not_queued": Event(
        (ERROR,),
        "El correo de confirmación de una suscripción no se pudo encolar.",
    ),
    "media.file_not_deleted": Event(
        (ERROR,),
        "El archivo de una fila borrada o reemplazada no se pudo borrar del almacenamiento: queda "
        "anotado, y la purga lo vuelve a intentar.",
    ),
    "media.image_unreadable": Event(
        (WARNING,),
        "Una imagen de la biblioteca no se pudo leer para medirla y hacer sus copias.",
    ),
    "media.derivative_not_encoded": Event(
        (WARNING,),
        "Una copia de una imagen no se pudo codificar en uno de sus formatos.",
    ),
    "media.upload_not_cleaned": Event(
        (ERROR,),
        "Una imagen recién subida no se pudo limpiar de sus metadatos: se borró sin publicarse.",
    ),
    "media.image_not_cleaned": Event(
        (WARNING,),
        "Una imagen de la biblioteca no se pudo limpiar de sus metadatos.",
    ),
    "media.derivatives_failed": Event(
        (ERROR,),
        "generate_image_derivatives no pudo procesar una imagen por un error inesperado.",
    ),
    "site.search_failed": Event(
        (ERROR,),
        "La búsqueda no pudo consultar la base y respondió sin resultados.",
    ),
    "submissions.attachment_missing": Event(
        (WARNING,),
        "El adjunto de una propuesta no está en el disco: su descarga da 404.",
    ),
    "submissions.purge_failed": Event(
        (ERROR,),
        "Una parte de la purga de los datos caducados falló.",
    ),
    "cache.unavailable": Event(
        (ERROR, WARNING),
        "La caché (Redis) no responde: el sitio sigue sin ella. Un ERROR cada cinco minutos, y "
        "entre medias, avisos.",
    ),
    "ratelimit.cache_unavailable": Event(
        (ERROR,),
        "La caché de los contadores no responde: las vistas con límite de tasa responden 503.",
    ),
    "clientip.bad_forwarded_for": Event(
        (WARNING,),
        "X-Forwarded-For no termina en una IP: cuenta la de la conexión.",
    ),
    "static.version_missing": Event(
        (WARNING,),
        "Falta un estático propio: las páginas salen sin el sufijo de versión.",
    ),
    "files.rollback_cleanup_failed": Event(
        (ERROR,),
        "Un archivo que escribió un guardado que se deshizo no se pudo borrar: queda anotado, y la "
        "purga lo vuelve a intentar.",
    ),
    "files.rollback_cleaned": Event(
        (WARNING,),
        "Se borraron los archivos que escribió un guardado que se deshizo.",
    ),
    "files.deletion_retry_failed": Event(
        (ERROR,),
        "La purga volvió a intentar borrar los archivos anotados, y alguno sigue en el disco.",
    ),
    "health.heartbeat_not_saved": Event(
        (WARNING,),
        "La tarea que publica lo programado no pudo guardar su latido en el broker.",
    ),
    "readyz.check_crashed": Event(
        (ERROR,),
        "Una comprobación de /readyz/ falló por un error inesperado.",
    ),
    "readyz.database": Event((WARNING,), "/readyz/: la base de datos no responde."),
    "readyz.broker": Event((WARNING,), "/readyz/: el broker (Redis) no responde."),
    "readyz.cache": Event((WARNING,), "/readyz/: la caché (Redis) no responde."),
    "readyz.heartbeat": Event(
        (WARNING,),
        "/readyz/: las tareas no dejan latido; beat o el worker no corren.",
    ),
    "readyz.scheduled": Event(
        (WARNING,),
        "/readyz/: hay piezas programadas vencidas sin publicar.",
    ),
    "readyz.migrations": Event((WARNING,), "/readyz/: hay migraciones sin aplicar."),
    "readyz.disk": Event(
        (WARNING,), "/readyz/: queda poco disco para los medios, o no se pudo medir."
    ),
    "envguard.weakened": Event(
        (WARNING,),
        "Producción arranca con defensas apagadas por DJANGO_ALLOW_WEAKENED.",
    ),
}
