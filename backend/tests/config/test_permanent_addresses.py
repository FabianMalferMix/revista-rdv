"""Las direcciones y los identificadores de lo publicado no cambian.

Un enlace a un texto circula en notas de prensa, dossiers y redes; el GUID de un ítem es
lo que usan los lectores de feeds y las aplicaciones de pódcast para no repetirlo. Si
cambian, el enlace da 404 y el episodio se descarga otra vez.

La dirección queda fija desde la primera publicación, aunque después la pieza se despublique o
se archive: al volver a publicarse, los enlaces de entonces vuelven a servir. Lo que nunca se
publicó la sigue cambiando.
"""

import re

import pytest
from django.contrib.admin import site
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import models
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from apps.content import workflow
from apps.content.models import Article, Collection, EditorialStatus, Page
from apps.media.models import Recording
from config.feeds import FEED_GUID_AUTHORITY
from config.publishing import FrozenSlugAdminMixin
from tests.factories import (
    admin_form_fields,
    make_article,
    make_event,
    make_poem,
    make_publication,
    make_recording,
)

pytestmark = pytest.mark.django_db


def _guids(path, host="testserver"):
    response = Client(HTTP_HOST=host).get(path)
    assert response.status_code == 200
    return re.findall(r"<guid[^>]*>[^<]*</guid>", response.content.decode())


def _article(**extra):
    return Article.objects.create(
        title="Un texto",
        slug="un-texto",
        status=EditorialStatus.PUBLISHED,
        published_at=timezone.now(),
        **extra,
    )


def _recording():
    return Recording.objects.create(
        title="Lectura en el puerto",
        slug="lectura-en-el-puerto",
        kind=Recording.Kind.AUDIO,
        file=SimpleUploadedFile("lectura.mp3", b"ID3", content_type="audio/mpeg"),
        published=True,
        published_at=timezone.now(),
    )


@pytest.mark.parametrize(
    ("path", "make", "kind"),
    [("/feed/", _article, "article"), ("/feed/registros/", _recording, "recording")],
)
def test_feed_guid_survives_a_new_slug_and_another_host(path, make, kind, settings):
    settings.ALLOWED_HOSTS = ["testserver", "otro.example.com"]
    piece = make()
    before = _guids(path)
    assert before == [
        f'<guid isPermaLink="false">tag:{FEED_GUID_AUTHORITY}:{kind}/{piece.pk}</guid>'
    ]

    type(piece).objects.filter(pk=piece.pk).update(slug="otra-direccion")
    assert _guids(path) == before
    assert _guids(path, host="otro.example.com") == before


def test_published_text_shows_its_slug_read_only_in_the_panel(client, editor):
    published = make_article(status=EditorialStatus.PUBLISHED, slug="ya-publicado")
    draft = make_article(slug="todavia-borrador")
    client.force_login(editor)

    html = client.get(f"/admin/content/article/{published.pk}/change/").content.decode()
    assert 'name="slug"' not in html
    assert '<div class="readonly">ya-publicado</div>' in html
    # Y en su sitio, antes del título, no al final con los demás campos de solo lectura.
    assert html.index("field-slug") < html.index("field-title")
    # Control positivo: mientras no es pública, la dirección se puede editar.
    html = client.get(f"/admin/content/article/{draft.pk}/change/").content.decode()
    assert 'name="slug"' in html


def _change_url(piece):
    meta = piece._meta
    return reverse(f"admin:{meta.app_label}_{meta.model_name}_change", args=[piece.pk])


def _form(client, piece):
    """Los campos del formulario del panel de `piece`, con sus valores, como los mandaría el
    navegador."""
    return admin_form_fields(
        client.get(_change_url(piece)).content, f"{piece._meta.model_name}_form"
    )


def _send(client, piece, data, **changes):
    """Manda `data` con los cambios y devuelve la pieza como quedó guardada."""
    response = client.post(_change_url(piece), {**data, **changes})
    assert response.status_code == 302, "el panel no aceptó el formulario"
    piece.refresh_from_db()
    return piece


def _address_stays(client, piece):
    """En el panel, la dirección se lee pero no se edita, y un formulario que trae otra guarda lo
    demás y conserva la de antes."""
    slug, title = piece.slug, piece.title
    html = client.get(_change_url(piece)).content.decode()
    assert 'name="slug"' not in html
    assert f'<div class="readonly">{slug}</div>' in html
    saved = _send(client, piece, _form(client, piece), title=f"{title}, corregido", slug="otra")
    assert (saved.title, saved.slug) == (f"{title}, corregido", slug)


def _address_changes(client, piece):
    """Control: el formulario ofrece la dirección, y la que trae se guarda."""
    data = _form(client, piece)
    assert data["slug"] == piece.slug
    new = f"{piece.slug}-nueva"
    assert _send(client, piece, data, slug=new).slug == new


def test_a_poem_published_once_keeps_its_address_after_unpublishing(client, autor, editor):
    """Despublicado, el poema vuelve a borrador y su autora puede editarlo otra vez, pero su
    dirección ya circuló: no la cambia ella ni la editora."""
    poem = make_poem(owner=autor, slug="poema-difundido", title="Difundido")
    steps = [("submit", autor), ("accept", editor), ("publish", editor), ("unpublish", editor)]
    for step, user in steps:
        workflow.perform_transition(poem, step, user)
    never = make_poem(owner=autor, slug="poema-sin-publicar", title="Sin publicar")
    for user in (autor, editor):
        client.force_login(user)
        _address_stays(client, poem)
        _address_changes(client, never)


def test_an_archived_poem_keeps_its_address(client, autor, editor):
    poem = make_poem(owner=autor, slug="poema-archivado", title="Archivado")
    steps = [("submit", autor), ("accept", editor), ("publish", editor), ("archive", editor)]
    for step, user in steps:
        workflow.perform_transition(poem, step, user)
    client.force_login(editor)
    _address_stays(client, poem)
    _address_changes(client, make_poem(owner=autor, slug="poema-sin-publicar"))


def _unpublish_status(data):
    data["status"] = "draft"


def _uncheck_published(data):
    # Una casilla sin marcar no viaja en el formulario.
    del data["published"]


# Lo que se publica con un estado o una casilla y no tiene bitácora: cómo se crea, publicado o
# no, y cómo lo despublica el formulario del panel.
WITHOUT_LOG = {
    "collection": (
        lambda slug, shown: Collection.objects.create(
            slug=slug, title="Antología", status="published" if shown else "draft"
        ),
        _unpublish_status,
    ),
    "page": (
        lambda slug, shown: Page.objects.create(
            slug=slug,
            title="Bases",
            body="<p>Las bases.</p>",
            status="published" if shown else "draft",
        ),
        _unpublish_status,
    ),
    "recording": (
        lambda slug, shown: make_recording(slug=slug, published=shown),
        _uncheck_published,
    ),
    "event": (lambda slug, shown: make_event(slug=slug, published=shown), _uncheck_published),
    "publication": (
        lambda slug, shown: make_publication(slug=slug, published=shown),
        _uncheck_published,
    ),
}


@pytest.mark.parametrize("model", WITHOUT_LOG)
def test_what_was_published_once_keeps_its_address_after_unpublishing(client, editor, model):
    make, unpublish = WITHOUT_LOG[model]
    piece = make("ya-circulo", True)
    client.force_login(editor)
    data = _form(client, piece)
    unpublish(data)
    piece = _send(client, piece, data)
    assert not type(piece).objects.published().filter(pk=piece.pk).exists(), "control: despublicada"
    _address_stays(client, piece)
    _address_changes(client, make("nunca-publicada", False))


# Los modelos con slug y ficha pública, y los que tienen slug sin ficha. Un modelo nuevo
# con slug tiene que entrar en una de las dos listas: así se decide si su dirección se
# congela, en vez de olvidarlo.
SLUG_WITH_PUBLIC_PAGE = {
    "content.article",
    "content.poem",
    "content.section",
    "content.tag",
    "content.collection",
    "content.page",
    "media.recording",
    "agenda.event",
    "showcase.publication",
    "people.contributor",
    "reviews.work",
    "reviews.publisher",
    "reviews.bookauthor",
}
SLUG_WITHOUT_PUBLIC_PAGE = {"submissions.call"}


def test_every_admin_with_a_public_slug_freezes_it():
    with_slug = {
        model._meta.label_lower
        for model in site._registry
        if any(isinstance(field, models.SlugField) for field in model._meta.fields)
    }
    assert with_slug == SLUG_WITH_PUBLIC_PAGE | SLUG_WITHOUT_PUBLIC_PAGE
    for model, model_admin in site._registry.items():
        if model._meta.label_lower in SLUG_WITH_PUBLIC_PAGE:
            assert isinstance(model_admin, FrozenSlugAdminMixin), model._meta.label_lower
