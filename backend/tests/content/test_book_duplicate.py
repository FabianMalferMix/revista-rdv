"""«Duplicar en un libro…», por HTTP y con los grupos reales.

Una pieza va en otro libro como copia. La acción de las listas de poemas y de textos lleva a una
página donde se elige el libro, entre los que puede editar quien la usa, y, si se quiere, la
parte. Cada copia nace en borrador, es de la dueña del libro y lleva lo que se escribe en la ficha
y las firmas en su orden, con una dirección propia. No lleva la bitácora, las notas, la fecha, las
colecciones ni el registro del original, que no cambia.
"""

import pytest
from bs4 import BeautifulSoup
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.urls import reverse

from apps.content import workflow
from apps.content.models import (
    Article,
    ArticleContributor,
    Collection,
    CollectionPoem,
    EditionPart,
    EditorialNote,
    EditorialStatus,
    Poem,
    PoemContributor,
    ReviewedWork,
    Section,
    Tag,
)
from apps.content.services import COPIED_FIELDS
from apps.people import roles
from apps.people.models import Contributor
from apps.reviews.models import Work
from tests.factories import (
    make_article,
    make_edition,
    make_image,
    make_poem,
    make_publication,
    make_recording,
    soup,
)

pytestmark = pytest.mark.django_db
S = EditorialStatus

# Lo que una copia no lleva de su original, campo por campo, con su motivo. Cada campo de un poema
# o de un texto se copia (`COPIED_FIELDS`) o está aquí: uno nuevo tiene que decidir dónde va.
NOT_COPIED = {
    # La dirección, el estado y las fechas son de la copia.
    "id",
    "slug",
    "status",
    "owner",
    "published_at",
    "created_at",
    "updated_at",
    # Su sitio es el que se elige: un libro, una parte, una posición, y fuera de las listas.
    "edition",
    "part",
    "position",
    "in_listings",
    # El registro graba una versión, y la copia es otra.
    "recording",
    # Lo que se calcula del resto.
    "reading_time",
    "search_vector",
}


@pytest.fixture
def otra_autora(groups):
    user = get_user_model().objects.create_user("otra_autora", password="pw", is_staff=True)
    user.groups.add(groups[roles.AUTHOR])
    return user


def _book(title, slug, owner=None, status=S.DRAFT, parts=()):
    """Un libro sobre una publicación nueva, con sus partes: (libro, {título: parte})."""
    publication = make_publication(slug=slug, title=title)
    book = make_edition(publication=publication, owner=owner, status=status)
    return book, {name: EditionPart.objects.create(edition=book, title=name) for name in parts}


def _duplicate(client, model, pieces, **data):
    """«Duplicar en un libro…» en la lista de `model` con `pieces`: la página intermedia o, con
    `apply`, la lista con su aviso."""
    return client.post(
        reverse(f"admin:content_{model}_changelist"),
        {"action": "do_duplicate", "_selected_action": [piece.pk for piece in pieces], **data},
        follow=True,
    )


def _submit(client, model, page, **choices):
    """Envía la página intermedia como un navegador: sus campos ocultos y lo elegido."""
    form = BeautifulSoup(page.content, "html.parser").select_one("#content form")
    data = {}
    for field in form.select('input[type="hidden"]'):
        data.setdefault(field["name"], []).append(field["value"])
    return client.post(
        reverse(f"admin:content_{model}_changelist"), {**data, **choices}, follow=True
    )


def _help(response):
    page = BeautifulSoup(response.content, "html.parser")
    return page.select_one("#content form p.help").get_text(strip=True)


def _notices(response):
    """Los avisos, como se leen: sin las etiquetas de sus enlaces."""
    return [
        (message.level_tag, BeautifulSoup(str(message), "html.parser").get_text())
        for message in response.context["messages"]
    ]


def _options(response, name):
    page = BeautifulSoup(response.content, "html.parser")
    return [option.get_text(strip=True) for option in page.select(f'select[name="{name}"] option')]


def _links(response):
    """Los enlaces del aviso: {texto: dirección}."""
    page = BeautifulSoup(response.content, "html.parser")
    return {link.get_text(strip=True): link["href"] for link in page.select(".messagelist a")}


def _index(book):
    """Las piezas del libro, publicadas o no, en su orden de lectura y con su posición."""
    order = book.reading_order(Poem.objects.all(), Article.objects.all())
    return [(piece.title, piece.position) for piece in order]


def _copy_of(model, title, book):
    return model.objects.get(title=title, edition=book)


def test_the_author_duplicates_her_published_poem_into_her_draft_book(client, autor, editor):
    ana = Contributor.objects.create(slug="ana", display_name="Ana", user=autor)
    beto = Contributor.objects.create(slug="beto", display_name="Beto")
    carla = Contributor.objects.create(slug="carla", display_name="Carla")
    first, _ = _book("Libro del mar", "libro-del-mar", owner=autor, status=S.PUBLISHED)
    image = make_image("mar", alt="El mar")
    original = make_poem(
        title="Mar",
        slug="libro-del-mar-mar",
        epigraph="Para quien vuelve",
        body="Ola\n    y otra ola",
        og_image=image,
        seo_title="Mar, un poema",
        seo_description="Un poema del mar.",
        recording=make_recording(),
        edition=first,
        in_listings=True,
        owner=autor,
        status=S.APPROVED,
    )
    workflow.perform_transition(original, "publish", workflow.SYSTEM)
    # Firma primero Beto, aunque Ana se anotó antes; Carla, en su misma posición (el panel propone
    # la misma a cada firma), va tras él porque se anotó después.
    PoemContributor.objects.create(poem=original, contributor=ana, position=2)
    PoemContributor.objects.create(poem=original, contributor=beto, position=1)
    PoemContributor.objects.create(poem=original, contributor=carla, position=1)
    EditorialNote.objects.create(item=original, author=editor, body="Revisar la sangría.")
    collection = Collection.objects.create(slug="olas", title="Olas")
    CollectionPoem.objects.create(collection=collection, poem=original)
    book, parts = _book("Costa", "costa", owner=autor, parts=("I", "II"))
    make_poem(title="Arena", edition=book, part=parts["I"], position=10, owner=autor)
    make_poem(title="Faro", edition=book, part=parts["II"], position=20, owner=autor)
    # Lo que no se le ofrece: su libro publicado y el de otra autora.
    _book("Ajeno", "ajeno", owner=get_user_model().objects.create_user("nadie"))
    client.force_login(autor)

    page = _duplicate(client, "poem", [original])
    assert _options(page, "edition") == ["---------", "Costa"]
    assert _options(page, "part") == ["Sin parte", "Costa — I", "Costa — II"]
    assert _help(page).endswith(
        "pero no la dirección, la bitácora, las notas, la fecha, las colecciones ni el registro "
        "del original, que no cambia."
    )
    response = _submit(client, "poem", page, edition=book.pk, part=parts["I"].pk)

    copy = _copy_of(Poem, "Mar", book)
    assert _notices(response) == [("success", "Se duplicó 1 poema en “Costa”: Mar.")]
    assert _links(response) == {"Mar": reverse("admin:content_poem_change", args=[copy.pk])}
    # Lo que se escribe, y las firmas en su orden.
    for name in COPIED_FIELDS[Poem]:
        assert getattr(copy, name) == getattr(original, name), name
    assert [person.display_name for person in copy.bylines] == ["Beto", "Carla", "Ana"]
    # Su dirección, con la de la publicación delante, y su sitio, tras la última de la parte.
    assert copy.slug == "costa-mar"
    assert copy.part == parts["I"]
    assert _index(book) == [("Arena", 10), ("Mar", 20), ("Faro", 30)]
    # Nace en borrador, de la dueña del libro, sin fecha, fuera de las listas y sin lo demás.
    assert (copy.status, copy.owner, copy.published_at) == (S.DRAFT, autor, None)
    assert copy.in_listings is False
    assert copy.recording is None
    assert not copy.transitions.exists()
    assert not copy.editorial_notes.exists()
    assert not CollectionPoem.objects.filter(poem=copy).exists()
    # El original no cambia.
    original.refresh_from_db()
    assert (original.slug, original.status, original.edition) == (
        "libro-del-mar-mar",
        S.PUBLISHED,
        first,
    )
    assert original.transitions.count() == 1
    assert original.editorial_notes.count() == 1
    assert CollectionPoem.objects.filter(poem=original).exists()


def test_a_forged_post_with_a_book_she_cannot_edit_copies_nothing(client, autor, otra_autora):
    poem = make_poem(title="Mar", owner=autor)
    own, own_parts = _book("Costa", "costa", owner=autor, parts=("I",))
    other, other_parts = _book("Ajeno", "ajeno", owner=otra_autora, parts=("Uno",))
    in_review, _ = _book("En revisión", "en-revision", owner=autor, status=S.IN_REVIEW)
    second, second_parts = _book("Sierra", "sierra", owner=autor, parts=("Alta",))
    client.force_login(autor)

    for book in (other, in_review):
        response = _duplicate(client, "poem", [poem], apply="1", edition=book.pk)
        assert "Escoja una opción válida" in response.content.decode(), book
    response = _duplicate(
        client, "poem", [poem], apply="1", edition=own.pk, part=other_parts["Uno"].pk
    )
    assert "Escoja una opción válida" in response.content.decode()
    response = _duplicate(
        client, "poem", [poem], apply="1", edition=own.pk, part=second_parts["Alta"].pk
    )
    assert "Esa parte es de otro libro." in response.content.decode()
    assert Poem.objects.count() == 1

    # Con su libro y una parte suya, sí.
    response = _duplicate(client, "poem", [poem], apply="1", edition=own.pk, part=own_parts["I"].pk)
    assert _notices(response) == [("success", "Se duplicó 1 poema en “Costa”: Mar.")]
    assert Poem.objects.count() == 2


def test_the_copy_of_a_text_keeps_its_tags_its_reviewed_works_and_its_body_images(client, editor):
    image = make_image("ensayo", alt="Foto del ensayo")
    original = make_article(
        title="Notas sobre el mar",
        slug="notas-sobre-el-mar",
        subtitle="Una bajada",
        body=f'<p>Texto.</p><img src="{image.file.url}" alt="Foto del ensayo">',
        excerpt="Un extracto.",
        type="ensayo",
        section=Section.objects.create(slug="ensayos", name="Ensayos"),
        cover_image=make_image("tapa", alt="La tapa"),
        status=S.PUBLISHED,
    )
    original.tags.set(
        [Tag.objects.create(slug="mar", name="mar"), Tag.objects.create(slug="sal", name="sal")]
    )
    for slug in ("primera", "segunda"):
        ReviewedWork.objects.create(
            article=original, work=Work.objects.create(slug=slug, title=slug.capitalize())
        )
    person = Contributor.objects.create(slug="ana", display_name="Ana")
    ArticleContributor.objects.create(article=original, contributor=person)
    book, _ = _book("Costa", "costa", parts=("I",))
    make_poem(title="Arena", edition=book, part=EditionPart.objects.get(edition=book), position=10)
    client.force_login(editor)

    # Un texto no tiene registro, y la página no lo nombra.
    page = _duplicate(client, "article", [original])
    assert _help(page).endswith(
        "pero no la dirección, la bitácora, las notas, la fecha ni las colecciones del original, "
        "que no cambia."
    )
    response = _submit(client, "article", page, edition=book.pk)

    copy = _copy_of(Article, "Notas sobre el mar", book)
    assert _notices(response) == [
        ("success", "Se duplicó 1 artículo en “Costa”: Notas sobre el mar.")
    ]
    for name in COPIED_FIELDS[Article]:
        assert getattr(copy, name) == getattr(original, name), name
    assert set(copy.tags.values_list("name", flat=True)) == {"mar", "sal"}
    assert set(copy.reviewed_works.values_list("title", flat=True)) == {"Primera", "Segunda"}
    assert [person.display_name for person in copy.bylines] == ["Ana"]
    # Sin parte, al final del libro.
    assert (copy.slug, copy.part) == ("costa-notas-sobre-el-mar", None)
    assert _index(book) == [("Arena", 10), ("Notas sobre el mar", 20)]
    # Recursos cuenta la imagen en los dos cuerpos: no se podrá borrar mientras una la muestre.
    library = soup(client, reverse("admin:media_mediaasset_changelist"))
    used = {
        row.select_one(".field-__str__").get_text(strip=True): row.select_one(
            ".field-used_in"
        ).get_text(strip=True)
        for row in library.select("#result_list tbody tr")
    }
    assert used["Foto del ensayo"] == "cuerpo de artículo (2)"


def test_several_pieces_go_in_their_reading_order_and_the_same_book_gives_new_addresses(
    client, editor
):
    book, _ = _book("Costa", "costa")
    pieces = [
        make_poem(title=title, slug=f"costa-{title.lower()}", edition=book, position=position)
        for title, position in (("III", 30), ("I", 10), ("II", 20))
    ]
    client.force_login(editor)

    page = _duplicate(client, "poem", pieces)
    listed = BeautifulSoup(page.content, "html.parser").select("#content form ul li")
    assert [item.get_text(" ", strip=True) for item in listed] == [
        "I · Costa (Borrador)",
        "II · Costa (Borrador)",
        "III · Costa (Borrador)",
    ]
    response = _submit(client, "poem", page, edition=book.pk)

    assert _notices(response) == [("success", "Se duplicaron 3 poemas en “Costa”: I, II, III.")]
    assert list(_links(response)) == ["I", "II", "III"]
    assert _index(book) == [
        ("I", 10),
        ("II", 20),
        ("III", 30),
        ("I", 40),
        ("II", 50),
        ("III", 60),
    ]
    copies = Poem.objects.filter(edition=book, position__gt=30).order_by("position")
    assert list(copies.values_list("slug", flat=True)) == ["costa-i-2", "costa-ii-2", "costa-iii-2"]


def test_who_cannot_add_poems_is_not_offered_the_action(client, autor, groups):
    make_poem(owner=autor)
    client.force_login(autor)
    listing = reverse("admin:content_poem_changelist")

    def offered():
        page = soup(client, listing)
        return {option["value"] for option in page.select('select[name="action"] option[value]')}

    assert "do_duplicate" in offered()
    groups[roles.AUTHOR].permissions.remove(Permission.objects.get(codename="add_poem"))
    assert "do_duplicate" not in offered()


def test_without_a_book_to_put_pieces_in_the_page_says_so(client, autor):
    poem = make_poem(owner=autor)
    _book("En revisión", "en-revision", owner=autor, status=S.IN_REVIEW)
    client.force_login(autor)

    page = _duplicate(client, "poem", [poem]).content.decode()
    assert "No hay ningún libro en que puedas poner piezas." in page
    assert 'value="Duplicar"' not in page

    _book("Costa", "costa", owner=autor)
    page = _duplicate(client, "poem", [poem]).content.decode()
    assert "No hay ningún libro en que puedas poner piezas." not in page
    assert 'value="Duplicar"' in page


@pytest.mark.parametrize("model", [Poem, Article])
def test_each_field_of_a_piece_is_copied_or_says_why_not(model):
    fields = {field.name for field in model._meta.concrete_fields}
    copied = set(COPIED_FIELDS[model])
    assert copied & NOT_COPIED == set()
    assert fields - NOT_COPIED == copied
