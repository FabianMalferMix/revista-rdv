"""Borrar una convocatoria no borra sus envíos: se quedan sin ella.

Antes de borrarla, las dos confirmaciones del panel, la de la ficha y la de la acción de la lista,
dicen cuántos envíos se quedarán sin convocatoria, y sin envíos no avisan. Tras borrarla, los
envíos siguen en «Envíos», sin convocatoria.
"""

from datetime import timedelta

import pytest
from bs4 import BeautifulSoup
from django.contrib.admin.helpers import ACTION_CHECKBOX_NAME
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

from apps.submissions.models import Call
from tests.factories import make_submission, soup

pytestmark = pytest.mark.django_db

TWO_LEFT = (
    "2 envíos se quedarán sin convocatoria. No se borran: siguen en «Envíos», pero sin decir a "
    "cuál respondieron."
)
ONE_LEFT = (
    "1 envío se quedará sin convocatoria. No se borra: sigue en «Envíos», pero sin decir a cuál "
    "respondió."
)
THREE_LEFT = TWO_LEFT.replace("2 envíos", "3 envíos")


def _call(title):
    now = timezone.now()
    return Call.objects.create(
        slug=slugify(title),
        title=title,
        opens_at=now - timedelta(days=1),
        closes_at=now + timedelta(days=30),
    )


@pytest.fixture
def calls():
    """Una convocatoria con dos envíos, otra con uno y otra sin ninguno. Un cuarto envío responde a
    una convocatoria que no se borra."""
    two, one, none, kept = (
        _call(title) for title in ("Poesía y ciudad", "Traducciones", "Sin respuesta", "Abierta")
    )
    make_submission(title="Puente de piedra", call=two)
    make_submission(title="Esquinas", call=two)
    make_submission(title="Versión de Pessoa", call=one)
    make_submission(title="Otra cosa", call=kept)
    return two, one, none


def _text(node):
    return " ".join(node.get_text(" ").split())


def _warnings(page):
    return [_text(item) for item in page.select("#content li.warning")]


def _confirmation(client, call):
    return soup(client, reverse("admin:submissions_call_delete", args=[call.pk]))


def _delete_from_the_list(client, *calls, **confirmed):
    """La acción de borrar de la lista, con `calls` marcadas. Sin `post`, pide la confirmación."""
    return client.post(
        reverse("admin:submissions_call_changelist"),
        {"action": "delete_selected", ACTION_CHECKBOX_NAME: [c.pk for c in calls], **confirmed},
    )


def _list_confirmation(client, *calls):
    response = _delete_from_the_list(client, *calls)
    assert response.status_code == 200
    return BeautifulSoup(response.content, "html.parser")


def test_the_confirmation_of_a_call_says_how_many_submissions_it_leaves_without_one(
    client, editor, calls
):
    two, one, none = calls
    client.force_login(editor)

    assert _warnings(_confirmation(client, two)) == [TWO_LEFT]
    assert _warnings(_confirmation(client, one)) == [ONE_LEFT]

    page = _confirmation(client, none)
    assert _warnings(page) == []
    # Es la confirmación, con su botón: lo que falta es solo el aviso.
    assert "Convocatoria: Sin respuesta" in _text(page.select_one("#deleted-objects"))
    assert page.select('#content form input[type="submit"]')


def test_the_list_confirmation_counts_the_submissions_of_every_selected_call(client, editor, calls):
    two, one, none = calls
    client.force_login(editor)

    assert _warnings(_list_confirmation(client, two, one, none)) == [THREE_LEFT]
    assert _warnings(_list_confirmation(client, one)) == [ONE_LEFT]

    page = _list_confirmation(client, none)
    assert _warnings(page) == []
    # Es la confirmación, con su botón: lo que falta es solo el aviso.
    assert "Convocatoria: Sin respuesta" in _text(page.select_one("#content"))
    assert page.select('#content form input[type="submit"]')


def test_the_submissions_of_a_deleted_call_stay_without_it(client, editor, calls):
    two, one, none = calls
    client.force_login(editor)

    url = reverse("admin:submissions_call_delete", args=[two.pk])
    assert client.post(url, {"post": "yes"}).status_code == 302
    assert _delete_from_the_list(client, one, none, post="yes").status_code == 302
    assert not Call.objects.filter(pk__in=[two.pk, one.pk, none.pk]).exists()

    rows = soup(client, reverse("admin:submissions_submission_changelist")).select(
        "#result_list tbody tr"
    )
    call_of = {
        _text(row.select_one(".field-title")): _text(row.select_one(".field-call")) for row in rows
    }
    assert call_of == {
        "Puente de piedra": "-",
        "Esquinas": "-",
        "Versión de Pessoa": "-",
        "Otra cosa": "Abierta",
    }
