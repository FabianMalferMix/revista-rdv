"""El título de un texto o de un poema fuera de su libro: con el del libro al lado."""

from django import template
from django.utils.html import format_html

from apps.content.models import BOOK_SEPARATOR

register = template.Library()


@register.simple_tag
def piece_title(piece):
    """El título de la pieza y, si va en un libro, el del libro al lado, en una letra más ligera
    (`.titulo-libro`): «IV · Nombre del libro». Es `title_with_book` con marcado. La pieza llega
    con su libro (`with_book()`), sin otra consulta."""
    if piece.edition_id is None:
        return piece.title
    return format_html(
        '{}<span class="titulo-libro">{}{}</span>', piece.title, BOOK_SEPARATOR, piece.edition.title
    )
