"""Ningún campo del log JSON deja pasar el token del boletín, ni siquiera los extra.

`RedactTokensFilter` redacta `record.msg` y ahí se detiene. Pero `JsonFormatter` serializa
además todos los atributos extra del registro, y `django.request` adjunta el WSGIRequest
entero: su repr() lleva la ruta cruda. Si el formateador no los redactara, en un 404 sobre un
enlace de baja el log saldría con el mensaje redactado y el token en claro dos campos más
allá.

Los tokens de baja son permanentes y valen por sí solos: quien lea el log puede dar de baja
a cualquiera.
"""

import json
import logging
import sys

import pytest
from django.urls import reverse

from config.logformat import JsonFormatter
from tests.factories import INVENTED_TOKEN

# La ruta sale del URLconf, como la redacción: si se renombra, la prueba la sigue.
RUTA = reverse("community:unsubscribe", args=[INVENTED_TOKEN])


class _PeticionFalsa:
    """Imita lo único que importa del WSGIRequest: que su repr() cite la ruta."""

    def __repr__(self):
        return f"<WSGIRequest: GET '{RUTA}'>"


def _formatea(**extra):
    registro = logging.LogRecord(
        name="django.request",
        level=logging.WARNING,
        pathname=__file__,
        lineno=1,
        msg="Not Found: %s",
        args=(RUTA,),
        exc_info=None,
    )
    for clave, valor in extra.items():
        setattr(registro, clave, valor)
    return json.loads(JsonFormatter().format(registro))


def test_el_mensaje_va_redactado():
    """El formateador JSON tapa el token del mensaje por su cuenta, sin el filtro de la consola, que
    un handler puede no llevar (gunicorn no lo lleva): el 404 de un enlace de baja sale con
    `<redactado>`. Con el token en claro, quien lea el log podría dar de baja a esa persona."""
    assert _formatea()["message"] == f"Not Found: {RUTA.replace(INVENTED_TOKEN, '<redactado>')}"


def test_el_objeto_request_no_filtra_el_token():
    """El caso real: `django.request` pasa `extra={'request': <WSGIRequest ...>}`."""
    salida = _formatea(request=_PeticionFalsa(), status_code=404)
    assert INVENTED_TOKEN not in json.dumps(salida)
    assert "<redactado>" in salida["request"]


def test_un_extra_de_texto_tampoco():
    """Un campo extra de texto que lleva la ruta de baja sale con el token tapado: el formateador
    redacta cada campo, no solo el mensaje. Si no, el token saldría en claro un campo más allá del
    mensaje redactado."""
    salida = _formatea(ruta_original=RUTA)
    assert "<redactado>" in salida["ruta_original"]  # control: el dato sale, tapado
    assert INVENTED_TOKEN not in json.dumps(salida)


def test_la_traza_tampoco():
    """La traza de una excepción que cita la ruta de baja sale con el token tapado. La traza repite
    el texto de la excepción: sin redactarla, el token llegaría en claro al log por el campo
    `exc_info`."""
    try:
        raise ValueError(f"fallo procesando {RUTA}")
    except ValueError:
        registro = logging.LogRecord(
            "django.request", logging.ERROR, __file__, 1, "boom", (), sys.exc_info()
        )
        salida = json.loads(JsonFormatter().format(registro))
    dumped = json.dumps(salida)
    assert "ValueError" in dumped and "<redactado>" in dumped  # control: la traza sale, tapada
    assert INVENTED_TOKEN not in dumped


def test_no_se_redacta_lo_que_no_es_un_token():
    """Contra-prueba: la redacción no debe morder rutas ajenas al boletín."""
    salida = _formatea(otra_ruta="/articulo/resena-la-casa-vacia/")
    assert salida["otra_ruta"] == "/articulo/resena-la-casa-vacia/"


@pytest.mark.parametrize("nombre", ["community:confirm", "community:unsubscribe"])
def test_ambas_rutas_del_boletin(nombre):
    """La petición adjunta sale redactada con las dos rutas que llevan un token, la de confirmar y
    la de darse de baja: con cualquiera de los dos tokens, quien lea el log podría confirmar o dar
    de baja una suscripción ajena."""
    ruta = reverse(nombre, args=["abc123"])
    salida = _formatea(request=type("R", (), {"__repr__": lambda s: f"<R: GET '{ruta}'>"})())
    # La ruta sale entera, con el token tapado, y del token no queda nada: una redacción que
    # tapara solo una parte también dejaría el marcador.
    redactada = ruta.replace("abc123", "<redactado>")
    assert salida["request"] == f"<R: GET '{redactada}'>"
    assert "abc123" not in json.dumps(salida)
