"""El índice de un libro en su ficha del panel, armado por tramos."""

from collections import Counter
from itertools import groupby

from django import template

register = template.Library()


@register.filter
def book_index(pieces):
    """Las piezas de un libro, en su orden de lectura, en tramos: las seguidas que van bajo una
    misma parte, o sin parte. Cada parte se nombra donde empieza su tramo, así que una parte cuyas
    piezas no van seguidas se nombra más de una vez: `split_parts` las dice, para avisarlo.

    Cada pieza lleva su clase, «poema» o «texto» (`piece_names`), que la plantilla no puede leer
    de una tupla.
    """
    stretches = [
        {
            "part": part,
            "pieces": [{"piece": piece, "kind": piece.piece_names[0]} for piece in group],
        }
        for part, group in groupby(pieces, key=lambda piece: piece.part)
    ]
    count = Counter(stretch["part"] for stretch in stretches if stretch["part"] is not None)
    return {
        "stretches": stretches,
        "split_parts": [part for part, times in count.items() if times > 1],
    }
