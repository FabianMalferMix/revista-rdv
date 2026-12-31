"""Etiquetas para renderizar imágenes responsivas (srcset + width/height + lazy)."""

from dataclasses import dataclass
from functools import lru_cache

from django import template

from apps.site.portada import A_LA_VISTA, A_LA_VISTA_TELEFONO
from config.breakpoints import (
    CARRIL_WIDE,
    ESTANTE_WIDE,
    FILAS_WIDE,
    LECTURA_SALA,
    MEASURE,
    OBRA_WIDE,
    PHONE,
    TIRADA_WIDE,
    WIDE,
    WIDE_FROM_CARRIL,
    below,
    from_cut,
    lane,
    lane_px,
)

register = template.Library()

LANE = lane()
LANE_FROM_CARRIL = lane(WIDE_FROM_CARRIL)
# El carril de lectura, donde van la ficha de un registro y la de una editorial.
CONTENT_LANE = lane(MEASURE)


def _column(count, gap, width=LANE):
    """Una de `count` columnas iguales de `width`, con `gap` px entre cada dos."""
    return f"calc(({width} - {(count - 1) * gap}px) / {count})"


# El hueco entre las columnas de la plana de textos, y entre la imagen de la tarjeta que la abre
# y su texto (`var(--s4)` en la hoja).
PLANA_GAP = 40


# Las columnas del índice de textos (`.tarjetas`, en la hoja) desde TIRADA_WIDE: las más que lleva
# una fila. Las imágenes de las tarjetas de su primera fila, a la vista al abrir la página, se
# cargan de inmediato, sin esperar a acercarse: `in_first_row` (apps/content/templatetags/
# tarjetas.py) las cuenta con este número.
INDEX_CARD_COLUMNS = 3


def _opening(width):
    """La imagen de la tarjeta que abre la plana (`.tarjeta--abre`), al lado de su texto: siete
    doceavos de `width`, tras el hueco entre la imagen y el texto."""
    return f"calc(({width} - {PLANA_GAP}px) * 7 / 12)"


def _scaled(measure, factor):
    """Lo que mide una imagen que ocupa `factor` del ancho de otra, medida por `measure` (los
    tramos y el resto de una entrada de SIZES), a cada ancho de ventana."""
    tramos, resto = measure
    return [(media, f"calc({length} * {factor})") for media, length in tramos], (
        f"calc({resto} * {factor})"
    )


def _reading(width):
    """El texto de la sala de lectura (`.lectura-sala`): siete onceavos de `width`, tras el
    hueco entre el ancla y el texto."""
    return f"calc(({width} - clamp(32px, 5vw, 96px)) * 7 / 11)"


# Lo que mide pintada cada imagen cuyo ancho cambia con la ventana en un corte de la hoja, por
# su nombre: los tramos que empiezan o terminan en un corte (`config/breakpoints.py`), en orden,
# y lo que mide en los demás anchos. Casi todas miden una parte del carril ancho (`lane()`), que
# crece con la ventana hasta su tope y desde CARRIL_WIDE tiene otro. Un ancho fijo (`96px`) se
# escribe en la plantilla: no depende de ningún corte. Las imágenes de una rejilla o de una lista
# de filas, cuyo ancho no cambia en un corte de la hoja, están en GRIDS.
SIZES = {
    # La ficha de un evento (`.ficha-cabecera--afiche`): hasta 420 px, al lado de una columna de
    # 360 px como poco; en el teléfono, la de `.ficha-medio`, de 260 px.
    "afiche-ficha": (
        [(below(PHONE), f"min(260px, {LANE})")],
        f"min(420px, {LANE} - clamp(24px, 5vw, 80px) - 360px)",
    ),
    # La hoja de contactos de la tirada (`.tirada-contacto`).
    "contacto-tirada": ([(below(PHONE), "64px")], "96px"),
    # La imagen de un texto: a todo el carril, y al lado del ancla desde LECTURA_SALA.
    "cubierta-texto": (
        [(below(LECTURA_SALA), LANE), (from_cut(CARRIL_WIDE), _reading(LANE_FROM_CARRIL))],
        _reading(LANE),
    ),
    # La ficha de una persona o de una publicación (`.ficha-cabecera`): su columna de 320 px; en
    # el teléfono, `.ficha-medio`, de 260 px.
    "ficha-medio": ([(below(PHONE), f"min(260px, {LANE})")], "320px"),
    # La placa de un pliego de la tirada (`--pliego` en componentes.css): el pliego menos su
    # margen de 176 px, sus 24 px de borde a cada lado y los 24 entre la placa y el margen. En el
    # teléfono va a sangre del pliego.
    "placa-pliego": (
        [
            (below(PHONE), f"calc({LANE} - 70px)"),
            (below(TIRADA_WIDE), "min(312px, 62vw - 248px)"),
        ],
        f"min(312px, ({LANE} - 320px) * 0.64 - 248px)",
    ),
    # El afiche de un registro de audio (`.player-audio > .riso-duo`): el 30 % del carril de
    # lectura, entre 120 y 240 px.
    "poster-audio": ([], f"clamp(120px, {CONTENT_LANE} * 0.3, 240px)"),
    # El cartel del reproductor, en la ficha de un registro: llena el carril de lectura.
    "poster-reproductor": ([], CONTENT_LANE),
    # «Las voces» de la portada (`.integrantes-fila`): A_LA_VISTA retratos con 12 px entre ellos,
    # al lado de los 216 px del texto y 40 px de hueco; en el teléfono, A_LA_VISTA_TELEFONO a
    # todo el carril, con 10.
    "retrato-portada": (
        [
            (below(PHONE), _column(A_LA_VISTA_TELEFONO, 10)),
            (from_cut(CARRIL_WIDE), _column(A_LA_VISTA, 12, f"({LANE_FROM_CARRIL} - 256px)")),
        ],
        _column(A_LA_VISTA, 12, f"({LANE} - 256px)"),
    ),
    # Las cubiertas de la ficha de una persona: la de una publicación abierta (`--cubierta` en
    # `.pub-abierta`), con índice, sin él y de un libro anterior, y las demás (`.pubs-chicas`), en
    # columnas con 24 px entre ellas. La ficha de quien colabora va en el carril de lectura
    # (`-lectura`), donde ni crecen ni caben más por fila.
    "tapa-abierta": ([(below(PHONE), "104px"), (below(TIRADA_WIDE), "260px")], "320px"),
    "tapa-abierta-lectura": ([(below(PHONE), "104px")], "260px"),
    "tapa-anterior": ([(below(PHONE), "76px")], "120px"),
    "tapa-chica": (
        [
            (below(PHONE), "144px"),
            (below(OBRA_WIDE), _column(4, 24)),
            (below(TIRADA_WIDE), _column(5, 24)),
            (from_cut(CARRIL_WIDE), _column(6, 24, LANE_FROM_CARRIL)),
        ],
        _column(6, 24),
    ),
    "tapa-chica-lectura": ([(below(PHONE), "144px")], _column(4, 24, CONTENT_LANE)),
    "tapa-estante": ([(below(PHONE), "160px"), (from_cut(ESTANTE_WIDE), "270px")], "200px"),
    "tapa-sin-indice": ([(below(PHONE), "104px"), (below(TIRADA_WIDE), "200px")], "260px"),
    "tapa-sin-indice-lectura": ([(below(PHONE), "104px")], "200px"),
    # La imagen de la tarjeta de un texto (`.tarjeta-imagen`, 3:2), en la plana de la portada: la
    # que abre, a lo ancho y, desde OBRA_WIDE, al lado de su texto; las demás, de a dos desde
    # PHONE.
    "tarjeta-abre": (
        [(below(OBRA_WIDE), LANE), (from_cut(CARRIL_WIDE), _opening(LANE_FROM_CARRIL))],
        _opening(LANE),
    ),
    "tarjeta-plana": (
        [
            (below(PHONE), LANE),
            (from_cut(CARRIL_WIDE), _column(2, PLANA_GAP, LANE_FROM_CARRIL)),
        ],
        _column(2, PLANA_GAP),
    ),
    # Las tarjetas del índice de textos (`.tarjetas`): de a dos desde PHONE y de a
    # INDEX_CARD_COLUMNS desde TIRADA_WIDE, con el hueco de la plana.
    "tarjeta-indice": (
        [
            (below(PHONE), LANE),
            (below(TIRADA_WIDE), _column(2, PLANA_GAP)),
            (from_cut(CARRIL_WIDE), _column(INDEX_CARD_COLUMNS, PLANA_GAP, LANE_FROM_CARRIL)),
        ],
        _column(INDEX_CARD_COLUMNS, PLANA_GAP),
    ),
}

# La tapa de la obra reseñada en la tarjeta de un texto sin imagen (`.tarjeta-imagen--tapa img`):
# TAPA_EN_TARJETA del ancho de la tarjeta, en cada lista donde va. Su nombre es el de la imagen de
# la tarjeta con «tapa-» delante.
TAPA_EN_TARJETA = 0.39
SIZES |= {
    f"tapa-{slot}": _scaled(SIZES[slot], TAPA_EN_TARJETA)
    for slot in ("tarjeta-abre", "tarjeta-plana", "tarjeta-indice")
}


@dataclass(frozen=True)
class Grid:
    """Una rejilla de la hoja: tantas columnas de `track` px o más como caben
    (`repeat(auto-fill, minmax(track, 1fr))`), con `gap` px entre cada dos. Con `fits`
    (`auto-fit`), las columnas vacías se pliegan y las piezas se reparten la fila. `few` son las
    reglas `:has()` de una lista corta, de la más corta a la más larga: con `most` piezas o menos,
    la rejilla tiene `columns` columnas."""

    track: int
    gap: int
    fits: bool = False
    few: tuple = ()

    def count(self, width, pieces):
        """Las columnas de la rejilla en un carril de `width` px, con `pieces` piezas."""
        for most, columns in self.few:
            if pieces <= most:
                return columns
        count = max(1, int((width + self.gap) // (self.track + self.gap)))
        return max(1, min(count, pieces)) if self.fits else count


@dataclass(frozen=True)
class InGrid:
    """Una imagen que llena cada pieza de una rejilla. `grids` dice qué rejilla rige desde cada
    ancho de ventana, en orden; `cap` es el tope de la pieza (`max-width`), y `part`, lo que mide
    la imagen dentro de ella (`{}` es la pieza). La rejilla llena el carril ancho o, con
    `reading`, el de lectura."""

    grids: tuple
    cap: int = 0
    part: str = "{}"
    reading: bool = False

    @property
    def counts(self):
        """Si lo que mide depende de cuántas piezas hay: con `auto-fit` o con `:has()`."""
        return any(grid.fits or grid.few for _, grid in self.grids)

    def length(self, viewport, pieces):
        if self.reading:
            width, lane_length = lane_px(viewport, MEASURE), CONTENT_LANE
        elif viewport >= CARRIL_WIDE:
            width, lane_length = lane_px(viewport, WIDE_FROM_CARRIL), LANE_FROM_CARRIL
        else:
            width, lane_length = lane_px(viewport, WIDE), LANE
        grid = [grid for since, grid in self.grids if viewport >= since][-1]
        count = grid.count(width, pieces)
        piece = lane_length if count == 1 else _column(count, grid.gap, lane_length)
        if self.cap:
            piece = f"min({self.cap}px, {piece})"
        return self.part.format(piece)


@dataclass(frozen=True)
class InRow:
    """La miniatura de una fila (`.fila-miniatura`): 72 px donde su lista mide FILAS_WIDE o más
    (`@container filas`), y 56 donde no. La lista llena su carril, el ancho o el de lectura, que
    pasan los dos de FILAS_WIDE en la misma ventana."""

    counts = False

    def length(self, viewport, pieces):
        return "56px" if lane_px(viewport) < FILAS_WIDE else "72px"


# Un álbum de la galería (`.album-grid`): columnas de 440 px o más, `auto-fit`.
ALBUM = ((0, Grid(440, 28, fits=True)),)
# Una publicación (`.pub-grid`): columnas de 150 px o más en el teléfono y de 240 desde PHONE.
# Desde OBRA_WIDE, con cuatro títulos o menos, cuatro columnas, y con tres o menos, tres: la
# lista va directa en `.lienzo`, en el índice del catálogo y en la ficha de una editorial.
CATALOG = (
    (0, Grid(150, 20)),
    (PHONE, Grid(240, 28)),
    (OBRA_WIDE, Grid(240, 28, few=((3, 3), (4, 4)))),
)

# Lo que mide pintada cada imagen de una rejilla o de una lista de filas, por su nombre. Las
# columnas de una rejilla no cambian en un corte de la hoja, sino donde caben una más
# (`auto-fill`), y donde la rejilla depende de cuántas piezas hay (`auto-fit`, `:has()`) la
# plantilla las cuenta: `{% sizes "galeria-sola" events|length %}`. La etiqueta mide la imagen
# a cada ancho de ventana y junta en un tramo los anchos en que mide lo mismo.
GRIDS = {
    # Una fecha de la agenda (`.event-afiche`): un cuarto de su tarjeta y 128 px como mucho. Las
    # tarjetas son las columnas de `.event-list`, de 440 px o más, `auto-fit`.
    "afiche-agenda": InGrid(((0, Grid(440, 28, fits=True)),), part="min(128px, {} / 4)"),
    # Las fotos de la hoja de contactos de un álbum (`.hoja`: 2fr 1fr, con 6 px entre las dos
    # columnas): la primera, a doble tamaño; sola, ocupa la hoja entera. Un álbum mide 880 px
    # como mucho.
    "galeria-primera": InGrid(ALBUM, cap=880, part="calc(({} - 6px) * 2 / 3)"),
    "galeria-resto": InGrid(ALBUM, cap=880, part="calc(({} - 6px) / 3)"),
    "galeria-sola": InGrid(ALBUM, cap=880),
    # La miniatura de una fila.
    "miniatura-fila": InRow(),
    # Un registro en el índice (`.recording-list`, columnas de 380 px o más, `auto-fit`): 720 px
    # como mucho.
    "poster-indice": InGrid(((0, Grid(380, 28, fits=True)),), cap=720),
    # Una integrante en el índice (`.member-grid`): columnas de 150 px o más en el teléfono y de
    # 220 desde PHONE.
    "retrato-colectivo": InGrid(((0, Grid(150, 24)), (PHONE, Grid(220, 24)))),
    "tapa-catalogo": InGrid(CATALOG),
    "tapa-editorial": InGrid(CATALOG, reading=True),
}


@lru_cache(maxsize=256)
def _measured(slot, pieces):
    """El `sizes` de una imagen de GRIDS: lo que mide a cada ancho de ventana hasta CARRIL_WIDE,
    desde donde ningún carril crece, con los anchos seguidos que miden lo mismo en un tramo."""
    runs = []
    for viewport in range(1, CARRIL_WIDE + 1):
        length = GRIDS[slot].length(viewport, pieces)
        if runs and runs[-1][1] == length:
            runs[-1][0] = viewport
        else:
            runs.append([viewport, length])
    *tramos, (_, rest) = runs
    return ", ".join([*(f"{below(last + 1)} {length}" for last, length in tramos), rest])


@register.simple_tag
def sizes(slot, count=None):
    """El `sizes` de una imagen cuyo ancho cambia con la ventana, por su nombre en `SIZES` o en
    `GRIDS`: `{% sizes "tapa-estante" as sizes %}` y después `{% responsive_img … sizes=sizes %}`.
    Si depende de cuántas piezas tiene su lista, se cuentan: `{% sizes "tapa-catalogo"
    publications|length as sizes %}`. Un nombre que no está, o una lista sin contar, es un error
    de la plantilla, no una imagen sin `sizes`."""
    if slot in GRIDS:
        if GRIDS[slot].counts and count is None:
            raise ValueError(f"«{slot}» depende de cuántas piezas tiene su lista: cuéntalas")
        return _measured(slot, count or 0)
    if slot not in SIZES:
        raise ValueError(f"No hay sizes para «{slot}»: los nombres están en SIZES y en GRIDS")
    tramos, resto = SIZES[slot]
    return ", ".join([*(f"{media} {ancho}" for media, ancho in tramos), resto])


@register.inclusion_tag("partials/_responsive_img.html")
def responsive_img(asset, sizes="100vw", css_class="", lazy=True, alt=None, decorativa=False):
    """Renderiza un <img> con srcset (si hay derivados), width/height (anti-CLS) y
    decoding async. `lazy=False` para imágenes destacadas sobre el pliegue (LCP).

    `decorativa=True` emite `alt=""`: la imagen acompaña a un texto que ya la nombra y
    un lector de pantalla no debe leerla. No se consigue pasando `alt=""`: un `alt`
    vacío cae al texto alternativo del recurso, y de eso dependen las fotos cuyo pie
    está en blanco."""
    return {
        "url": asset.file.url,
        "srcset": asset.srcset(),
        "sizes": sizes,
        "width": asset.width,
        "height": asset.height,
        "alt": "" if decorativa else (alt or asset.alt_text),
        "css_class": css_class,
        "lazy": lazy,
    }
