"""Lo que no está publicado no aparece en ninguna superficie pública.

Una matriz: cada estado no público de Article y Poem, y `published=False` (el borrador o, en los
aliados, `active=False`) en lo demás, contra cada página, feed y mapa del sitio que lista o
enlaza esas piezas. Un texto o un poema publicado en un libro que no se ve tampoco aparece; en uno
que se ve, se encuentra donde se lo busca, y sale en las listas por fecha solo con su casilla. Cada caso lleva su control en la misma prueba: una pieza publicada que la
superficie sí enseña, porque una prueba de «no aparece» sin él pasaría también mirando una
página vacía.

La pieza oculta es siempre la que se colaría primero si faltara el filtro: la más reciente, la
más próxima o la primera de la lista. En Article y Poem lleva además una fecha de publicación
pasada, como lo despublicado y lo archivado, así que un filtro por fecha en vez de por estado
también falla aquí.
"""

from datetime import timedelta
from types import SimpleNamespace

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.agenda.services import stats
from apps.content.models import (
    Article,
    ArticleContributor,
    Collection,
    CollectionArticle,
    CollectionPoem,
    EditorialStatus,
    Page,
    Poem,
    PoemContributor,
    PublishStatus,
    ReviewedWork,
    Section,
    Tag,
)
from apps.media.models import Recording
from apps.people.models import Contributor
from apps.reviews.models import BookAuthor, Publisher, Work
from apps.showcase.models import Partner, PressMention, SiteProfile
from apps.site.services import ultima_publicacion
from tests.factories import (
    make_edition,
    make_event,
    make_photo,
    make_publication,
    make_recording,
)

pytestmark = pytest.mark.django_db

S = EditorialStatus
HIDDEN_STATES = [status for status in S.values if status != S.PUBLISHED]


def _shows(content, item):
    """La respuesta enseña la pieza: su dirección, su título (o su nombre, si es una persona o
    un aliado) o, en la prensa, su cita."""
    url = item.get_absolute_url() if hasattr(item, "get_absolute_url") else None
    marks = [getattr(item, name, "") for name in ("title", "display_name", "name", "quote")]
    return bool(url and url in content) or any(mark and mark in content for mark in marks)


def _check(client, views, hidden):
    """Cada vista es (url, controles): los controles se ven y lo oculto no, en ninguna."""
    controls = 0
    for url, expected in views:
        response = client.get(url)
        assert response.status_code == 200, url
        content = response.content.decode()
        for item in expected:
            assert _shows(content, item), f"{url} no enseña el control «{item.title}»"
            controls += 1
        for item in hidden:
            assert not _shows(content, item), f"{url} enseña «{item.title}», que está oculta"
    assert controls, "la superficie no tiene control"


def _member(slug="integrante"):
    return Contributor.objects.create(slug=slug, display_name="La Integrante", is_member=True)


# ── Article y Poem ───────────────────────────────────────────────────────────────────────────


def _editorial_world(model, hidden_status):
    """Tres piezas con las mismas relaciones: la oculta (la más reciente), una publicada que hace
    de control y otra publicada, que además es la vecina de la de control en su ficha. Firma
    también la oculta, y solo esa, una colaboradora que entonces no tiene nada publicado."""
    w = SimpleNamespace(member=_member())
    w.guest = Contributor.objects.create(slug="firma-visible", display_name="Firma visible")
    w.hidden_guest = Contributor.objects.create(
        slug="firma-escondida", display_name="Firma escondida"
    )
    w.section = Section.objects.create(slug="seccion", name="Una sección")
    w.tag = Tag.objects.create(slug="etiqueta", name="Una etiqueta")
    w.collection = Collection.objects.create(
        slug="coleccion", title="Una colección", status=PublishStatus.PUBLISHED
    )
    w.publication = make_publication(slug="publicacion", title="Una publicación")
    w.publisher = Publisher.objects.create(slug="editorial", name="Una editorial")
    w.book_author = BookAuthor.objects.create(slug="autora-de-obra", name="Una autora de obra")
    w.work = Work.objects.create(
        slug="obra", title="Una obra", publisher=w.publisher, publicacion=w.publication
    )
    w.work.authors.add(w.book_author)
    now = timezone.now()
    # El registro es el más antiguo, para que la última publicación sea una de las piezas.
    w.recording = make_recording(
        slug="registro", title="Un registro", featured=True, published_at=now - timedelta(days=9)
    )
    for days, key, status, label in (
        (1, "hidden", hidden_status, "oculta"),
        (2, "shown", S.PUBLISHED, "visible"),
        (3, "other", S.PUBLISHED, "vecina"),
    ):
        title = f"Zarzamora {label}"
        fields = {
            "slug": f"zarzamora-{label}",
            "title": title,
            "status": status,
            "published_at": now - timedelta(days=days),
        }
        if model is Article:
            piece = Article.objects.create(
                body=f"{title}. " + "palabra " * 60, section=w.section, **fields
            )
            ArticleContributor.objects.create(article=piece, contributor=w.member, position=0)
            ArticleContributor.objects.create(article=piece, contributor=w.guest, position=1)
            piece.tags.add(w.tag)
            ReviewedWork.objects.create(article=piece, work=w.work)
            CollectionArticle.objects.create(collection=w.collection, article=piece)
            if key == "hidden":
                ArticleContributor.objects.create(
                    article=piece, contributor=w.hidden_guest, position=2
                )
        else:
            # El primer verso lleva el título: la tirada de la portada enseña solo ese verso.
            piece = Poem.objects.create(
                body=f"{title} en el primer verso\nY un verso más", recording=w.recording, **fields
            )
            PoemContributor.objects.create(poem=piece, contributor=w.member)
            CollectionPoem.objects.create(collection=w.collection, poem=piece)
            signer = {"hidden": w.hidden_guest, "shown": w.guest}.get(key)
            if signer:
                PoemContributor.objects.create(poem=piece, contributor=signer, position=1)
        setattr(w, key, piece)
    w.hidden_items = [w.hidden, w.hidden_guest]
    return w


ARTICLE_SURFACES = {
    "portada": lambda w: [(reverse("site:home"), [w.other])],
    "archivo de textos": lambda w: [(reverse("content:text_archive"), [w.other])],
    "sección": lambda w: [(reverse("content:section_detail", args=[w.section.slug]), [w.other])],
    "etiqueta": lambda w: [(reverse("content:tag_detail", args=[w.tag.slug]), [w.other])],
    "búsqueda": lambda w: [(reverse("site:search") + "?q=zarzamora", [w.other])],
    "búsqueda por firma": lambda w: [(reverse("site:search") + "?q=firma", [w.guest])],
    "RSS": lambda w: [(reverse("feed"), [w.other])],
    "sitemap": lambda w: [(reverse("sitemap"), [w.other])],
    "ficha de integrante": lambda w: [
        (reverse("people:member_detail", args=[w.member.slug]), [w.other])
    ],
    "ficha de colaboradora": lambda w: [
        (reverse("content:contributor_detail", args=[w.guest.slug]), [w.other])
    ],
    "colección": lambda w: [(w.collection.get_absolute_url(), [w.other])],
    "obra": lambda w: [(reverse("reviews:work_detail", args=[w.work.slug]), [w.other])],
    "editorial": lambda w: [
        (reverse("reviews:publisher_detail", args=[w.publisher.slug]), [w.other])
    ],
    "autora de obra": lambda w: [
        (reverse("reviews:bookauthor_detail", args=[w.book_author.slug]), [w.other])
    ],
    "publicación reseñada": lambda w: [(w.publication.get_absolute_url(), [w.other])],
    "ficha vecina": lambda w: [(w.shown.get_absolute_url(), [w.other])],
}

POEM_SURFACES = {
    "portada": lambda w: [(reverse("site:home"), [w.other])],
    "índice de poemas": lambda w: [(reverse("content:poem_index"), [w.other])],
    "búsqueda": lambda w: [(reverse("site:search") + "?q=zarzamora", [w.other])],
    "búsqueda por firma": lambda w: [(reverse("site:search") + "?q=firma", [w.guest])],
    "sitemap": lambda w: [(reverse("sitemap"), [w.other])],
    "ficha de integrante": lambda w: [
        (reverse("people:member_detail", args=[w.member.slug]), [w.other])
    ],
    "colección": lambda w: [(w.collection.get_absolute_url(), [w.other])],
    "ficha del registro": lambda w: [(w.recording.get_absolute_url(), [w.other])],
    "ficha vecina": lambda w: [(w.shown.get_absolute_url(), [w.other])],
}


@pytest.mark.parametrize("surface", ARTICLE_SURFACES)
@pytest.mark.parametrize("status", HIDDEN_STATES)
def test_a_hidden_article_stays_off_every_surface(client, status, surface):
    """Un texto en cualquier estado no publicado, y quien solo firma ese texto, no aparecen en
    ninguna superficie pública que lista o enlaza textos, cada una con su control a la vista: si
    aparecieran, el público leería lo que la editora no ha publicado."""
    w = _editorial_world(Article, status)
    _check(client, ARTICLE_SURFACES[surface](w), w.hidden_items)


@pytest.mark.parametrize("surface", POEM_SURFACES)
@pytest.mark.parametrize("status", HIDDEN_STATES)
def test_a_hidden_poem_stays_off_every_surface(client, status, surface):
    """Un poema en cualquier estado no publicado, y quien solo firma ese poema, no aparecen en
    ninguna superficie pública que lista o enlaza poemas, cada una con su control a la vista: si
    aparecieran, el público leería lo que la editora no ha publicado."""
    w = _editorial_world(Poem, status)
    _check(client, POEM_SURFACES[surface](w), w.hidden_items)


@pytest.mark.parametrize("model", [Article, Poem], ids=["article", "poem"])
@pytest.mark.parametrize("status", HIDDEN_STATES)
def test_a_hidden_piece_has_no_page(client, model, status):
    """Un texto o un poema en cualquier estado no publicado no tiene ficha para el público: su
    dirección da 404, y la de uno publicado, 200. Si respondiera, bastaría conocer o conservar la
    dirección para leer lo que no se ha publicado."""
    w = _editorial_world(model, status)
    assert client.get(w.other.get_absolute_url()).status_code == 200
    assert client.get(w.hidden.get_absolute_url()).status_code == 404


@pytest.mark.parametrize("status", HIDDEN_STATES)
def test_the_home_features_a_poem_only_if_it_is_published(client, status):
    """La portada destaca el poema que elige el perfil solo si está publicado: con uno oculto no
    pinta el bloque destacado ni lo nombra, y sigue enseñando sus poemas publicados. Si no, elegir
    un borrador en el perfil lo publicaría en la portada."""
    w = _editorial_world(Poem, status)
    # Sin registros destacados, la portada destaca el poema del perfil.
    w.recording.featured = False
    w.recording.save(update_fields=["featured"])
    profile = SiteProfile.load()
    profile.featured_poem = w.shown
    profile.save()
    assert 'class="home-block featured"' in client.get("/").content.decode()
    profile.featured_poem = w.hidden
    profile.save()
    content = client.get("/").content.decode()
    assert _shows(content, w.shown), "control: la portada enseña el poema publicado en su lista"
    assert 'class="home-block featured"' not in content
    assert not _shows(content, w.hidden)


@pytest.mark.parametrize("model", [Article, Poem], ids=["article", "poem"])
@pytest.mark.parametrize("status", HIDDEN_STATES)
def test_the_last_publication_date_skips_hidden_pieces(model, status):
    """El «Actualizado el…» de la portada y del dossier."""
    w = _editorial_world(model, status)
    assert ultima_publicacion() == w.shown.published_at


# ── Los libros ───────────────────────────────────────────────────────────────────────────────

# Lo que esconde su libro a una pieza publicada: el libro sin publicar, con una fecha pasada como
# uno despublicado, o su publicación del catálogo sin publicar.
BOOK_HIDING = {
    "libro sin publicar": {"status": S.DRAFT},
    "publicación sin publicar": {"catalog": False},
}

SURFACES = {Article: ARTICLE_SURFACES, Poem: POEM_SURFACES}
EVERY_SURFACE = [
    pytest.param(model, surface, id=f"{model._meta.model_name}-{surface}")
    for model, surfaces in SURFACES.items()
    for surface in surfaces
]

# Las listas por fecha y las vecinas por fecha, que enseñan lo de un libro solo con su casilla.
# Las demás superficies buscan una pieza, y la encuentran en su libro publicado.
LISTS = {
    Article: ["portada", "archivo de textos", "sección", "etiqueta", "RSS", "ficha vecina"],
    Poem: ["portada", "índice de poemas", "ficha vecina"],
}
EVERY_LIST = [
    pytest.param(model, surface, id=f"{model._meta.model_name}-{surface}")
    for model, surfaces in LISTS.items()
    for surface in surfaces
]


def _put_in_a_book(piece, status=S.PUBLISHED, catalog=True, in_listings=False):
    """Pone la pieza en un libro, el de una publicación propia y no el de la reseñada."""
    piece.edition = make_edition(
        publication=make_publication(slug="el-libro", title="Un libro", published=catalog),
        status=status,
        published_at=timezone.now() - timedelta(days=5),
    )
    piece.in_listings = in_listings
    piece.save(update_fields=["edition", "in_listings"])


def _found(surface, w):
    """Lo que enseña de la pieza del libro una superficie que la encuentra: la pieza misma o, en la
    búsqueda por firma, quien firma solo esa pieza."""
    return w.hidden_guest if surface == "búsqueda por firma" else w.hidden


def _unfeature(recording):
    """Sin registros destacados, la portada no tiene tirada: el poema de un registro es una
    búsqueda, y la portada lo enseñaría también desde un libro."""
    recording.featured = False
    recording.save(update_fields=["featured"])


@pytest.mark.parametrize("hiding", BOOK_HIDING)
@pytest.mark.parametrize(("model", "surface"), EVERY_SURFACE)
def test_a_published_piece_of_a_hidden_book_stays_off_every_surface(client, model, surface, hiding):
    """Un texto o un poema publicado, pero en un libro sin publicar o cuya publicación del catálogo
    no lo está, no aparece en ninguna superficie, ni quien solo lo firma: si no, el libro se leería
    por partes antes de que la editora lo publique."""
    w = _editorial_world(model, S.PUBLISHED)
    _put_in_a_book(w.hidden, **BOOK_HIDING[hiding])
    _check(client, SURFACES[model][surface](w), w.hidden_items)


@pytest.mark.parametrize("hiding", BOOK_HIDING)
@pytest.mark.parametrize("model", [Article, Poem], ids=["article", "poem"])
def test_a_published_piece_of_a_hidden_book_has_no_page(client, model, hiding):
    """La pieza publicada de un libro que no se ve no tiene ficha: su dirección da 404, y la de una
    pieza suelta publicada, 200. Si respondiera, el libro se leería pieza a pieza antes de
    publicarse."""
    w = _editorial_world(model, S.PUBLISHED)
    _put_in_a_book(w.hidden, **BOOK_HIDING[hiding])
    assert client.get(w.other.get_absolute_url()).status_code == 200
    assert client.get(w.hidden.get_absolute_url()).status_code == 404


@pytest.mark.parametrize(("model", "surface"), EVERY_SURFACE)
def test_a_piece_of_a_published_book_is_found_but_not_listed(client, model, surface):
    """Sin su casilla, la pieza de un libro publicado no sale en las listas por fecha ni es la
    vecina por fecha de otra, pero se encuentra donde se la busca, y tiene su página."""
    w = _editorial_world(model, S.PUBLISHED)
    _put_in_a_book(w.hidden)
    _unfeature(w.recording)
    views = SURFACES[model][surface](w)
    if surface in LISTS[model]:
        _check(client, views, [w.hidden])
    else:
        _check(client, [(url, [*expected, _found(surface, w)]) for url, expected in views], [])
    assert client.get(w.hidden.get_absolute_url()).status_code == 200


@pytest.mark.parametrize(("model", "surface"), EVERY_LIST)
def test_a_piece_of_a_published_book_with_its_box_is_also_listed(client, model, surface):
    """Con la casilla `in_listings`, la pieza de un libro publicado sale también en las listas por
    fecha y como vecina por fecha, junto al control: si la casilla no surtiera efecto, la editora no
    podría llevar a las listas una pieza de su libro."""
    w = _editorial_world(model, S.PUBLISHED)
    _put_in_a_book(w.hidden, in_listings=True)
    _unfeature(w.recording)
    views = SURFACES[model][surface](w)
    _check(client, [(url, [*expected, w.hidden]) for url, expected in views], [])


def test_the_home_reads_the_poem_of_each_recording_also_in_a_book(client):
    """La tirada busca el poema que se lee en cada registro: lo encuentra también en un libro
    publicado, aunque no lleve la casilla de las listas."""
    w = _editorial_world(Poem, S.PUBLISHED)
    _put_in_a_book(w.hidden)
    assert _shows(client.get("/").content.decode(), w.hidden)
    _unfeature(w.recording)
    assert not _shows(client.get("/").content.decode(), w.hidden), "control: sin tirada no sale"


@pytest.mark.parametrize("hiding", [None, *BOOK_HIDING])
def test_the_home_features_a_poem_of_a_book_only_if_the_book_is_seen(client, hiding):
    """El poema destacado lo elige la editora: sale también de un libro, si el libro se ve."""
    w = _editorial_world(Poem, S.PUBLISHED)
    _unfeature(w.recording)
    _put_in_a_book(w.hidden, **BOOK_HIDING.get(hiding, {}))
    profile = SiteProfile.load()
    profile.featured_poem = w.hidden
    profile.save()
    content = client.get("/").content.decode()
    assert _shows(content, w.shown), "control: la portada enseña su lista de poemas"
    featured = 'class="home-block featured"' in content
    assert featured == (hiding is None)
    assert _shows(content, w.hidden) == (hiding is None)


@pytest.mark.parametrize("hiding", BOOK_HIDING)
@pytest.mark.parametrize("model", [Article, Poem], ids=["article", "poem"])
def test_the_last_publication_date_skips_the_pieces_of_a_hidden_book(model, hiding):
    """El «Actualizado el…» no cuenta lo que esconde su libro, ni el libro que no se ve."""
    w = _editorial_world(model, S.PUBLISHED)
    _put_in_a_book(w.hidden, **BOOK_HIDING[hiding])
    assert ultima_publicacion() == w.shown.published_at


# ── Lo que se publica con una casilla o con dos estados ──────────────────────────────────────


def _event_world():
    """Tres actividades por venir y tres pasadas: en cada grupo, la oculta es la más cercana a
    hoy. Las pasadas tienen foto, para la galería."""
    w = SimpleNamespace(member=_member())
    now = timezone.now()
    for days, key, label in (
        (1, "hidden", "oculta"),
        (2, "shown", "visible"),
        (3, "other", "vecina"),
    ):
        for when, sign in (("future", 1), ("past", -1)):
            event = make_event(
                slug=f"actividad-{label}-{when}",
                title=f"Actividad {label} {'futura' if sign > 0 else 'pasada'}",
                starts_at=now + sign * timedelta(days=days),
                published=key != "hidden",
            )
            event.participants.add(w.member)
            if sign < 0:
                make_photo(event)
            setattr(w, f"{key}_{when}", event)
    w.hidden = [w.hidden_future, w.hidden_past]
    return w


def _recording_world():
    w = SimpleNamespace(member=_member())
    w.event = make_event(slug="actividad", title="Una actividad", published=True)
    now = timezone.now()
    for position, key, label in (
        (0, "hidden", "oculto"),
        (1, "shown", "visible"),
        (2, "other", "vecino"),
    ):
        recording = make_recording(
            slug=f"registro-{label}",
            title=f"Registro {label}",
            kind=Recording.Kind.AUDIO,
            featured=True,
            published=key != "hidden",
            position=position,
            event=w.event,
            published_at=now - timedelta(days=position + 1),
        )
        recording.participants.add(w.member)
        setattr(w, key, recording)
    # Dos poemas publicados: uno se lee en el registro oculto y otro en el vecino.
    for key, recording in (("poem_of_hidden", w.hidden), ("poem_of_other", w.other)):
        poem = Poem.objects.create(
            slug=key.replace("_", "-"),
            title=f"Poema {key}",
            body="Un verso",
            status=S.PUBLISHED,
            published_at=now - timedelta(days=9),
            recording=recording,
        )
        setattr(w, key, poem)
    w.hidden = [w.hidden]
    return w


def _publication_world():
    w = SimpleNamespace(member=_member("integrante-del-catalogo"))
    w.guest = Contributor.objects.create(slug="invitada", display_name="La Invitada")
    for position, key, label in (
        (0, "hidden", "oculta"),
        (1, "shown", "visible"),
        (2, "other", "vecina"),
    ):
        publication = make_publication(
            slug=f"publicacion-{label}",
            title=f"Publicación {label}",
            featured=True,
            published=key != "hidden",
            position=position,
            year=2024 - position,
        )
        publication.participants.add(w.member, w.guest)
        setattr(w, key, publication)
    # Dos obras del catálogo: una es la publicación oculta y otra la vecina.
    w.work_of_hidden = Work.objects.create(slug="obra-oculta", title="Obra", publicacion=w.hidden)
    w.work_of_other = Work.objects.create(slug="obra-vecina", title="Obra", publicacion=w.other)
    # La obra de la publicación oculta tiene ficha por una reseña publicada: la ficha existe, y
    # aun así no puede enseñar la publicación. La firma la invitada, que así tiene la suya.
    review = Article.objects.create(
        slug="resena-de-la-obra", title="Reseña", body="Texto", status=S.PUBLISHED,
        published_at=timezone.now(),
    )  # fmt: skip
    ReviewedWork.objects.create(article=review, work=w.work_of_hidden)
    ArticleContributor.objects.create(article=review, contributor=w.guest)
    w.hidden = [w.hidden]
    return w


def _page_world():
    w = SimpleNamespace()
    for key, label, status in (
        ("hidden", "oculta", PublishStatus.DRAFT),
        ("shown", "visible", PublishStatus.PUBLISHED),
        ("other", "vecina", PublishStatus.PUBLISHED),
    ):
        page = Page.objects.create(
            slug=f"pagina-{label}", title=f"Página {label}", body="Texto", status=status
        )
        setattr(w, key, page)
    w.hidden = [w.hidden]
    return w


def _collection_world():
    w = SimpleNamespace()
    w.poem = Poem.objects.create(
        slug="poema", title="Un poema", body="Un verso", status=S.PUBLISHED,
        published_at=timezone.now(),
    )  # fmt: skip
    for key, label, status in (
        ("hidden", "oculta", PublishStatus.DRAFT),
        ("shown", "visible", PublishStatus.PUBLISHED),
        ("other", "vecina", PublishStatus.PUBLISHED),
    ):
        collection = Collection.objects.create(
            slug=f"coleccion-{label}", title=f"Colección {label}", status=status
        )
        CollectionPoem.objects.create(collection=collection, poem=w.poem)
        setattr(w, key, collection)
    w.hidden = [w.hidden]
    return w


def _press_world():
    w = SimpleNamespace()
    for position, key, label in (
        (0, "hidden", "oculta"),
        (1, "shown", "visible"),
        (2, "other", "vecina"),
    ):
        mention = PressMention.objects.create(
            title=f"Mención {label}",
            outlet="Gaceta de Prueba",
            quote=f"Una cita {label}",
            published=key != "hidden",
            position=position,
        )
        setattr(w, key, mention)
    w.hidden = [w.hidden]
    return w


def _partner_world():
    w = SimpleNamespace()
    for position, key, label in (
        (0, "hidden", "oculto"),
        (1, "shown", "visible"),
        (2, "other", "vecino"),
    ):
        partner = Partner.objects.create(
            name=f"Aliado {label}", active=key != "hidden", position=position
        )
        setattr(w, key, partner)
    w.hidden = [w.hidden]
    return w


EVENT_SURFACES = {
    "agenda": lambda w: [(reverse("agenda:agenda"), [w.other_future])],
    "búsqueda": lambda w: [(reverse("site:search") + "?q=actividad", [w.other_future])],
    "portada": lambda w: [("/", [w.shown_future, w.shown_past])],
    "trayectoria": lambda w: [(reverse("agenda:trayectoria"), [w.other_past])],
    "galería": lambda w: [(reverse("agenda:gallery"), [w.other_past])],
    "dossier": lambda w: [(reverse("showcase:dossier"), [w.other_past])],
    "sitemap": lambda w: [(reverse("sitemap"), [w.other_future])],
    "ficha de integrante": lambda w: [
        (reverse("people:member_detail", args=[w.member.slug]), [w.other_past])
    ],
    "ficha vecina": lambda w: [(w.shown_future.get_absolute_url(), [w.other_future])],
}

RECORDING_SURFACES = {
    "índice de registros": lambda w: [(reverse("media:recording_index"), [w.other])],
    "búsqueda": lambda w: [(reverse("site:search") + "?q=registro", [w.other])],
    "portada": lambda w: [("/", [w.other])],
    "pódcast": lambda w: [(reverse("recordings_feed"), [w.other])],
    "sitemap": lambda w: [(reverse("sitemap"), [w.other])],
    "ficha de integrante": lambda w: [
        (reverse("people:member_detail", args=[w.member.slug]), [w.other])
    ],
    "ficha de la actividad": lambda w: [(w.event.get_absolute_url(), [w.other])],
    "ficha vecina": lambda w: [(w.shown.get_absolute_url(), [w.other])],
    "ficha del poema": lambda w: [
        (w.poem_of_hidden.get_absolute_url(), []),
        (w.poem_of_other.get_absolute_url(), [w.other]),
    ],
}

PUBLICATION_SURFACES = {
    "catálogo": lambda w: [(reverse("showcase:publication_index"), [w.other])],
    "búsqueda": lambda w: [(reverse("site:search") + "?q=publicacion", [w.other])],
    "portada": lambda w: [("/", [w.other])],
    "dossier": lambda w: [(reverse("showcase:dossier"), [w.other])],
    "trayectoria": lambda w: [(reverse("agenda:trayectoria"), [w.other])],
    "sitemap": lambda w: [(reverse("sitemap"), [w.other])],
    "ficha vecina": lambda w: [(w.shown.get_absolute_url(), [w.other])],
    "ficha de integrante": lambda w: [(w.member.get_absolute_url(), [w.shown, w.other])],
    "ficha de colaboradora": lambda w: [(w.guest.get_absolute_url(), [w.shown, w.other])],
    "ficha de la obra": lambda w: [
        (reverse("reviews:work_detail", args=[w.work_of_hidden.slug]), []),
        (reverse("reviews:work_detail", args=[w.work_of_other.slug]), [w.other]),
    ],
}

PAGE_SURFACES = {
    "sitemap": lambda w: [(reverse("sitemap"), [w.other])],
}

COLLECTION_SURFACES = {
    "índice de colecciones": lambda w: [(reverse("content:collection_index"), [w.other])],
    "sitemap": lambda w: [(reverse("sitemap"), [w.other])],
    "ficha del poema": lambda w: [(w.poem.get_absolute_url(), [w.other])],
}

PRESS_SURFACES = {
    "prensa": lambda w: [(reverse("showcase:press_index"), [w.other])],
    "dossier": lambda w: [(reverse("showcase:dossier"), [w.other])],
}

PARTNER_SURFACES = {
    "aliados": lambda w: [(reverse("showcase:partner_index"), [w.other])],
    "dossier": lambda w: [(reverse("showcase:dossier"), [w.other])],
}

WORLDS = {
    "Event": (_event_world, EVENT_SURFACES),
    "Recording": (_recording_world, RECORDING_SURFACES),
    "Publication": (_publication_world, PUBLICATION_SURFACES),
    "Page": (_page_world, PAGE_SURFACES),
    "Collection": (_collection_world, COLLECTION_SURFACES),
    "PressMention": (_press_world, PRESS_SURFACES),
    "Partner": (_partner_world, PARTNER_SURFACES),
}


@pytest.mark.parametrize(
    ("model", "surface"),
    [(model, surface) for model, (_, surfaces) in WORLDS.items() for surface in surfaces],
)
def test_an_unpublished_object_stays_off_every_surface(client, model, surface):
    """Una actividad, un registro, una publicación, una página, una colección, una mención de prensa
    o un aliado sin publicar no aparece en ninguna superficie que lo lista o lo enlaza, cada una con
    su control: si no, el público lo vería antes de que se publique."""
    build, surfaces = WORLDS[model]
    w = build()
    _check(client, surfaces[surface](w), w.hidden)


@pytest.mark.parametrize("model", ["Event", "Recording", "Publication", "Page", "Collection"])
def test_an_unpublished_object_has_no_page(client, model):
    """Una actividad, un registro, una publicación, una página o una colección sin publicar no tiene
    ficha para el público: da 404, y la de uno publicado, 200. Si respondiera, bastaría conocer su
    dirección para verla antes de tiempo."""
    w = WORLDS[model][0]()
    other = w.other_future if model == "Event" else w.other
    assert client.get(other.get_absolute_url()).status_code == 200
    for hidden in w.hidden:
        assert client.get(hidden.get_absolute_url()).status_code == 404


def test_the_trajectory_numbers_count_only_what_is_published():
    """Las cifras de /trayectoria/ y del dossier: actividades pasadas y publicaciones."""
    events = _event_world()
    _publication_world()
    numbers = stats(SiteProfile.load())
    assert numbers["events"] == 2, events.hidden_past
    assert numbers["publications"] == 2


def test_the_last_publication_date_skips_hidden_recordings():
    """El «Actualizado el…» de la portada y del dossier no cuenta un registro sin publicar, aunque
    sea el más reciente: si lo contara, la fecha delataría algo que el público aún no puede ver."""
    w = _recording_world()
    assert ultima_publicacion() == w.shown.published_at
