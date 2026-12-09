"""Textos, poemas y un registro largos de prueba, con los casos límite que la demostración no
tiene.

`seed_textos_largos` siembra seis textos y cinco poemas cercanos a los reales: una reseña de
once minutos, un ensayo de quince, una entrevista, una crónica, una crítica con todos los
casos límite y una reseña de dos libros; una letanía de más de cien líneas, un poema en
prosa, una oda de versos que no caben, un poema escalonado y uno breve de título larguísimo.
Y un registro de video sin póster, de título larguísimo, para la carátula.
Las pruebas de la hoja de la sala de lectura están en `test_css_sistema.py`.
"""

import pytest
from bs4 import BeautifulSoup
from django.core.management import call_command
from django.test import override_settings
from django.urls import reverse

from apps.content.models import Article, EditorialStatus, Poem, Tag
from apps.media.models import Recording
from apps.people.models import Contributor
from apps.reviews.models import BookAuthor, Publisher, Work

pytestmark = pytest.mark.django_db

PREFIJO = "zz-largo-"


def _sembrar(*argumentos):
    # Los comandos de desarrollo solo corren con DEBUG; las páginas se piden sin él, como en
    # producción.
    with override_settings(DEBUG=True):
        call_command("seed_textos_largos", *argumentos, verbosity=0)


def _textos():
    return Article.objects.filter(slug__startswith=PREFIJO)


def _poemas():
    return Poem.objects.filter(slug__startswith=PREFIJO)


def _registros():
    return Recording.objects.filter(slug__startswith=PREFIJO)


def test_siembra_seis_textos_y_cinco_poemas_publicados():
    _sembrar()
    assert _textos().count() == 6 and _poemas().count() == 5
    estados = {
        *_textos().values_list("status", flat=True),
        *_poemas().values_list("status", flat=True),
    }
    assert estados == {EditorialStatus.PUBLISHED}
    ensayo = _textos().get(slug=PREFIJO + "repetir-el-verso")
    assert ensayo.reading_time >= 15 and ensayo.authors.count() == 2
    critica = _textos().get(slug=PREFIJO + "contra-la-lectura-apurada")
    assert len(critica.title) > 190
    assert critica.authors.count() == 4 and critica.tags.count() == 8
    assert _textos().get(slug=PREFIJO + "dos-libros-sobre-el-agua").reviewed_works.count() == 2
    assert (
        len(_poemas().get(slug=PREFIJO + "letania-para-una-casa-que-se-vende").body.splitlines())
        > 100
    )


def test_sembrar_dos_veces_no_duplica_y_borrar_se_lleva_todo_lo_que_creo():
    _sembrar()
    _sembrar()
    assert _textos().count() == 6 and _poemas().count() == 5 and _registros().count() == 1
    _sembrar("--borrar")
    for modelo in (Article, Poem, Recording, Work, Publisher, BookAuthor, Tag, Contributor):
        assert not modelo.objects.filter(slug__startswith=PREFIJO).exists(), modelo.__name__


def test_firma_con_las_integrantes_que_hay_y_no_las_borra():
    """Sin integrantes, firma con invitadas que crea y después borra; con ellas, las usa."""
    Contributor.objects.create(slug="fernanda-soto", display_name="Fernanda Soto", is_member=True)
    _sembrar()
    resena = _textos().get(slug=PREFIJO + "la-casa-como-lengua-extranjera")
    assert [c.slug for c in resena.authors.all()] == ["fernanda-soto"]
    _sembrar("--borrar")
    assert Contributor.objects.filter(slug="fernanda-soto").exists(), "borró a una integrante"


def test_cada_pieza_se_lee_y_un_titulo_larguisimo_baja_un_paso(client):
    """Las once páginas responden con su título. Pasadas las noventa letras, el título de la
    columna ancla lleva la marca que lo baja un paso: en esa columna caben unas trece letras
    por línea en un poema, y un título así la llenaría de líneas."""
    _sembrar()
    for pieza in (*_textos(), *_poemas()):
        respuesta = client.get(pieza.get_absolute_url())
        assert respuesta.status_code == 200, pieza.slug
        titulo = BeautifulSoup(respuesta.content, "html.parser").select_one(".lectura-ancla h1")
        assert titulo.get_text() == pieza.title
        assert ("titulo-largo" in titulo.get("class", [])) == (len(pieza.title) > 90), pieza.slug


def test_el_registro_sin_poster_va_al_final_del_indice_con_su_titulo_en_la_caratula(client):
    """El registro de video no tiene póster: su miniatura y su placa llevan la carátula con el
    título. Va al final del índice, después de los registros de la demostración (el control,
    destacado y en la última posición de la tirada), y no se destaca."""
    demostracion = Recording.objects.create(
        slug="recital-de-la-demostracion",
        title="Recital de la demostración",
        embed_url="https://www.youtube.com/watch?v=WhWc3b3KhnY",
        featured=True,
        position=4,
        published=True,
    )
    _sembrar()
    (registro,) = _registros()
    assert len(registro.title) > 200 and registro.poster is None and not registro.featured

    indice = BeautifulSoup(client.get(reverse("media:recording_index")).content, "html.parser")
    tarjetas = indice.select("li.recording-card")
    assert [t.select_one("h2 a").get_text() for t in tarjetas] == [
        demostracion.title,
        registro.title,
    ]
    caratula = tarjetas[-1].select_one(".rec-miniatura .rec-caratula-titulo")
    assert caratula.get_text() == registro.title

    ficha = BeautifulSoup(client.get(registro.get_absolute_url()).content, "html.parser")
    placa = ficha.select_one(".player-consent")
    assert placa.select_one(".rec-caratula-titulo").get_text() == registro.title
    assert placa.select_one(".player-mando .embed-play"), "la placa no lleva su mando"
