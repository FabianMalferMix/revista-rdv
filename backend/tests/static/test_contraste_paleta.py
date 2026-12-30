"""Contraste WCAG de la paleta, recalculado desde el propio CSS.

Los comentarios de la hoja no llevan cifras de contraste, porque se
desincronizan en cuanto alguien cambia un color. Los números se calculan aquí,
de los colores que el CSS declara de verdad, así que cambiar un color obliga a
seguir cumpliendo AA.
"""

import re

import pytest

from tests import css

# Umbrales de WCAG 2.1 nivel AA para texto (criterio 1.4.3).
AA_NORMAL = 4.5
AA_GRANDE = 3.0


def _canal_lineal(c):
    c = c / 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _luminancia(hexa):
    h = hexa.lstrip("#")
    if len(h) == 3:  # forma corta #abc
        h = "".join(ch * 2 for ch in h)
    r, g, b = (_canal_lineal(int(h[i : i + 2], 16)) for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste(uno, otro):
    a, b = _luminancia(uno), _luminancia(otro)
    claro, oscuro = max(a, b), min(a, b)
    return (claro + 0.05) / (oscuro + 0.05)


def _paleta():
    """Los colores que declaran como tokens las reglas :root de la hoja."""
    colores = {
        nombre.removeprefix("--"): valor
        for nombre, valor in css.tokens().items()
        if re.fullmatch(r"#[0-9a-fA-F]{3,6}", valor)
    }
    for nombre in ("paper", "surface", "ink", "muted", "accent", "caratula", "caratula-rotulo"):
        assert nombre in colores, f"la paleta no declara --{nombre}"
    return colores


def test_formula_de_contraste_es_correcta():
    """Anclas conocidas: si la fórmula se rompe, lo demás no significa nada."""
    assert contraste("#000000", "#ffffff") == pytest.approx(21, abs=0.01)
    assert contraste("#ffffff", "#ffffff") == pytest.approx(1, abs=0.01)
    assert contraste("#767676", "#ffffff") == pytest.approx(4.54, abs=0.01)


# Cada par es texto REAL del sitio, no una combinación teórica.
PARES = [
    ("texto principal sobre el papel", "ink", "paper", AA_NORMAL),
    ("texto secundario sobre el papel", "muted", "paper", AA_NORMAL),
    ("enlace magenta sobre el papel", "accent", "paper", AA_NORMAL),
    # La hoja clara es la segunda superficie: las bandas de la portada, los avisos y el fondo
    # de una fila señalada. Todo lo que llevan escrito (títulos, datos y cejillas) tiene que
    # seguir leyéndose encima.
    ("texto principal sobre la hoja clara", "ink", "paper-2", AA_NORMAL),
    ("texto secundario sobre la hoja clara", "muted", "paper-2", AA_NORMAL),
    ("cejilla sobre la hoja clara", "accent", "paper-2", AA_NORMAL),
    # El blanco queda para los campos de formulario y los objetos: lo que se escribe en un
    # campo va en tinta.
    ("texto de un campo sobre su blanco", "ink", "surface", AA_NORMAL),
    # La carátula del reproductor lleva el aviso de privacidad en blanco encima,
    # y el botón es blanco sólido. Al azul del cartel (luminosidad 61%) ese blanco
    # no llegaría a AA; por eso la carátula va hundida a 45%.
    ("aviso en blanco sobre la carátula", "surface", "caratula", AA_NORMAL),
    ("rótulo del botón sobre su fondo blanco", "caratula-rotulo", "surface", AA_NORMAL),
    # Botón primario y pie: el papel como texto sobre la tinta.
    ("papel sobre tinta (botón primario, enlaces del pie)", "paper", "ink", AA_NORMAL),
    (
        "blanco sobre el magenta (botón primario al pasar el puntero)",
        "surface",
        "accent",
        AA_NORMAL,
    ),
    (
        "papel sobre el magenta (enlace de salto, sello de convocatoria)",
        "paper",
        "accent",
        AA_NORMAL,
    ),
    # El amarillo del cartel entra como SUPERFICIE. Lo que se escribe encima sí debe leerse.
    ("tinta sobre el amarillo del cartel", "ink", "riso-amarillo", AA_NORMAL),
    ("magenta sobre el amarillo del cartel", "accent", "riso-amarillo", AA_NORMAL),
    # Sobre la tinta el acento no puede ser el magenta (está en PROHIBIDOS): es este rosa.
    ("acento sobre la tinta del pie", "accent-on-ink", "ink", AA_NORMAL),
    # Y el gris de los datos tampoco (también en PROHIBIDOS): el de la tinta es otro, del
    # mismo tono.
    ("datos sobre la tinta del pie", "muted-on-ink", "ink", AA_NORMAL),
    # La V del monograma, en celeste dentro del sello magenta: un dibujo, no un texto.
    ("V celeste del monograma sobre el sello", "celeste", "accent", AA_GRANDE),
    # El borde de un campo no es texto, pero lo delimita: WCAG 1.4.11 pide 3:1.
    ("borde de un campo sobre el papel", "edge", "paper", AA_GRANDE),
    ("borde de un campo sobre el blanco del campo", "edge", "surface", AA_GRANDE),
    # El manifiesto de la hoja va en azul, pero en letra de cartel (--t5, 28 px o más, en
    # negrita): ahí AA pide 3:1. En letra corriente, el par sigue en PROHIBIDOS.
    ("manifiesto en letra de cartel, azul sobre el papel", "caratula", "paper", AA_GRANDE),
    # La frase de la tarjeta de un texto sin imagen va en el azul del cartel, pero sobre el
    # blanco de su recuadro, no sobre el papel.
    ("frase de una tarjeta, azul sobre su recuadro blanco", "caratula", "surface", AA_NORMAL),
]

# Pares que NO se pueden usar como texto sobre fondo. No es una lista de deseos: cada uno
# es una tentación real (dos colores de la paleta que «deberían» combinar) y está aquí con
# su número para que nadie tenga que redescubrirlo.
PROHIBIDOS = [
    ("magenta sobre la tinta", "accent", "ink"),
    ("azul de la carátula como texto sobre el papel", "caratula", "paper"),
    ("texto secundario sobre la carátula", "muted", "caratula"),
    # Ni como texto ni como subrayado: los enlaces del aviso del reproductor, sobre el azul,
    # se subrayan en el blanco de su texto.
    ("magenta sobre la carátula", "accent", "caratula"),
    ("amarillo del cartel como texto sobre el papel", "riso-amarillo", "paper"),
    ("acento de la tinta sobre el papel", "accent-on-ink", "paper"),
    ("gris de los datos sobre la tinta", "muted", "ink"),
    ("gris de la tinta sobre el papel", "muted-on-ink", "paper"),
]


@pytest.mark.parametrize("descripcion,frente,fondo,minimo", PARES)
def test_contraste_de_la_paleta(descripcion, frente, fondo, minimo):
    colores = _paleta()
    ratio = contraste(colores[frente], colores[fondo])
    assert ratio >= minimo, (
        f"{descripcion}: {colores[frente]} sobre {colores[fondo]} da {ratio:.2f}:1, "
        f"por debajo del mínimo AA de {minimo}:1"
    )


@pytest.mark.parametrize("descripcion,frente,fondo", PROHIBIDOS)
def test_the_forbidden_pairs_do_not_reach_aa(descripcion, frente, fondo):
    """Si un cambio de color hiciera legible uno de estos pares, deja de ser prohibido
    y esta prueba avisa: se mueve a PARES y se permite a propósito."""
    colores = _paleta()
    ratio = contraste(colores[frente], colores[fondo])
    assert ratio < AA_NORMAL, (
        f"{descripcion} da ahora {ratio:.2f}:1 y ya cumple AA: sácalo de PROHIBIDOS"
    )


def _color(valor, colores):
    """Resuelve `var(--x)` o un hexadecimal; None si es otra cosa (rgba, transparent…)."""
    valor = valor.strip()
    variable = re.fullmatch(r"var\(--([a-z0-9-]+)\)", valor)
    if variable:
        return colores.get(variable.group(1))
    return valor if re.fullmatch(r"#[0-9a-fA-F]{3,6}", valor) else None


def test_toda_regla_que_fija_texto_y_fondo_cumple_aa():
    """La tabla de arriba enumera pares; esto comprueba los que el CSS usa DE VERDAD.

    Cualquier regla que declare a la vez `color` y `background` con colores de la paleta
    (o hexadecimales) debe dar 4,5:1: un par prohibido no puede colarse en una regla que
    declare los dos. Las que heredan el fondo las vigila la prueba siguiente, y la página
    entera, en el navegador, axe (tools/ux/contraste.js).
    """
    colores = _paleta()
    comprobadas, malas = 0, []
    for regla in css.rules():
        fondos = [
            d.value for d in regla.declarations if d.name in ("background", "background-color")
        ]
        if "color" not in regla or not fondos:
            continue
        a, b = _color(regla["color"], colores), _color(fondos[-1], colores)
        if not a or not b:
            continue
        comprobadas += 1
        ratio = contraste(a, b)
        if ratio < AA_NORMAL:
            malas.append(f"{regla.selector}: {a} sobre {b} = {ratio:.2f}:1")
    assert comprobadas >= 5, "la prueba no encuentra reglas con texto y fondo"
    assert not malas, f"reglas con texto y fondo por debajo de AA: {malas}"


# Las reglas que pintan texto en un color que no llega a AA sobre el papel sin declarar su
# fondo: cada una dice por qué se lee. Una regla nueva así hace fallar la prueba hasta que
# alguien lo explica aquí; lo que ve el navegador lo mide axe (tools/ux/contraste.js).
SIN_FONDO_PROPIO = {
    ".hero-manifesto": "letra de cartel: AA pide 3:1",
    ".home-cierre .pie-entidad li:nth-child(2)": "el marco y la palabra grande del sello; "
    "la pequeña va en el azul hundido",
    ".home-cierre .pie-entidad li:nth-child(3)": "el marco y la palabra grande del sello; "
    "la pequeña va en el azul hundido",
    ".foot-group h2": "sobre la tinta del pie",
    ".site-foot .news-consent": "sobre la tinta del pie",
    ".tarjeta-cita": "sobre el blanco de su recuadro (`.tarjeta-imagen--cita`)",
}


def test_text_that_fails_on_the_paper_says_where_it_is_read():
    """Una regla que pinta texto en un color que no llega a AA sobre el papel sin declarar su
    fondo (lo hereda) dice en SIN_FONDO_PROPIO por qué se lee: la prueba de arriba solo mira
    las reglas que declaran los dos."""
    flojos = {frente for _, frente, fondo in PROHIBIDOS if fondo == "paper"}
    assert "caratula" in flojos
    encontradas = {
        regla.selector
        for regla in css.rules()
        if (color := re.fullmatch(r"var\(--([a-z0-9-]+)\)", regla.get("color", "")))
        and color.group(1) in flojos
        and "background" not in regla
        and "background-color" not in regla
    }
    assert encontradas == set(SIN_FONDO_PROPIO), (
        f"sin explicar: {sorted(encontradas - set(SIN_FONDO_PROPIO))}; "
        f"ya no están: {sorted(set(SIN_FONDO_PROPIO) - encontradas)}"
    )


# El magenta como color de TEXTO en reposo: solo la receta de la cejilla y el asterisco
# de campo obligatorio. Todo lo demás que se pinta en magenta es un estado: señalar, enfocar,
# marcar, la página actual o el desplegable abierto (la lupa).
# Y los sellos de «Prensa y gestión»: objetos en su tinta, no texto magenta suelto.
MAGENTA_EN_REPOSO = {
    ".rotulo--acento, .kicker",
    ".kicker a",
    ".form .req",
    ".home-cierre .pie-entidad li",
}
ESTADOS = (":hover", ":focus", ":checked", "[aria-current", "[open]")


def test_el_magenta_no_es_el_color_de_reposo_de_nada_mas():
    """En reposo, el texto magenta queda para la cejilla, el rótulo en acento (los datos de
    cada libro del estante), el asterisco de los campos obligatorios y los sellos del cierre;
    lo demás en magenta es un estado. Un color que está en todas partes no señala nada."""
    assert css.rule((), ".rotulo--acento, .kicker")["color"] == "var(--accent)"
    intrusas = [
        regla.selector
        for regla in css.rules()
        if "var(--accent)" in regla.values("color")
        and regla.selector not in MAGENTA_EN_REPOSO
        and not any(estado in regla.selector for estado in ESTADOS)
    ]
    assert not intrusas, f"texto magenta en reposo fuera de la receta: {intrusas}"


def test_los_enlaces_se_reconocen_sin_depender_del_color():
    """Un enlace en tinta necesita su subrayado: es lo único que lo distingue del texto
    (WCAG 1.4.1: el color no puede ser el único medio de señalar algo). Una lista de enlaces
    (`.work-list a`) lo conserva.

    Solo el TÍTULO de una fila va sin subrayar: está en la tipografía y el cuerpo de un
    título, y eso lo distingue del texto.
    """
    enlace = css.rule((), "a")
    assert enlace["color"] == "var(--ink)" and enlace["text-decoration-color"] == "var(--accent)"
    assert css.rule((), ".work-list a").get("text-decoration") != "none", (
        "«.work-list a» quedó sin subrayado y en tinta: no se distingue del texto"
    )
    # Un enlace sin subrayar solo vale si es un título: su selector debe estar en la regla
    # que da la tipografía de titular.
    familias = {r.get("font-family") for r in css.rules_with((), ".fila-titulo")} - {None}
    assert familias == {"var(--display)"}
    assert css.rule((), ".fila-titulo a")["text-decoration"] == "none"


def test_contraste_del_sello_de_la_cabecera():
    """El nombre va en blanco dentro del bloque magenta: el par no está en :root."""
    colores = _paleta()
    ratio = contraste("#ffffff", colores["accent"])
    assert ratio >= AA_NORMAL, (
        f"blanco sobre {colores['accent']} da {ratio:.2f}:1; el sello de la cabecera "
        f"dejaría de cumplir AA"
    )
