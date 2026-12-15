"""Los textos que Django arma con el nombre de un modelo concuerdan, en el panel, con su género y
su número.

Son los avisos al guardar, al borrar y al pedir una ficha que no existe, las dos confirmaciones
de borrar (también cuando no se puede), la acción de borrar de la lista y su aviso, lo que dice
una lista al marcar todas sus filas y el «Histórico» de lo que se agrega, se cambia o se borra
dentro de una ficha. Se recorren con un modelo femenino (la convocatoria) y uno masculino (el
hito), con una fila y con dos. El género de cada nombre se declara una vez, en
config/panel_agreement.py, y una prueba falla si a un modelo del panel le falta.

El contador de lo marcado va sin género, y las confirmaciones de borrar no dan por hecho quién
responde: ni la pregunta ni los botones dicen «seguro».
"""

from datetime import timedelta
from itertools import count
from pathlib import Path

import pytest
from bs4 import BeautifulSoup
from django.contrib import admin
from django.contrib.admin.helpers import ACTION_CHECKBOX_NAME
from django.contrib.staticfiles import finders
from django.urls import reverse
from django.utils import timezone

from apps.agenda.models import Milestone
from apps.content.models import LEGAL_PAGES, Article, EditorialNote, Page
from apps.reviews.models import Work
from apps.showcase.models import WhereToBuy
from apps.submissions.models import Call
from config.panel_agreement import GENDERS
from tests.factories import (
    admin_form_fields,
    admin_js_catalog,
    make_image,
    make_poem,
    make_publication,
    soup,
)

pytestmark = pytest.mark.django_db

_n = count(1)


def _text(node):
    return " ".join(node.get_text(" ").split())


def _messages(response):
    """Los avisos de Django tras una acción, como se leen: los de arriba de la página, no los de
    su contenido. El nombre de la fila puede ir enlazado, a media frase."""
    page = BeautifulSoup(response.content, "html.parser")
    items = page.select("#content-start > ul.messagelist li")
    return [" ".join(item.get_text().split()) for item in items]


def _unsaved_call(title):
    now = timezone.now()
    return Call(
        slug=f"convocatoria-{next(_n)}",
        title=title,
        opens_at=now - timedelta(days=1),
        closes_at=now + timedelta(days=30),
    )


def _call(title="Poesía y ciudad"):
    call = _unsaved_call(title)
    call.save()
    return call


def _new_call(title="Traducciones"):
    return {
        "slug": f"convocatoria-{next(_n)}",
        "title": title,
        "opens_at_0": "2026-11-20",
        "opens_at_1": "10:00:00",
        "closes_at_0": "2026-12-20",
        "closes_at_1": "10:00:00",
    }


def _milestone(title="Fundación"):
    return Milestone.objects.create(year=2019, title=title)


# El modelo femenino y el masculino: cómo se crea una fila y muchas, qué manda el formulario de
# alta y cómo nombra el panel cada cosa.
CONVOCATORIA = {
    "model": Call,
    "url": "submissions_call",
    "form": "call_form",
    "make": _call,
    "make_many": lambda rows: Call.objects.bulk_create(
        _unsaved_call(f"Convocatoria {n}") for n in range(rows)
    ),
    "new": _new_call,
    "new_name": "Traducciones",
    "name": "Poesía y ciudad",
    "the": "La convocatoria",
    "ending": "a",
    "it": "la",
    "another": "otra convocatoria",
    "the_selected": ("la convocatoria seleccionada", "las convocatorias seleccionadas"),
    "deleted": ("Eliminada 1 convocatoria", "Eliminadas 2 convocatorias"),
    "action": "Eliminar las convocatorias seleccionadas",
    "the_rows": ("las", "convocatorias"),
}
HITO = {
    "model": Milestone,
    "url": "agenda_milestone",
    "form": "milestone_form",
    "make": _milestone,
    "make_many": lambda rows: Milestone.objects.bulk_create(
        Milestone(year=2019, title=f"Hito {n}") for n in range(rows)
    ),
    "new": lambda: {"year": "2020", "title": "Primer libro"},
    "new_name": "2020 — Primer libro",
    "name": "2019 — Fundación",
    "the": "El hito",
    "ending": "o",
    "it": "lo",
    "another": "otro hito",
    "the_selected": ("el hito seleccionado", "los hitos seleccionados"),
    "deleted": ("Eliminado 1 hito", "Eliminados 2 hitos"),
    "action": "Eliminar los hitos seleccionados",
    "the_rows": ("los", "hitos"),
}
MODELS = pytest.mark.parametrize("model", [CONVOCATORIA, HITO], ids=["femenino", "masculino"])


def _save(client, url, form, button, **changes):
    data = admin_form_fields(client.get(url).content, form)
    response = client.post(url, {**data, **changes, button: "1"}, follow=True)
    assert response.status_code == 200
    return response


@MODELS
def test_saving_says_the_model_with_its_gender(client, editor, model):
    client.force_login(editor)
    add = reverse(f"admin:{model['url']}_add")
    added = f"{model['the']} “{model['new_name']}” fue agregad{model['ending']} correctamente."

    def save(url, button, **changes):
        return _messages(_save(client, url, model["form"], button, **changes))

    assert save(add, "_save", **model["new"]()) == [added]
    assert save(add, "_continue", **model["new"]()) == [
        f"{added} Puede volver a editar{model['it']} a continuación."
    ]
    assert save(add, "_addanother", **model["new"]()) == [
        f"{added} Puede agregar {model['another']} a continuación."
    ]

    change = reverse(f"admin:{model['url']}_change", args=[model["make"]().pk])
    changed = f"{model['the']} “{model['name']}” se cambió correctamente."
    assert save(change, "_save") == [changed]
    assert save(change, "_continue") == [
        f"{changed} Puede volver a editar{model['it']} a continuación."
    ]
    assert save(change, "_addanother") == [
        f"{changed} Puede agregar {model['another']} a continuación."
    ]


def test_the_saved_row_keeps_its_link_and_its_name_escaped(client, editor):
    """El aviso dicho por el panel enlaza la fila como el de Django, y su nombre sigue escapado: un
    título con HTML se lee, no se interpreta."""
    client.force_login(editor)
    add = reverse("admin:submissions_call_add")
    response = _save(client, add, "call_form", "_save", **_new_call("Poesía <em>urbana</em>"))
    call = Call.objects.get(title="Poesía <em>urbana</em>")
    [item] = BeautifulSoup(response.content, "html.parser").select(
        "#content-start > ul.messagelist li"
    )
    link = item.select_one("a")
    assert link["href"] == reverse("admin:submissions_call_change", args=[call.pk])
    assert _text(link) == "Poesía <em>urbana</em>"
    assert not item.select("em")


@MODELS
def test_a_missing_row_says_the_model_with_its_gender(client, editor, model):
    client.force_login(editor)
    response = client.get(reverse(f"admin:{model['url']}_change", args=[999999]), follow=True)
    assert _messages(response) == [
        f"{model['the']} con el ID “999999” no existe. ¿Quizás fue eliminad{model['ending']}?"
    ]


def _confirmation(page):
    """Lo que dice una confirmación de borrar, como se lee: su título en la página y en la
    pestaña, el final de la miga de pan, la pregunta y los dos botones."""
    form = page.select_one("#content form")
    return {
        "title": _text(page.select_one("#content h1")),
        "tab": page.title.get_text().split(" | ")[0],
        "breadcrumb": _text(page.select_one(".breadcrumbs")).split(" › ")[-1],
        "question": _text(page.select_one("#content p")),
        "buttons": (form.select_one('[type="submit"]')["value"], _text(form.select_one("a"))),
    }


def _assumes_who_answers(page):
    return "segur" in _text(page.select_one("#content")).lower()


@MODELS
def test_deleting_a_row_says_the_model_with_its_gender(client, editor, model):
    client.force_login(editor)
    url = reverse(f"admin:{model['url']}_delete", args=[model["make"]().pk])
    the = model["the"].lower()

    page = soup(client, url)
    assert _confirmation(page) == {
        "title": f"Eliminar {the}",
        "tab": f"Eliminar {the}",
        "breadcrumb": "Eliminar",
        "question": (
            f"¿Eliminar {the} “{model['name']}”? Se borrarán los siguientes objetos relacionados:"
        ),
        "buttons": ("Sí, eliminar", "No, volver"),
    }
    assert not _assumes_who_answers(page)
    assert _messages(client.post(url, {"post": "yes"}, follow=True)) == [
        f"{model['the']} “{model['name']}” fue eliminad{model['ending']} correctamente."
    ]


def _delete_from_the_list(client, model, rows, **confirmed):
    return client.post(
        reverse(f"admin:{model['url']}_changelist"),
        {"action": "delete_selected", ACTION_CHECKBOX_NAME: [row.pk for row in rows], **confirmed},
        follow=True,
    )


@MODELS
def test_deleting_from_the_list_says_the_model_with_its_gender_and_number(client, editor, model):
    client.force_login(editor)
    changelist = reverse(f"admin:{model['url']}_changelist")
    one, two, three = (model["make"](title) for title in ("Uno", "Dos", "Tres"))

    action = soup(client, changelist).select_one('select[name="action"] [value="delete_selected"]')
    assert _text(action) == model["action"]

    for rows, selected in zip(([one], [two, three]), model["the_selected"], strict=True):
        page = BeautifulSoup(_delete_from_the_list(client, model, rows).content, "html.parser")
        assert _confirmation(page) == {
            "title": f"Eliminar {selected}",
            "tab": f"Eliminar {selected}",
            "breadcrumb": f"Eliminar {selected}",
            "question": (
                f"¿Eliminar {selected}? Todos los siguientes objetos y sus elementos relacionados "
                "serán borrados:"
            ),
            "buttons": ("Sí, eliminar", "No, volver"),
        }
        assert not _assumes_who_answers(page)

    for rows, deleted in zip(([one], [two, three]), model["deleted"], strict=True):
        response = _delete_from_the_list(client, model, rows, post="yes")
        assert _messages(response) == [f"{deleted} correctamente."]


def _selection(page):
    """Lo que dice la barra de acciones de una lista de lo que está marcado, como la pinta el
    servidor: el contador y, si las filas no caben en una página, el enlace que las marca todas,
    con su título, y lo que dice la lista después."""
    bar = page.select_one("#changelist-form .actions")
    link = bar.select_one(".question a")
    every = bar.select_one(".all")
    return {
        "counter": _text(bar.select_one(".action-counter")),
        "mark_every_row": link and (_text(link), link["title"]),
        "every_row_marked": every and _text(every),
    }


@MODELS
def test_a_list_counts_what_is_marked_without_gender(client, editor, model):
    """El contador lo pinta el servidor y lo reescribe admin/js/actions.js con el catálogo que
    recibe la página, con cada fila que se marca: los dos dicen lo mismo, sin género. Una lista
    que cabe en una página no ofrece marcar las de las demás."""
    for title in ("Uno", "Dos", "Tres"):
        model["make"](title)
    client.force_login(editor)
    page = soup(client, reverse(f"admin:{model['url']}_changelist"))
    assert _selection(page) == {
        "counter": "Selección: 0 de 3",
        "mark_every_row": None,
        "every_row_marked": None,
    }

    # El guion escribe el texto que el catálogo da a este msgid, con las filas marcadas y las de
    # la página.
    script = Path(finders.find("admin/js/actions.js")).read_text(encoding="utf-8")
    assert "ngettext('%(sel)s of %(cnt)s selected', '%(sel)s of %(cnt)s selected', sel)" in script
    forms = admin_js_catalog(client, page)["%(sel)s of %(cnt)s selected"]
    assert set(forms) == {"Selección: %(sel)s de %(cnt)s"}, forms
    assert forms[0] % {"sel": 0, "cnt": 3} == _selection(page)["counter"]


@MODELS
def test_a_long_list_offers_to_mark_every_row_with_its_gender_and_number(client, editor, model):
    per_page = admin.site.get_model_admin(model["model"]).list_per_page
    rows = per_page + 50
    model["make_many"](rows)
    the, name = model["the_rows"]
    client.force_login(editor)
    page = soup(client, reverse(f"admin:{model['url']}_changelist"))
    assert _selection(page) == {
        "counter": f"Selección: 0 de {per_page}",
        "mark_every_row": (
            f"Seleccionar {the} {rows} {name}",
            f"Seleccionar {the} {name} de todas las páginas",
        ),
        "every_row_marked": f"Selección: {the} {rows} {name}",
    }


def _list_confirmation(client, admin_url, rows):
    response = client.post(
        reverse(f"admin:{admin_url}_changelist"),
        {"action": "delete_selected", ACTION_CHECKBOX_NAME: [row.pk for row in rows]},
    )
    assert response.status_code == 200
    return BeautifulSoup(response.content, "html.parser")


def _title_and_reason(page):
    return _text(page.select_one("#content h1")), _text(page.select_one("#content p"))


def test_a_protected_row_says_why_with_its_gender_and_number(client, editor):
    """Una obra reseñada y una imagen en uso no se borran: las confirmaciones lo dicen
    concordado."""
    work = Work.objects.create(slug="antologia", title="Antología del margen")
    review = Article.objects.create(slug="sobre-la-antologia", title="Sobre", body="<p>x</p>")
    review.reviewed_works.add(work)
    covers = [make_image(f"tapa-{n}", alt=f"Tapa {n}") for n in (1, 2)]
    for cover in covers:
        make_publication(cover=cover)
    client.force_login(editor)

    page = soup(client, reverse("admin:reviews_work_delete", args=[work.pk]))
    assert _title_and_reason(page) == (
        "No se puede eliminar la obra",
        "La eliminación de la obra “Antología del margen” requeriría eliminar los siguientes "
        "objetos relacionados protegidos:",
    )
    page = soup(client, reverse("admin:media_mediaasset_delete", args=[covers[0].pk]))
    assert _title_and_reason(page) == (
        "No se puede eliminar el recurso",
        f"La eliminación del recurso “{covers[0]}” requeriría eliminar los siguientes objetos "
        "relacionados protegidos:",
    )
    for rows, title, selected in (
        (covers[:1], "No se puede eliminar el recurso seleccionado", "del recurso seleccionado"),
        (
            covers,
            "No se pueden eliminar los recursos seleccionados",
            "de los recursos seleccionados",
        ),
    ):
        assert _title_and_reason(_list_confirmation(client, "media_mediaasset", rows)) == (
            title,
            f"La eliminación {selected} requeriría el borrado de los siguientes objetos protegidos "
            "relacionados:",
        )


def test_rows_the_account_cannot_delete_say_so_with_their_gender_and_number(
    client, editor, legal_pages
):
    """Las páginas legales no se borran. Marcadas en la lista, la confirmación dice que la cuenta
    no puede, concordado con una y con dos."""
    legal = list(Page.objects.filter(slug__in=LEGAL_PAGES).order_by("pk"))
    client.force_login(editor)
    for rows, title, selected in (
        (legal[:1], "No se puede eliminar la página seleccionada", "de la página seleccionada"),
        (
            legal[:2],
            "No se pueden eliminar las páginas seleccionadas",
            "de las páginas seleccionadas",
        ),
    ):
        assert _title_and_reason(_list_confirmation(client, "content_page", rows)) == (
            title,
            f"La eliminación {selected} resultaría en el borrado de objetos relacionados, pero su "
            "cuenta no tiene permisos para borrar los siguientes tipos de objetos:",
        )


def _history(client, admin_url, row):
    page = soup(client, reverse(f"admin:{admin_url}_history", args=[row.pk]))
    return [_text(cell) for cell in page.select("#change-history tbody td:last-child")]


def test_the_history_names_a_row_of_a_form_with_its_gender(client, editor):
    """Una nota editorial (femenino) en un poema, y un punto de venta (masculino) en una
    publicación: se agregan, se cambian y se borran desde la ficha. Lo que no nombra un modelo
    queda como lo dice Django."""
    poem = make_poem(owner=editor, title="Umbral")
    url = reverse("admin:content_poem_change", args=[poem.pk])
    notes = "content-editorialnote-content_type-object_id"
    client.force_login(editor)

    def save(**changes):
        data = admin_form_fields(client.get(url).content, "poem_form")
        assert client.post(url, {**data, **changes}).status_code == 302

    save(title="Umbrales", **{f"{notes}-0-body": "Revisa la tercera estrofa."})
    note = str(EditorialNote.objects.get())
    save(**{f"{notes}-0-body": "Revisa la cuarta estrofa."})
    save(**{f"{notes}-0-DELETE": "on"})
    assert _history(client, "content_poem", poem)[-3:] == [
        f"Modificado Título. Agregada la nota editorial “{note}”.",
        f"Cambios en Nota de la nota editorial “{note}”.",
        f"Eliminada la nota editorial “{note}”.",
    ]

    publication = make_publication(title="Cuaderno de bitácora")
    url = reverse("admin:showcase_publication_change", args=[publication.pk])
    data = admin_form_fields(client.get(url).content, "publication_form")
    shop = {
        "where_to_buy-0-label": "Librería del sur",
        "where_to_buy-0-url": "https://example.com/",
    }
    assert client.post(url, {**data, **shop}).status_code == 302
    where = str(WhereToBuy.objects.get())
    data = admin_form_fields(client.get(url).content, "publication_form")
    assert client.post(url, {**data, "where_to_buy-0-DELETE": "on"}).status_code == 302
    assert _history(client, "showcase_publication", publication)[-2:] == [
        f"Agregado el punto de venta “{where}”.",
        f"Eliminado el punto de venta “{where}”.",
    ]


def _panel_nouns():
    """El nombre de cada modelo del panel, el de sus fichas y el de sus inlines, con su modelo."""
    nouns = {}
    for model, model_admin in admin.site._registry.items():
        for shown in (model, *(inline.model for inline in model_admin.inlines)):
            nouns[str(shown._meta.verbose_name)] = shown._meta.label
    return nouns


def test_every_model_of_the_panel_declares_its_gender():
    nouns = _panel_nouns()
    # Control: llega a las fichas, a los inlines y a los modelos de otras bibliotecas.
    assert {"convocatoria", "nota editorial", "access attempt"} <= set(nouns), sorted(nouns)
    undeclared = sorted(f"{noun} ({nouns[noun]})" for noun in set(nouns) - set(GENDERS))
    assert not undeclared, "sin género: " + ", ".join(undeclared)
    assert not sorted(set(GENDERS) - set(nouns)), "género de un nombre que ningún modelo usa"
