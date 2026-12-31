"""Las firmas salen en el orden de la coautoría, no en el del alfabeto.

Cada caso firma a «Zoe Zamora» antes que a «Ana Abarca»: el alfabeto las pondría al revés,
así que cada aserción de orden es también el control de que las dos firmas aparecen.
"""

import json
from xml.etree import ElementTree

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.content.models import (
    ArticleContributor,
    Collection,
    CollectionArticle,
    CollectionPoem,
    EditorialStatus,
    Poem,
    PoemContributor,
    PublishStatus,
)
from apps.people.models import Contributor
from tests.factories import make_article, soup

pytestmark = pytest.mark.django_db

ORDEN = ["Zoe Zamora", "Ana Abarca"]


def _firmantes():
    return [
        Contributor.objects.create(slug="zoe", display_name="Zoe Zamora"),
        Contributor.objects.create(slug="ana", display_name="Ana Abarca"),
    ]


@pytest.fixture
def texto():
    zoe, ana = _firmantes()
    articulo = make_article(
        slug="a-cuatro-manos",
        title="A cuatro manos",
        status=EditorialStatus.PUBLISHED,
        published_at=timezone.now(),
    )
    # Ana entra primero en la tabla: el orden lo decide `position`, no el alta.
    ArticleContributor.objects.create(article=articulo, contributor=ana, position=1)
    ArticleContributor.objects.create(article=articulo, contributor=zoe, position=0)
    return articulo


@pytest.fixture
def poema():
    zoe, ana = _firmantes()
    pieza = Poem.objects.create(
        slug="a-dos-voces",
        title="A dos voces",
        body="Un verso",
        status=EditorialStatus.PUBLISHED,
        published_at=timezone.now(),
    )
    PoemContributor.objects.create(poem=pieza, contributor=ana, position=1)
    PoemContributor.objects.create(poem=pieza, contributor=zoe, position=0)
    return pieza


def _mas_de(sopa):
    return [
        li.a.get_text()
        for li in sopa.select("nav.pie-entidad li")
        if li.select_one(".rotulo").get_text() == "Más de"
    ]


def test_article_page_signs_in_coauthorship_order(client, texto):
    sopa = soup(client, texto.get_absolute_url())
    assert [a.get_text() for a in sopa.select(".lectura-firmas a")] == ORDEN
    assert [m["content"] for m in sopa.select('meta[property="article:author"]')] == ORDEN


def test_article_footer_offers_more_from_each_author_in_order(client, texto):
    assert _mas_de(soup(client, texto.get_absolute_url())) == ORDEN


def test_article_json_ld_lists_authors_in_order(client, texto):
    sopa = soup(client, texto.get_absolute_url())
    datos = [json.loads(s.string) for s in sopa.select('script[type="application/ld+json"]')]
    articulo = next(d for d in datos if d.get("@type") != "Organization" and "author" in d)
    assert [a["name"] for a in articulo["author"]] == ORDEN


def _coleccion():
    return Collection.objects.create(
        slug="a-varias-manos", title="A varias manos", status=PublishStatus.PUBLISHED
    )


def test_article_card_signs_in_order(client, texto):
    """La tarjeta del índice de textos y la fila de una colección firman cada una con su
    etiqueta, y las dos en el orden de la coautoría."""
    sopa = soup(client, reverse("content:text_archive"))
    tarjeta = next(t for t in sopa.select("li.tarjeta") if "A cuatro manos" in t.get_text())
    assert [a.get_text() for a in tarjeta.select(".tarjeta-firma a")] == ORDEN
    coleccion = _coleccion()
    CollectionArticle.objects.create(collection=coleccion, article=texto)
    fila = soup(client, coleccion.get_absolute_url()).select_one("li.fila")
    assert [a.get_text() for a in fila.select(".fila-pie a")] == ORDEN


def test_rss_names_authors_in_order(client, texto):
    respuesta = client.get(reverse("feed"))
    assert respuesta.status_code == 200
    item = ElementTree.fromstring(respuesta.content).find("channel/item")
    assert item.findtext("title") == "A cuatro manos"
    assert item.findtext("{http://purl.org/dc/elements/1.1/}creator") == ", ".join(ORDEN)


def test_poem_page_and_card_sign_in_order(client, poema):
    """La ficha del poema, la cuartilla del índice de poemas y la fila de una colección firman en
    el orden de la coautoría."""
    sopa = soup(client, poema.get_absolute_url())
    assert [a.get_text() for a in sopa.select(".lectura-firmas a")] == ORDEN
    assert _mas_de(sopa) == ORDEN
    indice = soup(client, reverse("content:poem_index"))
    cuartilla = next(c for c in indice.select("li.cuartilla") if "A dos voces" in c.get_text())
    assert [a.get_text() for a in cuartilla.select(".cuartilla-firma a")] == ORDEN
    coleccion = _coleccion()
    CollectionPoem.objects.create(collection=coleccion, poem=poema, position=0)
    fila = soup(client, coleccion.get_absolute_url()).select_one("li.fila")
    assert [a.get_text() for a in fila.select(".fila-pie a")] == ORDEN


def test_same_position_keeps_the_order_they_were_added(client):
    """A igual posición, desempata el alta: el inline del panel propone la 0 en cada fila."""
    zoe, ana = _firmantes()
    articulo = make_article(
        slug="empate", status=EditorialStatus.PUBLISHED, published_at=timezone.now()
    )
    ArticleContributor.objects.create(article=articulo, contributor=zoe)
    ArticleContributor.objects.create(article=articulo, contributor=ana)
    sopa = soup(client, articulo.get_absolute_url())
    assert [a.get_text() for a in sopa.select(".lectura-firmas a")] == ORDEN
