"""La frase de la tarjeta de un texto sin imagen (apps/content/templatetags/tarjetas.py).

Sin imagen propia ni tapa de la obra reseñada, la tarjeta lleva arriba una frase del texto,
impresa en azul: el extracto autoral, si lo tiene; si no, la primera línea de una cita del cuerpo
que no anuncie otra o, sin cita que sirva, la primera oración del texto. Nunca pasa de
CARD_QUOTE_LETTERS letras: es lo que cabe en el recuadro más angosto. Cuál de las tres cosas
lleva cada tarjeta, y que la frase llegue escapada, lo miran las pruebas de la portada.
"""

import re
from types import SimpleNamespace

import pytest

from apps.content.templatetags.tarjetas import (
    CARD_QUOTE_LETTERS,
    body_quote,
    card_quote,
    clip_at_word,
)
from tests.repo_root import read

# Las frases con que la prueba de humo barre los anchos de la portada: una por renglón, entre
# comillas simples, dentro de `const LONGEST_QUOTES = [...]`.
_SMOKE = "tools/ux/browser-smoke.js"
_LONGEST_QUOTES = re.compile(r"^const LONGEST_QUOTES = \[\n(.*?)\n\];", re.M | re.S)
_QUOTE_LINE = re.compile(r"^  '(.*)',$", re.M)


def _article(body="", excerpt=""):
    return SimpleNamespace(body=body, excerpt=excerpt)


@pytest.mark.parametrize(
    "body,quote",
    [
        # Sin citas, la primera oración del primer párrafo con texto.
        (
            "<p>Primera oración del texto. Segunda.</p><p>Otro párrafo.</p>",
            "Primera oración del texto.",
        ),
        ("<p>&nbsp;</p><p>Ahora sí empieza. Sigue.</p>", "Ahora sí empieza."),
        (
            "<p>Un <em>libro</em> raro, de 2.000 ejemplares. Otro.</p>",
            "Un libro raro, de 2.000 ejemplares.",
        ),
        ("<p>¿Quién lee todavía en voz alta? Nosotras.</p>", "¿Quién lee todavía en voz alta?"),
        ("<p>Ella dijo &laquo;basta&raquo; y se fue. Fin.</p>", "Ella dijo «basta» y se fue."),
        # Sin párrafos, la primera oración del texto.
        ("Texto suelto sin párrafos. Segunda oración.", "Texto suelto sin párrafos."),
        ("", ""),
        (None, ""),
    ],
)
def test_sin_citas_la_frase_es_la_primera_oracion(body, quote):
    """Un texto sin citas se presenta por su primera oración: las etiquetas, los espacios de
    más y las entidades del editor no llegan a la frase."""
    assert body_quote(body) == quote


def test_con_una_cita_la_frase_es_su_primera_linea():
    """Una cita del cuerpo (un poema citado en una reseña, casi siempre) se lee por su primera
    línea, sin la coma que la ataba a la siguiente: es la voz del libro, no la de quien reseña."""
    body = (
        "<p>El libro abre con una advertencia. Dice así:</p>"
        "<blockquote><p>la casa era una lengua extranjera,<br>y nadie la hablaba</p></blockquote>"
    )
    assert body_quote(body) == "la casa era una lengua extranjera"


def test_la_linea_que_anuncia_otra_no_es_la_frase():
    """Una línea de la cita que termina en dos puntos anuncia lo que viene: la frase es la
    siguiente."""
    body = (
        "<p>Primera oración. Segunda.</p>"
        "<blockquote><p>Escribe Ilabaca:</p><p>En esta casa no se decía cáncer.</p></blockquote>"
    )
    assert body_quote(body) == "En esta casa no se decía cáncer."


def test_una_cita_que_solo_firma_no_sirve():
    """Una línea muy corta de una cita es una firma o un rótulo: sin otra línea que sirva, la
    frase vuelve a ser la primera oración, aunque la cita venga antes que el párrafo."""
    body = "<blockquote><p>— M. I.</p></blockquote><p>Un libro sobre el silencio. Y más.</p>"
    assert body_quote(body) == "Un libro sobre el silencio."


def test_el_extracto_autoral_manda_sobre_el_cuerpo():
    """Si quien edita escribió el extracto autoral, la frase es esa, con sus espacios en orden;
    el cuerpo no se lee."""
    article = _article(body="<p>Otra cosa. Más.</p>", excerpt="  Lo que elegí\n  para la tarjeta. ")
    assert card_quote(article) == "Lo que elegí para la tarjeta."
    # Control: sin extracto, sale del cuerpo.
    assert card_quote(_article(body="<p>Otra cosa. Más.</p>")) == "Otra cosa."


def test_la_frase_no_pasa_del_largo_que_cabe_en_su_recuadro():
    """La frase más larga cabe en el recuadro más angosto (lo mide la prueba de humo): la que
    pasa de CARD_QUOTE_LETTERS letras se corta en una palabra, con puntos suspensivos."""
    excerpt = "Una frase de quien edita que sigue y sigue " * 10
    quote = card_quote(_article(excerpt=excerpt))
    assert len(quote) <= CARD_QUOTE_LETTERS + 1 and quote.endswith("…")
    assert excerpt.startswith(quote[:-1]), "no cortó en una palabra"
    # Control: la del cuerpo también se corta.
    long_sentence = "<p>" + "palabra " * 40 + "final.</p>"
    assert len(card_quote(_article(body=long_sentence))) <= CARD_QUOTE_LETTERS + 1


@pytest.mark.parametrize(
    "text,letters,clipped",
    [
        ("Cabe entera.", 20, "Cabe entera."),
        ("Una frase que no cabe entera", 14, "Una frase que…"),
        ("Corta tras la coma, aquí", 19, "Corta tras la coma…"),
        ("Superextraordinariamente", 10, "Superextra…"),
    ],
)
def test_el_corte_es_en_una_palabra_sin_puntuacion_colgando(text, letters, clipped):
    """Se corta en la última palabra que cabe, sin la coma o el punto que quedaba colgando; una
    sola palabra más larga que el tope se corta donde llega."""
    assert clip_at_word(text, letters) == clipped


def test_la_prueba_de_humo_mide_las_frases_mas_largas_que_puede_llevar_una_tarjeta():
    """La prueba de humo barre los anchos de la portada con LONGEST_QUOTES y mira que cada una
    quepa en su recuadro. Si CARD_QUOTE_LETTERS crece y esas frases no, mide frases que ya no son
    las más largas, y no ve la que no cabe. Cada una es lo que la tarjeta imprimiría de un texto
    que empieza como ella y sigue: CARD_QUOTE_LETTERS letras y los puntos suspensivos."""
    found = _LONGEST_QUOTES.search(read(_SMOKE))
    quotes = _QUOTE_LINE.findall(found.group(1)) if found else []
    assert quotes, (
        f"{_SMOKE} no declara LONGEST_QUOTES como esta prueba la lee (una frase por renglón, "
        "entre comillas simples): sin ella no se sabe si la prueba de humo mide la frase más "
        "larga. Devuélvele esa forma, o cambia aquí _LONGEST_QUOTES y _QUOTE_LINE."
    )
    for quote in quotes:
        assert len(quote) == CARD_QUOTE_LETTERS + 1, (
            f"{_SMOKE}: «{quote[:30]}…» tiene {len(quote)} letras con sus puntos suspensivos, "
            f"y la frase más larga de una tarjeta, {CARD_QUOTE_LETTERS + 1}: la prueba de humo "
            "mediría si cabe una frase que no es la más larga. Alárgala o acórtala en "
            "LONGEST_QUOTES hasta ese largo."
        )
        assert clip_at_word(f"{quote[:-1]} y sigue", CARD_QUOTE_LETTERS) == quote, (
            f"{_SMOKE}: «{quote[:30]}…» no es lo que imprimiría una tarjeta, que corta en una "
            "palabra, sin la puntuación que queda colgando, y pone los puntos suspensivos: "
            "termínala en una palabra entera seguida de «…» en LONGEST_QUOTES."
        )
