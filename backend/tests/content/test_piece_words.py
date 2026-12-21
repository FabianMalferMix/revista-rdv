"""Las piezas de un libro, contadas en palabras (apps/content/templatetags/piece_words.py): en los
avisos del panel y en los índices plegados de la ficha de una persona.
"""

import pytest

from apps.content.models import Article, Poem
from apps.content.templatetags.piece_words import every_piece_in_words, pieces_in_words


@pytest.mark.parametrize(
    "poems, texts, counted, every",
    [
        (1, 0, "1 poema", "el poema"),
        (38, 0, "38 poemas", "los 38 poemas"),
        (0, 1, "1 texto", "el texto"),
        (0, 2, "2 textos", "los 2 textos"),
        (38, 1, "38 poemas y 1 texto", "los 38 poemas y el texto"),
        (1, 2, "1 poema y 2 textos", "el poema y los 2 textos"),
        (0, 0, "", ""),
    ],
)
def test_the_pieces_are_counted_by_kind(poems, texts, counted, every):
    # Los textos, delante: los poemas se cuentan primero vengan como vengan.
    pieces = [Article() for _ in range(texts)] + [Poem() for _ in range(poems)]
    assert pieces_in_words(pieces) == counted
    assert every_piece_in_words(pieces) == every
