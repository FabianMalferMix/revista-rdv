"""El paso de una página a otra (ver «Pasar de una lectura a otra» en
docs/deferidos-y-decisiones.md).

estados.css le pide al navegador una transición de vista entre documentos y la anima según su
tipo, y static/js/transitions.js pone el tipo según lo que se pulsó. El guion lo lee del HTML:
las vecinas de una lectura dicen que son la anterior y la siguiente (rel="prev" y rel="next"), el
título de una pieza en una lista lleva `data-titulo-viaja` y la lectura tiene dónde recibirlo.
Aquí se comprueba ese HTML por HTTP y, en la hoja, que quien pide menos movimiento no recibe
transición. Cómo se ve el paso lo comprueba en Chrome la prueba de humo (tools/ux/browser-smoke.js).
"""

from datetime import timedelta

import pytest
from bs4 import BeautifulSoup
from django.conf import settings
from django.urls import reverse
from django.utils import timezone

from apps.content.models import EditionPart, EditorialStatus, PoemContributor
from apps.people.models import Contributor
from tests import css
from tests.factories import (
    make_edition,
    make_event,
    make_published_article,
    make_published_poem,
    make_recording,
    soup,
)

TRANSITIONS_JS = (settings.BASE_DIR / "static" / "js" / "transitions.js").read_text()
TRAVELS = "data-titulo-viaja"
REDUCED_MOTION_OFF = "@media (prefers-reduced-motion:no-preference)"


def _doors(page):
    """Las salidas del pie de una ficha, por su rótulo: adónde llevan y su relación con la
    página (`rel`), si la tienen."""
    return {
        li.select_one(".rotulo").get_text(): (li.a["href"], li.a.get("rel"))
        for li in page.select("nav.pie-entidad li")
    }


def _three(make, **fields):
    """Tres publicados, del más reciente al más antiguo: en el índice, el del medio tiene uno
    antes y otro después."""
    now = timezone.now()
    return [
        make(
            slug=f"{name}-{n}",
            title=f"{name.capitalize()} {n}",
            **fields,
            published_at=now - timedelta(days=n),
        )
        for n, name in enumerate(("primero", "medio", "ultimo"), start=1)
    ]


@pytest.mark.django_db
def test_the_neighbours_of_a_reading_say_which_comes_before_and_after(client):
    """«Anterior» y «siguiente» entre poemas y entre textos llevan rel="prev" y rel="next": con
    eso, al pulsarlos, la hoja pasa en ese sentido. Las demás salidas del pie no lo llevan, ni las
    vecinas de lo que no es una lectura, como una actividad, que pasan con el fundido."""
    for make, name in ((make_published_poem, "Poema"), (make_published_article, "Texto")):
        newer, middle, older = _three(make)
        doors = _doors(soup(client, middle.get_absolute_url()))
        assert doors[f"{name} anterior"] == (newer.get_absolute_url(), ["prev"])
        assert doors[f"{name} siguiente"] == (older.get_absolute_url(), ["next"])
        assert doors["Índice"][1] is None, f"el índice de un {name.lower()} lleva rel"

    now = timezone.now()
    events = [
        make_event(slug=f"actividad-{n}", title=f"Actividad {n}", starts_at=now - timedelta(days=n))
        for n in (1, 2, 3)
    ]
    doors = _doors(soup(client, events[1].get_absolute_url()))
    # Control: la actividad tiene sus dos vecinas, sin relación.
    assert {"Actividad anterior", "Actividad siguiente"} <= set(doors)
    assert doors["Actividad anterior"][1] is None and doors["Actividad siguiente"][1] is None


@pytest.mark.django_db
def test_a_piece_title_in_a_list_is_marked_to_travel(client):
    """El título de una pieza lleva `data-titulo-viaja` en las listas desde las que viaja hasta
    ser el de su página: los índices de poemas y de textos, la obra de la portada, el índice de
    un libro y los resultados de la búsqueda. Lo demás no lo lleva, aunque vaya en la misma fila
    o en la misma lista: la firma, que lleva a una persona, y el resultado que no es una pieza,
    como un registro, cuya página no tiene un título adonde llegar."""
    author = Contributor.objects.create(slug="autora", display_name="La Autora", is_member=True)
    poem = make_published_poem(slug="marea-alta", title="Marea alta")
    PoemContributor.objects.create(poem=poem, contributor=author)
    article = make_published_article(slug="sobre-la-marea", title="Sobre la marea")
    book = make_edition(status=EditorialStatus.PUBLISHED)
    part = EditionPart.objects.create(edition=book, title="I. La orilla")
    in_book = make_published_poem(
        slug="del-libro", title="Del libro", edition=book, part=part, position=10
    )
    recording = make_recording(slug="marea-en-vivo", title="Marea en vivo")

    def links(url, selector):
        return {a["href"]: a.has_attr(TRAVELS) for a in soup(client, url).select(selector)}

    poems = links(reverse("content:poem_index"), ".cuartilla a")
    assert poems[poem.get_absolute_url()] and not poems[author.get_absolute_url()]
    assert links(reverse("content:text_archive"), ".tarjeta a")[article.get_absolute_url()]
    obra = links(reverse("site:home"), ".home-obra a")
    assert obra[poem.get_absolute_url()] and obra[article.get_absolute_url()]
    assert not obra[author.get_absolute_url()]
    assert links(book.publication.get_absolute_url(), ".libro a")[in_book.get_absolute_url()]
    found = links(f"{reverse('site:search')}?q=marea", ".search-list a")
    assert found[poem.get_absolute_url()] and found[article.get_absolute_url()]
    assert found[recording.get_absolute_url()] is False


@pytest.mark.django_db
def test_a_reading_has_where_the_travelling_title_arrives(client):
    """Un poema y un texto tienen dónde recibir el título que viaja: el texto de su título, dentro
    del h1, que la página pide esperar antes de pintarse (<link rel="expect">). Sin esa espera, la
    transición podría empezar antes de que llegue el título y no encontrarlo. Un índice no espera
    ningún título: no recibe ninguno."""
    poem = make_published_poem(slug="umbral", title="Umbral")
    article = make_published_article(slug="la-casa", title="La casa vacía")
    for piece in (poem, article):
        page = soup(client, piece.get_absolute_url())
        expect = page.head.select_one('link[rel="expect"]')
        assert expect is not None and expect.get("blocking") == "render", piece.get_absolute_url()
        receiver = page.select_one(expect["href"])
        assert receiver is not None, (
            f"{piece.get_absolute_url()}: espera {expect['href']}, que no está"
        )
        assert receiver.find_parent("h1") is not None and receiver.get_text() == piece.title
        assert receiver.has_attr("data-titulo-llega"), (
            f"{piece.get_absolute_url()}: la primera pintura espera {expect['href']}, pero el "
            "título que viaja llega a [data-titulo-llega], y sin la espera la transición podría no "
            "encontrarlo. Los dos van en el mismo elemento, el texto del título dentro del h1."
        )
    index = soup(client, reverse("content:poem_index"))
    assert index.select_one('link[rel="expect"]') is None


@pytest.mark.django_db
def test_the_transition_script_listens_before_the_first_paint(client):
    """Sin defer ni async, en el <head>: la página nueva avisa de su transición (pagereveal) antes
    de la primera pintura, y la escucha de transitions.js tiene que estar puesta."""
    page = BeautifulSoup(client.get("/").content, "html.parser")
    script = page.head.select_one('script[src*="js/transitions.js"]')
    assert script is not None
    assert not script.has_attr("defer") and not script.has_attr("async")


def test_whoever_asks_for_less_motion_gets_no_page_transition():
    """La transición entre páginas se pide solo sin la preferencia de menos movimiento: con ella,
    el cambio de página es instantáneo, como sin la transición."""
    asked = css.at_rules("view-transition")
    assert asked, "la hoja no pide la transición entre páginas"
    assert {rule.context for rule in asked} == {(REDUCED_MOTION_OFF,)}
    assert all(rule["navigation"] == "auto" for rule in asked)


def test_the_page_is_named_only_while_it_passes_to_another():
    """En reposo la página no lleva nombre, y la transición de la cabecera al bajar anima solo la
    cabecera. Durante el paso a otra página sí lo lleva, y su foto es la pantalla tal como estaba:
    toda regla que le da nombre depende del tipo de la transición."""
    naming = [rule for rule in css.rules() if rule.get("view-transition-name") == "root"]
    assert naming, "nada le da nombre a la página durante el paso"
    for rule in naming:
        assert all(":active-view-transition-type(" in s for s in rule.selectors), rule.place


def test_the_transition_script_writes_no_styles():
    """La CSP no admite estilos en línea: el guion solo pone tipos y un atributo."""
    for forbidden in (".style", "cssText", 'setAttribute("style"'):
        assert forbidden not in TRANSITIONS_JS
