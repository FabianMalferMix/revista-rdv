"""Las cifras del dossier y las de la trayectoria. La cifra grande, de cartel, es la del dossier
(`.dossier-cifras`); `.stats-strip` es la tira de cifras de la trayectoria, cifras de dato. La
portada no lleva cifras.
"""

from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from tests import css
from tests.factories import make_event, soup


def test_la_cifra_grande_solo_esta_en_el_dossier():
    """Ninguna regla puede agrandar el <strong> de una tira de cifras fuera del dossier. Si
    la regla del número grande pasara a `.stats-strip strong`, /trayectoria/ mostraría
    cifras de cartel sin que nadie lo hubiera pedido. En el dossier sí: es lo primero que
    busca un jurado.
    """
    grandes = [
        regla.selector
        for regla in css.rules()
        if "strong" in regla.selector
        and ("stats" in regla.selector or "cifras" in regla.selector)
        and any(css.px_range(tam)[1] > 24 for tam in regla.values("font-size"))
    ]
    assert grandes == [".dossier-cifras strong"], (
        f"la cifra grande tiene que estar en el dossier y solo ahí: {grandes}"
    )


@pytest.mark.django_db
def test_la_trayectoria_conserva_su_tira_y_el_dossier_tiene_sus_cifras(client):
    """La trayectoria rotula sus cifras como dato, en su tira; el dossier, con número grande, y
    ninguna lleva la lista de la otra, que heredaría su tamaño."""
    make_event(starts_at=timezone.now() - timedelta(days=10))  # una actividad hecha que contar
    trayectoria = soup(client, reverse("agenda:trayectoria"))
    dossier = soup(client, reverse("showcase:dossier"))
    assert trayectoria.select(".stats-strip li"), "la trayectoria no usa la tira de cifras"
    assert dossier.select(".dossier-cifras li"), "el dossier no enseña sus cifras"
    assert trayectoria.select(".dossier-cifras") == []
    assert dossier.select(".stats-strip") == []
