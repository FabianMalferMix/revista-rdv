"""Lo que lleva arriba la tarjeta de un texto (`partials/_tarjeta.html`): su imagen; sin ella, la
tapa de la obra que reseña; sin ninguna, una frase del propio texto, impresa en azul. La tarjeta
nunca queda con el hueco de la imagen vacío.

La frase es el extracto autoral, si el texto lo tiene, o se saca del cuerpo al pintar: el cuerpo
ya llega con la lista y la lectura se detiene en la primera cita que sirve.
"""

import html
import re
from dataclasses import dataclass
from html.parser import HTMLParser

from django import template

from apps.media.templatetags.images import INDEX_CARD_COLUMNS, sizes

register = template.Library()

# La frase cabe en el recuadro de una tarjeta, en el teléfono y en la columna más angosta.
CARD_QUOTE_LETTERS = 150
# Una línea de una cita más corta que esto es una firma, una fecha o un rótulo, no una frase.
SHORTEST_QUOTED_LINE = 13

_SPACES = re.compile(r"\s+")
_SENTENCE_END = re.compile(r"(?<=[.!?…])\s")


@dataclass(frozen=True)
class CardMedia:
    """Lo que lleva arriba una tarjeta: `kind` es «imagen», «tapa» o «cita». Con imagen o tapa,
    `asset` y su `sizes`; con cita, `quote`."""

    kind: str
    asset: object = None
    sizes: str = ""
    quote: str = ""


@register.filter
def in_first_row(position):
    """Si la tarjeta de esa posición del índice de textos (`forloop.counter`, desde 1) va en su
    primera fila al ancho en que más lleva (`INDEX_CARD_COLUMNS`): se ve al abrir la página, y su
    imagen se carga de inmediato, porque una imagen perezosa a la vista se pinta tarde."""
    return position <= INDEX_CARD_COLUMNS


@register.simple_tag
def card_media(article, slot):
    """Lo que lleva arriba la tarjeta de `article`, con su imagen medida por `slot`, su nombre en
    `{% sizes %}`; la tapa, por `tapa-<slot>`. `article` llega de `for_card()`: su imagen, sus
    obras reseñadas y su cuerpo, sin otra consulta."""
    if article.cover_image:
        return CardMedia("imagen", article.cover_image, sizes(slot))
    if cover := reviewed_cover(article):
        return CardMedia("tapa", cover, sizes(f"tapa-{slot}"))
    return CardMedia("cita", quote=card_quote(article))


def reviewed_cover(article):
    """La cubierta de la primera obra reseñada que la tiene, en el orden en que la página del
    texto enseña sus obras (por título), o None."""
    for work in article.reviewed_works.all():
        if work.cover_image:
            return work.cover_image
    return None


def card_quote(article):
    """La frase de un texto sin imagen: su extracto autoral, si lo tiene, o la que se saca de su
    cuerpo (`body_quote`), hasta CARD_QUOTE_LETTERS letras."""
    excerpt = _SPACES.sub(" ", article.excerpt or "").strip()
    return clip_at_word(excerpt or body_quote(article.body), CARD_QUOTE_LETTERS)


def body_quote(body):
    """La frase que se saca de un cuerpo de texto.

    La primera línea de una cita del cuerpo (un párrafo o un ítem de un `<blockquote>`, partido
    en sus saltos de línea) que no anuncie otra, es decir, que no termine en «:», sin la coma o
    el punto y coma que la ataba a la siguiente. Una línea muy corta (SHORTEST_QUOTED_LINE) no
    sirve: es una firma o un rótulo. Sin cita que sirva, la primera oración del primer párrafo
    fuera de las citas, o del texto, si no tiene párrafos.
    """
    reader = _QuoteReader(quotes="<blockquote" in (body or "").lower())
    reader.read(body or "")
    if reader.quote:
        return reader.quote.rstrip(",;").rstrip()
    first = reader.paragraph or reader.text
    return _SENTENCE_END.split(first, maxsplit=1)[0]


def clip_at_word(text, letters):
    """`text` entero si cabe en `letters`; si no, cortado en la última palabra que cabe, sin la
    puntuación que quedaba colgando, con puntos suspensivos."""
    if len(text) <= letters:
        return text
    cut = text[: letters + 1].rsplit(" ", 1)[0] if " " in text[:letters] else text[:letters]
    return cut.rstrip(" ,;:.—") + "…"


class _Found(Exception):
    """La lectura del cuerpo ya tiene lo que buscaba."""


class _QuoteReader(HTMLParser):
    """Lee un cuerpo de texto hasta tener su frase. Con `quotes`, el cuerpo tiene citas, y se lee
    hasta la primera línea de una cita que sirve; sin ellas, hasta el final del primer párrafo
    con texto. Por el camino guarda el primer párrafo fuera de las citas y el texto entero, para
    el cuerpo que no tiene párrafos."""

    # Lo que parte una línea de una cita: un salto, o el comienzo o el final de un párrafo o de
    # un ítem.
    LINE_ENDS = {"br", "p", "li"}

    def __init__(self, quotes):
        super().__init__(convert_charrefs=True)
        self.quotes = quotes
        self.quote = ""
        self.paragraph = ""
        self._depth = 0
        self._line = []
        self._paragraph = None
        self._text = []

    @property
    def text(self):
        return _clean("".join(self._text))

    def read(self, body):
        try:
            self.feed(body)
            self.close()
        except _Found:
            pass

    def handle_starttag(self, tag, attrs):
        if tag == "blockquote":
            self._end_line()
            self._depth += 1
        elif self._depth and tag in self.LINE_ENDS:
            self._end_line()
        elif tag == "p" and not self.paragraph:
            self._paragraph = []
        elif tag == "br" and self._paragraph is not None:
            self._paragraph.append(" ")

    def handle_endtag(self, tag):
        if tag == "blockquote" and self._depth:
            self._end_line()
            self._depth -= 1
        elif self._depth and tag in self.LINE_ENDS:
            self._end_line()
        elif tag == "p" and self._paragraph is not None:
            self.paragraph = _clean("".join(self._paragraph))
            self._paragraph = None
            if self.paragraph and not self.quotes:
                raise _Found

    def handle_data(self, data):
        if self._depth:
            self._line.append(data)
        elif self._paragraph is not None:
            self._paragraph.append(data)
        self._text.append(data)

    def _end_line(self):
        line = _clean("".join(self._line))
        self._line = []
        if len(line) >= SHORTEST_QUOTED_LINE and not line.endswith(":"):
            self.quote = line
            raise _Found


def _clean(text):
    return _SPACES.sub(" ", html.unescape(text)).strip()
