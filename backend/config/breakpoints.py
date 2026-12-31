"""Los cortes de la hoja de estilos, con nombre: el ancho de ventana desde el que cambia la
maquetación de la hoja (las de `static/css/`, una por capa).

La hoja los escribe en sus `@media`, que no leen variables. Aquí viven para lo que no es la
hoja: los `sizes` de las imágenes (la etiqueta `{% sizes %}`), las fuentes de la obra de la
portada y los guiones, que los reciben de la plantilla en un atributo data-.

Con ellos van los carriles (`--wide` y `--measure`, entre dos `--gutter`, en tokens.css), de los
que sale lo que mide pintada casi cada imagen. `tests/static/test_shared_values.py` comprueba que la
hoja corta en cada corte y que sus carriles miden lo mismo que los de aquí.
"""

# Desde aquí, la pantalla ancha; por debajo, el teléfono.
PHONE = 720
# Desde aquí, la ficha de un texto o de un poema va a dos columnas: el ancla al lado del texto.
LECTURA_SALA = 840
# Desde aquí, la tarjeta que abre la obra de la portada va al lado de su imagen, las cuartillas
# (las de la portada y las del índice de poemas) van de a tres, y un catálogo corto (cuatro
# títulos o menos) llena su fila con columnas más anchas.
OBRA_WIDE = 900
# Desde aquí, la tirada de la portada pone su hoja de contactos al lado de los pliegos, y el índice
# de textos va de a tres.
TIRADA_WIDE = 1100
# Desde aquí, el estante de la portada pone sus libros más grandes, y el pie va en una sola fila.
ESTANTE_WIDE = 1400
# Desde aquí, el carril ancho pasa de WIDE a WIDE_FROM_CARRIL.
CARRIL_WIDE = 1600

CUTS = (PHONE, LECTURA_SALA, OBRA_WIDE, TIRADA_WIDE, ESTANTE_WIDE, CARRIL_WIDE)

# Un ancho de contenedor, no de ventana: desde aquí, una lista de filas (`@container filas`) pone
# cada fila en columnas y su miniatura más grande.
FILAS_WIDE = 700

# El carril ancho: `--wide` y `--gutter` en tokens.css.
WIDE = 1320
WIDE_FROM_CARRIL = 1440
GUTTER_MIN, GUTTER_VW, GUTTER_MAX = 20, 4, 64
GUTTER = f"clamp({GUTTER_MIN}px, {GUTTER_VW}vw, {GUTTER_MAX}px)"
# El carril de lectura: `--measure`.
MEASURE = 780


def below(cut):
    """La consulta de lo que queda por debajo de un corte: `(max-width: 719px)`."""
    return f"(max-width: {cut - 1}px)"


def from_cut(cut):
    """La consulta de lo que empieza en un corte: `(min-width: 1400px)`."""
    return f"(min-width: {cut}px)"


def lane(wide=WIDE):
    """El ancho de un carril como longitud de `sizes`: `wide`, o lo que deja la ventana entre los
    dos medianiles cuando no cabe. El ancho es `lane()` y, desde CARRIL_WIDE,
    `lane(WIDE_FROM_CARRIL)`; el de lectura, `lane(MEASURE)`."""
    return f"min({wide}px, 100vw - 2 * {GUTTER})"


def lane_px(viewport, wide=WIDE):
    """Lo que mide `lane(wide)` en una ventana de `viewport` px de ancho, en px."""
    gutter = min(max(GUTTER_MIN, viewport * GUTTER_VW / 100), GUTTER_MAX)
    return min(wide, viewport - 2 * gutter)
