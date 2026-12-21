# Dependencias JavaScript vendorizadas

Estas librerías se sirven **auto-hospedadas** (sin CDN) para que la CSP restrictiva
pueda limitar `script-src` a `'self'`. El precio es que quedan fuera del radar de todo
el utillaje de seguridad del proyecto: **ni Dependabot, ni pip-audit, ni trivy las ven**
(hallazgo S-31). Este archivo es el registro que sustituye a ese radar.

El radar es triple: `manifest.json` dice qué hay (paquete de npm, versión, integridad del
paquete y sha256 de cada archivo), `package.json` (que no se instala) deja que Dependabot avise
de cada versión nueva, y `tests/infra/test_vendored_assets.py` falla si el árbol no es
exactamente el del manifiesto o si `package.json` pide otra versión.

## Al actualizar cualquiera de estas librerías

1. `python3 tools/vendor/update.py update <librería> <versión>` (desde la raíz del
   repositorio). Baja el paquete de npm, lo verifica contra su `dist.integrity`, pone sus
   archivos en su carpeta y reescribe `manifest.json` y `package.json`. La carpeta de TinyMCE
   lleva la versión (`tinymce-<versión>/`): la URL cambia con ella, y ningún navegador sigue
   con la copia vieja.
2. Revisa el cambio y ejecuta la suite. Comprueba a mano el buscador en vivo (htmx) o el
   editor del panel (TinyMCE), según corresponda.
3. Si cambia la lista de archivos (un plugin nuevo en `richtext_init.js`), añádelos al
   manifiesto antes de correr el guion: la prueba exige que cada plugin pedido exista.

`python3 tools/vendor/update.py check` comprueba, sin cambiar nada, que lo vendorizado es lo
publicado en npm.

## Inventario

- **htmx** — `htmx/htmx.min.js`, del paquete `htmx.org` (`dist/htmx.min.js`). Un solo
  archivo. Se carga en todas las páginas (`base.html`) y mueve el buscador en vivo. Va con
  `includeIndicatorStyles: false` (la etiqueta `htmx-config` de `base.html`): por defecto mete
  sus estilos de indicador en un `<style>` en línea que la CSP bloquea. Esos estilos viven en
  `componentes.css`; al actualizar htmx, comprobar que la opción sigue existiendo y que la
  consola no avisa de la CSP.
- **TinyMCE** — `tinymce-<versión>/` (14 archivos del paquete `tinymce`: núcleo, tema, modelo,
  iconos, 3 plugins, pieles y licencias). Solo se carga en el panel editorial. La carpeta está
  **exenta del hash del manifiesto** de estáticos (`config/staticfiles.py`, que toma la
  versión de `manifest.json`) porque carga sus recursos con rutas relativas en tiempo de
  ejecución. Caddy no la marca como inmutable: la revalida en cada uso. Va con
  `license_key: "gpl"` (`richtext_init.js`): sin una clave, TinyMCE deja el editor
  deshabilitado. Trae dentro DOMPurify 3.5.0, la versión que dice su propio código
  (`DOMPurify.version` y su aviso `@license`), y la misma que nombran la cabecera de
  `tinymce.min.js` y su `notices.txt`. Al actualizarlo, comprobar que su `license.md` sigue
  ofreciendo la GPL (la prueba lo exige), que el editor abre habilitado y sin avisos en la
  consola, y poner aquí la versión de DOMPurify que trae (la prueba la compara con el código). Sus
  textos en castellano están en `static/admin/richtext_es.js`: si la versión nueva añade, cambia o
  deja de usar alguno, la prueba de humo del panel (`tools/ux/browser-smoke.js`) dice cuál.

## Licencias

Ver [`../../../NOTICE.md`](../../../NOTICE.md). **TinyMCE se usa bajo la GPL v2 o posterior**
(su paquete ofrece además los términos de Tiny), lo que tiene consecuencias para un
repositorio que se declara propietario: está documentado allí.

## Historial

- **2026-07-29** — htmx 2.0.3 → 2.0.10 (7 releases de parche, ~21 meses de retraso; sin
  CVE conocido en 2.0.3). Se crea este registro.
- **2026-11-03** — Sin cambio de versión. Lo vendorizado pasa a `manifest.json`, con el sha256
  de los 15 archivos, verificado contra los paquetes de npm; TinyMCE pasa a
  `tinymce-7.9.3/`, y Dependabot vigila `package.json`.
- **2026-11-04** — htmx 2.0.10 → 2.0.11, con `update.py`. Trae los parciales de la 4.0 (una
  respuesta puede llevar `<template type="partial" hx-target="…">`, que se inserta en su
  propio destino) y cinco correcciones. El HTML de autor no puede colar uno: el saneado quita
  `<template>` y los atributos `hx-*`. `includeIndicatorStyles` sigue existiendo.
- **2026-11-18** — TinyMCE 7.9.3 → 8.10.2, con `update.py` (C36). La 8 exige una clave de
  licencia: va `license_key: "gpl"`, la del uso bajo la GPL v2 o posterior. Los 14 archivos
  conservan sus rutas, y `lists`, `link` y `autolink` siguen en el paquete libre. Trae
  DOMPurify 3.4.12 (la cabecera del archivo dice 3.4.11, y su `notices.txt`, 3.3.2) y los
  arreglos de seguridad de la línea 8: la 7 libre ya no los recibe.
- **2026-12-07** — TinyMCE 8.10.2 → 8.11.1, con `update.py`. Los 14 archivos conservan sus
  rutas, y su `license.md` no cambia: sigue ofreciendo la GPL v2 o posterior. Trae los arreglos
  de seguridad de la 8.11.1 (un XSS guardado con un `iframe` cuya dirección lleva un `data:`, y
  `iframe` y medios que se saltaban `sandbox_iframes`) y DOMPurify 3.5.0, que esta vez también
  nombran la cabecera y `notices.txt`.
- **2026-12-21** — TinyMCE 8.11.1 → 8.12.0, con `update.py`. Los 14 archivos conservan sus
  rutas, y su `license.md` y su `notices.txt` no cambian: sigue ofreciendo la GPL v2 o posterior y
  trae la misma DOMPurify 3.5.0. Según su lista de cambios, no trae arreglos de seguridad, sino
  correcciones y mejoras para lectores de pantalla (el diálogo del enlace dice ahora cuántas
  direcciones sugiere). «Deshacer» separa lo escrito de lo borrado. Los menús y la barra lateral
  que suma no salen en el editor del panel, que va sin menú y con su propia barra de botones.
