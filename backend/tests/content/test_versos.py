"""Los filtros de los versos (apps/content/templatetags/versos.py): `versos` compone el poema
verso a verso y por estrofas, escapando cada línea; `primeros_versos` y `primer_verso` citan su
comienzo; `opening_verses`, el de la cuartilla de un poema, cita sus primeros versos tal como
están escritos y corta la prosa, y `primera_pausa` corta el manifiesto en su primera pausa.
"""

import pytest
from django.utils.safestring import SafeString

from apps.content.templatetags.versos import (
    CUARTILLA_LETTERS,
    opening_verses,
    primer_verso,
    primera_pausa,
    primeros_versos,
    versos,
)


def test_versos_marca_cada_linea_y_agrupa_las_estrofas():
    html = versos("Verso uno\n    verso con sangría\n\nVerso final")
    assert html == (
        '<p class="estrofa"><span class="verso">Verso uno</span>'
        '<span class="verso">    verso con sangría</span></p>'
        '<p class="estrofa"><span class="verso">Verso final</span></p>'
    )
    assert isinstance(html, SafeString)


def test_versos_escapa_cada_linea_antes_de_envolverla():
    """El cuerpo lo escribe una persona: el filtro devuelve HTML seguro solo porque cada
    verso se escapa primero."""
    html = versos('<script>alert("x")</script>\n<b>negrita</b>')
    assert "<script>" not in html and "<b>" not in html
    assert "&lt;script&gt;" in html and "&lt;b&gt;negrita&lt;/b&gt;" in html


@pytest.mark.parametrize(
    "cuerpo,estrofas",
    [
        ("\n\nuno\n\n\n\ndos\n\n", 2),  # varias líneas en blanco: un solo salto
        ("uno\n   \ndos", 2),  # una línea con solo espacios también separa
        ("uno\ndos\ntres", 1),
        ("", 0),
        (None, 0),
    ],
)
def test_versos_cuenta_las_estrofas(cuerpo, estrofas):
    assert str(versos(cuerpo)).count('<p class="estrofa">') == estrofas


@pytest.mark.parametrize(
    "cuerpo,cuantos,esperado",
    [
        (
            "Verso uno\n    verso con sangría\n\nVerso final",
            3,
            ["Verso uno", "verso con sangría", "Verso final"],
        ),
        ("\n\n   \nPrimero\nSegundo", 1, ["Primero"]),
        ("uno\ndos\ntres\ncuatro", 2, ["uno", "dos"]),
        ("a   b\tc", 1, ["a b c"]),
        ("solo uno", 3, ["solo uno"]),
        ("", 2, []),
        ("   \n\n", 2, []),
        (None, 2, []),
    ],
)
def test_primeros_versos(cuerpo, cuantos, esperado):
    """Un verso es una línea con texto: las líneas en blanco no cuentan y la sangría,
    que en la ficha se respeta, en una cita de índice se descarta."""
    assert primeros_versos(cuerpo, cuantos) == esperado


def test_primer_verso():
    assert primer_verso("\n   Llueve sobre el patio  \nsegundo") == "Llueve sobre el patio"
    assert primer_verso("") == ""
    assert primer_verso(None) == ""


def test_la_cuartilla_cita_hasta_cinco_versos_con_su_sangria_y_sus_estrofas():
    """La cuartilla de un poema enseña sus primeros versos como están escritos: con la sangría
    y el salto entre estrofas, que `versos` compone. Una estrofa puede quedar a medias: lo que
    cuenta son los primeros cinco versos, no las estrofas enteras."""
    cuerpo = "\nUno\ndos\n\n\n    tres\n    cuatro\n    cinco\n    seis\n\nsiete"
    assert opening_verses(cuerpo) == "Uno\ndos\n\n    tres\n    cuatro\n    cinco"
    # Control: un poema más corto que la cuartilla se cita entero.
    assert opening_verses("Uno\n\n  dos") == "Uno\n\n  dos"


def test_la_cuartilla_corta_la_prosa_en_una_palabra():
    """Un poema en prosa es un solo verso largo: la cuartilla cita su arranque, cortado en una
    palabra y con puntos suspensivos, y no llena la portada con un párrafo."""
    prosa = "En el patio de la casa había un limonero " * 20
    citado = opening_verses(prosa)
    assert "\n" not in citado and citado.endswith("…")
    assert len(citado) <= CUARTILLA_LETTERS + 1 and not citado[:-1].endswith(" ")
    assert prosa.startswith(citado[:-1]), "no cortó en una palabra"


def test_la_cuartilla_corta_el_verso_que_no_cabe_y_le_deja_su_sangria():
    """Tras un verso largo, el que no cabe entero en las letras que quedan se corta en una
    palabra, con la sangría que tenía."""
    citado = opening_verses("a" * 100 + "\n    " + "palabra " * 10)
    primero, segundo = citado.split("\n")
    assert primero == "a" * 100
    assert segundo == "    " + " ".join(["palabra"] * 6) + "…"


def test_la_cuartilla_no_cita_un_resto_diminuto():
    """Si tras dos versos quedan menos de cuarenta letras, el tercero no se cita a medias."""
    cuerpo = "a" * 70 + "\n" + "b" * 60 + "\n" + "c " * 50
    assert opening_verses(cuerpo) == "a" * 70 + "\n" + "b" * 60


@pytest.mark.parametrize("cuerpo", ["", "   \n\n", None])
def test_un_poema_sin_texto_no_tiene_nada_que_citar(cuerpo):
    """Sin versos, la cuartilla no lleva hoja (la plantilla lo decide por la cita vacía)."""
    assert opening_verses(cuerpo) == ""


LARGA = " ".join(f"palabra{n}" for n in range(1, 41)) + "."


@pytest.mark.parametrize(
    "texto,cita",
    [
        ("Leemos en voz alta. Escribimos juntas.", "Leemos en voz alta."),
        ("Leemos en voz alta; escribimos juntas.", "Leemos en voz alta."),
        ("¿Quién lee en voz alta? Nosotras.", "¿Quién lee en voz alta?"),
        ("Somos 2.000 lectores: y más", "Somos 2.000 lectores."),
        ("  Sin  pausa  ninguna  ", "Sin pausa ninguna"),
        (LARGA, " ".join(LARGA.split()[:28]) + " …"),
        ("", ""),
        (None, ""),
    ],
)
def test_primera_pausa(texto, cita):
    """Hasta el primer punto, dos puntos, punto y coma, cierre de pregunta o de exclamación
    (los dos puntos y el punto y coma, cerrados con punto); un punto dentro de una cifra no
    es una pausa. Si la pausa llega tarde (pasado el tope de `primera_pausa`), se corta en la
    palabra 28."""
    assert primera_pausa(texto) == cita
