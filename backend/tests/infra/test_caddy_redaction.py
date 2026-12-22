"""El filtro de logs de Caddy cubre todas las rutas con token del URLconf.

Caddy no puede preguntarle a Django qué rutas llevan un token: su filtro es una expresión
escrita en el Caddyfile. Esta prueba la ata al URLconf. Si se renombra una ruta del boletín
o se añade otra con token, falla hasta que el Caddyfile la cubra, en la URI y en las dos
cabeceras que repiten la URL de la página, en el log de errores y en el de acceso.

El Caddyfile está fuera de la imagen: la prueba corre en el CI, con el repositorio entero.
"""

import re

import pytest
from django.conf import settings

from config.redaction import token_route_prefixes
from tests.factories import INVENTED_TOKEN

CADDYFILE = settings.BASE_DIR.parent / "infra" / "caddy" / "Caddyfile"
FIELDS = ("request>uri", "request>headers>Referer", "request>headers>Hx-Current-Url")
_FILTER = re.compile(r'^\s*(request>\S+) regexp "([^"]+)" "([^"]+)"\s*$', re.M)


def _filters():
    if not CADDYFILE.exists():
        pytest.skip("el Caddyfile no está en este árbol")
    return _FILTER.findall(CADDYFILE.read_text(encoding="utf-8"))


def test_each_log_redacts_the_uri_and_both_headers():
    """Los dos logs de Caddy, el de errores y el de acceso, tapan el token en la URI y en las dos
    cabeceras que repiten la URL de la página, `Referer` y `Hx-Current-Url`. Sin uno de esos
    filtros, ese log guardaría en claro tokens con los que dar de baja a quien se suscribió."""
    fields = [field for field, _, _ in _filters()]
    # Dos logs: el de errores (global) y el de acceso del sitio.
    assert sorted(fields) == sorted(FIELDS * 2)


@pytest.mark.parametrize("prefix", token_route_prefixes())
def test_every_token_route_is_redacted_by_caddy(prefix):
    """Los filtros de Caddy son expresiones escritas a mano, y cada uno tapa el token de toda ruta
    que lo lleva según el URLconf. Renombrar una ruta del boletín o añadir otra con token hace
    fallar esto hasta que el Caddyfile la cubra, en vez de dejar su token en claro en los logs."""
    for field, pattern, replacement in _filters():
        # La sintaxis de estas expresiones es la misma en Go y en Python, salvo $1.
        redacted = re.sub(
            pattern, replacement.replace("$1", r"\1"), f"https://x{prefix}{INVENTED_TOKEN}/"
        )
        assert INVENTED_TOKEN not in redacted, (field, prefix)
        assert "<redactado>" in redacted
