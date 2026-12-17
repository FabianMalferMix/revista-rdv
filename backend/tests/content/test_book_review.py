"""La revisión del libro, por HTTP y con los grupos reales.

Las acciones de un libro lo mueven con sus piezas, en una sola transacción: enviar a revisión,
pedir cambios, aceptar, rechazar, reabrir, programar, desprogramar y publicar mueven también las
piezas que están en un estado de origen, y cada una deja su línea en su bitácora. Despublicar,
archivar y restaurar mueven solo el libro, que oculta o vuelve a enseñar sus piezas. «Publicar…»
pregunta qué partes se publican. Si algo no se puede mover, no se mueve nada. Un libro programado
sale a su hora con sus piezas programadas.
"""

from datetime import timedelta

import pytest
from bs4 import BeautifulSoup
from django.contrib.auth.models import Permission
from django.core.exceptions import PermissionDenied
from django.urls import reverse
from django.utils import timezone

from apps.content import workflow
from apps.content.models import Article, Edition, EditionPart, EditorialStatus, Poem
from apps.content.tasks import publish_due_items
from apps.people import roles
from tests.factories import make_article, make_edition, make_poem, make_publication

pytestmark = pytest.mark.django_db
S = EditorialStatus
PIECES = ("i", "ii", "iii", "notas")
EVERY_PART = ("I. Los bordes", "II. El centro", "Sin parte")
# Las acciones que mueven solo el libro, que oculta o vuelve a enseñar sus piezas.
ONLY_THE_BOOK = ("unpublish", "archive", "restore")


def _book(status=S.DRAFT, states=None, owner=None, published=True):
    """«Nombre del libro»: la parte I con los poemas «I» y «II», la parte II con el «III» y, al
    final y sin parte, unas notas. Las piezas, en borrador, salvo las que diga `states`."""
    states = {**dict.fromkeys(PIECES, S.DRAFT), **(states or {})}
    publication = make_publication(
        slug="nombre-del-libro", title="Nombre del libro", published=published
    )
    book = make_edition(publication=publication, status=status, owner=owner)
    first, second = (
        EditionPart.objects.create(edition=book, title=title) for title in EVERY_PART[:2]
    )
    common = {"edition": book, "owner": owner}
    return book, {
        "i": make_poem(title="I", part=first, position=10, status=states["i"], **common),
        "ii": make_poem(title="II", part=first, position=20, status=states["ii"], **common),
        "iii": make_poem(title="III", part=second, position=30, status=states["iii"], **common),
        "notas": make_article(title="Notas", position=40, status=states["notas"], **common),
    }


def _states(book, pieces):
    """El estado del libro y de cada pieza, como está en la base."""
    for item in (book, *pieces.values()):
        item.refresh_from_db()
    return {"libro": book.status, **{name: piece.status for name, piece in pieces.items()}}


def _log(item):
    """La bitácora de una pieza, de la primera entrada a la última: de dónde a dónde, quién y con
    qué nota."""
    entries = item.transitions.order_by("created_at", "pk")
    return list(entries.values_list("from_status", "to_status", "actor_name", "note"))


def _act(client, name, *books, **data):
    """La acción `name` de la lista de libros sobre `books`, como se elige en el panel: la página
    intermedia, si la tiene, o la lista con los avisos."""
    return client.post(
        reverse("admin:content_edition_changelist"),
        {"action": f"do_{name}", "_selected_action": [book.pk for book in books], **data},
        follow=True,
    )


def _notices(response):
    return [(message.level_tag, str(message)) for message in response.context["messages"]]


def _parts(response, book):
    """Las casillas de un libro en la página de «Publicar…», en su orden: {rótulo: (valor, lo que
    cuenta, si llega marcada)}."""
    page = BeautifulSoup(response.content, "html.parser")
    boxes = {}
    for box in page.select(f'input[name="libro-{book.pk}-parts"]'):
        label = page.select_one(f'label[for="{box["id"]}"]')
        count = label.select_one(".parte-cuenta").extract().get_text(strip=True)
        boxes[label.get_text(strip=True)] = (box["value"], count, box.has_attr("checked"))
    return boxes


def _page_data(response, chosen=None):
    """Lo que envía la página de «Publicar…», como un navegador: sus campos ocultos y, de cada
    libro, sus casillas marcadas o, si está en `chosen` ({libro: rótulos}), las de esos rótulos."""
    form = BeautifulSoup(response.content, "html.parser").select_one("#content form")
    data = {}
    for field in form.select('input[type="hidden"]'):
        data.setdefault(field["name"], []).append(field["value"])
    for book in Edition.objects.filter(pk__in=data["_selected_action"]):
        boxes = _parts(response, book)
        labels = (chosen or {}).get(book)
        # Solo se marca lo que la página ofrece.
        assert set(labels or ()) <= set(boxes), (book, list(boxes))
        data[f"libro-{book.pk}-parts"] = [
            value
            for label, (value, _, checked) in boxes.items()
            if (checked if labels is None else label in labels)
        ]
    return data


def _send(client, response, chosen=None):
    """Envía la página de «Publicar…» (ver `_page_data`)."""
    return client.post(
        reverse("admin:content_edition_changelist"), _page_data(response, chosen), follow=True
    )


def _publish(client, book, *labels):
    """«Publicar…» con las partes de `labels` marcadas, y las demás no."""
    return _send(client, _act(client, "publish", book), {book: labels})


def _site_index(client, book):
    """Las piezas del índice del libro en el sitio, para quien no entró al panel."""
    page = BeautifulSoup(client.get(book.get_absolute_url()).content, "html.parser")
    return [link.get_text(strip=True) for link in page.select(".libro-indice a")]


def test_the_author_sends_her_book_to_review_and_its_drafts_go_with_it(client, autor):
    """Las piezas en borrador o con cambios pedidos van con el libro; las aceptadas y las que
    siguen publicadas de cuando el libro lo estaba, no."""
    book, pieces = _book(
        owner=autor,
        states={"ii": S.CHANGES_REQUESTED, "iii": S.APPROVED, "notas": S.PUBLISHED},
    )
    client.force_login(autor)

    response = _act(client, "submit", book)

    assert _notices(response) == [
        (
            "success",
            "“Nombre del libro” pasó a «En revisión» con 2 poemas. Quedaron como estaban: en "
            "«Aprobado», 1 poema; en «Publicado», 1 texto.",
        )
    ]
    assert _states(book, pieces) == {
        "libro": S.IN_REVIEW,
        "i": S.IN_REVIEW,
        "ii": S.IN_REVIEW,
        "iii": S.APPROVED,
        "notas": S.PUBLISHED,
    }
    assert _log(book) == [(S.DRAFT, S.IN_REVIEW, "autor_test", "")]
    assert _log(pieces["i"]) == [(S.DRAFT, S.IN_REVIEW, "autor_test", "Con el libro.")]
    assert _log(pieces["ii"]) == [(S.CHANGES_REQUESTED, S.IN_REVIEW, "autor_test", "Con el libro.")]
    assert _log(pieces["iii"]) == _log(pieces["notas"]) == []


@pytest.mark.parametrize("name", list(workflow.TRANSITIONS))
def test_each_action_of_the_book_moves_the_pieces_it_should(client, editor, name):
    """Con una pieza en cada estado: se mueven las que están en un estado de origen de la acción,
    salvo al despublicar, archivar y restaurar, que mueven solo el libro."""
    transition = workflow.TRANSITIONS[name]
    book = make_edition(
        status=min(transition.sources), publication=make_publication(title="Nombre del libro")
    )
    pieces = {
        status: make_poem(edition=book, title=status.label, status=status, position=10 * n)
        for n, status in enumerate(S, start=1)
    }
    client.force_login(editor)

    if name == "schedule":
        when = timezone.localtime() + timedelta(days=3)
        _act(client, name, book, apply="1", published_at=when.strftime("%Y-%m-%dT%H:%M"))
    elif name == "publish":
        # La página llega con todas las partes marcadas, y se envía así.
        _send(client, _act(client, name, book))
    else:
        _act(client, name, book)

    book.refresh_from_db()
    assert book.status == transition.target
    for status, piece in pieces.items():
        piece.refresh_from_db()
        if name not in ONLY_THE_BOOK and status in transition.sources:
            assert piece.status == transition.target, status
            assert _log(piece) == [(status, transition.target, "editor_test", "Con el libro.")]
        else:
            assert piece.status == status, status
            assert _log(piece) == [], status
    if name == "schedule":
        assert pieces[S.APPROVED].published_at == book.published_at, "con la fecha del libro"


def test_the_editor_accepts_the_book_and_publishes_it_part_by_part(client, editor):
    book, pieces = _book(status=S.IN_REVIEW, states=dict.fromkeys(PIECES, S.IN_REVIEW))
    client.force_login(editor)
    _act(client, "accept", book)
    assert set(_states(book, pieces).values()) == {S.APPROVED}

    boxes = _parts(_act(client, "publish", book), book)
    assert {label: (count, checked) for label, (_, count, checked) in boxes.items()} == {
        "I. Los bordes": ("· aprobadas o programadas: 2 de 2", True),
        "II. El centro": ("· aprobadas o programadas: 1 de 1", True),
        "Sin parte": ("· aprobadas o programadas: 1 de 1", True),
    }
    response = _publish(client, book, "I. Los bordes")
    assert _notices(response) == [
        ("success", "“Nombre del libro” pasó a «Publicado» con 2 poemas.")
    ]
    assert _states(book, pieces) == {
        "libro": S.PUBLISHED,
        "i": S.PUBLISHED,
        "ii": S.PUBLISHED,
        "iii": S.APPROVED,
        "notas": S.APPROVED,
    }
    client.logout()
    assert _site_index(client, book) == ["I", "II"]
    assert client.get(pieces["i"].get_absolute_url()).status_code == 200
    assert client.get(pieces["iii"].get_absolute_url()).status_code == 404

    client.force_login(editor)
    # Ya publicado, el libro sigue ofreciendo sus partes, con lo que le queda a cada una.
    boxes = _parts(_act(client, "publish", book), book)
    assert {label: count for label, (_, count, _) in boxes.items()} == {
        "I. Los bordes": "· aprobadas o programadas: 0 de 2",
        "II. El centro": "· aprobadas o programadas: 1 de 1",
        "Sin parte": "· aprobadas o programadas: 1 de 1",
    }
    response = _publish(client, book, "II. El centro", "Sin parte")
    assert _notices(response) == [
        ("success", "“Nombre del libro” ya estaba publicado: se publicaron 1 poema y 1 texto.")
    ]
    response = _publish(client, book, *EVERY_PART)
    assert _notices(response) == [
        ("warning", "“Nombre del libro” ya estaba publicado: no se publicó ninguna pieza.")
    ]
    client.logout()
    assert _site_index(client, book) == ["I", "II", "III", "Notas"]


def test_who_publishes_books_but_not_poems_publishes_nothing(client, editor, groups):
    publish_poem = Permission.objects.get(
        content_type__app_label="content", codename="publish_poem"
    )
    groups[roles.EDITOR].permissions.remove(publish_poem)
    book, pieces = _book(status=S.APPROVED, states=dict.fromkeys(PIECES, S.APPROVED))
    client.force_login(editor)

    response = _publish(client, book, *EVERY_PART)

    assert _notices(response) == [
        ("warning", "Nombre del libro: no se movió nada. Poema «I»: sin permiso para publicar.")
    ]
    assert set(_states(book, pieces).values()) == {S.APPROVED}
    assert [_log(item) for item in (book, *pieces.values())] == [[]] * 5

    # Control: con el permiso, la misma acción publica el libro y sus piezas.
    groups[roles.EDITOR].permissions.add(publish_poem)
    _publish(client, book, *EVERY_PART)
    assert set(_states(book, pieces).values()) == {S.PUBLISHED}


def _seen(client, book, piece):
    """Dónde se ve una pieza para quien no entró al panel: su página, el índice de su libro, la
    búsqueda y el mapa del sitio."""
    url = piece.get_absolute_url()
    results = BeautifulSoup(
        client.get(reverse("site:search"), {"q": piece.title}).content, "html.parser"
    )
    return {
        "página": client.get(url).status_code == 200,
        "índice": piece.title in _site_index(client, book),
        "búsqueda": piece.title
        in [link.get_text(strip=True) for link in results.select(".search-list a")],
        "mapa del sitio": url in client.get(reverse("sitemap")).content.decode(),
    }


def test_unpublishing_the_book_hides_its_pieces_and_publishing_it_again_brings_them_back(
    client, editor, django_capture_on_commit_callbacks
):
    """El mapa del sitio sale de su caché, que se renueva al confirmarse cada cambio
    (config/listing_cache.py): las acciones corren con lo que se hace al confirmar."""
    book, pieces = _book(status=S.PUBLISHED, states=dict.fromkeys(PIECES, S.PUBLISHED))
    notes = pieces["notas"]
    everywhere = dict.fromkeys(("página", "índice", "búsqueda", "mapa del sitio"), True)
    assert _seen(client, book, notes) == everywhere, "control: antes se ve en todas partes"

    client.force_login(editor)
    with django_capture_on_commit_callbacks(execute=True):
        response = _act(client, "unpublish", book)
    assert _notices(response) == [
        ("success", "“Nombre del libro” pasó a «Borrador». Sus piezas conservan su estado.")
    ]
    client.logout()
    assert _seen(client, book, notes) == dict.fromkeys(everywhere, False)

    client.force_login(editor)
    with django_capture_on_commit_callbacks(execute=True):
        _act(client, "submit", book)
        _act(client, "accept", book)
        response = _publish(client, book, *EVERY_PART)
    assert _notices(response) == [("success", "“Nombre del libro” pasó a «Publicado».")]
    client.logout()
    assert _seen(client, book, notes) == everywhere
    assert set(_states(book, pieces).values()) == {S.PUBLISHED}
    assert [_log(piece) for piece in pieces.values()] == [[]] * 4, "su bitácora, intacta"


def test_a_scheduled_book_comes_out_on_time_with_its_scheduled_pieces(client, editor):
    book, pieces = _book(
        status=S.APPROVED,
        states={"i": S.APPROVED, "ii": S.APPROVED, "iii": S.IN_REVIEW, "notas": S.APPROVED},
    )
    client.force_login(editor)
    page = _act(client, "schedule", book).content.decode()
    assert "Solo se programan los libros aprobados, y con cada uno, sus piezas aprobadas" in page

    when = timezone.localtime() + timedelta(days=2)
    response = _act(
        client, "schedule", book, apply="1", published_at=when.strftime("%Y-%m-%dT%H:%M")
    )
    assert _notices(response)[0] == (
        "success",
        "“Nombre del libro” pasó a «Programado» con 2 poemas y 1 texto. Quedó como estaba: en «En "
        "revisión», 1 poema.",
    )
    assert _states(book, pieces) == {
        "libro": S.SCHEDULED,
        "i": S.SCHEDULED,
        "ii": S.SCHEDULED,
        "iii": S.IN_REVIEW,
        "notas": S.SCHEDULED,
    }
    assert {pieces[name].published_at for name in ("i", "ii", "notas")} == {book.published_at}

    # Mientras tanto se acepta el «III», que no estaba programado, se añade un epílogo ya
    # aceptado y el «II» se programa para después: ninguno de los tres sale con el libro.
    workflow.perform_transition(pieces["iii"], "accept", editor)
    epilogue = make_article(title="Epílogo", edition=book, position=50, status=S.APPROVED)
    later = book.published_at + timedelta(days=5)
    Poem.objects.filter(pk=pieces["ii"].pk).update(published_at=later)
    # Llega la hora. El «III» y el epílogo también tienen su fecha vencida, como una pieza que se
    # retiró de la cola y volvió a aprobada con su fecha: lo que sale es lo programado.
    due = timezone.now() - timedelta(minutes=1)
    for item in (book, pieces["i"], pieces["notas"], pieces["iii"], epilogue):
        type(item).objects.filter(pk=item.pk).update(published_at=due)

    assert publish_due_items() == 3, "el libro y sus dos piezas programadas para su hora"
    assert _states(book, pieces) == {
        "libro": S.PUBLISHED,
        "i": S.PUBLISHED,
        "ii": S.SCHEDULED,
        "iii": S.APPROVED,
        "notas": S.PUBLISHED,
    }
    out = (S.SCHEDULED, S.PUBLISHED, workflow.SYSTEM_NAME, "Publicación programada.")
    assert _log(book)[-1] == out
    epilogue.refresh_from_db()
    assert epilogue.status == S.APPROVED
    assert _log(pieces["i"]) == [(S.APPROVED, S.SCHEDULED, "editor_test", "Con el libro."), out]
    assert publish_due_items() == 0, "la segunda corrida no vuelve a publicar"


def test_publishing_a_book_asks_which_parts_go_and_says_why_another_cannot(client, editor):
    book, pieces = _book(
        status=S.APPROVED,
        states={"i": S.APPROVED, "ii": S.IN_REVIEW, "iii": S.SCHEDULED, "notas": S.APPROVED},
    )
    make_article(title="Prólogo", edition=book, position=5, status=S.APPROVED)
    draft = make_edition(publication=make_publication(title="Libro en borrador"))
    client.force_login(editor)
    listing = BeautifulSoup(
        client.get(reverse("admin:content_edition_changelist")).content, "html.parser"
    )
    assert listing.select_one('option[value="do_publish"]').get_text() == "Publicar…"

    response = _act(client, "publish", book, draft)
    page = BeautifulSoup(response.content, "html.parser")
    boxes = {
        box.select_one("h2").get_text(" ", strip=True): box.get_text(" ", strip=True)
        for box in page.select(".libro-por-publicar")
    }
    assert list(boxes) == ["Libro en borrador (Borrador)", "Nombre del libro (Aprobado)"]
    assert (
        "No se puede publicar desde el estado «Borrador»." in boxes["Libro en borrador (Borrador)"]
    )
    assert _parts(response, draft) == {}
    # Las partes, en el orden del libro, y lo que va sin parte, al final aunque abra el libro.
    assert [(label, count) for label, (_, count, _) in _parts(response, book).items()] == [
        ("I. Los bordes", "· aprobadas o programadas: 1 de 2"),
        ("II. El centro", "· aprobadas o programadas: 1 de 1"),
        ("Sin parte", "· aprobadas o programadas: 2 de 2"),
    ]

    # Una parte de otro libro no vale: la página vuelve con el error y no se mueve nada.
    foreign = EditionPart.objects.create(edition=draft, title="Ajena")
    forged = {**_page_data(response), f"libro-{book.pk}-parts": [str(foreign.pk)]}
    forged_response = client.post(reverse("admin:content_edition_changelist"), forged)
    assert "Escoja una opción válida" in forged_response.content.decode()
    assert _states(book, pieces)["libro"] == S.APPROVED

    # Sin ninguna parte marcada, se publica solo el libro, y lo que no se movió se dice.
    response = _send(client, response, {book: ()})
    assert _notices(response) == [
        ("warning", "Libro en borrador: no se puede publicar desde el estado «Borrador»."),
        ("success", "“Nombre del libro” pasó a «Publicado»."),
    ]
    assert _states(book, pieces) == {
        "libro": S.PUBLISHED,
        "i": S.APPROVED,
        "ii": S.IN_REVIEW,
        "iii": S.SCHEDULED,
        "notas": S.APPROVED,
    }
    # Ya publicado, cada parte se publica cuando se marca.
    assert _notices(_publish(client, book, "II. El centro")) == [
        ("success", "“Nombre del libro” ya estaba publicado: se publicó 1 poema.")
    ]


def test_a_book_approved_while_the_page_was_open_is_offered_before_it_is_published(client, editor):
    """Un libro que no se podía publicar al abrir la página de «Publicar…» llega sin casillas
    marcadas: no se publica sin ninguna pieza, sino que la página vuelve con sus partes."""
    book, pieces = _book(states=dict.fromkeys(PIECES, S.APPROVED))
    client.force_login(editor)
    page = _act(client, "publish", book)
    assert _parts(page, book) == {}

    # Mientras la página está abierta, otra editora acepta el libro.
    Edition.objects.filter(pk=book.pk).update(status=S.APPROVED)
    response = _send(client, page)
    assert _notices(response) == []
    assert (
        "Al abrir esta página, este libro no se podía publicar: revisa sus partes y vuelve a "
        "publicar." in BeautifulSoup(response.content, "html.parser").get_text(" ", strip=True)
    )
    assert {label: checked for label, (_, _, checked) in _parts(response, book).items()} == {
        "I. Los bordes": True,
        "II. El centro": True,
        "Sin parte": True,
    }
    assert set(_states(book, pieces).values()) == {S.APPROVED}

    # Enviada otra vez, ya con sus partes, se publica con ellas.
    assert _notices(_send(client, response)) == [
        ("success", "“Nombre del libro” pasó a «Publicado» con 3 poemas y 1 texto.")
    ]
    assert set(_states(book, pieces).values()) == {S.PUBLISHED}


def test_the_panel_says_what_will_not_be_seen(client, editor):
    client.force_login(editor)

    # Un libro cuya publicación del catálogo no está publicada no se ve: se avisa al publicarlo,
    # y no al aceptarlo.
    hidden, _ = _book(status=S.IN_REVIEW, published=False)
    kept = "Quedaron como estaban: en «Borrador», 3 poemas y 1 texto."
    assert _notices(_act(client, "accept", hidden)) == [
        ("success", f"“Nombre del libro” pasó a «Aprobado». {kept}")
    ]
    assert _notices(_publish(client, hidden, *EVERY_PART)) == [
        ("success", f"“Nombre del libro” pasó a «Publicado». {kept}"),
        (
            "warning",
            "Nombre del libro: no se verá hasta que su publicación del catálogo esté publicada.",
        ),
    ]

    # Una pieza de un libro sin publicar tampoco, ni publicada ni programada: un aviso por libro.
    book = make_edition(status=S.APPROVED, publication=make_publication(title="Otro libro"))
    iv, v, vi, viii = (
        make_poem(edition=book, title=title, status=S.APPROVED) for title in "IV V VI VIII".split()
    )
    loose = make_poem(title="Suelto", status=S.APPROVED)
    poems = reverse("admin:content_poem_changelist")

    def act(name, *selected, **data):
        return _notices(
            client.post(
                poems,
                {
                    "action": f"do_{name}",
                    "_selected_action": [poem.pk for poem in selected],
                    **data,
                },
                follow=True,
            )
        )

    assert act("publish", iv, loose) == [
        ("success", "2 poemas pasaron a «Publicado»."),
        ("warning", "IV · Otro libro: no se verá hasta que su libro esté publicado."),
    ]
    assert act("publish", v, vi) == [
        ("success", "2 poemas pasaron a «Publicado»."),
        ("warning", "2 poemas de “Otro libro” no se verán hasta que el libro esté publicado."),
    ]
    when = timezone.localtime() + timedelta(days=1)
    notices = act("schedule", viii, apply="1", published_at=when.strftime("%Y-%m-%dT%H:%M"))
    assert (
        "warning",
        "VIII · Otro libro: no se verá hasta que su libro esté publicado.",
    ) in notices

    # Control: una pieza de un libro publicado se ve, y no hay aviso.
    seen = make_edition(status=S.PUBLISHED, publication=make_publication(title="Libro publicado"))
    vii = make_poem(edition=seen, title="VII", status=S.APPROVED)
    assert act("publish", vii) == [("success", "1 poema pasó a «Publicado».")]


# ── Las guardas del flujo, que el panel no reemplaza ─────────────────────────────


def test_hiding_the_action_is_not_what_protects_a_published_book(editor, groups):
    """Sin el permiso de publicar libros, el panel no ofrece «Publicar…»; aunque se llame al flujo
    a mano, no publica las piezas de un libro publicado."""
    groups[roles.EDITOR].permissions.remove(
        Permission.objects.get(content_type__app_label="content", codename="publish_edition")
    )
    book, pieces = _book(status=S.PUBLISHED, states=dict.fromkeys(PIECES, S.APPROVED))
    with pytest.raises(PermissionDenied):
        workflow.perform_book_transition(book, "publish", editor)
    assert _states(book, pieces) == {"libro": S.PUBLISHED, **dict.fromkeys(PIECES, S.APPROVED)}


def test_a_book_unpublished_meanwhile_does_not_publish_its_pieces(editor):
    """Publicar las piezas de un libro publicado vuelve a mirar el libro bajo bloqueo: si otra
    persona lo despublicó, no se publica nada."""
    book, pieces = _book(status=S.PUBLISHED, states=dict.fromkeys(PIECES, S.APPROVED))
    stale = Edition.objects.get(pk=book.pk)
    workflow.perform_book_transition(book, "unpublish", editor)
    with pytest.raises(ValueError, match="«Borrador»"):
        workflow.perform_book_transition(stale, "publish", editor)
    assert _states(book, pieces) == {"libro": S.DRAFT, **dict.fromkeys(PIECES, S.APPROVED)}


def test_a_book_that_did_not_move_says_what_the_database_says(editor, groups):
    """Tras un movimiento que no se hizo, el libro que se le pasó al flujo no queda en el estado
    al que iba: quien lo vuelve a usar lo lee como está."""
    groups[roles.EDITOR].permissions.remove(
        Permission.objects.get(content_type__app_label="content", codename="publish_poem")
    )
    book, _ = _book(status=S.APPROVED, states=dict.fromkeys(PIECES, S.APPROVED))
    with pytest.raises(PermissionDenied, match="Poema «I»"):
        workflow.perform_book_transition(book, "publish", editor)
    assert (book.status, book.published_at) == (S.APPROVED, None)


def test_a_book_scheduled_with_its_own_date_gives_it_to_its_pieces(editor):
    when = timezone.now() + timedelta(days=4)
    book, pieces = _book(status=S.APPROVED, states=dict.fromkeys(PIECES, S.APPROVED))
    Edition.objects.filter(pk=book.pk).update(published_at=when)
    book.refresh_from_db()
    workflow.perform_book_transition(book, "schedule", editor)
    assert set(_states(book, pieces).values()) == {S.SCHEDULED}
    assert {piece.published_at for piece in pieces.values()} == {when}


def test_a_due_book_that_cannot_go_with_its_pieces_waits(monkeypatch):
    """Si el libro no puede salir con sus piezas (otra corrida o una acción manual movió alguna
    a la vez), no sale solo: espera a la corrida siguiente."""
    due = timezone.now() - timedelta(minutes=1)
    book, _ = _book(status=S.SCHEDULED, states=dict.fromkeys(PIECES, S.SCHEDULED))
    for item in (book, *Poem.objects.filter(edition=book), *Article.objects.filter(edition=book)):
        type(item).objects.filter(pk=item.pk).update(published_at=due)

    def raced(*args, **kwargs):
        raise ValueError("No se movió nada. Poema «I»: ya no está programado.")

    monkeypatch.setattr(workflow, "perform_book_transition", raced)
    assert publish_due_items() == 0
    book.refresh_from_db()
    assert book.status == S.SCHEDULED
    monkeypatch.undo()
    assert publish_due_items() == 5, "control: en la corrida siguiente sale con sus piezas"
