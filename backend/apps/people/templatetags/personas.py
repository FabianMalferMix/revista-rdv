import re

from django import template
from django.utils.html import format_html, format_html_join

register = template.Library()

# Cuántas personas nombra una frase antes de contar a las demás.
NAMED = 3
# Una palabra que empieza con el sonido «i»: delante de ella, «y» pasa a «e» («Ana e Inés»). Si la
# «i» forma diptongo, como en «Iago», no cambia.
STARTS_WITH_I = re.compile(r"(h?[ií]|y)(?![aeiouáéíóú])", re.IGNORECASE)


@register.filter
def iniciales(nombre):
    """«Fernanda Soto» → «FS». La primera letra del primer nombre y la del último apellido.

    Para el monograma de quien todavía no tiene retrato. Una sola inicial dentro de un
    círculo es el avatar por defecto de cualquier aplicación de mensajería; dos letras
    ya son las de una persona.
    """
    palabras = str(nombre or "").split()
    if not palabras:
        return ""
    letras = palabras[0][:1] if len(palabras) == 1 else palabras[0][:1] + palabras[-1][:1]
    return letras.upper()


@register.simple_tag
def firmas_sin(personas, persona):
    """Las personas de la lista menos una: la firma propia en la ficha de quien firma.

    En la ficha de una integrante, cada fila de sus poemas y textos repetiría su nombre. Un
    texto a cuatro manos sigue nombrando a la otra persona. Las parciales de fila la llaman
    con la persona de la ficha, o con None donde no hay ninguna.
    """
    if not persona:
        return list(personas)
    return [p for p in personas if p.pk != getattr(persona, "pk", None)]


@register.simple_tag
def people_names(people, link=True):
    """Los nombres de `people` en una frase: «Ana Rojas, Beto Soto e Inés Paz». De más de cuatro
    personas nombra a tres y cuenta a las demás: en una antología pueden ser veinte.

    Con `link`, cada nombre lleva a la ficha de quien la tiene; las personas llegan entonces con
    `has_page` (`Contributor.objects.with_page()`)."""
    people = list(people)
    # Contar a una sola costaría lo mismo que nombrarla.
    named = people if len(people) <= NAMED + 1 else people[:NAMED]
    names = [
        format_html('<a href="{}">{}</a>', person.get_absolute_url(), person.display_name)
        if link and person.has_page
        else person.display_name
        for person in named
    ]
    if len(named) < len(people):
        names.append(f"{len(people) - len(named)} más")
        conjunction = "y"
    else:
        conjunction = "e" if named and STARTS_WITH_I.match(named[-1].display_name) else "y"
    if len(names) < 2:
        return format_html_join("", "{}", ((name,) for name in names))
    first = format_html_join(", ", "{}", ((name,) for name in names[:-1]))
    return format_html("{} {} {}", first, conjunction, names[-1])


@register.inclusion_tag("partials/_retrato.html")
def portrait(person, sizes, byline=False, duotone=False, lazy=True, decorative=False):
    """El retrato de `person` o, sin foto, su monograma en la misma caja. `byline` es el retrato
    pequeño junto a una firma (`.firma-retrato`) en vez de la caja 4:5 (`.retrato`); `duotone`
    lo imprime a una tinta hasta que se señala (`.riso-duo`). `sizes`, `lazy` y `decorative` son
    los de `responsive_img`."""
    return {
        "persona": person,
        "sizes": sizes,
        "caja": "firma-retrato" if byline else "retrato",
        "monograma": "firma-monograma" if byline else "monograma",
        "duotone": duotone,
        "lazy": lazy,
        "decorative": decorative,
    }
