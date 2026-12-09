"""El panel de textos, según el rol de quien entra.

Lo que crea una autora es suyo, y editarlo no le cambia el dueño. La autora ve en la lista solo
lo suyo, y la editora, todo. La autora cambia su borrador pero no lo publicado, y la editora
cambia cualquiera. El estado no se escribe en el formulario de nadie (solo cambia con las
transiciones), y la fecha de publicación solo la escribe la editora. Borrar es de la editora.
"""

import pytest
from django.urls import reverse

from apps.content.models import Article, EditorialStatus
from tests.factories import admin_form_fields, make_article, soup

pytestmark = pytest.mark.django_db
S = EditorialStatus


def _change_url(article):
    return reverse("admin:content_article_change", args=[article.pk])


def _save(client, url, **changes):
    """Manda el formulario del panel con sus valores y los cambios: la respuesta."""
    data = admin_form_fields(client.get(url).content, "article_form")
    data.update(changes)
    return client.post(url, data)


def _listed(client):
    """Los títulos de la lista de textos del panel."""
    page = soup(client, reverse("admin:content_article_changelist"))
    return sorted(link.get_text() for link in page.select("#result_list .field-title a"))


def test_save_model_sets_owner_on_create(client, autor):
    client.force_login(autor)
    response = _save(
        client,
        reverse("admin:content_article_add"),
        title="Nuevo",
        slug="nuevo",
        body="cuerpo",
    )
    assert response.status_code == 302
    assert Article.objects.get(slug="nuevo").owner == autor


def test_save_model_keeps_owner_on_edit(client, editor, autor):
    article = make_article(owner=autor, status=S.DRAFT)
    client.force_login(editor)
    assert _save(client, _change_url(article), title="Corregido").status_code == 302
    article.refresh_from_db()
    assert article.title == "Corregido"
    assert article.owner == autor  # editar no reasigna el dueño


def test_queryset_scoped_for_author(client, editor, autor):
    make_article(owner=editor, status=S.PUBLISHED, title="De la editora")
    make_article(owner=autor, status=S.DRAFT, title="De la autora")
    client.force_login(autor)
    assert _listed(client) == ["De la autora"]


def test_queryset_full_for_editor(client, editor, autor):
    make_article(owner=editor, status=S.PUBLISHED, title="De la editora")
    make_article(owner=autor, status=S.DRAFT, title="De la autora")
    client.force_login(editor)
    assert _listed(client) == ["De la autora", "De la editora"]


def test_change_permission_state_scoped_for_author(client, autor):
    draft = make_article(owner=autor, status=S.DRAFT)
    published = make_article(owner=autor, status=S.PUBLISHED, title="Publicado")
    client.force_login(autor)
    assert _save(client, _change_url(draft), title="Borrador corregido").status_code == 302
    assert _save(client, _change_url(published), title="Cambiado").status_code == 403
    draft.refresh_from_db()
    published.refresh_from_db()
    assert (draft.title, published.title) == ("Borrador corregido", "Publicado")


def test_editor_can_change_any(client, editor, autor):
    published = make_article(owner=autor, status=S.PUBLISHED)
    client.force_login(editor)
    assert _save(client, _change_url(published), title="Corregido").status_code == 302
    published.refresh_from_db()
    assert published.title == "Corregido"


@pytest.mark.parametrize("role", ["autor", "editor"])
def test_status_always_readonly_published_at_author_only(client, request, autor, role):
    """El estado se lee y no se escribe en el formulario de nadie; la fecha de publicación solo
    la escribe la editora (para programar), y la autora la lee."""
    article = make_article(owner=autor, status=S.DRAFT)
    client.force_login(request.getfixturevalue(role))
    form = soup(client, _change_url(article)).select_one("form#article_form")
    assert form.select_one(".field-status .readonly").get_text(strip=True) == "Borrador"
    assert form.select_one('[name="status"]') is None
    date_inputs = form.select('[name^="published_at"]')
    if role == "editor":
        assert len(date_inputs) == 2  # el día y la hora
    else:
        assert form.select_one(".field-published_at .readonly")
        assert date_inputs == []


def test_author_cannot_delete(client, autor, editor):
    article = make_article(owner=autor, status=S.DRAFT)
    url = reverse("admin:content_article_delete", args=[article.pk])
    client.force_login(autor)
    assert client.post(url, {"post": "yes"}).status_code == 403
    assert Article.objects.filter(pk=article.pk).exists()
    client.force_login(editor)
    assert client.post(url, {"post": "yes"}).status_code == 302
    assert not Article.objects.filter(pk=article.pk).exists()
