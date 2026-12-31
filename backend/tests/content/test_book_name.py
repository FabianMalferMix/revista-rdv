"""El nombre del libro fuera del libro, por HTTP.

Fuera de su libro, una pieza lleva el nombre del libro al lado del título, «I · Nombre del libro»:
en las filas de las listas y de las colecciones, en la búsqueda, en la página de un registro, en la
tirada y en el poema destacado de la portada, en las puertas a las vecinas por fecha y en el RSS.
Una pieza suelta se nombra solo por su título. En la ficha de una persona, lo que firma en un libro
va dentro de él (tests/site/test_person_publications.py).
"""

from datetime import timedelta
from xml.etree import ElementTree

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.content.models import (
    ArticleType,
    Collection,
    CollectionArticle,
    CollectionPoem,
    EditionPart,
    EditorialStatus,
)
from apps.media.models import Recording
from apps.people.models import Contributor
from apps.showcase.models import SiteProfile
from tests.factories import (
    SEARCH_PANEL_HEADERS,
    make_edition,
    make_poem,
    make_publication,
    make_published_article,
    make_published_poem,
    make_recording,
    soup,
)

pytestmark = pytest.mark.django_db
S = EditorialStatus
BOOK = "Nombre del libro"
# Lo que dicen las dos piezas: la búsqueda las encuentra por esta palabra.
WORD = "salitre"


@pytest.fixture
def ana():
    return Contributor.objects.create(slug="ana", display_name="Ana", is_member=True)


@pytest.fixture
def pieces(ana):
    """«Nombre del libro», publicado: un prólogo sin parte, que sale en las listas, la parte «I. Los
    bordes» con un «I», que también sale, y un «II» sin publicar, y la «II. El centro» con otro
    «I». Fuera del libro, «Marea» y «Crónica». Todo lo firma Ana, y todo dice «salitre»."""
    publication = make_publication(slug="nombre-del-libro", title=BOOK, year=2024, kind="libro")
    book = make_edition(publication=publication, status=S.PUBLISHED)
    first = EditionPart.objects.create(edition=book, title="I. Los bordes")
    second = EditionPart.objects.create(edition=book, title="II. El centro")
    yesterday = timezone.now() - timedelta(days=1)
    common = {"edition": book, "published_at": yesterday}
    made = {
        "prologo": make_published_article(
            slug="nombre-del-libro-prologo",
            title="Prólogo",
            type=ArticleType.ENSAYO,
            body=f"<p>El {WORD} de la costa.</p>",
            position=10,
            in_listings=True,
            **common,
        ),
        "i": make_published_poem(
            slug="nombre-del-libro-i",
            title="I",
            body=f"El {WORD} en las manos",
            part=first,
            position=20,
            in_listings=True,
            **common,
        ),
        "ii": make_poem(
            slug="nombre-del-libro-ii", title="II", body=WORD, edition=book, part=first, position=30
        ),
        "i-2": make_published_poem(
            slug="nombre-del-libro-i-2",
            title="I",
            body=f"Otro {WORD}",
            part=second,
            position=40,
            **common,
        ),
        "marea": make_published_poem(slug="marea", title="Marea", body=f"Sube el {WORD}"),
        "cronica": make_published_article(
            slug="cronica", title="Crónica", body=f"<p>Un {WORD} de crónica.</p>"
        ),
    }
    for piece in made.values():
        piece.authors.add(ana)
    return made


def _title(link):
    """El texto del enlace de una pieza y, aparte, el del libro que lleva al lado."""
    book = link.select_one(".titulo-libro")
    return (link.get_text(), book.get_text() if book else None)


def _rows(page):
    """El título de cada pieza de las listas de la página (sus filas, sus tarjetas y sus
    cuartillas), como lo da `_title`."""
    return [
        _title(link)
        for link in page.select(".fila-titulo a, .tarjeta-titulo a, .cuartilla-titulo a")
    ]


def _named(title):
    """Cómo sale en una fila una pieza del libro: su título, con el libro al lado."""
    return (f"{title} · {BOOK}", f" · {BOOK}")


def test_the_rows_of_the_listings_name_the_book_of_a_piece_and_not_of_a_loose_one(client, pieces):
    poems = _rows(soup(client, reverse("content:poem_index")))
    assert _named("I") in poems
    assert ("Marea", None) in poems
    texts = _rows(soup(client, reverse("content:text_archive")))
    assert _named("Prólogo") in texts
    assert ("Crónica", None) in texts
    # La portada enseña la obra en tarjetas y en cuartillas, con el libro al lado igual.
    home = [
        _title(link)
        for link in soup(client, reverse("site:home")).select(
            ".tarjeta-titulo a, .cuartilla-titulo a"
        )
    ]
    assert {_named("I"), ("Marea", None), _named("Prólogo"), ("Crónica", None)} <= set(home)


def test_a_collection_names_the_book_of_its_pieces(client, pieces):
    collection = Collection.objects.create(slug="mar", title="Mar", status="published")
    CollectionPoem.objects.create(collection=collection, poem=pieces["i-2"], position=0)
    CollectionPoem.objects.create(collection=collection, poem=pieces["marea"], position=1)
    CollectionArticle.objects.create(collection=collection, article=pieces["prologo"], position=2)
    rows = _rows(soup(client, collection.get_absolute_url()))
    # El «I» de la parte II no sale en las listas por fecha, pero en una colección sí.
    assert rows == [_named("I"), ("Marea", None), _named("Prólogo")]


def _results(page):
    """Cada resultado de la búsqueda: su título y lo que dice al lado."""
    found = []
    for item in page.select(".search-list li"):
        meta = item.select_one(".meta")
        found.append((item.a.get_text(), meta.get_text() if meta else None))
    return found


@pytest.mark.parametrize("panel", [False, True])
def test_the_search_names_the_book_and_the_part_of_a_piece(client, pieces, panel):
    headers = SEARCH_PANEL_HEADERS if panel else {}
    page = soup(client, f"{reverse('site:search')}?q={WORD}", headers=headers)
    # Los dos «I» del libro se distinguen por su parte; el «II» sin publicar no sale.
    assert sorted(_results(page)) == [
        ("Crónica", "Reseña"),
        (f"I · {BOOK}", "I. Los bordes"),
        (f"I · {BOOK}", "II. El centro"),
        ("Marea", None),
        (f"Prólogo · {BOOK}", "Ensayo"),
    ]
    assert len(page.select(".search-list .titulo-libro")) == 3


def test_the_recording_page_names_the_book_of_its_poems(client, pieces):
    recording = make_recording(slug="lectura")
    for key in ("i", "marea"):
        pieces[key].recording = recording
        pieces[key].save()
    page = soup(client, recording.get_absolute_url())
    reads = [link.get_text() for link in page.select(".registro-poema a")]
    assert sorted(reads) == [f"Leer el poema «I · {BOOK}» →", "Leer el poema «Marea» →"]
    doors = page.select(".pie-entidad li")
    read = sorted(door.a.get_text() for door in doors if "Poema registrado" in door.get_text())
    assert read == [f"I · {BOOK}", "Marea"]


def test_the_home_names_the_book_of_the_poem_of_the_tirada_and_of_the_featured_poem(client, pieces):
    for n, key in enumerate(("i", "marea")):
        pieces[key].recording = make_recording(slug=f"lectura-{n}", featured=True, position=n)
        pieces[key].save()
    page = soup(client, reverse("site:home"))
    signed = [line.get_text() for line in page.select(".pliego-firma")]
    assert signed == [f"Ana, «I · {BOOK}»", "Ana, «Marea»"]

    # Sin registros destacados, el poema destacado del perfil.
    Recording.objects.update(featured=False)
    profile = SiteProfile.load()
    for key, expected in (("i", _named("I")), ("marea", ("Marea", None))):
        profile.featured_poem = pieces[key]
        profile.save()
        featured = soup(client, reverse("site:home")).select_one(".featured h2 a")
        assert _title(featured) == expected


def _doors(page):
    return {
        door.select_one(".rotulo").get_text(): door.a.get_text()
        for door in page.select(".pie-entidad li")
        if door.a
    }


def test_the_doors_of_a_loose_piece_name_the_book_of_its_neighbor(client, pieces):
    # Por fecha, el «I» que sale en las listas es de ayer, y «Marea», de hoy: es su vecino.
    doors = _doors(soup(client, pieces["marea"].get_absolute_url()))
    assert doors["Poema siguiente"] == f"I · {BOOK}"
    # Control: en su libro, las vecinas de una pieza no lo repiten.
    doors = _doors(soup(client, pieces["i"].get_absolute_url()))
    assert doors["Texto anterior"] == "Prólogo"
    assert doors["Poema siguiente · II. El centro"] == "I"


def test_the_feed_names_the_book_of_a_text(client, pieces):
    channel = ElementTree.fromstring(client.get(reverse("feed")).content).find("channel")
    titles = [item.findtext("title") for item in channel.findall("item")]
    assert sorted(titles) == ["Crónica", f"Prólogo · {BOOK}"]
