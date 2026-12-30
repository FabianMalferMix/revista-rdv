"""El HTML de autor se depura al mostrarlo, no solo al guardarlo.

Un cuerpo escrito sin pasar por `save()` (con `update()`, loaddata o una migración de datos) no
mete en la ficha ni scripts ni atributos de htmx: el filtro `authored_html` lo depura al pintarlo,
y su contenedor lleva `hx-disable`. Ninguna plantilla usa `|safe`: ese filtro es el único camino.
Lo que se saca de un cuerpo como texto, como la frase de la tarjeta de un texto en la portada,
se escapa al pintarlo.
"""

import re

import pytest
from bs4 import BeautifulSoup
from django.conf import settings
from django.urls import reverse

from apps.content.models import Article, Page
from tests.factories import publish

BACKEND_DIR = settings.BASE_DIR
HOSTILE = (
    "<p>Texto legítimo.</p><script>alert(1)</script>"
    '<div hx-post="/admin/auth/user/add/" hx-trigger="load">cebo</div>'
    '<a href="javascript:alert(1)" onclick="alert(1)">enlace</a>'
)


def _body(response):
    body = BeautifulSoup(response.content, "html.parser").select_one("div.body")
    assert body.has_attr("hx-disable")
    return body


def _assert_clean(body):
    assert "Texto legítimo." in body.get_text()
    assert body.select_one("script") is None
    assert not [
        tag for tag in body.find_all(True) if any(a.startswith(("hx-", "on")) for a in tag.attrs)
    ]
    assert all(not a["href"].startswith("javascript:") for a in body.select("a[href]"))


@pytest.mark.django_db
def test_a_text_body_written_without_save_is_cleaned_on_the_page(client):
    """El cuerpo hostil de un texto publicado, escrito sin `save()`, se pinta saneado en un
    contenedor con `hx-disable`, sin scripts, atributos `hx-` u `on…` ni enlaces `javascript:`: si
    no, abrir la ficha ejecutaría ese código con la sesión de quien la lee, también la del panel."""
    article = publish(Article.objects.create(slug="cuerpo", title="Cuerpo", body="<p>x</p>"))
    Article.objects.filter(pk=article.pk).update(body=HOSTILE)
    _assert_clean(_body(client.get(reverse("content:article_detail", args=["cuerpo"]))))


@pytest.mark.django_db
def test_a_page_body_written_without_save_is_cleaned_on_the_page(client):
    """El cuerpo hostil de una página publicada, escrito sin `save()`, también se pinta saneado en
    un contenedor con `hx-disable`: si no, abrir la página ejecutaría ese código con la sesión de
    quien la lee, también la del panel."""
    page = Page.objects.create(slug="aviso", title="Aviso", body="<p>x</p>", status="published")
    Page.objects.filter(pk=page.pk).update(body=HOSTILE)
    _assert_clean(_body(client.get(reverse("content:page_detail", args=["aviso"]))))


@pytest.mark.django_db
def test_the_quote_a_card_takes_from_a_body_reaches_the_home_escaped(client):
    """La tarjeta de un texto sin imagen lleva una frase sacada de su cuerpo, y al leerla se
    deshacen las entidades: el `&lt;script&gt;` que el editor guardó como texto vuelve a ser
    `<script>`. La frase llega a la portada escapada otra vez; si no, lo que escribió una persona
    sería código en la página que abre todo el que llega al sitio."""
    body = "<p>&lt;script&gt;alert(1)&lt;/script&gt; y sigue el texto</p>"
    publish(Article.objects.create(slug="frase", title="Frase", body=body))
    page = client.get(reverse("site:home")).content.decode()
    quote = BeautifulSoup(page, "html.parser").select_one(".home-obra .tarjeta-cita")
    assert quote.get_text() == "<script>alert(1)</script> y sigue el texto"  # control
    assert "<script>alert(1)</script>" not in page
    assert "&lt;script&gt;alert(1)&lt;/script&gt; y sigue el texto" in page


def test_no_template_marks_text_as_safe_by_hand():
    """Ninguna plantilla usa `|safe`, `|safeseq` ni `{% autoescape off %}`, así que `authored_html`
    es el único camino del HTML de autor a la página: con uno de ellos, una plantilla podría pintar
    sin sanear un texto que trae un script."""
    templates = [
        *BACKEND_DIR.glob("templates/**/*.html"),
        *BACKEND_DIR.glob("apps/*/templates/**/*.html"),
    ]
    assert len(templates) > 50
    unsafe = re.compile(r"\|\s*safe(seq)?\b|\{%\s*autoescape\s+off")
    offenders = [
        str(p.relative_to(BACKEND_DIR)) for p in templates if unsafe.search(p.read_text("utf-8"))
    ]
    assert offenders == []
