"""Los poemas: siguen el flujo editorial de los textos y dejan el mismo rastro, y quien los
escribe no los publica. Su ficha respeta los versos, las sangrías y las estrofas, con el cuerpo
escapado, y una colección los ordena junto a los textos por su posición."""

import pytest
from django.core.exceptions import PermissionDenied
from django.urls import reverse

from apps.content import workflow
from apps.content.models import (
    Collection,
    CollectionArticle,
    CollectionPoem,
    EditorialStatus,
    EditorialTransition,
    PublishStatus,
)
from tests.factories import make_article, make_poem, make_published_poem, publish

pytestmark = pytest.mark.django_db
S = EditorialStatus


# ── Flujo editorial compartido ───────────────────────────────


def test_poem_uses_editorial_workflow(editor, autor):
    poem = make_poem(owner=autor, status=S.DRAFT)
    workflow.perform_transition(poem, "submit", autor)
    workflow.perform_transition(poem, "accept", editor)
    workflow.perform_transition(poem, "publish", editor)
    assert poem.status == S.PUBLISHED
    assert poem.published_at is not None


def test_poem_transitions_have_generic_audit_trail(editor, autor):
    """El rastro editorial es uno para textos y poemas: cada entrada sabe de qué pieza es, y cada
    pieza ve solo las suyas, también si un texto tiene su mismo id."""
    article = make_article(owner=autor, status=S.IN_REVIEW)
    poem = make_poem(owner=autor, status=S.IN_REVIEW, pk=article.pk)
    workflow.perform_transition(poem, "accept", editor, note="ok poema")
    workflow.perform_transition(article, "accept", editor, note="ok artículo")

    entry = poem.transitions.latest("created_at")
    assert entry.item == poem
    assert (entry.from_status, entry.to_status) == (S.IN_REVIEW, S.APPROVED)
    # Con el mismo id en las dos tablas, solo el tipo de pieza separa sus entradas.
    assert [e.note for e in EditorialTransition.objects.for_item(poem)] == ["ok poema"]
    assert [e.note for e in EditorialTransition.objects.for_item(article)] == ["ok artículo"]


def test_author_cannot_publish_poem(autor):
    poem = make_poem(owner=autor, status=S.APPROVED)
    with pytest.raises(PermissionDenied):
        workflow.perform_transition(poem, "publish", autor)


# ── Vistas públicas ──────────────────────────────────────────


def test_poem_detail_renders_prewrap_body(client):
    poem = make_published_poem(
        slug="tipografia",
        title="Tipografía",
        epigraph="a quien lee",
        body="Verso uno\n    verso con sangría\n\nVerso final",
    )
    resp = client.get(reverse("content:poem_detail", args=[poem.slug]))
    assert resp.status_code == 200
    assert b'<div class="poem-body">' in resp.content
    # El cuerpo va escapado pero íntegro: cada verso con su sangría y las estrofas
    # separadas donde el autor dejó la línea en blanco (filtro `versos`).
    assert (
        '<p class="estrofa"><span class="verso">Verso uno</span>'
        '<span class="verso">    verso con sangría</span></p>'
        '<p class="estrofa"><span class="verso">Verso final</span></p>'
    ).encode() in resp.content
    assert b"a quien lee" in resp.content


def test_poem_body_is_escaped(client):
    poem = make_published_poem(slug="xss", body="<script>alert(1)</script>")
    resp = client.get(reverse("content:poem_detail", args=[poem.slug]))
    assert b"<script>alert(1)</script>" not in resp.content
    assert b"&lt;script&gt;" in resp.content


def test_collection_merges_articles_and_poems_by_position(client):
    collection = Collection.objects.create(
        slug="mixta", title="Colección Mixta", status=PublishStatus.PUBLISHED
    )
    article = publish(make_article(slug="pieza-a", title="Artículo En Mixta"))
    poem = make_published_poem(slug="pieza-p", title="Poema En Mixta")
    CollectionArticle.objects.create(collection=collection, article=article, position=1)
    CollectionPoem.objects.create(collection=collection, poem=poem, position=0)

    resp = client.get(reverse("content:collection_detail", args=["mixta"]))
    assert resp.status_code == 200
    # El poema (position 0) aparece antes que el artículo (position 1).
    assert resp.content.index(b"Poema En Mixta") < resp.content.index(b"Art\xc3\xadculo En Mixta")
