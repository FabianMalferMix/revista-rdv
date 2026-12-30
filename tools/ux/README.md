# tools/ux — capturas y métricas de la interfaz

Nació como instrumento de la auditoría UX/UI de octubre de 2026 y de su backlog, que se
retiraron del árbol y siguen en git (`git show 38fdf03:docs/auditoria-ux-ui.md` y
`git show 38fdf03:docs/backlog-ux-ui.md`). Mide lo que se ve: cuánto del ancho usa el texto,
tamaños reales, imágenes deformadas, objetivos pulsables, scroll horizontal. No forma parte
del despliegue: `tools/` está fuera de la imagen de Docker.

## Preparación (una vez)

```bash
npm ci --prefix tools/ux             # playwright-core, axe-core y ESLint, del lockfile; usa el Chrome del sistema
```

Requiere Node 20.19 o superior (el CI usa el 24) y Chrome en `/usr/bin/google-chrome` (otra ruta: variable
`CHROME`). El sitio debe estar arriba en `http://localhost:8000` (otra base: `--base` o `UX_BASE`).
Los guiones de Node toman esa base, el Chrome y la lista de `pages.txt` de `common.js`, que también
lee la fuente de titulares del sitio (la primera familia de `--display`) en la página cargada: ninguna
herramienta nombra la fuente. `--base` lo aceptan `capture.js`, `browser-smoke.js`, `contraste.js` y
`medir-listas.js`; los demás leen `UX_BASE`.

## Uso

```bash
# 1. Capturar todas las páginas de pages.txt (1440, 390 y, en las marcadas, 1920)
node tools/ux/capture.js tools/ux/out/baseline

# 2. Solo algunas, o solo métricas
node tools/ux/capture.js tools/ux/out/prueba --only home,publicaciones
node tools/ux/capture.js tools/ux/out/prueba --sin-capturas

# 3. Leer las métricas
python3 tools/ux/metrics.py tabla tools/ux/out/baseline
python3 tools/ux/metrics.py comparar tools/ux/out/baseline tools/ux/out/prueba

# 4. Humo: todos los enlaces internos responden
python3 tools/ux/smoke.py
```

Cada página deja `<nombre>-<viewport>-view.png` (primer viewport), `-full.png` (página
entera) y `-metrics.json`. `tools/ux/out/` no se versiona. Lo que hay que conservar entre máquinas
está en `linea-base/` (ver más abajo).

`capture.js` solo mide una página que responde 200. Otra respuesta es un `FALLO` que nombra la ruta
y el código, no deja métricas ni capturas de esa página (borra las de una corrida anterior en el
mismo directorio) y la orden sale con 1; un nombre de `--only` que no está en `pages.txt` la para
con 2. Cada `-metrics.json` guarda con qué se midió, en `provenance`: el commit (y si había cambios
sin confirmar), la versión de Chrome y el sha256 de `backend/datos_de_desarrollo/datos.json`.
`metrics.py` lo muestra encima de la tabla, avisa al comparar si el navegador o los datos no son
los mismos, y no muestra ni compara una fila que no sea de un 200: la nombra con su ruta y su
código, y sale con 1.

## Qué mide

| Columna | Qué es | Referencia |
|---|---|---|
| `razon` | ancho del texto / ancho del viewport | la auditoría midió 0,54 a 1440; las referencias, 0,80 a 0,96 |
| `h1` | tamaño del primer `h1` visible | en un índice debe superar al título de las tarjetas |
| `cpl` | caracteres de la línea más larga del cuerpo de artículo | 45 a 75 (Bringhurst) |
| `img1` | imágenes en el primer viewport | |
| `desv` | imágenes cuya caja no respeta la proporción pedida | debe ser 0 |
| `mono%`, `MAY`, `<12` | elementos en monoespaciada, en mayúsculas, bajo 12 px | |
| `<24` | objetivos pulsables de menos de 24 px | WCAG 2.5.8 |
| `desb` | scroll horizontal (en móvil se prueba además a 320 px) | WCAG 1.4.10 |

Añadir una página: una línea en `pages.txt` (`nombre ruta [ancho]`). La prueba de humo también
la recorre. La ficha que nombra tiene que estar en los datos de desarrollo:
`backend/tests/devtools/test_measured_pages.py` lo comprueba.

## Prueba de humo en navegador

`browser-smoke.js` carga el sitio a 951 px (la ventana del dueño) y a 375 px (un teléfono) con los
guiones ejecutándose de verdad. Comprueba que:

- las páginas de `pages.txt` no desbordan a lo ancho;
- a 951 y a 390 px, y a 600, 1050, 1366 y 1600 px, donde las rejillas tienen otra cuenta de
  columnas, cada imagen pide con su `sizes` el ancho al que se pinta, o al que se dibuja si desborda
  su caja, con un 5 % y 2 px de margen: en `pages.txt`, en la ficha de una editorial y en un
  registro de audio;
- los controles de la cabecera miden 44 px o más;
- «Menú» abre y cierra, también al salir el foco, sin moverlo ni dejar lo enfocado tapado;
- la lupa busca en vivo, no busca con una letra y anuncia una sola vez el recuento, sin leer los
  resultados; a media portada, abrirla, buscar y cerrarla con Escape no desplaza la página;
- un correo que el sitio no acepta vuelve a su campo, con lo escrito, el error al lado, el borde del
  error (más grueso que sin error y del color del mensaje; sin error, el de los campos) y el foco, y
  los campos trampa de los formularios no se ven;
- la cabecera pasa a cápsula al bajar, y la portada se reconoce por su marca: arriba no tiene
  cabecera, y la cápsula le llega sin transición de vista;
- si otra transición de vista empieza mientras la cabecera pasa a la cápsula, como la de irse a
  otra página, la cápsula llega igual y el salto de su transición no queda como error de página;
- arriba de la portada, la cápsula que se abre con el teclado busca con el mismo ancho que al bajar;
- sin cada guion de la portada, sin lo que comparten (`common.js`), sin un nodo que necesita o si
  falla al montarse, la página sigue usable: la cabecera clásica, la tirada en fila, «Las voces»
  con las primeras y el estante con sus enlaces;
- el estante y la tirada responden al teclado (la tirada, también al dedo, y solo anuncia lo que
  no mueve el foco). El gesto cuenta solo con el dedo o el lápiz, si es largo y horizontal, y el
  clic que le sigue no abre lo que quedó debajo;
- a 951 y a 390 px, los pliegos de la tirada no llevan marcas de corte: junto a las dos esquinas de
  la izquierda del de arriba solo se ve el papel de la página, en una captura que sí ve el filete
  de 1 px de su sello;
- a 951 px, un pliego de abajo de la tirada, al señalarlo con el ratón, se asoma `--s2` en
  `--dur-base` hacia el lado por el que sale al pulsarlo (los que siguen, a la derecha; los ya
  vistos, a la izquierda) y vuelve al dejarlo; el de arriba no se mueve. Con el puntero en la
  esquina por la que asoma bajo el de encima, el pulso de la mano no lo hace temblar, y al
  pulsarlo asomado no retrocede antes de salir. Con «reducir movimiento» no se mueve y toma la
  tinta del de arriba, sin su magenta. A 390, el puntero encima no lo mueve ni lo entinta;
- a 951 y a 390 px, con dos pasos seguidos en la tirada (la segunda flecha a los 150 y a los
  400 ms del primer reparto), el pliego que se estaba repartiendo sigue desde donde se ve hasta
  su lugar nuevo: no avanza de golpe, tampoco al pulsar; hasta que termina el reparto, ningún
  pliego pasa por encima de otro donde se tapan a la vista, y el que se estaba repartiendo llega
  a su lugar antes de que suba el que se reparte. Al terminar, ninguno queda con la marca del
  reparto. Mide con el tiempo de la tirada detenido en cada instante, no con los cuadros que
  alcanza a dibujar el navegador;
- en el estante, el libro elegido gira desde el lomo en 900 ms y los demás se deslizan en 800, con
  la curva de la tirada (`--ease-tirada`); elegir otro antes de que termine corta el cambio a
  medias, y la página no se mueve;
- montar otra vez la portada no duplica las escuchas (un gesto o una tecla, un solo efecto), y lo
  que llega con htmx se monta;
- con «reducir movimiento», ningún guion anima nada ni pide transiciones de vista, y la tirada, el
  estante, «Las voces» y la cabecera cambian igual;
- a 951 y a 390 px, al pasar de una página a otra, el primer cuadro de la transición es la
  pantalla de antes del clic, también con la lectura bajada hasta «Seguir leyendo», y ninguna
  pieza viaja salvo la página, la cabecera y el título. Con «siguiente» o «anterior» entre poemas
  y textos, también dentro de un libro, la hoja pasa en ese sentido sin moverse en vertical. Desde
  el índice de poemas, el de un libro y los resultados de la lupa, el título pulsado sale de donde
  estaba y viaja hasta el de la página; con la lupa abierta, la cabecera va con la página. Lo
  demás pasa con un fundido, y con «reducir movimiento», sin transición;
- el reproductor externo solo se carga al pulsar, y entonces pide sonar y le envía al proveedor
  solo el origen del sitio;
- el aviso del reproductor lleva a la sección de la política de cookies que nombra, sin cargar el
  reproductor ni contactar al proveedor; cabe en la placa y su enlace se ve subrayado (3:1 sobre
  el azul), con los guiones y sin ellos (sin ellos, enlaza además al proveedor). El botón de la
  misma placa sí carga el reproductor;
- en los registros sin póster, el título de la carátula se ve entero, o cortado al final de un
  renglón con los puntos suspensivos, sin que lo tapen el mando de la placa ni la marca de la
  miniatura, y su letra no baja de 12 px: a 951, a 390 y a 320 px, con los guiones y sin ellos;
- en las tarjetas, pulsar la fecha, la miniatura o la marca ▶ lleva a la pieza, y los enlaces
  secundarios (la sección, la firma, el evento de un registro) llevan a lo suyo;
- el dossier imprime;
- las palabras de los sellos del cierre de la portada van enteras, cada una en un renglón, y la
  fila cabe en su caja: a 320 y a 390 px, a 900 (donde empiezan a ir en fila), a 951 y a 1440 px;
- «Las voces» van en una fila; el relevo no cambia el árbol de accesibilidad de la lista, trae a
  la que más esperaba al lugar de la que se va, y el tabulador recorre la fila en el orden en que
  se ve;
- lo que lleva `hidden` no se ve, con los guiones y sin ellos;
- a 951 y a 390 px, en las fichas de una obra, una editorial, un autor y quien colabora, entre el
  filete de la cabecera y el título de la primera sección queda el aire que hay en la ficha de una
  integrante entre su cabecera y su primera sección;
- a 951 y a 390 px, en la ficha de una persona, abrir y cerrar las partes de un libro, o el botón de
  uno sin partes, no mueve la cubierta ni la línea que se pulsa, y abrir una parte no cierra otra;
- a 951 y a 390 px, antes del título de cada sección del dossier, también «Contacto», y en la
  agenda sin fechas antes de «Lo más reciente», queda el mismo aire;
- con el foco, cada botón y cada pieza con caja propia (el salto al contenido, las etiquetas, los
  campos, el campo de la lupa, los lomos del estante, las miniaturas de la tirada, el botón del
  reproductor) conserva sus esquinas, y el anillo de foco se ve;
- en el panel, el editor del primer texto de la lista abre habilitado, muestra su cuerpo y deja
  escribir, y enviaría desde la raíz (`/media/…`) la dirección de una imagen o de un enlace del
  sitio, también la relativa de un cuerpo viejo. No guarda nada;
- en el panel, el cuadro del enlace pide solo lo que el enlace guarda (la dirección, el texto y lo
  que sale al pasar el ratón), y no sugiere los títulos del texto, que se publican sin el `id` al que
  apuntaría el enlace;
- en el panel, a la dirección de un enlace escrita sin «https://» (`ejemplo.cl/poema`), el editor se
  lo pone sin preguntar. Las del sitio (`/textos/`) y las que ya dicen cómo se abren (`mailto:…`)
  quedan como estaban;
- en el panel, una foto que se suelta o se pega en un texto no entra, y el editor avisa de que se
  suben en Recursos. El texto que venía con ella sí entra, y una imagen copiada de una página,
  también, sin aviso;
- en el panel, el corrector del navegador revisa lo que se escribe en el editor si el español está
  entre los idiomas del navegador, aunque no sea el primero, y sin él queda apagado. El botón derecho
  sobre el texto abre el menú del navegador, donde están sus sugerencias, y sobre un enlace, el del
  editor;
- en el panel, el editor habla castellano. Recorre sus botones, su pie, el cuadro del enlace y lo que
  pregunta si la dirección es un correo, el menú del botón derecho y los avisos al soltar un archivo
  y al pegar una foto: cada texto que se ve o lee un lector de pantalla está en
  `backend/static/admin/richtext_es.js`, y ahí no sobra ninguno. Falla si una versión nueva de
  TinyMCE añade, cambia o deja de usar uno;
- en el panel, cada lista cabe en su caja, sin desplazar la tabla a lo ancho: a 951 px, con el menú
  cerrado de inicio y el filtro arriba, y a 1440, con el menú abierto de inicio y el filtro al lado.
  Parte en dos líneas los títulos de sus columnas y sus fechas solo si sin partirlos no cabe, y
  vuelve a medirlo cuando se estrecha la ventana y cuando alguien abre el menú. Que a 951 empiece
  cerrado no queda guardado: a 1440, el menú vuelve a empezar abierto. Y quien lo abre con la
  flecha doble a 951 lo encuentra abierto en la lista siguiente.

Cada comprobación falla también ante un error de página o de consola, ante un recurso propio que
no carga y ante una petición a un tercero que nadie pidió. Hay una excepción: el aviso de Chrome
cuando el guion de Django que cierra las ventanas emergentes del panel (`RelatedObjectLookups.js`)
registra `unload`, que Chrome ya no deja registrar. Se tolera ese aviso exacto, y solo si sale de
ese guion. La corre el job `navegador` del CI, sobre el stack de desarrollo poblado con
`datos_de_desarrollo cargar`, el mismo comando que en local.

Al panel entra con la cuenta que dicen `DJANGO_SUPERUSER_USERNAME` y `DJANGO_SUPERUSER_PASSWORD`,
las variables con que `createsuperuser --noinput` crea una. El CI la crea así, con una clave
aleatoria, y crea también un suscriptor confirmado: los datos de desarrollo no traen ninguno, y sin
filas, la lista de suscriptores, la más ancha del panel, no tendría tabla que medir. Sin esas
variables, las comprobaciones del panel fallan.

```bash
node tools/ux/browser-smoke.js                              # contra http://localhost:8000
node tools/ux/browser-smoke.js --base http://127.0.0.1:8096 # otra base
node tools/ux/browser-smoke.js --lista                      # los nombres, con sus anchos
node tools/ux/browser-smoke.js --solo "tirada"              # solo las que tienen ese texto
node tools/ux/browser-smoke.js --solo "tirada" --solo "sellos"  # las de los dos
node tools/ux/browser-smoke.js --parte 2/3                  # una de tres partes
```

`--solo` elige por el nombre, sin distinguir mayúsculas ni tildes, y no por el número, que cambia
cada vez que se suma una comprobación. Un texto que no está en ningún nombre sale con 2 y nombra
las más parecidas. `--parte k/n` reparte las pasadas (una comprobación a un ancho) por turno entre
n partes: corridas a la vez en n terminales, juntas son la prueba entera. Si algo falla, el final
da la orden que repite solo lo que falló.

`python3 tools/ci/checks.py --browser` hace lo mismo que el job: levanta su propio sitio, con los
datos de desarrollo, la cuenta y el suscriptor, y corre esta prueba, en tres partes a la vez, y la
de contraste («Comandos habituales», en CONTRIBUTING.md). Su cuenta lleva una clave al azar, así
que la orden de repetir que da es la suya: `python3 tools/ci/checks.py --only humo --solo "…"`,
que vuelve a levantar el sitio y corre solo eso.

Sale con 1 si falla alguna, y con 2 si no pudo medir. Si una falla después de un cambio de diseño,
antes de ajustarla hay que preguntarse qué vigilaba.

## Las listas del panel

`medir-listas.js` mide, en cada lista que enseña el índice del panel, si su tabla cabe en su caja:
lo que pide la tabla, lo que mide la caja donde Django la desplaza a lo ancho y las columnas que
quedan fuera, que solo se ven desplazándola. Dice también dónde está el filtro, si el menú está
abierto y si la página desborda. Mide a 951 px, o a los anchos que se pidan, cada uno con el menú
como empieza en un navegador en que no se eligió nada, y con `--capturas`, guarda la página entera
de cada lista que no cabe. Entra con la cuenta de la prueba de humo y mide lo que ve esa cuenta:
otra puede ver otras listas y otras columnas. Sale con 1 si alguna lista no cabe o la página
desborda.

```bash
node tools/ux/medir-listas.js --base http://127.0.0.1:8000 --anchos 951,1280,1440 --capturas tools/ux/out/listas
```

## La letra del runner del CI

El runner del CI no tiene la Noto Sans de la máquina de desarrollo, y pinta el panel en DejaVu
Sans, que es más ancha. Lo que depende del ancho del texto puede caber en local y no caber en el CI:
a una lista del panel le faltaron 3 px. Para medir como el CI, el guion cambia la letra de la hoja
del panel antes de que llegue a la página, con `page.route`. La máquina necesita la DejaVu Sans
instalada (`fc-list | grep DejaVu`).

```js
await page.route('**/admin/css/base*.css', async (route) => {
  const response = await route.fetch();
  const css = await response.text();
  const letra = ':root { --font-family-primary: "DejaVu Sans", sans-serif; }';
  await route.fulfill({ response, body: `${css}\n${letra}\n` });
});
```

## Contraste en el navegador (axe)

`contraste.js` pasa axe-core, solo con su regla de contraste de color (WCAG 1.4.3, AA), por cada
página de `pages.txt` a 951 y a 375 px, con «reducir movimiento». La prueba de paleta
(`backend/tests/static/test_contraste_paleta.py`) calcula los pares desde el CSS; esto mide lo
que queda pintado, con los fondos heredados y el tamaño real de cada letra. Sale con 1 si
encuentra algún texto bajo el mínimo, si una página no responde 200 o si no le da nada que medir;
lo que axe deja «por revisar» (texto sobre imágenes o degradados) no cuenta. Lo corre el job
`navegador` del CI.

```bash
node tools/ux/contraste.js --base http://127.0.0.1:8000
```

## ESLint de los guiones

`eslint.config.mjs` fija dos dialectos, y el CI corre los dos.

- El de `backend/static/js/` y `backend/static/admin/`: ES2020, en guiones
  clásicos sin módulos. Además de las reglas recomendadas, exige lo que ES2020 ya tiene: `let` y
  `const` (y `const` si no se reasigna), flechas en las llamadas de vuelta, plantillas en vez de
  concatenar, la forma corta de los objetos, `...` y `**`. Ningún guion deja nombres en el ámbito
  global, que comparten todos: lo común va en `window.common`, de `common.js`.
- El de las herramientas de esta carpeta, que corre Node: CommonJS, con las reglas recomendadas y
  los globales de Node y del navegador (las funciones que pasan a `page.evaluate` corren en la
  página). Lo que escriben en `out/` no se revisa.

Desde la raíz del repositorio, que es desde donde se leen las rutas de la configuración:

```bash
tools/ux/node_modules/.bin/eslint -c tools/ux/eslint.config.mjs backend/static/js backend/static/admin
tools/ux/node_modules/.bin/eslint -c tools/ux/eslint.config.mjs tools/ux
```

En el CI, las dos pasadas escriben con `eslint-github.js` (`-f ./tools/ux/eslint-github.js`), un
formateador propio. Pone cada problema en una línea, con su archivo, su línea, su columna y su
regla, y deja una anotación de GitHub que se ve junto al código del PR. En local, sin `-f`, ESLint
escribe con su formato de siempre.

## Lo demás que hay en esta carpeta

Ayudantes que nacieron como guiones sueltos durante el rediseño (su plan sigue en git:
`git show 38fdf03:docs/plan-ejecucion-ux.md`); están aquí para poder rehacer ese trabajo desde
cualquier máquina.

| Archivo | Para qué | Uso |
|---|---|---|
| `preparar-entorno.sh` | Reconstruye el entorno de diseño en una máquina nueva: levanta el stack, lo puebla con `datos_de_desarrollo cargar` (el único camino; ver el README), instala estas herramientas y pasa la prueba de humo. Se puede repetir: en una base de desarrollo ya poblada, `cargar` no hace nada. | `bash tools/ux/preparar-entorno.sh` |
| `ver.js` | Capturas sueltas a cualquier ancho y de cualquier ruta, con aviso de scroll horizontal. | `node tools/ux/ver.js tools/ux/out/prueba 768 900 poemas=/poemas/` |
| `hoja.js` | Hoja de contactos: varias capturas en una sola imagen. | `node tools/ux/hoja.js tools/ux/out/prueba tools/ux/out/prueba/hoja.png -d1440-full.png 620 3 home poemas` |
| `superficies.js` | Bandas de tinta, planos de amarillo por pantalla, cajas blancas con borde y textos bajo AA contra el fondo que tienen debajo, página a página. Sale con 1 si una página no cumple. | `node tools/ux/superficies.js 951 900` (todas) o `… 390 800 home dossier` |
| `variantes.js` | Alternativas de una pieza sobre la página real: CSS (y JS) inyectado en el navegador de captura, una imagen por variante, recortada a la pieza. Para que el dueño elija viendo. | `node tools/ux/variantes.js tools/ux/out/cifras 951 900 / .hero hoy=- marcador=marcador.css` |
| `iconos.js` | El icono de la pestaña (32 px y `.ico`), el del teléfono (180 px) y la tarjeta para compartir (1200 × 630), dibujados con la fuente de titulares del sitio (la de `--display`); se detiene si no carga. Necesita el sitio arriba y Pillow en python3. | `node tools/ux/iconos.js` |
| `mutar.sh` | Comprueba que una prueba nueva pasa y que **falla** cuando se rompe lo que vigila. Trabaja en un worktree temporal con los cambios sin confirmar (no toca el árbol de trabajo) y recrea su propia base de pruebas, así que también vale para mutar una migración. Necesita la imagen `resenas-app:dev` y la base del stack arriba; no usa el contenedor `web`. Sale con 0 si detecta, 1 si no y 2 si no llegó a correr o ya fallaba sin mutar. | `bash tools/ux/mutar.sh static/css/componentes.css '<actual>' '<roto>' 'tests/…::test_…'` |
| `fusionar.sh` | Fusiona un PR solo si su CI está verde, con el asunto del proyecto. | `bash tools/ux/fusionar.sh 105 <rama> "<efecto visible>"` |

Cada uno explica sus argumentos en su cabecera. Los de Node usan el mismo Chrome (variable `CHROME`)
y la misma base (`UX_BASE`), de `common.js`.

## Línea base versionada

`linea-base/` guarda las métricas del sitio **antes** del backlog (49 archivos, capturados el
2026-10-08 sobre `main` en `e6873fe`) y ocho capturas del primer viewport: portada, índice de
poemas, un poema y una ficha de integrante, a 1440 y a 390. `out/` no se versiona y esas
capturas no se pueden regenerar: el código que las produjo ya cambió.

```bash
python3 tools/ux/metrics.py tabla tools/ux/linea-base
python3 tools/ux/metrics.py comparar tools/ux/linea-base tools/ux/out/<rama>
```

El ticket 6.2 del backlog (métricas finales) compara contra esta carpeta. Al comparar, ten en
cuenta que la base de datos de entonces no tenía fechas de agenda por venir: en un entorno recién
sembrado la portada y `/agenda/` miden distinto por los datos, no por el diseño.

## Medida final versionada

`final/` guarda lo mismo **después** del backlog: las métricas de las 21 páginas (capturadas el
2026-10-14, al cerrar el paso 25) y las ocho capturas equivalentes en `final/capturas/`. La tabla
de §10 de la auditoría, criterio a criterio, sigue en git:
`git show 38fdf03:docs/auditoria-ux-ui-verificacion.md`.
Para ver si algo empeora desde entonces:

```bash
node tools/ux/capture.js tools/ux/out/<rama>
python3 tools/ux/metrics.py comparar tools/ux/final tools/ux/out/<rama>
```
