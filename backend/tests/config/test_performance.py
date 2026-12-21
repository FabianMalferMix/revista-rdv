"""Presupuesto de consultas en las vistas de alto tráfico (guardia anti-N+1).

Se siembra VOLUMEN (12 artículos/poemas, 8 eventos/registros/publicaciones) y se
afirma que cada vista se mantiene bajo un techo FIJO de consultas. Como el techo no
crece con la cantidad de piezas, una regresión N+1 (una consulta por ítem) lo
superaría de inmediato. Los techos llevan holgura sobre lo medido hoy, que se mide con el
perfil del sitio ya en la base, como en producción: así, lo que cuesta una vista no depende de
las pruebas que corrieron antes.
"""

import pytest
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.db import connection
from django.db.models import QuerySet, TextField
from django.test import Client
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.content.models import (
    Article,
    ArticleContributor,
    Collection,
    CollectionArticle,
    CollectionPoem,
    EditionEpigraph,
    EditionPart,
    EditorialNote,
    EditorialStatus,
    Page,
    Poem,
    PoemContributor,
    PublishStatus,
    ReviewedWork,
    Section,
)
from apps.media.models import Recording
from apps.people.models import Contributor
from apps.reviews.models import BookAuthor, Publisher, Work
from apps.showcase.models import SiteProfile
from apps.site.feeds import FEEDS
from apps.site.sitemaps import SITEMAPS
from config.listing_cache import bump_generation
from tests.factories import (
    SEARCH_PANEL_HEADERS,
    make_article,
    make_edition,
    make_event,
    make_image,
    make_poem,
    make_publication,
    make_published_article,
    make_published_poem,
    make_recording,
    publish,
)

pytestmark = pytest.mark.django_db

# vista -> techo de consultas (medido hoy + holgura)
BUDGETS = {
    "site:home": 24,  # medido 13 (el sello de convocatoria pregunta si hay una abierta)
    "content:text_archive": 10,  # 5
    "content:poem_index": 10,  # 5
    "people:member_index": 8,  # 3
    "agenda:agenda": 8,  # 3
    "showcase:publication_index": 10,  # 3
    "media:recording_index": 10,  # 4
    "showcase:dossier": 22,  # 11
}


@pytest.fixture
def _warm_profile():
    """El perfil del sitio, ya en la base, como en producción, donde lo siembra una migración.
    Una prueba con transacciones reales lo borra al vaciar las tablas, y la primera petición que
    no lo encuentra lo crea, con tres consultas más."""
    SiteProfile.load()


@pytest.fixture
def _seed_volume():
    for i in range(12):
        publish(make_article(slug=f"perf-a{i}", title=f"Artículo Perf {i}"))
        publish(make_poem(slug=f"perf-p{i}", title=f"Poema Perf {i}"))
    for i in range(8):
        make_event(slug=f"perf-e{i}", title=f"Evento Perf {i}")
        make_recording(slug=f"perf-r{i}", title=f"Registro Perf {i}")
        make_publication(slug=f"perf-pub{i}", title=f"Publicación Perf {i}")


@pytest.mark.parametrize("view_name", list(BUDGETS))
def test_hot_view_stays_within_query_budget(
    view_name, _warm_profile, _seed_volume, django_assert_max_num_queries
):
    with django_assert_max_num_queries(BUDGETS[view_name]):
        assert Client().get(reverse(view_name)).status_code == 200


def test_article_detail_query_budget(_warm_profile, django_assert_max_num_queries):
    art = publish(make_article(slug="perf-detalle", title="Detalle Perf"))
    with django_assert_max_num_queries(12):  # medido 8
        assert Client().get(reverse("content:article_detail", args=[art.slug])).status_code == 200


def test_search_query_budget(_warm_profile, _seed_volume, django_assert_max_num_queries):
    # Tres de las consultas son la búsqueda: textos, poemas y una que une los otros cuatro
    # tipos; los textos y los poemas no precargan sus autores.
    with django_assert_max_num_queries(10):  # medido 7
        assert Client().get(reverse("site:search") + "?q=Perf").status_code == 200


def test_the_home_costs_the_same_with_one_piece_of_each_or_four(client):
    """La portada con una pieza de cada cosa y con cuatro hace las mismas consultas: las tapas y
    las editoriales del estante, los retratos de las voces, las firmas de la obra y los pósters y
    las voces de la tirada llegan con la consulta de su lista o en un lote. El techo de arriba no
    lo vigila, porque se siembra sin nada de eso."""

    def seed(n):
        voice = Contributor.objects.create(
            slug=f"voz-{n}",
            display_name=f"Voz {n}",
            is_member=True,
            position=n,
            photo=make_image(f"retrato-{n}"),
        )
        publisher = Publisher.objects.create(slug=f"editorial-{n}", name=f"Editorial {n}")
        make_publication(
            slug=f"libro-{n}",
            title=f"Libro {n}",
            position=n,
            cover=make_image(f"tapa-{n}"),
            publisher=publisher,
        )
        article = make_published_article(slug=f"texto-{n}", cover_image=make_image(f"imagen-{n}"))
        ArticleContributor.objects.create(article=article, contributor=voice)
        poem = make_published_poem(slug=f"poema-{n}")
        PoemContributor.objects.create(poem=poem, contributor=voice)
        recording = make_recording(
            slug=f"lectura-{n}", featured=True, position=n, poster=make_image(f"afiche-{n}")
        )
        recording.participants.add(voice)

    url = reverse("site:home")
    seed(0)
    client.get(url)  # en caliente: el perfil ya existe
    with CaptureQueriesContext(connection) as one:
        client.get(url)
    for n in (1, 2, 3):
        seed(n)
    with CaptureQueriesContext(connection) as four:
        page = client.get(url).content.decode()
    # Control: la portada enseña lo sembrado de la última tanda.
    assert "Editorial 3" in page and "Voz 3" in page and "Libro 3" in page
    assert len(four) == len(one), "una consulta más por pieza"


def _profile_reads(queries):
    return sum('FROM "showcase_siteprofile"' in query["sql"] for query in queries)


@pytest.mark.parametrize(
    "view_name", ["site:home", "showcase:dossier", "agenda:trayectoria", "feed", "recordings_feed"]
)
def test_a_page_reads_the_profile_once(client, view_name):
    """La vista, las plantillas y el feed leen el mismo perfil: una consulta por petición."""
    SiteProfile.load()  # en caliente: el perfil ya existe
    with CaptureQueriesContext(connection) as queries:
        assert client.get(reverse(view_name)).status_code == 200
    assert _profile_reads(queries) == 1


def test_the_search_panel_does_not_read_the_profile(client):
    """El fragmento que pide la lupa no lleva cabecera ni pie: no paga el perfil."""
    SiteProfile.load()
    make_published_article(title="La zarzamora")
    url = reverse("site:search") + "?q=zarzamora"
    with CaptureQueriesContext(connection) as panel:
        found = client.get(url, headers=SEARCH_PANEL_HEADERS).content.decode()
    assert "La zarzamora" in found  # control: la búsqueda corrió
    # Control: la página entera de la búsqueda sí lo lee, una vez.
    with CaptureQueriesContext(connection) as page:
        assert client.get(url).status_code == 200
    assert (_profile_reads(panel), _profile_reads(page)) == (0, 1)


def _seed_listed(n):
    """Una pieza de cada cosa que listan el sitemap y los feeds, firmada y reseñada. Devuelve
    las direcciones que el sitemap tiene que enseñar."""
    section = Section.objects.create(slug=f"seccion-{n}", name=f"Sección {n}")
    guest = Contributor.objects.create(slug=f"firma-{n}", display_name=f"Firma {n}")
    member = Contributor.objects.create(
        slug=f"integrante-{n}", display_name=f"Integrante {n}", is_member=True
    )
    article = make_published_article(slug=f"texto-{n}", section=section)
    ArticleContributor.objects.create(article=article, contributor=guest)
    poem = make_published_poem(slug=f"poema-{n}")
    PoemContributor.objects.create(poem=poem, contributor=member, position=1)
    publisher = Publisher.objects.create(slug=f"editorial-{n}", name=f"Editorial {n}")
    author = BookAuthor.objects.create(slug=f"autora-{n}", name=f"Autora {n}")
    work = Work.objects.create(slug=f"obra-{n}", title=f"Obra {n}", publisher=publisher)
    work.authors.add(author)
    ReviewedWork.objects.create(article=article, work=work)
    pieces = [
        section,
        guest,
        member,
        article,
        poem,
        publisher,
        author,
        work,
        Collection.objects.create(
            slug=f"coleccion-{n}", title=f"Colección {n}", status=PublishStatus.PUBLISHED
        ),
        Page.objects.create(
            slug=f"pagina-{n}", title=f"Página {n}", body="<p>x</p>", status=PublishStatus.PUBLISHED
        ),
        make_event(slug=f"actividad-{n}"),
        make_publication(slug=f"libro-{n}"),
        make_recording(slug=f"lectura-{n}", kind=Recording.Kind.AUDIO),
    ]
    return [piece.get_absolute_url() for piece in pieces]


def _listed_models(name):
    """Los modelos de lo que lista el sitemap o un feed."""
    listings = (
        [s().items() for s in SITEMAPS.values()] if name == "sitemap" else [FEEDS[name].items()]
    )
    return {items.model for items in listings if isinstance(items, QuerySet)}


# Lo largo que escribe cada feed: la entradilla de cada texto y la descripción de cada registro.
WRITTEN_TEXT = {"feed": {(Article, "excerpt")}, "recordings_feed": {(Recording, "description")}}


@pytest.mark.parametrize("name", ["sitemap", "feed", "recordings_feed"])
def test_a_listing_does_not_read_the_long_text_of_what_it_lists(client, name):
    """El sitemap y los feeds leen de cada pieza solo lo que escriben: las filas enteras llevan
    el cuerpo de cada texto, la transcripción de cada registro y la biografía de cada firma."""
    article_url = _seed_listed(0)[3]
    SiteProfile.load()
    models = _listed_models(name)
    long_columns = {
        f'"{model._meta.db_table}"."{field.column}"'
        for model in models
        for field in model._meta.concrete_fields
        if isinstance(field, TextField) and (model, field.name) not in WRITTEN_TEXT.get(name, ())
    }
    with CaptureQueriesContext(connection) as queries:
        assert client.get(reverse(name)).status_code == 200
    sql = " ".join(query["sql"] for query in queries)
    # Control: el listado consultó la tabla de cada cosa que lista.
    assert all(f'FROM "{model._meta.db_table}"' in sql for model in models)
    assert {column for column in long_columns if column in sql} == set()
    # Control: la ficha de un texto sí lee su cuerpo, y así se escribe en la consulta.
    with CaptureQueriesContext(connection) as page:
        assert client.get(article_url).status_code == 200
    assert '"content_article"."body"' in " ".join(query["sql"] for query in page)


@pytest.mark.parametrize("name", ["sitemap", "feed", "recordings_feed"])
def test_a_listing_costs_the_same_with_one_piece_of_each_or_three(
    client, name, django_capture_on_commit_callbacks
):
    """Lo que la dirección de cada pieza pide viene en la consulta de su lista: un campo que
    faltara costaría una consulta por pieza. Cada siembra se confirma, como en el panel, para que
    el listado no salga de su caché."""
    SiteProfile.load()
    with django_capture_on_commit_callbacks(execute=True):
        _seed_listed(0)
    with CaptureQueriesContext(connection) as one:
        assert client.get(reverse(name)).status_code == 200
    with django_capture_on_commit_callbacks(execute=True):
        _seed_listed(1)
        last = _seed_listed(2)
    with CaptureQueriesContext(connection) as three:
        body = client.get(reverse(name)).content.decode()
    # Control: el listado enseña lo de la última siembra: el feed, su texto; el pódcast, su
    # registro.
    expected = {"sitemap": last, "feed": [last[3]], "recordings_feed": [last[-1]]}[name]
    assert [url for url in expected if url not in body] == []
    assert len(three) == len(one), "una consulta más por pieza"


def test_a_publisher_page_costs_the_same_with_one_publication_or_ten(client):
    """Cada tarjeta nombra la editorial de su publicación, que llega en la consulta de la lista."""
    publisher = Publisher.objects.create(slug="editorial-z", name="Editorial Z")
    url = publisher.get_absolute_url()
    make_publication(slug="libro-0", title="Libro 0", publisher=publisher)
    SiteProfile.load()
    with CaptureQueriesContext(connection) as one:
        assert client.get(url).status_code == 200
    for n in range(1, 10):
        make_publication(slug=f"libro-{n}", title=f"Libro {n}", publisher=publisher)
    with CaptureQueriesContext(connection) as ten:
        page = client.get(url).content.decode()
    assert "Libro 9" in page  # control: la ficha enseña las diez
    assert len(ten) == len(one), "una consulta más por publicación"


@pytest.mark.parametrize("model", ["publication", "recording"])
def test_an_index_does_not_read_who_takes_part_and_the_page_does(client, model):
    """Las tarjetas de los índices no dicen quién participa; la ficha, sí."""
    voice = Contributor.objects.create(slug="voz", display_name="Voz Participante", is_member=True)
    if model == "publication":
        piece, index = make_publication(slug="libro"), reverse("showcase:publication_index")
    else:
        piece, index = make_recording(slug="lectura"), reverse("media:recording_index")
    piece.participants.add(voice)
    table = f'"{piece.participants.through._meta.db_table}"'
    with CaptureQueriesContext(connection) as listing:
        assert piece.get_absolute_url() in client.get(index).content.decode()
    with CaptureQueriesContext(connection) as page:
        assert "Voz Participante" in client.get(piece.get_absolute_url()).content.decode()

    def reads(queries):
        return any(table in query["sql"] for query in queries)

    assert (reads(listing), reads(page)) == (False, True)


def test_the_article_page_costs_the_same_with_one_editorial_note_or_five(client, editor, groups):
    """Cada nota de la ficha se nombra y se firma con su autor, que llega en la consulta de las
    notas."""
    article = make_article(owner=editor)
    item = {"content_type": ContentType.objects.get_for_model(Article), "object_id": article.pk}
    members = [editor]
    for n in range(1, 5):
        member = get_user_model().objects.create_user(f"editora_{n}", password="pw", is_staff=True)
        member.groups.add(groups["editor"])
        members.append(member)
    url = reverse("admin:content_article_change", args=[article.pk])
    client.force_login(editor)
    EditorialNote.objects.create(**item, author=editor, body="Revisar la fecha.")
    client.get(url)  # en caliente
    with CaptureQueriesContext(connection) as one:
        assert client.get(url).status_code == 200
    for member in members[1:]:
        EditorialNote.objects.create(**item, author=member, body="Revisar la fecha.")
    with CaptureQueriesContext(connection) as five:
        page = client.get(url).content.decode()
    # Control: la ficha nombra cada nota con su autor.
    assert [m.username for m in members if f"Nota de {m.username}," not in page] == []
    assert len(five) == len(one), "una consulta más por nota"


@pytest.mark.parametrize("page", ["publication", "poem", "article"])
def test_a_book_costs_the_same_with_3_pieces_or_30(client, page):
    """El índice de la página del libro y las vecinas de cada pieza salen de una consulta por
    clase, sin el cuerpo de las piezas: no crecen con el libro."""
    book = make_edition(status=EditorialStatus.PUBLISHED, dedication="A quien lee.")
    EditionEpigraph.objects.create(edition=book, text="Un epígrafe", source="Una fuente")
    parts = [EditionPart.objects.create(edition=book, title=f"Parte {n}") for n in range(3)]
    prologue = make_published_article(edition=book, position=0, title="Prólogo")
    poem = make_published_poem(edition=book, part=parts[0], position=10, title="I")
    make_published_poem(edition=book, part=parts[0], position=20, title="II")
    url = {
        "publication": book.get_absolute_url(),
        "poem": poem.get_absolute_url(),
        "article": prologue.get_absolute_url(),
    }[page]
    SiteProfile.load()
    client.get(url)  # en caliente
    with CaptureQueriesContext(connection) as three:
        assert client.get(url).status_code == 200
    for n in range(27):
        kind = make_published_article if n % 9 == 0 else make_published_poem
        kind(edition=book, part=parts[n % 3], position=30 + n, title=f"Pieza {n}")
    with CaptureQueriesContext(connection) as thirty:
        content = client.get(url).content.decode()
    # Control: la página del libro enseña las treinta; la de una pieza, sus vecinas en el libro.
    assert ("Pieza 26" in content) == (page == "publication")
    assert "Índice" in content
    assert len(thirty) == len(three), "una consulta más por pieza"


@pytest.mark.parametrize("page", ["publication", "poem", "article"])
def test_the_index_and_the_neighbors_of_a_book_do_not_read_the_body_of_its_pieces(client, page):
    """El índice de la página del libro y las vecinas de cada pieza leen de cada una su título, su
    dirección y su lugar: un libro tiene decenas de piezas, y sus cuerpos no se enseñan."""
    book = make_edition(status=EditorialStatus.PUBLISHED)
    prologue = make_published_article(edition=book, position=0, title="Prólogo")
    poem = make_published_poem(edition=book, position=10, title="I")
    make_published_poem(edition=book, position=20, title="II")
    make_published_article(edition=book, position=30, title="Notas")
    url = {
        "publication": book.get_absolute_url(),
        "poem": poem.get_absolute_url(),
        "article": prologue.get_absolute_url(),
    }[page]
    with CaptureQueriesContext(connection) as queries:
        assert client.get(url).status_code == 200
    of_the_book = [q["sql"] for q in queries if f'"edition_id" = {book.pk}' in q["sql"]]
    # Control: el índice o las vecinas consultan las piezas del libro, una vez por clase.
    tables = ("content_poem", "content_article")
    assert {table for table in tables for sql in of_the_book if f'FROM "{table}"' in sql} == set(
        tables
    )
    assert [sql for sql in of_the_book if '"body"' in sql] == []


PAGES_THAT_NAME_THE_BOOK = [
    "poems",
    "texts",
    "collection",
    "search",
    "recording",
    "home",
    "featured",
    "neighbors",
    "feed",
]


@pytest.mark.parametrize("page", PAGES_THAT_NAME_THE_BOOK)
def test_naming_the_book_of_a_piece_costs_no_query(client, page):
    """Las páginas que nombran el libro de una pieza al lado de su título hacen las mismas
    consultas con las piezas en un libro que sueltas: el libro y su publicación llegan con la
    consulta de su lista. Entre ellas, la de un poema que sigue suelto, cuya vecina por fecha
    pasa al libro."""
    SiteProfile.load()
    voice = Contributor.objects.create(slug="voz", display_name="Voz")
    recording = make_recording(slug="lectura", featured=page != "featured")
    poems = [
        make_published_poem(slug=f"poema-{n}", body="salitre", recording=recording)
        for n in range(3)
    ]
    articles = [make_published_article(slug=f"texto-{n}", body="<p>salitre</p>") for n in range(3)]
    # El más reciente: su vecino anterior es el último de los otros.
    loose_poem = make_published_poem(slug="suelto")
    collection = Collection.objects.create(slug="mar", title="Mar", status=PublishStatus.PUBLISHED)
    for n, piece in enumerate((*poems, *articles)):
        piece.authors.add(voice)
        link = CollectionPoem if piece in poems else CollectionArticle
        link.objects.create(collection=collection, position=n, **{piece._meta.model_name: piece})
    if page == "featured":
        profile = SiteProfile.load()
        profile.featured_poem = poems[0]
        profile.save()
    url = {
        "poems": reverse("content:poem_index"),
        "texts": reverse("content:text_archive"),
        "collection": collection.get_absolute_url(),
        "search": reverse("site:search") + "?q=salitre",
        "recording": recording.get_absolute_url(),
        "home": reverse("site:home"),
        "featured": reverse("site:home"),
        "neighbors": loose_poem.get_absolute_url(),
        "feed": reverse("feed"),
    }[page]
    client.get(url)  # en caliente
    # Lo que se mide se arma de nuevo: el feed sale de su caché hasta que cambia lo que lista, que
    # es lo que avisa `bump_generation` al guardar una pieza.
    bump_generation()
    with CaptureQueriesContext(connection) as loose:
        assert client.get(url).status_code == 200
    book = make_edition(
        status=EditorialStatus.PUBLISHED, publication=make_publication(title="Libro del mar")
    )
    part = EditionPart.objects.create(edition=book, title="I. La orilla")
    moved = {"edition": book, "part": part, "in_listings": True}
    Poem.objects.exclude(pk=loose_poem.pk).update(**moved)
    Article.objects.update(**moved)
    bump_generation()
    with CaptureQueriesContext(connection) as in_book:
        content = client.get(url).content.decode()
    # Control: la página nombra el libro.
    assert "Libro del mar" in content
    assert len(in_book) == len(loose), "una consulta más por pieza de libro"


@pytest.mark.parametrize("member", [True, False])
def test_the_publications_of_a_person_cost_the_same_with_one_of_each_or_five(client, member):
    """La ficha de una persona enseña las publicaciones en que participa, lo que firma en ellas y lo
    que firma en los libros de otras personas. Las cubiertas, las editoriales, quienes participan,
    las partes y las firmas llegan cada una en su consulta, y no crecen con las publicaciones ni con
    las piezas."""
    voice = Contributor.objects.create(slug="voz", display_name="Voz", is_member=member)

    def seed(n):
        """Una publicación suya que se lee en el sitio, otra que no y un libro ajeno; en los dos que
        se leen, un poema y un texto que firma con otra persona, en una parte."""
        other = Contributor.objects.create(slug=f"otra-{n}", display_name=f"Otra {n}")
        for name, hers, readable in (
            ("Libro", True, True),
            ("Fanzine", True, False),
            ("Ajeno", False, True),
        ):
            slug = f"{name.lower()}-{n}"
            publication = make_publication(
                title=f"{name} {n}",
                cover=make_image(slug),
                publisher=Publisher.objects.create(slug=slug, name=f"Editorial de {name} {n}"),
            )
            publication.participants.add(other, *([voice] if hers else []))
            if not readable:
                continue
            book = make_edition(status=EditorialStatus.PUBLISHED, publication=publication)
            part = EditionPart.objects.create(edition=book, title=f"Parte de {name} {n}")
            for make in (make_published_poem, make_published_article):
                piece = make(title=f"Pieza de {name} {n}", edition=book, part=part)
                piece.authors.add(voice, other)

    url = voice.get_absolute_url()
    seed(0)
    SiteProfile.load()
    client.get(url)  # en caliente
    with CaptureQueriesContext(connection) as one:
        assert client.get(url).status_code == 200
    for n in range(1, 5):
        seed(n)
    with CaptureQueriesContext(connection) as five:
        content = client.get(url).content.decode()
    # Control: la ficha enseña lo de la última tanda.
    for shown in ("Libro 4", "Fanzine 4", "Pieza de Libro 4", "Pieza de Ajeno 4", "Otra 4"):
        assert shown in content, shown
    assert len(five) == len(one), "una consulta más por publicación o por pieza"
