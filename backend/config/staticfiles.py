"""Las hojas del sitio y el storage de estáticos que exime a TinyMCE del hashing del manifiesto.

`STYLESHEETS` es la lista de las hojas del sitio, una por capa, en el orden de la cascada: de
ella salen sus `<link>` (`{% stylesheet_links %}`, en apps/site), el sufijo que rompe la caché
en desarrollo (config/context_processors.py), lo que leen las pruebas (tests/css.py) y lo que
comprueba el CI en producción. Se sirven sin comentarios ni espacios: `post_process` las minifica
(rcssmin) en STATIC_ROOT antes de calcular su hash, así que el hash, la reescritura de sus `url()`
y su `.gz` salen de la copia minificada. La fuente, con sus comentarios, no cambia.

En runtime TinyMCE se auto-carga pidiendo `themes/silver/theme.min.js`,
`skins/ui/oxide/skin.min.css`, `plugins/lists/plugin.min.js`, etc. relativos a
`tinymce.min.js`. Si el `ManifestStaticFilesStorage` renombra esos archivos con
hash, esas peticiones darían 404. Por eso su carpeta se sirve sin hash: queda en el
manifiesto con su nombre tal cual (así `{% static %}` sigue resolviéndolo con
`manifest_strict=True`), pero no se hashea ni se reescribe. La carpeta lleva la versión
(`vendor/tinymce-<versión>/`), tomada del manifiesto de lo vendorizado: al actualizar, la URL
cambia y ningún navegador sigue con la copia vieja en caché.
"""

# La carpeta de TinyMCE, sin hash: lo pidió B999.
import json
from pathlib import Path

import rcssmin
from django.core.files.base import ContentFile
from whitenoise.storage import CompressedManifestStaticFilesStorage

_VENDOR = json.loads(
    (Path(__file__).resolve().parent.parent / "static" / "vendor" / "manifest.json").read_text(
        "utf-8"
    )
)
# La carpeta de TinyMCE, con su versión, relativa a STATIC_URL: «vendor/tinymce-<versión>/».
TINYMCE_DIR = "vendor/" + _VENDOR["tinymce"]["target"].format(version=_VENDOR["tinymce"]["version"])

# Las hojas del sitio, relativas a STATIC_URL: una por capa y en el orden de la cascada, que es
# el de sus `<link>`. La primera declara ese orden con `@layer`; las pruebas comprueban que
# coincide con esta lista y que cada hoja lleva solo su capa.
STYLESHEETS = (
    "css/tokens.css",
    "css/base.css",
    "css/lienzo.css",
    "css/componentes.css",
    "css/estados.css",
    "css/impresion.css",
)


class VendoredStaticFilesStorage(CompressedManifestStaticFilesStorage):
    # Prefijos (relativos a STATIC_URL) servidos sin hash ni post-proceso.
    unhashed_prefixes = (TINYMCE_DIR,)

    def _is_vendored(self, name):
        return self.clean_name(name).startswith(self.unhashed_prefixes)

    def post_process(self, paths, dry_run=False, **options):
        if dry_run:
            return

        vendored = {k: v for k, v in paths.items() if self._is_vendored(k)}
        others = {k: v for k, v in paths.items() if not self._is_vendored(k)}
        others.update(self._minify_stylesheets(others))

        # Procesa (hash + reescritura de refs + compresión + manifiesto) todo lo demás.
        yield from super().post_process(others, dry_run=dry_run, **options)

        # Registra los vendorizados en el manifiesto con su nombre tal cual (sin hash)
        # y re-guarda; así {% static %} los resuelve aun con manifest_strict.
        for name in vendored:
            clean = self.clean_name(name)
            self.hashed_files[self.hash_key(clean)] = clean
            yield name, clean, True
        if vendored:
            self.save_manifest()

    def _minify_stylesheets(self, paths):
        """Escribe en STATIC_ROOT cada hoja de `STYLESHEETS` minificada, y la devuelve como su
        origen: el hash y la reescritura de las `url()` leen el origen de cada archivo, no la copia
        que dejó collectstatic."""
        minified = {}
        for name in STYLESHEETS:
            if name not in paths:
                continue
            storage, path = paths[name]
            with storage.open(path) as source:
                css = rcssmin.cssmin(source.read().decode("utf-8"))
            if self.exists(name):
                self.delete(name)
            self._save(name, ContentFile(css.encode("utf-8")))
            minified[name] = (self, name)
        return minified
