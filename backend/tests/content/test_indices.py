"""Los índices de textos y de poemas, como la obra de la portada: los textos en tarjetas y los
poemas en cuartillas (ver «Las listas, con las mismas tarjetas» en docs/deferidos-y-decisiones.md).
Las demás listas, las de una sección, una etiqueta, una colección o una persona, siguen en filas.
"""

from datetime import timedelta

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.content.models import (
    ArticleContributor,
    Collection,
    CollectionPoem,
    PoemContributor,
    PublishStatus,
    ReviewedWork,
    Section,
    Tag,
)
from apps.media.templatetags.images import INDEX_CARD_COLUMNS, sizes
from apps.people.models import Contributor
from apps.reviews.models import Work
from config.pagination import PER_PAGE
from tests.factories import (
    make_image,
    make_published_article,
    make_published_poem,
    make_recording,
    soup,
)

pytestmark = pytest.mark.django_db


def _articles(count, **kwargs):
    """`count` textos publicados, del más nuevo al más viejo, una hora entre cada dos."""
    now = timezone.now()
    return [
        make_published_article(
            slug=f"texto-{i}", title=f"Texto {i}", published_at=now - timedelta(hours=i), **kwargs
        )
        for i in range(count)
    ]


def _poems(count):
    """`count` poemas publicados, del más nuevo al más viejo, una hora entre cada dos."""
    now = timezone.now()
    return [
        make_published_poem(
            slug=f"poema-{i}", title=f"Poema {i}", published_at=now - timedelta(hours=i)
        )
        for i in range(count)
    ]


def test_el_indice_de_textos_va_en_tarjetas_cuyo_titulo_viaja_y_sigue_paginado(client):
    """`/textos/` enseña cada texto en una tarjeta, como la portada, del más nuevo al más viejo:
    su título es un h2 bajo el h1 del índice y viaja a la página que abre. La paginación sigue:
    lo que no cabe en una página está en la siguiente, a un enlace."""
    articles = _articles(PER_PAGE + 2)
    first = soup(client, reverse("content:text_archive"))
    titles = first.select("ul.tarjetas > li.tarjeta h2.tarjeta-titulo > a[data-titulo-viaja]")
    assert [a["href"] for a in titles] == [a.get_absolute_url() for a in articles[:PER_PAGE]]
    assert first.select_one("nav.pagination a[href='?page=2']") is not None
    second = soup(client, reverse("content:text_archive") + "?page=2")
    assert [a["href"] for a in second.select("li.tarjeta h2 a")] == [
        a.get_absolute_url() for a in articles[PER_PAGE:]
    ]
    # Ya no son filas.
    assert not first.select("li.fila")


def test_una_seccion_y_una_etiqueta_siguen_en_filas(client):
    """Solo los índices cambian a tarjetas: una sección y una etiqueta enseñan sus textos en filas,
    que caben más por pantalla donde se busca un texto entre los de un tema."""
    section = Section.objects.create(slug="cronica", name="Crónica")
    tag = Tag.objects.create(slug="ciudad", name="Ciudad")
    for article in _articles(2, section=section):
        article.tags.add(tag)
    for url in (section.get_absolute_url(), tag.get_absolute_url()):
        page = soup(client, url)
        assert len(page.select("li.fila")) == 2, url
        assert not page.select("li.tarjeta"), url
    # Control: los mismos textos, en el índice, van en tarjetas.
    assert len(soup(client, reverse("content:text_archive")).select("li.tarjeta")) == 2


def test_el_indice_de_poemas_va_en_cuartillas_cuyo_titulo_viaja_y_sigue_paginado(client):
    """`/poemas/` enseña cada poema en una cuartilla, como la portada, con sus primeros versos:
    su título es un h2 bajo el h1 del índice y viaja a la página que abre. La paginación sigue."""
    poems = _poems(PER_PAGE + 1)
    first = soup(client, reverse("content:poem_index"))
    cuartillas = first.select("ul.cuartillas > li.cuartilla")
    titles = [c.select_one("h2.cuartilla-titulo > a[data-titulo-viaja]") for c in cuartillas]
    assert [a["href"] for a in titles] == [p.get_absolute_url() for p in poems[:PER_PAGE]]
    assert all(c.select_one(".cuartilla-hoja") is not None for c in cuartillas)
    assert first.select_one("nav.pagination a[href='?page=2']") is not None
    second = soup(client, reverse("content:poem_index") + "?page=2")
    assert [a["href"] for a in second.select("li.cuartilla h2 a")] == [
        poems[PER_PAGE].get_absolute_url()
    ]
    assert not first.select("li.fila")


def test_una_coleccion_sigue_enseñando_sus_poemas_en_filas(client):
    """Las cuartillas son del índice de poemas: una colección sigue enseñando los suyos en filas,
    con su primer verso."""
    poem = make_published_poem(slug="en-coleccion", body="Primer verso\nsegundo verso")
    collection = Collection.objects.create(
        slug="coleccion", title="Colección", status=PublishStatus.PUBLISHED
    )
    CollectionPoem.objects.create(collection=collection, poem=poem, position=1)
    page = soup(client, collection.get_absolute_url())
    assert page.select_one("li.fila--poema .fila-verso").get_text(strip=True) == "Primer verso"
    assert not page.select("li.cuartilla")
    # Control: el mismo poema, en el índice, va en una cuartilla.
    assert soup(client, reverse("content:poem_index")).select_one("li.cuartilla") is not None


def test_solo_las_imagenes_de_la_primera_fila_se_cargan_de_inmediato(client):
    """Las tarjetas de la primera fila del índice de textos, a la vista al abrir la página, cargan
    su imagen de inmediato: perezosa, el navegador la pediría tarde. Las demás esperan a que la
    página se acerque, para no pedir de entrada doce imágenes. La primera fila es la del ancho en
    que más lleva (`INDEX_CARD_COLUMNS`)."""
    for i, article in enumerate(_articles(INDEX_CARD_COLUMNS + 2)):
        article.cover_image = make_image(f"imagen-{i}")
        article.save()
    images = soup(client, reverse("content:text_archive")).select("li.tarjeta .tarjeta-imagen img")
    assert len(images) == INDEX_CARD_COLUMNS + 2
    assert [img.get("loading") for img in images] == [None] * INDEX_CARD_COLUMNS + ["lazy"] * 2


def test_la_imagen_y_la_tapa_de_una_tarjeta_del_indice_piden_su_columna(client):
    """La imagen de una tarjeta del índice y, sin ella, la tapa de la obra que reseña piden con
    `sizes` lo que miden en las columnas del índice (`tarjeta-indice` y `tapa-tarjeta-indice`),
    que no son las de la portada. Con copias de cada imagen, que es cuando el navegador elige."""
    with_image, with_cover = _articles(2)
    with_image.cover_image = make_image("imagen", size=(1200, 800), processed=True)
    with_image.save()
    cover_image = make_image("tapa", size=(500, 700), processed=True)
    work = Work.objects.create(slug="obra", title="Obra", cover_image=cover_image)
    ReviewedWork.objects.create(article=with_cover, work=work)
    page = soup(client, reverse("content:text_archive"))
    image, cover = page.select("li.tarjeta .tarjeta-imagen img")
    assert image["sizes"] == sizes("tarjeta-indice")
    assert cover.find_parent(class_="tarjeta-imagen--tapa") is not None
    assert cover["sizes"] == sizes("tapa-tarjeta-indice")


def test_los_indices_no_suman_consultas_con_cada_pieza(client):
    """Lo que pintan las tarjetas y las cuartillas (las firmas con su ficha, la tapa de la obra
    reseñada, el registro de un poema) llega con la lista: una página de doce piezas cuesta las
    mismas consultas que una de una."""
    member = Contributor.objects.create(slug="voz", display_name="Voz", is_member=True)
    now = timezone.now()

    def seed(start, stop):
        for i in range(start, stop):
            article = make_published_article(slug=f"t{i}", published_at=now - timedelta(hours=i))
            work = Work.objects.create(
                slug=f"o{i}", title=f"Obra {i}", cover_image=make_image(f"o{i}")
            )
            ReviewedWork.objects.create(article=article, work=work)
            ArticleContributor.objects.create(article=article, contributor=member)
            poem = make_published_poem(
                slug=f"p{i}", published_at=now - timedelta(hours=i), recording=make_recording()
            )
            PoemContributor.objects.create(poem=poem, contributor=member)

    def queries(url):
        with CaptureQueriesContext(connection) as captured:
            page = soup(client, url)
        return len(captured), page

    seed(0, 1)
    # La primera petición crea el perfil del sitio (SiteProfile.load): se descuenta.
    client.get(reverse("content:text_archive"))
    one = {
        url: queries(url)[0]
        for url in (reverse("content:text_archive"), reverse("content:poem_index"))
    }
    seed(1, 3)
    for url, with_one in one.items():
        with_three, page = queries(url)
        # Control: se ven las tres piezas, con su firma enlazada.
        assert len(page.select(":is(li.tarjeta, li.cuartilla)")) == 3, url
        assert len(page.select(":is(.tarjeta-firma, .cuartilla-firma) a")) == 3, url
        assert with_three == with_one, f"en {url}, cada pieza añade consultas"
