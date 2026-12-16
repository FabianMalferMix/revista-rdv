"""El índice del libro en el panel, por HTTP y con los grupos reales.

La ficha del libro enseña el índice, con todas sus piezas en el orden en que se leen, y las
tablas de sus poemas y sus textos, donde se cambian la parte y la posición de cada uno. Al
guardar, las posiciones vuelven a ir de 10 en 10. Lo ordena quien puede cambiar el libro.
"""

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.content.models import Article, Edition, EditionPart, EditorialStatus, Poem
from tests.factories import (
    admin_form_errors,
    admin_form_fields,
    make_article,
    make_edition,
    make_poem,
    make_publication,
    soup,
)

pytestmark = pytest.mark.django_db
S = EditorialStatus


def _change(model, item):
    return reverse(f"admin:content_{model._meta.model_name}_change", args=[item.pk])


def _book(owner, status=S.DRAFT):
    """«Nombre del libro», de `owner`: la parte I con los poemas «I» y «II», la parte II con el
    «III» y, al final y sin parte, unas notas."""
    book = make_edition(
        owner=owner, status=status, publication=make_publication(title="Nombre del libro")
    )
    first, second = (EditionPart.objects.create(edition=book, title=t) for t in ("I", "II"))
    common = {"owner": owner, "edition": book}
    pieces = {
        "i": make_poem(title="I", part=first, position=10, **common),
        "ii": make_poem(title="II", part=first, position=20, **common),
        "iii": make_poem(title="III", part=second, position=30, **common),
        "notas": make_article(title="Notas", position=40, **common),
    }
    return book, first, second, pieces


def _index(page):
    """El índice de la ficha como se lee: cada parte entre corchetes y cada pieza con su
    posición, su clase y su estado."""
    lines = []
    for stretch in page.select(".indice-tramos > li"):
        heading = stretch.select_one("h3")
        if heading:
            lines.append(f"[{heading.get_text(strip=True)}]")
        lines += [" ".join(item.get_text(" ", strip=True).split()) for item in stretch.select("li")]
    return lines


def _rows(page):
    """Las filas de las tablas del libro que se pueden cambiar: {título: prefijo de sus campos}."""
    rows = {}
    for row in page.select("tr.form-row"):
        title = row.select_one(".field-piece_title")
        position = row.select_one('input[name$="-position"]')
        if title and position:
            rows[title.get_text(strip=True)] = position["name"].removesuffix("-position")
    return rows


def _options(page, name):
    return [option.get_text() for option in page.select(f"select[name={name}] option")]


def test_the_author_orders_her_book_from_its_form_and_the_index_follows(client, autor):
    book, first, _, pieces = _book(autor)
    client.force_login(autor)
    url = _change(Edition, book)
    page = soup(client, url)
    assert _index(page) == [
        "[I]",
        "10 I poema · borrador",
        "20 II poema · borrador",
        "[II]",
        "30 III poema · borrador",
        "40 Notas texto · borrador",
    ]
    # Cada fila lleva a la ficha de su pieza.
    links = {a.get_text(): a["href"] for a in page.select(".field-piece_title a")}
    assert links["III"] == _change(Poem, pieces["iii"])
    assert links["Notas"] == _change(Article, pieces["notas"])

    # Las notas, al principio; el «III», a la parte I, entre el «I» y el «II».
    data = admin_form_fields(str(page), "edition_form")
    rows = _rows(page)
    data.update(
        {
            f"{rows['Notas']}-position": "5",
            f"{rows['III']}-part": first.pk,
            f"{rows['III']}-position": "15",
        }
    )
    response = client.post(url, data)
    assert response.status_code == 302, admin_form_errors(response)
    assert _index(soup(client, url)) == [
        "10 Notas texto · borrador",
        "[I]",
        "20 I poema · borrador",
        "30 III poema · borrador",
        "40 II poema · borrador",
    ]


def test_with_the_book_under_review_only_the_editor_orders_it(client, autor, editor):
    book, _, _, pieces = _book(autor, status=S.IN_REVIEW)
    url = _change(Edition, book)
    client.force_login(autor)
    page = soup(client, url)
    assert _index(page)[:2] == ["[I]", "10 I poema · borrador"], "control: el índice está"
    titles = [cell.get_text(strip=True) for cell in page.select(".field-piece_title")]
    assert titles == ["I", "II", "III", "Notas"], "control: las tablas están"
    assert _rows(page) == {}
    # Lee la parte de cada pieza como la elige quien lo ordena: sin el nombre del libro.
    parts = [cell.get_text(strip=True) for cell in page.select(".field-part_title")]
    assert parts == ["I", "I", "II", "-"]
    # La ayuda no le dice cómo cambiarlo.
    help_text = page.select_one(".indice-del-libro .help").get_text()
    assert help_text == "El orden en que se leen, con lo que todavía no está publicado."
    # Un POST armado a mano tampoco la cambia.
    data = admin_form_fields(str(page), "edition_form")
    data.update({"poems-0-id": pieces["i"].pk, "poems-0-position": "99"})
    assert client.post(url, data).status_code == 403
    pieces["i"].refresh_from_db()
    assert pieces["i"].position == 10

    client.force_login(editor)
    page = soup(client, url)
    help_text = page.select_one(".indice-del-libro .help").get_text()
    assert "al guardar, las posiciones vuelven a ir de 10 en 10." in help_text, "control"
    data = admin_form_fields(str(page), "edition_form")
    data[f"{_rows(page)['I']}-position"] = "99"
    response = client.post(url, data)
    assert response.status_code == 302, admin_form_errors(response)
    pieces["i"].refresh_from_db()
    assert pieces["i"].position == 40


def test_a_part_of_another_book_does_not_validate(client, editor):
    book, first, second, pieces = _book(editor)
    foreign = EditionPart.objects.create(edition=make_edition(owner=editor), title="Ajena")
    client.force_login(editor)
    url = _change(Edition, book)
    page = soup(client, url)
    row = _rows(page)["I"]
    # Cada fila elige entre las partes de su libro, nombradas sin el libro.
    assert _options(page, f"{row}-part") == ["---------", "I", "II"]

    data = admin_form_fields(str(page), "edition_form")
    data[f"{row}-part"] = foreign.pk
    response = client.post(url, data)
    assert response.status_code == 200
    assert "Escoja una opción válida" in admin_form_errors(response)
    pieces["i"].refresh_from_db()
    assert pieces["i"].part == first

    data[f"{row}-part"] = second.pk
    response = client.post(url, data)
    assert response.status_code == 302, "control: " + admin_form_errors(response)
    pieces["i"].refresh_from_db()
    assert pieces["i"].part == second


def test_the_index_warns_of_a_part_whose_pieces_are_not_together(client, editor):
    book, first, _, pieces = _book(editor)
    # Lo que va sin parte, antes de la primera y tras la última, no es una parte partida.
    make_article(title="Prólogo", owner=editor, edition=book, position=5)
    client.force_login(editor)
    url = _change(Edition, book)
    page = soup(client, url)
    assert _index(page)[0] == "5 Prólogo texto · borrador", "control: el índice está"
    assert page.select_one(".indice-aviso") is None

    pieces["notas"].part = first
    pieces["notas"].save()
    page = soup(client, url)
    warnings = [warning.get_text(strip=True) for warning in page.select(".indice-aviso")]
    assert warnings == ["La parte «I» sale en más de un tramo: sus piezas no van seguidas."]
    assert [line for line in _index(page) if line.startswith("[")] == ["[I]", "[II]", "[I]"]


def _offers_another_row(page, prefix):
    """Si la tabla `prefix` ofrece «Agregar otro»: el guion de los inlines de Django lo pinta
    cuando el máximo de filas está vacío o supera las que ya hay."""
    total = int(page.select_one(f'input[name="{prefix}-TOTAL_FORMS"]')["value"])
    maximum = page.select_one(f'input[name="{prefix}-MAX_NUM_FORMS"]')["value"]
    return maximum == "" or int(maximum) > total


def test_the_tables_of_the_book_neither_add_nor_delete_pieces(client, editor):
    book, first, _, _ = _book(editor)
    client.force_login(editor)
    url = _change(Edition, book)
    page = soup(client, url)
    assert set(_rows(page)) == {"I", "II", "III", "Notas"}, "control: las filas se cambian"
    assert not _offers_another_row(page, "poems")
    assert not _offers_another_row(page, "articles")
    assert page.select_one('input[name^="poems-"][name$="-DELETE"]') is None
    assert page.select_one('input[name^="articles-"][name$="-DELETE"]') is None
    # Control: la tabla de las partes, en la misma ficha, sí añade y borra.
    assert _offers_another_row(page, "parts")
    assert page.select_one('input[name^="parts-"][name$="-DELETE"]')

    # Una fila de más, armada a mano, no crea un poema.
    data = admin_form_fields(str(page), "edition_form")
    data.update(
        {
            "poems-TOTAL_FORMS": "4",
            "poems-3-id": "",
            "poems-3-edition": book.pk,
            "poems-3-part": first.pk,
            "poems-3-position": "50",
        }
    )
    response = client.post(url, data)
    assert response.status_code == 302, admin_form_errors(response)
    assert Poem.objects.filter(edition=book).count() == 3


def test_a_new_book_has_no_tables_of_pieces_and_an_empty_one_says_so(client, autor):
    client.force_login(autor)
    page = soup(client, reverse("admin:content_edition_add"))
    assert page.select_one("#parts-group"), "control: las partes se escriben al crearlo"
    assert page.select_one("#poems-group") is None
    assert page.select_one("#articles-group") is None

    page = soup(client, _change(Edition, make_edition(owner=autor)))
    assert page.select_one("#poems-group"), "control: en su ficha, las tablas están"
    index = page.select_one(".indice-del-libro")
    assert index.select_one("h2").get_text() == "Índice del libro"
    assert index.select_one(".help").get_text() == "El libro todavía no tiene poemas ni textos."
    assert index.select_one(".indice-tramos") is None
    assert [a.get_text() for a in index.select("a.addlink")] == [
        "Añadir poema a este libro",
        "Añadir texto a este libro",
    ]


def _book_of(pieces, owner, status=S.DRAFT):
    """Un libro de `pieces` poemas y otros tantos textos, en dos partes y sin numerar de 10 en
    10."""
    book = make_edition(owner=owner, status=status)
    parts = [EditionPart.objects.create(edition=book, title=t) for t in ("I", "II")]
    for n in range(pieces):
        common = {"owner": owner, "edition": book, "part": parts[n % 2]}
        make_poem(title=f"Poema {n}", position=2 * n + 1, **common)
        make_article(title=f"Texto {n}", position=2 * n + 2, **common)
    return book


@pytest.mark.parametrize("status", [S.DRAFT, S.IN_REVIEW], ids=["la-ordena", "la-lee"])
def test_the_book_form_costs_the_same_with_3_pieces_or_30(client, autor, status):
    """Para la autora que ordena su libro y para la que lo lee, con el libro en revisión."""
    client.force_login(autor)

    def queries(pieces):
        url = _change(Edition, _book_of(pieces, autor, status))
        client.get(url)  # la primera petición lee además lo que Django guarda para las siguientes
        with CaptureQueriesContext(connection) as captured:
            assert client.get(url).status_code == 200
        return len(captured)

    assert queries(3) == queries(30)


def test_a_book_of_150_pieces_is_saved_and_numbered_again(client, editor):
    book = _book_of(75, editor)
    client.force_login(editor)
    url = _change(Edition, book)
    data = admin_form_fields(client.get(url).content, "edition_form")
    response = client.post(url, data)
    assert response.status_code == 302, admin_form_errors(response)
    positions = sorted(
        [
            *Poem.objects.filter(edition=book).values_list("position", flat=True),
            *Article.objects.filter(edition=book).values_list("position", flat=True),
        ]
    )
    assert positions == list(range(10, 1510, 10))
