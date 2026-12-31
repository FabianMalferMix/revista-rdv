"""Un dato, una fuente: lo que comparten la hoja de estilos, las plantillas y los guiones.

Los cortes de la hoja tienen nombre en `config/breakpoints.py`, y de ahí salen los `sizes` de
las imágenes (`{% sizes %}`) y el corte que reciben los guiones; las curvas que comparten la
hoja y los guiones están en la hoja, y los guiones las leen. Estas pruebas atan cada copia a
su fuente.
"""

import re

import pytest
from django.conf import settings

from apps.media.templatetags.images import (
    GRIDS,
    INDEX_CARD_COLUMNS,
    SIZES,
    TAPA_EN_TARJETA,
    Grid,
    sizes,
)
from config.breakpoints import (
    CARRIL_WIDE,
    CUTS,
    ESTANTE_WIDE,
    FILAS_WIDE,
    MEASURE,
    OBRA_WIDE,
    PHONE,
    WIDE,
    WIDE_FROM_CARRIL,
    below,
    from_cut,
    lane,
    lane_px,
)
from tests import css

BACKEND = settings.BASE_DIR
SCRIPTS = sorted((BACKEND / "static" / "js").glob("*.js"))
# Una consulta de ancho escrita a mano: «(max-width: 719px)», «(min-width:1400px)».
HAND_WRITTEN_CUT = re.compile(r"\((?:max|min)-width:\s*\d+px\)")
MIN_WIDTH = re.compile(r"@media \(min-width:(\d+)px\)")
# Las columnas de una rejilla: tantas como caben, `repeat(auto-fill, minmax(150px, 1fr))` o, con
# el tope del carril, `repeat(auto-fit, minmax(min(100%, 440px), 1fr))`; o unas fijas,
# `repeat(4, minmax(0, 1fr))`.
TRACKS = re.compile(r"repeat\((auto-fill|auto-fit), minmax\((?:min\(100%, )?(\d+)px\)?, 1fr\)\)")
FIXED = re.compile(r"repeat\((\d+), minmax\(0, 1fr\)\)")
# La regla de una lista corta: `.pub-grid:not(:has(> :nth-child(5)))` es la de cuatro o menos.
SHORT = re.compile(r"(?:\.lienzo > )?(\.[\w-]+):not\(:has\(> :nth-child\((\d+)\)\)\)")
# La rejilla de la hoja que reparte las piezas de cada imagen de GRIDS, y la pieza que llena.
GRID_OF = {
    "afiche-agenda": (".event-list", ".event-card"),
    "galeria-primera": (".album-grid", ".album-card"),
    "galeria-resto": (".album-grid", ".album-card"),
    "galeria-sola": (".album-grid", ".album-card"),
    "poster-indice": (".recording-list", ".recording-card"),
    "retrato-colectivo": (".member-grid", ".member-card"),
    "tapa-catalogo": (".pub-grid", ".pub-card"),
    "tapa-editorial": (".pub-grid", ".pub-card"),
}


def _media_queries():
    """Cada consulta @media de la hoja, normalizada, con las que van dentro de otra."""
    contexts = {r.context for r in css.rules()} | {a.context for a in css.at_rules()}
    return {at_rule for context in contexts for at_rule in context if at_rule.startswith("@media")}


@pytest.mark.parametrize("cut", CUTS)
def test_every_named_cut_is_where_the_stylesheet_changes(cut):
    """La hoja cambia en el corte: por debajo con `max-width` de un píxel menos, desde él con
    `min-width`, y ninguna consulta lo cruza por un píxel (719 frente a 720)."""
    queries = " ".join(_media_queries())
    assert f"(max-width:{cut - 1}px)" in queries or f"(min-width:{cut}px)" in queries, (
        f"la hoja no corta en {cut} px: {sorted(_media_queries())}"
    )
    assert f"(max-width:{cut}px)" not in queries and f"(min-width:{cut - 1}px)" not in queries


def test_no_template_module_or_script_writes_a_cut_by_hand():
    """Los cortes se escriben con su nombre: los `sizes`, con `{% sizes %}`; los guiones los
    reciben de la plantilla. Fuera de `config/breakpoints.py`, ninguna plantilla, ningún módulo
    de las apps y ningún guion escribe una consulta de ancho."""
    sources = [
        *(BACKEND / "templates").rglob("*.html"),
        *(BACKEND / "apps").rglob("*.py"),
        *SCRIPTS,
    ]
    assert len(sources) > 100 and SCRIPTS, "no se encontraron las fuentes"
    by_hand = [
        f"{path.relative_to(BACKEND)}: {match.group()}"
        for path in sources
        for match in HAND_WRITTEN_CUT.finditer(path.read_text(encoding="utf-8"))
    ]
    assert not by_hand, by_hand
    # Control: la etiqueta sí escribe el corte, con su nombre.
    assert sizes("placa-pliego").startswith(f"{below(PHONE)} ")
    assert HAND_WRITTEN_CUT.search(sizes("placa-pliego"))


def test_every_sizes_slot_cuts_at_a_named_cut():
    """Los tramos de cada `sizes` empiezan o terminan en un corte con nombre; sin corte, el
    ancho que crece hasta un tope se dice con `min()`."""
    named = {below(c) for c in CUTS} | {from_cut(c) for c in CUTS}
    loose = {
        slot: media
        for slot, (tramos, resto) in SIZES.items()
        for media in [m for m, _ in tramos] + HAND_WRITTEN_CUT.findall(resto)
        if media not in named
    }
    assert not loose, loose
    # Control: hay tramos que mirar, y la etiqueta los une en el orden del registro.
    assert sum(len(tramos) for tramos, _ in SIZES.values()) > len(SIZES) // 2
    assert sizes("tapa-estante").split(", ")[:2] == [
        f"{below(PHONE)} 160px",
        f"{from_cut(ESTANTE_WIDE)} 270px",
    ]


@pytest.mark.parametrize(
    "viewport,wide,content",
    [
        (390, 350, 350),
        (951, 874.92, 780),
        (1280, 1177.6, 780),
        (1500, 1320, 780),
        (1700, 1440, 780),
    ],
)
def test_the_lanes_of_the_sizes_are_the_lanes_of_the_sheet(viewport, wide, content):
    """Casi cada imagen mide una parte de un carril: el ancho (`--wide`, y el de los monitores
    grandes desde CARRIL_WIDE) o el de lectura (`--measure`), o lo que deja la ventana entre los
    dos `--gutter` cuando no cabe. `sizes` no puede leer la hoja y lo repite (`lane()`): a cada
    ancho mide lo mismo que el carril de la hoja, el de `.band-in` y el de `--carriles`."""
    large = viewport >= CARRIL_WIDE
    context = (f"@media {from_cut(CARRIL_WIDE)}",) if large else ()
    reading = re.search(r"\[content-start\]\s*(.+?)\s*\[content-end\]", css.tokens()["--carriles"])
    lanes = {
        "ancho": (
            css.rule((), ".band-in")["width"],
            lane(WIDE_FROM_CARRIL) if large else lane(),
            wide,
        ),
        "lectura": (reading.group(1), lane(MEASURE), content),
    }
    for name, (sheet, copy, measured) in lanes.items():
        # Primero el `--wide` de ese tramo; después, lo que la hoja declara para todos los anchos.
        # Los dos carriles van de borde a borde de la ventana: su 100 % es el de ella.
        resolved = css.resolve(css.resolve(sheet, context)).replace("100%", "100vw")
        assert css.length_at(copy, viewport) == pytest.approx(css.length_at(resolved, viewport)), (
            name
        )
        # Control: lo que mide el carril en Chrome a ese ancho.
        assert css.length_at(resolved, viewport) == pytest.approx(measured), name
    # Con lo mismo en px cuenta la etiqueta las columnas de cada rejilla.
    assert lane_px(viewport, WIDE_FROM_CARRIL if large else WIDE) == pytest.approx(wide)
    assert lane_px(viewport, MEASURE) == pytest.approx(content)


def test_an_unknown_sizes_name_is_an_error():
    with pytest.raises(ValueError, match="tapa-de-nada"):
        sizes("tapa-de-nada")


def test_an_image_whose_grid_depends_on_its_pieces_needs_them_counted():
    """Con `auto-fit` o con una regla de lista corta, las columnas dependen de cuántas piezas
    hay: sin contarlas, la imagen pediría lo de una lista larga, y es un error de la plantilla."""
    with pytest.raises(ValueError, match="cuéntalas"):
        sizes("tapa-catalogo")
    # Control: contadas, sí; y una rejilla que no depende de eso no pide la cuenta.
    assert css.sizes_at(sizes("tapa-catalogo", 3), 1200) > css.sizes_at(
        sizes("tapa-catalogo", 9), 1200
    )
    assert sizes("retrato-colectivo") == sizes("retrato-colectivo", 12)


def _px(value):
    return float(css.resolve(value).removesuffix("px"))


def _column_gap(rule):
    """El hueco entre columnas que declara una regla, en px, o None."""
    if "column-gap" in rule:
        return _px(rule["column-gap"])
    if "gap" in rule:
        return _px(css.resolve(rule["gap"]).split()[-1])
    return None


def _sheet_grids(selector):
    """Las rejillas que la hoja da a `selector`, desde el ancho de ventana en que empieza cada
    una: lo que declara para todos los anchos, lo que cambia desde cada `@media (min-width)` y
    las reglas de una lista corta (`:not(:has(> :nth-child(5)))`)."""
    found = []
    for rule in css.rules():
        if not rule.context:
            since = 0
        elif len(rule.context) == 1 and (cut := MIN_WIDTH.fullmatch(rule.context[0])):
            since = int(cut.group(1))
        else:
            continue
        for chosen in rule.selectors:
            if chosen == selector:
                found.append((since, rule, None))
            elif (short := SHORT.fullmatch(chosen)) and short.group(1) == selector:
                found.append((since, rule, int(short.group(2)) - 1))
    grids, track, gap, few = [], None, None, ()
    for since in sorted({since for since, _, _ in found}):
        for _, rule, most in [entry for entry in found if entry[0] == since]:
            columns = rule.get("grid-template-columns")
            if most is not None:
                few = tuple(sorted({*few, (most, int(FIXED.fullmatch(columns).group(1)))}))
                continue
            if columns:
                track = TRACKS.fullmatch(columns)
            gap = _column_gap(rule) if _column_gap(rule) is not None else gap
        if track:
            grids.append(
                (since, Grid(int(track.group(2)), int(gap), track.group(1) == "auto-fit", few))
            )
    return grids


@pytest.mark.parametrize("slot", sorted(GRID_OF))
def test_the_grids_of_the_sizes_are_the_grids_of_the_sheet(slot):
    """Una imagen de una rejilla mide lo que su pieza: el carril repartido en tantas columnas como
    caben, con su hueco, y no más que el tope de la pieza. La etiqueta no puede leer la hoja y lo
    repite (GRIDS): en cada ancho desde el que la hoja cambia la rejilla, la misma columna mínima,
    el mismo hueco, `auto-fit` donde la hoja lo dice y las mismas reglas de una lista corta."""
    grid, piece = GRID_OF[slot]
    assert GRIDS[slot].grids == tuple(_sheet_grids(grid))
    cap = css.rule((), piece).get("max-width")
    assert GRIDS[slot].cap == (_px(cap) if cap else 0)


def test_every_image_of_a_grid_names_its_grid_in_the_sheet():
    rows = {slot for slot, measure in GRIDS.items() if not hasattr(measure, "grids")}
    assert set(GRID_OF) == set(GRIDS) - rows
    # Control: se leen las de la hoja, también las de una lista corta desde un corte.
    assert _sheet_grids(".pub-grid")[-1] == (OBRA_WIDE, Grid(240, 28, few=((3, 3), (4, 4))))
    assert {GRIDS[slot].cap for slot in GRID_OF} == {0, 720, 880}


def _of(length, whole):
    """Una longitud de la hoja con cada porcentaje tomado de `whole` px."""
    return re.sub(r"([\d.]+)%", lambda match: f"{whole * float(match.group(1)) / 100}px", length)


def _part(slot, piece):
    """Lo que mide la imagen de `slot` en una pieza de `piece` px."""
    return css.length_at(GRIDS[slot].part.format(f"{piece}px"), 0)


def test_each_image_takes_its_part_of_its_piece_as_the_sheet_says():
    """Dentro de su pieza, el afiche de una fecha mide lo que dice la hoja (un porcentaje de la
    tarjeta, con tope), y las fotos de un álbum se reparten su hoja de contactos: la primera, la
    primera columna; las demás, la segunda; una sola, la hoja entera."""
    afiche = css.rule((), ".event-afiche")["width"]
    hoja = css.rule((), ".hoja")
    fractions = [float(f.removesuffix("fr")) for f in hoja["grid-template-columns"].split()]
    gap = _px(hoja["gap"])
    assert css.rule((), ".hoja > :only-child")["grid-column"] == "1 / -1"
    for piece in (300, 446, 880):
        # El porcentaje de la hoja es de la tarjeta, que mide lo que su pieza.
        assert _part("afiche-agenda", piece) == pytest.approx(css.length_at(_of(afiche, piece), 0))
        first, rest = ((piece - gap) * fraction / sum(fractions) for fraction in fractions)
        assert _part("galeria-primera", piece) == pytest.approx(first)
        assert _part("galeria-resto", piece) == pytest.approx(rest)
        assert _part("galeria-sola", piece) == piece
    # Control: el tope del afiche llega en una tarjeta ancha, y no en una estrecha.
    assert _part("afiche-agenda", 880) < 880 / 4 and _part("afiche-agenda", 300) == 300 / 4


def test_the_thumbnail_of_a_row_grows_where_its_list_puts_the_row_in_columns():
    """La miniatura de una fila crece donde su lista mide FILAS_WIDE o más (`@container filas`),
    que pone la fila en columnas. La lista llena su carril, el ancho o el de lectura, y los dos
    pasan de FILAS_WIDE en la misma ventana: la etiqueta mira el ancho."""
    small = _px(css.rule((), ".fila-miniatura")["width"])
    large = _px(
        css.rule((f"@container filas (min-width:{FILAS_WIDE}px)",), ".fila-miniatura")["width"]
    )
    since = next(viewport for viewport in range(1, 3000) if lane_px(viewport) >= FILAS_WIDE)
    assert lane_px(since, MEASURE) >= FILAS_WIDE > lane_px(since - 1, MEASURE)
    assert css.sizes_at(sizes("miniatura-fila"), since - 1) == small
    assert css.sizes_at(sizes("miniatura-fila"), since) == large
    # Control: en ningún ancho mayor vuelve a ser pequeña.
    assert {css.sizes_at(sizes("miniatura-fila"), v) for v in range(since, 3000, 7)} == {large}


def _sheet_at(selector, viewport):
    """Lo que la hoja declara para `selector` en una ventana de ese ancho: la regla de todos los
    anchos y, encima, las de cada `@media (min-width)` que ya rige, en el orden de la hoja."""
    found = []
    for rule in css.rules():
        if selector not in rule.selectors:
            continue
        if not rule.context:
            since = 0
        elif len(rule.context) == 1 and (cut := MIN_WIDTH.fullmatch(rule.context[0])):
            since = int(cut.group(1))
        else:
            continue
        if viewport >= since:
            found.append(rule)
    declared = {}
    for rule in sorted(found, key=lambda rule: rule.position):
        for declaration in rule.declarations:
            if declaration.name == "gap":
                declared["column-gap"] = css.resolve(declaration.value).split()[-1]
            declared[declaration.name] = declaration.value
    return declared


def _lane_at(viewport):
    return lane_px(viewport, WIDE_FROM_CARRIL if viewport >= CARRIL_WIDE else WIDE)


def test_the_cards_of_the_plana_ask_for_their_column():
    """La imagen de una tarjeta de la plana de textos mide su columna: el carril en el teléfono
    y, desde que la plana va de a dos, la mitad tras el hueco. `sizes` no puede leer la hoja y
    lo repite (`tarjeta-plana`): en cada ancho de ventana pide lo que mide la columna de la hoja
    en el carril de la obra."""
    counts = set()
    for viewport in range(320, 3000):
        plana = _sheet_at(".plana", viewport)
        columns = plana["grid-template-columns"]
        count = int(FIXED.fullmatch(columns).group(1)) if FIXED.fullmatch(columns) else 1
        column = (_lane_at(viewport) - (count - 1) * _px(plana["column-gap"])) / count
        assert css.sizes_at(sizes("tarjeta-plana"), viewport) == pytest.approx(column), viewport
        counts.add(count)
    # Control: se miran la plana de una columna y la de dos.
    assert counts == {1, 2}


def test_the_cards_of_the_text_index_ask_for_their_column():
    """La imagen de una tarjeta del índice de textos mide su columna: el carril en el teléfono y,
    desde que el índice va de a dos o de a tres, su parte tras los huecos. `sizes` no puede leer
    la hoja y lo repite (`tarjeta-indice`): en cada ancho de ventana pide lo que mide la columna
    de la hoja. La vista cuenta las tarjetas de la primera fila con las columnas del índice más
    ancho (`INDEX_CARD_COLUMNS`), y son las de la hoja."""
    counts = set()
    for viewport in range(320, 3000):
        tarjetas = _sheet_at(".tarjetas", viewport)
        columns = tarjetas["grid-template-columns"]
        count = int(FIXED.fullmatch(columns).group(1)) if FIXED.fullmatch(columns) else 1
        column = (_lane_at(viewport) - (count - 1) * _px(tarjetas["column-gap"])) / count
        assert css.sizes_at(sizes("tarjeta-indice"), viewport) == pytest.approx(column), viewport
        counts.add(count)
    # Control: se miran el índice de una columna, el de dos y el de tres.
    assert counts == {1, 2, INDEX_CARD_COLUMNS}


def test_the_card_that_opens_the_plana_asks_for_its_part_of_the_lane():
    """La tarjeta que abre la plana va a lo ancho: su imagen mide el carril y, desde que va al
    lado de su texto, su columna de la rejilla de la tarjeta, tras el hueco (`tarjeta-abre`)."""
    beside = set()
    for viewport in range(320, 3000):
        card = _sheet_at(".tarjeta--abre", viewport)
        lane_width = _lane_at(viewport)
        if card.get("display") == "grid":
            image = _sheet_at(".tarjeta--abre > .tarjeta-imagen", viewport)
            first = int(image["grid-column"]) - 1
            fractions = [
                float(f)
                for f in re.findall(r"minmax\(0, ([\d.]+)fr\)", card["grid-template-columns"])
            ]
            width = (lane_width - _px(card["column-gap"])) * fractions[first] / sum(fractions)
            beside.add(viewport)
        else:
            width = lane_width
        assert css.sizes_at(sizes("tarjeta-abre"), viewport) == pytest.approx(width), viewport
    # Control: va al lado de su texto desde OBRA_WIDE, y no antes.
    assert min(beside) == OBRA_WIDE


def test_the_cover_in_a_card_asks_for_its_part_of_the_card():
    """Sin imagen, la tarjeta lleva la tapa de la obra que reseña, que mide una parte de la
    tarjeta (`width` en porcentaje, en la hoja). `TAPA_EN_TARJETA` la repite, y cada
    `tapa-<imagen>` pide esa parte de lo que pide la imagen de su tarjeta."""
    width = css.rule((), ".tarjeta-imagen--tapa img")["width"]
    assert float(width.removesuffix("%")) / 100 == pytest.approx(TAPA_EN_TARJETA)
    cards = {slot for slot in SIZES if slot.startswith("tarjeta-")}
    assert {slot for slot in SIZES if slot.startswith("tapa-tarjeta-")} == {
        f"tapa-{slot}" for slot in cards
    }
    for slot in cards:
        for viewport in (390, 720, 951, 1366, CARRIL_WIDE, 2560):
            assert css.sizes_at(sizes(f"tapa-{slot}"), viewport) == pytest.approx(
                TAPA_EN_TARJETA * css.sizes_at(sizes(slot), viewport)
            ), (slot, viewport)


def test_the_years_of_the_trajectory_go_beside_their_rows_where_the_rows_fit_in_columns():
    """Desde su corte, la trayectoria pone cada año al lado de sus filas, que ocupan lo que le
    queda del carril tras el año y el hueco. El corte es la primera ventana en que eso llega a
    FILAS_WIDE: un píxel antes, las filas se apilarían como en un teléfono teniendo sitio, y
    desde ahí la miniatura de cada fila es la grande, como en cualquier lista que llena su
    carril (`miniatura-fila`)."""
    (context,) = {
        rule.context
        for rule in css.rules()
        if rule.selectors == (".timeline-year",) and "grid-template-columns" in rule
    }
    since = int(MIN_WIDTH.fullmatch(context[0]).group(1))
    year = css.rule(context, ".timeline-year")
    fractions = [
        float(f) for f in re.findall(r"minmax\(0, ([\d.]+)fr\)", year["grid-template-columns"])
    ]
    gap = _column_gap(year)

    def rows(viewport):
        return (lane_px(viewport) - gap) * fractions[-1] / sum(fractions)

    assert rows(since) >= FILAS_WIDE > rows(since - 1)
    # Antes del corte, las filas llenan el carril, que ya mide FILAS_WIDE o más.
    assert lane_px(since - 1) >= FILAS_WIDE
    # Control: lo que dice la hoja y lo que mide Chrome a 1050 px, ya con el año al lado.
    assert len(fractions) == 2 and rows(1050) == pytest.approx(706.5)


@pytest.mark.parametrize(
    "slot,pieces,viewport,painted",
    [
        # Cuatro álbumes: dos por fila a 1000 px y tres desde 1600.
        ("galeria-primera", 4, 1000, 293.33),
        ("galeria-resto", 4, 1000, 146.67),
        ("galeria-primera", 4, 1600, 303.55),
        # Seis registros: uno por fila a 800 px, con su tope, y tres a 1366.
        ("poster-indice", 6, 800, 720),
        ("poster-indice", 6, 1366, 400.25),
        # Doce integrantes: tres por fila a 600 px y cuatro a 1050.
        ("retrato-colectivo", 12, 600, 168),
        ("retrato-colectivo", 12, 1050, 223.5),
        # Tres fechas: dos por fila a 1000 px y tres desde 1600.
        ("afiche-agenda", 3, 1000, 111.5),
        ("afiche-agenda", 3, 1600, 115.33),
        # Diez publicaciones, cuatro por fila a 1200 px; dos de una editorial, en las tres
        # columnas de una lista corta del carril de lectura. La tapa lleva un filete de 1 px a
        # cada lado: Chrome pinta la imagen 2 px más estrecha que la columna, que es lo que pide.
        ("tapa-catalogo", 10, 1200, 253 + 2),
        ("tapa-editorial", 2, 951, 239.33 + 2),
        # Una fila, antes y después de que su lista la ponga en columnas.
        ("miniatura-fila", None, 720, 56),
        ("miniatura-fila", None, 800, 72),
        # Las tarjetas de la plana de textos de la portada: la que abre, al lado de su texto a
        # 951 px y a lo ancho a 720; las demás, de a dos a 720 y a 951.
        ("tarjeta-abre", None, 720, 662.39),
        ("tarjeta-abre", None, 951, 487.02),
        ("tarjeta-plana", None, 720, 311.2),
        ("tarjeta-plana", None, 951, 417.45),
        # Las del índice de textos: de a dos a 720 y a 951, y de a tres desde 1100.
        ("tarjeta-indice", None, 720, 311.2),
        ("tarjeta-indice", None, 951, 417.47),
        ("tarjeta-indice", None, 1100, 310.67),
        ("tarjeta-indice", None, 1366, 392.25),
        ("tarjeta-indice", None, 1600, 453.33),
    ],
)
def test_each_image_of_a_grid_asks_for_what_chrome_paints(slot, pieces, viewport, painted):
    """Lo que pide cada imagen de una rejilla, de una fila o de una tarjeta, contra lo que pintó
    Chrome en las páginas de desarrollo, con tantas piezas, a ese ancho."""
    assert css.sizes_at(sizes(slot, pieces), viewport) == pytest.approx(painted, abs=0.05)


@pytest.mark.parametrize("slot", sorted(GRIDS))
def test_from_the_widest_cut_no_image_of_a_grid_changes(slot):
    """La etiqueta mide cada imagen hasta CARRIL_WIDE y da a las ventanas más anchas lo que mide
    allí: desde ese corte, ningún carril crece y ninguna rejilla cambia de columnas."""
    for pieces in (1, 2, 3, 4, 5, 12):
        for viewport in (CARRIL_WIDE, 1920, 2560, 3840):
            measured = css.length_at(GRIDS[slot].length(viewport, pieces), viewport)
            assert css.sizes_at(sizes(slot, pieces), viewport) == pytest.approx(measured), (
                f"{pieces} piezas a {viewport} px"
            )


def test_the_scripts_read_their_curves_from_the_stylesheet():
    """Una curva que comparten la hoja y un guion está en la hoja (`--ease`, `--ease-tirada`) y
    el guion la lee con getComputedStyle: ningún guion copia una curva de la hoja, y cada
    propiedad que lee existe."""
    tokens = css.tokens()
    sheet_curves = {re.sub(r"\s", "", v) for v in tokens.values() if v.startswith("cubic-bezier(")}
    read, copied = set(), []
    for script in SCRIPTS:
        text = script.read_text(encoding="utf-8")
        read |= {
            (script.name, name) for name in re.findall(r"getPropertyValue\('(--[\w-]+)'\)", text)
        }
        copied += [
            f"{script.name}: {curve}"
            for curve in re.findall(r"cubic-bezier\([^)]*\)", text)
            if re.sub(r"\s", "", curve) in sheet_curves
        ]
    assert not copied, f"curvas de la hoja copiadas en un guion: {copied}"
    # Control: common.js lee la de la tirada, que comparten la tirada y el estante.
    assert ("common.js", "--ease-tirada") in read
    missing = sorted(f"{script}: {name}" for script, name in read if name not in tokens)
    assert not missing, f"los guiones leen propiedades que la hoja no declara: {missing}"
