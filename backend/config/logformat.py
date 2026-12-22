"""Formateadores de logs, sin dependencias externas.

En producción, JSON, una línea por registro, para que un colector (Loki, CloudWatch, etc.) los
agregue y los consulte; el código de un aviso o de un error (config/events.py) sale como campo
`event`. En desarrollo, texto plano legible, con ese código entre corchetes.
"""

import copy
import json
import logging

from config.redaction import redact_text, unformattable_message


def _redact(value):
    """Redacta las cadenas de un campo extra, también dentro de diccionarios y listas.

    Celery adjunta a cada «Task … received» y a cada fallo un extra `data` con los
    argumentos de la tarea y, en un fallo, la excepción y su traza: un token o una dirección
    dentro de esa estructura saldrían en claro si solo se redactaran los extras de tipo cadena.
    """
    if isinstance(value, str):
        return redact_text(value)
    if isinstance(value, dict):
        return {_redact(key): _redact(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set, frozenset)):
        return [_redact(item) for item in value]
    return value


def _serializa_redactado(obj):
    """`default` de json.dumps: pasa a texto y redacta de camino.

    Es la última barrera. `django.request` adjunta el WSGIRequest ENTERO como campo extra,
    y su repr() lleva la ruta cruda —con el token del boletín— aunque el mensaje ya venga
    redactado por `RedactTokensFilter`, que solo alcanza `record.msg`. Sin esta barrera,
    un 404 sobre /novedades/baja/<token>/ dejaría en el log:

        "message": "Not Found: /novedades/baja/<redactado>/"      <- redactado
        "request": "<WSGIRequest: GET '/novedades/baja/TOKEN/'>"  <- en claro

    Solo hace falta en producción: en desarrollo el formateador es `plain`, que no emite
    los campos extra.
    """
    return redact_text(str(obj))


class PlainFormatter(logging.Formatter):
    """El texto de desarrollo: el código de un aviso o de un error, si lo lleva, va entre
    corchetes delante del mensaje."""

    def formatMessage(self, record):
        event = getattr(record, "event", None)
        if event:
            # Una copia: los demás handlers reciben el registro tal cual.
            record = copy.copy(record)
            record.message = f"[{event}] {record.message}"
        return super().formatMessage(record)


class JsonFormatter(logging.Formatter):
    def format(self, record):
        # Redactado también aquí, y no solo en el filtro: así la garantía no depende de que
        # quien añada un handler recuerde engancharle `redact_tokens` (gunicorn no lo lleva).
        # Si el mensaje no se puede formatear, sale el aviso: si `format` fallara, el handler
        # escribiría en stderr la plantilla y los argumentos sin redactar.
        try:
            message = record.getMessage()
        except Exception:  # noqa: BLE001 - la línea sale igual, con el aviso en vez del mensaje
            message = unformattable_message(record)
        data = {
            "time": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "logger": record.name,
            "message": redact_text(message),
        }
        if record.exc_info:
            # Una traza puede citar la ruta (p. ej. en el marco de la vista) o la dirección
            # que rechazó el servidor de correo.
            data["exc_info"] = redact_text(self.formatException(record.exc_info))
        # Campos extra pasados con logger.info(..., extra={...}).
        standard = logging.LogRecord("", 0, "", 0, "", (), None).__dict__
        for key, value in record.__dict__.items():
            if key not in standard and key not in ("message", "asctime"):
                data[key] = _redact(value)
        return json.dumps(data, ensure_ascii=False, default=_serializa_redactado)
