"""La guarda de red de la suite (`_no_network`, backend/conftest.py): ninguna prueba sale a la red
por el descargador de imágenes de otro sitio (config/remote_fetch.py), tampoco la que deshace sus
propios cambios a media prueba con `monkeypatch.undo()`.
"""

import pytest

from config import remote_fetch

# Un nombre que no resuelve nunca (RFC 6761): si la guarda faltara, la consulta no llegaría a
# ningún sitio de verdad.
NOWHERE = "sitio.invalid"


def _blocked():
    """Si el descargador sigue sin poder resolver nombres: la guarda hace fallar la prueba."""
    try:
        remote_fetch._getaddrinfo(NOWHERE, 443)
    except pytest.fail.Exception as exc:
        return "intentó salir a la red" in str(exc)
    except OSError:
        return False
    return False


def test_undoing_its_own_changes_mid_test_does_not_open_the_network(monkeypatch):
    """Una prueba que deshace sus cambios a media prueba con `monkeypatch.undo()` no apaga la guarda
    de red: el descargador sigue sin poder resolver nombres. Si la apagara, el resto de esa prueba
    podría salir a internet sin que nadie se enterara. El control: antes del `undo`, la guarda ya
    estaba puesta."""
    assert _blocked(), "control: la guarda de red está puesta al empezar la prueba"
    monkeypatch.setenv("UNA_PRUEBA", "su propio cambio")

    monkeypatch.undo()

    assert _blocked(), (
        "Tras monkeypatch.undo(), el descargador ya puede resolver nombres: la guarda de red "
        "(_no_network, backend/conftest.py) se deshizo con los cambios de la prueba. Ponla con su "
        "propio pytest.MonkeyPatch.context(), y no con el monkeypatch que comparte con la prueba."
    )
