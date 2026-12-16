"""La página del libro y la lectura en orden, por HTTP.

La página de una publicación con su libro publicado enseña la dedicatoria, los epígrafes, el
índice por partes y el colofón; el índice enseña solo lo publicado y, si falta algo, avisa que es
una muestra. Sin el libro publicado, la página no tiene índice: lo ven en la vista previa el
equipo y la autora del libro. Cada pieza del libro lleva en su página el libro y su parte, y sus
puertas «anterior» y «siguiente» siguen el orden del libro.
"""

import json

import pytest
from django.contrib.auth import get_user_model

from apps.content.models import Edition, EditionEpigraph, EditionPart, EditorialStatus
from apps.people import roles
from config.origin import absolute_url
from tests.factories import (
    make_article,
    make_edition,
    make_poem,
    make_publication,
    make_published_article,
    make_published_poem,
    publish,
    soup,
)

pytestmark = pytest.mark.django_db
S = EditorialStatus
BANNER = "Vista previa: no publicado"
BOOK_URL = "/publicacion/nombre-del-libro/"
INDEX_URL = f"{BOOK_URL}#{Edition.INDEX_ANCHOR}"


@pytest.fixture
def other_author(groups):
    user = get_user_model().objects.create_user("otra_autora", password="pw", is_staff=True)
    user.groups.add(groups[roles.AUTHOR])
    return user


def _book(status=S.PUBLISHED, published=True, owner=None):
    """«Nombre del libro»: un prólogo, la parte I con tres poemas (el II, sin publicar), la parte II
    con uno y unas notas, en ese orden de lectura, que no es el de alta."""
    publication = make_publication(
        slug="nombre-del-libro", title="Nombre del libro", published=published
    )
    book = make_edition(
        publication=publication,
        status=status,
        owner=owner,
        dedication="A quien lee.",
        colophon="Se armó en el taller.",
    )
    EditionEpigraph.objects.create(edition=book, text="Segundo epígrafe", position=1)
    EditionEpigraph.objects.create(
        edition=book, text="Primer epígrafe", source="Una fuente", position=0
    )
    first = EditionPart.objects.create(
        edition=book,
        title="I. Los bordes",
        epigraph="Epígrafe de la parte",
        epigraph_source="Fuente de la parte",
    )
    second = EditionPart.objects.create(edition=book, title="II. El centro")
    common = {"edition": book, "owner": owner}
    pieces = {
        "notas": make_published_article(
            slug="nombre-del-libro-notas", title="Notas", position=60, **common
        ),
        "i-2": make_published_poem(
            slug="nombre-del-libro-i-2", title="I", part=second, position=50, **common
        ),
        "iii": make_published_poem(
            slug="nombre-del-libro-iii", title="III", part=first, position=40, **common
        ),
        "ii": make_poem(slug="nombre-del-libro-ii", title="II", part=first, position=30, **common),
        "i": make_published_poem(
            slug="nombre-del-libro-i", title="I", part=first, position=20, **common
        ),
        "prologo": make_published_article(
            slug="nombre-del-libro-prologo", title="Prólogo", position=10, **common
        ),
    }
    return book, pieces


def _epigraph(quote):
    """Un epígrafe como se lee: el texto y, si la tiene, su fuente tras una raya."""
    text = quote.p.get_text(" ", strip=True)
    return f"{text} — {quote.footer.get_text(strip=True)}" if quote.footer else text


def _index(page):
    """El índice como se lee: cada parte entre corchetes, con su epígrafe, y cada pieza con adónde
    lleva (o «sin enlace»)."""
    lines = []

    def piece(item):
        link = item.select_one("a")
        return f"{item.get_text(strip=True)} → {link['href'] if link else 'sin enlace'}"

    for item in page.select(".libro-indice > li"):
        if "libro-parte" in item.get("class", []):
            heading = item.select_one("h3").get_text(strip=True)
            lines.append(
                " ".join([f"[{heading}]", *map(_epigraph, item.select(".libro-epigrafe"))])
            )
            lines += [piece(inner) for inner in item.select("ol > li")]
        else:
            lines.append(piece(item))
    return lines


def _is_preview(response):
    return (
        response.status_code == 200
        and BANNER in response.content.decode()
        and response.get("X-Robots-Tag") == "noindex"
        and "no-store" in response.get("Cache-Control", "")
    )


def _doors(page):
    """Las puertas del pie: (rótulo, texto, adónde lleva o None)."""
    doors = []
    for item in page.select(".pie-entidad li"):
        link = item.select_one("a")
        doors.append(
            (
                item.select_one(".rotulo").get_text(strip=True),
                (link or item.select_one(".sin-enlace")).get_text(strip=True),
                link["href"] if link else None,
            )
        )
    return doors


def _neighbor_doors(page):
    """Las puertas a las vecinas: las que dicen «anterior» o «siguiente»."""
    return [door for door in _doors(page) if {"anterior", "siguiente"} & set(door[0].split())]


def _kicker(page):
    kicker = page.select_one(".lectura-ancla .kicker")
    link = kicker.select_one("a")
    return " ".join(kicker.get_text(" ", strip=True).split()), link["href"] if link else None


# ── La página de la publicación ──────────────────────────────────────────────────────────────


def test_the_page_of_a_published_book_has_its_paratexts_and_its_index_by_parts(client):
    book, pieces = _book()
    page = soup(client, BOOK_URL)

    section = page.select_one(".libro")
    assert section.select_one(".libro-dedicatoria").get_text(strip=True) == "A quien lee."
    epigraphs = [_epigraph(quote) for quote in section.select(".libro-portadilla .libro-epigrafe")]
    assert epigraphs == ["Primer epígrafe — Una fuente", "Segundo epígrafe"]
    # El índice tiene su propia dirección, a la que llevan sus piezas.
    assert page.select_one(f"#{Edition.INDEX_ANCHOR}").get_text(strip=True) == "Índice"
    assert _index(page) == [
        "Prólogo → /texto/nombre-del-libro-prologo/",
        "[I. Los bordes] Epígrafe de la parte — Fuente de la parte",
        "I → /poema/nombre-del-libro-i/",
        "III → /poema/nombre-del-libro-iii/",
        "[II. El centro]",
        "I → /poema/nombre-del-libro-i-2/",
        "Notas → /texto/nombre-del-libro-notas/",
    ]
    # El II no está publicado: no sale, y el índice avisa que es una muestra.
    assert "Muestra" in section.select_one(".libro-muestra").get_text()
    assert section.select_one(".libro-colofon").get_text(strip=True) == "Se armó en el taller."

    publish(pieces["ii"])
    page = soup(client, BOOK_URL)
    assert "II → /poema/nombre-del-libro-ii/" in _index(page)
    assert page.select_one(".libro-muestra") is None
    assert page.select_one(".libro-indice"), "control: el índice sigue ahí"


def test_a_publication_without_a_book_has_no_index(client, editor):
    make_publication(slug="sin-libro", title="Sin libro")
    client.force_login(editor)
    response = client.get("/publicacion/sin-libro/")
    page = soup(client, "/publicacion/sin-libro/")
    assert page.select_one("h1").get_text(strip=True) == "Sin libro", "control: es su página"
    assert page.select_one(".libro") is None
    assert response.status_code == 200 and not _is_preview(response)


def test_without_its_book_published_the_page_has_no_index_and_its_team_previews_it(
    client, editor, autor, other_author
):
    _book(status=S.IN_REVIEW, owner=autor)
    response = client.get(BOOK_URL)
    page = soup(client, BOOK_URL)
    assert page.select_one("h1").get_text(strip=True) == "Nombre del libro"
    assert page.select_one(".libro") is None
    assert not _is_preview(response)

    for person in (editor, autor):
        client.force_login(person)
        response = client.get(BOOK_URL)
        assert _is_preview(response), person
        page = soup(client, BOOK_URL)
        # Todo el libro, en su orden, y nada enlazado: ninguna pieza tiene página todavía.
        assert _index(page) == [
            "Prólogo → sin enlace",
            "[I. Los bordes] Epígrafe de la parte — Fuente de la parte",
            "I → sin enlace",
            "II → sin enlace",
            "III → sin enlace",
            "[II. El centro]",
            "I → sin enlace",
            "Notas → sin enlace",
        ], person
        assert page.select_one(".libro-muestra") is None

    client.force_login(other_author)
    response = client.get(BOOK_URL)
    assert response.status_code == 200 and not _is_preview(response)
    assert soup(client, BOOK_URL).select_one(".libro") is None


def test_a_book_without_pieces_to_read_says_so(client, editor):
    book = make_edition(publication=make_publication(slug="vacio", title="Vacío"))
    client.force_login(editor)
    page = soup(client, book.get_absolute_url())
    assert page.select_one(f"#{Edition.INDEX_ANCHOR}"), "control: el índice está en la página"
    assert page.select_one(".libro .empty").get_text(strip=True) == (
        "Todavía no hay poemas ni textos del libro para leer aquí."
    )
    make_poem(edition=book, title="I")
    page = soup(client, book.get_absolute_url())
    assert page.select_one(".libro .empty") is None
    assert _index(page) == ["I → sin enlace"]


def test_the_author_previews_the_page_of_her_book_before_its_publication_is_published(
    client, editor, autor, other_author
):
    """La ficha del catálogo es del equipo, y la autora no la ve en el panel: la página se le abre
    por su libro."""
    _book(status=S.DRAFT, published=False, owner=autor)
    assert client.get(BOOK_URL).status_code == 404
    client.force_login(other_author)
    assert client.get(BOOK_URL).status_code == 404
    for person in (autor, editor):
        client.force_login(person)
        assert _is_preview(client.get(BOOK_URL)), person
        assert "Prólogo → sin enlace" in _index(soup(client, BOOK_URL)), person


# ── La página de una pieza del libro ─────────────────────────────────────────────────────────


def test_the_page_of_a_poem_of_a_book_names_its_book_and_its_part(client):
    book, pieces = _book()
    page = soup(client, pieces["iii"].get_absolute_url())

    assert _kicker(page) == ("Nombre del libro · I. Los bordes", INDEX_URL)
    assert page.select_one("h1").get_text(strip=True) == "III"
    assert page.title.get_text().startswith("III · Nombre del libro — ")
    assert page.select_one('meta[property="og:title"]')["content"] == "III · Nombre del libro"
    assert _doors(page)[0] == ("Índice", "Nombre del libro", INDEX_URL)
    # El índice está en la página del libro, con la dirección a la que lleva la cejilla.
    assert soup(client, BOOK_URL).select_one(f"#{Edition.INDEX_ANCHOR}") is not None

    # Un poema suelto, como siempre: «Poemas» y su propio título.
    loose = make_published_poem(slug="suelto", title="Suelto")
    page = soup(client, loose.get_absolute_url())
    assert _kicker(page) == ("Poemas", "/poemas/")
    assert page.title.get_text().startswith("Suelto — ")
    assert _doors(page)[0] == ("Índice", "Todos los poemas", "/poemas/")

    # El título para buscadores, si lo tiene, manda.
    pieces["iii"].seo_title = "Tercero de los bordes"
    pieces["iii"].save()
    page = soup(client, pieces["iii"].get_absolute_url())
    assert page.title.get_text().startswith("Tercero de los bordes — ")


def test_the_neighbors_of_a_piece_of_a_book_follow_its_reading_order(client):
    """De una parte a otra y de un texto a un poema, sin el II, que no está publicado. La vecina
    de otra parte dice cuál."""
    book, pieces = _book()
    loose = make_published_poem(slug="suelto", title="Suelto")
    url = {name: piece.get_absolute_url() for name, piece in pieces.items()}

    def neighbors(name):
        return _neighbor_doors(soup(client, url[name]))

    assert neighbors("prologo") == [("Poema siguiente · I. Los bordes", "I", url["i"])]
    assert neighbors("i") == [
        ("Texto anterior", "Prólogo", url["prologo"]),
        ("Poema siguiente", "III", url["iii"]),
    ]
    assert neighbors("iii") == [
        ("Poema anterior", "I", url["i"]),
        ("Poema siguiente · II. El centro", "I", url["i-2"]),
    ]
    assert neighbors("i-2") == [
        ("Poema anterior · I. Los bordes", "III", url["iii"]),
        ("Texto siguiente", "Notas", url["notas"]),
    ]
    assert neighbors("notas") == [("Poema anterior · II. El centro", "I", url["i-2"])]
    # Control: un poema suelto no tiene por vecinas las piezas del libro, que no salen en las
    # listas; con otro poema suelto, más reciente, sí lo tiene a él.
    assert _neighbor_doors(soup(client, loose.get_absolute_url())) == []
    other = make_published_poem(slug="otro-suelto", title="Otro suelto")
    assert _neighbor_doors(soup(client, loose.get_absolute_url())) == [
        ("Poema anterior", "Otro suelto", other.get_absolute_url())
    ]


def test_the_preview_of_a_piece_has_the_neighbors_it_will_have(client, editor):
    book, pieces = _book()
    client.force_login(editor)
    response = client.get(pieces["ii"].get_absolute_url())
    assert _is_preview(response)
    page = soup(client, pieces["ii"].get_absolute_url())
    url = {name: piece.get_absolute_url() for name, piece in pieces.items()}
    assert _neighbor_doors(page) == [
        ("Poema anterior", "I", url["i"]),
        ("Poema siguiente", "III", url["iii"]),
    ]


def test_the_preview_of_a_piece_of_an_unpublished_book_names_its_book_without_a_link(
    client, editor
):
    book, pieces = _book(status=S.APPROVED)
    client.force_login(editor)
    poem = pieces["iii"]
    assert _is_preview(client.get(poem.get_absolute_url()))
    page = soup(client, poem.get_absolute_url())
    assert _kicker(page) == ("Nombre del libro · I. Los bordes", None)
    assert _doors(page)[0] == ("Índice", "Nombre del libro", None)
    # Las vecinas tampoco tienen página todavía: no hay puertas a ellas.
    assert _neighbor_doors(page) == []
    # Control: con el libro publicado, la cejilla y el índice llevan al índice.
    publish(book)
    page = soup(client, poem.get_absolute_url())
    assert _kicker(page) == ("Nombre del libro · I. Los bordes", INDEX_URL)


def _structured_data(page):
    """El JSON-LD del texto (el de la página; el del sitio es el de la organización)."""
    for script in page.select('script[type="application/ld+json"]'):
        data = json.loads(script.string)
        if data["@type"] == "Article":
            return data
    raise AssertionError("sin el JSON-LD del texto")


def test_a_text_of_a_book_says_in_its_structured_data_which_book_it_is_part_of(client, editor):
    book, pieces = _book()
    page = soup(client, pieces["prologo"].get_absolute_url())
    assert page.title.get_text().startswith("Prólogo · Nombre del libro — ")
    assert _structured_data(page)["isPartOf"] == {
        "@type": "Book",
        "name": "Nombre del libro",
        "url": absolute_url(BOOK_URL),
    }
    loose = make_published_article(slug="suelto", title="Suelto")
    assert "isPartOf" not in _structured_data(soup(client, loose.get_absolute_url()))
    # Con el libro sin publicar, en la vista previa, no dice de qué libro es: no hay página.
    book.status = S.APPROVED
    book.save()
    client.force_login(editor)
    page = soup(client, pieces["prologo"].get_absolute_url())
    assert "isPartOf" not in _structured_data(page)
    assert page.select_one("h1").get_text(strip=True) == "Prólogo", "control: es su página"


def test_a_draft_text_of_a_book_is_previewed_with_its_book(client, autor):
    """Una pieza sin publicar de un libro publicado: la vista previa la enseña en su libro, con la
    cejilla que lleva al índice."""
    book, pieces = _book(owner=autor)
    draft = make_article(
        slug="nombre-del-libro-epilogo", title="Epílogo", edition=book, position=70, owner=autor
    )
    client.force_login(autor)
    assert _is_preview(client.get(draft.get_absolute_url()))
    page = soup(client, draft.get_absolute_url())
    assert _kicker(page) == ("Nombre del libro", INDEX_URL)
    assert _doors(page)[0] == ("Índice", "Nombre del libro", INDEX_URL)
    assert _neighbor_doors(page) == [
        ("Texto anterior", "Notas", pieces["notas"].get_absolute_url())
    ]
