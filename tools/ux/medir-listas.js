#!/usr/bin/env node
// Si las listas del panel caben en su caja: en cada lista que enseña el índice del panel, lo que
// pide su tabla, lo que mide la caja donde Django la desplaza a lo ancho y las columnas que quedan
// fuera, que solo se ven desplazándola. También dónde está el filtro, si el menú está abierto y si
// la página desborda la ventana. A 951 px (la ventana del dueño) o a los anchos que se pidan, cada
// uno en una pestaña nueva, donde el menú empieza como en un navegador en que no se eligió nada.
// Con --capturas, la página entera de cada lista que no cabe.
//
//   node tools/ux/medir-listas.js [--base URL] [--anchos 951,1280] [--capturas CARPETA]
//
// Entra al panel con la cuenta que dicen DJANGO_SUPERUSER_USERNAME y DJANGO_SUPERUSER_PASSWORD,
// como la prueba de humo, y mide lo que ve esa cuenta: otra puede ver otras listas y otras
// columnas. Una lista sin filas no tiene tabla que medir. Sale con 1 si alguna lista no cabe o la
// página desborda.
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright-core');
const { CHROME, enterPanel, measureList, panelLists, siteBase } = require('./common');

const args = process.argv.slice(2);
const BASE = siteBase(args);

// El valor de una opción, o null si no se pasó.
function option(name) {
  const i = args.indexOf(name);
  if (i < 0) return null;
  const value = args[i + 1];
  if (!value || value.startsWith('--')) {
    console.error(`${name} necesita un valor`);
    process.exit(2);
  }
  return value;
}

const WIDTHS = (option('--anchos') || '951').split(',').map(Number);
if (WIDTHS.some((width) => !Number.isInteger(width) || width < 320)) {
  console.error('--anchos son anchos de ventana en px, de 320 en adelante y separados por comas: --anchos 951,1280');
  process.exit(2);
}
const SHOTS = option('--capturas');
if (SHOTS) fs.mkdirSync(SHOTS, { recursive: true });

// Una línea por lista: ✓ si cabe, ✗ si no, · si no tiene filas.
function describe(route, list) {
  const state = [
    list.menuOpen ? 'menú abierto' : 'menú cerrado',
    ...(list.filter ? [`filtro ${list.filter}`] : []),
    ...(list.split ? ['parte títulos o fechas'] : []),
    ...(list.overflow ? [`la página desborda ${list.overflow} px`] : []),
  ].join(', ');
  if (!list.table) return `${list.overflow ? '✗' : '·'} ${route}: sin filas (${state})`;
  const fits = list.needed <= list.box;
  const out = fits ? '' : `; quedan fuera: ${list.cut.join(', ')}`;
  return `${fits && !list.overflow ? '✓' : '✗'} ${route}: ${list.needed} px en ${list.box}${out} (${state})`;
}

(async () => {
  const browser = await chromium.launch({ executablePath: CHROME });
  let failures = 0;
  for (const width of WIDTHS) {
    const context = await browser.newContext({ viewport: { width, height: 900 } });
    const page = await context.newPage();
    await enterPanel(page, BASE, '/admin/');
    const lists = await panelLists(page, BASE);
    let wrong = 0;
    console.log(`${width} px`);
    for (const route of lists) {
      const response = await page.goto(BASE + route, { waitUntil: 'load' });
      if (!response || response.status() !== 200) {
        console.log(`  ✗ ${route}: respondió ${response ? response.status() : 'nada'}`);
        wrong += 1;
        continue;
      }
      const list = await page.evaluate(measureList);
      console.log(`  ${describe(route, list)}`);
      if (list.overflow || (list.table && list.needed > list.box)) {
        wrong += 1;
        if (SHOTS) {
          const name = `${route.split('/').slice(2, 4).join('-')}-${width}.png`;
          await page.screenshot({ path: path.join(SHOTS, name), fullPage: true });
        }
      }
    }
    console.log(`${width} px: ${wrong ? `${wrong} de ${lists.length} listas no caben` : `caben las ${lists.length} listas`}\n`);
    failures += wrong;
    await context.close();
  }
  await browser.close();
  process.exit(failures ? 1 : 0);
})().catch((error) => {
  console.error(error.message);
  process.exit(2);
});
