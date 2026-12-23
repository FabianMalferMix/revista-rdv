"""El panel respeta el consentimiento del boletín y el estado de los envíos.

El doble opt-in es la única prueba del consentimiento: el panel no deja marcar a nadie como
confirmado a mano ni cambiar el correo de quien se suscribió, y un alta desde el panel manda el
correo de confirmación. Si el broker no toma ese correo, el alta y el reenvío lo dicen, sin un
error 500. En los envíos, el
panel no reescribe lo que mandó la autora, resolver uno le pone la fecha de la que depende la
purga, y mover los que ya estaban en un estado no se anuncia como un éxito.
"""

import pytest
from django.contrib.admin.models import LogEntry
from django.core import mail
from django.test import Client
from django.urls import reverse

from apps.community.models import NewsletterSubscriber
from apps.submissions.models import Submission
from tests.factories import make_pending_subscriber, make_submission, soup

pytestmark = pytest.mark.django_db
S = NewsletterSubscriber.Status
SUBSCRIBERS = "/admin/community/newslettersubscriber/"
SUBMISSIONS = "/admin/submissions/submission/"


@pytest.fixture
def panel(client, editor):
    client.force_login(editor)
    return client


def test_the_panel_cannot_mark_a_subscriber_as_confirmed(panel):
    """En la ficha de un suscriptor, el estado no es un campo, un POST que lo pide confirmado lo
    deja pendiente y los tokens no se ven. El doble opt-in es la única prueba del consentimiento: si
    el equipo pudiera confirmar por su cuenta, la lista tendría personas que nunca lo dieron."""
    sub = make_pending_subscriber(email="ana@example.com")
    page = panel.get(f"{SUBSCRIBERS}{sub.pk}/change/").content.decode()
    assert "ana@example.com" in page  # control positivo: es la ficha de Ana
    assert 'name="status"' not in page
    assert sub.token not in page and sub.confirm_token not in page  # los tokens no se ven
    assert panel.post(f"{SUBSCRIBERS}{sub.pk}/change/", {"status": "confirmed"}).status_code == 302
    sub.refresh_from_db()
    assert sub.status == S.PENDING and sub.confirmed_at is None


def test_the_panel_cannot_change_a_subscribers_email(panel):
    """Con otro correo, el consentimiento pasaría a una persona que no lo dio: la ficha enseña el
    correo como texto, y uno distinto en el formulario no lo cambia. El alta sí lo pide."""
    sub = make_pending_subscriber(email="ana@example.com")
    change = f"{SUBSCRIBERS}{sub.pk}/change/"
    page = soup(panel, change)
    assert page.select_one("#newslettersubscriber_form input[name='email']") is None
    assert "ana@example.com" in [box.get_text(strip=True) for box in page.select(".readonly")]
    assert panel.post(change, {"email": "otra@example.com"}).status_code == 302
    sub.refresh_from_db()
    assert sub.email == "ana@example.com"
    add = soup(panel, f"{SUBSCRIBERS}add/")
    assert add.select_one("#newslettersubscriber_form input[name='email']") is not None


def test_adding_a_subscriber_by_hand_sends_the_confirmation(
    panel, django_capture_on_commit_callbacks
):
    """Un alta desde el panel pasa por el mismo doble opt-in que la del sitio: el correo se
    normaliza, la suscripción queda pendiente y la confirmación sale a esa dirección. Si no, el
    equipo podría apuntar en la lista a alguien que nunca dio su consentimiento."""
    with django_capture_on_commit_callbacks(execute=True):
        response = panel.post(f"{SUBSCRIBERS}add/", {"email": " Nuevo@Example.com "})
    assert response.status_code == 302
    sub = NewsletterSubscriber.objects.get()
    assert (sub.email, sub.status) == ("nuevo@example.com", S.PENDING)
    assert [message.to for message in mail.outbox] == [["nuevo@example.com"]]


NOT_SENT = (
    "No se pudo enviar la confirmación a ana@example.com: el broker (Redis) no respondió. Cuando "
    '/readyz/ dé "broker": true, márcala en la lista y elige «Reenviar la confirmación».'
)
NOT_RESENT = (
    "No se pudo reenviar la confirmación a 2 suscripciones: el broker (Redis) no respondió. "
    'Cuando /readyz/ dé "broker": true, repite la acción.'
)


def _notices(page):
    """Los avisos del panel, cada uno con su nivel: «info», «success», «warning» o «error»."""
    levels = [" ".join(item["class"]) for item in page.select("ul.messagelist li")]
    return list(zip(_messages(page), levels, strict=True))


def _assert_one_not_queued_error(sentry_events):
    """A Sentry llegó un evento, y es el error de la confirmación que no se encoló."""
    codes = [event.get("tags", {}).get("event") for event in sentry_events()]
    assert codes == ["community.confirmation_not_queued"], (
        f"Códigos de lo que llegó a Sentry: {codes}. Tiene que llegar un error con el código "
        "community.confirmation_not_queued, para que la operación sepa que un correo no salió: lo "
        "registra services.send_confirmation con logger.exception."
    )


@pytest.mark.django_db(transaction=True)
def test_adding_by_hand_with_the_broker_down_says_so_instead_of_failing(
    panel, broker, sentry_events
):
    """Con el broker caído, el alta a mano no termina en un error 500: la suscripción queda
    guardada y pendiente, y el panel dice que la confirmación no salió y cómo reenviarla cuando el
    broker vuelva, sin anunciar que se envió. El error llega a Sentry con su código, para que la
    operación lo atienda. El control: con el broker en pie, el alta dice que la envió y el correo
    sale."""
    panel.raise_request_exception = False  # un 500 llega como respuesta, a la aserción
    broker.down = True
    response = panel.post(f"{SUBSCRIBERS}add/", {"email": "ana@example.com"})
    assert response.status_code == 302, (
        f"El alta a mano respondió {response.status_code} con el broker caído: tiene que guardar "
        "y avisar. El panel la guarda dentro de una transacción, así que el correo se encola al "
        "confirmarla (NewsletterSubscriberAdmin.save_model, con transaction.on_commit)."
    )
    notices = _notices(soup(panel, SUBSCRIBERS))
    assert (NOT_SENT, "error") in notices, (
        f"Avisos tras el alta con el broker caído: {notices}. El panel tiene que decir, en rojo, "
        "que la confirmación no salió y cómo reenviarla (NewsletterSubscriberAdmin."
        "_send_confirmation)."
    )
    assert not [text for text, _ in notices if text.startswith("Se envió la confirmación")], (
        "El panel anunció que envió la confirmación, y el broker no la tomó: ese aviso solo sale "
        "si services.send_confirmation la encoló."
    )
    assert NewsletterSubscriber.objects.get(email="ana@example.com").status == S.PENDING
    assert mail.outbox == []
    _assert_one_not_queued_error(sentry_events)

    broker.down = False
    panel.post(f"{SUBSCRIBERS}add/", {"email": "berta@example.com"})
    notices = _notices(soup(panel, SUBSCRIBERS))
    assert ("Se envió la confirmación a berta@example.com.", "info") in notices, notices
    assert [message.to for message in mail.outbox] == [["berta@example.com"]]


@pytest.mark.django_db(transaction=True)
def test_resending_with_the_broker_down_says_how_many_did_not_get_it(panel, broker, sentry_events):
    """Con el broker caído, «Reenviar la confirmación» no termina en un error 500: el panel dice a
    cuántas suscripciones no se les pudo enviar y que se repita cuando /readyz/ dé el broker en
    pie, y el error llega a Sentry con su código. Tras el primer fallo no lo intenta con las
    demás: cada intento espera los reintentos de Celery, y con muchas la respuesta pasaría del
    plazo con que Caddy la espera. Con el broker de vuelta, repetir la acción manda los correos."""
    ana = make_pending_subscriber(email="ana@example.com")
    berta = make_pending_subscriber(email="berta@example.com")
    resend = {"action": "do_resend", "_selected_action": [ana.pk, berta.pk]}
    panel.raise_request_exception = False  # un 500 llega como respuesta, a la aserción

    broker.down = True
    response = panel.post(SUBSCRIBERS, resend)
    assert response.status_code == 302, (
        f"«Reenviar la confirmación» respondió {response.status_code} con el broker caído: tiene "
        "que avisar de cuántas no salieron (NewsletterSubscriberAdmin.do_resend)."
    )
    notices = _notices(soup(panel, SUBSCRIBERS))
    assert notices == [(NOT_RESENT, "error")], (
        f"Avisos tras el reenvío con el broker caído: {notices}. Tiene que haber uno, en rojo, "
        "con cuántas suscripciones se quedaron sin correo y cuándo repetir la acción "
        "(NewsletterSubscriberAdmin.do_resend)."
    )
    assert broker.attempts == 1, (
        f"Con el broker caído, la acción intentó encolar {broker.attempts} veces: tras el primer "
        "fallo no lo intenta con las demás, para que la respuesta no pase del plazo de Caddy."
    )
    assert mail.outbox == []
    _assert_one_not_queued_error(sentry_events)

    broker.down = False
    assert panel.post(SUBSCRIBERS, resend).status_code == 302
    assert _notices(soup(panel, SUBSCRIBERS)) == [
        ("Se reenvió la confirmación a 2 suscripciones pendientes.", "info")
    ]
    sent = sorted(message.to for message in mail.outbox)
    assert sent == [["ana@example.com"], ["berta@example.com"]]


@pytest.mark.django_db(transaction=True)
def test_resending_with_the_broker_down_keeps_the_link_already_sent(panel, broker):
    """Si «Reenviar la confirmación» no logra encolar el correo nuevo, la persona confirma con el
    enlace del correo que ya recibió: el reenvío que no salió no puede dejarla sin ninguno. El
    control: con el broker en pie, el reenvío le manda un enlace nuevo, y el anterior deja de
    valer."""
    ana = make_pending_subscriber(email="ana@example.com")
    berta = make_pending_subscriber(email="berta@example.com")
    before = {
        sub.email: reverse("community:confirm", args=[sub.confirm_token]) for sub in (ana, berta)
    }

    def resend(sub):
        response = panel.post(SUBSCRIBERS, {"action": "do_resend", "_selected_action": [sub.pk]})
        assert response.status_code == 302

    broker.down = True
    resend(ana)
    broker.down = False
    resend(berta)
    assert [message.to for message in mail.outbox] == [["berta@example.com"]]

    visitor = Client()
    response = visitor.post(before["ana@example.com"])
    assert response.status_code == 200, (
        f"El enlace que ana ya tenía respondió {response.status_code} tras un reenvío que el "
        "broker no tomó: tiene que seguir confirmando. NewsletterSubscriberAdmin.do_resend pide "
        "el enlace nuevo con request_confirmation, y services.send_confirmation devuelve el "
        "anterior si el correo no se encola."
    )
    assert NewsletterSubscriber.objects.get(pk=ana.pk).status == S.CONFIRMED
    # El control: con el broker en pie, el reenvío cambia el enlace y solo vale el último.
    assert visitor.post(before["berta@example.com"]).status_code == 404
    berta.refresh_from_db()
    latest = reverse("community:confirm", args=[berta.confirm_token])
    assert latest in mail.outbox[0].body
    assert visitor.post(latest).status_code == 200


def test_unsubscribing_from_the_panel_leaves_a_record(panel):
    """La baja que hace el equipo desde el panel deja la suscripción dada de baja y, en el
    historial, una entrada con el estado que tenía: el consentimiento de una persona no cambia en el
    panel sin dejar rastro."""
    sub = make_pending_subscriber(email="ana@example.com")
    sub.confirm()
    response = panel.post(SUBSCRIBERS, {"action": "do_unsubscribe", "_selected_action": [sub.pk]})
    assert response.status_code == 302
    sub.refresh_from_db()
    assert sub.status == S.UNSUBSCRIBED
    assert LogEntry.objects.get(object_id=str(sub.pk)).get_change_message() == (
        "Dado de baja (antes: Confirmado)."
    )


def test_the_panel_does_not_rewrite_what_the_author_sent(panel):
    """Lo que mandó la autora (su nombre, su correo, el título y el texto) y el estado del envío no
    son campos de la ficha, y un POST con otro correo no lo cambia; las notas del equipo sí se
    guardan. Así el envío sigue diciendo lo que ella mandó y adónde responderle."""
    submission = make_submission()
    page = panel.get(f"{SUBMISSIONS}{submission.pk}/change/").content.decode()
    for field in ("author_name", "author_email", "title", "body", "status"):
        assert f'name="{field}"' not in page
    assert 'name="notes"' in page  # control positivo: las notas del equipo sí se editan
    panel.post(
        f"{SUBMISSIONS}{submission.pk}/change/", {"author_email": "otra@example.com", "notes": "x"}
    )
    submission.refresh_from_db()
    assert submission.author_email == "ana@example.com" and submission.notes == "x"


def test_rejecting_from_the_panel_dates_it_and_records_the_previous_state(panel, editor):
    """Rechazar un envío desde el panel le pone la fecha de resolución, desde la que la purga cuenta
    el plazo para borrar los datos de su autora, lo deja a nombre de quien lo revisó y anota en el
    historial el estado anterior. Sin esa fecha, el envío no se purgaría nunca."""
    submission = make_submission()
    response = panel.post(
        SUBMISSIONS, {"action": "move_to_rejected", "_selected_action": [submission.pk]}
    )
    assert response.status_code == 302
    submission.refresh_from_db()
    assert submission.status == Submission.Status.REJECTED
    assert submission.resolved_at is not None
    assert submission.reviewer == editor
    assert LogEntry.objects.get(object_id=str(submission.pk)).get_change_message() == (
        "Estado: Recibido → Rechazado."
    )


def _messages(page):
    return [" ".join(item.get_text().split()) for item in page.select("ul.messagelist li")]


def test_moving_submissions_says_how_many_moved(panel):
    """El aviso que sigue a una acción sobre los envíos dice cuántos cambiaron de estado, en
    singular o en plural: quien la usa sabe a cuántos alcanzó sin tener que revisarlos uno por
    uno."""
    one, two, three = make_submission(), make_submission(), make_submission()
    panel.post(SUBMISSIONS, {"action": "move_to_rejected", "_selected_action": [one.pk]})
    assert _messages(soup(panel, SUBMISSIONS)) == ["1 envío pasó a «Rechazado»."]
    panel.post(SUBMISSIONS, {"action": "move_to_rejected", "_selected_action": [two.pk, three.pk]})
    assert _messages(soup(panel, SUBMISSIONS)) == ["2 envíos pasaron a «Rechazado»."]


def test_moving_submissions_that_were_already_there_says_none_changed(panel):
    """Si los elegidos ya estaban en el estado de la acción, el aviso no es un éxito: dice que no
    cambió ninguno, y el historial no suma nada."""
    submission = make_submission()
    panel.post(SUBMISSIONS, {"action": "move_to_rejected", "_selected_action": [submission.pk]})
    first = soup(panel, SUBMISSIONS).select("ul.messagelist li")
    assert [item["class"] for item in first] == [["success"]]  # control: el primer cambio sí
    panel.post(SUBMISSIONS, {"action": "move_to_rejected", "_selected_action": [submission.pk]})
    again = soup(panel, SUBMISSIONS)
    assert _messages(again) == ["Ningún envío cambió de estado: ya estaban en «Rechazado»."]
    assert [item["class"] for item in again.select("ul.messagelist li")] == [["warning"]]
    assert LogEntry.objects.filter(object_id=str(submission.pk)).count() == 1
