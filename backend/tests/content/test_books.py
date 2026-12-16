"""El libro: una publicación del catálogo con sus poemas y sus textos, en un solo orden.

El orden de lectura; lo que no se puede guardar (una parte sin su libro, la parte de otro libro);
lo que no se borra (un libro con piezas, una parte con piezas, una publicación con libro); lo que
queda fijo desde la primera publicación, y el panel, por HTTP y con los grupos reales: la editora
arma un libro y pone en él un poema, y la autora no ve los libros ni cambia el de su poema.
"""

import pytest
from django.db import IntegrityError, connection, transaction
from django.db.models import ProtectedError
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.content import workflow
from apps.content.models import (
    Article,
    Edition,
    EditionEpigraph,
    EditionPart,
    EditorialStatus,
    Poem,
)
from tests.factories import (
    admin_form_fields,
    make_article,
    make_edition,
    make_poem,
    make_publication,
    make_published_poem,
    soup,
)

pytestmark = pytest.mark.django_db
S = EditorialStatus


def _form_errors(response):
    """Los errores del formulario y de sus inlines, para el mensaje de una prueba que falla."""
    context = response.context
    inlines = [inline.formset for inline in context["inline_admin_formsets"]]
    return (
        f"{context['adminform'].form.errors} "
        f"{[(f.prefix, f.errors, f.non_form_errors()) for f in inlines]}"
    )


# ── El orden de lectura ──────────────────────────────────────────────────────────────────────


def test_a_book_is_read_in_one_order_with_each_piece_under_its_part(django_assert_num_queries):
    """Un prólogo sin parte, dos partes con poemas y un texto, y unas notas al final: un solo
    orden, el de la posición, que comparten los poemas y los textos. A igual posición, va antes
    la pieza que se dio de alta antes."""
    book = make_edition()
    first, second = (
        EditionPart.objects.create(edition=book, title=title) for title in "I II".split()
    )
    make_article(edition=book, position=40, title="Notas")
    make_poem(edition=book, part=second, position=30, title="Tercero")
    make_poem(edition=book, part=first, position=10, title="Primero")
    make_article(edition=book, part=first, position=20, title="Segundo")
    make_article(edition=book, position=0, title="Prólogo")
    make_poem(edition=book, part=first, position=10, title="Empate")
    make_poem(title="Suelto")
    make_poem(edition=make_edition(), position=5, title="De otro libro")

    with django_assert_num_queries(2):
        order = book.reading_order(Poem.objects.all(), Article.objects.all())
        read = [(piece.title, piece.part) for piece in order]

    assert read == [
        ("Prólogo", None),
        ("Primero", first),
        ("Empate", first),
        ("Segundo", first),
        ("Tercero", second),
        ("Notas", None),
    ]


def test_without_querysets_a_book_reads_only_what_is_published():
    book = make_edition(status=S.PUBLISHED)
    shown = make_published_poem(edition=book, position=20)
    make_poem(edition=book, position=10, title="Borrador")
    assert book.reading_order() == [shown]


# ── Lo que no se guarda y lo que no se borra ─────────────────────────────────────────────────


def test_a_piece_with_a_part_goes_in_a_book():
    part = EditionPart.objects.create(edition=make_edition(), title="I")
    make_poem(edition=part.edition, part=part)  # control: con su libro, sí
    with pytest.raises(IntegrityError), transaction.atomic():
        make_poem(part=part)


def test_the_panel_puts_a_piece_only_under_a_part_of_its_book(client, editor):
    mine, other = make_edition(), make_edition()
    own = EditionPart.objects.create(edition=mine, title="Propia")
    foreign = EditionPart.objects.create(edition=other, title="De otro libro")
    poem = make_poem(owner=editor)
    client.force_login(editor)
    url = reverse("admin:content_poem_change", args=[poem.pk])
    data = admin_form_fields(client.get(url).content, "poem_form")

    for edition, part, message in (
        (mine, foreign, "Esa parte es de otro libro."),
        (None, own, "Una pieza con parte va en un libro: elige también el libro."),
    ):
        data.update({"edition": edition.pk if edition else "", "part": part.pk})
        response = client.post(url, data)
        assert response.status_code == 200
        assert message in response.content.decode()
        poem.refresh_from_db()
        assert (poem.edition, poem.part) == (None, None)

    data.update({"edition": mine.pk, "part": own.pk})
    response = client.post(url, data)
    assert response.status_code == 302, _form_errors(response)
    poem.refresh_from_db()
    assert (poem.edition, poem.part) == (mine, own)


def test_what_holds_pieces_is_not_deleted():
    """Un libro con piezas, una parte con piezas y una publicación con libro no se borran: un libro
    borrado volcaría de golpe sus piezas, sueltas, en las listas."""
    # Cada uno retiene por sí mismo: el libro, un poema sin parte; la parte, un texto, y la
    # publicación, un libro sin piezas.
    book = make_edition()
    make_poem(edition=book)
    part = EditionPart.objects.create(edition=make_edition(), title="I")
    make_article(edition=part.edition, part=part)
    publication = make_edition().publication
    for held in (book, part, publication):
        with pytest.raises(ProtectedError), transaction.atomic():
            held.delete()
    # Control: un libro sin piezas se borra, con sus partes y sus epígrafes.
    empty = make_edition()
    EditionPart.objects.create(edition=empty, title="I")
    EditionEpigraph.objects.create(edition=empty, text="Un epígrafe")
    pk = empty.pk
    empty.delete()
    assert not EditionPart.objects.filter(edition_id=pk).exists()
    assert not EditionEpigraph.objects.filter(edition_id=pk).exists()


# ── Lo que queda fijo ────────────────────────────────────────────────────────────────────────


def _published_once(piece):
    """Publicada por el flujo y despublicada: la bitácora recuerda que se publicó."""
    workflow.perform_transition(piece, "publish", workflow.SYSTEM)
    workflow.perform_transition(piece, "unpublish", workflow.SYSTEM)


def test_the_book_of_a_piece_stays_once_it_was_published(client, editor):
    first, second = make_edition(), make_edition()
    published = make_poem(edition=first, status=S.APPROVED)
    _published_once(published)
    never = make_poem(edition=first)
    client.force_login(editor)
    for poem, expected in ((published, first), (never, second)):
        url = reverse("admin:content_poem_change", args=[poem.pk])
        data = admin_form_fields(client.get(url).content, "poem_form")
        assert ("edition" in data) == (poem is never)
        data["edition"] = second.pk
        response = client.post(url, data)
        assert response.status_code == 302, _form_errors(response)
        poem.refresh_from_db()
        assert poem.edition == expected


def test_the_publication_of_a_book_stays_once_it_was_published(client, editor):
    published = make_edition(status=S.APPROVED)
    _published_once(published)
    never = make_edition()
    client.force_login(editor)
    for book in (published, never):
        before = book.publication
        url = reverse("admin:content_edition_change", args=[book.pk])
        data = admin_form_fields(client.get(url).content, "edition_form")
        assert ("publication" in data) == (book is never)
        data["publication"] = make_publication().pk
        response = client.post(url, data)
        assert response.status_code == 302, _form_errors(response)
        book.refresh_from_db()
        assert (book.publication == before) == (book is published)


# ── El panel ─────────────────────────────────────────────────────────────────────────────────


def test_a_book_is_made_of_a_publication_that_is_not_a_book_yet(client, editor):
    taken = make_edition(publication=make_publication(title="Ya es libro"))
    make_publication(title="Sin libro")
    client.force_login(editor)

    def offered(url):
        page = soup(client, url)
        return {option.text for option in page.select("select[name=publication] option")}

    add = offered(reverse("admin:content_edition_add"))
    assert "Sin libro" in add
    assert "Ya es libro" not in add
    # Su propia publicación sí se ofrece en la ficha del libro.
    assert "Ya es libro" in offered(reverse("admin:content_edition_change", args=[taken.pk]))


def test_the_editor_makes_a_book_and_puts_a_poem_in_it(client, editor):
    publication = make_publication(title="Nombre del libro")
    client.force_login(editor)
    url = reverse("admin:content_edition_add")
    data = admin_form_fields(client.get(url).content, "edition_form")
    data.update(
        {
            "publication": publication.pk,
            "dedication": "A quien lea",
            "epigraphs-0-text": "Lo que se dice antes",
            "epigraphs-0-source": "Alguien",
            "parts-0-title": "II",
        }
    )
    response = client.post(url, data)
    assert response.status_code == 302, _form_errors(response)
    book = Edition.objects.get(publication=publication)
    assert (book.owner, book.status, book.dedication) == (editor, S.DRAFT, "A quien lea")
    assert [(e.text, e.source) for e in book.epigraphs.all()] == [
        ("Lo que se dice antes", "Alguien")
    ]
    part = book.parts.get()

    poem = make_poem(owner=editor)
    url = reverse("admin:content_poem_change", args=[poem.pk])
    page = client.get(url).content
    # Cada parte se elige con su libro delante.
    assert "Nombre del libro — II" in page.decode()
    data = admin_form_fields(page, "poem_form")
    data.update({"edition": book.pk, "part": part.pk, "position": "10", "in_listings": "on"})
    response = client.post(url, data)
    assert response.status_code == 302, _form_errors(response)
    poem.refresh_from_db()
    assert (poem.edition, poem.part, poem.position, poem.in_listings) == (book, part, 10, True)


def test_the_author_sees_no_books_and_cannot_move_her_poem_into_one(client, autor):
    book = make_edition()
    part = EditionPart.objects.create(edition=book, title="I")
    poem = make_poem(owner=autor)
    client.force_login(autor)
    assert client.get(reverse("admin:content_edition_changelist")).status_code == 403
    assert client.get(reverse("admin:content_edition_change", args=[book.pk])).status_code == 403

    url = reverse("admin:content_poem_change", args=[poem.pk])
    data = admin_form_fields(client.get(url).content, "poem_form")
    assert not {"edition", "part", "position", "in_listings"} & set(data)
    data.update(
        {
            "title": "Título cambiado",
            "edition": book.pk,
            "part": part.pk,
            "position": "5",
            "in_listings": "on",
        }
    )
    response = client.post(url, data)
    assert response.status_code == 302, _form_errors(response)
    poem.refresh_from_db()
    assert poem.title == "Título cambiado", "control: lo demás del formulario se guardó"
    assert (poem.edition, poem.part, poem.position, poem.in_listings) == (None, None, 0, False)


def test_the_book_choices_of_a_piece_cost_the_same_with_one_book_or_five(client, editor):
    """Cada libro se nombra por su publicación y cada parte por su libro: llegan con la lista de
    opciones, no en una consulta por opción."""
    poem = make_poem(owner=editor)
    url = reverse("admin:content_poem_change", args=[poem.pk])
    client.force_login(editor)

    def add_book(n):
        book = make_edition(publication=make_publication(title=f"Libro {n}"))
        EditionPart.objects.create(edition=book, title=f"Parte del libro {n}")

    add_book(0)
    client.get(url)  # en caliente: el tipo del poema, que piden sus notas, ya está en caché
    with CaptureQueriesContext(connection) as one:
        assert client.get(url).status_code == 200
    for n in range(1, 5):
        add_book(n)
    with CaptureQueriesContext(connection) as five:
        page = client.get(url).content.decode()
    assert "Libro 4 — Parte del libro 4" in page  # control: la ficha ofrece las cinco
    assert len(five) == len(one), "una consulta más por libro o por parte"
