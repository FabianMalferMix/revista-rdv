"""La etiqueta `people_names` (apps/people/templatetags/personas.py): los nombres de varias personas
en una frase, como en «con Ana Rojas, Beto Soto e Inés Paz».
"""

import pytest

from apps.people.models import Contributor
from apps.people.templatetags.personas import people_names


def _people(*names, has_page=True):
    people = [Contributor(slug=f"persona-{n}", display_name=name) for n, name in enumerate(names)]
    for person in people:
        person.has_page = has_page  # como en `Contributor.objects.with_page()`
    return people


@pytest.mark.parametrize(
    "names, sentence",
    [
        ([], ""),
        (["Ana"], "Ana"),
        (["Ana", "Beto"], "Ana y Beto"),
        (["Ana", "Beto", "Carla"], "Ana, Beto y Carla"),
        # Hasta cuatro se nombran; de más, tres, y las demás se cuentan.
        (["Ana", "Beto", "Carla", "Dora"], "Ana, Beto, Carla y Dora"),
        (["Ana", "Beto", "Carla", "Dora", "Eva"], "Ana, Beto, Carla y 2 más"),
        # «y» pasa a «e» ante el sonido «i», salvo en un diptongo o si la «y» es consonante.
        (["Ana", "Inés"], "Ana e Inés"),
        (["Ana", "íñigo"], "Ana e íñigo"),
        (["Ana", "Hilda"], "Ana e Hilda"),
        (["Ana", "Yves"], "Ana e Yves"),
        (["Ana", "Iago"], "Ana y Iago"),
        (["Ana", "Yolanda"], "Ana y Yolanda"),
        (["Ana", "Beto", "Inés", "Ida", "Iris"], "Ana, Beto, Inés y 2 más"),
    ],
)
def test_the_names_read_as_a_sentence(names, sentence):
    assert people_names(_people(*names), link=False) == sentence


def test_each_name_leads_to_the_page_of_who_has_one():
    ana, beto = _people("Ana", "Beto")
    beto.has_page = False
    assert people_names([ana, beto]) == f'<a href="{ana.get_absolute_url()}">Ana</a> y Beto'


@pytest.mark.parametrize("has_page", [True, False])
def test_a_name_is_escaped(has_page):
    """El nombre lo escribe una persona en el panel."""
    names = people_names(_people("<b>Ana</b>", "Beto", has_page=has_page))
    assert "&lt;b&gt;Ana&lt;/b&gt;" in names and "<b>" not in names
