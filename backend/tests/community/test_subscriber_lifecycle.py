"""El ciclo de vida del suscriptor.

Una dirección es una sola fila, aunque llegue con otra caja o con espacios, y la confirmación
no se reenvía antes de diez minutos, salvo que el broker no tomara el correo anterior. La baja
anula el enlace de confirmación pendiente, y quien vuelve después tiene que confirmar otra vez.
"""

from datetime import timedelta

import pytest
from bs4 import BeautifulSoup
from django.contrib.messages import get_messages
from django.core import mail
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from apps.community import services
from apps.community.models import NewsletterSubscriber
from apps.community.views import ALTA_NEUTRA

pytestmark = pytest.mark.django_db
S = NewsletterSubscriber.Status


def _notices(response):
    """Los avisos que la respuesta deja para la página siguiente."""
    return [str(message) for message in get_messages(response.wsgi_request)]


def test_two_signups_with_different_case_leave_one_row(client):
    """Una dirección es una sola fila, aunque llegue con otras mayúsculas o con espacios: se guarda
    normalizada. Si no, la misma persona estaría dos veces en la lista, y darse de baja desde un
    correo la dejaría apuntada en la otra fila."""
    for email in ("Ana@Correo.cl", "  ana@correo.CL "):
        response = client.post(reverse("community:subscribe"), {"email": email, "apodo": ""})
        assert response.status_code == 302
    assert list(NewsletterSubscriber.objects.values_list("email", flat=True)) == ["ana@correo.cl"]


def test_the_confirmation_is_not_resent_within_ten_minutes(django_capture_on_commit_callbacks):
    """Repetir el alta antes de diez minutos no manda otro correo, aunque responde lo mismo que la
    primera vez; pasado ese plazo, sí lo manda. Así el formulario no sirve para llenar de correos
    de confirmación el buzón de otra persona."""

    def signup():
        # Cada alta llega sin las cookies de la anterior, como la de otra persona: se compara lo
        # que responde el sitio, y no los avisos que arrastra el navegador.
        with django_capture_on_commit_callbacks(execute=True):
            response = Client().post(
                reverse("community:subscribe"), {"email": "z@example.com", "apodo": ""}
            )
        return response

    first, second = signup(), signup()
    assert len(mail.outbox) == 1
    # La misma respuesta: la misma redirección, con el mismo aviso. Si cambiara para quien ya
    # está pendiente, cualquiera sabría qué direcciones están en la lista.
    assert first.status_code == second.status_code == 302
    assert first["Location"] == second["Location"]
    assert _notices(first) == _notices(second) == [ALTA_NEUTRA]
    NewsletterSubscriber.objects.update(confirm_token_at=timezone.now() - timedelta(minutes=11))
    signup()
    assert len(mail.outbox) == 2


@pytest.mark.django_db(transaction=True)
def test_a_signup_whose_email_was_not_queued_goes_out_when_repeated(client, broker):
    """Si el broker no tomó el correo de un alta, repetirla antes de diez minutos lo manda: el tope
    de reenvío solo cuenta un correo que se encoló. Si contara el que no salió, quien repite el alta
    porque no le llegó nada se quedaría sin correo, sin saberlo. El control: tras un alta cuyo
    correo sí se encoló, repetirla no manda otro. Las cuatro respuestas dicen lo mismo, también la
    del broker caído: el formulario no dice qué direcciones están en la lista."""

    def signup(email):
        response = client.post(
            reverse("community:subscribe"), {"email": email, "apodo": ""}, follow=True
        )
        page = BeautifulSoup(response.content, "html.parser")
        return [notice.get_text(strip=True) for notice in page.select(".mensajes .flash")]

    broker.down = True
    notices = [signup("ana@example.com")]
    broker.down = False
    notices += [signup("berta@example.com"), signup("ana@example.com"), signup("berta@example.com")]

    sent = [message.to for message in mail.outbox]
    assert sent == [["berta@example.com"], ["ana@example.com"]], (
        f"Correos enviados: {sent}. El reintento de ana, cuyo primer correo no tomó el broker, "
        "tiene que mandarlo, y el de berta, cuyo correo sí se encoló, no: el tope de reenvío "
        "cuenta solo el correo que se encoló. Lo deciden services.subscribe y "
        "services.send_confirmation, que borra la fecha del enlace que no salió."
    )
    assert notices == [[ALTA_NEUTRA]] * 4, (
        f"Avisos de las cuatro altas: {notices}. Todas responden ALTA_NEUTRA (apps/community/"
        "views.py), también con el broker caído: un aviso distinto diría qué direcciones están "
        "en la lista."
    )


@pytest.mark.django_db(transaction=True)
def test_a_failed_enqueue_leaves_a_newer_link_working(client, broker):
    """Si otra alta de la misma dirección pidió un enlace nuevo y su correo salió mientras el de
    la primera no lograba encolarse, el enlace que salió sigue confirmando: el fallo solo anula
    el enlace que no salió. Si anulara el otro, quien abre el correo que sí recibió leería
    «Enlace no válido o expirado»."""
    first = services.subscribe("ana@example.com")
    second = NewsletterSubscriber.objects.get(pk=first.pk)
    second.request_confirmation()
    assert services.send_confirmation(second)
    assert len(mail.outbox) == 1  # control: el correo con el enlace nuevo salió
    broker.down = True
    assert not services.send_confirmation(first)

    link = reverse("community:confirm", args=[second.confirm_token])
    assert client.post(link).status_code == 200, (
        "El enlace del correo que sí salió dejó de confirmar tras el fallo de otra alta: "
        "services.send_confirmation solo puede anular el enlace que no se encoló (filtra por su "
        "confirm_token)."
    )
    assert NewsletterSubscriber.objects.get(pk=first.pk).status == S.CONFIRMED


def test_unsubscribing_voids_a_pending_confirmation_link(client):
    """Darse de baja anula el enlace de confirmación pendiente, que pasa a dar 404. Si siguiera
    valiendo, el correo de confirmación que quedó en el buzón volvería a apuntar en la lista a quien
    pidió salir."""
    sub = services.subscribe("anula@example.com")
    link = reverse("community:confirm", args=[sub.confirm_token])
    assert client.get(link).status_code == 200
    sub.unsubscribe()
    assert client.get(link).status_code == 404


def test_coming_back_after_unsubscribing_requires_confirming_again():
    """Quien se dio de baja y vuelve a suscribirse queda pendiente, sin la fecha de su confirmación
    anterior: tiene que confirmar otra vez. Si no, bastaría escribir su correo en el formulario para
    volver a apuntar, sin su permiso, a quien pidió salir."""
    sub = services.subscribe("regresa@example.com")
    sub.confirm()
    sub.unsubscribe()
    sub = services.subscribe("regresa@example.com")
    assert sub.status == S.PENDING
    assert sub.confirmed_at is None
