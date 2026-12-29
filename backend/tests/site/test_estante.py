"""El estante de la portada (ver «El estante de publicaciones» en docs/deferidos-y-decisiones.md).

Una publicación de frente y hasta siete de lomo, de pie sobre la tabla, con la ficha de la de
frente al lado y «Ver todo el catálogo →» bajo la tabla. Va de frente la marcada «Destacada» y,
si no hay, la primera según «Posición». Sin JavaScript cada lomo lleva a su ficha;
static/js/estante.js lo convierte en un botón que saca ese libro al frente. Nada se mueve solo.
"""

import re
from io import BytesIO

import pytest
from django.conf import settings
from django.core.files.base import ContentFile
from django.test import TestCase
from django.urls import reverse
from PIL import Image

from apps.media.models import MediaAsset
from apps.media.templatetags.images import SIZES, sizes
from apps.reviews.models import Publisher
from apps.showcase.models import INK, SURFACE
from apps.site.portada import ESTANTE
from config.breakpoints import ESTANTE_WIDE, from_cut
from tests import css
from tests.factories import make_image, make_publication, soup
from tests.scripts import shared_by_common, taken_from_common

pytestmark = pytest.mark.django_db

BACKEND = settings.BASE_DIR
ESTANTE_JS = (BACKEND / "static" / "js" / "estante.js").read_text()


def _estante(client):
    sopa = soup(client, reverse("site:home"))
    return sopa, sopa.select_one("section.home-publicaciones")


def _titulos(estante):
    return [f.select_one(".estante-titulo").get_text() for f in estante.select(".estante-ficha")]


def test_va_de_frente_la_destacada_y_si_no_la_primera_por_orden(client):
    make_publication(slug="a", title="Primera", position=0)
    make_publication(slug="b", title="Segunda", position=1)
    _, estante = _estante(client)
    assert _titulos(estante) == ["Primera", "Segunda"]
    assert "es-frente" in estante.select(".ejemplar")[0]["class"]
    make_publication(slug="c", title="Destacada", position=2, featured=True)
    _, estante = _estante(client)
    assert _titulos(estante) == ["Destacada", "Primera", "Segunda"]
    assert ["es-frente" in e["class"] for e in estante.select(".ejemplar")] == [True, False, False]
    assert [f.has_attr("hidden") for f in estante.select(".estante-ficha")] == [False, True, True]


def test_each_book_names_its_own_card(client):
    """El guion empareja cada lomo con su ficha por id, no por el orden de los dos bucles."""
    for i, title in enumerate(["Primera", "Segunda", "Tercera"]):
        make_publication(slug=f"p{i}", title=title, position=i)
    sopa, estante = _estante(client)
    books = estante.select(".ejemplar")
    assert len(books) == 3
    for book in books:
        card = sopa.find(id=book["data-ficha"])
        assert card is not None and "estante-ficha" in card["class"]
        spine = book.select_one(".ejemplar-lomo-titulo").get_text()
        assert card.select_one(".estante-titulo").get_text() == spine


def test_hasta_ocho_y_el_catalogo_bajo_la_tabla(client):
    """Una de frente y hasta siete de lomo, lo que cabe a 951 px junto a la ficha angosta.
    Quien busca una que no está, tiene «Ver todo el catálogo →» bajo la tabla, como botón
    lleno: un enlace aparte en la cabeza de la sección pasaría inadvertido. En la cabeza, solo
    el título lleva al catálogo, como el de las demás secciones."""
    for i in range(10):
        make_publication(slug=f"p{i}", title=f"Publicación {i}", position=i)
    _, estante = _estante(client)
    assert ESTANTE == 8
    assert len(estante.select(".estante-tabla > .ejemplar")) == ESTANTE
    catalogo = estante.select_one(".estante-mueble > .estante-catalogo a.btn.btn--primary")
    assert catalogo["href"] == reverse("showcase:publication_index")
    assert catalogo.get_text(strip=True) == "Ver todo el catálogo→"
    in_head = [(a.parent.name, a["href"]) for a in estante.select(".estante-cabeza a")]
    assert in_head == [("h2", catalogo["href"])], (
        f"la cabeza del estante lleva los enlaces {in_head}: el único es su título, que lleva al"
        " catálogo (url en su cabeza de sección, en site/home.html). El camino que se ve es el"
        " botón lleno bajo la tabla: un enlace aparte en la cabeza pasaba inadvertido, y no vuelve"
    )
    # La tabla mide lo que sus libros, sin tramos vacíos, y la ficha ocupa el resto.
    assert css.rule((), ".estante")["grid-template-columns"] == "auto minmax(0, 1fr)"
    tabla = css.rule((), ".estante-tabla")
    assert (tabla["width"], tabla["max-width"]) == ("fit-content", "100%")


def test_sin_guion_el_lomo_lleva_a_la_ficha_y_la_tapa_no_repite_el_enlace(client):
    pub = make_publication(slug="cuadernos", title="Cuadernos del ruido", year=2024)
    pub.cover = make_image("tapa", alt="Tapa de Cuadernos del ruido")
    pub.save()
    make_publication(slug="otra", title="Otra", position=1)
    _, estante = _estante(client)
    ficha = reverse("showcase:publication_detail", args=["cuadernos"])
    lomo = estante.select(".ejemplar")[0].select_one("a.ejemplar-lomo")
    assert lomo["href"] == ficha
    assert lomo.get_text(" ", strip=True) == "Cuadernos del ruido 2024"
    tapa = estante.select_one(".es-frente a.ejemplar-frente")
    assert tapa["href"] == ficha and tapa["tabindex"] == "-1" and tapa["aria-hidden"] == "true"
    assert tapa.select_one("img")["alt"] == ""


def test_la_ficha_dice_tipo_anio_editorial_y_sinopsis(client):
    make_publication(
        slug="cuadernos",
        title="Cuadernos del ruido",
        kind="libro",
        year=2024,
        publisher=Publisher.objects.create(name="Overol"),
        synopsis="Primer libro individual de Fernanda Soto.",
    )
    _, estante = _estante(client)
    ficha = estante.select_one(".estante-ficha")
    assert ficha.select_one(".estante-dato").get_text() == "Libro · 2024 · Overol"
    assert ficha.select_one(".estante-titulo")["tabindex"] == "-1"
    assert ficha.select_one(".estante-sinopsis").get_text() == (
        "Primer libro individual de Fernanda Soto."
    )
    boton = ficha.select_one("a.btn")
    assert boton.get_text(strip=True) == "Ver la publicación→"
    assert boton["href"] == reverse("showcase:publication_detail", args=["cuadernos"])


def test_el_lomo_depende_del_tipo(client):
    make_publication(slug="a", kind="libro", position=0)
    make_publication(slug="b", kind="plaquette", position=1)
    make_publication(slug="c", kind="fanzine", position=2)
    _, estante = _estante(client)
    clases = [e["class"] for e in estante.select(".ejemplar")]
    assert ["ejemplar--libro" in clases[0], "ejemplar--plaquette" in clases[1]] == [True, True]
    assert "ejemplar--fanzine" in clases[2]
    for tipo, ancho, alto in (
        ("libro", "50px", "300px"),
        ("plaquette", "28px", "246px"),
        ("fanzine", "36px", "268px"),
    ):
        lomo = css.rule((), f".ejemplar--{tipo} .ejemplar-lomo")
        assert (lomo["width"], lomo["height"]) == (ancho, alto), tipo
    assert css.rule((), ".ejemplar-lomo")["writing-mode"] == "vertical-rl"
    assert css.rule((), ".es-frente .ejemplar-lomo")["display"] == "none"


def _tapa(nombre, borde, centro):
    """Una tapa con un borde de un color y el centro de otro, como las provisionales. En PNG:
    un JPEG corre el color en una unidad y la comparación tiene que ser exacta."""
    imagen = Image.new("RGB", (100, 140), borde)
    imagen.paste(Image.new("RGB", (60, 90), centro), (20, 25))
    buffer = BytesIO()
    imagen.save(buffer, format="PNG")
    tapa = MediaAsset(alt_text=nombre)
    # Subida y procesada: el servicio de imágenes mide el color al confirmar.
    with TestCase.captureOnCommitCallbacks(execute=True):
        tapa.file.save(f"{nombre}.png", ContentFile(buffer.getvalue()))
    tapa.refresh_from_db()
    return tapa


def test_el_lomo_y_el_canto_toman_el_color_de_su_tapa(client):
    """El lomo lleva el color del borde de su tapa, para que lomo y tapa se lean como el mismo
    libro, y el canto (el grueso que asoma junto a la tapa de frente), uno más oscuro; los dos
    como rectángulos de SVG, porque la CSP no admite estilos en línea. Sobre un lomo oscuro, el
    texto va claro."""
    make_publication(slug="rosa", position=0, cover=_tapa("rosa", (246, 214, 230), (20, 30, 200)))
    make_publication(slug="azul", position=1, cover=_tapa("azul", (31, 115, 199), (250, 250, 250)))
    make_publication(slug="sin-tapa", position=2)
    _, estante = _estante(client)
    rosa, azul, sin_tapa = estante.select(".ejemplar")
    assert rosa.select_one(".ejemplar-lomo-fondo rect")["fill"] == "#f6d6e6"
    assert rosa.select_one(".ejemplar-canto rect")["fill"] == "#caafbd"
    assert "ejemplar--oscuro" not in rosa["class"] and "ejemplar--oscuro" in azul["class"]
    assert azul.select_one(".ejemplar-lomo-fondo rect")["fill"] == "#1f73c7"
    assert sin_tapa.select_one("svg") is None
    for svg in estante.select(".ejemplar svg"):
        assert svg["aria-hidden"] == "true" and svg["focusable"] == "false"
    fondo = css.rule((), ".ejemplar-lomo-fondo")
    assert (fondo["position"], fondo["inset"]) == ("absolute", "0")
    assert css.resolve(fondo["z-index"]) == "-1"


def test_the_spine_text_is_in_the_ink_or_the_white_of_the_sheet():
    """El lomo elige entre la tinta y el blanco el que más contraste da con su color: son los
    colores con que la hoja pinta su texto, `--ink` y, sobre un lomo oscuro, `--surface`."""
    assert css.rule((), ".ejemplar-lomo")["color"] == "var(--ink)"
    assert css.rule((), ".ejemplar--oscuro .ejemplar-lomo")["color"] == "var(--surface)"
    tokens = css.tokens()
    assert (INK, SURFACE) == (tokens["--ink"].lower(), tokens["--surface"].lower())


def test_con_una_sola_no_hay_guion(client):
    book = make_publication(slug="unica")
    sopa, estante = _estante(client)
    assert _titulos(estante) == [book.title]  # control: el estante está, con su libro
    assert sopa.select_one('script[src*="js/estante.js"]') is None
    make_publication(slug="segunda", position=1)
    sopa, _ = _estante(client)
    assert sopa.select_one('script[src*="js/estante.js"]').has_attr("defer")


def test_el_guion_saca_al_frente_sin_moverse_solo():
    """Nada avanza solo, ni escribe estilos en línea (la CSP no los admite), ni toca la dirección
    de la página, y si se anima lo dice common.js, que responde que no a quien pidió menos
    movimiento. Que el lomo pase a ser un botón que saca su libro al frente, con el foco en el
    título de la ficha nueva, lo ve la prueba de humo, en el navegador."""
    assert "canAnimate" in taken_from_common(ESTANTE_JS)  # control: se lee el guion del estante
    for prohibido in (
        "setInterval",
        "setTimeout",
        ".style",
        "cssText",
        "location.hash",
        "history.",
    ):
        assert prohibido not in ESTANTE_JS


def test_la_tabla_tiene_aire_al_final_ni_medio_vacia_ni_saturada():
    """La tabla mide lo que sus libros más un tramo libre, proporcional a la pantalla."""
    assert css.rule((), ".estante-tabla")["padding"] == "0 clamp(40px, 6vw, 120px) 0 14px"


def test_el_cambio_de_libro_es_suave():
    """Las fichas, apiladas en la misma celda, se funden una en otra. Que cada libro se deslice
    desde donde estaba, que el elegido gire desde el lomo, que un cambio a medias se corte antes
    del siguiente y que con «reducir movimiento» todo cambie al instante lo ve la prueba de humo,
    en el navegador."""
    assert css.rule((), ".estante-fichas")["display"] == "grid"
    assert css.rule((), ".estante-ficha")["grid-area"] == "1 / 1"


def test_el_cambio_de_libro_va_sin_prisa():
    """Los libros se mueven con la curva de la tirada: una curva que hiciera casi todo el
    recorrido en los primeros 90 ms se vería demasiado rápida. Los dos guiones la toman de
    common.js, que la lee de la hoja, donde está una sola vez. Que los libros la usen, y en casi
    un segundo, lo ve la prueba de humo."""
    registros_js = (BACKEND / "static" / "js" / "registros.js").read_text()
    for guion in (ESTANTE_JS, registros_js):
        assert "CURVA" in taken_from_common(guion)
        assert not re.search(r"\b(?:const|let|var)\s+CURVA\b", guion), "una curva propia"
    assert shared_by_common()[1]["CURVA"] == "--ease-tirada"
    assert css.tokens()["--ease-tirada"] == "cubic-bezier(.45, .05, .25, 1)"


def test_en_pantallas_anchas_los_libros_crecen():
    """Desde 1400 px los libros crecen (y la tapa pide una copia del tamaño que se ve): sin
    eso, a 1900 px el estante y su ficha dejarían unos 360 px vacíos a la derecha."""
    assert ESTANTE_WIDE == 1400
    ancho = (f"@media {from_cut(ESTANTE_WIDE)}",)
    frente = css.rule(ancho, ".ejemplar-frente")["width"]
    assert frente == "270px"
    libro = css.rule(ancho, ".ejemplar--libro .ejemplar-lomo")
    assert (libro["width"], libro["height"]) == ("64px", "400px")
    # La tapa de frente pide la copia del ancho que le da la hoja en ese mismo corte.
    assert f"{from_cut(ESTANTE_WIDE)} {frente}" in sizes("tapa-estante")


def test_the_cover_asks_for_the_width_the_sheet_gives_it_at_every_cut():
    """En cada tramo de su `sizes`, la tapa de frente pide el ancho que le da la hoja en ese
    corte, y fuera de ellos, el de su regla base: la copia de la tapa es la que se ve."""
    tramos, resto = SIZES["tapa-estante"]
    assert tramos, "la tapa no cambia de ancho con la ventana"
    for media, ancho in tramos:
        assert css.rule((f"@media {media}",), ".ejemplar-frente")["width"] == ancho, media
    assert css.rule((), ".ejemplar-frente")["width"] == resto
