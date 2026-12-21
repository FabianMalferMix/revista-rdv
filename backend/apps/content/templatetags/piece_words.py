"""Las piezas de un libro, que son poemas y textos juntos: cuántas son, en palabras («38 poemas y 1
texto»), como lo dicen el panel, al mover un libro con las suyas, y los índices plegados de la ficha
de una persona; y si una pieza es un poema, para la plantilla que pinta unos y otros."""

from collections import Counter

from django import template
from django.utils.text import get_text_list

from apps.content.models import Article, Poem

register = template.Library()

# En el orden en que se cuentan.
PIECE_MODELS = (Poem, Article)


def _in_words(pieces, one, many):
    """Las piezas de cada clase, contadas con `one` si es una sola y con `many` si son más, y unidas
    por «y»."""
    counts = Counter(type(piece) for piece in pieces)
    words = []
    for model in PIECE_MODELS:
        if count := counts[model]:
            singular, plural = model.piece_names
            words.append(
                one.format(name=singular) if count == 1 else many.format(count=count, name=plural)
            )
    return get_text_list(words, "y")


@register.filter
def is_poem(piece):
    return isinstance(piece, Poem)


@register.filter
def pieces_in_words(pieces):
    """«38 poemas y 1 texto»."""
    return _in_words(pieces, one="1 {name}", many="{count} {name}")


@register.filter
def every_piece_in_words(pieces):
    """Lo mismo con su artículo, para una frase: «los 38 poemas y el texto»."""
    return _in_words(pieces, one="el {name}", many="los {count} {name}")
