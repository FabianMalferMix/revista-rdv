// Lo que comparten las herramientas de tools/ux/: la dirección del sitio que se mide, el
// Chrome con que se mide, lo que dicen cuando no pueden empezar, las anotaciones del CI, las
// páginas de pages.txt, la fuente de titulares del sitio, y en el panel, la entrada con su cuenta,
// sus listas y lo que mide cada una.
const fs = require('fs');
const path = require('path');

const DEFAULT_BASE = 'http://localhost:8000';

// La raíz del repositorio.
const REPO_ROOT = path.resolve(__dirname, '..', '..');

// El Chrome del sistema: playwright-core no descarga navegadores. CHROME, para otra ruta.
const CHROME = process.env.CHROME || '/usr/bin/google-chrome';

// La dirección del sitio: la de la opción --base, en las herramientas que la aceptan (se les
// pasan sus argumentos), o la variable UX_BASE, o el sitio de desarrollo.
function siteBase(args = []) {
  const i = args.indexOf('--base');
  if (i < 0) return process.env.UX_BASE || DEFAULT_BASE;
  const base = args[i + 1];
  if (!base || base.startsWith('--')) {
    console.error('--base necesita una dirección: --base http://127.0.0.1:8000');
    process.exit(2);
  }
  return base;
}

// Antes de medir: que el sitio conteste en `base`. Si no contesta, la herramienta no puede
// comprobar nada; sale con 2, que distingue «no se pudo comprobar» de «falló una comprobación»,
// y dice cómo se arregla.
async function requireSite(base) {
  try {
    await fetch(base, { redirect: 'manual', signal: AbortSignal.timeout(10000) });
  } catch (error) {
    const cause = error.cause ? error.cause.code || error.cause.message : error.message;
    console.error(
      `El sitio no contesta en ${base} (${cause}): no se midió nada. Levántalo ` +
        '(docker compose up -d), o pasa la dirección donde está con --base.'
    );
    process.exit(2);
  }
}

// Cuando una herramienta no puede ni empezar: enseña el error y, si es la causa de siempre, cómo se
// arregla. Sale con 2, como `requireSite`.
function cannotRun(error) {
  console.error(error);
  if (/executable doesn't exist|Failed to launch/i.test(String(error && error.message))) {
    console.error(
      `\nNo se pudo abrir Chrome en ${CHROME}: instálalo, o di dónde está con la variable CHROME.`
    );
  }
  process.exit(2);
}

// Si corre en GitHub Actions, que define GITHUB_ACTIONS=true.
const IN_CI = process.env.GITHUB_ACTIONS === 'true';

// La línea de una anotación de GitHub Actions, que GitHub enseña junto al archivo y la línea que
// nombra, y en la portada del run. `properties` son file, line, col y title; las vacías no se
// escriben. En el mensaje se escapan `%`, el retorno y el salto de línea; en las propiedades,
// también `:` y `,`. Es una copia de tools/ci/annotations.py, y
// backend/tests/infra/test_annotations.py vigila que las dos escriban lo mismo.
function annotation(message, level = 'error', properties = {}) {
  const escaped = (text, property) => {
    const data = String(text).replace(/%/g, '%25').replace(/\r/g, '%0D').replace(/\n/g, '%0A');
    return property ? data.replace(/:/g, '%3A').replace(/,/g, '%2C') : data;
  };
  const fields = Object.entries(properties)
    .filter(([, value]) => value !== undefined && value !== null && value !== '')
    .map(([name, value]) => `${name}=${escaped(value, true)}`)
    .join(',');
  return `::${level}${fields ? ` ${fields}` : ''}::${escaped(message, false)}`;
}

// Las páginas de pages.txt, en su orden: una por línea, «nombre ruta [ancho]», donde «ancho»
// pide la captura a 1920 px. Las líneas en blanco y las que empiezan por # no cuentan.
function readPages() {
  return fs
    .readFileSync(path.join(__dirname, 'pages.txt'), 'utf8')
    .split('\n')
    .map((line) => line.trim())
    .filter((line) => line && !line.startsWith('#'))
    .map((line) => {
      const [name, route, wide] = line.split(/\s+/);
      return { name, route, wide: wide === 'ancho' };
    });
}

// La familia de titulares del sitio: la primera de la propiedad --display, leída en la página
// cargada. Las herramientas no la nombran, así que siguen a la hoja cuando la fuente cambia. Si
// la página no define --display, falla: sin ella no se sabe qué letra medir ni con cuál dibujar.
async function displayFamily(page) {
  const stack = await page.evaluate(() =>
    getComputedStyle(document.documentElement).getPropertyValue('--display')
  );
  const family = stack.split(',')[0].replace(/["']/g, '').trim();
  if (!family) throw new Error(`${page.url()} no define --display: no se sabe cuál es la fuente de titulares`);
  return family;
}

// La cuenta con que las herramientas entran al panel: las variables que lee
// `createsuperuser --noinput`, con que el CI la crea.
const PANEL_ACCOUNT = ['DJANGO_SUPERUSER_USERNAME', 'DJANGO_SUPERUSER_PASSWORD'];

// Entra al panel del sitio `base` con esa cuenta y espera a llegar a `route`, la página del panel
// adonde lleva el ingreso. Si no entra, falla diciendo por qué: faltan las variables, o lo que
// contesta el formulario.
async function enterPanel(page, base, route) {
  const [username, password] = PANEL_ACCOUNT.map((name) => process.env[name]);
  if (!username || !password) {
    throw new Error(
      `faltan ${PANEL_ACCOUNT.join(' y ')}: la cuenta con que entrar al panel (createsuperuser --noinput crea una con ellas)`
    );
  }
  const login = await page.goto(`${base}/admin/login/?next=${route}`, { waitUntil: 'load' });
  if (!login || login.status() !== 200) {
    throw new Error(`el ingreso al panel respondió ${login ? login.status() : 'nada'}`);
  }
  await page.fill('#id_username', username);
  await page.fill('#id_password', password);
  // Por la ruta, y no con un patrón: la dirección del ingreso ya termina en la de destino
  // (`?next=`), y el patrón daría por llegada la página que todavía no se envió.
  const target = new URL(base + route).pathname;
  const entered = await Promise.all([
    page.waitForURL((url) => url.pathname === target, { timeout: 10000 }),
    page.click('#login-form [type="submit"]'),
  ]).then(() => true, () => false);
  if (!entered) {
    const note = (await page.locator('.errornote').allTextContents()).join(' ').trim();
    const reason = (note || `quedó en ${new URL(page.url()).pathname}`).replace(/\.$/, '');
    throw new Error(
      `no entró al panel como ${username}: ${reason}. ` +
        `Revisa ${PANEL_ACCOUNT.join(' y ')}: cada intento fallido cuenta para el bloqueo del ` +
        'panel, y si la cuenta quedó bloqueada, «python manage.py axes_reset», en el contenedor ' +
        'web, levanta los bloqueos.'
    );
  }
}

// Las listas del panel que enseña su índice a la cuenta que entró, por su ruta
// (/admin/app/modelo/), en el orden del índice.
async function panelLists(page, base) {
  const index = await page.goto(`${base}/admin/`, { waitUntil: 'load' });
  if (!index || index.status() !== 200) {
    throw new Error(`el índice del panel respondió ${index ? index.status() : 'nada'}`);
  }
  return page.evaluate(() => [
    ...new Set(
      [...document.querySelectorAll('#content-main a[href]')]
        .map((a) => new URL(a.href).pathname)
        .filter((route) => /^\/admin\/\w+\/\w+\/$/.test(route))
    ),
  ]);
}

// Lo que mide la lista del panel que está cargada. Corre en la página (`page.evaluate`), así
// que no usa nada de fuera:
// - `table`: si hay tabla, que Django no pinta en una lista sin filas; con ella, `box`, el ancho
//   de la caja donde Django la desplaza a lo ancho, `needed`, el que pide la tabla, y `cut`, las
//   columnas que quedan fuera de la caja;
// - `split`: si la tabla parte en más de una línea el título de alguna columna o alguna de las
//   celdas que Django pinta en una (`.nowrap`: las fechas y lo que la fila enlaza, también en la
//   primera columna, que es el encabezado de la fila), y `fitsUnsplit`, si cabría en su caja sin
//   partirlos, medido con una hoja que los pone en una línea y se quita al terminar;
// - `filter`: dónde está el filtro, «arriba» o «al lado» de la tabla y lo que la acompaña, o
//   null si la lista no tiene filtro;
// - `menuOpen`, si el menú del panel está abierto, y `overflow`, lo que la página desborda la
//   ventana a lo ancho, en px.
function measureList() {
  const root = document.documentElement;
  const overflow = Math.max(0, root.scrollWidth - root.clientWidth);
  const menuOpen = document.querySelector('.main')?.classList.contains('shifted') ?? null;
  const filterBox = document.querySelector('#changelist-filter')?.getBoundingClientRect();
  const listBox = document.querySelector('#changelist .changelist-form-container')?.getBoundingClientRect();
  let filter = null;
  if (filterBox && listBox) {
    if (filterBox.bottom <= listBox.top + 1) filter = 'arriba';
    else if (filterBox.left >= listBox.right - 1) filter = 'al lado';
    else filter = 'en otro lugar';
  }
  const box = document.querySelector('#changelist .results');
  if (!box) return { table: false, filter, menuOpen, overflow };
  const edge = box.getBoundingClientRect().right;
  const cut = [...box.querySelectorAll('thead th')]
    .filter((th) => th.getBoundingClientRect().right > edge + 1)
    .map((th) => th.querySelector('.text')?.textContent.trim() || th.className);
  // Las líneas de una celda: las alturas distintas a las que empieza su texto.
  const lines = (cell) => {
    const tops = new Set();
    const range = document.createRange();
    const walker = document.createTreeWalker(cell, NodeFilter.SHOW_TEXT);
    for (let text = walker.nextNode(); text; text = walker.nextNode()) {
      range.selectNodeContents(text);
      for (const rect of range.getClientRects()) if (rect.width) tops.add(Math.round(rect.top));
    }
    return tops.size;
  };
  const split = [...box.querySelectorAll('thead th .text, tbody .nowrap')].some((cell) => lines(cell) > 1);
  const unsplit = document.createElement('style');
  unsplit.textContent = '#changelist thead th, #changelist tbody .nowrap { white-space: nowrap !important; }';
  document.head.append(unsplit);
  const fitsUnsplit = box.scrollWidth <= box.clientWidth;
  unsplit.remove();
  return {
    table: true,
    box: box.clientWidth,
    needed: box.scrollWidth,
    cut,
    split,
    fitsUnsplit,
    filter,
    menuOpen,
    overflow,
  };
}

module.exports = {
  CHROME,
  IN_CI,
  REPO_ROOT,
  annotation,
  cannotRun,
  displayFamily,
  enterPanel,
  measureList,
  panelLists,
  readPages,
  requireSite,
  siteBase,
};
