"""Los reproductores externos no contactan con terceros sin permiso.

El iframe de YouTube o Vimeo no se inserta hasta que la persona pulsa: cargado con la página,
el proveedor recibiría la IP y el agente de usuario de quien la abre sin que haya pulsado nada.
Lo que le llega tras el clic (la orden de sonar y solo el origen del sitio, no la dirección de la
página) lo comprueba en un navegador la prueba de humo, `tools/ux/browser-smoke.js`.
"""

import re
from datetime import date
from urllib.parse import parse_qs, unquote, urlsplit

import pytest
from bs4 import BeautifulSoup
from django.conf import settings
from django.template import Context, Template
from django.urls import reverse
from django.utils import timezone

from apps.media.models import Recording
from apps.media.templatetags.embeds import embed_provider, embed_src
from apps.showcase.models import SiteProfile
from tests.factories import make_event, make_image, soup

pytestmark = pytest.mark.django_db

YOUTUBE = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
VIMEO = "https://vimeo.com/123456789"


def _render(recording):
    plantilla = Template('{% include "media/partials/_player.html" %}')
    return plantilla.render(Context({"r": recording}))


def _recording(embed_url=YOUTUBE, **extra):
    datos = {
        "slug": "registro",
        "title": "Recital",
        "kind": Recording.Kind.VIDEO,
        "embed_url": embed_url,
        "published": True,
    }
    datos.update(extra)
    return Recording.objects.create(**datos)


def _aviso(html):
    """El texto del aviso que acompaña al botón, sin el enlace de `<noscript>`, que nombra al
    proveedor por su cuenta."""
    aviso = BeautifulSoup(html, "html.parser").select_one(".embed-note > span")
    return aviso.get_text(" ", strip=True)


def _iframes(html):
    """Iframes REALES del documento. No basta buscar la URL como subcadena: viaja en un
    atributo `data-`, que el navegador nunca descarga por su cuenta."""
    return BeautifulSoup(html, "html.parser").find_all("iframe")


def test_el_reproductor_no_trae_iframe_de_entrada():
    """El reproductor llega sin iframe: la dirección del proveedor espera en `data-embed-src`, que
    el navegador no descarga. Con el iframe en la página, YouTube recibiría la IP y el agente de
    usuario de quien la abre sin que haya pulsado nada."""
    html = _render(_recording())
    assert _iframes(html) == [], "el iframe se carga sin que nadie lo pida"
    assert "data-embed-src" in html


def test_el_reproductor_ofrece_el_boton_y_avisa_del_tercero():
    """La placa ofrece el botón de reproducir y nombra al proveedor con el que se conectará: pulsar
    es el permiso, y solo vale si quien pulsa sabe a quién le llegará su visita."""
    html = _render(_recording())
    assert "embed-play" in html
    assert "data-embed-src" in html
    assert "YouTube" in _aviso(html), "el aviso no dice a qué proveedor se conectará"


def test_reconoce_vimeo_como_proveedor():
    """Un registro de Vimeo también avisa a quién se conectará: la placa nombra a Vimeo, y el
    reproductor no trae ningún iframe que lo contacte antes del clic."""
    html = _render(_recording(embed_url=VIMEO))
    assert "Vimeo" in _aviso(html), "el aviso no dice a qué proveedor se conectará"
    assert "<iframe" not in html


def test_sin_javascript_queda_un_enlace_al_proveedor():
    """Degradación: sin JS no hay reproductor, pero sí una salida explícita."""
    html = _render(_recording())
    assert "<noscript>" in html
    assert YOUTUBE in html


def test_la_portada_no_contacta_con_terceros(client):
    """La portada, la página más visitada, no reproduce: la tirada presenta el registro y lleva
    a su ficha, donde está el click-to-play."""
    rec = _recording(featured=True)
    perfil = SiteProfile.load()
    perfil.featured_recording = rec
    perfil.save(update_fields=["featured_recording"])

    resp = client.get(reverse("site:home"))
    assert resp.status_code == 200
    assert _iframes(resp.content) == [], "la portada incrusta un tercero sin permiso"
    assert b"embed-play" not in resp.content and b"data-embed-src" not in resp.content
    assert rec.get_absolute_url().encode() in resp.content


def test_la_ficha_del_registro_tampoco(client):
    """La ficha del registro, donde está el reproductor, tampoco trae el iframe con la página:
    ofrece el botón, y el proveedor solo recibe la visita de quien lo pulsa."""
    rec = _recording()
    resp = client.get(reverse("media:recording_detail", args=[rec.slug]))
    assert resp.status_code == 200
    assert _iframes(resp.content) == []
    assert b"embed-play" in resp.content


def test_the_vimeo_player_does_not_follow_the_session(client):
    """La placa le pide a Vimeo su reproductor con `dnt=1`: sin sus cookies ni sus estadísticas
    de quien lo ve. Es la dirección que embeds.js carga al pulsar."""
    rec = _recording(embed_url=VIMEO)
    placa = soup(client, reverse("media:recording_detail", args=[rec.slug])).select_one(
        ".player-consent"
    )
    src = urlsplit(placa["data-embed-src"])
    assert (src.netloc, src.path) == ("player.vimeo.com", "/video/123456789")
    assert parse_qs(src.query) == {"dnt": ["1"]}


def test_the_note_links_to_the_players_section_of_the_cookies_policy(client, legal_pages):
    """El aviso de la placa lleva a la sección de la política de cookies que cuenta qué recibe el
    proveedor. Su titular no tiene `id`: el enlace llega a él con un fragmento de texto, que el
    navegador solo sigue si dice, letra por letra, un titular de la página servida. Lo que pasa
    al pulsarlo (no se carga el reproductor) lo comprueba la prueba de humo."""
    rec = _recording()
    note = soup(client, reverse("media:recording_detail", args=[rec.slug])).select_one(
        ".player-consent .embed-note"
    )
    links = [a for a in note.find_all("a") if a.find_parent("noscript") is None]
    assert len(links) == 1, "el aviso no enlaza a la política de cookies"
    link = links[0]
    # Lo que se ve, y lo que oye el lector de pantalla: el nombre empieza por lo que se ve.
    assert link.contents[0] == "podrá registrar tu visita"
    assert link.get_text() == "podrá registrar tu visita (política de cookies)"

    target = urlsplit(link["href"])
    assert target.path == reverse("content:page_detail", args=["cookies"])
    directive, _, text = target.fragment.partition("=")
    assert directive == ":~:text"
    # La coma, el guion y el ampersand separan las partes del fragmento: el texto va sin ellos.
    assert not re.search(r"[,&-]", text), f"el fragmento «{text}» no va codificado entero"
    policy = soup(client, target.path)
    headings = [h2.get_text() for h2 in policy.select("article .body h2")]
    assert len(headings) > 1, "la política de cookies no tiene secciones entre las que elegir"
    assert unquote(text) in headings, f"«{unquote(text)}» no es ningún titular de {headings}"


def test_the_filters_resolve_the_player_and_its_provider():
    """La dirección del reproductor se calcula aunque el iframe espere al clic: se difiere su
    uso, no se pierde."""
    assert embed_src(YOUTUBE) == "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ"
    assert embed_src(VIMEO) == "https://player.vimeo.com/video/123456789?dnt=1"
    assert embed_src("https://bandcamp.com/track/x") == ""
    assert embed_src("") == ""
    assert embed_provider(YOUTUBE) == "YouTube"
    assert embed_provider(VIMEO) == "Vimeo"
    assert embed_provider("https://example.com/x") == ""
    assert embed_provider("") == ""


@pytest.mark.parametrize(
    ("recorded_on", "line"),
    [(date(2026, 3, 14), "14 Mar 2026 · Recital de prueba"), (None, "Recital de prueba")],
)
def test_la_ficha_sin_fecha_no_abre_con_un_separador_suelto(client, recorded_on, line):
    """El · separa la fecha y el evento, y sin fecha no encabeza la línea: `recorded_on` es
    opcional."""
    registro = _recording(recorded_on=recorded_on, event=make_event(title="Recital de prueba"))
    meta = soup(client, registro.get_absolute_url()).select_one("header p.meta")
    assert " ".join(meta.get_text().split()) == line


# ── La placa nunca está vacía ─────────────────────────────────────────────


def test_con_poster_la_placa_lo_ensena_y_es_propio():
    """El póster es una imagen del sitio, nunca la miniatura del proveedor: esa conectaría
    con YouTube antes del clic. Es decorativo: el título ya está en la página."""
    placa = BeautifulSoup(
        _render(_recording(poster=make_image("cartel", alt="Cartel del recital", size=(64, 36)))),
        "html.parser",
    ).select_one(".player-consent")
    imagen = placa.select_one(".riso-duo img")
    assert imagen is not None, "la placa con póster no lo enseña"
    assert imagen["src"].startswith(settings.MEDIA_URL)
    assert imagen["alt"] == ""
    assert placa.select_one(".rec-caratula") is None
    assert "ytimg" not in str(placa) and "youtube.com/vi" not in str(placa)


def test_sin_poster_la_placa_lleva_su_caratula():
    """Sin póster, la placa no queda vacía: lleva la carátula del sitio, con el título y un rótulo
    que dice qué es, de qué y de cuándo; sin ella, sería un recuadro que no dice qué registro es. Es
    un adorno que el lector de pantalla no lee: el título ya está en la página."""
    evento = make_event(title="Recital de la placa")
    placa = BeautifulSoup(
        _render(_recording(title="Lectura sin cartel", event=evento)), "html.parser"
    ).select_one(".player-consent")
    caratula = placa.select_one(".rec-caratula")
    assert caratula is not None, "una placa azul vacía no dice qué registro es"
    assert caratula.select_one(".rec-caratula-titulo").get_text() == "Lectura sin cartel"
    # Sin fecha de grabación, el año sale de su evento.
    anio = timezone.localtime(evento.starts_at).year
    assert caratula.select_one(".rotulo").get_text() == f"Video · Recital · {anio}"
    assert caratula["aria-hidden"] == "true", "el título ya se lee en la página"
    # Sin póster, la placa tampoco pide la miniatura del proveedor, que conectaría con él antes
    # del clic.
    propias = (settings.MEDIA_URL, settings.STATIC_URL)
    ajenas = [
        img.get("src")
        for img in placa.find_all("img")
        if not img.get("src", "").startswith(propias)
    ]
    assert ajenas == [], "la placa sin póster pide una imagen de fuera del sitio"
    assert "ytimg" not in str(placa) and "vimeocdn" not in str(placa)


def test_el_boton_de_reproducir_se_llama_como_el_registro():
    """El botón es un cuadrado con un triángulo: su nombre va en texto oculto."""
    boton = BeautifulSoup(_render(_recording(title="Recital")), "html.parser").select_one(
        ".embed-play"
    )
    assert boton.get_text(strip=True) == "Reproducir «Recital»"
    assert boton.select_one(".sr-only") is not None
