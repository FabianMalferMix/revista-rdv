"""Integridad del consentimiento del doble opt-in."""

from datetime import timedelta

import pytest
from django.conf import settings
from django.core import mail
from django.urls import reverse
from django.utils import timezone

from apps.community import models
from apps.community.models import CONFIRM_TOKEN_TTL, NewsletterSubscriber
from apps.community.tasks import send_confirmation_email
from apps.community.views import ALTA_NEUTRA
from tests.factories import make_pending_subscriber, soup

pytestmark = pytest.mark.django_db
S = NewsletterSubscriber.Status
# ── Los escáneres de correo no pueden confirmar ───────────


def test_un_get_no_confirma_la_suscripcion(client):
    """Un GET no confirma: los escáneres de enlaces y las pasarelas antivirus visitan por GET
    todo lo que llega en un mensaje, y si el GET confirmara, el doble opt-in no probaría nada."""
    sub = make_pending_subscriber()
    resp = client.get(reverse("community:confirm", args=[sub.confirm_token]))
    assert resp.status_code == 200  # muestra el botón…
    sub.refresh_from_db()
    assert sub.status == S.PENDING  # …pero no confirma


def test_un_get_no_da_de_baja(client):
    """Un GET al enlace de baja enseña el botón «Darme de baja» y no da de baja; el POST del botón,
    sí. Los escáneres de enlaces de los clientes de correo visitan por GET todo lo que llega en un
    mensaje: si el GET diera de baja, darían de baja a quien no lo pidió."""
    sub = make_pending_subscriber(status=S.CONFIRMED)
    url = reverse("community:unsubscribe", args=[sub.token])
    form = soup(client, url).select_one("form[method=post]")
    assert form["action"] == url  # muestra el botón…
    assert form.button.get_text(strip=True) == "Darme de baja"
    sub.refresh_from_db()
    assert sub.status == S.CONFIRMED  # …pero no da de baja
    client.post(url)
    sub.refresh_from_db()
    assert sub.status == S.UNSUBSCRIBED  # control: el botón sí


def test_el_correo_anuncia_el_un_clic():
    """El correo de confirmación lleva `List-Unsubscribe`, con la dirección completa de la baja, y
    `List-Unsubscribe-Post` (RFC 8058), para que el cliente de correo ofrezca darse de baja en un
    clic. Sin la segunda, el cliente visitaría la dirección por GET, que no da de baja."""
    sub = make_pending_subscriber()
    send_confirmation_email(sub.pk)
    cabeceras = mail.outbox[0].extra_headers
    baja = f"{settings.SITE_URL}{reverse('community:unsubscribe', args=[sub.token])}"
    assert cabeceras["List-Unsubscribe"] == f"<{baja}>"
    assert cabeceras["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click"


# ── Caducidad y un solo uso ───────────────────────────────


def test_el_enlace_de_confirmacion_caduca(client):
    """Pasado `CONFIRM_TOKEN_TTL`, el enlace de confirmación da 404 y la suscripción sigue
    pendiente. Si no caducara, quien tenga un correo viejo o reenviado podría confirmar en cualquier
    momento la suscripción de esa persona."""
    sub = make_pending_subscriber(
        confirm_token_at=timezone.now() - CONFIRM_TOKEN_TTL - timedelta(minutes=1)
    )
    resp = client.post(reverse("community:confirm", args=[sub.confirm_token]))
    assert resp.status_code == 404
    sub.refresh_from_db()
    assert sub.status == S.PENDING


def test_the_expired_link_page_states_the_real_lifetime(client, monkeypatch):
    """La página del enlace caducado dice cuánto vale un enlace: lo que fija CONFIRM_TOKEN_TTL,
    el mismo plazo que decide si caducó. No dice otra causa: un enlace ya usado no llega a esta
    página, porque da 404 (test_el_token_de_confirmacion_es_de_un_solo_uso)."""
    monkeypatch.setattr(models, "CONFIRM_TOKEN_TTL", timedelta(hours=72))
    now = timezone.now()
    old = make_pending_subscriber(confirm_token_at=now - timedelta(hours=80))
    recent = make_pending_subscriber(confirm_token_at=now - timedelta(hours=60))
    expired = soup(client, reverse("community:confirm", args=[old.confirm_token]))
    assert "caducan a las 72 horas. Vuelve a suscribirte" in expired.select_one(".dek").get_text()
    # Control: con 60 horas, el otro enlace aún vale (con 48 ya habría caducado).
    valid = soup(client, reverse("community:confirm", args=[recent.confirm_token]))
    assert valid.select_one("form .btn").get_text(strip=True) == "Confirmar mi suscripción"


def test_el_token_de_confirmacion_es_de_un_solo_uso(client):
    """El token de confirmación se gasta al confirmar: el mismo enlace, usado otra vez, da 404. Así
    deja de ser una credencial en cuanto cumplió su función, aunque el correo se reenvíe o el enlace
    quede copiado en otra parte."""
    sub = make_pending_subscriber()
    token = sub.confirm_token
    assert client.post(reverse("community:confirm", args=[token])).status_code == 200
    # Reutilizar el enlace ya no vale: el token se consumió.
    assert client.post(reverse("community:confirm", args=[token])).status_code == 404


def test_el_enlace_de_baja_no_caduca_nunca(client):
    """Un enlace de baja que deja de funcionar es un problema legal, no una mejora."""
    sub = make_pending_subscriber(
        status=S.CONFIRMED, confirm_token_at=timezone.now() - timedelta(days=900)
    )
    sub.created_at = timezone.now() - timedelta(days=900)
    sub.save()
    resp = client.post(reverse("community:unsubscribe", args=[sub.token]))
    assert resp.status_code == 200
    sub.refresh_from_db()
    assert sub.status == S.UNSUBSCRIBED


def test_reintentar_el_alta_emite_un_token_de_confirmacion_nuevo(client):
    """Pasado el tope de reenvío, repetir el alta da un token de confirmación nuevo y deja el de
    baja como estaba. El de baja vale de por vida: si cambiara, dejarían de servir los enlaces de
    baja de los correos que esa persona ya recibió."""
    # Pasado el tope de reenvío (dentro de él, el alta repetida no reenvía nada).
    sub = make_pending_subscriber(confirm_token_at=timezone.now() - timedelta(minutes=11))
    primero, baja = sub.confirm_token, sub.token
    client.post(reverse("community:subscribe"), {"email": sub.email, "apodo": ""})
    sub.refresh_from_db()
    assert sub.confirm_token != primero
    assert sub.token == baja, "el token de baja debe permanecer estable"


# ── Sin oráculo de pertenencia ────────────────────────────


def test_el_alta_no_revela_si_la_direccion_ya_estaba_suscrita(client):
    """El alta responde lo mismo a una dirección suscrita y a una nueva: un mensaje distinto
    («Ya estabas suscrito/a») dejaría a cualquiera comprobar si una dirección concreta está en
    la lista."""
    NewsletterSubscriber.objects.create(email="conocida@example.com", status=S.CONFIRMED, token="t")

    def _mensaje(email):
        resp = client.post(
            reverse("community:subscribe"), {"email": email, "apodo": ""}, follow=True
        )
        return resp.content

    ya_suscrita = _mensaje("conocida@example.com")
    nueva = _mensaje("desconocida@example.com")
    assert b"Ya estabas" not in ya_suscrita
    # El texto visible es idéntico en ambos casos.
    marca = "Si la dirección es válida".encode()
    assert marca in ya_suscrita and marca in nueva


def test_el_honeypot_tambien_responde_igual(client, django_capture_on_commit_callbacks):
    """Un bot no debe distinguirse por la respuesta."""
    with django_capture_on_commit_callbacks(execute=True):
        resp = client.post(
            reverse("community:subscribe"),
            {"email": "bot@example.com", "apodo": "soy-bot"},
            follow=True,
        )
    assert "Si la dirección es válida".encode() in resp.content
    assert ALTA_NEUTRA in resp.content.decode()  # la misma respuesta que las demás ramas
    assert not NewsletterSubscriber.objects.filter(email="bot@example.com").exists()
    assert len(mail.outbox) == 0
