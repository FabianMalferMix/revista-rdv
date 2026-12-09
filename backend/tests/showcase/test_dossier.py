"""El dossier, el kit de prensa: una página que reúne lo vivo del sitio (el colectivo, sus
integrantes, la trayectoria por años, las publicaciones, la prensa, los aliados, las cifras y la
ficha de contacto) y se imprime: el botón de imprimir solo aparece con JavaScript, y las imágenes
salen en el papel. Con el PDF maquetado, la página y el botón de la portada lo descargan; sin él,
el botón abre la página. Sus consultas no crecen con lo que reúne."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.agenda.models import Event, Milestone
from apps.content.models import EditorialStatus
from apps.people.models import Contributor
from apps.reviews.models import Publisher
from apps.showcase.models import Partner, PressMention, Publication, SiteProfile, SiteSocialLink
from tests.factories import make_article, make_event, make_image, make_publication, soup

pytestmark = pytest.mark.django_db

SANTIAGO = ZoneInfo("America/Santiago")


@pytest.fixture
def profile(db):
    p = SiteProfile.load()
    p.name = "Colectivo Prueba"
    p.tagline = "Poesía que camina."
    p.manifesto = "Somos un colectivo dedicado a la palabra."
    p.booking_email = "gestion@example.com"
    p.founded_year = 2019
    p.save()
    return p


def test_dossier_aggregates_everything(client, profile):
    Contributor.objects.create(
        slug="poeta-dossier",
        display_name="Poeta Dossier",
        is_member=True,
        short_bio="Escribe y gestiona.",
    )
    Publication.objects.create(
        slug="pub-dossier", title="Plaquette Dossier", published=True, year=2022
    )
    PressMention.objects.create(title="n", outlet="Medio Dossier", quote="Notables.")
    Partner.objects.create(name="Fondo Dossier")

    resp = client.get(reverse("showcase:dossier"))
    assert resp.status_code == 200
    for fragment in [
        b"Colectivo Prueba",
        b"Somos un colectivo dedicado a la palabra.",
        b"Poeta Dossier",
        b"Plaquette Dossier",
        b"Notables.",
        b"Fondo Dossier",
        b"gestion@example.com",
        b"data-print",  # botón de impresión (el handler vive en dossier.js, sin inline)
    ]:
        assert fragment in resp.content

    # El botón de imprimir no usa un handler inline, que la CSP bloquearía.
    assert b"onclick" not in resp.content
    assert b"js/dossier.js" in resp.content


def test_home_cta_links_to_dossier_page_without_pdf(client, profile):
    """Sin PDF el botón abre la página del dossier, y lo dice: «Ver», no «Descargar»."""
    resp = client.get(reverse("site:home"))
    assert b"Ver el dossier" in resp.content
    assert b"Descargar dossier" not in resp.content, "promete una descarga que no ocurre"
    assert reverse("showcase:dossier").encode() in resp.content
    # «Escríbenos», con el correo de gestión: el mismo que el pie.
    assert b'href="mailto:gestion@example.com">Escr\xc3\xadbenos' in resp.content


def test_home_cta_descarga_el_pdf_cuando_existe(client, profile):
    """Con PDF maquetado el botón sí descarga, y enlaza a la dirección fija del dossier."""
    profile.dossier_pdf.name = "dossier/kit-de-prensa.pdf"
    profile.save()
    html = client.get(reverse("site:home")).content.decode()
    assert f'href="{reverse("showcase:dossier_pdf")}">Descargar dossier (PDF)' in html
    assert "Ver el dossier" not in html


def test_dossier_page_offers_pdf_download_when_uploaded(client, profile):
    profile.dossier_pdf = SimpleUploadedFile("dossier2.pdf", b"%PDF-1.4 fake")
    profile.save()
    resp = client.get(reverse("showcase:dossier"))
    assert (
        f'href="{reverse("showcase:dossier_pdf")}">Descargar PDF maquetado'.encode() in resp.content
    )


# ── El dossier como kit de prensa ─────────────────────────────────────────


def test_el_titulo_dice_que_es_el_dossier(client, profile):
    """La barra, el pie y el botón de la cabecera llaman a la página «Dossier»: la cejilla lo
    dice sobre el nombre del colectivo, y el botón de imprimir va después del título."""
    cabeza = soup(client, reverse("showcase:dossier")).select_one(".dossier-head")
    assert cabeza.select_one(".kicker").get_text() == "Dossier · kit de prensa"
    assert cabeza.h1.get_text() == "Colectivo Prueba"
    assert [e.name for e in cabeza.find_all(["h1", "button"])] == ["h1", "button"]


def test_the_print_button_arrives_hidden(client, profile):
    """Sin JavaScript no haría nada: llega oculto. Que dossier.js lo enseñe y que abra el diálogo
    de impresión lo ve la prueba de humo, en el navegador (tools/ux/browser-smoke.js)."""
    button = soup(client, reverse("showcase:dossier")).select_one("button[data-print]")
    assert button is not None, "control: el dossier lleva su botón de imprimir"
    assert button.has_attr("hidden")


def test_la_trayectoria_es_una_sola_y_va_de_lo_mas_reciente_a_lo_mas_antiguo(client, profile):
    """La trayectoria es una sola lista, por años y del más reciente al más antiguo, con los
    hitos, las publicaciones y los eventos de cada uno: en dos listas seguidas, los años
    saldrían desordenados (2022, 2019, 2026, 2025). Una publicación sin año no tiene dónde
    ir."""
    Milestone.objects.create(year=2019, title="Fundación")
    Milestone.objects.create(year=2022, title="Primera plaquette")
    make_publication(slug="libro", title="Un libro", year=2024)
    make_publication(slug="sin-anio", title="Sin año", year=None)
    make_event(
        slug="recital", title="Recital", starts_at=datetime(2026, 1, 15, 20, tzinfo=SANTIAGO)
    )
    make_event(
        slug="festival",
        title="Festival",
        type=Event.Type.FESTIVAL,
        starts_at=datetime(2025, 9, 30, 20, tzinfo=SANTIAGO),
        is_external=True,
        host="Festival de Poesía Joven",
        city="Valparaíso",
    )
    sopa = soup(client, reverse("showcase:dossier"))
    anios = [int(h3.get_text()) for h3 in sopa.select(".cronologia-anio > h3")]
    assert anios == [2026, 2025, 2024, 2022, 2019]
    filas = {
        li.select_one(".cronologia-titulo").get_text(strip=True): li
        for li in sopa.select(".cronologia-filas > li")
    }
    assert set(filas) == {"Recital", "Festival", "Un libro", "Primera plaquette", "Fundación"}
    festival = filas["Festival"]
    assert festival.select_one(".rotulo").get_text() == "Festival"
    assert festival.select_one(".meta").get_text() == "Festival de Poesía Joven · Valparaíso"
    assert filas["Un libro"].select_one(".rotulo").get_text() == "Plaquette"
    assert filas["Fundación"].select_one(".rotulo").get_text() == "Hito"
    assert filas["Fundación"].a is None, "un hito no lleva a ninguna parte"
    assert "Sin año" in sopa.select_one(".dossier-publicaciones").get_text()


def test_la_ficha_reune_los_datos_del_colectivo(client, profile, settings):
    """Fundado, lugar, contacto, Instagram, sitio y la fecha de la última publicación: lo
    que un programador copia en su ficha. El correo es el mismo del pie y de la portada."""
    settings.SITE_URL = "https://revista.example.org"
    profile.location = "Valparaíso"
    profile.save()
    SiteSocialLink.objects.create(
        profile=profile, platform="Instagram", url="https://www.instagram.com/colectivo.prueba/"
    )
    make_article(
        status=EditorialStatus.PUBLISHED, published_at=datetime(2026, 3, 5, 12, tzinfo=SANTIAGO)
    )
    sopa = soup(client, reverse("showcase:dossier"))
    datos = {
        div.dt.get_text(): div.dd for div in sopa.select(".dossier-ficha .dossier-datos > div")
    }
    assert list(datos) == ["Fundado", "Lugar", "Contacto", "Instagram", "Sitio", "Actualizado"]
    assert datos["Fundado"].get_text() == "2019"
    assert datos["Lugar"].get_text() == "Valparaíso"
    assert datos["Contacto"].a["href"] == "mailto:gestion@example.com"
    assert datos["Instagram"].a.get_text() == "@colectivo.prueba"
    # El dominio del sitio, no el Host con que se abrió la página.
    assert datos["Sitio"].get_text() == "revista.example.org"
    assert datos["Actualizado"].get_text() == "el 5 de marzo de 2026"
    contacto = sopa.select_one("#contacto")
    assert contacto.select_one('a[href="mailto:gestion@example.com"]') is not None
    assert contacto.select_one('a[href="https://www.instagram.com/colectivo.prueba/"]') is not None


def test_las_cifras_nombran_integrantes_y_festivales(client, profile):
    """Las cifras que busca un jurado, con el nombre de cada una. Sin ferias, la de
    ferias no aparece: un cero no dice nada."""
    for n in range(3):
        Contributor.objects.create(slug=f"i{n}", display_name=f"Integrante {n}", is_member=True)
    make_event(
        slug="fest", type=Event.Type.FESTIVAL, starts_at=datetime(2025, 9, 30, 20, tzinfo=SANTIAGO)
    )
    cifras = {
        " ".join(li.get_text().split())
        for li in soup(client, reverse("showcase:dossier")).select(".dossier-cifras li")
    }
    assert {"3 integrantes", "1 actividad", "1 festival"} <= cifras
    assert not [c for c in cifras if "feria" in c]


def test_retratos_cubiertas_y_logos_salen_al_imprimir(client, profile):
    """Una imagen diferida que el navegador aún no ha pedido sale en blanco al imprimir: las
    del dossier se piden con la página. Cada una acompaña a un nombre ya escrito, así que
    un lector de pantalla no la lee."""
    Contributor.objects.create(
        slug="con-foto", display_name="Con Foto", is_member=True, photo=make_image("retrato")
    )
    make_publication(slug="con-cubierta", title="Con cubierta", cover=make_image("cubierta"))
    Partner.objects.create(name="Con logo", logo=make_image("logo"))
    sopa = soup(client, reverse("showcase:dossier"))
    for selector in (".dossier-integrante img", ".dossier-publicacion img", ".dossier-aliados img"):
        imagen = sopa.select_one(selector)
        assert imagen is not None, f"falta {selector}"
        assert not imagen.has_attr("loading"), f"{selector} espera a que se baje hasta ella"
        assert imagen["alt"] == ""


def test_el_dossier_cuesta_lo_mismo_con_una_pieza_que_con_muchas(client, profile):
    """Retratos, cubiertas, editoriales y logos vienen en la consulta de su lista: con
    cuatro integrantes, publicaciones, aliados, hitos, eventos y citas, las mismas
    consultas que con una de cada."""

    def sembrar(n):
        Contributor.objects.create(
            slug=f"m{n}", display_name=f"Integrante {n}", is_member=True, photo=make_image(f"r{n}")
        )
        editorial = Publisher.objects.create(slug=f"ed{n}", name=f"Editorial {n}")
        make_publication(
            slug=f"p{n}", title=f"Pub {n}", cover=make_image(f"c{n}"), publisher=editorial
        )
        Partner.objects.create(name=f"Aliado {n}", logo=make_image(f"l{n}"))
        Milestone.objects.create(year=2020 + n, title=f"Hito {n}")
        make_event(slug=f"e{n}", starts_at=timezone.now() - timedelta(days=10 + n))
        PressMention.objects.create(title="t", outlet=f"Medio {n}", quote="Cita.")

    url = reverse("showcase:dossier")
    sembrar(0)
    client.get(url)  # en caliente: el perfil ya existe
    with CaptureQueriesContext(connection) as una:
        client.get(url)
    for n in (1, 2, 3):
        sembrar(n)
    with CaptureQueriesContext(connection) as cuatro:
        client.get(url)
    assert len(cuatro) == len(una), "una consulta más por pieza"
