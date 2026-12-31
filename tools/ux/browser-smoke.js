#!/usr/bin/env node
// Prueba de humo en navegador: el sitio en Chrome a 951 px (la ventana del dueño) y a 375 px (un
// teléfono), con el editor de un texto en el panel; lo que pide cada imagen y el aire antes de
// los títulos de sección (en las fichas, el dossier y la agenda), a 951 y a 390 px; lo que se
// despliega de un libro en la ficha de una persona, a los mismos anchos; la carátula de los
// registros, a 951, a 390 y a 320 px (el teléfono más angosto); las palabras de los sellos del
// cierre de la portada, de 320 a 1440 px; el orden de la portada (la obra tras la hoja, el aire
// de cada bloque y la hoja que sube sobre la imagen), a 951 y a 390 px; las tarjetas y las
// cuartillas de los índices de textos y de poemas, a 390, 951 y 1100 px; los grupos de enlaces
// del pie, que caben en su columna a cada ancho de 320 a 1600 px; la obra de la portada
// (sus cuartillas, alineadas, y la tarjeta que abre su plana), de 390 a 1366 px, y la frase más
// larga de una de sus tarjetas, que cabe en su recuadro a cada ancho de 320 a 1600 px; el filete
// de los títulos de sección de la portada que llevan a su página, a 951 y a 390 px; el pliego de
// abajo de la tirada que se asoma al señalarlo, a los mismos anchos; el paso de una página a otra
// (la hoja que pasa, el título que viaja y el fundido), a 951 y a 390 px, y las listas del panel,
// a 951 y a 1440 px.
// Con los guiones de backend/static/js/ ejecutándose de verdad. Una comprobación falla si lo que
// mide no se cumple, y también ante un error de página o de consola (salvo el aviso de `unload`
// del panel de Django, más abajo), un recurso propio que no carga o una petición a un tercero que
// nadie pidió. La corre el job `navegador` del CI.
//
//   node tools/ux/browser-smoke.js [--base URL]
//   node tools/ux/browser-smoke.js --lista                  # los nombres de las comprobaciones
//   node tools/ux/browser-smoke.js --solo "tirada"          # las que tienen ese texto; se repite
//   node tools/ux/browser-smoke.js --parte 2/3              # una de tres partes, para repartirla
//
// Se eligen por el nombre, no por el número, que cambia al sumar una comprobación; sin distinguir
// mayúsculas ni tildes. Si alguna falla, el final da la orden que repite solo lo que falló: la de
// este guion, o la que diga UX_REPEAT, si la corre otra herramienta que levanta el sitio y su
// cuenta (tools/ci/checks.py).
//
// Usa playwright-core con el Chrome del sistema (variable CHROME para otra ruta) y las páginas
// de pages.txt, las mismas que mide capture.js. Al panel entra con la cuenta que dicen
// DJANGO_SUPERUSER_USERNAME y DJANGO_SUPERUSER_PASSWORD; sin ellas, las comprobaciones del panel
// fallan. Sale con 1 si falla alguna comprobación, y con 2 si no pudo medir: el sitio no contesta
// o no hay Chrome.
const { chromium } = require('playwright-core');
const {
  CHROME,
  IN_CI,
  annotation,
  cannotRun,
  enterPanel,
  measureList,
  panelLists,
  readPages,
  requireSite,
  siteBase,
} = require('./common');

const ARGS = process.argv.slice(2);
const BASE = siteBase(ARGS);
const ORIGIN = new URL(BASE).origin;
// Objetivo pulsable de WCAG 2.5.5; el margen absorbe el redondeo de los subpíxeles.
const MIN_TARGET = 44 - 0.01;
// Lo que se espera tras cada comprobación, para que salgan los errores de las animaciones (la
// más larga, el giro del estante, dura 900 ms).
const SETTLE_MS = 1000;

const WINDOWS = {
  951: { viewport: { width: 951, height: 900 } },
  390: { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 },
  375: { viewport: { width: 375, height: 812 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 },
  320: { viewport: { width: 320, height: 568 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 },
  // Otros anchos de pantalla, para lo que cambia entre los cortes: cuántas columnas caben en una
  // rejilla.
  600: { viewport: { width: 600, height: 900 } },
  1050: { viewport: { width: 1050, height: 900 } },
  1366: { viewport: { width: 1366, height: 768 } },
  1600: { viewport: { width: 1600, height: 900 } },
  // El primero en que las listas del panel caben con el menú abierto y el filtro al lado.
  1440: { viewport: { width: 1440, height: 900 } },
  // El primero en que los sellos del cierre de la portada van en una fila: donde menos sitio les
  // queda.
  900: { viewport: { width: 900, height: 900 } },
  // El primero en que la plana y las cuartillas de la obra de la portada van de a dos: donde sus
  // columnas son más angostas.
  720: { viewport: { width: 720, height: 900 } },
  // El primero en que el índice de textos va de a tres: donde sus tarjetas son más angostas.
  1100: { viewport: { width: 1100, height: 900 } },
};
// Lo que pide una imagen (`sizes`) vale si cae entre lo que mide su caja y lo que mide dibujada
// (con object-fit puede desbordarla), con un 5 % y 2 px de margen. El navegador elige la copia más
// cercana por encima de lo que pide, así que un 5 % solo cambia de copia cerca del límite entre
// dos; los 2 px son el redondeo de los subpíxeles en las imágenes de pocos píxeles.
const SIZES_MARGIN = 0.05;
const SIZES_SLACK = 2;

const PAGES = readPages().map((page) => page.route);
// Para lo que pide cada imagen, también lo que pages.txt no enseña: las tapas en la ficha de una
// editorial y el afiche de un registro de audio, en el carril de lectura.
const IMAGE_PAGES = [...PAGES, '/editorial/ediciones-ceniza/', '/registro/umbral-lectura/'];
// Una imagen PNG de un píxel: la que el editor del panel muestra al probar qué dirección guarda.
const PIXEL = Buffer.from(
  'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII=',
  'base64'
);

const routeOf = (url) => (url.startsWith(ORIGIN) ? url.slice(ORIGIN.length) : url);

// Chrome no deja que una página registre `unload` y lo avisa como error de consola. El guion de
// Django que cierra las ventanas emergentes del panel (RelatedObjectLookups.js, con su hash en
// producción) lo registra en cada página del panel que lo carga, así que, en Chrome, esas ventanas
// ya no se cierran solas al salir de la página que las abrió. Se tolera solo ese aviso, y solo si
// sale de ese guion del sitio.
const DJANGO_UNLOAD_NOTICE = 'Permissions policy violation: unload is not allowed in this document.';
const DJANGO_POPUPS_SCRIPT = /\/admin\/js\/admin\/RelatedObjectLookups(\.[0-9a-f]{12})?\.js$/;
const isDjangoUnloadNotice = (message) => {
  const source = message.location().url;
  return (
    message.text() === DJANGO_UNLOAD_NOTICE &&
    source.startsWith(ORIGIN + '/') &&
    DJANGO_POPUPS_SCRIPT.test(new URL(source).pathname)
  );
};

// Una pestaña nueva por comprobación, que anota todo lo que cuenta como fallo.
async function openTab(browser, width) {
  const context = await browser.newContext(WINDOWS[width]);
  const page = await context.newPage();
  const problems = [];
  // Lo que va a un tercero: sin permiso es un fallo; con él (la persona pulsó), se anota aparte
  // la petición entera, para ver qué le llega.
  const thirdParty = [];
  const allowed = new Set();
  const consented = [];
  const note = (text) => problems.push(`${routeOf(page.url())}: ${text}`);
  page.on('pageerror', (error) => note(`error de página: ${error.message}`));
  page.on('console', (message) => {
    if (message.type() === 'error' && !isDjangoUnloadNotice(message)) note(`consola: ${message.text()}`);
  });
  page.on('requestfailed', (request) => {
    // Al navegar, el navegador corta lo que quedaba por cargar de la página anterior.
    if (request.failure()?.errorText !== 'net::ERR_ABORTED') note(`no cargó ${routeOf(request.url())}`);
  });
  // Nada sale del sitio: lo que va a un tercero se anota y se responde vacío, sin red.
  await page.route('**/*', (route) => {
    const request = route.request();
    const origin = new URL(request.url()).origin;
    if (origin === ORIGIN) return route.continue();
    if (allowed.has(origin)) consented.push(request);
    else thirdParty.push(request.url());
    return route.fulfill({ status: 200, contentType: 'text/html', body: '' });
  });
  return { context, page, problems, thirdParty, allowed, consented };
}

// Lo que hace una tabla del panel con sus títulos y sus fechas: los parte solo si sin partirlos
// no cabe (`measureList`).
const splitting = (list) =>
  list.split
    ? `parte sus títulos o sus fechas, y sin partirlos ${list.fitsUnsplit ? 'cabe' : 'no cabe'}`
    : `no parte sus títulos ni sus fechas, y sin partirlos ${list.fitsUnsplit ? 'cabe' : 'no cabe'}`;

async function visit(page, route) {
  const response = await page.goto(BASE + route, { waitUntil: 'load' });
  if (!response || response.status() !== 200) {
    throw new Error(`${route} respondió ${response ? response.status() : 'nada'}`);
  }
}

function expect(condition, message) {
  if (!condition) throw new Error(message);
}

// Una página a la que se llega con un clic o con un envío llega con su transición (estados.css,
// «Entre páginas»), y mientras dura, su foto cubre la página nueva: lo que hay en un punto de la
// pantalla se mide cuando terminó. La transición empieza en la primera pintura, así que antes se
// espera un cuadro. `visit` no la necesita: el navegador no anima lo que abre por su cuenta.
async function afterThePageTransition(page) {
  await page.evaluate(() => new Promise((done) => requestAnimationFrame(() => done())));
  await page.waitForFunction(() => !document.documentElement.matches(':active-view-transition'), null, { timeout: 5000 });
}

// La ficha del primer registro del índice con un reproductor externo, y la dirección de ese
// reproductor.
async function visitPlayer(page) {
  await visit(page, '/registros/');
  const recordings = await page.evaluate(() => [
    ...new Set([...document.querySelectorAll('a[href^="/registro/"]')].map((a) => a.getAttribute('href'))),
  ]);
  for (const route of recordings) {
    await visit(page, route);
    const consent = page.locator('.player-consent');
    if (await consent.count()) return { route, player: await consent.first().getAttribute('data-embed-src') };
  }
  throw new Error('ningún registro tiene un reproductor externo con el que probar');
}

// Un deslizamiento del dedo sobre lo que señala `locator`: hacia la izquierda si `dx` es negativo,
// y hacia abajo `dy` px. Los guiones solo miran el tipo de puntero (`pointerType`, otro que el
// dedo si se pide) y dónde empieza y termina el gesto.
const swipe = (locator, dx, { pointerType = 'touch', dy = 0 } = {}) =>
  locator.evaluate((element, [distance, drop, kind]) => {
    const box = element.getBoundingClientRect();
    const at = (x, y) => ({ pointerType: kind, isPrimary: true, bubbles: true, clientX: x, clientY: y });
    const middle = box.left + box.width / 2;
    const middleY = box.top + box.height / 2;
    element.dispatchEvent(new PointerEvent('pointerdown', at(middle - distance / 2, middleY - drop / 2)));
    element.dispatchEvent(new PointerEvent('pointerup', at(middle + distance / 2, middleY + drop / 2)));
  }, [dx, dy, pointerType]);

// La ficha del primer texto que lista el panel, con el editor de su cuerpo iniciado. Devuelve su
// título.
async function openEditor(page) {
  await enterPanel(page, BASE, '/admin/content/article/');
  const links = page.locator('#result_list tbody th a');
  expect(await links.count(), 'el panel no lista ningún texto con el que abrir el editor');
  const title = (await links.first().textContent()).trim();
  await visit(page, await links.first().getAttribute('href'));
  const ready = await page
    .waitForFunction(() => window.tinymce && window.tinymce.get('id_body')?.initialized, null, { timeout: 10000 })
    .then(() => true, () => false);
  expect(ready, `el editor del cuerpo de «${title}» no se inició`);
  return title;
}

// Escribe en el editor un párrafo con un enlace.
const writeLink = (page) =>
  page.evaluate(() =>
    window.tinymce.get('id_body').setContent('<h2>Un título</h2><p>Uno, dos y <a href="/textos/">tres</a>.</p>')
  );

// El cuadro del enlace que ya tiene el texto, abierto con el teclado.
async function openLinkDialog(page) {
  await page.frameLocator('iframe.tox-edit-area__iframe').locator('a').first().click();
  await page.keyboard.press('Control+k');
  await page.locator('.tox-dialog').waitFor();
  return page.locator('.tox-dialog__body').locator('input, textarea, select, .tox-listbox');
}

// Pulsa el botón principal del cuadro o de la pregunta que está delante.
const accept = (page) => page.locator('.tox-dialog__footer button').last().click();

// Espera a que no quede ningún cuadro ni ninguna pregunta delante del editor.
const dialogsClosed = (page) => until(async () => !(await page.locator('.tox-dialog').count()), 3000);

// El enlace del texto como lo enviaría el formulario: la dirección, el texto y lo que sale al pasar
// el ratón.
const savedLink = (page) =>
  page.evaluate(() => {
    window.tinymce.get('id_body').save();
    const sent = new DOMParser().parseFromString(document.getElementById('id_body').value, 'text/html');
    const link = sent.querySelector('a');
    return [link.getAttribute('href'), link.textContent, link.getAttribute('title')];
  });

// Suelta un archivo sobre lo que señala `locator`.
const dropFile = (locator, name, type) =>
  locator.evaluate((target, file) => {
    const dataTransfer = new DataTransfer();
    dataTransfer.items.add(new File(['x'], file.name, { type: file.type }));
    for (const kind of ['dragover', 'drop']) {
      target.dispatchEvent(new DragEvent(kind, { bubbles: true, cancelable: true, dataTransfer }));
    }
  }, { name, type });

// Copia `contents`, lo que lleva cada tipo («text/html», «image/png»), y lo pega con Ctrl+V al final
// del texto. Va por el portapapeles del navegador: una foto sola la pega el navegador, y con un
// evento armado aquí no lo haría.
async function paste(page, contents) {
  await page.context().grantPermissions(['clipboard-write'], { origin: ORIGIN });
  const copied = Object.entries(contents).map(([type, content]) => [type, Buffer.from(content).toString('base64')]);
  await page.evaluate(async (entries) => {
    const bytes = (base64) => Uint8Array.from(atob(base64), (char) => char.charCodeAt(0));
    const item = entries.map(([type, base64]) => [type, new Blob([bytes(base64)], { type })]);
    await navigator.clipboard.write([new ClipboardItem(Object.fromEntries(item))]);
  }, copied);
  await page.frameLocator('iframe.tox-edit-area__iframe').locator('body').click();
  await page.keyboard.press('Control+End');
  await page.keyboard.press('Control+v');
}

// En la página: los textos que enseña el editor del panel y los que lee un lector de pantalla
// (TinyMCE lo pinta todo dentro de `.tox`). Quedan fuera las etiquetas HTML del pie, los atajos de
// teclado, los botones «H2» y «H3» y el nombre de la zona de los avisos («Notifications»), que
// TinyMCE no pasa por sus traducciones.
function editorTexts() {
  const codes = '.tox-statusbar__path-item, .tox-statusbar__path-divider, .tox-collection__item-accessory';
  const texts = new Set();
  const add = (text) => {
    // «Negrita (Ctrl+B)», sin el atajo.
    const words = (text || '').trim().replace(/ \([^)]*\+[^)]*\)$/, '');
    if (words && !/^H\d$/.test(words)) texts.add(words);
  };
  for (const node of document.querySelectorAll('.tox, .tox :not(.tox-notifications-container)')) {
    if (!node.checkVisibility()) continue;
    for (const name of ['aria-label', 'aria-valuetext', 'title']) add(node.getAttribute(name));
    if (node.closest(codes)) continue;
    for (const child of node.childNodes) if (child.nodeType === Node.TEXT_NODE) add(child.data);
  }
  return [...texts];
}

// El estante montado: cada lomo es un botón que dice una sola vez «Sacar al frente», y Enter sobre
// uno saca ese libro al frente.
async function expectMountedShelf(page, label) {
  const shelf = page.locator('[data-estante]');
  const actions = await shelf.locator('.ejemplar-lomo').evaluateAll((spines) =>
    spines.map((spine) =>
      spine.tagName === 'BUTTON'
        ? [...spine.querySelectorAll('.sr-only')].filter((s) => s.textContent.startsWith('Sacar al frente')).length
        : 0
    )
  );
  expect(
    actions.length >= 2 && actions.every((n) => n === 1),
    `${label}: los lomos dicen «Sacar al frente» ${actions.join(', ')} veces`
  );
  const front = () =>
    shelf.evaluate((s) => [...s.querySelectorAll('.ejemplar')].findIndex((e) => e.classList.contains('es-frente')));
  const target = (await front()) === 0 ? 1 : 0;
  await shelf.locator('.ejemplar').nth(target).locator('.ejemplar-lomo').focus();
  await page.keyboard.press('Enter');
  expect((await front()) === target, `${label}: Enter sobre el lomo no saca ese libro al frente`);
}

// Espera a que `condition` se cumpla, hasta `timeout` ms.
async function until(condition, timeout) {
  for (const end = Date.now() + timeout; Date.now() < end; await new Promise((done) => setTimeout(done, 100))) {
    if (await condition()) return true;
  }
  return false;
}

// Los retratos de «Las voces» que se ven, de izquierda a derecha, con su lugar en la lista
// (`index`). Las que esperan su turno quedan en la lista para el lector, fuera de la fila (1 px).
const portraitsInView = async (section) =>
  (
    await section.locator('.integrante').evaluateAll((cards) =>
      cards.map((li, index) => {
        const box = li.getBoundingClientRect();
        const shown = getComputedStyle(li).display !== 'none' && box.width > 1;
        return { index, shown, name: li.querySelector('.member-name').textContent, left: box.left, top: box.top };
      })
    )
  )
    .filter((card) => card.shown)
    .sort((a, b) => a.left - b.left);

// En la página: cada imagen con copias (`srcset` en `w`) que ocupa sitio, con lo que pide su
// `sizes` (o el de la <source> que elige su <picture>), lo que mide su caja sin transformar
// (`width` calculado: los pliegos de la tirada van girados) y lo que mide dibujada. `natural` es
// lo que pidió según Chrome, si ya cargó: el ancho de la imagen corregido por su densidad.
function measureImages() {
  // Las comas o los blancos de primer nivel: los de dentro de min() o calc() no parten.
  const split = (text, separator) => {
    const parts = [''];
    let depth = 0;
    for (const char of text) {
      if (char === '(') depth += 1;
      if (char === ')') depth -= 1;
      if (depth === 0 && (separator === ' ' ? /\s/.test(char) : char === separator)) parts.push('');
      else parts[parts.length - 1] += char;
    }
    return parts.map((part) => part.trim()).filter(Boolean);
  };
  const ruler = document.createElement('div');
  ruler.style.cssText = 'position:absolute; left:0; top:0; height:0; padding:0; border:0; visibility:hidden';
  document.body.append(ruler);
  const measure = (length) => {
    ruler.style.width = length;
    return ruler.getBoundingClientRect().width;
  };
  const requested = (sizes) => {
    for (const entry of split(sizes, ',')) {
      const words = split(entry, ' ');
      const length = words.pop();
      if (!words.length || matchMedia(words.join(' ')).matches) return measure(length);
    }
    return measure('100vw');
  };
  const px = (value) => parseFloat(value) || 0;
  const found = [];
  for (const img of document.querySelectorAll('img[srcset]')) {
    if (!img.getClientRects().length) continue;
    const picture = img.parentElement.tagName === 'PICTURE' ? img.parentElement : null;
    const sources = picture ? [...picture.querySelectorAll('source')] : [];
    const source = sources.find((s) => !s.media || matchMedia(s.media).matches) || img;
    if (!/\s\d+w(,|$)/.test(source.getAttribute('srcset'))) continue;
    const style = getComputedStyle(img);
    const border = style.boxSizing === 'border-box';
    const box = px(style.width) - (border ? px(style.paddingLeft) + px(style.paddingRight)
      + px(style.borderLeftWidth) + px(style.borderRightWidth) : 0);
    const height = px(style.height) - (border ? px(style.paddingTop) + px(style.paddingBottom)
      + px(style.borderTopWidth) + px(style.borderBottomWidth) : 0);
    // Lo que mide un píxel no se pinta: se oculta a la vista y no al lector (`sr-only`), como las
    // voces que esperan su relevo.
    if (box <= 1) continue;
    const [w, h] = [Number(source.getAttribute('width')), Number(source.getAttribute('height'))];
    const ratio = w > 0 && h > 0 ? w / h : img.naturalWidth / img.naturalHeight || box / height;
    let drawn = box;
    if (style.objectFit === 'cover') drawn = Math.max(box, height * ratio);
    if (style.objectFit === 'contain') drawn = Math.min(box, height * ratio);
    const holder = img.closest('[class]:not(.riso-duo)');
    found.push({
      name: holder ? `.${holder.className.split(' ')[0]}` : 'img',
      requested: requested(source.getAttribute('sizes') || '100vw'),
      box,
      drawn,
      natural: img.complete && img.naturalWidth ? img.naturalWidth : null,
    });
  }
  ruler.remove();
  return found;
}

// El borde de un campo de correo del boletín, con los dos colores con que se compara resueltos
// junto a él: el del borde de los campos (`--edge`) y el del mensaje de error, si lo hay.
function emailBorder(input) {
  const probe = document.createElement('span');
  probe.style.color = 'var(--edge)';
  input.after(probe);
  const edge = getComputedStyle(probe).color;
  probe.remove();
  const style = getComputedStyle(input);
  const message = document.getElementById(`${input.id}_error`)?.querySelector('.error');
  return {
    invalid: input.getAttribute('aria-invalid'),
    width: style.borderTopWidth,
    color: style.borderTopColor,
    edge,
    error: message ? getComputedStyle(message).color : null,
  };
}

// En la página: lo que se enfoca con el tabulador y se ve, si es un botón o tiene caja propia
// (fondo, borde o sombra) o esquinas propias. De cada pieza, sus esquinas sin el foco y con él, si
// con el foco se ve el anillo, y cuáles de `kinds` es. Un enlace del texto no tiene caja, y el
// anillo le pone sus esquinas. Con `onlyActive`, solo lo que ya tiene el foco.
function measureCorners([kinds, onlyActive]) {
  const corners = (e) => {
    const s = getComputedStyle(e);
    return [s.borderTopLeftRadius, s.borderTopRightRadius, s.borderBottomRightRadius, s.borderBottomLeftRadius].join(' ');
  };
  const boxed = (e) => {
    const s = getComputedStyle(e);
    return s.backgroundColor !== 'rgba(0, 0, 0, 0)' || s.backgroundImage !== 'none' || s.boxShadow !== 'none'
      || ['Top', 'Right', 'Bottom', 'Left'].some((side) => s[`border${side}Style`] !== 'none' && parseFloat(s[`border${side}Width`]) > 0);
  };
  const pieces = onlyActive
    ? [document.activeElement]
    : [...document.querySelectorAll('a[href], button, summary, input:not([type=hidden]), select, textarea, [tabindex]')]
      .filter((e) => e.tabIndex >= 0 && e.checkVisibility({ visibilityProperty: true, opacityProperty: true }))
      .filter((e) => e.matches('button, .btn') || boxed(e) || corners(e) !== '0px 0px 0px 0px');
  const found = [];
  for (const e of pieces) {
    e.focus();
    // Lo que no recibe el foco (inerte o desactivado) no cuenta.
    if (document.activeElement !== e) continue;
    const s = getComputedStyle(e);
    const focused = corners(e);
    const ring = e.matches(':focus-visible') && s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) >= 2;
    e.blur();
    const label = (e.getAttribute('aria-label') || e.textContent || e.value || '').trim().replace(/\s+/g, ' ');
    found.push({
      name: `${e.tagName.toLowerCase()}${[...e.classList].map((c) => `.${c}`).join('')} «${label.slice(0, 30)}»`,
      kinds: kinds.filter((kind) => e.matches(kind)),
      rest: corners(e),
      focused,
      ring,
    });
  }
  return found;
}

// En la página: el título de la carátula que señala `selector`, en su placa; con `short`, antes se
// cambia por ese. Cada renglón mide su interlineado (las letras de la de titulares lo desbordan un
// poco, y eso no es un corte), y se ve el que empieza antes de lo que lo recorta: el título o un
// antepasado con overflow. Lo que no debe taparlo es el mando, en la placa de la ficha, o la marca
// que la miniatura del índice dibuja en `::before`, en la esquina de abajo a la izquierda; `drawn`
// es el alto con que se dibuja: sin alto, no tapa nada y no hay nada que medir.
function measureTitle([selector, short]) {
  const title = document.querySelector(selector);
  if (!title) return null;
  const text = title.firstElementChild;
  if (short) text.textContent = short;
  const plate = title.closest('.player-consent, .rec-miniatura');
  const frame = plate.getBoundingClientRect();
  const mando = plate.querySelector('.player-mando')?.getBoundingClientRect();
  const mark = getComputedStyle(plate, '::before');
  const obstacle = mando ? mando.top : frame.top + parseFloat(mark.top);
  let clip = Infinity;
  for (let node = text; node; node = node.parentElement) {
    if (getComputedStyle(node).overflowY !== 'visible') clip = Math.min(clip, node.getBoundingClientRect().bottom);
  }
  const style = getComputedStyle(text);
  const lineHeight = parseFloat(style.lineHeight);
  const range = document.createRange();
  range.selectNodeContents(text);
  const tops = [...range.getClientRects()].filter((r) => r.width >= 1).map((r) => r.top).sort((a, b) => a - b);
  const lines = tops.filter((top, i) => i === 0 || top - tops[i - 1] > lineHeight / 2).length;
  const first = text.getBoundingClientRect().top + parseFloat(style.paddingTop) + parseFloat(style.borderTopWidth);
  let shown = 0;
  while (shown < lines && first + shown * lineHeight < clip - 0.5) shown += 1;
  const bottom = first + shown * lineHeight;
  return {
    obstacle: mando ? 'el mando' : 'la marca',
    drawn: mando ? mando.height : parseFloat(mark.height),
    fontSize: parseFloat(style.fontSize),
    lines,
    shown,
    partial: bottom > clip + 0.5 ? Math.round(bottom - clip) : 0,
    covered: Math.round((Math.min(bottom, clip) - obstacle) * 10) / 10,
    clamp: style.webkitLineClamp,
    corner: mando ? [mando.left - frame.left, frame.bottom - mando.bottom] : null,
  };
}

// En la página: cada palabra de los sellos del cierre de la portada (la pequeña y la grande) y en
// cuántos renglones va. Cuenta las cajas que da el navegador para el rango de la palabra, una por
// renglón, que no dependen del giro del sello: girarlo no cambia dónde se parte una línea. `spare`
// es lo que le sobra a la fila de sellos en su caja (si la desborda, negativo). `control` es el
// mismo recuento para la palabra grande del primer sello angostado a 60 px: si la medida ve los
// cortes, más de un renglón.
function measureSeals() {
  const list = document.querySelector('.home-cierre .pie-entidad ul');
  if (!list) return null;
  const lines = (text, start, end) => {
    const range = document.createRange();
    range.setStart(text, start);
    range.setEnd(text, end);
    return [...range.getClientRects()].filter((box) => box.width >= 1).length;
  };
  const words = [];
  for (const element of list.querySelectorAll('li .rotulo, li a')) {
    const walker = document.createTreeWalker(element, NodeFilter.SHOW_TEXT);
    for (let text = walker.nextNode(); text; text = walker.nextNode()) {
      for (const word of text.data.matchAll(/\S+/g)) {
        words.push({ text: word[0], lines: lines(text, word.index, word.index + word[0].length) });
      }
    }
  }
  const style = getComputedStyle(list);
  const tracks = style.gridTemplateColumns.split(' ').map(parseFloat);
  const used = tracks.reduce((sum, track) => sum + track, 0) + (tracks.length - 1) * parseFloat(style.columnGap);
  const room = list.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);
  const first = list.querySelector('li');
  const word = first.querySelector('a').firstChild;
  first.style.width = '60px';
  const control = lines(word, 0, word.data.length);
  first.style.width = '';
  return {
    contact: [...list.querySelectorAll('li a')].some((a) => a.getAttribute('href').startsWith('mailto:')),
    seals: list.children.length,
    words,
    spare: Math.round((room - used) * 10) / 10,
    control,
  };
}

// La obra de la portada: de cada cuartilla, dónde empieza (su fila), las cajas de su hoja, su
// título, su firma y su pie, y lo que miden sus versos; de la tarjeta que abre la plana, la caja
// de su imagen y la de su cuerpo. Antes de medir, la primera hoja suma un verso: así los versos
// de una fila no miden lo mismo, y que sus títulos empiecen a la misma altura es cosa de la
// rejilla.
function measureObra() {
  const cuartillas = [...document.querySelectorAll('.home-obra .cuartillas > .cuartilla')];
  const opening = document.querySelector('.home-obra .plana > .tarjeta--abre');
  const stanza = document.querySelector('.home-obra .cuartilla-hoja .estrofa');
  if (!cuartillas.length || !opening || !stanza) return null;
  const verse = document.createElement('span');
  verse.className = 'verso';
  verse.textContent = 'un verso de más, para que esta hoja lleve más que las otras';
  stanza.append(verse);
  const box = (element) => {
    if (!element) return null;
    const { top, right, bottom, left } = element.getBoundingClientRect();
    return { top, right, bottom, left };
  };
  const verses = (sheet) => {
    const stanzas = sheet ? [...sheet.querySelectorAll('.estrofa')] : [];
    if (!stanzas.length) return 0;
    return stanzas.at(-1).getBoundingClientRect().bottom - stanzas[0].getBoundingClientRect().top;
  };
  return {
    cuartillas: cuartillas.map((li) => ({
      name: li.querySelector('.cuartilla-titulo').textContent.trim(),
      row: li.getBoundingClientRect().top,
      hoja: box(li.querySelector('.cuartilla-hoja')),
      titulo: box(li.querySelector('.cuartilla-titulo')),
      firma: box(li.querySelector('.cuartilla-firma')),
      pie: box(li.querySelector('.cuartilla-pie')),
      verses: verses(li.querySelector('.cuartilla-hoja')),
    })),
    image: box(opening.querySelector('.tarjeta-imagen')),
    body: box(opening.querySelector('.tarjeta-cuerpo')),
  };
}

// La frase más larga que puede llevar una tarjeta de texto sin imagen ni tapa (`card_quote`, en
// apps/content/templatetags/tarjetas.py: hasta CARD_QUOTE_LETTERS letras, más los puntos
// suspensivos del corte), en tres hechuras que parten sus renglones de maneras distintas: muchas
// palabras cortas, palabras muy largas y una mezcla. test_tarjetas.py las mide contra esa
// constante.
const LONGEST_QUOTES = [
  'Oda a los que llegan tarde a la lectura con el paraguas goteando y el abrigo abierto y la disculpa ya preparada en la boca, que se quedan de pie junto…',
  'La desterritorialización contemporánea del lenguaje poético latinoamericano supone, inevitablemente, una reconfiguración epistemológica imprescindible…',
  'Nadie nos dijo que la poesía también era esto: llegar temprano, acomodar las sillas, probar el micrófono y esperar a que alguien, cualquiera, venga al…',
];

// Pone arriba de cada tarjeta de la plana de la portada, en lugar de lo que lleve, el recuadro de
// la frase de un texto sin imagen ni tapa, todavía sin frase. Con el DOM y no con HTML: la CSP no
// deja pasar atributos style, y el recuadro toma su medida de la hoja de estilos. Devuelve cuántas
// tarjetas tiene la plana.
function quoteBoxes() {
  const cards = [...document.querySelectorAll('.home-obra .plana > .tarjeta')];
  for (const card of cards) {
    const box = card.querySelector('.tarjeta-imagen');
    const quote = document.createElement('p');
    quote.className = 'tarjeta-cita';
    box.className = 'tarjeta-imagen tarjeta-imagen--cita';
    box.replaceChildren(quote);
  }
  return cards.length;
}

// Lo que le sobra a cada recuadro de frase de la plana con cada frase de `quotes`, con la letra
// que le toca a su ancho: a lo alto, entre su relleno y la frase (`high`), y a lo ancho, entre la
// frase y lo que dibuja (`wide`), que una palabra más larga que el renglón desborda. Negativo, la
// frase no cabe, y el recuadro, que no crece con ella, la corta.
function quoteSpare(quotes) {
  const boxes = [...document.querySelectorAll('.home-obra .plana .tarjeta-imagen--cita')];
  return boxes.flatMap((box, card) => {
    const quote = box.querySelector('.tarjeta-cita');
    const style = getComputedStyle(box);
    const room = box.clientHeight - parseFloat(style.paddingTop) - parseFloat(style.paddingBottom);
    return quotes.map((text, index) => {
      quote.textContent = text;
      return {
        card,
        index,
        box: Math.round(box.getBoundingClientRect().width),
        size: getComputedStyle(quote).fontSize,
        high: Math.round((room - quote.getBoundingClientRect().height) * 10) / 10,
        wide: quote.clientWidth - quote.scrollWidth,
      };
    });
  });
}

// La portada de arriba abajo: el aire de arriba de cada bloque del telón (`.home-block`), salvo
// la banda que sigue a otra, que con ella es una sola superficie, y la próxima actividad, que es
// un recuadro con su propio margen; dónde empieza su primer poema y si la obra va justo después
// de la hoja.
function measurePortada() {
  const blocks = [...document.querySelectorAll('.portada-telon > .home-block')]
    .filter((block) => !block.matches('.band + .band, .next-event'))
    .map((block) => ({
      name: [...block.classList].find((name) => !['home-block', 'band', 'sangre'].includes(name)),
      air: parseFloat(getComputedStyle(block).paddingTop),
    }));
  const poem = document.querySelector('.home-obra .cuartilla');
  const hoja = document.querySelector('.portada-telon > .hero');
  return {
    blocks,
    firstPoem: poem ? poem.getBoundingClientRect().top + scrollY : null,
    obraAfterHoja: Boolean(hoja?.nextElementSibling?.matches('.home-obra')),
  };
}

// Las filas de las tarjetas o de las cuartillas de un índice: dónde empieza cada fila, cuántas
// piezas lleva, el aire que la separa de la anterior (`gap`) y, en las cuartillas, dónde empieza
// cada parte de cada una (la hoja, el título, la firma y el pie), que una fila alinea.
function measureIndexRows() {
  const items = [...document.querySelectorAll('main :is(.tarjetas, .cuartillas) > :is(.tarjeta, .cuartilla)')];
  const rows = [];
  for (const item of items) {
    const box = item.getBoundingClientRect();
    const top = box.top + scrollY;
    let row = rows.find((candidate) => Math.abs(candidate.top - top) < 2);
    if (!row) rows.push((row = { top, bottom: 0, count: 0, parts: [] }));
    row.count += 1;
    row.bottom = Math.max(row.bottom, box.bottom + scrollY);
    if (item.matches('.cuartilla')) {
      row.parts.push(['hoja', 'titulo', 'firma', 'pie'].map((part) => item.querySelector(`.cuartilla-${part}`).getBoundingClientRect().top + scrollY));
    }
  }
  return {
    rows: rows.map((row, index) => ({ count: row.count, gap: index ? Math.round(row.top - rows[index - 1].bottom) : null, parts: row.parts })),
    overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
  };
}

// El pie: cuánto se sale el más desbordado de sus grupos de enlaces de la columna del mapa, qué
// otras piezas del pie toca alguno de ellos y si el boletín va en la misma fila que los grupos.
function measureFoot() {
  const foot = document.querySelector('.site-foot');
  const box = (selector) => foot.querySelector(selector).getBoundingClientRect();
  const column = box('.foot-groups');
  const groups = [...foot.querySelectorAll('.foot-groups > .foot-group')].map((group) => group.getBoundingClientRect());
  const meets = (a, b) => a.left < b.right - 0.5 && b.left < a.right - 0.5 && a.top < b.bottom - 0.5 && b.top < a.bottom - 0.5;
  const news = box('.newsletter');
  return {
    groups: groups.length,
    spill: Math.round(Math.max(0, ...groups.map((group) => Math.max(group.right - column.right, column.left - group.left)))),
    touched: ['.foot-identidad', '.newsletter', '.foot-legal'].filter((piece) => groups.some((group) => meets(group, box(piece)))),
    oneRow: news.top < column.bottom && column.top < news.bottom,
  };
}

// Dónde están, en la ventana, la imagen de la portada y la hoja que sube sobre ella.
function portadaTops() {
  return {
    arte: document.querySelector('.portada-arte').getBoundingClientRect().top,
    hoja: document.querySelector('.portada-telon > .hero').getBoundingClientRect().top,
  };
}

// El paso de una página a otra (estados.css, «Entre páginas»), detenido en su primer cuadro: la
// página nueva anota sus tipos y lo que anima, y para todas sus animaciones en cuanto empiezan.
// Va en cada página antes que sus guiones (addInitScript).
function pauseThePageTransition() {
  window.addEventListener('pagereveal', (event) => {
    const transition = event.viewTransition;
    window.pageTransition = { state: transition ? 'running' : 'none' };
    if (!transition) return;
    transition.ready.then(
      () => {
        for (const animation of document.getAnimations()) animation.pause();
        window.pageTransition = {
          state: 'paused',
          types: [...transition.types],
          parts: [...new Set(document.getAnimations().map((a) => a.effect.pseudoElement).filter(Boolean))],
        };
      },
      (error) => {
        window.pageTransition = { state: `skipped: ${error.message}` };
      }
    );
  });
}

// En la página: el filete del título de sección de la portada que dice `text`, si es enlace.
// `shown` es el largo que se ve: el del filete menos lo que tapa su recorte por la derecha, que
// el navegador da como un largo, un porcentaje o `calc(p% - q px)`, también a mitad de una
// transición. `firma` es el largo del filete de un título que no es enlace, y `transitions`, la
// duración de cada transición de su recorte en curso.
function sectionTitleLine(text) {
  const link = [...document.querySelectorAll('.seccion-cabeza h2 > a')].find((a) => a.textContent.trim() === text);
  if (!link) return null;
  const title = link.parentElement;
  const line = getComputedStyle(title, '::after');
  const width = parseFloat(line.width);
  const inset = line.clipPath.match(/^inset\((.*)\)$/);
  const sides = inset ? inset[1].match(/calc\([^)]*\)|-?[\d.]+(?:px|%)?/g) : [];
  const right = sides.length > 1 ? sides[1] : (sides[0] ?? '0px');
  const calc = right.match(/^calc\((-?[\d.]+)% ([-+]) (-?[\d.]+)px\)$/);
  let cut = parseFloat(right);
  if (calc) cut = (parseFloat(calc[1]) / 100) * width + (calc[2] === '-' ? -1 : 1) * parseFloat(calc[3]);
  else if (right.endsWith('%')) cut = (parseFloat(right) / 100) * width;
  const unlinked = [...document.querySelectorAll('.seccion-cabeza[data-territorio] h2')].find((h2) => !h2.querySelector('a'));
  const style = getComputedStyle(link);
  return {
    shown: width - cut,
    title: link.getBoundingClientRect().width,
    firma: unlinked ? parseFloat(getComputedStyle(unlinked, '::after').width) : NaN,
    underlined: style.textDecorationLine !== 'none',
    recolored: style.color !== getComputedStyle(title).color,
    focused: link.matches(':focus-visible'),
    transitions: document
      .getAnimations()
      .filter((animation) => animation.transitionProperty === 'clip-path' && animation.effect.target === title)
      .map((animation) => animation.effect.getComputedTiming().duration),
  };
}

// En la página: el pliego `i` de la tirada apilada. `shift` es cuánto se asoma: su `transform` solo
// lleva el asomo, porque la pila coloca cada pliego con `translate` y `rotate`. `center` es el
// centro de su caja en la pantalla, y `transitions`, la duración de cada transición del asomo en
// curso.
function tiradaSheet(i) {
  const sheet = document.querySelectorAll('[data-tirada].con-js .pliego')[i];
  if (!sheet) return null;
  const style = getComputedStyle(sheet);
  const box = sheet.getBoundingClientRect();
  return {
    current: sheet.hasAttribute('aria-current'),
    hovered: sheet.matches(':hover'),
    shift: new DOMMatrix(style.transform).m41,
    center: (box.left + box.right) / 2,
    tinta: style.getPropertyValue('--tinta'),
    sobre: style.getPropertyValue('--sobre'),
    transitions: sheet
      .getAnimations()
      .filter((animation) => animation.transitionProperty === 'transform')
      .map((animation) => animation.effect.getComputedTiming().duration),
  };
}

// En la página: un punto de la pantalla donde se ve el pliego `i`, vecino del de arriba, en la
// franja que deja ver junto a él, a media altura. Null si ahí se ve otra cosa.
function tiradaStripPoint(i) {
  const sheets = [...document.querySelectorAll('[data-tirada].con-js .pliego')];
  const top = sheets.findIndex((sheet) => sheet.hasAttribute('aria-current'));
  const front = sheets[top].getBoundingClientRect();
  const box = sheets[i].getBoundingClientRect();
  const x = i > top ? (front.right + box.right) / 2 : (box.left + front.left) / 2;
  const y = (front.top + front.bottom) / 2;
  return document.elementFromPoint(x, y)?.closest('.pliego') === sheets[i] ? [x, y] : null;
}

// En la página: un punto donde el pliego `i`, de los de abajo, asoma bajo el de encima a menos
// de --s2 de su borde de atrás, el que deja libre al asomarse. Si nada se lo conservara al
// puntero, ahí temblaría: al asomarse lo dejaría fuera, volvería y lo encontraría otra vez. El
// punto y el que tiene 2 px a la derecha muestran el pliego, para que el pulso de la mano no
// cruce a otro. Null si el pliego no asoma así por ningún lado.
function tiradaTrailingCorner(i) {
  const sheets = [...document.querySelectorAll('[data-tirada].con-js .pliego')];
  const sheet = sheets[i];
  const side = i > sheets.findIndex((p) => p.hasAttribute('aria-current')) ? 1 : -1;
  const s2 = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--s2'));
  const turn = ((parseFloat(getComputedStyle(sheet).rotate) || 0) * Math.PI) / 180;
  const [dx, dy] = [Math.cos(turn) * side * s2, Math.sin(turn) * side * s2];
  const shows = (x, y) => document.elementFromPoint(x, y)?.closest('.pliego') === sheet;
  const box = sheet.getBoundingClientRect();
  // Girado unos grados, su borde de atrás cae en los primeros 64 px de su caja por ese lado.
  const [from, to] = side > 0 ? [box.left, box.left + 64] : [box.right - 64, box.right];
  const found = [];
  for (let x = Math.ceil(from); x <= to; x += 2) {
    for (let y = Math.ceil(box.top); y <= box.bottom; y += 2) {
      if (x < 0 || y < 0 || x + 2 >= innerWidth || y >= innerHeight || !shows(x, y) || !shows(x + 2, y)) continue;
      if (!document.elementsFromPoint(x - dx, y - dy).some((element) => sheet.contains(element))) found.push([x, y]);
    }
  }
  return found.length ? found[Math.floor(found.length / 2)] : null;
}

// En la página: el pliego `i` cuadro a cuadro durante `ms`: cuánto se asoma, el centro de su
// caja y si el puntero está encima.
function watchTiradaSheet([i, ms]) {
  const sheet = document.querySelectorAll('[data-tirada].con-js .pliego')[i];
  return new Promise((done) => {
    const frames = [];
    const end = performance.now() + ms;
    (function frame() {
      const box = sheet.getBoundingClientRect();
      frames.push({
        shift: new DOMMatrix(getComputedStyle(sheet).transform).m41,
        center: (box.left + box.right) / 2,
        hovered: sheet.matches(':hover'),
      });
      if (performance.now() < end) requestAnimationFrame(frame);
      else done(frames);
    })();
  });
}

// Pulsa un enlace como quien lee, con el dedo en el teléfono y con el puntero en la pantalla
// ancha: con `scroll`, lo deja a la vista cerca del borde de abajo, como al terminar de leer;
// guarda la pantalla de antes y espera a que la página nueva empiece su paso. Devuelve esa
// pantalla, la caja del enlace, cuánto se había bajado y lo que anotó la página nueva. Las
// capturas van a la escala del dispositivo: a escala CSS, Chrome cambia un momento la ventana del
// teléfono emulado y la página baja hasta el final.
async function followLink(page, selector, scroll, touch) {
  const link = page.locator(selector).first();
  if (scroll) {
    await link.evaluate((a) => window.scrollTo(0, a.getBoundingClientRect().top + window.scrollY - window.innerHeight + 140));
  }
  if (!touch) await link.hover();
  // Lo que se mueve solo al bajar (la cápsula) y el color del enlace bajo el puntero, ya quietos.
  await page.waitForTimeout(SETTLE_MS);
  const box = await link.boundingBox();
  const scrolled = await page.evaluate(() => window.scrollY);
  const href = await link.getAttribute('href');
  const before = await page.screenshot();
  await page.evaluate(() => {
    window.pageTransition = undefined;
  });
  if (touch) await link.tap();
  else await link.click();
  await page.waitForFunction(() => window.pageTransition && window.pageTransition.state !== 'running', null, { timeout: 5000 });
  expect(new URL(page.url()).pathname === new URL(href, BASE).pathname, `${href} llevó a ${routeOf(page.url())}`);
  return { before, box, scrolled, transition: await page.evaluate(() => window.pageTransition) };
}

// Cuánto de la pantalla cambia entre dos capturas, sin contar lo de dentro de las cajas de `holes`
// (en píxeles CSS). Chrome pinta la foto de la transición con otro suavizado que la página (en el teléfono, a
// otra escala), así que las dos se reducen a píxeles CSS (`width`) y se desenfocan un píxel, y
// solo cuenta lo que cambia más de SHADE en algún canal. En las mediciones, el suavizado cambia
// menos del 0,01 % de la pantalla y bajar la página un solo píxel, más del 2 %: SAME_SCREEN queda
// entre los dos.
const SHADE = 48;
const SAME_SCREEN = 0.001;
async function changedShare(context, width, first, second, holes) {
  const blank = await context.newPage();
  try {
    return await blank.evaluate(
      async ([first, second, width, holes, shade]) => {
        const load = (src) =>
          new Promise((resolve, reject) => {
            const image = new Image();
            image.onload = () => resolve(image);
            image.onerror = () => reject(new Error('no se pudo leer una captura'));
            image.src = src;
          });
        const [a, b] = await Promise.all([load(first), load(second)]);
        if (a.width !== b.width || a.height !== b.height) return 1;
        const height = Math.round((a.height * width) / a.width);
        const pixels = (image) => {
          const reduced = document.createElement('canvas');
          reduced.width = width;
          reduced.height = height;
          const drawing = reduced.getContext('2d');
          drawing.imageSmoothingQuality = 'high';
          drawing.drawImage(image, 0, 0, width, height);
          const blurred = document.createElement('canvas');
          blurred.width = width;
          blurred.height = height;
          const blurring = blurred.getContext('2d', { willReadFrequently: true });
          blurring.filter = 'blur(1px)';
          blurring.drawImage(reduced, 0, 0);
          return blurring.getImageData(0, 0, width, height).data;
        };
        const [pa, pb] = [pixels(a), pixels(b)];
        const inHole = (x, y) =>
          holes.some((hole) => x >= hole.x && x <= hole.x + hole.width && y >= hole.y && y <= hole.y + hole.height);
        let changed = 0;
        let counted = 0;
        for (let i = 0; i < pa.length; i += 4) {
          const x = (i / 4) % width;
          if (inHole(x, Math.floor(i / 4 / width))) continue;
          counted += 1;
          const difference = Math.max(...[0, 1, 2].map((c) => Math.abs(pa[i + c] - pb[i + c])));
          if (difference > shade) changed += 1;
        }
        return changed / counted;
      },
      [`data:image/png;base64,${first.toString('base64')}`, `data:image/png;base64,${second.toString('base64')}`, width, holes, SHADE]
    );
  } finally {
    await blank.close();
  }
}

// Cuántos píxeles de cada zona de una captura se apartan más de SHADE, en algún canal, del color de
// su punto de referencia: lo que se pinta donde solo debería verse el papel. Las zonas van en
// píxeles CSS, y la captura se reduce a ellos sin desenfocar: lo que se busca es un trazo de 1 px.
async function offColorPixels(context, width, shot, zones) {
  const blank = await context.newPage();
  try {
    return await blank.evaluate(
      async ([src, width, zones, shade]) => {
        const image = await new Promise((resolve, reject) => {
          const loaded = new Image();
          loaded.onload = () => resolve(loaded);
          loaded.onerror = () => reject(new Error('no se pudo leer una captura'));
          loaded.src = src;
        });
        const height = Math.round((image.height * width) / image.width);
        const canvas = document.createElement('canvas');
        canvas.width = width;
        canvas.height = height;
        const drawing = canvas.getContext('2d', { willReadFrequently: true });
        drawing.imageSmoothingQuality = 'high';
        drawing.drawImage(image, 0, 0, width, height);
        const data = drawing.getImageData(0, 0, width, height).data;
        const color = (x, y) => data.slice((y * width + x) * 4, (y * width + x) * 4 + 3);
        return zones.map(({ reference, x, y, w, h }) => {
          const paper = color(Math.round(reference.x), Math.round(reference.y));
          let off = 0;
          for (let row = Math.max(0, Math.round(y)); row < Math.min(height, Math.round(y + h)); row += 1) {
            for (let column = Math.max(0, Math.round(x)); column < Math.min(width, Math.round(x + w)); column += 1) {
              const pixel = color(column, row);
              if ([0, 1, 2].some((c) => Math.abs(pixel[c] - paper[c]) > shade)) off += 1;
            }
          }
          return off;
        });
      },
      [`data:image/png;base64,${shot.toString('base64')}`, width, zones, SHADE]
    );
  } finally {
    await blank.close();
  }
}

const percent = (share) => `${(share * 100).toFixed(2).replace('.', ',')} %`;

// Lo que lleva nombre en el paso de una página a otra: la página, la cabecera y el título que
// viaja. Otra pieza con nombre en las dos páginas iría de su lugar en una al de la otra, también
// en vertical: `strangers` dice cuáles viajan además.
const TRAVELLERS = new Set(['root', 'cabecera', 'titulo']);
const strangers = (transition) =>
  transition.parts
    .map((part) => part.match(/^::view-transition-group\((.+)\)$/)?.[1])
    .filter((name) => name && !TRAVELLERS.has(name));

// La caja de un enlace con 8 px de margen: lo que cambia con el puntero o el dedo encima (su
// subrayado) y, en un título que viaja, su propia foto.
const around = (box) => ({ x: box.x - 8, y: box.y - 8, width: box.width + 16, height: box.height + 16 });

// En la página nueva, a mitad del paso: cuánto se desplazan (x, y) la hoja vieja, la nueva y el
// grupo que las lleva, y la opacidad de la nueva.
function midway() {
  for (const animation of document.getAnimations()) {
    animation.currentTime = animation.effect.getComputedTiming().endTime / 2;
  }
  const style = (part) => getComputedStyle(document.documentElement, part);
  const moved = (part) => {
    const { transform } = style(part);
    if (transform === 'none') return [0, 0];
    const matrix = new DOMMatrixReadOnly(transform);
    return [Math.round(matrix.m41 * 10) / 10, Math.round(matrix.m42 * 10) / 10];
  };
  return {
    old: moved('::view-transition-old(root)'),
    new: moved('::view-transition-new(root)'),
    group: moved('::view-transition-group(root)'),
    newOpacity: Number(style('::view-transition-new(root)').opacity),
  };
}

// En la página nueva, en el primer cuadro: dónde empieza el título que viaja (x, y, ancho, alto).
function titleStart() {
  const style = getComputedStyle(document.documentElement, '::view-transition-group(titulo)');
  const matrix = new DOMMatrixReadOnly(style.transform);
  return [matrix.m41, matrix.m42, parseFloat(style.width), parseFloat(style.height)];
}

const CHECKS = [
  {
    name: 'Las páginas de pages.txt cargan sin errores y sin desbordar a lo ancho',
    widths: [951, 375],
    async run({ page }) {
      const overflowing = [];
      for (const route of PAGES) {
        await visit(page, route);
        const [scroll, client] = await page.evaluate(() => [
          document.documentElement.scrollWidth,
          document.documentElement.clientWidth,
        ]);
        if (scroll > client) overflowing.push(`${route} (${scroll} px en ${client})`);
      }
      expect(PAGES.length >= 10, `pages.txt solo tiene ${PAGES.length} páginas`);
      expect(!overflowing.length, `desbordan: ${overflowing.join(', ')}`);
    },
  },
  {
    name: 'Cada imagen pide con su sizes el ancho al que se pinta',
    // Las columnas de una rejilla cambian donde cabe una más, entre los cortes: también a 600,
    // 1050, 1366 y 1600 px, donde las del sitio tienen otra cuenta que a 951 y a 390.
    widths: [951, 390, 600, 1050, 1366, 1600],
    async run({ page }) {
      const wrong = new Map();
      let measured = 0;
      let confirmed = 0;
      const round = (value) => Math.round(value);
      for (const route of IMAGE_PAGES) {
        await visit(page, route);
        await page.evaluate(() => document.fonts.ready);
        for (const image of await page.evaluate(measureImages)) {
          measured += 1;
          const problems = [];
          if (image.natural !== null) {
            confirmed += 1;
            // Si Chrome no pidió lo que lee esta prueba, la prueba no sabe leer ese `sizes`.
            if (Math.abs(image.natural - image.requested) > 1) {
              problems.push(`Chrome pidió ${image.natural} px y la prueba leyó ${round(image.requested)}`);
            }
          }
          const low = Math.min(image.box, image.drawn) * (1 - SIZES_MARGIN) - SIZES_SLACK;
          const high = Math.max(image.box, image.drawn) * (1 + SIZES_MARGIN) + SIZES_SLACK;
          if (image.requested < low || image.requested > high) {
            const drawn = round(image.drawn) === round(image.box) ? '' : ` (dibujada, ${round(image.drawn)})`;
            problems.push(`pide ${round(image.requested)} px y se pinta a ${round(image.box)}${drawn}`);
          }
          for (const problem of problems) {
            const key = `${route} ${image.name}: ${problem}`;
            wrong.set(key, (wrong.get(key) || 0) + 1);
          }
        }
      }
      // Control: hay imágenes que medir, y en las que ya cargaron Chrome dice lo mismo que la prueba.
      expect(measured >= IMAGE_PAGES.length && confirmed > 0, `solo se midieron ${measured} imágenes (${confirmed} cargadas)`);
      const listed = [...wrong].map(([key, count]) => (count > 1 ? `${key} (×${count})` : key));
      expect(!listed.length, `no piden lo que pintan: ${listed.join('; ')}`);
    },
  },
  {
    name: 'Los controles de la cabecera miden 44 px o más (en el teléfono, con «Menú» abierto)',
    widths: [951, 375],
    async run({ page }, width) {
      await visit(page, '/registros/');
      if (width === 375) await page.click('.nav-disclosure summary');
      const controls = await page.evaluate(() =>
        [...document.querySelectorAll('.masthead a, .masthead summary, .masthead button')]
          .filter((el) => el.checkVisibility({ visibilityProperty: true }))
          .map((el) => ({
            label: (el.getAttribute('aria-label') || el.textContent).trim().replace(/\s+/g, ' '),
            height: el.getBoundingClientRect().height,
          }))
      );
      // Control: se midió la barra entera, no una cabecera vacía.
      expect(controls.length >= 8, `solo se ven ${controls.length} controles en la cabecera`);
      const small = controls.filter((c) => c.height < MIN_TARGET);
      expect(!small.length, `bajo 44 px: ${small.map((c) => `«${c.label}» ${c.height.toFixed(1)} px`).join(', ')}`);
    },
  },
  {
    name: '«Menú» abre el mapa del sitio y Escape lo cierra con el foco de vuelta',
    widths: [375],
    async run({ page }) {
      await visit(page, '/registros/');
      const menu = page.locator('.nav-disclosure');
      await menu.locator('summary').click();
      const links = await menu.evaluate((d) => [...d.querySelectorAll('a')].filter((a) => a.checkVisibility()).length);
      expect(links >= 5, `con «Menú» abierto se ven ${links} enlaces`);
      await page.keyboard.press('Escape');
      const [open, focusBack] = await menu.evaluate((d) => [d.open, document.activeElement === d.querySelector('summary')]);
      expect(!open, 'Escape no cierra el menú');
      expect(focusBack, 'al cerrar con Escape, el foco no vuelve a «Menú»');
    },
  },
  {
    name: 'Al tabular fuera de «Menú» abierto, el menú se cierra sin mover el foco y lo enfocado se ve',
    widths: [375],
    async run({ page }) {
      await visit(page, '/registros/');
      const menu = page.locator('.nav-disclosure');
      await menu.locator('summary').click();
      expect(await menu.evaluate((d) => d.open), '«Menú» no abre');
      // Dónde está el foco, y si lo que hay en su centro es él o lo tapa otra cosa.
      const focus = () =>
        page.evaluate(() => {
          const el = document.activeElement;
          const box = el.getBoundingClientRect();
          const hit = document.elementFromPoint(box.left + box.width / 2, box.top + box.height / 2);
          return {
            label: (el.getAttribute('aria-label') || el.textContent).trim().replace(/\s+/g, ' ').slice(0, 40),
            inMenu: !!el.closest('.nav-disclosure'),
            inPage: !!el.closest('main'),
            open: document.querySelector('.nav-disclosure').open,
            covered: !el.contains(hit),
          };
        });
      let state = await focus();
      for (let i = 0; i < 40 && state.inMenu; i += 1) {
        await page.keyboard.press('Tab');
        state = await focus();
      }
      expect(!state.inMenu, 'el tabulador no sale de «Menú»');
      // El guion mira adónde llegó el foco una vez terminado el cambio: el cierre llega después.
      await until(async () => !(await menu.evaluate((d) => d.open)), 1000);
      state = await focus();
      expect(!state.open, `con el foco en «${state.label}», «Menú» sigue abierto`);
      expect(state.label === 'Buscar', `al cerrarse, el foco no se queda en lo que sigue a «Menú» sino en «${state.label}»`);
      for (let i = 0; i < 10 && !state.inPage; i += 1) {
        await page.keyboard.press('Tab');
        state = await focus();
      }
      expect(state.inPage, 'el tabulador no llega a la página');
      expect(!state.covered, `«${state.label}» tiene el foco y queda tapado`);
    },
  },
  {
    name: 'La lupa abre el buscador con el foco en el campo, busca en vivo y Escape la cierra',
    widths: [951, 375],
    async run({ page }) {
      await visit(page, '/registros/');
      await page.click('.busqueda summary');
      // El evento `toggle` llega en una tarea posterior al clic: el foco se espera.
      const inField = await page
        .waitForFunction(() => document.activeElement.matches('.busqueda input[type="search"]'), null, { timeout: 2000 })
        .then(() => true, () => false);
      expect(inField, 'al abrir la lupa, el foco no va al campo');
      await page.keyboard.type('casa');
      const found = await page
        .waitForFunction(() => document.querySelector('.busqueda-resultados a'), null, { timeout: 5000 })
        .then(() => true, () => false);
      expect(found, 'escribir «casa» no trae resultados al panel (htmx)');
      await page.keyboard.press('Escape');
      const [open, focusBack] = await page.evaluate(() => {
        const panel = document.querySelector('.busqueda');
        return [panel.open, document.activeElement === panel.querySelector('summary')];
      });
      expect(!open, 'Escape no cierra el buscador');
      expect(focusBack, 'al cerrar con Escape, el foco no vuelve a la lupa');
    },
  },
  {
    name: 'A media portada, abrir la lupa, buscar y cerrarla con Escape no desplazan la página',
    widths: [951, 375],
    async run({ page }) {
      // La lupa y su campo están en la cabecera fija: al darles el foco, el navegador los
      // creería tapados por el relleno de arriba de la página y la desplazaría.
      await visit(page, '/');
      await page.mouse.wheel(0, 800);
      await page.waitForFunction(() => document.documentElement.getAttribute('data-barra') === 'pildora', null, { timeout: 3000 });
      await page.waitForTimeout(SETTLE_MS);
      const at = () => page.evaluate(() => Math.round(window.scrollY));
      const start = await at();
      expect(start > 0, 'la portada no bajó: no hay desplazamiento que medir');
      await page.focus('.busqueda summary');
      await page.keyboard.press('Enter');
      await page.waitForFunction(() => document.activeElement.matches('.busqueda input[type="search"]'), null, { timeout: 2000 });
      const opened = await at();
      await page.keyboard.type('casa');
      await page.waitForFunction(() => document.querySelector('.busqueda-resultados a'), null, { timeout: 5000 });
      const searched = await at();
      await page.keyboard.press('Escape');
      await page.waitForFunction(() => document.activeElement.matches('.busqueda summary'), null, { timeout: 2000 });
      const closed = await at();
      expect(
        [opened, searched, closed].every((y) => y === start),
        `la página estaba a ${start} px y quedó a ${opened} al abrir la lupa, a ${searched} al buscar y a ${closed} al cerrarla`
      );
    },
  },
  {
    name: 'La lupa no busca con una letra y anuncia una sola vez cuántos resultados hay, sin leerlos',
    widths: [951, 375],
    async run({ page }) {
      await visit(page, '/registros/');
      const searches = [];
      page.on('request', (request) => {
        if (request.url().includes('/buscar/')) searches.push(request.url());
      });
      await page.click('.busqueda summary');
      await page.waitForFunction(() => document.activeElement.matches('.busqueda input[type="search"]'), null, { timeout: 2000 });
      // Lo que oye el lector: cada texto nuevo de la región de estado de la lupa.
      await page.evaluate(() => {
        const status = document.querySelector('.busqueda [role="status"]');
        window.announced = [];
        new MutationObserver(() => {
          const text = status.textContent.trim();
          if (text) window.announced.push(text);
        }).observe(status, { childList: true, characterData: true, subtree: true });
      });
      await page.keyboard.type('c');
      await page.waitForTimeout(SETTLE_MS);
      expect(!searches.length, 'con una sola letra, la lupa busca igual');
      await page.keyboard.type('asa');
      const found = await page
        .waitForFunction(() => document.querySelector('.busqueda-resultados a'), null, { timeout: 5000 })
        .then(() => true, () => false);
      expect(found, 'escribir «casa» no trae resultados al panel (htmx)');
      await page.waitForTimeout(SETTLE_MS);
      const [announced, live] = await page.evaluate(() => [
        window.announced,
        !!document.querySelector('.busqueda-resultados').closest('[aria-live], [role="status"], [role="alert"], [role="log"]'),
      ]);
      expect(!live, 'los resultados van en una región viva: el lector los lee enteros en cada pausa');
      expect(
        announced.length === 1 && /^\d+ resultados? para “casa”$/.test(announced[0]),
        `la lupa anunció ${JSON.stringify(announced)}`
      );
      // Al borrar hasta dejar una letra, se va lo que ya no corresponde a lo escrito.
      for (let i = 0; i < 3; i += 1) await page.keyboard.press('Backspace');
      await page.waitForTimeout(SETTLE_MS);
      const left = await page.evaluate(() =>
        ['.busqueda-resultados', '.busqueda [role="status"]'].map((s) => document.querySelector(s).textContent.trim()).join('')
      );
      expect(!left, `con una letra queda «${left.slice(0, 60)}»`);
      expect(searches.length === 1, `la lupa buscó ${searches.length} veces`);
    },
  },
  {
    name: 'Un correo que el sitio no acepta vuelve a su campo, con lo escrito, el error al lado, su borde de error y el foco',
    widths: [951, 375],
    async run({ page }) {
      await visit(page, '/textos/');
      const field = page.locator('footer input[name="email"]');
      const plain = await field.evaluate(emailBorder);
      expect(plain.invalid === null, `sin enviar, el campo ya lleva aria-invalid="${plain.invalid}"`);
      expect(plain.color === plain.edge, `sin error, el borde del campo es ${plain.color}, y no ${plain.edge}, el de los campos`);
      // «ana@correo» lo acepta el navegador (no pide punto en el dominio) y Django no.
      await field.fill('ana@correo');
      await Promise.all([page.waitForURL('**/novedades/'), field.press('Enter')]);
      // `autofocus` lo aplica Chrome al pintar, que puede llegar después de `load`. Si el foco no
      // llega, la comprobación de abajo dice dónde quedó.
      await page
        .waitForFunction(() => document.activeElement && document.activeElement.name === 'email', null, { timeout: 2000 })
        .catch(() => {});
      await afterThePageTransition(page);
      const state = await page.evaluate(() => {
        const input = document.activeElement;
        const error = document.getElementById(`${input.id}_error`);
        const [a, b] = [input, error].map((e) => e && e.getBoundingClientRect());
        const hit = a && document.elementFromPoint(a.left + a.width / 2, a.top + a.height / 2);
        return {
          focused: input.name,
          value: input.value,
          fields: document.querySelectorAll('input[name="email"]').length,
          error: error ? error.textContent.trim() : null,
          near: !!(a && b) && b.top >= a.top && b.top - a.bottom < 80,
          covered: !input.contains(hit),
        };
      });
      expect(state.focused === 'email', `el foco está en «${state.focused}», no en el correo`);
      expect(state.value === 'ana@correo', `el campo trae «${state.value}»`);
      expect(state.fields === 1, `la página tiene ${state.fields} campos de correo`);
      expect(state.error === 'Revisa el correo ingresado.', `el error dice «${state.error}»`);
      expect(state.near, 'el error no está junto al campo');
      expect(!state.covered, 'el campo con el foco queda tapado');
      const marked = await page.locator('input[name="email"]').evaluate(emailBorder);
      expect(marked.invalid === 'true', `con el error, el campo lleva aria-invalid="${marked.invalid}"`);
      expect(
        parseFloat(marked.width) > parseFloat(plain.width) && marked.color === marked.error,
        `con el error, el borde del campo es de ${marked.width} en ${marked.color}: sin error es de ${plain.width}, y el error va en ${marked.error}`
      );
    },
  },
  {
    name: 'Los campos trampa de los formularios no se ven',
    widths: [951, 375],
    async run({ page }) {
      for (const route of ['/textos/', '/enviar/']) {
        await visit(page, route);
        const traps = await page.locator('input[name="apodo"]').evaluateAll((inputs) =>
          inputs.map((input) => input.checkVisibility({ opacityProperty: true }))
        );
        expect(traps.length > 0, `${route}: no hay campo trampa que medir`);
        expect(!traps.some(Boolean), `${route}: el campo trampa se ve`);
      }
    },
  },
  {
    name: 'Al bajar, la cabecera pasa a la cápsula, y al volver arriba se recupera',
    widths: [951],
    async run({ page }) {
      await visit(page, '/registros/');
      const capsule = () => page.evaluate(() => document.documentElement.getAttribute('data-barra'));
      expect((await capsule()) === 'arriba', `la página abre con data-barra=${await capsule()}`);
      await page.mouse.wheel(0, 800);
      const down = await page
        .waitForFunction(() => document.documentElement.getAttribute('data-barra') === 'pildora', null, { timeout: 3000 })
        .then(() => true, () => false);
      expect(down, 'al bajar no aparece la cápsula');
      await page.evaluate(() => window.scrollTo(0, 0));
      const up = await page
        .waitForFunction(() => document.documentElement.getAttribute('data-barra') === 'arriba', null, { timeout: 3000 })
        .then(() => true, () => false);
      expect(up, 'al volver arriba sigue la cápsula');
    },
  },
  {
    name: 'La portada se reconoce por su marca: arriba no tiene cabecera y la cápsula llega sin transición de vista',
    widths: [951],
    async run({ page }) {
      // Las transiciones de vista que pide cabecera.js, contadas: solo las pide fuera de la portada,
      // donde la cápsula llega con la hoja de estilos.
      await page.addInitScript(() => {
        window.viewTransitions = 0;
        const start = Document.prototype.startViewTransition;
        if (!start) return;
        Document.prototype.startViewTransition = function (...args) {
          window.viewTransitions += 1;
          return start.apply(this, args);
        };
      });
      for (const [route, home] of [['/', true], ['/registros/', false]]) {
        await visit(page, route);
        await page.waitForTimeout(SETTLE_MS);
        const shown = await page.evaluate(() => getComputedStyle(document.querySelector('.masthead-fila')).opacity === '1');
        expect(shown !== home, home ? 'arriba de la portada se ve la cabecera' : `arriba de ${route} no se ve la cabecera`);
        await page.mouse.wheel(0, 800);
        const down = await page
          .waitForFunction(() => document.documentElement.getAttribute('data-barra') === 'pildora', null, { timeout: 3000 })
          .then(() => true, () => false);
        expect(down, `${route}: al bajar no aparece la cápsula`);
        const animated = (await page.evaluate(() => window.viewTransitions)) > 0;
        expect(animated !== home, home ? 'en la portada la cápsula llega con una transición de vista' : `en ${route} la cápsula llega sin transición de vista`);
      }
    },
  },
  {
    name: 'Si otra transición de vista empieza mientras la cabecera pasa a la cápsula, como la de irse a otra página, la cápsula llega igual y sin error',
    widths: [951, 375],
    async run({ page }) {
      // En cuanto cabecera.js pide su transición de vista, empieza otra, como la de irse a otra
      // página antes de que se vea la de la cabecera. El navegador salta la de la cabecera y
      // rechaza su `ready` con un AbortError, que sin quien lo atienda es un error de página. Solo
      // se interrumpe la primera, y la que la interrumpe se guarda para esperar a que termine.
      await page.addInitScript(() => {
        window.interrupted = 0;
        window.unhandledSkips = [];
        window.addEventListener('unhandledrejection', (event) => {
          if (event.reason?.name === 'AbortError') window.unhandledSkips.push(event.reason.message);
        });
        const start = Document.prototype.startViewTransition;
        if (!start) return;
        Document.prototype.startViewTransition = function (...args) {
          Document.prototype.startViewTransition = start;
          const transition = start.apply(this, args);
          queueMicrotask(() => {
            window.interrupting = start.call(this, () => {});
            window.interrupted += 1;
          });
          return transition;
        };
      });
      await visit(page, '/textos/');
      // La primera decisión de la cabecera, al cargar, va sin animación: se espera a que la tome.
      await page.waitForTimeout(SETTLE_MS);
      await page.evaluate(() => window.scrollTo({ top: 800, behavior: 'instant' }));
      await page
        .waitForFunction(() => document.documentElement.getAttribute('data-barra') === 'pildora', null, { timeout: 3000 })
        .catch(() => {});
      const state = await page.evaluate(async () => {
        await window.interrupting?.finished;
        return {
          barra: document.documentElement.getAttribute('data-barra'),
          interrupted: window.interrupted,
          unhandled: window.unhandledSkips,
        };
      });
      expect(
        state.interrupted === 1,
        '/textos/: al bajar, cabecera.js no pidió su transición de vista, así que nada la interrumpió y la comprobación no vigiló el salto. Fuera de la portada y sin «reducir movimiento», el paso a la cápsula se anima con document.startViewTransition: revisa cabecera.js'
      );
      expect(
        state.barra === 'pildora',
        `/textos/: con su transición de vista saltada, la cabecera quedó en data-barra=${state.barra} y no en la cápsula. El navegador llama igual a la función que recibe startViewTransition: la marca se pone en ella, no al terminar la animación`
      );
      expect(
        !state.unhandled.length,
        `/textos/: el salto de la transición de la cabecera quedó como error de página («${state.unhandled[0]}»). Saltarla es esperable: cabecera.js atiende el rechazo de su ready cuando es un AbortError, y deja que cualquier otro motivo siga a la consola`
      );
    },
  },
  {
    name: 'Arriba de la portada, la cápsula que se abre con el teclado busca con el mismo ancho que al bajar',
    widths: [951, 375],
    async run({ page }) {
      // Lo que miden la cápsula, el campo y los resultados mientras se busca «casa», con la lupa
      // abierta desde el teclado: arriba de la portada la cápsula está escondida y aparece al
      // recibir el foco. El foco va directo a la lupa: tabular desde el principio pasaría por
      // «Saltar al contenido», que devuelve la página arriba.
      const measure = async (scrolled) => {
        await visit(page, '/');
        if (scrolled) {
          await page.mouse.wheel(0, 800);
          await page.waitForFunction(() => document.documentElement.getAttribute('data-barra') === 'pildora', null, { timeout: 3000 });
        }
        await page.focus('.busqueda summary');
        await page.keyboard.press('Enter');
        await page.waitForFunction(() => document.activeElement.matches('.busqueda input[type="search"]'), null, { timeout: 2000 });
        await page.keyboard.type('casa');
        await page.waitForFunction(() => document.querySelector('.busqueda-resultados a'), null, { timeout: 5000 });
        await page.waitForTimeout(SETTLE_MS);
        return page.evaluate(() =>
          ['.masthead-fila', '.busqueda input[type="search"]', '.busqueda-resultados'].map((s) =>
            Math.round(document.querySelector(s).getBoundingClientRect().width)
          )
        );
      };
      const down = await measure(true);
      const up = await measure(false);
      expect(
        up.every((width, i) => width === down[i]),
        `la cápsula, el campo y los resultados miden ${up.join(', ')} px arriba de la portada y ${down.join(', ')} px al bajar`
      );
    },
  },
  {
    name: 'Sin cada guion de la portada o sin lo que comparten, sin un nodo que necesita o si falla al montarse, la página sigue siendo usable',
    widths: [951, 375],
    async run({ context }, width) {
      // Cada caso, en una pestaña aparte: el fallo es el que se provoca, no uno que anotar. Un
      // guion roto se sirve con un error justo después de lo que tiene que deshacer, y a la
      // portada sin un nodo se le quita en el HTML: el guion sale sin tocar nada y sin errores.
      const portada = async (script, { broken = null, html = null } = {}) => {
        const tab = await context.browser().newContext(WINDOWS[width]);
        const page = await tab.newPage();
        const errors = [];
        page.on('pageerror', (error) => errors.push(error.message));
        const edit = async (route, [from, to], label) => {
          const response = await route.fetch();
          const original = await response.text();
          const body = original.split(from).join(to);
          expect(body !== original, `${label}: no está «${from}»`);
          return route.fulfill({ response, body });
        };
        await page.route(`**/js/${script}*.js*`, (route) => {
          if (html) return route.continue();
          if (!broken) return route.abort();
          return edit(route, [broken, `${broken}\nthrow new Error('montaje roto');`], script);
        });
        if (html) await page.route(BASE + '/', (route) => edit(route, html, 'la portada'));
        await visit(page, '/');
        const unexpected = () => errors.filter((message) => !(broken && message.includes('montaje roto')));
        return { tab, page, unexpected };
      };
      const header = (page) => page.evaluate(() => {
        const row = document.querySelector('.masthead-fila').getBoundingClientRect();
        return {
          marked: document.documentElement.hasAttribute('data-barra'),
          shown: getComputedStyle(document.querySelector('.masthead-fila')).opacity === '1',
          inView: row.height > 0 && row.top >= 0 && row.bottom <= window.innerHeight,
        };
      });
      // La cabecera clásica, arriba y al bajar: sin la marca data-barra, y a la vista.
      const expectHeader = async (page, label) => {
        for (const y of [0, 2500]) {
          await page.evaluate((top) => window.scrollTo(0, top), y);
          await page.waitForTimeout(SETTLE_MS);
          const state = await header(page);
          expect(!state.marked, `${label}: queda la marca data-barra`);
          expect(state.shown && state.inView, `${label}: a ${y} px no se ve la cabecera clásica`);
        }
      };
      // La tirada en una fila, sin la hoja de contactos y con cada título enlazado.
      const expectRun = async (page, label) => {
        const run = await page.locator('[data-tirada]').evaluate((s) => {
          const sheets = [...s.querySelectorAll('.pliego')].map((p) => p.getBoundingClientRect());
          return {
            js: s.classList.contains('con-js'),
            contacts: s.querySelector('.tirada-contactos').hidden,
            current: s.querySelectorAll('[aria-current]').length,
            row: sheets.every((r, i) => i === 0 || r.left >= sheets[i - 1].right - 1),
            links: [...s.querySelectorAll('.pliego-titulo a')].every((a) => a.href && a.checkVisibility()),
          };
        });
        expect(!run.js && run.contacts && !run.current, `${label}: la tirada queda a medio montar`);
        expect(run.row && run.links, `${label}: la tirada no queda en una fila con sus títulos enlazados`);
      };
      // «Las voces» como sin su guion: a la vista, las que dice la portada, cada una con su enlace.
      const expectVoices = async (page, label) => {
        const voices = await page.locator('[data-integrantes]').evaluate((s) => {
          const phone = window.matchMedia(s.dataset.telefono).matches;
          const shown = [...s.querySelectorAll('.integrante')]
            .filter((li) => li.checkVisibility() && li.getBoundingClientRect().width > 1);
          return {
            js: s.classList.contains('con-js'),
            shown: shown.length,
            expected: Number(phone ? s.dataset.aLaVistaTelefono : s.dataset.aLaVista),
            links: shown.every((li) => li.querySelector('a')?.href),
          };
        });
        expect(
          !voices.js && voices.expected > 0 && voices.shown === voices.expected && voices.links,
          `${label}: «Las voces» no quedan como sin su guion (se ven ${voices.shown} de ${voices.expected})`
        );
      };
      // Cada lomo del estante lleva a su ficha. Al pulsar uno se sale de la portada: va al final.
      const expectShelf = async (page, label) => {
        const spines = page.locator('[data-estante] .ejemplar-lomo');
        const hrefs = await spines.evaluateAll((links) => links.map((a) => a.getAttribute('href')));
        expect(hrefs.length >= 2 && new Set(hrefs).size === hrefs.length, `${label}: los lomos no llevan cada uno a su ficha`);
        await Promise.all([page.waitForURL(BASE + hrefs[1]), spines.nth(1).click()]);
      };
      for (const broken of [null, 'document.body.insertBefore(centinela, document.body.firstChild);']) {
        const label = broken ? 'cabecera.js roto' : 'sin cabecera.js';
        const { tab, page, unexpected } = await portada('cabecera', { broken });
        try {
          await expectHeader(page, label);
          expect(!unexpected().length, `${label}: ${unexpected().join(' | ')}`);
        } finally {
          await tab.close();
        }
      }
      const tirada = [
        ['sin registros.js', {}],
        ['registros.js roto', { broken: 'hoja.hidden = false;' }],
        ['la tirada sin su región de anuncios', { html: [' data-anuncio>', '>'] }],
      ];
      for (const [label, options] of tirada) {
        const { tab, page, unexpected } = await portada('registros', options);
        try {
          await expectRun(page, label);
          expect(!unexpected().length, `${label}: ${unexpected().join(' | ')}`);
        } finally {
          await tab.close();
        }
      }
      const estante = [
        ['sin estante.js', {}],
        ['el estante sin los id de sus fichas', { html: ['class="estante-ficha" id=', 'class="estante-ficha" data-id='] }],
      ];
      for (const [label, options] of estante) {
        const { tab, page, unexpected } = await portada('estante', options);
        try {
          expect(!unexpected().length, `${label}: ${unexpected().join(' | ')}`);
          await expectShelf(page, label);
        } finally {
          await tab.close();
        }
      }
      // Sin lo que comparten los guiones (common.js), o si falla antes de dejarlo en
      // `window.common`, cada guion deja su componente como sin JavaScript: todos a la vez.
      const common = [
        ['sin common.js', {}],
        ['common.js roto', { broken: "const canAnimate = () => !quieto.matches && typeof Element.prototype.animate === 'function';" }],
      ];
      for (const [label, options] of common) {
        const { tab, page, unexpected } = await portada('common', options);
        try {
          await expectRun(page, label);
          await expectVoices(page, label);
          await expectHeader(page, label);
          expect(!unexpected().length, `${label}: ${unexpected().join(' | ')}`);
          await expectShelf(page, label);
        } finally {
          await tab.close();
        }
      }
    },
  },
  {
    name: 'El estante saca otro libro al frente con el teclado',
    widths: [951, 375],
    async run({ page }) {
      await visit(page, '/');
      const shelf = page.locator('[data-estante]');
      const front = () =>
        shelf.evaluate((s) => [...s.querySelectorAll('.ejemplar')].findIndex((e) => e.classList.contains('es-frente')));
      const before = await front();
      const target = before === 0 ? 1 : 0;
      const spine = shelf.locator('.ejemplar').nth(target).locator('button.ejemplar-lomo');
      expect((await spine.count()) === 1, 'el lomo sigue siendo un enlace: estante.js no montó');
      await spine.focus();
      await page.keyboard.press('Enter');
      expect((await front()) === target, 'Enter sobre el lomo no saca ese libro al frente');
      await page.waitForTimeout(SETTLE_MS);
      const cards = await shelf.evaluate(
        (s, [now, then]) => {
          const all = [...s.querySelectorAll('.estante-ficha')];
          return {
            shown: !all[now].hidden,
            hidden: all[then].hidden,
            focus: document.activeElement === all[now].querySelector('.estante-titulo'),
          };
        },
        [target, before]
      );
      expect(cards.shown, 'la ficha del libro nuevo no se ve');
      expect(cards.hidden, 'la ficha del libro anterior sigue a la vista');
      expect(cards.focus, 'el foco no va al título de la ficha nueva');
    },
  },
  {
    name: 'El libro elegido gira desde el lomo, sin prisa y con la curva de la hoja; un cambio a medias se corta y la página no se mueve',
    widths: [951, 375],
    async run({ page }) {
      await visit(page, '/');
      const shelf = page.locator('[data-estante]');
      const books = shelf.locator('.ejemplar');
      expect((await books.count()) >= 3, 'el estante no tiene los tres libros con que cortar un cambio a medias');
      const before = await shelf.evaluate((s) =>
        [...s.querySelectorAll('.ejemplar')].findIndex((e) => e.classList.contains('es-frente'))
      );
      const [target, next] = [0, 1, 2].filter((k) => k !== before);
      // La página, con el título de la ficha (todas comparten celda) justo por debajo de la
      // pantalla: si el foco lo buscara, la página bajaría hasta él.
      const scrolled = await shelf.evaluate((s) => {
        const title = [...s.querySelectorAll('.estante-ficha')].find((f) => !f.hidden).querySelector('.estante-titulo');
        window.scrollTo(0, title.getBoundingClientRect().top + window.scrollY - window.innerHeight - 20);
        return window.scrollY;
      });
      const press = async (k) => {
        await books.nth(k).locator('button.ejemplar-lomo').evaluate((spine) => spine.focus({ preventScroll: true }));
        await page.keyboard.press('Enter');
      };
      // Lo que anima cada libro: cuánto dura, con qué curva y desde dónde.
      const moves = () =>
        shelf.evaluate((s) =>
          [...s.querySelectorAll('.ejemplar')].map((li) =>
            li.getAnimations().map((a) => ({
              duration: a.effect.getTiming().duration,
              easing: a.effect.getTiming().easing,
              from: a.effect.getKeyframes()[0].transform,
            }))
          )
        );
      const numbers = (curve) => JSON.stringify((curve.match(/-?\d*\.?\d+/g) || []).map(Number));
      const sheetCurve = numbers(
        await page.evaluate(() => getComputedStyle(document.documentElement).getPropertyValue('--ease-tirada'))
      );
      await press(target);
      const first = await moves();
      const turn = first[target];
      expect(
        turn.length === 1 && turn[0].duration === 900 && /rotateY/.test(turn[0].from),
        `el libro elegido no gira desde el lomo en 900 ms: ${JSON.stringify(turn)}`
      );
      const slides = first.filter((_, k) => k !== target).flat();
      expect(
        first[before].length === 1 && slides.every((a) => a.duration === 800),
        `los demás libros no se deslizan en 800 ms: ${JSON.stringify(first)}`
      );
      const curves = first.flat().map((a) => numbers(a.easing));
      expect(
        curves.every((curve) => curve === sheetCurve),
        `los libros no se mueven con la curva de la tirada (--ease-tirada): ${curves.join(' ')}`
      );
      // Otro libro antes de que el primero termine: lo que quedaba del cambio anterior se corta.
      await press(next);
      const second = await moves();
      expect(
        second.every((animations) => animations.length <= 1) && second[next].length === 1,
        `un cambio a medias no se corta: ${second.map((animations) => animations.length).join(', ')} animaciones por libro`
      );
      await page.waitForTimeout(SETTLE_MS);
      const now = await page.evaluate(() => window.scrollY);
      expect(now === scrolled, `al cambiar de libro la página se mueve de ${scrolled} a ${now} px`);
    },
  },
  {
    name: 'La tirada responde a la hoja de contactos, al teclado y al dedo, y solo anuncia lo que no mueve el foco',
    widths: [951, 375],
    async run({ page }) {
      await visit(page, '/');
      const run = page.locator('[data-tirada]');
      expect(await run.evaluate((s) => s.classList.contains('con-js')), 'registros.js no montó la tirada');
      const current = () =>
        run.evaluate((s) => [...s.querySelectorAll('.pliego')].findIndex((p) => p.hasAttribute('aria-current')));
      expect((await current()) === 0, 'la tirada no abre con el primer registro arriba');
      const contact = run.locator('.tirada-contacto').nth(1);
      expect(await contact.evaluate((c) => c.checkVisibility()), 'la hoja de contactos no se ve');
      await contact.click();
      expect((await current()) === 1, 'pulsar el segundo contacto no sube ese registro');
      const [focused, announced] = await run.evaluate((s) => [
        document.activeElement === s.querySelectorAll('.pliego')[1].querySelector('.pliego-titulo a'),
        s.querySelector('[data-anuncio]').textContent,
      ]);
      expect(focused, 'el foco no va al título del registro elegido');
      // El lector ya lee el título al que llega el foco: la región viva no lo repite.
      expect(!announced, `al pulsar un contacto, además de llevar el foco al título, se anuncia «${announced}»`);
      await page.keyboard.press('ArrowRight');
      expect((await current()) === 2, 'la flecha derecha no pasa al registro siguiente');
      await page.keyboard.press('ArrowLeft');
      expect((await current()) === 1, 'la flecha izquierda no vuelve al anterior');
      // Deslizar no mueve el foco: eso sí se anuncia.
      const track = run.locator('.tirada-pista');
      await swipe(track, -160);
      expect((await current()) === 2, 'deslizar hacia la izquierda no pasa al registro siguiente');
      const said = await run.evaluate((s) => s.querySelector('[data-anuncio]').textContent);
      expect(said.startsWith('Registro 3 de '), `al deslizar se anuncia «${said}»`);
      // Solo cuenta el gesto del dedo o del lápiz, de 40 px o más y claramente horizontal: con el
      // ratón, uno corto o uno casi vertical (que baja la página) no pasan de registro.
      for (const [gesture, dx, options] of [
        ['con el ratón', -160, { pointerType: 'mouse' }],
        ['de 20 px', -20, {}],
        ['casi vertical', -60, { dy: 50 }],
      ]) {
        await swipe(track, dx, options);
        expect((await current()) === 2, `un deslizamiento ${gesture} pasa de registro`);
      }
      // Un deslizamiento no abre lo que quedó debajo: el clic que le sigue se corta, y no sube el
      // pliego que toca. Pasado el gesto, pulsar un pliego de abajo sí lo sube.
      const tapBelow = () =>
        run.evaluate((s) => {
          const sheets = [...s.querySelectorAll('.pliego')];
          const before = sheets.findIndex((p) => p.hasAttribute('aria-current'));
          const below = sheets.findIndex((p) => !p.hasAttribute('aria-current'));
          const click = new MouseEvent('click', { bubbles: true, cancelable: true });
          const cut = !sheets[below].dispatchEvent(click);
          return { before, below, cut, after: sheets.findIndex((p) => p.hasAttribute('aria-current')) };
        });
      await swipe(track, 160);
      const early = await tapBelow();
      expect(early.before === 1, 'deslizar hacia la derecha no vuelve al registro anterior');
      expect(early.cut && early.after === 1, 'el clic que sigue a un deslizamiento sube el pliego que toca');
      await page.waitForTimeout(500);
      const late = await tapBelow();
      expect(!late.cut && late.after === late.below, 'pasado el gesto, pulsar un pliego de abajo no lo sube');
    },
  },
  {
    name: 'Los pliegos de la tirada no llevan marcas de corte: junto a las esquinas del de arriba solo se ve el papel',
    widths: [951, 390],
    async run({ page, context }, width) {
      // Sin transiciones: la cápsula y las tintas, quietas en la captura.
      await page.emulateMedia({ reducedMotion: 'reduce' });
      await visit(page, '/');
      const sheet = page.locator('[data-tirada].con-js .pliego[aria-current]');
      expect((await sheet.count()) === 1, '/: la tirada no tiene un pliego arriba: registros.js no la montó');
      // Las dos esquinas de la izquierda, donde junto al pliego solo está el papel: a la derecha
      // caen el fechador y los pliegos de abajo. Cada una, lejos de la cápsula y del final de la
      // ventana. AIR cubre lo que se alejaba del pliego una marca, 14 px.
      const AIR = 16;
      for (const corner of ['de arriba', 'de abajo']) {
        const top = corner === 'de arriba';
        await sheet.evaluate((element, top) => {
          const box = element.getBoundingClientRect();
          const shift = top ? box.top - 160 : box.bottom - (window.innerHeight - 160);
          window.scrollTo({ top: window.scrollY + shift, behavior: 'instant' });
        }, top);
        await page.waitForTimeout(SETTLE_MS);
        const { box, seal } = await sheet.evaluate((element) => {
          const rect = (r) => ({ left: r.left, top: r.top, bottom: r.bottom });
          return {
            box: rect(element.getBoundingClientRect()),
            seal: rect(element.querySelector('.pliego-tipo').getBoundingClientRect()),
          };
        });
        const paper = { x: box.left - 24, y: top ? box.top + 24 : box.bottom - 24 };
        // Al lado de la esquina, y encima o debajo de ella hasta antes de la sombra del pliego, que
        // empieza 6 px a la derecha de su borde.
        const zones = top
          ? [
              { reference: paper, x: box.left - AIR, y: box.top - AIR, w: AIR - 1, h: AIR + 2 },
              { reference: paper, x: box.left - 1, y: box.top - AIR, w: 42, h: AIR - 1 },
            ]
          : [
              { reference: paper, x: box.left - AIR, y: box.bottom - 2, w: AIR - 1, h: AIR + 2 },
              { reference: paper, x: box.left - 1, y: box.bottom + 1, w: 5, h: AIR - 1 },
            ];
        // Control, con el pliego bajo la cápsula: el filete de 1 px del sello del tipo, del grueso
        // de una marca, se ve sobre la hoja.
        const control = {
          reference: { x: seal.left - 8, y: (seal.top + seal.bottom) / 2 },
          x: seal.left - 3,
          y: seal.top + 3,
          w: 6,
          h: seal.bottom - seal.top - 6,
        };
        const counts = await offColorPixels(context, width, await page.screenshot(), top ? [...zones, control] : zones);
        if (top) {
          expect(
            counts[2] > 0,
            `${width} px: en la captura no se ve el filete de 1 px del sello del pliego de arriba, así que tampoco se vería una marca de corte: revisa offColorPixels en browser-smoke.js y el filete de .pliego-tipo en componentes.css`
          );
        }
        const painted = counts[0] + counts[1];
        expect(
          painted === 0,
          `${width} px: junto a la esquina ${corner} de la izquierda del pliego de arriba se pintan ${painted} píxeles que no son el papel de la página. Los pliegos no llevan marcas de corte (ver «La tirada, sin marcas de corte» en docs/deferidos-y-decisiones.md): busca en componentes.css qué pinta fuera de .pliego, como un ::before o un ::after`
        );
      }
    },
  },
  {
    name: 'Un pliego de abajo de la tirada se asoma hacia su lado al señalarlo con el ratón y vuelve al dejarlo, sin temblar en su esquina ni saltar atrás al pulsarlo; con «reducir movimiento» toma la tinta y en el teléfono no se mueve',
    widths: [951, 390],
    async run({ page }, width) {
      // Ver «El pliego de abajo se asoma al señalarlo» en docs/deferidos-y-decisiones.md. Sus
      // reglas, en componentes.css, van en «(hover:hover) and (pointer:fine)».
      const RULES = 'las reglas del asomo en componentes.css, en «(hover:hover) and (pointer:fine)»';
      const touch = Boolean(WINDOWS[width].hasTouch);
      const sheet = (i) => page.evaluate(tiradaSheet, i);
      const root = (name) =>
        page.evaluate((name) => parseFloat(getComputedStyle(document.documentElement).getPropertyValue(name)), name);
      // Abre la portada con la pila a la vista, quieta, y el puntero fuera de ella. Al montarse,
      // la pila se acomoda con su transición (también el de arriba se corre): un punto medido
      // antes de que termine cae, después, en otro pliego.
      const open = async (reducedMotion) => {
        await page.emulateMedia({ reducedMotion });
        await visit(page, '/');
        const track = page.locator('[data-tirada].con-js .tirada-pista');
        expect((await track.count()) === 1, `${width} px: / no tiene la tirada apilada: registros.js no la montó`);
        await page.evaluate(() => document.fonts.ready);
        await track.evaluate((element) => element.scrollIntoView({ block: 'center', behavior: 'instant' }));
        await page.mouse.move(0, 0);
        const still = await until(
          () => track.evaluate((element) => [...element.querySelectorAll('.pliego')].every((sheet) => !sheet.getAnimations().length)),
          3000
        );
        expect(still, `${width} px: la pila de la tirada sigue moviéndose 3 s después de abrir la portada, y no hay dónde señalar un pliego: revisa sus transiciones en componentes.css`);
      };
      const pointAt = async (i, what) => {
        const point = await page.evaluate(tiradaStripPoint, i);
        expect(point, `${width} px: no se ve ${what} junto al de arriba, a media altura: la pila cambió y esta comprobación no sabe dónde señalarlo; revisa tiradaStripPoint en browser-smoke.js`);
        return point;
      };
      const settled = (i, shift) => until(async () => (await sheet(i)).shift === shift, 2000);

      await open('no-preference');
      const s2 = await root('--s2');
      const dur = await root('--dur-base');
      expect((await sheet(0)).current, `${width} px: la tirada no abre con el primer registro arriba`);
      const second = await pointAt(1, 'el segundo pliego');
      if (touch) {
        // En el teléfono, el puntero que pasa por encima (lo que deja un toque) no lo mueve ni lo
        // entinta: quedaría así tras tocarlo.
        await page.mouse.move(...second);
        await page.waitForTimeout(2 * dur + 100);
        const touched = await sheet(1);
        const front = await sheet(0);
        expect(touched.hovered, `${width} px: el puntero no queda sobre el segundo pliego, así que esta comprobación no mide nada: revisa tiradaStripPoint en browser-smoke.js`);
        expect(
          touched.shift === 0 && touched.tinta !== front.tinta,
          `${width} px: en el teléfono, con el puntero encima, el segundo pliego se corre ${touched.shift} px o toma la tinta del de arriba, y tras un toque quedaría así: ${RULES}`
        );
        return;
      }

      // El de arriba no se mueve.
      const middle = await page.evaluate(() => {
        const box = document.querySelector('[data-tirada].con-js .pliego[aria-current]').getBoundingClientRect();
        return [(box.left + box.right) / 2, (box.top + box.bottom) / 2];
      });
      await page.mouse.move(...middle);
      await page.waitForTimeout(2 * dur + 100);
      const still = await sheet(0);
      expect(still.hovered, `${width} px: el puntero no queda sobre el pliego de arriba, en el centro de su caja, así que no se ve si se mueve: revisa esta comprobación en browser-smoke.js`);
      expect(still.shift === 0, `${width} px: al señalar el pliego de arriba se corre ${still.shift} px, y el de arriba no se mueve: ${RULES} solo alcanzan a los de abajo`);

      // El segundo sale a la derecha, el lado por el que sale al pulsarlo, en --dur-base, y vuelve.
      await page.mouse.move(...second);
      const entering = await sheet(1);
      expect(
        entering.transitions.length === 1 && entering.transitions[0] === dur,
        `${width} px: al señalar el segundo pliego empiezan ${JSON.stringify(entering.transitions)} ms de transición del asomo, y se espera una de ${dur} ms (--dur-base): revisa la transición de transform del pliego en componentes.css`
      );
      expect(
        await settled(1, s2),
        `${width} px: señalado, el segundo pliego se corre ${(await sheet(1)).shift} px, y se espera ${s2} (--s2) hacia la derecha, el lado por el que sale al pulsarlo: ${RULES}`
      );
      await page.mouse.move(0, 0);
      const leaving = await sheet(1);
      expect(
        leaving.transitions.length === 1 && leaving.transitions[0] === dur && (await settled(1, 0)),
        `${width} px: al dejarlo, el segundo pliego empieza ${JSON.stringify(leaving.transitions)} ms de transición y queda en ${(await sheet(1)).shift} px: debe volver a su sitio en ${dur} ms (--dur-base). La transición de transform va en la regla del pliego, no en la de :hover`
      );

      // Donde asoma por una esquina bajo el de encima, cerca del borde que deja al asomarse, el
      // pulso de la mano no lo hace temblar.
      let corner = null;
      let cornered = 0;
      const count = await page.evaluate(() => document.querySelectorAll('[data-tirada].con-js .pliego').length);
      for (let i = 1; i < count && !corner; i++) {
        corner = await page.evaluate(tiradaTrailingCorner, i);
        cornered = i;
      }
      expect(corner, `${width} px: ningún pliego de abajo asoma bajo el de encima cerca del borde que deja al asomarse, así que esta comprobación no ve dónde podría temblar: la pila cambió; revisa tiradaTrailingCorner en browser-smoke.js`);
      await page.mouse.move(...corner);
      expect(await settled(cornered, s2), `${width} px: señalado en su esquina, el pliego ${cornered + 1} no se asoma: ${RULES}`);
      const watching = page.evaluate(watchTiradaSheet, [cornered, 1000]);
      for (let k = 1, end = Date.now() + 1000; Date.now() < end; k++) {
        await page.mouse.move(corner[0] + (k % 2), corner[1]);
        await page.waitForTimeout(40);
      }
      const pulse = await watching;
      const lost = pulse.filter((frame) => !frame.hovered).length;
      const lowest = Math.min(...pulse.map((frame) => frame.shift));
      expect(
        !lost && lowest > s2 - 0.5,
        `${width} px: con el puntero en la esquina del pliego ${cornered + 1} que asoma bajo el de encima (${corner.join(', ')}), al moverse 1 px el pliego lo pierde en ${lost} de ${pulse.length} cuadros y baja a ${lowest} px: tiembla. La franja que deja al asomarse debe seguir siendo suya (el ::before de :hover en ${RULES}), del ancho del asomo`
      );

      // Al pulsarlo asomado, el reparto sale de donde está: no salta hacia atrás.
      await page.mouse.move(0, 0);
      await settled(cornered, 0);
      await page.mouse.move(...second);
      await settled(1, s2);
      const dealing = page.evaluate(watchTiradaSheet, [1, 300]);
      await page.mouse.down();
      await page.mouse.up();
      const deal = await dealing;
      const from = deal[0].center;
      const back = from - Math.min(...deal.map((frame) => frame.center));
      const out = Math.max(...deal.map((frame) => frame.center)) - from;
      expect((await sheet(1)).current && out > 100, `${width} px: pulsar el segundo pliego asomado no lo reparte (sale ${out} px por su lado): revisa el clic de static/js/registros.js`);
      expect(
        back < 1.5,
        `${width} px: al pulsar el segundo pliego asomado, retrocede ${back.toFixed(1)} px antes de salir por su lado: mientras dura el reparto, el pliego debe conservar la transición de transform (.pliego--repartiendo en componentes.css), para que el asomo vuelva a cero desde donde estaba`
      );

      // Los ya vistos salen a la izquierda.
      await page.mouse.move(0, 0);
      await page.waitForTimeout(SETTLE_MS);
      await page.mouse.move(...(await pointAt(0, 'el primer pliego, ya visto,')));
      expect(
        await settled(0, -s2),
        `${width} px: señalado, el primer pliego, ya visto, se corre ${(await sheet(0)).shift} px, y se espera −${s2} (--s2) hacia la izquierda, el lado por el que sale al pulsarlo: ${RULES}`
      );

      // Con «reducir movimiento» no se mueve: toma la tinta del de arriba, sin su magenta.
      await open('reduce');
      const rest = await sheet(1);
      const top = await sheet(0);
      expect(rest.tinta !== top.tinta, `${width} px: en reposo, el segundo pliego ya lleva la tinta del de arriba, así que no se ve si la toma al señalarlo: revisa las tintas de los pliegos de abajo en componentes.css`);
      await page.mouse.move(...(await pointAt(1, 'el segundo pliego')));
      await page.waitForTimeout(100);
      const inked = await sheet(1);
      expect(
        inked.hovered && inked.shift === 0 && inked.tinta === top.tinta && inked.sobre !== top.sobre,
        `${width} px: con «reducir movimiento», señalado, el segundo pliego se corre ${inked.shift} px, lleva la tinta ${inked.tinta} (la del de arriba es ${top.tinta}) y el corrimiento ${inked.sobre}: debe quedarse quieto y tomar la tinta del de arriba, sin el magenta, que es solo del de arriba. Revisa sus reglas en «(prefers-reduced-motion:reduce)» de componentes.css`
      );
    },
  },
  {
    name: 'Montar otra vez la portada no duplica las escuchas: un gesto o una tecla, un solo efecto',
    widths: [951, 375],
    async run({ page }, width) {
      await visit(page, '/');
      // Otra pasada por cada camino de montaje: lo que llega con htmx (htmx:load, sobre toda la
      // página) y los tres guiones, cargados otra vez.
      const again = await page.evaluate(() => {
        window.htmx.trigger(document.body, 'htmx:load');
        const scripts = [...document.querySelectorAll('script[src]')]
          .filter((script) => /\/js\/(registros|integrantes|estante)\./.test(script.src));
        const load = (old) =>
          new Promise((done, fail) => {
            const script = document.createElement('script');
            script.src = old.src;
            script.onload = done;
            script.onerror = () => fail(new Error(`no cargó ${old.src}`));
            document.head.append(script);
          });
        return Promise.all(scripts.map(load)).then(() => scripts.length);
      });
      expect(again === 3, `la portada carga ${again} de los tres guiones que se montan`);
      // La tirada: un deslizamiento pasa un solo registro y se anuncia una sola vez.
      const run = page.locator('[data-tirada]');
      const current = () =>
        run.evaluate((s) => [...s.querySelectorAll('.pliego')].findIndex((p) => p.hasAttribute('aria-current')));
      await run.evaluate((s) => {
        window.anuncios = 0;
        new MutationObserver((records) => {
          window.anuncios += records.length;
        }).observe(s.querySelector('[data-anuncio]'), { childList: true, characterData: true, subtree: true });
      });
      const before = await current();
      await swipe(run.locator('.tirada-pista'), -160);
      await page.waitForTimeout(100);
      const [after, said] = [await current(), await page.evaluate(() => window.anuncios)];
      expect(after === before + 1, `un deslizamiento pasa del registro ${before + 1} al ${after + 1}`);
      expect(said === 1, `un deslizamiento se anuncia ${said} veces`);
      // «Las voces», en el teléfono (en la pantalla ancha llegan solas): un deslizamiento trae a
      // una a cada lugar, cada una bajo su pasada de tinta. Se cuentan en el mismo instante: cada
      // relevo pone su capa al empezar.
      if (width === 375) {
        const voices = await page.locator('[data-integrantes] .integrantes-retratos').evaluate((list) => {
          const box = list.getBoundingClientRect();
          const at = (x) => ({ pointerType: 'touch', isPrimary: true, bubbles: true, clientX: x, clientY: box.top + box.height / 2 });
          list.dispatchEvent(new PointerEvent('pointerdown', at(box.left + box.width / 2 + 80)));
          list.dispatchEvent(new PointerEvent('pointerup', at(box.left + box.width / 2 - 80)));
          return {
            inks: list.querySelectorAll('.integrante-tinta').length,
            places: [...list.children].filter((li) => !li.classList.contains('sr-only')).length,
          };
        });
        expect(
          voices.places > 0 && voices.inks === voices.places,
          `un deslizamiento pone ${voices.inks} pasadas de tinta en ${voices.places} lugares`
        );
      }
      await expectMountedShelf(page, 'montado otra vez');
    },
  },
  {
    name: 'Lo que llega con htmx se monta: un estante nuevo saca libros al frente con el teclado',
    widths: [951],
    async run({ page }) {
      await visit(page, '/');
      // El estante, otra vez del servidor, en lugar del que está: llega sin montar.
      await page.evaluate(() => {
        window.estanteViejo = document.querySelector('[data-estante]');
        return window.htmx.ajax('GET', '/', { target: '[data-estante]', select: '[data-estante]', swap: 'outerHTML' });
      });
      const arrived = await until(
        () =>
          page.evaluate(() => {
            const shelf = document.querySelector('[data-estante]');
            return shelf !== window.estanteViejo && !!shelf.querySelector('button.ejemplar-lomo');
          }),
        3000
      );
      expect(arrived, 'el estante que llega con htmx queda sin montar: sus lomos siguen siendo enlaces');
      await expectMountedShelf(page, 'el estante que llega con htmx');
    },
  },
  {
    name: 'Con «reducir movimiento» nada se anima, y la tirada, el estante, «Las voces» y la cabecera cambian igual',
    widths: [951, 375],
    async run({ page }, width) {
      // Lo que piden los guiones en cada página, contado: animaciones (las transiciones y los
      // @keyframes de la hoja son otra cosa) y transiciones de vista.
      await page.addInitScript(() => {
        window.moved = 0;
        window.viewTransitions = 0;
        const animate = Element.prototype.animate;
        Element.prototype.animate = function (...args) {
          window.moved += 1;
          return animate.apply(this, args);
        };
        const start = Document.prototype.startViewTransition;
        if (!start) return;
        Document.prototype.startViewTransition = function (...args) {
          window.viewTransitions += 1;
          return start.apply(this, args);
        };
      });
      const counted = () => page.evaluate(() => ({ moved: window.moved, transitions: window.viewTransitions }));
      // Sin la preferencia, lo mismo se anima: es el control de que se cuenta lo que hay que contar.
      for (const reducedMotion of ['no-preference', 'reduce']) {
        const still = reducedMotion === 'reduce';
        const label = still ? 'con «reducir movimiento»' : 'sin «reducir movimiento»';
        await page.emulateMedia({ reducedMotion });
        await visit(page, '/');
        const run = page.locator('[data-tirada]');
        const current = () =>
          run.evaluate((s) => [...s.querySelectorAll('.pliego')].findIndex((p) => p.hasAttribute('aria-current')));
        const before = await current();
        await swipe(run.locator('.tirada-pista'), -160);
        expect((await current()) === before + 1, `${label}, deslizar no pasa de registro`);
        await expectMountedShelf(page, label);
        // «Las voces», en el teléfono, cambian con el dedo (en la pantalla ancha, solas y solo sin
        // la preferencia); sin animar, el relevo es inmediato.
        if (width === 375) {
          const voices = page.locator('[data-integrantes] .integrantes-retratos');
          const shown = () =>
            voices.evaluate((list) =>
              [...list.querySelectorAll('.integrante')]
                .filter((li) => li.checkVisibility() && li.getBoundingClientRect().width > 1)
                .map((li) => li.querySelector('a').getAttribute('href'))
                .join(' ')
            );
          const first = await shown();
          await swipe(voices, -160);
          if (still) expect((await shown()) !== first, `${label}, deslizar sobre «Las voces» no trae a otras`);
        }
        const home = await counted();
        expect(still ? home.moved === 0 : home.moved > 0, `${label}, en la portada los guiones piden ${home.moved} animaciones`);
        // La cabecera pasa a la cápsula con una transición de vista fuera de la portada.
        if (width === 951) {
          await visit(page, '/registros/');
          await page.waitForTimeout(SETTLE_MS);
          await page.mouse.wheel(0, 800);
          const down = await page
            .waitForFunction(() => document.documentElement.getAttribute('data-barra') === 'pildora', null, { timeout: 3000 })
            .then(() => true, () => false);
          expect(down, `${label}, al bajar no aparece la cápsula`);
          const { transitions } = await counted();
          expect(still ? transitions === 0 : transitions > 0, `${label}, la cápsula llega con ${transitions} transiciones de vista`);
        }
      }
    },
  },
  {
    name: 'Con «siguiente» o «anterior» entre poemas y textos, la hoja pasa en ese sentido desde la pantalla de antes, sin moverse en vertical',
    widths: [951, 390],
    async run({ page, context }, width) {
      const touch = Boolean(WINDOWS[width].hasTouch);
      await page.addInitScript(pauseThePageTransition);
      // Un poema suelto, hacia los dos lados; un texto largo, que se lee bajando, y un poema de un
      // libro cuya siguiente es la primera de otra parte.
      const steps = [
        ['/poema/umbral/', 'next'],
        ['/poema/umbral/', 'prev'],
        ['/texto/resena-la-casa-vacia/', 'next'],
        ['/poema/demo-lengua-de-sal-iii/', 'next'],
      ];
      let read = false;
      for (const [route, rel] of steps) {
        const forward = rel === 'next';
        const label = `${route}, «${forward ? 'siguiente' : 'anterior'}»`;
        await visit(page, route);
        const { before, box, scrolled, transition } = await followLink(page, `.pie-entidad a[rel="${rel}"]`, true, touch);
        read ||= scrolled > 0;
        const kind = forward ? 'hoja-adelante' : 'hoja-atras';
        expect(transition.state === 'paused', `${label}: el paso no tiene transición (${transition.state})`);
        expect(transition.types.includes(kind), `${label}: el paso es «${transition.types.join(' + ')}», sin «${kind}»`);
        expect(!strangers(transition).length, `${label}: con la hoja viajan también ${strangers(transition).join(', ')}`);
        const changed = await changedShare(context, width, before, await page.screenshot(), [around(box)]);
        expect(changed <= SAME_SCREEN, `${label}: el primer cuadro no es la pantalla de antes (cambia el ${percent(changed)})`);
        const mid = await page.evaluate(midway);
        expect(
          mid.old[1] === 0 && mid.new[1] === 0 && mid.group[1] === 0,
          `${label}: a mitad del paso, la hoja vieja baja ${mid.old[1]} px y la nueva, ${mid.new[1]} px`
        );
        const [oldX, newX] = [mid.old[0], mid.new[0]];
        expect(
          forward ? oldX < 0 && newX > 0 : oldX > 0 && newX < 0,
          `${label}: a mitad del paso, la hoja vieja está en ${oldX} px y la nueva en ${newX} px`
        );
      }
      expect(read, 'ningún paso sale de una lectura bajada: no se ve si la pantalla se queda donde estaba');
    },
  },
  {
    name: 'El título que se pulsa en una lista viaja hasta ser el de la lectura, y lo demás empieza donde estaba',
    widths: [951, 390],
    async run({ page, context }, width) {
      const touch = Boolean(WINDOWS[width].hasTouch);
      await page.addInitScript(pauseThePageTransition);
      // El índice de los poemas, arriba; el de un libro, bajando hasta él, y los resultados de la
      // lupa, con su panel abierto en la cabecera.
      const steps = [
        ['/poemas/', '.cuartilla-titulo a[data-titulo-viaja]', false],
        ['/publicacion/demo-lengua-de-sal/', '.libro a[data-titulo-viaja]', true],
        ['/textos/', '.busqueda-resultados a[data-titulo-viaja]', false],
      ];
      for (const [route, selector, scroll] of steps) {
        await visit(page, route);
        const searching = selector.startsWith('.busqueda');
        // Lo que no cuenta al comparar, además del título: con la lupa, el campo, que pierde el
        // anillo del foco y su × porque el clic lleva el foco al resultado, antes del paso.
        const holes = [];
        if (searching) {
          await page.focus('.busqueda summary');
          await page.keyboard.press('Enter');
          await page.waitForFunction(() => document.activeElement.matches('.busqueda input[type="search"]'), null, { timeout: 2000 });
          await page.keyboard.type('casa');
          await page.waitForSelector(selector, { timeout: 5000 });
          holes.push(around(await page.locator('.busqueda input[type="search"]').boundingBox()));
        }
        const { before, box, transition } = await followLink(page, selector, scroll, touch);
        expect(transition.state === 'paused', `${route}: el paso no tiene transición (${transition.state})`);
        expect(
          transition.types.includes('titulo-llega') && transition.parts.includes('::view-transition-group(titulo)'),
          `${route}: el título no viaja (el paso es «${transition.types.join(' + ')}»)`
        );
        expect(!strangers(transition).length, `${route}: con el título viajan también ${strangers(transition).join(', ')}`);
        // Con la lupa abierta, la cabecera va con la página: su foto llevaría el panel.
        if (searching) {
          expect(!transition.parts.includes('::view-transition-old(cabecera)'), `${route}: la cabecera viaja con el panel de la lupa abierto`);
        }
        const start = await page.evaluate(titleStart);
        const was = [box.x, box.y, box.width, box.height];
        expect(
          was.every((value, i) => Math.abs(value - start[i]) <= 1),
          `${route}: el título sale de ${start.map(Math.round).join(', ')} y estaba en ${was.map(Math.round).join(', ')}`
        );
        const changed = await changedShare(context, width, before, await page.screenshot(), [around(box), ...holes]);
        expect(changed <= SAME_SCREEN, `${route}: fuera del título, el primer cuadro no es la pantalla de antes (cambia el ${percent(changed)})`);
      }
    },
  },
  {
    name: 'Lo demás pasa con un fundido desde la pantalla de antes, y con «reducir movimiento» la página cambia sin transición',
    widths: [951, 390],
    async run({ page, context }, width) {
      const touch = Boolean(WINDOWS[width].hasTouch);
      await page.addInitScript(pauseThePageTransition);
      await visit(page, '/poema/umbral/');
      const { before, box, transition } = await followLink(page, '.pie-entidad a[href="/poemas/"]', true, touch);
      expect(transition.state === 'paused', `del poema al índice, el paso no tiene transición (${transition.state})`);
      expect(transition.types.join(' + ') === 'pagina', `del poema al índice, el paso es «${transition.types.join(' + ')}»`);
      expect(!strangers(transition).length, `del poema al índice, con el fundido viajan también ${strangers(transition).join(', ')}`);
      const changed = await changedShare(context, width, before, await page.screenshot(), [around(box)]);
      expect(changed <= SAME_SCREEN, `del poema al índice, el primer cuadro no es la pantalla de antes (cambia el ${percent(changed)})`);
      const mid = await page.evaluate(midway);
      expect(mid.old.every((v) => v === 0), `del poema al índice, la hoja vieja se mueve (${mid.old.join(', ')} px)`);
      expect(mid.newOpacity > 0 && mid.newOpacity < 1, `del poema al índice, a mitad del paso la página nueva tiene opacidad ${mid.newOpacity}`);
      // Con la preferencia, el mismo enlace de «siguiente» cambia de página sin transición.
      await page.emulateMedia({ reducedMotion: 'reduce' });
      await visit(page, '/poema/umbral/');
      const still = await followLink(page, '.pie-entidad a[rel="next"]', true, touch);
      expect(still.transition.state === 'none', `con «reducir movimiento», «siguiente» llega con transición (${still.transition.state})`);
    },
  },
  {
    name: 'El reproductor externo solo se carga, y solo contacta al tercero, al pulsar; entonces pide sonar y le envía solo el origen del sitio',
    widths: [951, 375],
    async run({ page, thirdParty, allowed, consented }) {
      const { player } = await visitPlayer(page);
      expect((await page.locator('iframe').count()) === 0, 'hay un iframe antes de pulsar');
      expect(!thirdParty.length, `antes de pulsar ya se contactó a ${thirdParty[0]}`);
      // Desde aquí lo pide la persona: esas peticiones no cuentan como fallo.
      const host = new URL(player).origin;
      allowed.add(host);
      await page.click('.player-consent .embed-play');
      const iframe = `iframe[src^="${player}"]`;
      const loaded = await page.waitForSelector(iframe, { timeout: 3000 }).then(() => true, () => false);
      expect(loaded, 'pulsar no carga el reproductor');
      await page.waitForTimeout(SETTLE_MS);
      const request = consented.find((r) => r.url().startsWith(host) && r.resourceType() === 'document');
      expect(request, `el reproductor no llegó a pedir ${host}`);
      // Lo que le llega al proveedor: YouTube no reproduce sin el origen del sitio, y la dirección
      // de la página no le hace falta.
      const referer = request.headers().referer || '(ninguno)';
      expect(referer === `${ORIGIN}/`, `el reproductor pide ${host} con el referente ${referer}, no con el origen del sitio`);
      expect(new URL(request.url()).searchParams.get('autoplay') === '1', 'el reproductor no pide sonar al cargar');
      // El permiso que el navegador le da de verdad al iframe: el que la página le delega en
      // `allow`, si su cabecera Permissions-Policy no lo prohíbe.
      const mayPlay = await page.locator(iframe).evaluate((f) =>
        f.featurePolicy ? f.featurePolicy.allowsFeature('autoplay', new URL(f.src).origin) : null,
      );
      expect(mayPlay !== null, 'este Chrome no dice qué permisos tiene el iframe (featurePolicy)');
      expect(mayPlay, 'el iframe no tiene permiso para sonar');
    },
  },
  {
    name: 'El aviso del reproductor lleva a la política de cookies sin cargar el reproductor, con los guiones y sin ellos; el botón sí lo carga',
    widths: [951, 390],
    async run({ context, page, thirdParty, allowed }, width) {
      const { route, player } = await visitPlayer(page);
      // Sin guiones, el `<noscript>` trae otro enlace, al proveedor: este es el de la política.
      const policy = '.player-consent .embed-note a:not(noscript a)';
      expect((await page.locator(policy).count()) === 1, 'el aviso del reproductor no enlaza a la política de cookies');
      const target = new URL(await page.locator(policy).getAttribute('href'), BASE);
      expect(target.hash.startsWith('#:~:text='), `el enlace del aviso no lleva a una sección: ${target.hash || 'sin fragmento'}`);
      const section = decodeURIComponent(target.hash.slice('#:~:text='.length));
      // El aviso cabe en la placa, y el enlace se distingue del resto, que va en el mismo blanco,
      // por un subrayado que se ve sobre el azul (3:1, como lo que no es texto en WCAG 1.4.11).
      // Sin guiones, Chrome a veces calcula el estilo antes de tener todas las hojas, y la
      // transición de color de los enlaces arranca al cargar: se mide el color en que se queda.
      const look = (tab) =>
        tab.locator(policy).evaluate(async (a) => {
          await Promise.allSettled(a.getAnimations().map((animation) => animation.finished));
          const luminance = (color) => {
            const [r, g, b] = color.match(/[\d.]+/g).slice(0, 3).map((value) => {
              const c = Number(value) / 255;
              return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
            });
            return 0.2126 * r + 0.7152 * g + 0.0722 * b;
          };
          const note = a.closest('.embed-note');
          const style = getComputedStyle(a);
          const [light, dark] = [style.textDecorationColor, getComputedStyle(note).backgroundColor]
            .map(luminance)
            .sort((x, y) => y - x);
          const frame = a.closest('.player-consent').getBoundingClientRect();
          const box = note.getBoundingClientRect();
          return {
            underlined: a.checkVisibility() && style.textDecorationLine.includes('underline'),
            ratio: (light + 0.05) / (dark + 0.05),
            fits: box.top >= frame.top - 0.5 && box.bottom <= frame.bottom + 0.5 && box.right <= frame.right + 0.5,
          };
        });
      // Pulsarlo lleva a la política, donde está la sección que nombra su fragmento.
      const follow = async (tab, label) => {
        const seen = await look(tab);
        expect(seen.fits, `${label}: el aviso no cabe en la placa`);
        expect(seen.underlined, `${label}: el enlace del aviso no se ve subrayado`);
        expect(seen.ratio >= 3, `${label}: el subrayado del enlace del aviso queda a ${seen.ratio.toFixed(2)}:1 del azul`);
        await Promise.all([tab.waitForURL((url) => url.pathname === target.pathname), tab.locator(policy).click()]);
        const headings = await tab.locator('article .body h2').allTextContents();
        expect(headings.includes(section), `${label}: el enlace lleva a ${target.pathname}, que no tiene la sección «${section}»`);
      };
      await follow(page, 'con los guiones');
      expect(!thirdParty.length, `pulsar el enlace del aviso contactó a ${thirdParty[0]}`);
      // El control: en la misma placa, el botón sí carga el reproductor.
      await visit(page, route);
      allowed.add(new URL(player).origin);
      await page.click('.player-consent .embed-play');
      const loaded = await page
        .waitForSelector(`iframe[src^="${player}"]`, { timeout: 3000 })
        .then(() => true, () => false);
      expect(loaded, 'pulsar el botón no carga el reproductor');
      // Sin guiones no hay reproductor: el aviso enlaza además al proveedor, y el de la política
      // se sigue viendo y pulsando.
      const noScripts = await context.browser().newContext({ ...WINDOWS[width], javaScriptEnabled: false });
      try {
        const bare = await noScripts.newPage();
        const stray = [];
        await bare.route('**/*', (request) => {
          if (new URL(request.request().url()).origin === ORIGIN) return request.continue();
          stray.push(request.request().url());
          return request.abort();
        });
        await visit(bare, route);
        const provider = await bare.locator('.player-consent .embed-note noscript a').count();
        expect(provider === 1, 'sin los guiones, el aviso no enlaza al proveedor');
        await follow(bare, 'sin los guiones');
        expect(!stray.length, `sin los guiones se contactó a ${stray[0]}`);
      } finally {
        await noScripts.close();
      }
    },
  },
  {
    name: 'El título de la carátula se ve entero o cortado al final de un renglón, por encima del mando y de la marca, con los guiones y sin ellos',
    widths: [951, 390, 320],
    async run({ context, page }, width) {
      // Los registros sin póster: su miniatura del índice y su placa llevan la carátula.
      await visit(page, '/registros/');
      const routes = await page
        .locator('.recording-card:has(.rec-caratula) .enlace-total')
        .evaluateAll((links) => links.map((a) => a.getAttribute('href')));
      expect(routes.length, '/registros/: no hay un registro sin póster con el que medir la carátula');
      // Cada carátula, con su título y con uno corto, el control: se ve al menos un renglón, y el
      // último, entero; nada lo tapa; la letra no baja de 12 px y, si el título se corta, los
      // puntos suspensivos (`-webkit-line-clamp`) van en el último renglón que se ve. El corto
      // se ve entero.
      let cuts = 0;
      const measure = async (tab, route, selector, label) => {
        await visit(tab, route);
        await tab.evaluate(() => document.fonts.ready.then(() => true));
        for (const short of [null, 'Recital de invierno']) {
          const seen = await tab.evaluate(measureTitle, [selector, short]);
          const name = `${label}, ${short ? 'con un título corto' : 'con su título'}`;
          expect(seen, `${name}: no hay carátula`);
          expect(seen.drawn > 0, `${name}: ${seen.obstacle} no se dibuja`);
          expect(seen.shown >= 1, `${name}: no se ve ni un renglón del título`);
          expect(seen.covered <= 0.5, `${name}: ${seen.obstacle} tapa ${seen.covered} px del título`);
          expect(!seen.partial, `${name}: el último renglón que se ve queda cortado ${seen.partial} px`);
          expect(seen.fontSize >= 12, `${name}: la letra del título baja a ${seen.fontSize} px`);
          if (seen.shown < seen.lines) {
            expect(
              seen.clamp === String(seen.shown),
              `${name}: se ven ${seen.shown} de ${seen.lines} renglones, y los puntos suspensivos van en el ${seen.clamp}`
            );
            expect(!short, `${name}: se ven ${seen.shown} de ${seen.lines} renglones`);
            cuts += 1;
          }
          if (seen.corner) {
            expect(
              seen.corner.every((gap) => Math.abs(gap) <= 0.5),
              `${name}: el mando no va en la esquina de abajo a la izquierda de la placa`
            );
          }
        }
      };
      const noScripts = await context.browser().newContext({ ...WINDOWS[width], javaScriptEnabled: false });
      try {
        const bare = await noScripts.newPage();
        for (const [tab, label] of [[page, 'con los guiones'], [bare, 'sin los guiones']]) {
          for (const route of routes) {
            const card = `.recording-card:has(.enlace-total[href="${route}"]) .rec-caratula-titulo`;
            await measure(tab, '/registros/', card, `${label}, en /registros/`);
            await measure(tab, route, '.player-consent .rec-caratula-titulo', `${label}, en ${route}`);
          }
        }
      } finally {
        await noScripts.close();
      }
      expect(cuts, 'ningún título de carátula se corta: falta uno largo con el que probar el corte');
    },
  },
  {
    name: 'En los índices, los textos van en tarjetas y los poemas en cuartillas: de a una en el teléfono, de a dos los textos y de a tres los poemas a 951 px, y de a tres desde 1100; las cuartillas de una fila alinean sus partes, entre fila y fila queda siempre el mismo aire y nada desborda',
    widths: [390, 951, 1100],
    async run({ page }, width) {
      const perRow = { '/textos/': { 390: 1, 951: 2, 1100: 3 }, '/poemas/': { 390: 1, 951: 3, 1100: 3 } };
      for (const [route, counts] of Object.entries(perRow)) {
        await visit(page, route);
        await page.evaluate(() => document.fonts.ready.then(() => true));
        const { rows, overflow } = await page.evaluate(measureIndexRows);
        const where = `${route}, a ${width} px`;
        // Control: hay al menos dos filas que comparar.
        expect(rows.length >= 2, `${where}: la lista tiene ${rows.length} filas, y se esperan dos o más que comparar`);
        expect(
          rows[0].count === counts[width],
          `${where}: la primera fila lleva ${rows[0].count} piezas y debía llevar ${counts[width]}: en componentes.css, revisa las columnas de «.tarjetas» y de «.cuartillas», y que una cuartilla de la primera fila no lleve el aire de arriba de las demás filas`
        );
        const gaps = rows.slice(1).map((row) => row.gap);
        expect(
          new Set(gaps).size === 1 && gaps[0] >= 40,
          `${where}: entre fila y fila quedan ${gaps.join(', ')} px, y se espera siempre el mismo aire, de 40 px o más, para que se lea dónde termina una pieza y empieza la de abajo: en componentes.css, revisa el hueco de la lista y el margen de arriba de las cuartillas desde la segunda fila`
        );
        const loose = rows.flatMap((row, index) =>
          ['hoja', 'título', 'firma', 'pie'].filter((part, at) => {
            const tops = row.parts.map((parts) => parts[at]);
            return tops.length && Math.max(...tops) - Math.min(...tops) > 1;
          }).map((part) => `fila ${index + 1}, ${part}`)
        );
        expect(!loose.length, `${where}: las cuartillas de una fila no alinean ${loose.join('; ')}: en componentes.css, cada cuartilla va en la subrejilla de su lista`);
        expect(overflow <= 0, `${where}: la página desborda ${overflow} px a lo ancho`);
      }
    },
  },
  {
    name: 'En el pie, los cuatro grupos de enlaces caben en su columna a cada ancho de 320 a 1600 px: ninguno se sale de ella ni toca la identidad, el boletín o la línea legal',
    widths: [1100],
    async run({ page }) {
      await visit(page, '/');
      await page.evaluate(() => document.fonts.ready.then(() => true));
      const wrong = [];
      const oneRow = [];
      for (let width = 320; width <= 1600; width += 10) {
        await page.setViewportSize({ width, height: 900 });
        const foot = await page.evaluate(measureFoot);
        expect(foot.groups === 4, `/, a ${width} px: el pie tiene ${foot.groups} grupos de enlaces, y se esperan cuatro que medir`);
        if (foot.spill > 0 || foot.touched.length) {
          const names = { '.foot-identidad': 'la identidad', '.newsletter': 'el boletín', '.foot-legal': 'la línea legal' };
          const where = [foot.spill > 0 ? `se sale ${foot.spill} px de su columna` : '', foot.touched.length ? `toca ${foot.touched.map((piece) => names[piece]).join(' y ')}` : '']
            .filter(Boolean)
            .join(' y ');
          wrong.push(`a ${width} px, un grupo ${where}`);
        }
        if (foot.oneRow) oneRow.push(width);
      }
      // Control: el barrido mide el pie con el boletín al lado de los grupos, donde más se estrecha
      // la columna del mapa.
      expect(oneRow.includes(1600), '/, a 1600 px: el boletín del pie no va en la fila de los grupos, y el barrido debía medir también esa fila, la más estrecha para ellos');
      expect(
        !wrong.length,
        `/: en el pie, ${wrong.slice(0, 4).join('; ')}${wrong.length > 4 ? ` (y en ${wrong.length - 4} anchos más)` : ''}. Los grupos van a la medida de su contenido, y lo que no cabe queda bajo otra pieza del pie o fuera de la pantalla: en componentes.css, la fila única del pie («.site-foot > .wrap-wide» con «identidad mapa news») debe empezar en un ancho en que los cuatro quepan al lado del boletín`
      );
    },
  },
  {
    name: 'La obra va justo después de la hoja, y a 951 px su primer poema empieza antes de los 1500 px; cada bloque de la portada lleva arriba el mismo aire, y al bajar la hoja sube sobre la imagen de la portada, que se queda quieta (con «reducir movimiento», sube con la página)',
    widths: [951, 390],
    async run({ page }, width) {
      const near = (a, b) => Math.abs(a - b) < 1;
      for (const reducedMotion of ['no-preference', 'reduce']) {
        const still = reducedMotion === 'reduce';
        const label = `${width} px, ${still ? 'con' : 'sin'} «reducir movimiento»`;
        await page.emulateMedia({ reducedMotion });
        await visit(page, '/');
        await page.evaluate(() => document.fonts.ready.then(() => true));
        const portada = await page.evaluate(measurePortada);
        expect(portada.obraAfterHoja, `${label}: la obra no va justo después de la hoja, y es lo primero que se lee tras la presentación del colectivo: en site/home.html, su bloque va tras el de «.hero»`);
        if (width === 951) {
          expect(
            portada.firstPoem !== null && portada.firstPoem < 1500,
            `${label}: el primer poema de la obra empieza a ${Math.round(portada.firstPoem)} px de alto, y se espera antes de los 1500, para que la obra se alcance con poco desplazamiento: algo entre la hoja y la obra la empuja hacia abajo (el aire de «.hero» o de «.home-obra», en componentes.css)`
          );
        }
        // Control: hay bloques que comparar.
        expect(portada.blocks.length >= 3, `${label}: la portada tiene ${portada.blocks.length} bloques que medir, y se esperan tres o más`);
        expect(
          new Set(portada.blocks.map((block) => block.air)).size === 1,
          `${label}: los bloques de la portada no llevan arriba el mismo aire (${portada.blocks.map((block) => `${block.name}, ${block.air} px`).join('; ')}), y ese aire marca dónde empieza cada uno: en componentes.css, ningún bloque cambia el padding-top de «.home-block»`
        );
        const before = await page.evaluate(portadaTops);
        await page.evaluate(() => window.scrollTo({ top: 600, behavior: 'instant' }));
        await page.evaluate(() => new Promise((resolve) => requestAnimationFrame(() => resolve())));
        const after = await page.evaluate(portadaTops);
        expect(near(after.hoja, before.hoja - 600), `${label}: al bajar 600 px, la hoja sube ${Math.round(before.hoja - after.hoja)} px, y debía subir con la página: en componentes.css, «.portada-telon» no va fija`);
        expect(
          near(after.arte, still ? before.arte - 600 : before.arte),
          still
            ? `${label}: al bajar 600 px, la imagen de la portada sube ${Math.round(before.arte - after.arte)} px, y con «reducir movimiento» sube con la página: su position:sticky va dentro de «prefers-reduced-motion:no-preference», en componentes.css`
            : `${label}: al bajar 600 px, la imagen de la portada se mueve ${Math.round(before.arte - after.arte)} px, y debía quedarse quieta bajo la hoja: revisa el position:sticky de «.portada-arte» en componentes.css`
        );
      }
    },
  },
  {
    name: 'En la obra de la portada, las cuartillas de una fila alinean su hoja, su título, su firma y su pie, y la tarjeta que abre la plana va al lado de su imagen desde 900 px',
    widths: [390, 720, 951, 1366],
    async run({ page }, width) {
      // De a una en el teléfono, de a dos desde 720 px y de a tres desde 900 (PHONE y OBRA_WIDE,
      // en config/breakpoints.py), donde la tarjeta que abre la plana pasa al lado de su imagen.
      const [perRow, beside] = { 390: [1, false], 720: [2, false], 951: [3, true], 1366: [3, true] }[width];
      await visit(page, '/');
      await page.evaluate(() => document.fonts.ready.then(() => true));
      const obra = await page.evaluate(measureObra);
      expect(
        obra,
        '/: la obra de la portada no tiene cuartillas con versos o no tiene la tarjeta que abre su plana: en site/home.html, la primera tarjeta de «.plana» va con abre=True'
      );
      const rows = [];
      for (const sheet of obra.cuartillas) {
        const row = rows.find((other) => Math.abs(other[0].row - sheet.row) < 1);
        if (row) row.push(sheet);
        else rows.push([sheet]);
      }
      const names = (row) => row.map((sheet) => `«${sheet.name}»`).join(', ');
      expect(
        rows[0].length === perRow,
        `${width} px: van ${rows[0].length} cuartillas en la primera fila (${names(rows[0])}) y se esperan ${perRow}: revisa las columnas de «.cuartillas» en componentes.css`
      );
      for (const sheet of obra.cuartillas) {
        expect(
          !sheet.hoja || sheet.hoja.bottom <= sheet.titulo.top + 0.5,
          `${width} px: la hoja de «${sheet.name}» no va sobre su título: en componentes.css, «.cuartilla-hoja» sube con order y, en la rejilla, va en su primera fila`
        );
      }
      if (perRow > 1) {
        // Control: los versos de la primera fila no miden lo mismo, así que alinearla tiene mérito.
        const verses = rows[0].map((sheet) => sheet.verses);
        expect(
          Math.max(...verses) - Math.min(...verses) > 1,
          `${width} px: los versos de ${names(rows[0])} miden lo mismo aun con un verso de más en la primera: no hay desnivel que alinear`
        );
        const parts = { hoja: 'sus hojas', titulo: 'sus títulos', firma: 'sus firmas', pie: 'sus pies' };
        for (const row of rows.filter((other) => other.length > 1)) {
          for (const [part, label] of Object.entries(parts)) {
            const tops = row.map((sheet) => sheet[part]?.top).filter((top) => top !== undefined);
            expect(
              Math.max(...tops) - Math.min(...tops) <= 0.5,
              `${width} px: en la fila de ${names(row)}, ${label} empiezan a alturas distintas (${tops.map((top) => top.toFixed(1)).join(', ')} px): en componentes.css, cada parte de «.cuartilla» va en su fila de la rejilla que comparten (subgrid), con el mismo row-gap que «.cuartillas»`
            );
          }
        }
      }
      const { image, body } = obra;
      if (beside) {
        expect(
          image.right <= body.left + 0.5 && image.top < body.bottom && body.top < image.bottom,
          `${width} px: la tarjeta que abre la plana no va al lado de su imagen (la imagen va de ${Math.round(image.left)} a ${Math.round(image.right)} px y el texto empieza en ${Math.round(body.left)}): revisa «.tarjeta--abre» desde 900 px en componentes.css`
        );
      } else {
        expect(
          image.bottom <= body.top + 0.5,
          `${width} px: la tarjeta que abre la plana no lleva su imagen encima (la imagen acaba a ${Math.round(image.bottom)} px y el texto empieza a ${Math.round(body.top)}): bajo 900 px, «.tarjeta--abre» apila su imagen sobre su texto`
        );
      }
    },
  },
  {
    name: 'La frase más larga que puede llevar una tarjeta de la portada cabe entera en su recuadro, a cada ancho de ventana de 320 a 1600 px',
    // Cada pasada barre su tramo de 2 en 2 px: la de 390, como un teléfono, de 320, el más
    // angosto, a 718; la de 951, de 720, donde la plana pasa a dos columnas, a 1600, desde donde
    // el carril no crece. La letra de la frase cambia con el ancho de su recuadro, así que un
    // corte mal puesto se ve justo después de él.
    widths: [390, 951],
    async run({ page }, width) {
      const [from, to] = width === 390 ? [320, 718] : [720, 1600];
      const { height } = WINDOWS[width].viewport;
      await visit(page, '/');
      await page.evaluate(() => document.fonts.ready.then(() => true));
      const cards = await page.evaluate(quoteBoxes);
      expect(cards >= 2, `/: la plana de la portada tiene ${cards} tarjetas, y con menos de dos no se mide la que la abre junto a otra`);
      await page.setViewportSize({ width: from, height });
      // Control: una frase ocho veces más larga no cabe en ningún recuadro, ni en el de la tarjeta
      // que abre la plana a todo su ancho, y la medida lo ve.
      const tooLong = Array(8).fill(LONGEST_QUOTES[0]).join(' ');
      const control = await page.evaluate(quoteSpare, [tooLong]);
      expect(control.every((spare) => spare.high < 0), `${from} px: una frase ocho veces más larga cabe en su recuadro: la medida no ve lo que no cabe`);
      // De cada ancho y tarjeta en que no cabe, la frase a la que más le falta.
      const cut = new Map();
      for (let windowWidth = from; windowWidth <= to; windowWidth += 2) {
        await page.setViewportSize({ width: windowWidth, height });
        for (const spare of await page.evaluate(quoteSpare, LONGEST_QUOTES)) {
          const lack = Math.max(-spare.high, -spare.wide);
          const key = `${windowWidth} ${spare.card}`;
          if (lack > 0.5 && !(cut.get(key)?.lack >= lack)) cut.set(key, { ...spare, windowWidth, lack });
        }
      }
      const shown = [...cut.values()]
        .slice(0, 4)
        .map(
          (spare) =>
            `a ${spare.windowWidth} px, la tarjeta ${spare.card + 1} (recuadro de ${spare.box} px, letra de ${spare.size}) corta «${LONGEST_QUOTES[spare.index].slice(0, 24)}…» ${spare.lack} px a lo ${-spare.high === spare.lack ? 'alto' : 'ancho'}`
        );
      expect(
        !cut.size,
        `${shown.join('; ')}${cut.size > 4 ? `, y en ${cut.size - 4} anchos o tarjetas más` : ''}: en componentes.css, sube el ancho desde el que «.tarjeta-cita» pasa a esa letra (@container cita), o acorta CARD_QUOTE_LETTERS en apps/content/templatetags/tarjetas.py`
      );
    },
  },
  {
    name: 'Las palabras de los sellos del cierre de la portada van enteras, y la fila cabe en su caja',
    widths: [320, 390, 900, 951, 1440],
    async run({ page }) {
      await visit(page, '/');
      await page.evaluate(() => document.fonts.ready.then(() => true));
      const seen = await page.evaluate(measureSeals);
      expect(seen, '/: no hay sellos en el cierre');
      // Control: los cuatro sellos, con el de contacto, que lleva la palabra más larga, y la
      // medida ve un corte cuando lo hay.
      expect(
        seen.seals === 4 && seen.contact,
        `/: el cierre tiene ${seen.seals} sellos${seen.contact ? '' : ', sin el de contacto'}; se esperan cuatro, con él`
      );
      expect(seen.control > 1, `/: angostado a 60 px, el primer sello no parte su palabra: la medida no ve los cortes`);
      const broken = seen.words.filter((word) => word.lines !== 1);
      expect(
        !broken.length,
        `/: ${broken.map((word) => `«${word.text}» va en ${word.lines} renglones`).join(', ')}`
      );
      expect(seen.spare >= -0.5, `/: la fila de sellos desborda su caja ${-seen.spare} px`);
    },
  },
  {
    name: 'El título de una sección de la portada que lleva a su página alarga su filete al señalarlo o al llegar con el teclado, sin transición con «reducir movimiento» y sin reaccionar en el teléfono',
    widths: [951, 390],
    async run({ page }, width) {
      const touch = Boolean(WINDOWS[width].hasTouch);
      // «Poemas», en la banda de la obra, y «Registros», en la tirada, que tiene sus propias
      // reglas; cada uno con la plantilla que le da su cabeza de sección.
      const sections = [
        ['Poemas', 'site/home.html'],
        ['Registros', 'site/partials/_tirada.html'],
      ];
      // Espera solo a las transiciones del recorte: la portada tiene otras animaciones en marcha.
      const settle = () =>
        page.evaluate(() =>
          Promise.all(
            document
              .getAnimations()
              .filter((animation) => animation.transitionProperty === 'clip-path')
              .map((animation) => animation.finished.catch(() => null))
          )
        );
      const near = (a, b) => Math.abs(a - b) < 0.5;
      for (const reducedMotion of ['no-preference', 'reduce']) {
        const still = reducedMotion === 'reduce';
        await page.emulateMedia({ reducedMotion });
        await visit(page, '/');
        for (const [name, template] of sections) {
          const label = `${width} px, ${still ? 'con' : 'sin'} «reducir movimiento»`;
          const line = () => page.evaluate(sectionTitleLine, name);
          const title = page.locator('.seccion-cabeza h2 > a', { hasText: new RegExp(`^${name}$`) });
          expect(
            (await title.count()) === 1,
            `/: el título «${name}» no es enlace, y quien quiere ver todo lo de su sección lo pulsa: pásale url a su cabeza de sección en ${template}`
          );
          await title.scrollIntoViewIfNeeded();
          const rest = await line();
          expect(
            !Number.isNaN(rest.firma),
            `/: todos los títulos de sección son enlaces, y el de «Para programadores y jurados», que abre varias puertas, no debe serlo: quítale url en site/home.html`
          );
          // Control: el título mide más que la firma, así que hay un largo que ganar.
          expect(rest.title > rest.firma + 1, `${label}: «${name}» mide ${rest.title} px y la firma ${rest.firma}: no hay largo que medir`);
          expect(near(rest.shown, rest.firma), `${label}: en reposo, el filete de «${name}» enseña ${rest.shown} px y no los ${rest.firma} de la firma de los demás títulos: su recorte, en componentes.css, deja ver el largo de la firma`);
          const dur = parseFloat(await page.evaluate(() => getComputedStyle(document.documentElement).getPropertyValue('--dur-base')));
          await title.hover();
          const entering = await line();
          if (touch) {
            expect(
              !entering.transitions.length && near(entering.shown, rest.shown),
              `${label}: en el teléfono, señalar «${name}» cambia su filete a ${entering.shown} px, y tras el toque quedaría largo al volver: en componentes.css, su regla de :hover va dentro de «(hover:hover) and (pointer:fine)»`
            );
            continue;
          }
          expect(
            still ? entering.transitions.every((ms) => ms <= 0.01) : entering.transitions.length === 1 && entering.transitions[0] === dur,
            `${label}: al señalar «${name}», su filete empieza ${JSON.stringify(entering.transitions)} ms de transición, y se esperan ${still ? 'ninguna' : `${dur} ms`}: en componentes.css, la transición de su recorte va con --dur-base dentro de «prefers-reduced-motion:no-preference»`
          );
          await settle();
          const open = await line();
          expect(near(open.shown, open.title), `${label}: señalado, el filete de «${name}» llega a ${open.shown} px y el título mide ${open.title}: en componentes.css, el título enlazado mide lo que su texto y su recorte se abre entero`);
          expect(!open.underlined && !open.recolored, `${label}: señalado, el título «${name}» se subraya o cambia de tinta, y solo se alarga su filete: revisa «.seccion-cabeza h2 > a» en componentes.css y las reglas de su sección`);
          await page.mouse.move(0, 0);
          const leaving = await line();
          expect(
            still ? leaving.transitions.every((ms) => ms <= 0.01) : leaving.transitions.length === 1 && leaving.transitions[0] === dur,
            `${label}: al retirar el puntero de «${name}», el filete empieza ${JSON.stringify(leaving.transitions)} ms de transición, y se esperan ${still ? 'ninguna' : `${dur} ms`}: la transición del recorte va en la regla del filete en reposo, no en la de :hover`
          );
          await settle();
          const back = await line();
          expect(near(back.shown, rest.shown), `${label}: al retirar el puntero, el filete de «${name}» queda en ${back.shown} px y no vuelve a los ${rest.shown} de reposo: revisa sus reglas de :hover y de :focus-visible en componentes.css`);
          // Con el teclado: el tabulador llega al título desde su cabecera.
          await title.evaluate((link) => {
            const head = link.closest('.seccion-cabeza');
            head.setAttribute('tabindex', '-1');
            head.focus();
          });
          await page.keyboard.press('Tab');
          await settle();
          const keyed = await line();
          expect(keyed.focused, `${label}: el tabulador no llega a «${name}» con el anillo de foco: el título enlazado debe ser el primer enlace de su cabecera`);
          expect(near(keyed.shown, keyed.title), `${label}: con el teclado, el filete de «${name}» llega a ${keyed.shown} px y el título mide ${keyed.title}: en componentes.css, su regla de :focus-visible abre el recorte como la de :hover`);
        }
      }
    },
  },
  {
    name: 'El dossier enseña su botón de imprimir y abre el diálogo de impresión',
    widths: [951],
    async run({ page }) {
      await page.addInitScript(() => {
        window.print = () => {
          window.printed = (window.printed || 0) + 1;
        };
      });
      await visit(page, '/dossier/');
      const button = page.locator('[data-print]');
      expect(await button.isVisible(), 'dossier.js no enseña el botón de imprimir');
      await button.click();
      expect((await page.evaluate(() => window.printed)) === 1, 'el botón no abre el diálogo de impresión');
    },
  },
  {
    name: 'Las voces enseñan en una fila las que dice la portada, con el guion y sin él',
    widths: [951, 375],
    async run({ page, context }, width) {
      // Cuántas se ven lo deciden A_LA_VISTA y A_LA_VISTA_TELEFONO en Python, que llegan en los
      // atributos data- de la sección con el corte del teléfono: ni la hoja ni el guion repiten
      // el número.
      const expectRow = async (tab, label) => {
        await visit(tab, '/');
        const row = await tab.evaluate(() => {
          const section = document.querySelector('[data-integrantes]');
          const phone = window.matchMedia(section.dataset.telefono).matches;
          const shown = [...section.querySelectorAll('.integrante')]
            .filter((li) => getComputedStyle(li).display !== 'none')
            .map((li) => li.getBoundingClientRect())
            .filter((box) => box.width > 1);
          return {
            expected: Number(phone ? section.dataset.aLaVistaTelefono : section.dataset.aLaVista),
            shown: shown.length,
            columns: new Set(shown.map((r) => Math.round(r.left))).size,
            oneRow: shown.every((r) => r.top < shown[0].bottom && r.bottom > shown[0].top),
            width: shown.length ? Math.round(shown[0].width) : 0,
          };
        });
        expect(row.expected > 0, `${label}: la sección no dice cuántas se ven`);
        expect(row.shown === row.expected, `${label}: se ven ${row.shown} y la portada dice ${row.expected}`);
        expect(row.columns === row.shown && row.oneRow, `${label}: las que se ven no van en una fila`);
        return row.width;
      };
      const withScript = await expectRow(page, 'con el guion');
      const noScripts = await context.browser().newContext({ ...WINDOWS[width], javaScriptEnabled: false });
      try {
        const bare = await expectRow(await noScripts.newPage(), 'sin el guion');
        // Las que esperan no le quitan sitio a la fila: cada retrato mide lo mismo que sin el guion.
        expect(withScript === bare, `con el guion, cada retrato mide ${withScript} px; sin él, ${bare}`);
      } finally {
        await noScripts.close();
      }
    },
  },
  {
    name: '«Las voces»: el relevo solo cambia lo que se ve, y el lector recibe la lista entera y quieta',
    widths: [951, 375],
    async run({ page }, width) {
      await visit(page, '/');
      const section = page.locator('[data-integrantes]');
      await section.scrollIntoViewIfNeeded();
      const look = async () => {
        const row = await portraitsInView(section);
        return {
          names: row.map((card) => card.name),
          lefts: row.map((card) => Math.round(card.left)),
          tops: row.map((card) => Math.round(card.top)),
        };
      };
      const tree = () => section.locator('.integrantes-retratos').ariaSnapshot();
      const roster = await section.locator('.member-name').allTextContents();
      const before = await look();
      const treeBefore = await tree();
      // En la pantalla ancha llega sola cada 1,8 s; en el teléfono, al deslizar el dedo.
      if (width === 375) await swipe(section.locator('.integrantes-retratos'), -160);
      const moved = await until(async () => (await look()).names.join() !== before.names.join(), 5000);
      expect(moved, 'en 5 s no llega ninguna otra integrante');
      await page.waitForTimeout(SETTLE_MS);
      const after = await look();
      const items = (treeBefore.match(/- listitem/g) || []).length;
      expect(items === roster.length, `el lector recibe ${items} de las ${roster.length} integrantes`);
      expect((await tree()) === treeBefore, 'el relevo cambia lo que recibe el lector de pantalla');
      expect(after.lefts.join() === before.lefts.join(), 'el relevo mueve los lugares de la fila');
      const pairsLower = (tops) => tops.every((top, i) => i % 2 === 0 || top > tops[i - 1]);
      expect(pairsLower(before.tops) && pairsLower(after.tops), 'los pares de la fila no van más abajo');
      // Llega la que más esperaba, al lugar de la que se va, y las demás no se mueven.
      const arrived = after.names.filter((name) => !before.names.includes(name));
      const waiting = roster.filter((name) => !before.names.includes(name));
      expect(
        arrived.length && arrived.every((name) => waiting.slice(0, arrived.length).includes(name)),
        `llegan ${arrived.join(', ')}, y las que más esperaban eran ${waiting.slice(0, arrived.length).join(', ')}`
      );
      expect(
        after.names.every((name, i) => name === before.names[i] || arrived.includes(name)),
        `la fila pasa de ${before.names.join(', ')} a ${after.names.join(', ')}: alguna cambió de lugar`
      );
    },
  },
  {
    name: 'El tabulador recorre «Las voces» en el orden en que se ven, también después del relevo',
    widths: [951],
    async run({ page }) {
      await visit(page, '/');
      const section = page.locator('[data-integrantes]');
      await section.scrollIntoViewIfNeeded();
      // Tras el primer relevo, la fila ya no va en el orden de la lista.
      const scrambled = await until(
        async () => (await portraitsInView(section)).some((card, i, row) => i && card.index < row[i - 1].index),
        5000
      );
      expect(scrambled, 'en 5 s ningún relevo cambia el orden de la fila: no hay nada que medir');
      // Con el foco dentro, el relevo se detiene: la fila queda quieta mientras se tabula.
      await section.locator('.integrantes-cta a').focus();
      await page.waitForTimeout(SETTLE_MS);
      const row = (await portraitsInView(section)).map((card) => card.name);
      const focused = () =>
        page.evaluate(() => {
          const el = document.activeElement;
          return {
            name: el.closest('.integrante')?.querySelector('.member-name').textContent ?? null,
            below: !!(document.querySelector('[data-integrantes]').compareDocumentPosition(el) & Node.DOCUMENT_POSITION_FOLLOWING),
          };
        });
      const visited = [];
      for (let i = 0; i < row.length; i += 1) {
        await page.keyboard.press('Tab');
        visited.push((await focused()).name);
      }
      expect(visited.join() === row.join(), `el tabulador va por ${visited.join(', ')}, y la fila es ${row.join(', ')}`);
      await page.keyboard.press('Tab');
      const out = await focused();
      expect(!out.name && out.below, 'desde el último retrato, el tabulador no sale de la fila hacia lo que sigue');
      await page.keyboard.press('Shift+Tab');
      const back = await focused();
      expect(back.name === row[row.length - 1], `volviendo desde abajo, el tabulador entra por ${back.name}`);
    },
  },
  {
    name: 'Toda la tarjeta lleva a su ficha, y los demás enlaces de la tarjeta, a lo suyo',
    widths: [951, 375],
    async run({ page }) {
      // Adónde lleva pulsar en el centro de cada pieza de la primera tarjeta que tiene todas: el
      // enlace que recibe el pulsado, o nada. Una pieza que dibuja un seudoelemento («.x::before»)
      // no tiene nodo propio: su caja es la que el navegador le resuelve dentro de su elemento.
      const landings = (card, pieces) =>
        page.evaluate(
          ([card, pieces]) => {
            const found = document.querySelector(card);
            if (!found) return null;
            found.scrollIntoView({ block: 'center' });
            const own = found.querySelector('.enlace-total')?.getAttribute('href') ?? 'sin enlace-total';
            const measured = Object.entries(pieces).map(([piece, selector]) => {
              const [element, pseudo] = selector.split(/(?=::)/);
              const node = found.querySelector(element);
              const box = node.getBoundingClientRect();
              if (!pseudo) return { piece, node, x: box.left + box.width / 2, y: box.top + box.height / 2 };
              const drawn = getComputedStyle(node, pseudo);
              const x = box.left + parseFloat(drawn.left) + parseFloat(drawn.width) / 2;
              const y = box.top + parseFloat(drawn.top) + parseFloat(drawn.height) / 2;
              return { piece, node, x, y };
            });
            const at = measured.map(({ piece, x, y }) => [piece, document.elementFromPoint(x, y)?.closest('a')?.getAttribute('href') ?? null]);
            const links = measured.map(({ piece, node }) => [piece, node.closest('a')?.getAttribute('href') ?? own]);
            return { at: Object.fromEntries(at), links: Object.fromEntries(links) };
          },
          [card, pieces]
        );
      // Una fila de texto con sección, firma y miniatura, en una sección, que sigue en filas: la
      // sección y la firma llevan a lo suyo; la fecha y la miniatura, que no son enlaces, al texto.
      await visit(page, '/seccion/resenas/');
      const fila = await landings('.fila:has(.kicker a):has(.fila-pie a):has(.fila-miniatura)', {
        sección: '.kicker a',
        firma: '.fila-pie a',
        fecha: '.fila-fecha',
        miniatura: '.fila-miniatura',
      });
      expect(fila, '/seccion/resenas/: no hay una fila con sección, firma y miniatura que medir');
      expect(JSON.stringify(fila.at) === JSON.stringify(fila.links), `/seccion/resenas/: la fila lleva a ${JSON.stringify(fila.at)} y debía llevar a ${JSON.stringify(fila.links)}`);
      // Una tarjeta de registro con su evento: el evento lleva al evento; la miniatura y la marca ▶
      // de su esquina, que va por encima de la capa del enlace, al registro.
      await visit(page, '/registros/');
      const tarjeta = await landings('.recording-card:has(.meta a)', {
        evento: '.meta a',
        miniatura: '.rec-miniatura',
        marca: '.rec-miniatura::before',
      });
      expect(tarjeta, '/registros/: no hay una tarjeta con evento que medir');
      expect(JSON.stringify(tarjeta.at) === JSON.stringify(tarjeta.links), `/registros/: la tarjeta lleva a ${JSON.stringify(tarjeta.at)} y debía llevar a ${JSON.stringify(tarjeta.links)}`);
      // En la obra de la portada, una tarjeta de texto con sección y firma, y una cuartilla con
      // firma: la sección y la firma llevan a lo suyo; la imagen (o lo que vaya en su lugar), los
      // versos y el pie, que no son enlaces, al texto o al poema.
      await visit(page, '/');
      const texto = await landings('.home-obra .tarjeta:has(.kicker a):has(.tarjeta-firma a)', {
        sección: '.kicker a',
        firma: '.tarjeta-firma a',
        imagen: '.tarjeta-imagen',
        pie: '.tarjeta-pie',
      });
      expect(texto, '/: no hay en la obra una tarjeta de texto con sección y firma que medir');
      expect(JSON.stringify(texto.at) === JSON.stringify(texto.links), `/: la tarjeta de texto lleva a ${JSON.stringify(texto.at)} y debía llevar a ${JSON.stringify(texto.links)}`);
      const poema = await landings('.home-obra .cuartilla:has(.cuartilla-firma a)', {
        versos: '.cuartilla-hoja',
        firma: '.cuartilla-firma a',
        pie: '.cuartilla-pie',
      });
      expect(poema, '/: no hay en la obra una cuartilla con firma que medir');
      expect(JSON.stringify(poema.at) === JSON.stringify(poema.links), `/: la cuartilla lleva a ${JSON.stringify(poema.at)} y debía llevar a ${JSON.stringify(poema.links)}`);
    },
  },
  {
    name: 'Lo que lleva hidden no se ve, con los guiones y sin ellos',
    widths: [951, 375],
    async run({ page, context }, width) {
      // Se mide cada elemento con el atributo: si un `display` del autor le gana a `hidden`, se ve.
      // `components` son los que tienen que estar entre los medidos, para que no pase en vacío.
      const expectHidden = async (tab, route, components) => {
        await visit(tab, route);
        const shown = await tab.evaluate(() =>
          [...document.querySelectorAll('[hidden]')]
            .filter((e) => getComputedStyle(e).display !== 'none')
            .map((e) => e.className || e.tagName)
        );
        expect(!shown.length, `${route}: se ven aunque llevan hidden: ${shown.join(', ')}`);
        for (const selector of components) {
          const count = await tab.locator(`${selector}[hidden]`).count();
          expect(count > 0, `${route}: no hay ningún ${selector} oculto que medir`);
        }
      };
      // Con los guiones: las fichas del estante que no están al frente. A las voces que esperan
      // turno el guion les quita el hidden: quedan en la lista para el lector, fuera de la fila.
      await expectHidden(page, '/', ['.estante-ficha']);
      // Sin ellos: la hoja de contactos de la tirada, las voces que esperan y el botón de
      // imprimir del dossier.
      const noScripts = await context.browser().newContext({ ...WINDOWS[width], javaScriptEnabled: false });
      try {
        const bare = await noScripts.newPage();
        await expectHidden(bare, '/', ['.tirada-contactos', '.integrante']);
        await expectHidden(bare, '/dossier/', ['[data-print]']);
      } finally {
        await noScripts.close();
      }
    },
  },
  {
    name: 'En cada ficha, entre su cabecera y el título de su primera sección, el mismo aire',
    widths: [951, 390],
    async run({ page }) {
      // Del borde de abajo de la cabecera (`head`) al título de la primera sección, y si el título
      // va justo después de la cabecera, solo o abriendo su sección.
      const gapBelow = (head) =>
        page.evaluate((selector) => {
          const top = document.querySelector(selector);
          const title = document.querySelector('main .subhead');
          if (!top || !title) return null;
          const after = top.nextElementSibling;
          return {
            gap: title.getBoundingClientRect().top - top.getBoundingClientRect().bottom,
            next: after === title || after.firstElementChild === title,
          };
        }, head);
      // La medida: la de la ficha de una integrante, que abre con su retrato.
      await visit(page, '/integrante/fernanda-soto/');
      const reference = await gapBelow('main .ficha-cabecera');
      expect(reference && reference.gap > 0, 'la ficha de una integrante no tiene un título que medir bajo su cabecera');
      // Las que abren con el filete de su cabecera y, justo debajo, el título de una sección.
      const wrong = [];
      for (const route of ['/obra/la-casa-vacia/', '/editorial/ediciones-ceniza/', '/autor/camila-reyes/', '/colaborador/diego-salinas/']) {
        await visit(page, route);
        const measured = await gapBelow('main .index-head');
        expect(measured && measured.next, `${route}: bajo el filete de la cabecera no va el título de una sección`);
        if (Math.abs(measured.gap - reference.gap) >= 0.5) wrong.push(`${route}, ${measured.gap} px`);
      }
      expect(
        !wrong.length,
        `entre el filete y el título hay, en ${wrong.join('; en ')}, y en la ficha de una integrante, ${reference.gap} px`
      );
    },
  },
  {
    name: 'En la ficha de una persona, abrir y cerrar lo plegado de un libro no mueve su cubierta ni la línea que se pulsa, y abrir una parte no cierra otra',
    widths: [951, 390],
    async run({ page }) {
      // Un libro con partes, cada una tras su línea, y uno sin ellas, que se abre con un botón.
      for (const route of ['/integrante/fernanda-soto/', '/integrante/paula-miranda/']) {
        await visit(page, route);
        const folds = page.locator('.pub-abierta details');
        const count = await folds.count();
        expect(count > 0, `${route}: ningún libro tiene nada plegado`);
        // Dónde quedan, en la ventana, la cubierta y la línea de un plegado; a qué altura de su libro
        // va la cubierta, que no acompaña a quien baja por el índice, y qué plegados están abiertos.
        const read = (n) =>
          folds.evaluateAll(async (all, chosen) => {
            await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
            const book = all[chosen].closest('.pub-abierta');
            const cover = book.querySelector('.pub-abierta-tapa').getBoundingClientRect().top;
            return {
              cover,
              place: cover - book.getBoundingClientRect().top,
              line: all[chosen].querySelector('summary').getBoundingClientRect().top,
              open: all.map((fold) => fold.open),
            };
          }, n);
        const arrival = await read(0);
        expect(!arrival.open.some(Boolean), `${route}: al entrar hay algo desplegado`);
        // Se abren uno tras otro, sin cerrar ninguno, y después se cierran.
        const presses = [true, false].flatMap((opens) => [...Array(count).keys()].map((n) => [n, opens]));
        for (const [n, opens] of presses) {
          const line = folds.nth(n).locator('summary');
          const what = `${route}: al ${opens ? 'abrir' : 'cerrar'} «${(await line.innerText()).replace(/\s+/g, ' ')}»`;
          // La línea, a media ventana: la cubierta queda donde la dejó quien va leyendo el índice. Al
          // bajar, la cabecera pasa a la cápsula con una transición de vista, que tapa la página
          // mientras dura y empieza un par de cuadros después de bajar: se pulsa cuando la cabecera
          // ya es la cápsula y la línea recibe el clic.
          await line.evaluate((summary) => summary.scrollIntoView({ block: 'center', behavior: 'instant' }));
          const reachable = () =>
            line.evaluate((summary) => {
              const box = summary.getBoundingClientRect();
              const hit = document.elementFromPoint(box.left + box.width / 2, box.top + box.height / 2);
              return document.documentElement.dataset.barra === 'pildora' && summary.contains(hit);
            });
          expect(await until(reachable, 2000), `${what}, la línea no llega a recibir el clic`);
          const before = await read(n);
          await line.click();
          const after = await read(n);
          const expected = before.open.map((open, i) => (i === n ? opens : open));
          expect(after.open.join() === expected.join(), `${what}, no cambia solo esa línea`);
          const moves = {
            'la cubierta se mueve': after.cover - before.cover,
            'la línea se mueve': after.line - before.line,
            'la cubierta está más abajo que al entrar:': after.place - arrival.place,
          };
          for (const [fault, px] of Object.entries(moves)) {
            expect(Math.abs(px) < 0.5, `${what}, ${fault} ${px.toFixed(1)} px`);
          }
        }
      }
    },
  },
  {
    name: 'Antes del título de una sección, el mismo aire: en el dossier, también en la caja del contacto, y en la agenda sin fechas',
    widths: [951, 390],
    async run({ page }) {
      // En el dossier, del borde de abajo de lo anterior al título de cada sección.
      await visit(page, '/dossier/');
      const sections = await page.evaluate(() =>
        [...document.querySelectorAll('main .dossier-doc > .dossier-section')].map((section) => {
          const title = section.querySelector('.subhead');
          return {
            title: title.textContent.trim(),
            gap: title.getBoundingClientRect().top - section.previousElementSibling.getBoundingClientRect().bottom,
          };
        })
      );
      const contact = sections.find((section) => section.title === 'Contacto');
      const others = sections.filter((section) => section !== contact);
      expect(contact && others.length, 'el dossier no tiene la sección «Contacto» y otra con la que medir el aire');
      // La medida: la de la primera de las demás secciones, que tienen que coincidir entre sí.
      const reference = others[0];
      const differs = (gap) => Math.abs(gap - reference.gap) >= 0.5;
      const wrong = [...others, contact]
        .filter((section) => differs(section.gap))
        .map((section) => `en el dossier, antes de «${section.title}», ${section.gap} px`);
      // En la agenda sin fechas, del aviso al título de lo más reciente.
      await visit(page, '/agenda/');
      const agenda = await page.evaluate(() => {
        const notice = document.querySelector('main .vacio');
        const title = notice && notice.nextElementSibling;
        if (!title || !title.matches('.subhead')) return null;
        return { title: title.textContent.trim(), gap: title.getBoundingClientRect().top - notice.getBoundingClientRect().bottom };
      });
      expect(agenda, '/agenda/ no muestra el aviso sin fechas con el título de una sección debajo: no hay aire que medir');
      if (differs(agenda.gap)) wrong.push(`en la agenda, antes de «${agenda.title}», ${agenda.gap} px`);
      expect(!wrong.length, `${wrong.join('; ')}, y no los ${reference.gap} px que hay en el dossier antes de «${reference.title}»`);
    },
  },
  {
    name: 'Con el foco, cada botón y cada pieza con caja conserva sus esquinas, y el anillo se ve',
    widths: [951, 375],
    async run({ page }) {
      // Las piezas que tienen que estar entre las medidas, para que no pase en vacío.
      const kinds = ['.skip', '.btn', '.form button', '.tag', '.embed-play', '.tirada-contacto', '.ejemplar-lomo'];
      const measured = new Set();
      const wrong = [];
      const review = (where, pieces) => {
        for (const piece of pieces) {
          piece.kinds.forEach((kind) => measured.add(kind));
          if (piece.focused !== piece.rest) {
            wrong.push(`${where}: ${piece.name} tiene esquinas de ${piece.rest} y, con el foco, de ${piece.focused}`);
          }
          if (!piece.ring) wrong.push(`${where}: ${piece.name} tiene el foco y no se ve el anillo`);
        }
      };
      const routes = ['/', '/textos/', '/texto/resena-la-casa-vacia/', '/registro/recital-nuevas-voces/', '/enviar/', '/buscar/?q=casa'];
      for (const route of routes) {
        await visit(page, route);
        // Con el teclado, también se ve el foco que pone un guion (`:focus-visible`).
        await page.keyboard.press('Tab');
        review(route, await page.evaluate(measureCorners, [kinds, false]));
      }
      // El campo de la lupa solo se ve con la lupa abierta, que le da el foco.
      await visit(page, '/registros/');
      await page.click('.busqueda summary');
      const inField = await page
        .waitForFunction(() => document.activeElement.matches('.busqueda input[type="search"]'), null, { timeout: 2000 })
        .then(() => true, () => false);
      expect(inField, 'al abrir la lupa, el foco no va al campo');
      const lupa = await page.evaluate(measureCorners, [kinds, true]);
      expect(lupa.length === 1, 'el campo de la lupa no se pudo medir');
      review('/registros/ (la lupa)', lupa);
      expect(!wrong.length, wrong.join(' · '));
      const missing = kinds.filter((kind) => !measured.has(kind));
      expect(!missing.length, `no hay ningún ${missing.join(', ')} que medir`);
    },
  },
  {
    name: 'En el panel, el editor de un texto abre habilitado, con su cuerpo, lo que se escribe entra y las direcciones del sitio van desde la raíz',
    widths: [951, 375],
    async run({ page }) {
      // Lo que se escribe en el editor no se guarda.
      const title = await openEditor(page);
      const editor = await page.evaluate(() => {
        const instance = window.tinymce.get('id_body');
        const saved = new DOMParser().parseFromString(document.getElementById('id_body').value, 'text/html');
        const box = instance.getContainer().getBoundingClientRect();
        return {
          mode: instance.mode.get(),
          disabled: instance.options.get('disabled'),
          enabled: instance.ui.isEnabled(),
          shown: box.width > 0 && box.height > 0,
          showing: instance.getBody().textContent,
          body: saved.body.textContent,
        };
      });
      expect(editor.shown, `el editor de «${title}» no se ve`);
      expect(
        editor.mode === 'design' && !editor.disabled && editor.enabled,
        `el editor de «${title}» no deja editar: modo ${editor.mode}, disabled ${editor.disabled}`
      );
      // El texto, sin los blancos: entre los bloques, el editor no conserva los saltos de línea.
      const letters = (text) => text.replace(/\s+/g, '');
      const shorten = (text) => text.replace(/\s+/g, ' ').trim().slice(0, 60);
      expect(letters(editor.body), `«${title}» no tiene cuerpo con el que comparar el editor`);
      expect(
        letters(editor.showing) === letters(editor.body),
        `el editor de «${title}» muestra «${shorten(editor.showing)}», y el cuerpo empieza «${shorten(editor.body)}»`
      );
      // Al final del cuerpo, con el teclado.
      const mark = 'Prueba de humo del panel';
      await page.frameLocator('iframe.tox-edit-area__iframe').locator('body').click();
      await page.keyboard.press('Control+End');
      await page.keyboard.type(` ${mark}`);
      const typed = await page.evaluate(() => window.tinymce.get('id_body').getBody().textContent);
      expect(typed.includes(mark), `en el editor de «${title}», lo escrito no entró: termina en «${typed.slice(-60)}»`);
      // Una imagen y un enlace del sitio con su dirección entera, como al pegarlos desde una página
      // pública, y la imagen relativa de un cuerpo viejo: lo que enviaría el formulario los nombra
      // desde la raíz, que es como los resuelve la página donde se publica el cuerpo. La imagen no
      // existe y se sirve aquí.
      const image = '/media/prueba-de-humo.png';
      await page.route(ORIGIN + image, (route) =>
        route.fulfill({ status: 200, contentType: 'image/png', body: PIXEL })
      );
      const saved = await page.evaluate((image) => {
        const instance = window.tinymce.get('id_body');
        instance.insertContent(
          `<p><img src="${location.origin}${image}" alt="Prueba de humo"> ` +
            `<a href="${location.origin}/textos/">Textos</a> ` +
            `<img src="../../../..${image}" alt="Prueba de humo, relativa"></p>`
        );
        instance.save();
        const sent = new DOMParser().parseFromString(document.getElementById('id_body').value, 'text/html');
        return [...sent.querySelectorAll('img[alt^="Prueba de humo"], a[href$="/textos/"]')].map(
          (node) => node.getAttribute(node.tagName === 'A' ? 'href' : 'src')
        );
      }, image);
      expect(
        saved.join(' ') === `${image} /textos/ ${image}`,
        `el editor de «${title}» guardaría ${saved.join(', ')}, y no desde la raíz: ${image}, /textos/, ${image}`
      );
    },
  },
  {
    name: 'En el panel, el cuadro del enlace pide solo lo que el enlace guarda (la dirección, el texto y lo que sale al pasar el ratón) y no sugiere direcciones que no llevan a nada',
    widths: [951],
    async run({ page }) {
      // Lo que se escribe en el editor no se guarda.
      await openEditor(page);
      await writeLink(page);
      const fields = await openLinkDialog(page);
      const typed = ['https://ejemplo.cl/poema', 'el texto del enlace', 'lo que sale al pasar el ratón'];
      expect(
        (await fields.count()) === typed.length,
        `el cuadro del enlace pide ${await fields.count()} cosas, y el enlace guarda ${typed.length}`
      );
      // Un título del texto no se puede enlazar: se publica sin el id al que apuntaría el enlace.
      await fields.first().fill('');
      await fields.first().pressSequentially('#');
      await page.waitForTimeout(300);
      expect(!(await page.locator('.tox-menu').count()), 'al escribir la dirección, el cuadro sugiere los títulos del texto');
      for (const [index, text] of typed.entries()) await fields.nth(index).fill(text);
      await accept(page);
      expect(await dialogsClosed(page), 'el cuadro del enlace no se cierra al aceptarlo');
      const saved = await savedLink(page);
      expect(
        saved.join(' · ') === typed.join(' · '),
        `el enlace guardaría «${saved.join(' · ')}», y en el cuadro se escribió «${typed.join(' · ')}»`
      );
    },
  },
  {
    name: 'En el panel, a la dirección de un enlace que empieza por un dominio y no dice «https://», el editor se lo pone sin preguntar; las del sitio y las que ya dicen cómo se abren quedan como estaban',
    widths: [951],
    async run({ page }) {
      // Lo que se escribe en el editor no se guarda.
      await openEditor(page);
      const wrong = [];
      for (const [address, expected] of [
        ['ejemplo.cl/poema', 'https://ejemplo.cl/poema'],
        // Copiadas con los espacios de los lados.
        [' www.ejemplo.cl ', 'https://www.ejemplo.cl'],
        [' http://ejemplo.cl/poema ', 'http://ejemplo.cl/poema'],
        [' mailto:revista@ejemplo.cl ', 'mailto:revista@ejemplo.cl'],
        ['/textos/', '/textos/'],
        ['textos/', '/textos/'],
        ['../textos/', '/textos/'],
        ['/media/poema.pdf', '/media/poema.pdf'],
        ['?tema=cuerpo.y.voz', '/?tema=cuerpo.y.voz'],
        ['#nota.1', '#nota.1'],
      ]) {
        await writeLink(page);
        const fields = await openLinkDialog(page);
        await fields.first().fill(address);
        await accept(page);
        expect(await dialogsClosed(page), `con la dirección «${address}», el editor pregunta algo`);
        const [saved] = await savedLink(page);
        if (saved !== expected) wrong.push(`«${address}» quedaría en «${saved}», y no en «${expected}»`);
      }
      expect(!wrong.length, wrong.join(' · '));
    },
  },
  {
    name: 'En el panel, una foto soltada o pegada en un texto no entra, y el editor dice dónde se suben; entran el texto que venía con ella y la imagen copiada de una página',
    widths: [951],
    async run({ page }) {
      // Lo que se escribe en el editor no se guarda.
      await openEditor(page);
      const body = page.frameLocator('iframe.tox-edit-area__iframe').locator('body');
      const photo = `<img src="data:image/png;base64,${PIXEL.toString('base64')}" alt="">`;
      const image = `<img src="${ORIGIN}/static/admin/img/icon-yes.svg" alt="">`;
      const look = () =>
        page.evaluate(() => {
          const written = window.tinymce.get('id_body').getBody();
          const images = written.querySelectorAll('img').length;
          const notices = [...document.querySelectorAll('.tox-notification')].map((notice) => notice.innerText.trim());
          return `«${written.innerText.replace(/\s+/g, ' ').trim()}» con ${images} imágenes; aviso: ${notices.join(' ') || 'ninguno'}`;
        });
      const wrong = [];
      for (const [what, act, expected] of [
        ['soltar una foto', () => dropFile(body, 'foto.png', 'image/png'), /^«Uno\.» con 0 .*Recursos/],
        ['pegar una captura', () => paste(page, { 'image/png': PIXEL }), /^«Uno\.» con 0 .*Recursos/],
        [
          'pegar un texto con una foto',
          () => paste(page, { 'text/html': `<p>Dos.</p><p>${photo}</p>` }),
          /^«Uno\. Dos\.» con 0 .*Recursos/,
        ],
        ['pegar una imagen de una página', () => paste(page, { 'text/html': image }), /^«Uno\.» con 1 .*ninguno$/],
        ['pegar un texto', () => paste(page, { 'text/plain': ' Dos.' }), /^«Uno\. Dos\.» con 0 .*ninguno$/],
      ]) {
        await page.evaluate(() => {
          const editor = window.tinymce.get('id_body');
          [...editor.notificationManager.getNotifications()].forEach((notice) => notice.close());
          editor.setContent('<p>Uno.</p>');
        });
        await page.locator('.tox-notification').waitFor({ state: 'detached' });
        await act();
        // Lo que llega tarde también cuenta: se mira otra vez cuando ya no debería cambiar nada.
        await until(async () => expected.test(await look()), 3000);
        await page.waitForTimeout(300);
        const seen = await look();
        if (!expected.test(seen)) wrong.push(`al ${what} tras «Uno.», queda ${seen}`);
      }
      expect(!wrong.length, wrong.join(' · '));
    },
  },
  {
    name: 'En el panel, con el español entre los idiomas del navegador, su corrector revisa lo que se escribe en el editor; el botón derecho abre el menú del navegador, con sus sugerencias, y sobre un enlace, el del editor',
    widths: [951],
    async run({ context, page }, width) {
      const read = async (tab) => {
        await openEditor(tab);
        return tab.evaluate(() => {
          const body = window.tinymce.get('id_body').getBody();
          return { checked: body.spellcheck, lang: body.ownerDocument.documentElement.lang };
        });
      };
      // La pestaña de la prueba abre en inglés: con los diccionarios de ese navegador, el corrector
      // subrayaría casi todo.
      expect(!(await read(page)).checked, 'en un navegador sin español, el corrector del editor queda encendido');
      const spanish = await context.browser().newContext(WINDOWS[width]);
      try {
        // Como al añadir el español en los ajustes de un navegador en inglés: queda el último.
        await spanish.addInitScript(() =>
          Object.defineProperty(navigator, 'languages', { get: () => ['en-US', 'en', 'es'] })
        );
        const { checked, lang } = await read(await spanish.newPage());
        expect(checked, 'en un navegador con español, el corrector del editor queda apagado');
        expect(lang === 'es', `el documento donde se escribe el texto dice que está en «${lang}»`);
      } finally {
        await spanish.close();
      }
      // El menú del navegador no se puede ver desde aquí: sale si el editor no evita el evento.
      await writeLink(page);
      await page.evaluate(() => {
        window.menus = [];
        window.tinymce.get('id_body').getWin().addEventListener('contextmenu', (event) =>
          window.menus.push(event.defaultPrevented ? 'el del editor' : 'el del navegador')
        );
      });
      for (const selector of ['h2', 'a']) {
        await page.frameLocator('iframe.tox-edit-area__iframe').locator(selector).first().click({ button: 'right' });
      }
      const menus = await page.evaluate(() => window.menus.join(' y '));
      expect(
        menus === 'el del navegador y el del editor',
        `el botón derecho sobre un título y sobre un enlace abre, por orden, ${menus || 'ninguno'}`
      );
    },
  },
  {
    name: 'En el panel, el editor habla castellano: los botones, el pie, el cuadro del enlace y su pregunta, el menú del botón derecho y los avisos al soltar un archivo y al pegar una foto',
    widths: [951],
    async run({ page }) {
      // Lo que se escribe en el editor no se guarda.
      await openEditor(page);
      await writeLink(page);
      const said = new Set();
      const listen = async () => (await page.evaluate(editorTexts)).forEach((text) => said.add(text));
      const link = page.frameLocator('iframe.tox-edit-area__iframe').locator('a').first();
      await link.click();
      await listen();
      // Los rótulos que solo salen al pasar el ratón: los del pie. El de un botón es el nombre que
      // lee un lector de pantalla.
      for (const place of ['.tox-statusbar__path-item', '.tox-statusbar__resize-handle']) {
        await page.locator(place).first().hover();
        await page.locator('.tox-tooltip').waitFor();
        await listen();
        await page.mouse.move(0, 0);
        await page.locator('.tox-tooltip').waitFor({ state: 'detached' });
      }
      // En una ventana angosta, los botones que no caben quedan tras uno más.
      await page.setViewportSize(WINDOWS[390].viewport);
      await page.locator('.tox-toolbar__primary [aria-expanded]').waitFor();
      await listen();
      await page.setViewportSize(WINDOWS[951].viewport);
      // El cuadro del enlace y lo que pregunta si la dirección es un correo.
      const fields = await openLinkDialog(page);
      await fields.first().fill('revista@ejemplo.cl');
      await listen();
      await accept(page);
      await page.locator('.tox-confirm-dialog').waitFor();
      await listen();
      await accept(page);
      expect(await dialogsClosed(page), 'el cuadro del enlace no se cierra tras responder la pregunta');
      await link.click({ button: 'right' });
      await page.locator('.tox-menu').waitFor();
      await listen();
      await page.keyboard.press('Escape');
      await dropFile(page.locator('.tox-toolbar__primary'), 'poema.pdf', 'application/pdf');
      await page.locator('.tox-notification').waitFor();
      await paste(page, { 'image/png': PIXEL });
      await page.locator('.tox-notification').nth(1).waitFor();
      await listen();

      // Lo que dice el editor es lo que hay en richtext_es.js, en los dos sentidos: un texto que
      // TinyMCE añade o cambia sale en inglés, y el que deja de usar no sale nunca.
      const known = await page.evaluate(() =>
        Object.values(window.tinymce.util.I18n.getData().es || {}).map((text) => ({
          text,
          // «Alto del editor: {0} píxeles» vale con cualquier número.
          pattern: text.replace(/[.*+?^$()|[\]\\]/g, '\\$&').replace(/\{\d+\}/g, '.+'),
        }))
      );
      expect(known.length, 'el editor no tiene sus textos en castellano (richtext_es.js)');
      const says = ({ pattern }, text) => new RegExp(`^${pattern}$`).test(text);
      const foreign = [...said].filter((text) => !known.some((entry) => says(entry, text)));
      expect(!foreign.length, `el editor dice, y no está en richtext_es.js: «${foreign.join('», «')}»`);
      const unused = known.filter((entry) => ![...said].some((text) => says(entry, text)));
      expect(!unused.length, `está en richtext_es.js, y el editor no lo dice: «${unused.map((u) => u.text).join('», «')}»`);
    },
  },
  {
    name: 'En el panel, cada lista cabe en su caja: a 951 px con el menú, que empieza cerrado, y el filtro arriba, y a 1440 con el menú, que empieza abierto, y el filtro al lado; solo parte sus títulos y sus fechas si sin partirlos no cabe, también tras estrechar la ventana o abrir el menú, y a 951, quien abre el menú lo encuentra abierto en la lista siguiente',
    widths: [951, 1440],
    async run({ page }, width) {
      await enterPanel(page, BASE, '/admin/');
      const lists = await panelLists(page, BASE);
      expect(lists.length > 1, `el índice del panel enseña ${lists.length} listas`);
      // Sin nada elegido en el navegador (cada comprobación abre uno nuevo), el menú empieza
      // cerrado en una ventana estrecha y abierto en una ancha.
      const narrow = width === 951;
      const where = narrow ? 'arriba' : 'al lado';
      const wrong = [];
      let measured = 0;
      for (const route of lists) {
        await visit(page, route);
        const list = await page.evaluate(measureList);
        if (list.menuOpen !== !narrow) wrong.push(`${route}: el menú empieza ${list.menuOpen ? 'abierto' : 'cerrado'}`);
        if (list.filter && list.filter !== where) wrong.push(`${route}: el filtro está ${list.filter}`);
        if (list.overflow) wrong.push(`${route}: la página desborda ${list.overflow} px`);
        if (!list.table) continue;
        measured += 1;
        if (list.needed > list.box) {
          wrong.push(`${route}: la tabla pide ${list.needed} px en ${list.box}; quedan fuera: ${list.cut.join(', ')}`);
        }
        if (list.split === list.fitsUnsplit) wrong.push(`${route}: ${splitting(list)}`);
      }
      expect(measured, 'ninguna lista del panel tiene una tabla que medir');
      expect(!wrong.length, wrong.join(' · '));
      if (!narrow) return;
      // Que empiece cerrado no se guarda como elegido: en una ventana ancha empieza abierto.
      await page.setViewportSize(WINDOWS[1440].viewport);
      await visit(page, lists[0]);
      expect(
        (await page.evaluate(measureList)).menuOpen,
        'tras las listas a 951 px, a 1440 el menú empieza cerrado: quedó guardado sin que nadie lo eligiera'
      );
      // Al estrecharse la ventana, la tabla vuelve a medirse (el evento resize llega antes que
      // el cuadro siguiente).
      await page.setViewportSize(WINDOWS[951].viewport);
      await page.evaluate(
        () => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)))
      );
      const narrowed = await page.evaluate(measureList);
      expect(
        !narrowed.table || narrowed.split !== narrowed.fitsUnsplit,
        `en ${lists[0]}, al estrechar la ventana de 1440 a 951 px con el menú abierto, ${splitting(narrowed)}`
      );
      // La flecha doble lo abre, y la tabla vuelve a medirse; la lista siguiente lo enseña
      // abierto.
      await visit(page, lists[0]);
      await page.click('#toggle-nav-sidebar');
      const opened = await page.evaluate(measureList);
      expect(
        !opened.table || opened.split !== opened.fitsUnsplit,
        `en ${lists[0]}, con el menú recién abierto, ${splitting(opened)}`
      );
      await visit(page, lists[1]);
      expect(
        (await page.evaluate(measureList)).menuOpen,
        'el menú que se abrió con la flecha doble vuelve a estar cerrado en la lista siguiente'
      );
    },
  },
];

// Las opciones que entiende, y si llevan un valor. Otra sale con 2: un nombre mal escrito correría
// la prueba entera sin avisar.
const OPTIONS = { '--base': true, '--lista': false, '--solo': true, '--parte': true };

function checkOptions() {
  for (let i = 0; i < ARGS.length; i += 1) {
    if (!(ARGS[i] in OPTIONS)) {
      console.error(`No conozco «${ARGS[i]}». Las opciones son ${Object.keys(OPTIONS).join(', ')}.`);
      process.exit(2);
    }
    if (OPTIONS[ARGS[i]]) i += 1;
  }
}

// Los valores de una opción que se puede repetir, como --solo; sin valor, sale con 2.
function optionValues(name, example) {
  const values = [];
  ARGS.forEach((arg, i) => {
    if (arg !== name) return;
    const value = ARGS[i + 1];
    if (value === undefined || value.startsWith('--')) {
      console.error(`${name} necesita un valor: ${name} ${example}`);
      process.exit(2);
    }
    values.push(value);
  });
  return values;
}

// Un texto sin mayúsculas ni tildes, para comparar nombres como los escribe una persona.
function folded(text) {
  return text.normalize('NFD').replace(/\p{M}/gu, '').toLocaleLowerCase('es');
}

// Cuánto se parece `text` a `name`, de 0 a 1: para cada palabra de `text`, la parte de sus trozos
// de tres letras que trae la palabra más parecida de `name`, en promedio. Aguanta una letra de más
// o de menos, donde buscar el texto entero no encuentra nada.
function likeness(text, name) {
  const words = (value) => folded(value).split(/[^\p{L}\p{N}]+/u).filter(Boolean);
  const pieces = (word) => {
    const padded = ` ${word} `;
    return new Set([...padded].slice(2).map((_, i) => padded.slice(i, i + 3)));
  };
  const offered = words(name).map(pieces);
  const scores = words(text).map((word) => {
    const wanted = pieces(word);
    const shared = (other) => [...wanted].filter((piece) => other.has(piece)).length;
    return Math.max(0, ...offered.map(shared)) / wanted.size;
  });
  return scores.length ? scores.reduce((a, b) => a + b, 0) / scores.length : 0;
}

// Las comprobaciones cuyo nombre contiene alguno de los textos de --solo, sin distinguir
// mayúsculas ni tildes. Un texto que no está en ningún nombre sale con 2, con los más parecidos.
function chosenChecks() {
  const texts = optionValues('--solo', '"<parte del nombre>"');
  if (!texts.length) return CHECKS;
  const has = (check, text) => folded(check.name).includes(folded(text));
  const missing = texts.filter((text) => !CHECKS.some((check) => has(check, text)));
  missing.forEach((text) => {
    const close = CHECKS.map((check) => [likeness(text, check.name), check.name])
      .filter(([score]) => score >= 0.5)
      .sort((a, b) => b[0] - a[0])
      .slice(0, 3)
      .map(([, name]) => `    ${name}`);
    console.error(`Ninguna comprobación tiene «${text}» en su nombre.`);
    console.error(close.length ? `Las más parecidas:\n${close.join('\n')}` : 'Ninguna se le parece.');
  });
  if (missing.length) {
    console.error('Todos los nombres: node tools/ux/browser-smoke.js --lista');
    process.exit(2);
  }
  return CHECKS.filter((check) => texts.some((text) => has(check, text)));
}

// --parte k/n: la k-ésima de n partes, para correr la prueba en varios procesos a la vez. Cada
// pasada (una comprobación a un ancho) va a una parte, por turno: juntas, las n partes corren
// todas.
function chosenPart() {
  const [value] = optionValues('--parte', '2/3');
  if (value === undefined) return null;
  const match = /^(\d+)\/(\d+)$/.exec(value);
  const [k, n] = match ? [Number(match[1]), Number(match[2])] : [0, 0];
  if (!(k >= 1 && k <= n)) {
    console.error(`--parte espera k/n, con k de 1 a n, como --parte 2/3, y no «${value}».`);
    process.exit(2);
  }
  return { k, n };
}

// Un texto como palabra de la terminal: tal cual si no tiene nada que ella lea distinto, y si no,
// entre comillas simples.
function shellWord(text) {
  return /^[\w@%+=:,./-]+$/.test(text) ? text : `'${text.replace(/'/g, "'\\''")}'`;
}

// En el CI, la anotación de una pasada en rojo, que GitHub enseña en la portada del run: el ancho
// y el nombre de la comprobación, las primeras líneas de lo que falló y la orden que la repite en
// local, con el sitio que levanta checks.py.
const ANNOTATION_LINES = 12;
function failureAnnotation(name, width, problems) {
  const shown = problems.slice(0, ANNOTATION_LINES);
  if (problems.length > ANNOTATION_LINES) {
    shown.push(`… y ${problems.length - ANNOTATION_LINES} más, en el registro del job.`);
  }
  const repeat = `En local lo repite python3 tools/ci/checks.py --only humo --solo ${shellWord(name)}.`;
  return annotation([...shown, repeat].join('\n'), 'error', { title: `Humo · ${width} px · ${name}` });
}

// Lo que correría, por comprobación y con sus anchos: con --lista no se mide nada.
function list(runs) {
  const widths = new Map();
  runs.forEach(({ check, width }) => widths.set(check, [...(widths.get(check) || []), width]));
  widths.forEach((sizes, check) => console.log(`${check.name} (${sizes.join(', ')} px)`));
  console.log(`\n${widths.size} comprobaciones, ${runs.length} pasadas.`);
}

(async () => {
  checkOptions();
  const checks = chosenChecks();
  const part = chosenPart();
  const runs = checks
    .flatMap((check) => check.widths.map((width) => ({ check, width })))
    .filter((_, i) => !part || i % part.n === part.k - 1);
  if (ARGS.includes('--lista')) {
    list(runs);
    process.exit(0);
  }
  await requireSite(BASE);
  const browser = await chromium.launch({ executablePath: CHROME });
  // Las pasadas en rojo, y las comprobaciones a las que pertenecen, para repetir solo esas.
  let failures = 0;
  const failed = new Set();
  for (const { check, width } of runs) {
    const tab = await openTab(browser, width);
    const problems = [];
    try {
      await check.run(tab, width);
      await tab.page.waitForTimeout(SETTLE_MS);
    } catch (error) {
      problems.push(error.message.split('\n')[0]);
    }
    problems.push(...tab.problems, ...tab.thirdParty.map((url) => `petición a un tercero: ${url}`));
    await tab.context.close();
    console.log(`${problems.length ? '✗' : '✓'} ${width} px · ${check.name}`);
    problems.forEach((problem) => console.log(`    ${problem}`));
    if (problems.length) {
      failures += 1;
      failed.add(check.name);
      if (IN_CI) console.log(failureAnnotation(check.name, width, problems));
    }
  }
  await browser.close();
  console.log(`\n${runs.length - failures} de ${runs.length} comprobaciones en verde.`);
  if (failed.size) {
    const again = process.env.UX_REPEAT || `node tools/ux/browser-smoke.js --base ${shellWord(BASE)}`;
    const only = [...failed].map((name) => `--solo ${shellWord(name)}`).join(' ');
    console.log(`Para repetir solo lo que falló:\n  ${again} ${only}`);
  }
  process.exit(failed.size ? 1 : 0);
})().catch(cannotRun);
