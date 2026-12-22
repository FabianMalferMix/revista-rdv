"""Quién edita una pieza, según su estado y no solo su rol.

La autora edita lo suyo mientras es borrador o le piden cambios, y no mientras se revisa ni una
vez publicado. La editora edita cualquiera, en cualquier estado. Quien no es su dueña ni editora
no la edita.

Las pruebas de `can_edit_item` preguntan a la regla. Las del panel guardan por HTTP, con los
grupos reales, un texto, un poema y un libro en cada estado, y prueban que el panel la aplica.
"""

import pytest
from django.urls import reverse

from apps.content import permissions
from apps.content.models import Article, Edition, EditorialStatus, Poem, editorial_models
from apps.people import roles
from tests.factories import (
    admin_form_errors,
    admin_form_fields,
    make_article,
    make_edition,
    make_poem,
)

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


# ── En el panel ──────────────────────────────────────────────────────────────────────────────

# Los estados en que la autora guarda lo suyo desde el panel. Van escritos aquí, y no leídos de
# `EDITABLE_BY_OWNER`, porque esa es la regla que se prueba. La prueba recorre todos los estados
# de `EditorialStatus`: uno nuevo cae del lado de los que la autora no edita hasta que se sume
# aquí.
OWNER_EDITS = {S.DRAFT, S.CHANGES_REQUESTED}

# Cada pieza del flujo editorial: su fábrica y el campo de su ficha que se reescribe al guardarla.
PIECES = {
    Article: (make_article, "title"),
    Poem: (make_poem, "title"),
    Edition: (make_edition, "dedication"),
}


@pytest.fixture
def other_author(groups, django_user_model):
    user = django_user_model.objects.create_user("otra_autora", password="pw", is_staff=True)
    user.groups.add(groups[roles.AUTHOR])
    return user


def _change_url(piece):
    return reverse(f"admin:content_{piece._meta.model_name}_change", args=[piece.pk])


def _form(client, editor, piece):
    """La ficha de la pieza como la envía el navegador de la editora, que la guarda en cualquier
    estado: el formulario entero, con los de sus inlines. Las tres cuentas guardan esta misma
    ficha, así que lo único que cambia entre ellas es quién la envía."""
    client.force_login(editor)
    response = client.get(_change_url(piece))
    assert response.status_code == 200, (
        f"La editora no abrió la ficha de {piece} ({response.status_code}): sin ella, la prueba no "
        "tiene qué guardar. Mira que la editora siga pudiendo abrir cualquier pieza en el panel."
    )
    return admin_form_fields(response.content, f"{piece._meta.model_name}_form")


def _save(client, account, piece, form, field, value):
    """`account` guarda la ficha con `field` reescrito: la respuesta, y si la pieza cambió."""
    client.force_login(account)
    response = client.post(_change_url(piece), {**form, field: value})
    piece.refresh_from_db()
    return response, getattr(piece, field) == value


def _outcome(response, changed):
    """Lo que pasó al guardar, para el mensaje de la prueba: el código de la respuesta, los
    errores de la ficha si el panel la devolvió, y si la pieza cambió."""
    answer = f"respuesta {response.status_code}"
    if response.status_code == 200:
        answer += f", con estos errores en la ficha: {admin_form_errors(response)}"
    return f"{answer}, y la pieza {'cambió' if changed else 'no cambió'}"


@pytest.mark.parametrize("model", editorial_models(), ids=lambda model: model._meta.model_name)
def test_saving_from_the_panel_follows_the_rule_in_every_state(
    client, autor, other_author, editor, model
):
    """En cada estado, la autora guarda desde el panel su texto, su poema o su libro solo si es
    borrador o le piden cambios, y en los demás recibe un 403 y la pieza no cambia. Otra autora del
    mismo grupo no cambia la pieza ajena en ningún estado, y la editora la cambia en todos, con la
    misma ficha: es el control de lo que no cambia. Si el panel dejara de aplicar la regla, la
    autora reescribiría lo que la editora revisa o lo ya publicado sin que nadie lo leyera, y
    cualquier autora, las piezas de las demás."""
    assert model in PIECES, (
        f"{model._meta.label} es una pieza del flujo editorial, y esta prueba no sabe crearla: "
        "súmale a PIECES su fábrica y el campo de su ficha que se reescribe, para que su panel "
        "también pruebe quién la guarda en cada estado."
    )
    make, field = PIECES[model]
    for status in EditorialStatus:
        piece = make(owner=autor, status=status)
        form = _form(client, editor, piece)
        where = f"{model._meta.verbose_name} en «{status.label}»"

        response, changed = _save(client, other_author, piece, form, field, "De otra autora")
        assert not changed, (
            f"Otra autora del grupo «autor» cambió desde el panel una pieza ajena ({where}: "
            f"{_outcome(response, changed)}). La autora solo cambia lo suyo: si no, cualquiera "
            "del grupo reescribiría las piezas de las demás. Mira el filtro por dueña de "
            "`EditorialItemAdmin.get_queryset` y `is_owner` en `can_edit_item` "
            "(apps/content/permissions.py)."
        )

        response, changed = _save(client, autor, piece, form, field, "De su autora")
        if status in OWNER_EDITS:
            assert (response.status_code, changed) == (302, True), (
                f"La autora no pudo guardar desde el panel su pieza ({where}: "
                f"{_outcome(response, changed)}). En «Borrador» y «Cambios pedidos» la pieza es "
                "de su autora: sin esto no puede escribirla ni hacer los cambios que le piden. "
                "Mira `EDITABLE_BY_OWNER` (apps/content/permissions.py) y "
                "`EditorialItemAdmin.has_change_permission`; si la respuesta trae errores, la "
                "ficha que arma `_form` ya no se puede guardar."
            )
        else:
            assert (response.status_code, changed) == (403, False), (
                f"Al guardar desde el panel su pieza ({where}), la autora tenía que recibir un "
                f"403 sin que la pieza cambiara: {_outcome(response, changed)}. Fuera de "
                "«Borrador» y «Cambios pedidos» la pieza está en manos de la editora: si la "
                "autora la cambia, cambia lo que se revisa o lo ya publicado sin que nadie lo "
                "lea. Mira `EDITABLE_BY_OWNER` (apps/content/permissions.py) y que "
                "`EditorialItemAdmin.has_change_permission` mire el estado con `can_edit_item`. "
                "Sumar el estado a OWNER_EDITS afloja esta guarda de seguridad: pregúntale antes "
                "al dueño, y el PR dice por qué."
            )

        response, changed = _save(client, editor, piece, form, field, "De la editora")
        assert (response.status_code, changed) == (302, True), (
            f"La editora no pudo guardar desde el panel la pieza de una autora ({where}: "
            f"{_outcome(response, changed)}). La editora edita en cualquier estado: si no, nadie "
            "corregiría una errata de lo que se revisa o de lo ya publicado. Mira "
            "`EditorialItemAdmin.has_change_permission` y `can_edit_item` "
            "(apps/content/permissions.py); si la respuesta trae errores, la ficha que arma "
            "`_form` ya no se puede guardar, y lo que no cambió arriba no prueba nada."
        )
