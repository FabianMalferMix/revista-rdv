"""Las publicaciones en la ficha de una persona, por HTTP: lo mismo en la de una integrante y en la
de quien colabora sin serlo.

«Publicaciones» enseña las del catálogo en que participa: abiertas, las que se leen en el sitio, con
lo que firma en ellas, y en cubiertas pequeñas, las demás. Lo que firma en el libro de otra persona
va aparte, en «En otros libros», con el nombre de quienes lo hicieron. Un libro largo no aleja el
resto de la ficha: su índice se pliega por partes o tras sus cinco primeras piezas, y el de un
libro anterior, entero. Que abrir y cerrar un plegado no mueva la cubierta lo comprueba en el
navegador la prueba de humo (tools/ux/browser-smoke.js).
"""

import re

import pytest
from django.urls import reverse

from apps.content.models import EditionPart, EditorialStatus
from apps.people.models import Contributor
from apps.reviews.models import Publisher
from config.breakpoints import CARRIL_WIDE, MEASURE, WIDE, WIDE_FROM_CARRIL, lane_px
from tests import css
from tests.factories import (
    make_edition,
    make_image,
    make_poem,
    make_publication,
    make_published_article,
    make_published_poem,
    publish,
    soup,
)

pytestmark = pytest.mark.django_db
S = EditorialStatus


@pytest.fixture(params=[True, False], ids=["integrante", "colabora"])
def ana(request):
    """Ana Rojas, integrante o no. Firma «Marea», un poema que no va en ningún libro: así también
    tiene ficha si no es integrante, y su título dice en cada prueba que la ficha se pintó."""
    person = Contributor.objects.create(
        slug="ana", display_name="Ana Rojas", is_member=request.param
    )
    make_published_poem(title="Marea").authors.add(person)
    return person


@pytest.fixture
def beto():
    return Contributor.objects.create(slug="beto", display_name="Beto Soto", is_member=True)


@pytest.fixture
def carla():
    """No es integrante ni firma nada publicado: no tiene ficha."""
    return Contributor.objects.create(slug="carla", display_name="Carla Paz")


def _book(owner, title, *stretches, year=2024, **fields):
    """Un libro que se lee en el sitio, de `owner`, que firma sus poemas: «Poema 1», «Poema 2»…
    Cada tramo es (parte, cuántos poemas), con la parte vacía si van sin ninguna."""
    publication = make_publication(title=title, year=year, kind="libro", **fields)
    publication.participants.add(owner)
    book = make_edition(publication=publication, status=S.PUBLISHED)
    number = 0
    for name, count in stretches:
        part = EditionPart.objects.create(edition=book, title=name) if name else None
        for _ in range(count):
            number += 1
            poem = make_published_poem(
                title=f"Poema {number}", body="Un verso", edition=book, part=part, position=number
            )
            poem.authors.add(owner)
    return book


def _section(client, person, title):
    """La sección de la ficha con ese título, o None si no la tiene."""
    page = soup(client, person.get_absolute_url())
    assert "Marea" in page.get_text(), "control: es la ficha, con su contenido"
    return next((h2.parent for h2 in page.select("h2.subhead") if h2.get_text() == title), None)


def _text(node):
    """El texto de un elemento con un espacio donde hay cualquier blanco."""
    return " ".join(node.get_text(" ", strip=True).split())


def _on_arrival(book):
    """El índice de un libro como se lee al entrar, línea por línea. Lo plegado es una sola línea,
    con «▸» delante: lo de dentro no se ve."""
    lines = []
    for line in book.select(".pub-abierta-indice :is(.rotulo, .pieza > a, summary)"):
        if line.name == "summary":
            lines.append(f"▸ {_text(line.select_one('.si-cerrado') or line)}")
        elif line.find_parent("details") is None:
            lines.append(_text(line))
    return lines


def _behind(book):
    """Lo que abre cada línea plegada del índice, en orden."""
    return [
        [_text(line) for line in fold.select(".rotulo, .pieza > a")]
        for fold in book.select("details")
    ]


def _small(publications):
    """Las publicaciones en cubiertas pequeñas, por su título."""
    return [_text(card) for card in publications.select(".pubs-chicas .pub-title")]


def _poems(first, last):
    return [f"Poema {n}" for n in range(first, last + 1)]


# ── Qué publicaciones, y cómo ──────────────────────────────────────────────────────────────


def test_what_can_be_read_is_open_and_the_rest_is_in_small(client, ana):
    """Cada grupo, del año más reciente al más antiguo y, en un mismo año, por título; lo que no
    tiene año, al final. La que no está publicada no sale."""
    for title, year in (("Cobre", 2020), ("Bruma", 2024), ("Agua", 2024), ("Sin fecha", None)):
        _book(ana, title, (None, 1), year=year)
    for title, year, published in (
        ("Eco", 2019, True),
        ("Hilo", 2026, True),
        ("Isla", None, True),
        ("Oculta", 2027, False),
    ):
        make_publication(title=title, year=year, published=published).participants.add(ana)

    publications = _section(client, ana, "Publicaciones")
    opened = publications.select(".pub-abierta")
    assert [_text(book.h3) for book in opened] == ["Agua", "Bruma", "Cobre", "Sin fecha"]
    assert _small(publications) == ["Hilo", "Eco", "Isla"]
    assert "Oculta" not in publications.get_text()
    assert _text(opened[-1].select_one(".meta")) == "Libro", "sin año, no deja su hueco"
    # Solo la primera va grande: las que la siguen son más pequeñas.
    assert ["pub-abierta--anterior" in book["class"] for book in opened] == [
        False,
        True,
        True,
        True,
    ]


def test_an_open_publication_says_what_it_is_with_whom_and_what_it_is_about(
    client, ana, beto, carla
):
    book = _book(
        ana,
        "Correspondencias",
        (None, 1),
        publisher=Publisher.objects.create(slug="verso", name="Ediciones del Verso"),
        synopsis="Cartas que nunca se mandaron.",
        cover=make_image("tapa"),
    )
    book.publication.participants.add(beto, carla)
    url = book.publication.get_absolute_url()

    (card,) = _section(client, ana, "Publicaciones").select(".pub-abierta")
    data, companions = card.select(".pub-abierta-texto > .meta")
    assert _text(data) == "Libro · 2024 · Ediciones del Verso"
    # A sí misma no se nombra, y Carla, que no tiene ficha, va sin enlace.
    assert companions.get_text() == "con Beto Soto y Carla Paz"
    assert [a["href"] for a in companions.select("a")] == [beto.get_absolute_url()]
    assert "Cartas que nunca se mandaron." in card.get_text()
    # La cubierta lleva adonde el título, que ya la nombra: ni se anuncia ni se enfoca.
    cover = card.select_one("a:has(img)")
    assert cover["href"] == card.h3.a["href"] == url
    assert cover["aria-hidden"] == "true" and cover["tabindex"] == "-1"


def test_a_small_publication_says_with_whom(client, ana, beto):
    _book(ana, "La que se lee", (None, 1))
    shared = make_publication(title="Antología", year=2022, kind="fanzine")
    shared.participants.add(ana, beto)
    (card,) = _section(client, ana, "Publicaciones").select(".pub-card")
    assert _text(card.select_one(".muted")) == "Fanzine · 2022"
    assert _text(card.select_one(".meta")) == "con Beto Soto"
    links = [a["href"] for a in card.select("a")]
    assert links == [shared.get_absolute_url(), beto.get_absolute_url()]


def test_without_a_book_to_read_the_newest_publication_goes_large(client, ana):
    for title, year in (("Vieja", 2019), ("Nueva", 2024)):
        make_publication(title=title, year=year, synopsis=f"De {title}.").participants.add(ana)
    publications = _section(client, ana, "Publicaciones")
    (large,) = publications.select(".pub-abierta")
    assert _text(large.h3) == "Nueva" and "De Nueva." in large.get_text()
    assert _on_arrival(large) == [] and "Se lee aquí" not in large.get_text()
    assert _small(publications) == ["Vieja"]


def test_a_shared_book_is_on_the_page_of_everyone_who_made_it(client, ana, beto):
    """También en la de quien no firma nada en él: el libro es de las dos personas."""
    make_published_poem(title="Marea").authors.add(beto)
    _book(ana, "Correspondencias", (None, 2)).publication.participants.add(beto)
    for person, companion, index in (
        (ana, "Beto Soto", ["Se lee aquí", "Poema 1", "Poema 2"]),
        (beto, "Ana Rojas", []),
    ):
        (book,) = _section(client, person, "Publicaciones").select(".pub-abierta")
        assert _text(book.h3) == "Correspondencias"
        assert f"con {companion}" in _text(book)
        assert _on_arrival(book) == index


# ── El índice de lo que firma ──────────────────────────────────────────────────────────────

INDEXES = {
    "con partes": (
        [("I. Los bordes", 5), ("II. El centro", 4)],
        ["Se lee aquí", "▸ I. Los bordes 5 poemas", "▸ II. El centro 4 poemas"],
        [_poems(1, 5), _poems(6, 9)],
    ),
    "sin partes": (
        [(None, 12)],
        ["Se lee aquí", *_poems(1, 5), "▸ Ver los 12 poemas"],
        [_poems(6, 12)],
    ),
    "con partes y poemas sueltos": (
        [(None, 1), ("I. Los bordes", 1), (None, 2), ("II. El centro", 5)],
        [
            "Se lee aquí",
            "Poema 1",
            "▸ I. Los bordes 1 poema",
            *_poems(3, 4),
            "▸ II. El centro 5 poemas",
        ],
        [_poems(2, 2), _poems(5, 9)],
    ),
    "con partes y demasiados poemas sueltos": (
        [("I. Los bordes", 1), (None, 9)],
        ["Se lee aquí", "▸ I. Los bordes 1 poema", *_poems(2, 6), "▸ 4 poemas más"],
        [_poems(1, 1), _poems(7, 10)],
    ),
    "corto, con partes": (
        [(None, 1), ("I. Los bordes", 3), ("II. El centro", 4)],
        ["Se lee aquí", "Poema 1", "I. Los bordes", *_poems(2, 4), "II. El centro", *_poems(5, 8)],
        [],
    ),
    "corto, sin partes": ([(None, 8)], ["Se lee aquí", *_poems(1, 8)], []),
}

# Los mismos, en un libro que no es el más reciente.
OLDER_INDEXES = {
    "con partes": INDEXES["con partes"],
    "sin partes": ([(None, 12)], ["▸ Ver los 12 poemas"], [_poems(1, 12)]),
    "con partes y poemas sueltos": INDEXES["con partes y poemas sueltos"],
    "corto, con partes": (
        [("I. Los bordes", 1), ("II. El centro", 2)],
        ["▸ Ver los 3 poemas"],
        [["I. Los bordes", "Poema 1", "II. El centro", "Poema 2", "Poema 3"]],
    ),
    # Una sola pieza va a la vista: su línea mide lo mismo que el botón que la escondería.
    "de una pieza": ([(None, 1)], ["Se lee aquí", "Poema 1"], []),
}


def _reads(book, stretches, on_arrival, behind):
    assert _on_arrival(book) == on_arrival
    assert _behind(book) == behind
    folds = book.select("details")
    # Cerrados al entrar, y sin `name`: abrir uno no cierra otro.
    assert not any(fold.has_attr("open") or fold.has_attr("name") for fold in folds)
    # Control: entre lo que se ve y lo plegado están todas las piezas, cada una una vez.
    assert len(book.select(".pieza")) == sum(count for _, count in stretches)


@pytest.mark.parametrize("form", INDEXES)
def test_the_index_of_the_newest_book(client, ana, form):
    stretches, on_arrival, behind = INDEXES[form]
    _book(ana, "El libro", *stretches)
    (book,) = _section(client, ana, "Publicaciones").select(".pub-abierta")
    _reads(book, stretches, on_arrival, behind)


@pytest.mark.parametrize("form", OLDER_INDEXES)
def test_the_index_of_an_older_book(client, ana, form):
    stretches, on_arrival, behind = OLDER_INDEXES[form]
    _book(ana, "El libro", *stretches, year=2020)
    _book(ana, "El siguiente", (None, 1), year=2024)
    newest, book = _section(client, ana, "Publicaciones").select(".pub-abierta")
    assert _text(newest.h3) == "El siguiente"
    _reads(book, stretches, on_arrival, behind)


def test_a_line_shows_the_first_verse_of_a_poem_and_how_long_a_text_takes(client, ana, beto):
    """Y a quien firma la pieza con ella, sin repetir su propia firma."""
    book = _book(ana, "El libro", (None, 8))
    text = make_published_article(title="Epílogo", body="palabra " * 1000, edition=book, position=9)
    text.authors.add(ana, beto)
    (card,) = _section(client, ana, "Publicaciones").select(".pub-abierta")
    lines = [_text(piece) for piece in card.select(".pieza")]
    assert lines[0] == "Poema 1 Un verso"
    assert lines[-1] == f"Epílogo {text.reading_time} min con Beto Soto"
    assert card.select(".pieza")[-1].a["href"] == text.get_absolute_url()
    # Los plegados cuentan las dos clases de piezas.
    assert _on_arrival(card)[-1] == "▸ Ver los 8 poemas y el texto"


def test_two_books_with_the_same_title_and_year_keep_their_pieces_apart(client, ana):
    """El que se hizo primero va antes, aunque las posiciones de sus piezas se intercalen."""
    books = []
    for poems in ([(10, "Uno"), (30, "Tres")], [(20, "Dos"), (40, "Cuatro")]):
        book = _book(ana, "Agua")
        for position, title in poems:
            make_published_poem(title=title, edition=book, position=position).authors.add(ana)
        books.append(book)
    opened = _section(client, ana, "Publicaciones").select(".pub-abierta")
    assert [card.h3.a["href"] for card in opened] == [
        book.publication.get_absolute_url() for book in books
    ]
    pieces = [[_text(a) for a in card.select(".pieza > a")] for card in opened]
    assert pieces == [["Uno", "Tres"], ["Dos", "Cuatro"]]


# ── Lo que firma en los libros de otras personas ───────────────────────────────────────────


def _in_the_book_of(owner, signer, title="Prólogo", book_title="La casa", year=2024):
    """Un texto de `signer` en un libro de `owner`, que firma allí un poema."""
    book = _book(owner, book_title, (None, 1), year=year)
    text = make_published_article(title=title, body="palabra", edition=book, position=0)
    text.authors.add(signer)
    return text


def test_what_she_signs_in_someone_elses_book_goes_apart_and_says_whose_it_is(
    client, ana, beto, carla
):
    prologue = _in_the_book_of(beto, ana)
    book = prologue.edition
    book.publication.participants.add(carla)
    assert _section(client, ana, "Publicaciones") is None, "el libro no es suyo"
    (row,) = _section(client, ana, "En otros libros").select(".fila")
    assert row.h3.a["href"] == prologue.get_absolute_url()
    assert _text(row.select_one(".fila-fecha")) == "2024"
    origin = row.select_one(".dek")
    assert origin.get_text() == "de La casa, de Beto Soto y Carla Paz"
    # El libro lleva a su índice; Carla, que no tiene ficha, va sin enlace.
    assert [a["href"] for a in origin.select("a")] == [
        book.get_index_url(),
        beto.get_absolute_url(),
    ]
    assert _text(row.select_one(".fila-pie")) == f"{prologue.reading_time} min"

    # Control: en cuanto participa en el libro, es también suyo.
    book.publication.participants.add(ana)
    assert _section(client, ana, "En otros libros") is None
    (card,) = _section(client, ana, "Publicaciones").select(".pub-abierta")
    assert _on_arrival(card) == ["Se lee aquí", "Prólogo"]


def test_a_piece_signed_with_others_in_someone_elses_book_names_them(client, ana, beto, carla):
    _in_the_book_of(beto, ana).authors.add(carla)
    (row,) = _section(client, ana, "En otros libros").select(".fila")
    assert _text(row.select_one(".fila-pie")) == "con Carla Paz · 1 min"


def test_the_pieces_in_other_books_go_from_the_newest_book_and_in_its_order(client, ana, beto):
    for title, book_title, year in (
        ("Epílogo", "Bruma", 2020),
        ("Prólogo", "Agua", 2024),
        ("Nota", "Sin fecha", None),
    ):
        _in_the_book_of(beto, ana, title, book_title, year)
    # Un poema en el libro de 2024, después del prólogo.
    book = beto.publications.get(title="Agua").edition
    make_published_poem(title="Umbral", edition=book, position=9).authors.add(ana)
    rows = _section(client, ana, "En otros libros").select(".fila")
    assert [_text(row.h3) for row in rows] == ["Prólogo", "Umbral", "Epílogo", "Nota"]


def test_a_long_list_of_pieces_in_other_books_folds_like_an_index(client, ana, beto):
    """Por ejemplo, la de un libro largo al que le faltan sus participantes en el panel."""
    book = _book(beto, "La casa", (None, 8))
    for poem in book.poems.all():
        poem.authors.set([ana])
    section = _section(client, ana, "En otros libros")
    assert [_text(title) for title in section.select("h3")] == _poems(1, 8)
    assert section.select("details") == []

    make_published_poem(title="Poema 9", edition=book, position=9).authors.add(ana)
    section = _section(client, ana, "En otros libros")
    (fold,) = section.select("details")
    assert not fold.has_attr("open")
    assert _text(fold.select_one(".si-cerrado")) == "Ver los 9 poemas"
    assert [_text(title) for title in fold.select("h3")] == _poems(6, 9)
    assert [_text(title) for title in section.select("h3")] == _poems(1, 9)


def test_the_panel_sends_to_that_section_by_its_name(client, editor, ana, beto):
    """La ayuda de «participantes» dice dónde sale una pieza en un libro ajeno. Con otro nombre,
    mandaría a buscar una sección que no existe."""
    _in_the_book_of(beto, ana)
    client.force_login(editor)
    form = soup(client, reverse("admin:showcase_publication_add"))
    (name,) = re.findall("«(.+?)»", _text(form.select_one("#id_participants_helptext")))
    assert [_text(title) for title in _section(client, ana, name).select("h3")] == ["Prólogo"]


# ── Lo que no se ve, y lo suelto ───────────────────────────────────────────────────────────


@pytest.mark.parametrize("hers", [True, False], ids=["en su libro", "en el de otra persona"])
@pytest.mark.parametrize("hidden", ["pieza", "libro", "publicación"])
def test_a_piece_shows_only_if_it_its_book_and_its_publication_are_published(
    client, ana, hidden, hers
):
    publication = make_publication(title="El libro", published=hidden != "publicación")
    if hers:
        publication.participants.add(ana)
    book = make_edition(
        publication=publication, status=S.DRAFT if hidden == "libro" else S.PUBLISHED
    )
    poem = make_poem(
        title="La pieza", edition=book, status=S.DRAFT if hidden == "pieza" else S.PUBLISHED
    )
    poem.authors.add(ana)

    def shows(text):
        return text in soup(client, ana.get_absolute_url()).main.get_text()

    assert shows("Marea"), "control: la ficha se pinta"
    assert not shows("La pieza")
    # La publicación en que participa está, se lea o no en el sitio, si está publicada.
    assert shows("El libro") == (hers and hidden != "publicación")
    # Control: con todo publicado, la pieza se ve.
    publication.published = True
    publication.save()
    for item in (book, poem):
        publish(item)
    assert shows("La pieza") and shows("El libro")


def test_the_lists_by_date_keep_what_is_in_no_book(client, ana):
    """También si la pieza del libro lleva la casilla que la pone en las listas del sitio."""
    make_published_article(title="Crónica").authors.add(ana)
    book = _book(ana, "El libro", (None, 1))
    make_published_article(title="Prólogo", edition=book, position=0, in_listings=True).authors.add(
        ana
    )
    page = soup(client, ana.get_absolute_url())
    # En las listas, cada pieza con su fecha; en su libro, sin ella.
    dated = {_text(row.h3): row.select_one("time") is not None for row in page.select(".fila")}
    assert dated == {"Marea": True, "Crónica": True}
    pieces = page.select(".pub-abierta .pieza")
    assert [_text(piece.a) for piece in pieces] == ["Prólogo", "Poema 1"]
    assert page.select(".pub-abierta time") == []


def test_who_only_signs_in_someone_elses_book_has_a_page_with_just_that(client, beto, carla):
    assert client.get(carla.get_absolute_url()).status_code == 404
    _in_the_book_of(beto, carla)
    page = soup(client, carla.get_absolute_url())
    assert [_text(h2) for h2 in page.select("h2.subhead")] == ["En otros libros"]


def test_no_heading_skips_a_level(client, ana, beto):
    """Quien recorre la ficha por sus encabezados pasa de la sección a la publicación y de ella a
    sus partes."""
    _book(ana, "Corto", ("I. Los bordes", 1), ("II. El centro", 1))
    _book(ana, "Anterior", ("Aparte", 2), year=2020)
    _in_the_book_of(beto, ana)
    headings = soup(client, ana.get_absolute_url()).select("main :is(h1, h2, h3, h4, h5, h6)")
    levels = [int(heading.name[1]) for heading in headings]
    assert [_text(h) for h in headings if h.name == "h4"] == [
        "I. Los bordes",
        "II. El centro",
        "Aparte",
    ]
    assert levels[0] == 1
    assert all(level <= before + 1 for before, level in zip(levels, levels[1:], strict=False))


# ── Lo que mide cada cubierta ──────────────────────────────────────────────────────────────

WIDTH_QUERY = re.compile(r"@media \((min|max)-width:(\d+)px\)")
COLUMNS = re.compile(r"repeat\((\d+), minmax\(0, 1fr\)\)")


def _declared(element, name, viewport):
    """Lo que la hoja da a esa propiedad del elemento en una ventana de ese ancho, o None: lo de la
    última regla que lo elige. Las del carril ancho, más específicas, van también después."""

    def applies(context):
        queries = [WIDTH_QUERY.fullmatch(at_rule) for at_rule in context]
        return all(queries) and all(
            viewport >= int(cut) if kind == "min" else viewport <= int(cut)
            for kind, cut in (query.groups() for query in queries)
        )

    own = f".{element['class'][0]}"
    found = [
        rule[name]
        for rule in css.rules()
        if name in rule
        and applies(rule.context)
        and any(own in selector and element.css.match(selector) for selector in rule.selectors)
    ]
    return found[-1] if found else None


def _painted(cover, viewport):
    """Lo que mide pintada una cubierta de la ficha, según la hoja, en una ventana de ese ancho."""
    if opened := cover.find_parent(class_="pub-abierta"):
        return css.length_at(_declared(opened, "--cubierta", viewport), viewport)
    small = cover.find_parent(class_="pubs-chicas")
    if fixed := _declared(small, "grid-auto-columns", viewport):
        return css.length_at(fixed, viewport)
    columns = int(COLUMNS.fullmatch(_declared(small, "grid-template-columns", viewport)).group(1))
    gap = css.length_at(_declared(small, "gap", viewport).split()[-1], viewport)
    if cover.find_parent(class_="lienzo--ancho"):
        lane = lane_px(viewport, WIDE_FROM_CARRIL if viewport >= CARRIL_WIDE else WIDE)
    else:
        lane = lane_px(viewport, MEASURE)
    return (lane - (columns - 1) * gap) / columns


@pytest.mark.parametrize("readable", [True, False], ids=["con índice", "sin índice"])
def test_each_cover_asks_for_the_width_the_sheet_paints_it_at(client, ana, readable):
    """`sizes` no puede leer la hoja y repite lo que mide cada cubierta: la de una publicación
    abierta, con índice y sin él, la de un libro anterior y las pequeñas, en el carril de cada
    ficha y a cada lado de cada corte."""
    if readable:
        _book(ana, "Nuevo", (None, 1), year=2026)
        _book(ana, "Anterior", (None, 1), year=2025)
    for title, year in (("Otra", 2020), ("Y otra", 2019)):
        make_publication(title=title, year=year).participants.add(ana)
    for n, publication in enumerate(ana.publications.all()):
        publication.cover = make_image(f"tapa-{n}", size=(500, 700), processed=True)
        publication.save()

    covers = _section(client, ana, "Publicaciones").select("img[sizes]")
    assert len(covers) == (4 if readable else 2)
    asked = {
        viewport: [css.sizes_at(cover["sizes"], viewport) for cover in covers]
        for viewport in (390, 719, 720, 899, 900, 951, 1099, 1100, 1440, 1599, 1600, 1920)
    }
    for viewport, widths in asked.items():
        painted = [_painted(cover, viewport) for cover in covers]
        assert widths == pytest.approx(painted, abs=0.01), f"a {viewport} px"
    # Control: la primera cubierta, en una ventana de 951 px.
    assert asked[951][0] == (260 if readable else 200)
