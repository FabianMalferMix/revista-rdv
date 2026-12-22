"""Quién edita un texto, según su estado y no solo su rol.

La autora edita lo suyo mientras es borrador o le piden cambios, y no mientras se revisa ni una
vez publicado. La editora edita cualquiera, en cualquier estado. Quien no es su dueña ni editora
no lo edita.
"""

import pytest

from apps.content import permissions
from apps.content.models import EditorialStatus
from tests.factories import make_article

pytestmark = pytest.mark.django_db
S = EditorialStatus


def test_owner_can_edit_draft(autor):
    """La autora edita su texto mientras es borrador. Es el control de las pruebas que se lo niegan:
    si `can_edit_item` dijera siempre que no, pasarían igual, y la autora no podría trabajar en lo
    suyo."""
    article = make_article(owner=autor, status=S.DRAFT)
    assert permissions.can_edit_item(autor, article)


def test_owner_can_edit_changes_requested(autor):
    """Cuando la editora le pide cambios, la autora vuelve a poder editar su texto: si no, no podría
    hacer los cambios que se le piden y el texto quedaría atascado en el flujo."""
    article = make_article(owner=autor, status=S.CHANGES_REQUESTED)
    assert permissions.can_edit_item(autor, article)


def test_owner_cannot_edit_in_review(autor):
    """Mientras su texto está en revisión, la autora no lo edita: si pudiera, lo cambiaría mientras
    la editora lo revisa, y lo que esta acepta no sería lo que leyó."""
    # El permiso depende del estado, no solo del rol.
    article = make_article(owner=autor, status=S.IN_REVIEW)
    assert not permissions.can_edit_item(autor, article)


def test_owner_cannot_edit_published(autor):
    """Una vez publicado, la autora no edita su texto: si pudiera, cambiaría lo que el sitio ya
    enseña sin que nadie lo revisara."""
    article = make_article(owner=autor, status=S.PUBLISHED)
    assert not permissions.can_edit_item(autor, article)


def test_editor_can_edit_any_state(editor, autor):
    """La editora edita el texto de una autora aunque esté publicado: el estado restringe a la
    autora, y sin esto nadie podría corregir una errata en lo ya publicado."""
    article = make_article(owner=autor, status=S.PUBLISHED)
    assert permissions.can_edit_item(editor, article)


def test_non_owner_cannot_edit(autor, django_user_model):
    """Una cuenta que no es la dueña del texto ni editora no lo edita, aunque sea un borrador: si
    pudiera, cualquier cuenta cambiaría los textos de otras personas."""
    other = django_user_model.objects.create_user("otro", password="pw")
    article = make_article(owner=autor, status=S.DRAFT)
    assert not permissions.can_edit_item(other, article)
