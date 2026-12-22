#!/usr/bin/env node
// Contraste en el navegador: axe-core, solo con su regla de contraste de color (WCAG 1.4.3, AA),
// sobre cada página de pages.txt a 951 px (la ventana del dueño) y a 375 px (un teléfono). La
// prueba de paleta (backend/tests/static/test_contraste_paleta.py) calcula los pares desde el CSS;
// esto mide lo que de verdad queda pintado, con los fondos heredados, los tamaños y los pesos de
// letra. La corre el job `navegador` del CI, después de la prueba de humo.
//
//   node tools/ux/contraste.js [--base URL]
//
// Sale con 1 si axe encuentra algún texto bajo el mínimo, o si una página no responde 200 o no
// le da nada que medir. Lo que axe deja «por revisar» (texto sobre una imagen o un degradado,
// letras sueltas) no cuenta como fallo. Se mide con «reducir movimiento», para que ninguna
// animación deje un texto a medio pintar. Sale con 2 si no pudo medir: el sitio no contesta o no
// hay Chrome. En el CI, cada problema deja además una anotación de GitHub, con su ancho y su página.
const { chromium } = require('playwright-core');
const fs = require('fs');
const { CHROME, IN_CI, annotation, cannotRun, readPages, requireSite, siteBase } = require('./common');

const BASE = siteBase(process.argv.slice(2));
// El guion de axe se evalúa por el protocolo del navegador: la CSP del sitio no admite scripts en
// línea, y así la página se mide con su CSP puesta.
const AXE = fs.readFileSync(require.resolve('axe-core/axe.min.js'), 'utf8');

const WINDOWS = {
  951: { viewport: { width: 951, height: 900 } },
  375: { viewport: { width: 375, height: 812 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 },
};

const PAGES = readPages().map((page) => page.route);

// Cómo se arregla cada clase de problema, para la anotación del CI.
const FIXES = {
  status: 'El registro del sitio, más arriba en el job, dice por qué.',
  empty: 'La página quedó vacía o sin cargar: ábrela en el navegador a ese ancho.',
  contrast:
    'Ese texto queda bajo el mínimo de WCAG AA: cámbiale el color o el fondo por un par de la ' +
    'paleta que llegue (backend/tests/static/test_contraste_paleta.py los calcula).',
};

(async () => {
  await requireSite(BASE);
  const browser = await chromium.launch({ executablePath: CHROME });
  const failures = [];
  let measured = 0;
  for (const [width, device] of Object.entries(WINDOWS)) {
    const context = await browser.newContext({ ...device, reducedMotion: 'reduce' });
    const page = await context.newPage();
    for (const route of PAGES) {
      const response = await page.goto(BASE + route, { waitUntil: 'load' });
      if (!response || response.status() !== 200) {
        failures.push({
          width,
          route,
          kind: 'status',
          text: `respondió ${response ? response.status() : 'nada'}`,
        });
        continue;
      }
      await page.evaluate(() => document.fonts.ready);
      await page.evaluate(AXE);
      const result = await page.evaluate(() =>
        window.axe.run(document, { runOnly: { type: 'rule', values: ['color-contrast'] } })
      );
      const passed = result.passes.reduce((sum, rule) => sum + rule.nodes.length, 0);
      if (!passed) {
        failures.push({ width, route, kind: 'empty', text: 'axe no encontró ningún texto que medir' });
      }
      measured += passed;
      for (const node of result.violations.flatMap((rule) => rule.nodes)) {
        const data = node.any[0]?.data || {};
        failures.push({
          width,
          route,
          kind: 'contrast',
          text:
            `${node.target.join(' ')} — ${data.fgColor} sobre ${data.bgColor} da ` +
            `${data.contrastRatio}:1 y pide ${data.expectedContrastRatio} (${data.fontSize}, ${data.fontWeight})`,
        });
      }
    }
    await context.close();
  }
  await browser.close();
  for (const { width, route, kind, text } of failures) {
    console.log(`✗ ${width} px ${route}: ${text}`);
    if (IN_CI) {
      const repeat = 'En local lo repite python3 tools/ci/checks.py --only contraste.';
      console.log(
        annotation(`${text}\n${FIXES[kind]}\n${repeat}`, 'error', {
          title: `Contraste · ${width} px · ${route}`,
        })
      );
    }
  }
  const pages = PAGES.length * Object.keys(WINDOWS).length;
  console.log(`\n${pages} páginas medidas, ${measured} textos con contraste suficiente, ${failures.length} problemas.`);
  process.exit(failures.length ? 1 : 0);
})().catch(cannotRun);
