"""Lo vendorizado es exactamente lo que dice su manifiesto.

htmx y TinyMCE se sirven auto-hospedados para que la CSP pueda limitar `script-src` a `'self'`,
y quedan fuera del radar de pip-audit y trivy. `static/vendor/manifest.json` dice qué hay: el
paquete de npm, la versión, la integridad del paquete y el sha256 de cada archivo
(`tools/vendor/update.py` lo escribe y lo comprueba contra npm). Estas pruebas atan el árbol al
manifiesto, la versión que llevan dentro las librerías a la declarada (y la de DOMPurify, que
va dentro de TinyMCE, a la que dice VERSIONS.md), los plugins que pide el editor a sus
archivos, su clave de licencia a la licencia del paquete, la URL de TinyMCE a su versión y
`package.json`, que vigila Dependabot, a las mismas versiones.
"""

import hashlib
import json
import re

from django.conf import settings

from apps.content.admin import RichTextWidget
from config.staticfiles import TINYMCE_DIR

STATIC = settings.BASE_DIR / "static"
VENDOR = STATIC / "vendor"
MANIFEST = json.loads((VENDOR / "manifest.json").read_text("utf-8"))
NOT_VENDORED = {"VERSIONS.md", "manifest.json", "package.json"}


def _target(lib):
    return lib["target"].format(version=lib["version"])


def test_the_tree_is_exactly_the_manifest():
    """`static/vendor` tiene exactamente los archivos del manifiesto, ni uno más ni uno menos, cada
    uno con su sha256: si no, un archivo cambiado o añadido a mano se serviría desde el propio
    origen, que la CSP deja pasar, sin la verificación contra npm."""
    declared = {
        _target(lib) + relative: sha
        for lib in MANIFEST.values()
        for relative, sha in lib["files"].items()
    }
    present = {
        str(path.relative_to(VENDOR)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in VENDOR.rglob("*")
        if path.is_file() and path.name not in NOT_VENDORED
    }
    assert sorted(present) == sorted(declared), "sobra o falta un archivo en static/vendor"
    assert [p for p, sha in present.items() if declared[p] != sha] == []


def test_the_declared_versions_are_the_ones_inside_the_bundles():
    """La versión que el manifiesto declara de htmx y de TinyMCE es la que llevan dentro sus
    archivos: con ella se cotejan los avisos de seguridad, y si no coincidiera, se podría servir una
    versión vulnerable declarando una corregida."""
    htmx = (VENDOR / _target(MANIFEST["htmx"]) / "htmx.min.js").read_bytes()
    assert re.search(rb'"(\d+\.\d+\.\d+)"', htmx).group(1).decode() == MANIFEST["htmx"]["version"]
    tinymce = (VENDOR / _target(MANIFEST["tinymce"]) / "tinymce.min.js").read_bytes()
    found = re.search(rb'majorVersion:"(\d+)",minorVersion:"([\d.]+)"', tinymce)
    assert f"{found.group(1).decode()}.{found.group(2).decode()}" == MANIFEST["tinymce"]["version"]


def test_the_inventory_names_the_dompurify_that_tinymce_carries():
    """La cabecera de `tinymce.min.js` y su `notices.txt` pueden nombrar versiones de DOMPurify
    anteriores a la que trae su código: VERSIONS.md dice la del código."""
    tinymce = (VENDOR / _target(MANIFEST["tinymce"]) / "tinymce.min.js").read_bytes()
    code = re.findall(rb'\b\w+\.version="(\d+\.\d+\.\d+)",\w+\.removed=\[\]', tinymce)
    assert len(code) == 1
    assert re.findall(rb"@license DOMPurify (\d+\.\d+\.\d+)", tinymce) == code
    inventory = (VENDOR / "VERSIONS.md").read_text("utf-8").split("## Inventario")[1]
    inventory = inventory.split("\n## ")[0]
    assert re.findall(r"DOMPurify (\d+\.\d+\.\d+)", inventory) == [code[0].decode()]


def test_htmx_esta_al_dia_en_su_linea_2_0():
    """htmx sigue en su línea 2.0 y no baja de la 2.0.11, ya verificada. No se consulta la
    red: se fija el suelo conocido para que una vuelta atrás falle."""
    mayor, menor, parche = (int(p) for p in MANIFEST["htmx"]["version"].split("."))
    assert (mayor, menor) == (2, 0)
    assert parche >= 11, "htmx quedó por detrás de la 2.0.11 ya verificada"


def test_dependabot_watches_the_vendored_versions():
    """`package.json`, que no se instala y que vigila Dependabot, pide exactamente las versiones del
    manifiesto: pip-audit y trivy no ven lo vendorizado, y si Dependabot vigilara otra versión,
    nadie avisaría de un arreglo de seguridad."""
    package = json.loads((VENDOR / "package.json").read_text("utf-8"))
    assert package["dependencies"] == {lib["package"]: lib["version"] for lib in MANIFEST.values()}


def test_the_tinymce_url_carries_its_version():
    """La carpeta de TinyMCE, que se sirve sin hash, lleva su versión en la dirección, y el editor
    del panel carga `tinymce.min.js` de ella: al actualizarlo cambia la URL, y ningún navegador
    sigue con la copia vieja en su caché."""
    assert TINYMCE_DIR == f"vendor/tinymce-{MANIFEST['tinymce']['version']}/"
    assert f"{TINYMCE_DIR}tinymce.min.js" in str(RichTextWidget().media)


def test_every_plugin_the_editor_asks_for_is_vendored():
    """Cada plugin que pide `richtext_init.js`, y el tema y el modelo que TinyMCE carga por su
    cuenta, están en el manifiesto: todo el código del editor sale de lo vendorizado y verificado, y
    si faltara uno, el panel lo pediría y recibiría un 404."""
    init = (STATIC / "admin" / "richtext_init.js").read_text("utf-8")
    plugins = re.search(r'plugins:\s*"([^"]+)"', init).group(1).split()
    assert plugins
    files = MANIFEST["tinymce"]["files"]
    assert [p for p in plugins if f"plugins/{p}/plugin.min.js" not in files] == []
    assert {"themes/silver/theme.min.js", "models/dom/model.min.js"} <= set(files)


def test_the_editor_declares_a_license_its_package_offers():
    """Sin clave de licencia, TinyMCE deja el editor deshabilitado. La que declara la
    inicialización, «gpl», tiene que ser una de las que ofrece el paquete vendorizado: la GPL v2
    o posterior, bajo la que lo usa el proyecto (NOTICE.md)."""
    init = (STATIC / "admin" / "richtext_init.js").read_text("utf-8")
    assert re.findall(r'license_key:\s*"([^"]*)"', init) == ["gpl"]
    offered = (VENDOR / _target(MANIFEST["tinymce"]) / "license.md").read_text("utf-8")
    assert "GNU General Public License Version 2 or later" in offered
