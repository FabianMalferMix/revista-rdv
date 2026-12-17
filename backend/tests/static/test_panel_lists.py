"""Las listas del panel caben en su caja: admin/lists.css y admin/lists.js las acomodan, en cada
página del panel (templates/admin/base_site.html).

Lo que se ve lo mira la prueba de humo en el navegador (tools/ux/browser-smoke.js): a 951 px,
cada lista cabe, con el menú cerrado de inicio y el filtro arriba, y a 1440, con el menú abierto
y el filtro al lado; y una tabla que cabe sin partir sus títulos y sus fechas no los parte. Aquí,
lo que eso supone: el orden en que llegan la hoja y el guion, y el corte desde el que rige la
hoja, que es donde termina el panel del teléfono de Django.
"""

import re
from pathlib import Path

import pytest
from django.contrib.staticfiles import finders
from django.templatetags.static import static
from django.urls import reverse

from tests import css
from tests.factories import soup

SHEET = "admin/lists.css"
SCRIPT = "admin/lists.js"
MIN_WIDTH = re.compile(r"\(min-width:(\d+)px\)")
MAX_WIDTH = re.compile(r"\(max-width:(\d+)px\)")


def _sheet(path):
    """La hoja de static/ con esa ruta, la del proyecto o la de Django, analizada."""
    return css.Stylesheet((path, Path(finders.find(path)).read_text(encoding="utf-8")))


def _phone_up_to(path, selector, name, value):
    """El ancho hasta el que una hoja de Django pinta el teléfono: el `max-width` de la consulta
    donde le da a ese selector esa declaración."""
    cuts = {
        int(cut)
        for rule in _sheet(path).rules
        if selector in rule.selectors and rule.get(name) == value
        for at_rule in rule.context
        for cut in MAX_WIDTH.findall(at_rule)
    }
    assert len(cuts) == 1, (
        f"{path}: «{selector} {{{name}: {value}}}» en {cuts or 'ninguna consulta'}"
    )
    return cuts.pop()


def test_the_sheet_rules_where_django_s_phone_panel_ends():
    """Por debajo del corte, Django esconde el menú y pone el filtro bajo la tabla, y así se
    queda. Cada regla de la hoja rige desde el píxel siguiente."""
    menu = _phone_up_to("admin/css/nav_sidebar.css", "#nav-sidebar", "display", "none")
    stacked = _phone_up_to("admin/css/responsive.css", "#changelist", "flex-direction", "column")
    assert menu == stacked
    rules = _sheet(SHEET).rules
    starts = [
        [int(width) for at_rule in rule.context for width in MIN_WIDTH.findall(at_rule)]
        for rule in rules
    ]
    assert rules and all(start == [menu + 1] for start in starts), (menu, starts)


@pytest.mark.django_db
@pytest.mark.parametrize(
    "page", ["admin:index", "admin:content_poem_changelist", "admin:content_poem_add"]
)
def test_each_panel_page_loads_the_sheet_after_django_s_and_the_script_before_django_s_menu(
    client, editor, page
):
    """La hoja llega tras todas las de Django: a igual especificidad, gana. El guion, tras la
    hoja, que le dice si la ventana es estrecha, y sin diferir: corre antes que el del menú de
    Django, que se difiere, y le deja dicho cómo empieza el menú antes de que lo lea."""
    client.force_login(editor)
    head = soup(client, reverse(page)).head
    loaded = [
        tag.get("href") or tag.get("src")
        for tag in head.select('link[rel="stylesheet"], script[src]')
    ]
    django_sheets = [i for i, url in enumerate(loaded) if url.startswith(static("admin/css/"))]
    assert django_sheets and static("admin/css/responsive.css") in loaded
    assert loaded.index(static(SHEET)) > max(django_sheets)
    assert loaded.index(static(SCRIPT)) > loaded.index(static(SHEET))
    scripts = {script["src"]: script.attrs for script in head.select("script[src]")}
    assert not {"defer", "async", "type"} & set(scripts[static(SCRIPT)])
    assert "defer" in scripts[static("admin/js/nav_sidebar.js")]
