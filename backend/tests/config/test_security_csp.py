"""La política de seguridad de contenidos (config/csp.py), y el sitio que la cumple.

Toda respuesta lleva la política en vigor, no en modo de informe, con sus directivas; si la
respuesta ya trae una, se respeta. El nonce entra en la cabecera solo si la plantilla lo usa, es
el mismo en toda la respuesta, cambia en la siguiente y lo llevan los bloques JSON-LD. Los estilos
en línea se permiten solo en el panel, y los guiones en línea, nunca. htmx y TinyMCE se sirven
desde el propio sitio, y htmx no mete estilos en línea. Entre los estáticos, que la política no
cubre, no hay documentos navegables propios, y los que traen las apps (los SVG del panel) no
llevan guiones. La cabecera Permissions-Policy niega la geolocalización, la cámara, el micrófono y
el pago, salvo que la respuesta traiga la suya.
"""

import json
import re
from pathlib import Path

import pytest
from bs4 import BeautifulSoup
from django.conf import settings
from django.contrib.staticfiles import finders
from django.http import HttpResponse
from django.urls import path, reverse

from config import urls as site_urls
from config.staticfiles import STYLESHEETS, TINYMCE_DIR
from tests import css
from tests.factories import make_published_article

CSP = "Content-Security-Policy"
CSP_RO = "Content-Security-Policy-Report-Only"
# Lo que el navegador abre como documento, con sus guiones, si alguien navega a él.
NAVIGABLE = {".html", ".htm", ".xhtml", ".svg", ".xml"}
# Lo que ejecuta código en un documento: un elemento script, un atributo de evento (onload=…),
# una dirección javascript: y el HTML incrustado en un SVG, que puede llevar un marco con guiones.
SCRIPTING = re.compile(r"<script|\son[a-z]+\s*=|javascript:|<foreignObject", re.I)


def _own_policy(request):
    """Una respuesta que trae su propia política y su Permissions-Policy."""
    response = HttpResponse("ok")
    response[CSP] = "default-src 'none'"
    response["Permissions-Policy"] = "fullscreen=()"
    return response


# Las direcciones del sitio y una más, la de esa respuesta: @pytest.mark.urls(__name__).
urlpatterns = [path("politica-propia/", _own_policy), *site_urls.urlpatterns]


def _policy(response):
    """La política de la respuesta, directiva a directiva: {nombre: fuentes}."""
    return dict(part.split(" ", 1) for part in response[CSP].split("; "))


# ── La cabecera, en las respuestas ────────────────────────────


@pytest.mark.django_db
def test_sets_enforcing_header_by_default(client):
    """La portada lleva la política en vigor, no en modo de informe, que no bloquea nada. Con sus
    directivas, lo que se inyecte en la página no ejecuta guiones de otro origen ni en línea sin el
    nonce, no envía formularios a otro sitio, y ninguna página puede enmarcar la portada."""
    response = client.get(reverse("site:home"))
    assert response.status_code == 200
    assert CSP_RO not in response
    policy = _policy(response)
    for name, sources in [
        ("default-src", "'self'"),
        ("style-src", "'self'"),
        ("img-src", "'self' data:"),
        ("object-src", "'none'"),
        ("base-uri", "'self'"),
        ("form-action", "'self'"),
        ("frame-ancestors", "'none'"),
        ("frame-src", "'self' https://www.youtube-nocookie.com https://player.vimeo.com"),
    ]:
        assert policy[name] == sources, name
    # Los guiones, del sitio y con el nonce de la página (ver más abajo).
    assert policy["script-src"].startswith("'self' 'nonce-")


@pytest.mark.django_db
@pytest.mark.parametrize(
    "name", ["site:home", "content:text_archive", "site:search", "media:recording_index"]
)
def test_style_src_no_relaja_nada_en_el_sitio_publico(client, name):
    """El sitio público no tiene ni un atributo `style=` ni un bloque <style> —el CSS va
    en un fichero estático y el saneo nh3 descarta `style` del HTML autoral—, así que no
    hay motivo para permitir estilos en línea justo en las páginas que ve el público."""
    response = client.get(reverse(name))
    assert response.status_code == 200
    assert _policy(response)["style-src"] == "'self'"
    assert "'unsafe-inline'" not in response[CSP]


def test_style_src_se_relaja_solo_en_el_panel(admin_client):
    """El admin de Django y TinyMCE inyectan estilos en línea y no admiten nonce."""
    response = admin_client.get(reverse("admin:content_article_changelist"))
    assert response.status_code == 200
    policy = _policy(response)
    assert policy["style-src"] == "'self' 'unsafe-inline'"
    # Relajar los estilos no arrastra a los guiones.
    assert policy["script-src"] == "'self'"


@pytest.mark.django_db
@pytest.mark.parametrize("name", ["robots", "feed"])
def test_no_nonce_when_template_does_not_use_it(client, name):
    """El robots.txt y el feed no llevan guiones en línea: su cabecera no trae nonce. El control,
    una página que sí lo usa, es la ficha de un texto (abajo)."""
    response = client.get(reverse(name))
    assert response.status_code == 200
    assert _policy(response)["script-src"] == "'self'"


@pytest.mark.urls(__name__)
def test_does_not_override_upstream_policy(client):
    """Una respuesta que trae su propia política y su Permissions-Policy las conserva: el middleware
    no las pisa con las generales. Si las pisara, una vista que se protege más que el resto, como
    esta con `default-src 'none'`, quedaría con la política general, más permisiva."""
    response = client.get("/politica-propia/")
    assert response.status_code == 200
    assert response[CSP] == "default-src 'none'"
    assert response["Permissions-Policy"] == "fullscreen=()"


# ── Los estáticos, que la política no cubre ───────────────────


def test_no_hay_documentos_navegables_entre_los_estaticos():
    """Fija la suposición que justifica dejar el middleware CSP DESPUÉS de WhiteNoise.

    Los navegadores ignoran la CSP en subrecursos (css/js/imágenes) y solo la aplican a
    documentos, así que cubrir los estáticos solo valdría si alguno fuera navegable. Hoy
    no lo es. Si alguien añade un .html o .svg al árbol de estáticos, este test falla y
    obliga a reconsiderar el orden del middleware.
    """
    static = settings.BASE_DIR / "static"
    assert (static / STYLESHEETS[0]).is_file(), "control: se recorren los estáticos"
    navegables = [p.relative_to(static) for p in static.rglob("*") if p.suffix.lower() in NAVIGABLE]
    assert navegables == [], (
        f"hay documentos navegables en static/ ({navegables}): revisar si la CSP debe "
        "cubrir los estáticos moviendo el middleware por delante de WhiteNoise"
    )


def test_no_static_document_carries_scripts():
    """Caddy sirve /static/ desde STATIC_ROOT sin la CSP (infra/caddy/Caddyfile), así que un
    documento de los estáticos, abierto directamente, ejecutaría sus guiones en el origen del
    sitio. collectstatic copia allí lo que encuentran los finders, también lo de las apps: hoy,
    los únicos documentos son los iconos SVG del panel, que trae Django. Ninguno lleva un
    elemento `script`, un atributo de evento, una dirección `javascript:` ni HTML incrustado."""
    documents = {
        name: storage
        for finder in finders.get_finders()
        for name, storage in finder.list([])
        if Path(name).suffix.lower() in NAVIGABLE
    }
    assert "admin/img/icon-addlink.svg" in documents, "control: se recorren los del panel"
    # Control: el patrón reconoce cada forma en un icono como los del panel.
    icon = '<svg xmlns="http://www.w3.org/2000/svg"><path d="M0 0h9"/></svg>'
    assert not SCRIPTING.search(icon)
    for with_script in (
        icon.replace("<svg ", '<svg onload="alert(1)" '),
        icon.replace("</svg>", "<script>alert(1)</script></svg>"),
        icon.replace("<path ", '<a href="javascript:alert(1)"><path '),
        icon.replace("</svg>", "<foreignObject><div/></foreignObject></svg>"),
    ):
        assert SCRIPTING.search(with_script), with_script
    scripted = []
    for name, storage in sorted(documents.items()):
        with storage.open(name) as document:
            if SCRIPTING.search(document.read().decode("utf-8")):
                scripted.append(name)
    assert scripted == []


# ── El sitio que la cumple ────────────────────────────────────


@pytest.mark.django_db
def test_home_carries_csp_and_selfhosts_htmx(client):
    """La portada, con su política, carga htmx del propio sitio y no de un CDN: así `script-src` se
    queda en `'self'`, y el navegador de quien visita no se conecta a un tercero, que además podría
    cambiar el guion que corre en el sitio."""
    resp = client.get(reverse("site:home"))
    assert resp.status_code == 200
    assert CSP in resp
    assert b"unpkg.com" not in resp.content
    assert b"cdn.jsdelivr" not in resp.content
    assert b"vendor/htmx/htmx.min.js" in resp.content


@pytest.mark.django_db
def test_htmx_no_mete_estilos_en_linea_que_la_csp_bloquea(client):
    """Por defecto htmx mete sus estilos de indicador en un <style> en línea: la CSP lo bloquea
    y la consola avisa en cada página. Con `includeIndicatorStyles: false` no lo intenta, y sus
    reglas viven en componentes.css, también la del indicador que es el propio elemento marcado (el
    buscador lo nombra con hx-indicator, y sin ella el «…» no aparecería nunca)."""
    contenido = client.get(reverse("site:home")).content.decode()
    meta = re.search(r"<meta name=\"htmx-config\" content='([^']+)'>", contenido)
    assert meta and json.loads(meta.group(1)) == {"includeIndicatorStyles": False}
    assert contenido.index('name="htmx-config"') < contenido.index("vendor/htmx/htmx.min.js")
    indicador = css.rule((), ".htmx-request .htmx-indicator, .htmx-request.htmx-indicator")
    assert indicador["opacity"] == "1"


@pytest.mark.django_db
def test_article_detail_jsonld_carries_matching_nonce(client):
    """Los dos bloques JSON-LD de la ficha de un texto, el de todas las páginas y el suyo, llevan
    el nonce de la cabecera: el mismo en toda la respuesta, y otro en la siguiente."""
    article = make_published_article(slug="csp-art", title="Artículo CSP")
    url = reverse("content:article_detail", args=[article.slug])
    seen = []
    for _ in range(2):
        response = client.get(url)
        assert response.status_code == 200
        page = BeautifulSoup(response.content, "html.parser")
        blocks = page.select('script[type="application/ld+json"]')
        assert len(blocks) == 2
        (nonce,) = {block["nonce"] for block in blocks}
        assert _policy(response)["script-src"] == f"'self' 'nonce-{nonce}'"
        seen.append(nonce)
    assert seen[0] != seen[1]


def test_admin_article_add_selfhosts_tinymce(admin_client):
    """El editor del panel carga TinyMCE del propio sitio, no de un CDN, y la página lleva la
    política: en el panel, un guion ajeno correría con la sesión de quien edita y podría publicar o
    borrar en su nombre."""
    resp = admin_client.get(reverse("admin:content_article_add"))
    assert resp.status_code == 200
    assert f"{TINYMCE_DIR}tinymce.min.js".encode() in resp.content
    assert b"cdn.jsdelivr" not in resp.content
    assert CSP in resp  # el panel editorial también va protegido


@pytest.mark.django_db
def test_permissions_policy_header_is_restrictive(client):
    """Se emite una Permissions-Policy restrictiva en las respuestas."""
    resp = client.get(reverse("site:home"))
    pp = resp.get("Permissions-Policy", "")
    assert "geolocation=()" in pp
    assert "camera=()" in pp
    assert "microphone=()" in pp
    assert "payment=()" in pp
