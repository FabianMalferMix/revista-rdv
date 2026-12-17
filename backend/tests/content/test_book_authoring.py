"""La autora arma su libro en el panel, por HTTP y con los grupos reales.

Lo crea sobre una publicación del catálogo en que participa; pone en él sus poemas y sus textos,
con su parte y su posición, y desde la ficha del libro abre las piezas nuevas con su sitio y su
firma. Una pieza de libro es de la dueña del libro, se nombra con su libro y su dirección empieza
por la de la publicación. Las listas de poemas filtran y buscan por libro.
"""

import re

import pytest
from bs4 import BeautifulSoup
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.content.admin import AUTHOR_PUBLICATION_HELP
from apps.content.models import (
    Article,
    Collection,
    CollectionArticle,
    CollectionPoem,
    Edition,
    EditionPart,
    EditorialStatus,
    Poem,
    PublishStatus,
)
from apps.people import roles
from apps.people.models import Contributor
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
ADD_TO_THE_BOOK = re.compile(r"^Añadir (poema|texto) a este libro$")


@pytest.fixture
def other_author(groups):
    user = get_user_model().objects.create_user("otra_autora", password="pw", is_staff=True)
    user.groups.add(groups[roles.AUTHOR])
    return user


def _person(account, name):
    """La persona del colectivo de una cuenta."""
    return Contributor.objects.create(slug=f"persona-{account.pk}", display_name=name, user=account)


def _options(page, name):
    return [option.get_text() for option in page.select(f"select[name={name}] option")]


def _change(model, piece):
    return reverse(f"admin:content_{model._meta.model_name}_change", args=[piece.pk])


def _add_piece_links(page):
    """Los enlaces de la ficha del libro que abren una pieza nueva: {texto: dirección}."""
    return {link.get_text(): link["href"] for link in page.find_all("a", string=ADD_TO_THE_BOOK)}


# ── Su libro ─────────────────────────────────────────────────────────────────────────────────


def test_the_author_makes_her_book_of_a_publication_she_takes_part_in(client, autor):
    person = _person(autor, "Ana Abarca")
    hers = make_publication(title="Su libro")
    taken = make_publication(title="Ya es libro")
    for publication in (hers, taken):
        publication.participants.add(person)
    make_edition(publication=taken)
    foreign = make_publication(title="Ajena")
    client.force_login(autor)
    url = reverse("admin:content_edition_add")

    page = soup(client, url)
    assert _options(page, "publication") == ["---------", "Su libro"]
    assert AUTHOR_PUBLICATION_HELP in page.get_text()

    data = admin_form_fields(str(page), "edition_form")
    for publication in (foreign, taken):
        data["publication"] = publication.pk
        response = client.post(url, data)
        assert response.status_code == 200
        assert "publication" in response.context["adminform"].form.errors
    assert not Edition.objects.filter(publication=foreign).exists()

    data.update(
        {
            "publication": hers.pk,
            "epigraphs-0-text": "Lo que se dice antes",
            "parts-0-title": "I",
            # La segunda parte, como la añade «Agregar parte adicional».
            "parts-TOTAL_FORMS": "2",
            "parts-1-title": "II",
        }
    )
    response = client.post(url, data)
    assert response.status_code == 302, admin_form_errors(response)
    book = Edition.objects.get(publication=hers)
    assert (book.owner, book.status) == (autor, S.DRAFT)
    assert [epigraph.text for epigraph in book.epigraphs.all()] == ["Lo que se dice antes"]
    assert [part.title for part in book.parts.all()] == ["I", "II"]


def test_the_author_keeps_the_publication_of_her_anthology(client, autor):
    """Una antología tiene varias participantes: su publicación se ofrece una vez en la ficha del
    libro, que se guarda."""
    publication = make_publication(title="Antología")
    publication.participants.add(
        _person(autor, "Ana Abarca"),
        Contributor.objects.create(slug="otra-persona", display_name="Otra Persona"),
    )
    book = make_edition(owner=autor, publication=publication)
    client.force_login(autor)
    url = _change(Edition, book)
    page = soup(client, url)
    assert _options(page, "publication") == ["---------", "Antología"]
    response = client.post(url, admin_form_fields(str(page), "edition_form"))
    assert response.status_code == 302, admin_form_errors(response)


def test_the_author_sees_and_chooses_only_her_books_she_can_edit(client, autor, other_author):
    mine = make_edition(owner=autor, publication=make_publication(title="Mío"))
    in_review = make_edition(
        owner=autor, status=S.IN_REVIEW, publication=make_publication(title="Mío en revisión")
    )
    theirs = make_edition(owner=other_author, publication=make_publication(title="Ajeno"))
    my_part = EditionPart.objects.create(edition=mine, title="I")
    their_part = EditionPart.objects.create(edition=theirs, title="Suya")
    poem = make_poem(owner=autor)
    client.force_login(autor)

    books = soup(client, reverse("admin:content_edition_changelist"))
    listed = sorted(link.get_text() for link in books.select("#result_list .field-book_title a"))
    assert listed == ["Mío", "Mío en revisión"]
    assert client.get(_change(Edition, mine)).status_code == 200
    assert client.get(_change(Edition, theirs)).status_code == 302  # al índice: no existe para ella

    url = _change(Poem, poem)
    page = soup(client, url)
    assert _options(page, "edition") == ["---------", "Mío"]
    assert _options(page, "part") == ["---------", "Mío — I"]
    # Si la pieza sale también en las listas lo decide la editora: la autora lo lee, sin casilla.
    assert page.select_one('input[name="in_listings"]') is None
    assert page.select_one(".field-in_listings .readonly"), "control: el campo está en la ficha"
    data = admin_form_fields(str(page), "poem_form")

    for edition, part in ((theirs, None), (in_review, None), (mine, their_part)):
        data.update({"edition": edition.pk, "part": part.pk if part else ""})
        response = client.post(url, data)
        assert response.status_code == 200
        poem.refresh_from_db()
        assert (poem.edition, poem.part) == (None, None)

    data.update({"edition": mine.pk, "part": my_part.pk, "position": "20", "in_listings": "on"})
    response = client.post(url, data)
    assert response.status_code == 302, admin_form_errors(response)
    poem.refresh_from_db()
    assert (poem.edition, poem.part, poem.position, poem.in_listings) == (mine, my_part, 20, False)


def test_the_place_of_a_piece_stays_while_its_book_is_under_review(client, autor):
    book = make_edition(owner=autor, status=S.IN_REVIEW)
    first, second = (EditionPart.objects.create(edition=book, title=t) for t in ("I", "II"))
    poem = make_poem(owner=autor, edition=book, part=first, position=10)
    client.force_login(autor)
    url = _change(Poem, poem)
    data = admin_form_fields(client.get(url).content, "poem_form")
    assert not {"edition", "part", "position", "in_listings"} & set(data)

    data.update(
        {
            "title": "Título cambiado",
            "edition": "",
            "part": second.pk,
            "position": "99",
            "in_listings": "on",
        }
    )
    response = client.post(url, data)
    assert response.status_code == 302, admin_form_errors(response)
    poem.refresh_from_db()
    assert poem.title == "Título cambiado", "control: lo demás de la ficha se guardó"
    assert (poem.edition, poem.part, poem.position, poem.in_listings) == (book, first, 10, False)
    # Su dirección, que no se publicó, sí pasa a empezar por la de la publicación.
    assert poem.slug.startswith(f"{book.publication.slug}-")


# ── Las piezas nuevas del libro ──────────────────────────────────────────────────────────────


def test_the_book_opens_a_new_poem_after_its_last_piece_signed_by_its_owner(client, autor):
    person = _person(autor, "Ana Abarca")
    publication = make_publication(slug="nombre-del-libro", title="Nombre del libro")
    publication.participants.add(person)
    book = make_edition(owner=autor, publication=publication)
    first, second = (EditionPart.objects.create(edition=book, title=t) for t in ("I", "II"))
    make_poem(owner=autor, edition=book, part=first, position=10)
    make_article(owner=autor, edition=book, part=first, position=20)
    make_poem(owner=autor, edition=book, part=second, position=30)
    client.force_login(autor)

    links = _add_piece_links(soup(client, _change(Edition, book)))
    assert {"Añadir poema a este libro", "Añadir texto a este libro"} <= set(links)

    url = links["Añadir poema a este libro"]
    data = admin_form_fields(client.get(url).content, "poem_form")
    assert (data["edition"], data["part"], data["position"]) == (str(book.pk), str(second.pk), "40")
    assert data["poemcontributor_set-0-contributor"] == str(person.pk)

    data.update({"title": "IV", "slug": "iv", "body": "Un verso"})
    response = client.post(url, data)
    assert response.status_code == 302, admin_form_errors(response)
    poem = Poem.objects.get(title="IV")
    assert (poem.edition, poem.part, poem.position, poem.owner) == (book, second, 40, autor)
    assert poem.bylines == [person]
    assert poem.slug == "nombre-del-libro-iv"


def test_an_empty_book_opens_its_first_piece_in_the_first_place(client, editor):
    book = make_edition()
    client.force_login(editor)
    links = _add_piece_links(soup(client, _change(Edition, book)))
    data = admin_form_fields(client.get(links["Añadir texto a este libro"]).content, "article_form")
    assert (data["edition"], data["part"], data["position"]) == (str(book.pk), "", "10")


def test_only_who_can_edit_the_book_sees_how_to_add_to_it(client, editor, autor, groups):
    open_book = make_edition(owner=autor)
    in_review = make_edition(owner=autor, status=S.IN_REVIEW)

    def links(user, book):
        client.force_login(user)
        return sorted(_add_piece_links(soup(client, _change(Edition, book))))

    both = ["Añadir poema a este libro", "Añadir texto a este libro"]
    assert links(autor, open_book) == both
    assert links(autor, in_review) == []
    assert links(editor, in_review) == both
    # Sin el permiso de añadir textos, solo el de los poemas.
    groups[roles.EDITOR].permissions.remove(Permission.objects.get(codename="add_article"))
    assert links(editor, in_review) == ["Añadir poema a este libro"]


def test_the_byline_is_proposed_only_from_her_own_book_where_she_takes_part(
    client, autor, other_author
):
    """La firma propuesta es la persona de la dueña del libro, si participa en la publicación. De
    un libro ajeno, la ficha no propone nada: no dice quién lo firma."""
    person = _person(autor, "Ana Abarca")
    other_person = _person(other_author, "Otra Persona")
    taking_part, not_taking_part, foreign = (make_publication() for _ in range(3))
    taking_part.participants.add(person)
    not_taking_part.participants.add(
        Contributor.objects.create(slug="sin-cuenta", display_name="Sin Cuenta")
    )
    foreign.participants.add(other_person)
    cases = [
        (make_edition(owner=autor, publication=taking_part), str(person.pk)),
        (make_edition(owner=autor, publication=not_taking_part), ""),
        (make_edition(owner=other_author, publication=foreign), ""),
    ]
    client.force_login(autor)
    add = reverse("admin:content_poem_add")
    for book, expected in cases:
        data = admin_form_fields(client.get(f"{add}?edition={book.pk}").content, "poem_form")
        assert data["poemcontributor_set-0-contributor"] == expected, book
    assert client.get(f"{add}?edition=uno").status_code == 200


# ── La dueña del libro ───────────────────────────────────────────────────────────────────────


def _listed_poems(client, user):
    client.force_login(user)
    page = soup(client, reverse("admin:content_poem_changelist"))
    return sorted(link.get_text() for link in page.select("#result_list .field-title a"))


def test_the_pieces_of_a_book_belong_to_its_owner(client, editor, autor, other_author):
    book = make_edition(owner=autor)
    make_poem(owner=autor, edition=book, title="IV")
    make_poem(owner=autor, title="Suelto")
    client.force_login(editor)

    # La editora carga un prólogo en el libro de la autora: es de la autora.
    add = reverse("admin:content_article_add")
    data = admin_form_fields(client.get(f"{add}?edition={book.pk}").content, "article_form")
    data.update({"title": "Prólogo", "slug": "prologo", "body": "<p>Un prólogo.</p>"})
    response = client.post(add, data)
    assert response.status_code == 302, admin_form_errors(response)
    prologue = Article.objects.get(title="Prólogo")
    assert prologue.owner == autor

    # En la ficha de una pieza de libro la dueña no se cambia: es la del libro.
    assert "owner" not in admin_form_fields(
        client.get(_change(Article, prologue)).content, "article_form"
    )
    loose = make_article(owner=autor)
    assert "owner" in admin_form_fields(client.get(_change(Article, loose)).content, "article_form")

    # La editora le pasa el libro a otra autora, y sus piezas pasan con él.
    url = _change(Edition, book)
    data = admin_form_fields(client.get(url).content, "edition_form")
    data["owner"] = other_author.pk
    response = client.post(url, data)
    assert response.status_code == 302, admin_form_errors(response)
    prologue.refresh_from_db()
    assert prologue.owner == other_author
    assert _listed_poems(client, other_author) == ["IV"]
    assert _listed_poems(client, autor) == ["Suelto"]


# ── La dirección ─────────────────────────────────────────────────────────────────────────────


def test_the_address_of_a_piece_of_a_book_begins_with_its_publication(client, editor):
    book = make_edition(publication=make_publication(slug="nombre-del-libro"))
    other = make_edition(publication=make_publication(slug="otro-libro"))
    client.force_login(editor)
    add = reverse("admin:content_poem_add")

    def saved(slug, edition):
        data = admin_form_fields(client.get(add).content, "poem_form")
        data.update({"title": "IV", "slug": slug, "body": "Un verso"})
        data["edition"] = edition.pk if edition else ""
        response = client.post(add, data)
        assert response.status_code == 302, admin_form_errors(response)
        return Poem.objects.latest("pk")

    first = saved("iv", book)
    assert first.slug == "nombre-del-libro-iv"
    assert saved("iv", book).slug == "nombre-del-libro-iv-2"
    # Lo que ya empieza por la publicación se respeta.
    assert saved("nombre-del-libro-cuarto", book).slug == "nombre-del-libro-cuarto"
    # Control: la de un poema suelto no cambia.
    assert saved("iv", None).slug == "iv"

    # Si la pieza cambia de libro antes de publicarse, cambia también ese comienzo.
    url = _change(Poem, first)
    data = admin_form_fields(client.get(url).content, "poem_form")
    data["edition"] = other.pk
    response = client.post(url, data)
    assert response.status_code == 302, admin_form_errors(response)
    first.refresh_from_db()
    assert first.slug == "otro-libro-iv"
    # Guardarla otra vez no la cambia.
    response = client.post(url, admin_form_fields(client.get(url).content, "poem_form"))
    assert response.status_code == 302, admin_form_errors(response)
    first.refresh_from_db()
    assert first.slug == "otro-libro-iv"


# ── Las listas y el nombre en el panel ───────────────────────────────────────────────────────


def _rows(page):
    """Cada fila de la lista de poemas: su título y su libro."""
    return sorted(
        (row.select_one(".field-title a").get_text(), row.select_one(".field-book").get_text())
        for row in page.select("#result_list tbody tr")
    )


def test_the_list_of_poems_filters_and_searches_by_book(client, editor):
    book = make_edition(publication=make_publication(title="Nombre del libro"))
    make_poem(edition=book, title="IV")
    make_poem(title="Suelto")
    client.force_login(editor)
    url = reverse("admin:content_poem_changelist")

    page = soup(client, url)
    assert _rows(page) == [("IV", "Nombre del libro"), ("Suelto", "-")]
    filters = {link.get_text(): link["href"] for link in page.select("#changelist-filter a")}
    assert _rows(soup(client, f"{url}{filters['Nombre del libro']}")) == [
        ("IV", "Nombre del libro")
    ]
    assert _rows(soup(client, f"{url}{filters['Sin libro']}")) == [("Suelto", "-")]
    assert _rows(soup(client, url, data={"q": "Nombre del libro"})) == [("IV", "Nombre del libro")]


def test_the_author_filters_only_by_her_own_books(client, autor, other_author):
    make_poem(
        owner=autor, edition=make_edition(owner=autor, publication=make_publication(title="Mío"))
    )
    make_poem(
        owner=other_author,
        edition=make_edition(owner=other_author, publication=make_publication(title="Ajeno")),
    )
    client.force_login(autor)
    page = soup(client, reverse("admin:content_poem_changelist"))
    filters = [link.get_text() for link in page.select("#changelist-filter a")]
    assert "Mío" in filters
    assert "Ajeno" not in filters


def test_the_list_of_poems_costs_the_same_with_3_poems_or_30(client, editor):
    def add_poems(n):
        for _ in range(n):
            make_poem(edition=make_edition())

    url = reverse("admin:content_poem_changelist")
    add_poems(3)
    client.force_login(editor)
    client.get(url)  # en caliente: el tipo del poema, que piden sus acciones, ya está en caché
    with CaptureQueriesContext(connection) as three:
        client.get(url)
    add_poems(27)
    with CaptureQueriesContext(connection) as thirty:
        page = BeautifulSoup(client.get(url).content, "html.parser")
    assert len(_rows(page)) == 30  # control: la lista enseña los treinta
    assert len(thirty) == len(three), "una consulta más por poema o por libro"


def test_the_panel_names_a_piece_of_a_book_with_its_book(client, editor):
    book = make_edition(publication=make_publication(title="Nombre del libro"))
    poem = make_poem(edition=book, title="IV")
    make_poem(title="IV")
    client.force_login(editor)

    # En el autocompletado, como el de las colecciones.
    response = client.get(
        reverse("admin:autocomplete"),
        {
            "app_label": "content",
            "model_name": "collectionpoem",
            "field_name": "poem",
            "term": "IV",
        },
    )
    found = sorted(result["text"] for result in response.json()["results"])
    assert found == ["IV", "IV · Nombre del libro"]

    # En los avisos de las acciones: un borrador no se publica.
    response = client.post(
        reverse("admin:content_poem_changelist"),
        {"action": "do_publish", "_selected_action": [poem.pk]},
        follow=True,
    )
    notices = [str(message) for message in response.context["messages"]]
    assert any(notice.startswith("IV · Nombre del libro: ") for notice in notices), notices


@pytest.mark.parametrize(
    ("model", "make"), [(Poem, make_poem), (Article, make_article)], ids=["poem", "article"]
)
def test_a_collection_names_its_pieces_with_their_books_at_no_extra_cost(
    client, editor, model, make
):
    """Cada fila de una colección nombra su pieza con su libro, en su rótulo y en su
    desplegable, y el libro llega con la pieza."""
    through = CollectionPoem if model is Poem else CollectionArticle
    field = model._meta.model_name

    def collection_of(pieces):
        collection = Collection.objects.create(
            slug=f"coleccion-{pieces[0].pk}", title="Colección", status=PublishStatus.DRAFT
        )
        for position, piece in enumerate(pieces):
            through.objects.create(collection=collection, position=position, **{field: piece})
        return reverse("admin:content_collection_change", args=[collection.pk])

    loose = collection_of([make(title=f"Suelto {n}") for n in range(3)])
    booked = collection_of(
        [
            make(title=n, edition=make_edition(publication=make_publication(title=f"Libro {n}")))
            for n in ("I", "II", "III")
        ]
    )
    client.force_login(editor)
    client.get(loose)  # en caliente
    with CaptureQueriesContext(connection) as without_books:
        client.get(loose)
    with CaptureQueriesContext(connection) as with_books:
        page = BeautifulSoup(client.get(booked).content, "html.parser")
    labels = [label.get_text().strip() for label in page.select("tr.has_original td.original p")]
    assert labels == ["0. I · Libro I", "1. II · Libro II", "2. III · Libro III"]
    chosen = [
        option.get_text().strip()
        for option in page.select("tr.has_original select option[selected]")
    ]
    assert chosen == ["I · Libro I", "II · Libro II", "III · Libro III"]
    assert len(with_books) == len(without_books), "una consulta más por pieza de libro"
