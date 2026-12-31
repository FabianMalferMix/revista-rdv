"""La ficha de poema no publica grabaciones inéditas.

Si la grabación de un poema publicado no está publicada, el HTML de la ficha (una página
indexada) no lleva ni su enlace ni el del proveedor, y despublicar un registro lo retira de la
ficha. Tampoco la anuncian la fila del índice de poemas ni la cuartilla de la portada.
"""

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.content.models import (
    Collection,
    CollectionPoem,
    EditorialStatus,
    Poem,
    PublishStatus,
)
from apps.media.models import Recording
from tests.factories import soup

pytestmark = pytest.mark.django_db


def _poema_con_registro(*, publicado):
    recording = Recording.objects.create(
        slug="inedito",
        title="Registro inédito",
        kind=Recording.Kind.AUDIO,
        embed_url="https://vimeo.com/999999",
        published=publicado,
    )
    poem = Poem.objects.create(
        slug="umbral",
        title="Umbral",
        body="verso",
        status=EditorialStatus.PUBLISHED,
        published_at=timezone.now(),
        recording=recording,
    )
    return poem, recording


@pytest.mark.parametrize("publicado", [True, False])
def test_la_ficha_no_expone_una_grabacion_no_publicada(client, publicado):
    """Del registro publicado, la ficha invita a escucharlo y enlaza su ficha (el control); del
    inédito no deja nada. El enlace del proveedor no va en ninguno de los dos casos: lo abre la
    ficha del registro, que pide permiso antes de conectar con el tercero."""
    poem, recording = _poema_con_registro(publicado=publicado)
    html = str(soup(client, reverse("content:poem_detail", args=[poem.slug])))
    seen = ("Escuchar el poema" in html, recording.get_absolute_url() in html)
    assert seen == (publicado, publicado)
    assert recording.embed_url not in html


def test_despublicar_retira_la_grabacion_de_la_ficha(client):
    """Reversibilidad: quitar `published` debe retirarla de inmediato."""
    poem, recording = _poema_con_registro(publicado=True)
    url = reverse("content:poem_detail", args=[poem.slug])
    assert recording.get_absolute_url() in str(soup(client, url))

    recording.published = False
    recording.save(update_fields=["published"])
    page = soup(client, url)
    assert page.select_one("h1").get_text(strip=True) == "Umbral"  # control: la ficha sigue
    assert recording.get_absolute_url() not in str(page)


@pytest.mark.parametrize("publicado", [True, False])
def test_la_tarjeta_del_listado_no_anuncia_registros_ineditos(client, publicado):
    """La cuartilla del índice de poemas y la fila de una colección avisan «con registro» si el
    registro está publicado (el control), y no si es inédito."""
    poem, _ = _poema_con_registro(publicado=publicado)
    collection = Collection.objects.create(
        slug="voces", title="Voces", status=PublishStatus.PUBLISHED
    )
    CollectionPoem.objects.create(collection=collection, poem=poem, position=0)
    for url, card in (
        (reverse("content:poem_index"), "li.cuartilla"),
        (collection.get_absolute_url(), "li.fila--poema"),
    ):
        row = soup(client, url).select_one(card)
        marks = [mark.get_text(strip=True) for mark in row.select(".fila-marca")]
        assert marks == (["♫ con registro"] if publicado else []), url


@pytest.mark.parametrize("publicado", [True, False])
def test_la_cuartilla_de_la_portada_no_anuncia_registros_ineditos(client, publicado):
    """En la portada, el pie de la cuartilla del poema dice «♫ con registro» si el registro está
    publicado (el control), y nada si es inédito: quien busca la voz del colectivo encuentra los
    poemas que se pueden escuchar, y la portada no anuncia lo que no se publicó."""
    _poema_con_registro(publicado=publicado)
    (cuartilla,) = soup(client, reverse("site:home")).select(".home-obra .cuartilla")
    assert cuartilla.h3.get_text(strip=True) == "Umbral"
    marks = [mark.get_text(strip=True) for mark in cuartilla.select(".fila-marca")]
    assert marks == (["♫ con registro"] if publicado else [])


def test_published_recording_es_none_sin_grabacion():
    """Sin registro, `published_recording` da `None`, lo mismo que con uno inédito: es por donde la
    ficha y el listado llegan al registro de un poema, y no puede fallar con los poemas que no
    tienen ninguno."""
    poem = Poem.objects.create(
        slug="sin-registro",
        title="Sin registro",
        body="x",
        status=EditorialStatus.PUBLISHED,
        published_at=timezone.now(),
    )
    assert poem.published_recording is None
