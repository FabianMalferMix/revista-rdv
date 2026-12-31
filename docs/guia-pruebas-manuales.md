# Guía de pruebas manuales

> **¿Retomas esto en otra máquina o tras una pausa larga?** Lee primero
> [retomar-barrido.md](retomar-barrido.md): dice en qué punto va el barrido, qué no
> viaja con el repositorio (volúmenes, `.env`, credenciales, la vista previa de
> producción) y cómo está decidido abordar §10.

Recorrido paso a paso de **todo lo que se puede ejercitar a mano** en «Reseñas». Cada
bloque dice qué probar, cómo hacerlo y **qué debe ocurrir**. Marca la casilla cuando el
resultado coincida; si no coincide, eso es un hallazgo.

El mapa de funcionalidades del que sale esta guía se levantó recorriendo los `urls.py`,
los `admin.py`, los comandos de gestión, las tareas de Celery, la infraestructura y el CI.

---

## 0. Preparación

### Los dos entornos

|           | Desarrollo                        | Vista previa de producción                   |
| --------- | --------------------------------- | -------------------------------------------- |
| URL       | <http://127.0.0.1:8000>           | <http://127.0.0.1:8090>                      |
| Servidor  | `runserver`, `DEBUG=1`            | gunicorn `gthread` tras **Caddy**, `DEBUG=0` |
| Estáticos | WhiteNoise (dentro de Django)     | **Caddy**, con caché inmutable               |
| Correo    | **a la consola** (log del worker) | SMTP real → fallará (no hay servidor)        |
| Datos     | tu base de siempre                | base propia y desechable                     |

**Regla práctica:** usa **desarrollo** para probar funcionalidad (sobre todo el boletín,
porque ahí puedes leer el correo) y **producción** para probar los controles de seguridad
(cabeceras, Caddy, CSP).

```bash
# Desarrollo
docker compose up -d
docker compose logs -f web worker      # deja esto abierto en otra terminal

# Vista previa de producción (crea su propio .env de prueba; NO toca el tuyo)
#   ver §11 para recrearla desde cero
```

### Credenciales

**Desarrollo** — `admin` (tu contraseña de siempre) · `editora` / `demo12345` ·
`autor1` / `demo12345`. Existen solo en tu base de desarrollo, que escucha solo en el propio
equipo.

**Vista previa de producción** — las cuentas que crees al recrearla (§11). Como en producción,
sus contraseñas no se apuntan en el repositorio, que es público.

**Las cuentas no viajan con los datos de desarrollo.** En una base nueva, el superusuario se hace
con `createsuperuser` y las de los roles desde el panel (Usuarios: `is_staff` y el grupo `editor`
o `autor`), con la contraseña que elijas. La de `admin` no está en ninguna parte del repositorio
y no se puede recuperar. Si se olvida:

```bash
docker compose exec web python manage.py changepassword admin
```

### Volver a empezar

Una base de desarrollo nueva se puebla con un solo comando, que carga la copia del repositorio
(README, «Los datos de desarrollo»). Borrar la base pierde lo que no se haya exportado antes con
`datos_de_desarrollo exportar`, y las cuentas:

```bash
docker compose down -v   # borra la base y los medios de desarrollo
docker compose up -d
docker compose exec web python manage.py datos_de_desarrollo cargar
docker compose exec web python manage.py createsuperuser
```

---

## 1. Sitio público — 40 rutas

Todas en español. Ábrelas en **desarrollo**; deben responder 200 y mostrar contenido real,
no una plantilla vacía.

### 1.1 Portada y archivo

- [x] **`/`** — Portada. De arriba abajo: una obra a sangre con el logo «Repitentes del Verso»
      en tinta al pie, de lado a lado (en el teléfono, en dos líneas); debajo asoma la hoja: a
      951 px se lee la cejilla «Colectivo de poesía · Chile · …», y en el teléfono, también
      casi toda la primera línea del manifiesto. Al bajar, la obra se queda quieta y la hoja
      sube encima; con «reducir movimiento» activado en el sistema, la obra sube con la
      página. En la hoja, «Conócenos →», «Ver el dossier», «Escríbenos» y, si hay
      convocatoria, el sello «Convocatoria abierta». Desde 900 px la hoja es una lámina (D33):
      el manifiesto grande, en azul con grano, a la izquierda, y a la derecha un círculo de
      puntos magenta con el sello encima. El manifiesto termina en su primera pausa («…donde
      no suelen llegar.»), no a media frase. Después, la obra, como una revista: los poemas en
      cuartillas y los textos en una plana (ver «La obra, como una revista» y «La obra,
      primero»); la tirada de registros («Registros»); la próxima actividad, si hay una; las
      integrantes («Las voces»), cinco a la vez y en relevo; las publicaciones en un estante; y
      un cierre «Para programadores y jurados» con la última actividad y «Actualizado el …».
      **Sin cifras ni listas de prensa o de aliados**: los quitó el dueño del sitio y están en
      el dossier; el cierre solo lleva sus puertas, los sellos de «Prensa y gestión». (Cambió
      con el rediseño UX, pasos 19 y 20, con la portada como obra, D18, con la obra como una
      revista, D49, y con la obra primero, D50.)
- [x] **La tirada de registros**, en la portada. Bajo la obra, «Registros», que lleva a todos
      los registros como los demás títulos de sección (ver «Los títulos de sección de la
      portada»). Cada registro con la casilla «Destacado» marcada en el panel es un pliego,
      en el orden de su «Posición» (hasta cinco), y forman una pila: el de arriba con el
      título grande; los demás debajo, corridos a la derecha y girados; los ya vistos asoman
      a la izquierda. No hay flechas: la hoja de contactos lleva a cada uno por su título (el
      elegido sale por su lado y vuelve encima). En pantallas de 1100 px o más va a la derecha
      de la pila, como un índice con miniatura y título; más angostas, debajo. En el
      teléfono, deslizar el dedo a la izquierda trae el siguiente y a la derecha el anterior;
      deslizarlo hacia arriba sigue bajando la página. Con «reducir movimiento» el cambio es
      de golpe. Pulsar el título abre la ficha, donde
      se reproduce: en la portada no hay reproductor. Nada avanza solo. Con un solo registro
      no hay hoja de contactos; sin ninguno marcado sale el que está elegido en
      «Perfil del sitio» → «Registro destacado (respaldo)». El sello de cada pliego dice el tipo y,
      si se cargó «Duración (minutos)», los minutos: «Video · 42 min».
- [x] **La obra de la portada, desde el panel.** En «Perfil del sitio», elige una imagen en
      «Imagen de portada» y guarda: la portada la muestra en lugar de la lámina de círculos.
      Una imagen en «Imagen de portada para el teléfono» se ve solo en un teléfono. Vacía
      los dos campos y guarda: vuelve la lámina.
- [ ] **Los títulos de sección de la portada** (D45 y D46), a 951 px y en el teléfono.
      «Registros», «Poemas», «Textos», «Las voces» y «Publicaciones» llevan a su página (los
      registros, los poemas, los textos, las integrantes y el catálogo). El enlace del final de
      cada sección sigue ahí, salvo en la tirada, que no lo tiene: junto a «Registros» ya no va
      «Todos los registros →». «Para programadores y jurados» no es enlace. En reposo, todos en
      tinta, sin subrayado y con su filete corto, también «Registros», que antes no lo llevaba.
      Al pasar el puntero, el filete (magenta en la obra, azul en «Las voces») se alarga con
      suavidad hasta el ancho del título y vuelve al retirarlo, y el título no cambia de
      color. Con el tabulador, el anillo de foco y el filete largo. Con «reducir movimiento»
      activado, el filete cambia de largo de golpe. En el teléfono no reacciona: tocar el
      título lleva a su página.
- [ ] **El pliego de abajo se asoma** (D48), en la tirada de la portada, a 951 px y con el
      ratón. Pasa el puntero sobre el pliego que asoma a la derecha del de arriba: se corre un
      poco hacia la derecha, con suavidad, y vuelve al retirar el puntero. Sobre el de arriba no
      pasa nada. Deja el puntero en la esquina de abajo a la izquierda de un pliego de abajo,
      donde asoma bajo el de encima, y muévelo apenas: el pliego no tiembla. Pulsa uno mientras
      está corrido: sale por la derecha y vuelve encima, sin un salto hacia atrás al empezar.
      Con el segundo arriba, el primero asoma a la izquierda: al señalarlo se corre hacia la
      izquierda. Con «reducir movimiento» activado, el pliego señalado no se mueve: su título y
      sus sellos pasan a la tinta del de arriba y su imagen se ve llena, sin la trama de puntos,
      pero sin la sombra magenta del título, que sigue siendo solo del de arriba. En el teléfono
      no pasa nada al tocarlo, salvo lo de siempre: tocar un pliego de abajo lo trae arriba.
- [ ] **La obra, como una revista** (D49), en la portada, a 951 px y en el teléfono. Bajo
      «Poemas», tres cuartillas: cada una, una hoja blanca con sombra y los primeros versos del
      poema (hasta cinco, con sus estrofas y su sangría), y debajo el título, quién firma y la
      fecha, con «♫ con registro» delante si el poema tiene un registro publicado. Un poema en
      prosa se corta con puntos suspensivos. A 951 px van de a tres y sus títulos empiezan a la
      misma altura aunque las hojas lleven distinto número de versos; en el teléfono, una bajo
      otra. Bajo «Textos», la plana: la abre, a lo ancho, el último texto que tiene imagen; a
      951 px, con la imagen a la izquierda y el texto al lado. Después, los demás de a dos (en
      el teléfono, uno bajo otro). La imagen va a una tinta y toma sus colores al pasar el
      puntero. Un texto sin imagen lleva arriba la tapa del libro que reseña o, sin ella, una
      frase del propio texto, en azul y entre comillas, en un recuadro blanco: entera, sin
      cortarse por abajo ni por los lados. Al pasar el puntero por una cuartilla o una tarjeta,
      la sombra de su hoja, de su tapa o de su recuadro se vuelve magenta; con el teclado (Tab),
      la de la que tiene el foco. En el teléfono, tocarla no la tiñe: abre su página. Pulsar
      cualquier parte de una tarjeta o de una cuartilla abre su página, salvo la sección y los
      nombres, que llevan a lo suyo. Al final de cada una, «Todos los poemas →» y «Todos los
      textos →».
- [ ] **La obra, primero** (D50), en la portada, a 951 px y en el teléfono. Bajo la hoja (la
      de «Conócenos →»), lo primero es «La obra», con «Poemas» y «Textos»; después,
      «Registros», la próxima actividad si hay una, «Las voces», «Publicaciones» y «Para
      programadores y jurados». Sobre «Registros» queda el mismo aire que sobre los demás
      títulos, sin pegarse a la obra. Al bajar desde arriba, la hoja sigue subiendo sobre la
      imagen de la portada, que se queda quieta, como antes; con «reducir movimiento», la
      imagen sube con la página.
- [x] **`/textos/`** — Archivo de textos, con paginación. Prueba `?page=2`: la cuenta dice
      «13–24 de …», o solo la posición («13 de 13 textos») si la página tiene una sola pieza.
      `?page=999`, `?page=0`, `?page=01` y `?page=x` dan la página **404**, no un 500.
- [ ] **`/poemas/`** — Índice de poemas, en las cuartillas de la portada (D53): cada una con los
      primeros versos del poema, y se pulsa entera; el nombre de quien firma es su propio enlace.
      De a tres a 951 px, de a dos a 720 y una bajo otra en el teléfono. Con más de doce poemas,
      `?page=2` sigue la cuenta.
- [ ] **Los textos en tarjetas** (D53), en `/textos/`, a 951 px, a 1100 o más y en el teléfono.
      Bajo el título, las tarjetas de la portada: cada texto con su imagen a una tinta o, sin
      ella, la tapa del libro que reseña o una frase suya en azul; debajo la sección, el título,
      la bajada, quién firma, los minutos y la fecha. De a dos a 951 px, de a tres desde 1100 y
      una bajo otra en el teléfono, con el mismo aire entre una fila y la siguiente. La primera
      fila no se pega a la línea bajo el título: deja aire, igual que en `/poemas/`. La página
      es más larga que antes (a 951 px, unos 4550 px la primera): se baja más, pero cada texto
      se ve. Pulsar cualquier parte de una tarjeta abre el texto, salvo la sección y los nombres.
      Las demás listas de textos (una sección como `/seccion/resenas/`, una etiqueta, una
      colección, la página de una persona o de una obra) siguen en filas.

### 1.2 Fichas de contenido

- [x] **`/texto/<slug>/`** — Entra desde la portada. Debe mostrar cuerpo, autoría,
      tiempo de lectura y datos estructurados JSON-LD. Desde 840 px de ancho, título, firma,
      fecha y obra reseñada van en una columna a la izquierda y el texto a la derecha.
- [x] **`/poema/<slug>/`** — Ojo a la tipografía: cada verso conserva su sangría, y entre
      estrofas queda una línea en blanco. Un verso que no cabe sigue en la línea de abajo
      con sangría. Al final, salidas como «Todos los poemas» y «Poema siguiente».
- [x] **De una lectura a otra** (D44), en Chrome, a 951 px y en el teléfono. Firefox no hace
      transiciones de una página a otra: ahí la página cambia de golpe, como antes. En un poema,
      baja hasta que asome «Seguir leyendo», sin llegar al fondo, y pulsa el título junto a
      «Poema siguiente»: la página no se desplaza antes de cambiar. La nueva entra desde la
      derecha y cubre a la vieja, que retrocede un poco y se oscurece, y nada sube ni baja. Con
      «Poema anterior», al revés: la de encima se retira hacia la derecha y descubre la anterior.
      Igual entre textos y dentro de un libro, y con «atrás» y «adelante» del navegador.
      Desde `/poemas/`, la portada, la ficha de una persona, el índice de un libro o los
      resultados de la lupa, el título que se pulsa sube y crece hasta ser el de la página, y lo
      demás se funde. Cualquier otro enlace, como «Todos los poemas», funde la página nueva sobre
      la vieja, y la cápsula pasa a cabecera completa sin desaparecer. Con «reducir movimiento»
      activado, la página cambia de golpe, sin transición.
- [x] **`/seccion/<slug>/`** — p. ej. `/seccion/resenas/`.
- [x] **`/etiqueta/<slug>/`**
- [x] **`/colaborador/<slug>/`** — Perfil con su obra. **Ojo:** si esa persona es
      integrante del colectivo, responde **302** y redirige a `/integrante/<slug>/`. Es
      deliberado —una URL canónica por persona—, no un fallo. Solo se queda en
      `/colaborador/` quien colabora sin ser integrante.
- [x] **`/colecciones/`** y **`/coleccion/<slug>/`** — Colección mixta (artículos y poemas).
- [x] **`/pagina/privacidad/`**, **`/pagina/cookies/`**, **`/pagina/terminos/`** — Las tres
      páginas legales. La de privacidad debe citar la **Ley 21.719**.

### 1.3 El colectivo

- [x] **`/integrantes/`** y **`/integrante/<slug>/`**
- [x] **`/integrante/fernanda-soto/`** — Un libro con partes, abierto en «Publicaciones»:
      «Cartografía del eco», con la cubierta a la izquierda y, a su lado, «Libro · 2025 ·
      Ediciones Ceniza», el título, la sinopsis y, bajo «Se lee aquí», el poema suelto «Leyenda» y
      tres líneas cerradas: «I. Curvas de nivel», con «4 poemas»; «II. Aguas», con «3 poemas», y
      «III. Escala», con «4 poemas». **Pulsa una parte**: sus poemas salen debajo, y ni la cubierta
      ni la línea que pulsaste cambian de sitio. Pulsa otra: la primera sigue abierta. Más abajo van
      otras cinco publicaciones en cubiertas pequeñas, cada una con quién la hizo. En el teléfono,
      el índice va bajo la cubierta, a todo el ancho, y las cinco, en una tira que se desliza.
- [x] **`/integrante/paula-miranda/`** — Un libro sin partes: de «Hilo de cobre» se ven los cinco
      primeros poemas, cada uno con su primer verso, y el botón «Ver los 12 poemas». Púlsalo: salen
      los otros siete, y el botón pasa a «Mostrar menos» sin cambiar de sitio. Al final, bajo «En
      otros libros», «Prólogo», «de Lengua de sal, de Andrés Cáceres», que no es un libro de Paula y
      por eso no está en «Publicaciones».
- [x] **`/integrante/andres-caceres/`** — Un libro de ocho poemas o menos se ve entero: de «Lengua
      de sal», los cinco que se leen, bajo «I. La sal» y «II. La red», y nada que abrir.
- [x] **`/colaborador/diego-salinas/`** — La misma sección, en la ficha de quien colabora sin ser
      integrante: «En otros libros», con su «Epílogo», «de Cartografía del eco, de Fernanda Soto».
- [x] **`/publicaciones/`** y **`/publicacion/<slug>/`** — Catálogo. **No hay pagos**: los
      enlaces llevan a puntos de venta externos.
- [x] **`/publicacion/demo-lengua-de-sal/`** — Un libro que se lee en el sitio. Bajo la ficha,
      la dedicatoria y los dos epígrafes van en la columna de la cubierta y el **Índice** en la
      del texto (en el teléfono, uno tras otro). El índice avisa «Muestra», porque el último
      poema del libro no está publicado, y enseña el «Prólogo», las partes «I. La sal» y «II. La
      red», cada una con su epígrafe, y el colofón al final. Pulsa el «III» de la parte I: la
      cejilla dice «Lengua de sal · I. La sal» y lleva de vuelta al índice, la pestaña dice «III ·
      Lengua de sal» y, al pie, están «Índice · Lengua de sal», «Poema anterior · II» y «Poema
      siguiente · II. La red» con «I». Desde el «Prólogo», la puerta siguiente es «Poema
      siguiente · I. La sal».
- [x] **`/prensa/`** — Menciones de prensa.
- [x] **`/aliados/`** — Aliados y espacios.
- [x] **`/dossier/`** — Kit de prensa: «DOSSIER · KIT DE PRENSA» sobre el nombre, la ficha
      junto a «Quiénes somos», las cifras con su trazo amarillo, las integrantes con su
      retrato, la trayectoria por años y las publicaciones con su cubierta. **Pulsa
      «Imprimir / guardar como PDF»** o `Ctrl+P`: la vista de impresión debe quedar limpia
      (sin cabecera ni pie) y **con los retratos, las cubiertas y los logos**. (Paso 22.)

### 1.4 Agenda y registros

- [x] **`/agenda/`** — Solo eventos **futuros**.
- [x] **`/trayectoria/`** — Eventos **pasados** + hitos + publicaciones, con números. Cada
      año es un bloque con sus filas; la fila de un evento o de una publicación se pulsa entera,
      la de un **hito** no lleva a ninguna parte y no reacciona al puntero.
- [x] **`/galeria/`** — Un álbum por evento, con hasta tres de sus fotos. Pulsa un álbum para
      ir a la ficha del evento.
- [x] **`/evento/<slug>/`** — El afiche a la izquierda, con su pie («Afiche · …»); a su lado,
      «Participan» y «Registros». Las fotos, en mosaico, con la primera a doble tamaño; si
      hay más de seis, «Ver las N fotos» enseña las demás. **Pulsa una foto**: se amplía sin
      JavaScript (CSS `:target`), a pantalla completa y entera. Pulsa fuera o la × para
      cerrar. (Paso 23.)
- [x] **`/registros/`** — Una miniatura por registro; **aquí no hay reproductores**. Toda la
      tarjeta lleva a la ficha, salvo el nombre del evento, que es su propio enlace.
- [x] **`/registro/<slug>/`** — Ver §6.3 para el reproductor.

### 1.5 Cabecera, menú, «El colectivo» e índices

> Llegaron con el rediseño UX de octubre de 2026 (sus decisiones, en `docs/deferidos-y-decisiones.md`).

- [x] **Cabecera, en escritorio.** Una fila sin línea debajo: el sello, «Poemas · Textos ·
      Registros · Publicaciones · Colectivo», la lupa y el botón «Dossier». La página actual va
      subrayada en magenta; en una ficha, su sección (en un poema, «Poemas»). Al bajar un
      poco, la fila da paso a una cápsula centrada con el monograma, los cinco enlaces, la
      lupa y «Dossier»; al volver arriba, vuelve la fila. Con la cápsula, en cualquier página,
      lo que pasa a su altura se sigue viendo a los lados, sin una franja de papel que lo
      corte, y se puede pulsar (D34).
- [x] **Cabecera, en la portada.** Al abrir no hay nada arriba: la obra llega hasta lo
      alto, y «Ver el dossier» está en la hoja, bajo la obra. Al bajar un poco aparece la
      cápsula; al volver arriba, se va. Con el teclado, el primer Tab tras «Saltar al
      contenido» la hace aparecer; «Saltar al contenido», con Intro, lleva a la hoja.
- [x] **Cabecera, en el teléfono** (menos de 900 px de ancho): el sello, la lupa y «Menú»
      (en la portada, nada hasta bajar). «Menú» abre el mapa del sitio, con el correo y el
      Instagram; en la cápsula, cuelga de ella.
- [x] **«Las voces» en la portada** (D23). A la izquierda, «Quiénes integran el colectivo:
      poetas, trayectorias y obra.» y el botón «Conoce al colectivo →»; a la derecha, una fila
      de cinco retratos con el nombre y el rol debajo, el segundo y el cuarto un poco más
      abajo. No hay botones para cambiarlos: cada 1,8 segundos uno de los cinco se cubre con
      una franja azul de filo magenta y, al pasar la franja, hay otra integrante. Con el ratón
      encima de la sección, deja de cambiar. Al pasar el ratón por un retrato, solo ese pasa a
      color y su nombre a magenta; al pulsarlo, su ficha. Con «reducir movimiento» activado,
      no cambia. En el teléfono se ven tres y no cambian solos: deslizar el dedo sobre ellos
      trae a otras tres.
- [x] **«Publicaciones» en la portada** (D24 y D25). Arriba, «Publicaciones». Debajo, un
      estante: una publicación de frente (la marcada «Destacada» en el panel o, si no hay, la
      primera según «Posición») y hasta siete de lomo, de pie sobre una línea negra, con el
      título de abajo hacia arriba y el año. Cada lomo es del color de su tapa: al sacarlo al
      frente, el libro se ve del mismo color, con el canto un poco más oscuro. Bajo el extremo
      derecho de la línea, el botón negro «Ver todo el catálogo →». La línea sigue un tramo
      corto después del último libro (57 px a 951, D27). Al lado, el tipo, el año y la
      editorial en magenta, el título, la sinopsis y «Ver la publicación →». Al pasar el ratón
      por un lomo, asoma; al pulsarlo, ese libro gira hasta quedar de frente, los demás se
      deslizan a su lugar sin saltos y la ficha nueva se funde con la anterior, sin prisa: el
      cambio dura casi un segundo (D32). Con el teclado: Tab hasta un lomo, Intro, y el foco
      queda en el título nuevo.
- [x] **«Prensa y gestión» en la portada** (D31). Bajo «Para programadores y jurados», cuatro
      sellos girados, cada uno con una palabra pequeña arriba y una grande en mayúsculas:
      «Kit de prensa · DOSSIER», «Notas y entrevistas · PRENSA», «Quiénes nos apoyan ·
      ALIADOS» y «Contacto · ESCRÍBENOS». El marco y la palabra grande se repiten en otra
      tinta, corridos unos pocos píxeles (magenta con azul, azul con magenta, azul con
      amarillo, magenta con amarillo), y la tinta tiene grano. Desde 900 px, los cuatro en
      una fila, cada sello del ancho de su palabra; de 720 a 899 px, de dos en dos, y en el
      teléfono, uno por fila. Ninguna palabra se parte. Al pasar el ratón por un sello, se
      endereza y crece un poco; con «reducir movimiento», no se mueve. Cada sello se pulsa
      entero. (Cambió con B130.)
- [x] **Índices** (Poemas, Textos, Integrantes, Registros…): una cejilla con el número (un
      índice vacío no la lleva: la agenda sin actividades futuras), el título grande y una
      frase. Los del colectivo llevan debajo la sub-fila «Integrantes · Agenda · Trayectoria ·
      Galería», y Prensa y Aliados, la de «Prensa y gestión»: «Dossier · Prensa · Aliados ·
      Enviar una propuesta». En Prensa y Aliados la barra no marca nada.
- [x] **Teclado.** El primer Tab de cualquier página enseña «Saltar al contenido», y todo lo
      que se puede pulsar lleva un contorno magenta al recibir el foco, salvo en la placa azul
      del reproductor, donde el magenta no se vería: ahí va en blanco y, en el botón
      «Reproducir», en azul oscuro y por dentro.
- [x] **Textos largos.** Los datos de desarrollo traen seis textos y cinco poemas largos, con el
      prefijo `zz-largo-` en la dirección (si faltan, `python manage.py seed_textos_largos`).
      A 390 px y a 951, ninguno debe salirse de la pantalla. El ensayo «Repetir el verso…»
      tiene una partitura que se desplaza dentro de su caja. La crítica «Contra la lectura
      apurada…» tiene una columna izquierda más alta que la pantalla, que se recorre por
      dentro. `seed_textos_largos --borrar` los quita.
- [ ] **El pie, a lo ancho.** En una ventana de escritorio, estírala despacio de 1100 a 1400 px
      de ancho. Los cuatro grupos de enlaces del pie, de «El colectivo» a «Seguir», nunca se
      meten bajo el formulario del boletín ni bajo «Privacidad · Cookies · Términos y
      derechos»: hasta 1399 px, el boletín y esa línea van debajo de los grupos, como a 951;
      desde 1400, todo va en una fila, con el boletín a la derecha.

### 1.6 Catálogo bibliográfico

- [x] **`/obra/<slug>/`** — Libro reseñado, con sus reseñas publicadas.
- [x] **`/editorial/<slug>/`** y **`/autor/<slug>/`**

---

## 2. Buscador

> Los términos de abajo están elegidos contra los datos de desarrollo (`datos.json`). El que
> proponía antes esta guía —«poesia»— devuelve **cero resultados**, así que la prueba de
> acentos no demostraba nada: dos búsquedas vacías también «encuentran lo mismo».

- [x] **Con JavaScript:** pulsa la lupa de la cabecera y escribe `oficio`. El campo se abre
      **dentro de la barra**, donde estaban los enlaces (en la cápsula, la cápsula se vuelve
      el buscador), y la página no se mueve. Los resultados aparecen **en vivo** en una
      tarjeta debajo, sin recargar (htmx, 300 ms de rebote), **agrupados
      por tipo**: «Oficio de la lluvia» bajo POEMAS y «Sobre el oficio de la crítica» bajo
      TEXTOS, con «Ensayo» debajo del título. (Cambió en el paso 24 del plan UX: era una
      sola lista.)
- [x] **Sin acentos:** busca `critica` y luego `crítica`. **Ambas deben encontrar lo
      mismo** (extensión `unaccent`): los mismos dos resultados. Con la eñe igual:
      `resena` y `reseña`.
- [x] **Sin JavaScript:** ve directo a **`/buscar/?q=umbral`**. Debe salir la **página
      completa** con cabecera y pie, no un fragmento suelto.
- [x] **Busca en todo el sitio:** `umbral` devuelve el poema «Umbral» (POEMAS), el
      registro titulado «Umbral» — lectura de la autora (REGISTROS) y la publicación «Umbral y
      otras salidas» (PUBLICACIONES). Antes del paso 24 solo buscaba en poemas y textos.
- [x] **Por nombre:** `Fernanda` devuelve a la integrante «Fernanda Soto» bajo PERSONAS, con
      su cargo debajo; `recital`, el registro bajo REGISTROS y dos actividades bajo
      ACTIVIDADES, con su fecha y su ciudad. `nunez` (sin eñe ni tilde) encuentra a
      «Javiera Núñez».
- [x] **Borradores excluidos:** busca `borrador` → **cero resultados**, aunque haya dos
      piezas sin publicar con esa palabra **en el título** (el poema «Borrador de
      invierno» y el artículo «Antología del margen (borrador)»). Ese es el punto: no
      basta con que no salgan, es que ni el título asoma.
- [x] **Entrada hostil:** `/buscar/?q=%00` debe responder **200**, no un error 500.
- [x] **Consulta larga:** pega 5.000 caracteres. Debe responder 200 (se trunca a 120).
      Puede devolver cero resultados aunque el término existiera: el corte a 120 parte la
      última palabra y deja un token suelto que, con Y lógico, no casa con nada. Es
      consecuencia del truncado, no un fallo.
- [x] **Rate limit:** recarga `/buscar/?q=a` más de 60 veces en un minuto. Debe aparecer
      «Demasiadas búsquedas seguidas» en la página de búsqueda de siempre, con **HTTP 429** y
      la cabecera `Retry-After` (los segundos que faltan), no un error. En el panel de la lupa
      el aviso llega con un 200, porque htmx no pinta las respuestas de error. Ojo: deja el
      navegador limitado el resto del minuto; se pasa solo.

---

## 3. Boletín — doble opt-in completo

> Hazlo en **desarrollo**: el correo se imprime en el log, así que puedes seguir el flujo
> entero. Ten abierto `docker compose logs -f worker`.

- [x] **3.1 Alta.** En el pie del sitio, escribe un correo y envía. Debe redirigir con el
      mensaje **«Si la dirección es válida, te enviamos un correo…»**.
- [x] **3.2 El correo.** En el log del worker aparece el mensaje completo. Comprueba que
      trae **dos enlaces** (confirmar y baja) y las cabeceras `List-Unsubscribe` y
      `List-Unsubscribe-Post`.
- [x] **3.3 Un GET no confirma.** Abre el enlace de **confirmar**: debe mostrar una página
      con un **botón**, y el suscriptor sigue en `pending`. *(Esto impide que un escáner
      antivirus de correo confirme la suscripción por su cuenta.)*
- [x] **3.4 Confirmar.** Pulsa el botón → «Suscripción confirmada».
- [x] **3.5 Un solo uso.** Recarga ese mismo enlace y vuelve a pulsar: ahora da **404**.
- [x] **3.6 Sin oráculo.** Da de alta **el mismo correo** otra vez y luego uno nuevo. El
      mensaje debe ser **idéntico** en ambos casos: no debe revelar quién ya estaba.
- [x] **3.7 Baja.** Abre el enlace de baja → página con botón → pulsa → «Te diste de baja».
- [x] **3.8 Honeypot.** Con las herramientas del navegador, rellena el campo oculto
      `apodo` y envía. Responde igual, pero **no se crea** el suscriptor.
- [x] **3.9 Rate limit.** Más de 5 altas en un minuto → «Demasiados intentos», junto al campo,
      en la página del boletín, con **HTTP 429**.
- [x] **3.10 Correo largo.** Un correo válido de 260 caracteres → error de validación
      limpio, **no** un 500.

Comprobar el estado en la base:

```bash
docker compose exec web python manage.py shell -c \
 "from apps.community.models import NewsletterSubscriber as N; print(list(N.objects.values('email','status')))"
```

---

## 4. Envío de propuestas

- [x] **4.1** Abre **`/enviar/`**. Debe verse el formulario y la nota de consentimiento
      con enlace a la política de privacidad.
- [x] **4.2 Envío válido.** Rellena y adjunta un **PDF** real → redirige a
      `/enviar/gracias/`.
- [x] **4.3 Formato prohibido.** Adjunta un `.exe` o un `.jpg` → **rechazado**.
- [x] **4.4 Contenido que no cuadra.** Renombra un `.png` a `.pdf` y adjúntalo → rechazado
      («el contenido no coincide con su extensión»): se validan los **bytes mágicos**.
- [x] **4.5 Tamaño.** Un archivo de más de 10 MB → rechazado.
- [x] **4.6 Rate limit.** Más de 10 envíos en una hora → aviso, con **HTTP 429**, **y no se
      pierde el texto escrito**.
- [x] **4.7 El adjunto es privado.** Comprueba que **no** es accesible por URL pública:
      vive fuera de `MEDIA_ROOT`.
- [x] **4.8 Un `.txt` con bytes nulos** → rechazado. El texto plano no tiene firma, así que
      la comprobación es otra: exige que no parezca binario.
- [x] **4.9 Un ZIP cualquiera renombrado a `.docx` se RECHAZA.** Antes se aceptaba: un
      `.docx` *es* un ZIP y comparte su firma `PK`. Ahora se lee el índice del contenedor
      y se exigen `[Content_Types].xml` y `word/document.xml` (para `.odt`,
      `META-INF/manifest.xml` y `content.xml`). Comprueba también que un `.docx` de
      verdad **sí entra**: esa es la mitad que puede romperse al apretar la validación.

```bash
docker compose exec web ls -R /app/private_media | head
```

---

## 5. Panel editorial

### 5.1 Los tres roles

Entra en **`/admin/`** con cada cuenta y compara lo que ve cada una.

- [x] **`autor1`** — Solo debe ver **sus propios** artículos. Puede crear y editar
      **borradores**; no puede borrar; no toca la fecha de publicación ni el dueño.

- [x] **`editora`** — Ve **todo** el contenido, y las apps de envíos, boletín, medios y
      personas. No ve la configuración del sitio (app *showcase*).

- [x] **`admin`** — Lo ve todo, incluida la identidad del sitio y los usuarios.

- [x] **El desplegable «estado» es de solo lectura para todos**, incluido el admin: el
      estado solo cambia por las acciones del flujo.

### 5.2 Flujo editorial de principio a fin

Con `autor1`, crea un artículo. Después, en el listado, selecciona la fila y usa el menú
**Acciones**:

- [x] **Enviar a revisión** (`autor1`) — borrador → en revisión.
- [x] **Pedir cambios** (`editora`) — en revisión → cambios solicitados.
- [x] **Enviar a revisión** otra vez (`autor1`) — el ciclo completo de devolución:
      tras *Pedir cambios*, el propio autor la reenvía. En la pasada del 18/08 el
      segundo envío lo hizo `editora` sobre otra pieza, así que esto queda sin cubrir.
- [x] **Aceptar** (`editora`) — en revisión → aprobado.
- [x] **Programar** (`editora`) — pon una fecha de publicación **futura** y programa.
      Con fecha pasada o vacía **debe negarse**.
- [x] **Publicar** (`editora`) — aprobado o programado → publicado. Compruébalo en el sitio.
- [x] **Despublicar**, **Archivar**, **Restaurar**.
- [x] **Guardas de rol:** intenta *Aceptar* con `autor1` → debe rechazarlo.
- [x] **Bitácora:** en la ficha del artículo, el historial de transiciones debe listar cada
      movimiento con actor y fecha, y **no ser editable**.

### 5.3 Publicación programada (automática)

- [x] Programa un artículo para **dentro de 2 minutos** y espera. La tarea de Celery corre
      **cada minuto** y debe publicarlo solo. Verás la traza en `docker compose logs worker`.

### 5.4 Adjunto de un envío

- [x] Con `editora`, entra en un envío y descarga el adjunto (`/envios/<pk>/archivo/`).
- [x] Con **`autor1`** —que es staff y tiene sesión válida— abre esa misma URL → **404**.
      La vista exige *editor*, no solo *staff*. Y responde 404 y no 403 a propósito: un
      403 confirmaría que el envío y su archivo existen.
- [x] **Cierra sesión** y abre esa misma URL → **302** a `/admin/login/`.

### 5.5 Un libro

La autora arma un libro con dos partes y cinco poemas. Antes, con `editora`:

- [x] En **Colaboradores**, la ficha de la persona de `autor1` lleva a `autor1` en «Cuenta».
- [x] En **Publicaciones**, abre la ficha de un libro, por ejemplo «Libro de prueba», con esa
      persona entre sus participantes. No hace falta publicarla todavía.

Con `autor1`:

- [x] En **Libros**, **Añadir libro**: el desplegable «Publicación» ofrece solo las publicaciones
      en que participa y que aún no son un libro, y su ayuda dice que pida al equipo la suya si no
      está. Elige «Libro de prueba», escribe una dedicatoria y dos partes, «I» y «II», y guarda.
- [x] En la ficha del libro, bajo «Índice del libro», **Añadir poema a este libro** abre un
      poema nuevo con el libro, la posición 10 y su firma: la persona de `autor1`. Escribe «I»
      como título y un verso, elige la parte «I» y guarda. Su dirección queda en
      `libro-de-prueba-i`: la de la publicación delante.
- [x] Desde la ficha del libro, añade otros cuatro poemas. Cada uno llega con la parte del
      anterior y la posición siguiente: 20, 30, 40 y 50. Pasa los dos últimos a la parte «II».
- [x] De vuelta en la ficha del libro, el «Índice del libro» enseña la parte «I» con los tres
      primeros poemas y la «II» con los dos últimos, cada uno con su posición, de 10 a 50, y
      «poema · borrador».
- [x] En la tabla «Poemas del libro», pon el último en la posición 5 y guarda. El índice lo pone
      primero, en el 10 y bajo «II», y avisa: «La parte «II» sale en más de un tramo: sus piezas
      no van seguidas.» Los otros cuatro pasan a 20, 30, 40 y 50.
- [x] Ponle a ese poema la posición 99 y guarda: vuelve al final, en el 50, los demás vuelven a
      10, 20, 30 y 40, y el aviso ya no sale.
- [x] En la ficha del libro, **Ver en el sitio** abre la página de «Libro de prueba» con el aviso
      de vista previa, aunque la publicación no esté publicada. Bajo la ficha, el índice enseña
      las partes «I» y «II» y los cinco poemas, sin enlaces: ninguno tiene página todavía. Sin
      sesión, esa página no existe.
- [x] En **Poemas**, la columna «Libro» dice el libro de cada uno; el filtro «Por libro» deja solo
      los cinco, y buscar «Libro de prueba» también.
- [x] En un poema suelto, el desplegable «Libro» ofrece solo sus libros en borrador o con cambios
      pedidos, y la casilla «Sale también en las listas y en la portada» no se puede marcar: la
      decide la editora.

Con `editora`:

- [x] En la ficha de un poema del libro, «Dueño» se lee y no se cambia: es la dueña del libro.
- [x] En la ficha del libro, cambia la dueña a `editora` y guarda: `autor1` ya no ve sus cinco
      poemas en **Poemas**. Devuélveselo, y los vuelve a ver.
- [x] En **Colecciones**, el autocompletado de poemas nombra los del libro con su libro: «I · Libro
      de prueba».

Ahora la revisión. Con `autor1`:

- [x] En **Libros**, marca «Libro de prueba» y elige **Enviar a revisión**: el aviso dice
      «“Libro de prueba” pasó a «En revisión» con 5 poemas.». En **Poemas**, los cinco están «En
      revisión», y la bitácora de cada uno dice «Con el libro.».

Con `editora`:

- [x] En **Libros**, **Aceptar** el libro: pasan a «Aprobado» el libro y sus cinco poemas.
- [x] **Publicar…** abre una página con una casilla por parte, «I» y «II», todas marcadas, y
      cuántas de sus piezas están aprobadas o programadas: «3 de 3» y «2 de 2». Desmarca «II» y
      pulsa **Publicar**: «“Libro de prueba” pasó a «Publicado» con 3 poemas.», y otro aviso dice
      que no se verá hasta que su publicación del catálogo esté publicada.
- [x] En **Publicaciones**, publica «Libro de prueba». Sin sesión, su página enseña el índice con
      la parte «I» y sus tres poemas, con enlace, y nada de la «II».
- [x] De vuelta en **Libros**, **Publicar…** otra vez, solo con «II»: «“Libro de prueba” ya estaba
      publicado: se publicaron 2 poemas.». Sin sesión, el índice enseña los cinco.
- [x] **Despublicar** el libro: «pasó a «Borrador». Sus piezas conservan su estado.». Sin sesión,
      ni la página del libro tiene índice ni sus poemas tienen página, y en **Poemas** los cinco
      siguen «Publicado». Para dejarlo como estaba, envíalo a revisión, acéptalo y publícalo: sus
      poemas vuelven a verse, sin una línea más en su bitácora.

Ahora el duplicado. Con `autor1`:

- [x] En **Poemas**, marca «I» y elige **Duplicar en un libro…**: la página ofrece en «Libro» solo
      sus libros en borrador o con cambios pedidos. Si no tiene ninguno, dice «No hay ningún libro
      en que puedas poner piezas.».

Con `editora`:

- [x] En **Poemas**, marca «I» y «II» de «Libro de prueba» y elige **Duplicar en un libro…**.
      Elige «Libro de prueba» y la parte «Libro de prueba — I», y pulsa **Duplicar**: «Se
      duplicaron 2 poemas en “Libro de prueba”: I, II.», y cada título lleva a la ficha de su
      copia.
- [x] Cada copia está en borrador, es de `autor1`, lleva el verso y la firma de su original y su
      dirección es `libro-de-prueba-i-2` o `libro-de-prueba-ii-2`. En la ficha del libro, el índice
      las pone tras el último poema de la parte «I», con las posiciones de 10 en 10, y los
      originales siguen como estaban, con su bitácora.
- [x] Borra las dos copias, para dejar el libro como estaba.

Ahora el libro fuera de su página. Con `editora`:

- [ ] En la ficha del poema «I» del libro, marca «Sale también en las listas y en la portada» y
      guarda. Sin sesión, en `/poemas/` su cuartilla dice «I · Libro de prueba», con el nombre del
      libro en letra fina y más clara; las de los poemas sueltos, solo su título.
- [x] En **Colecciones**, pon ese poema en una colección publicada: en su página, la fila dice
      también «I · Libro de prueba».

Sin sesión:

- [x] Busca una palabra del verso de un poema del libro: el resultado lo nombra con su libro, por
      ejemplo «I · Libro de prueba», y debajo del título dice su parte, «I».
- [x] La firma de un poema del libro lleva a la ficha de la persona de `autor1`. En
      «Publicaciones» va abierto «Libro de prueba»: su clase y su año, por ejemplo «Libro · 2026»,
      su título, que lleva a su página, y, bajo «Se lee aquí», los cinco poemas en el orden del
      libro, bajo las partes «I» y «II», sin fecha y sin el libro al lado. Ninguno sale en
      «Poemas», ni siquiera el «I», que sale en las listas.

### 5.6 Las listas, a 951 px

Con `editora`, la ventana a 951 px de ancho y una ventana privada, para que el navegador no
recuerde si abriste o cerraste el menú:

- [x] Abre **Poemas**. El menú de la izquierda **empieza cerrado**: en el borde queda solo la flecha
      doble **»**. El filtro va **arriba**, en una franja: «Por estado» y «Por libro», cada uno en su
      fila y con sus opciones a lo largo. La tabla enseña sus columnas, hasta «Fecha de
      publicación», con cada fecha en una línea y sin desplazarla a lo ancho.
- [x] Recorre las demás listas del índice: ninguna se corta. En **Suscriptores**, la más ancha, los
      títulos de las columnas y las fechas se parten en dos líneas, y se leen las seis, hasta
      «Alta».
- [x] Abre el menú con la flecha doble **»** y entra en otra lista: el menú sigue **abierto**, y la
      flecha es **«**. Ciérralo con ella y entra en otra: sigue cerrado.
- [x] En otra ventana privada, a 1440 px o más: el menú empieza **abierto** y el filtro va **al
      lado** de la tabla, como antes.
- [x] En el teléfono, como siempre: sin menú y con el filtro bajo la tabla.

### 5.7 El editor de los artículos y las páginas

Con `editora`, abre un artículo y ve a «Cuerpo». Al terminar, sal sin guardar.

- [x] Pasa el ratón por los botones. Cada uno dice qué hace y, si lo tiene, su atajo: «Deshacer
      (Ctrl+Z)», «Título 2 (Shift+Alt+2)», «Negrita (Ctrl+B)», «Lista con viñetas», «Cita»,
      «Insertar o editar un enlace (Ctrl+K)», «Quitar el formato».
- [x] Selecciona una palabra y pulsa el botón del enlace. El cuadro «Insertar o editar un enlace»
      pide «Dirección», «Texto del enlace» y «Texto al pasar el cursor». Escribe `ejemplo.cl/poema`
      en «Dirección» y pulsa **Aceptar**.
- [x] Botón derecho sobre ese enlace: «Enlace…», «Quitar el enlace» y «Abrir el enlace». Pulsa
      **Enlace…**: la dirección es `https://ejemplo.cl/poema`. Cámbiala por `/textos/` y pulsa
      **Aceptar**: si lo abres otra vez, sigue en `/textos/`.
- [x] Escribe un correo en «Dirección», por ejemplo `revista@ejemplo.cl`, y pulsa **Aceptar**:
      pregunta si le añade «mailto:» al principio. Pulsa **Sí**.
- [x] Arrastra una foto de tu equipo hasta el texto. No entra: «Aquí no se puede soltar un archivo.
      Las fotos se suben en Recursos.» Cierra el aviso y arrastra un PDF hasta los botones: el mismo
      aviso.
- [x] Copia una captura de pantalla y pégala en el texto (Ctrl+V). No entra: «Las fotos no se pueden
      pegar aquí: se suben en Recursos.»
- [x] Escribe una falta, por ejemplo «vuelbe», y un espacio: el navegador la subraya. En Chrome, el
      español tiene que estar en los idiomas de `chrome://settings/languages` y encendido, en la misma
      página, en la lista del corrector. Si no está entre los idiomas, el editor no subraya nada.
- [ ] Botón derecho sobre esa palabra: el menú del navegador, con las sugerencias, copiar y pegar.
- [x] Estrecha la ventana hasta que los botones no quepan: los que sobran quedan tras el de los
      tres puntos, «Más botones».

---

## 6. Medios

### 6.1 Subida de imágenes

- [x] Sube un JPG grande (>1440 px) en **Recursos**. Debe rellenar solo el alto y el ancho.
- [x] **Derivadas:** se generan copias de 240, 480, 720, 960 y 1440 px (solo las menores al original).

```bash
docker compose exec web ls /app/mediafiles/assets/$(date +%Y)/$(date +%m)/
```

- [x] **Metadatos:** sube una foto **con GPS** (una de tu móvil sirve). El original
      publicado **no debe conservar el EXIF**.

```bash
docker compose exec web python -c "
from PIL import Image; print(dict(Image.open('/app/mediafiles/assets/AAAA/MM/tu-foto.jpg').getexif()))"
```

### 6.2 Validación de subidas *(este era el hallazgo ALTO de la auditoría)*

- [x] En **Registros**, intenta subir un **`.html`** como archivo → **rechazado**.
- [x] Prueba también `.svg` → rechazado. Un `.mp3` o `.mp4` → aceptado.
- [x] En **Publicaciones**, el PDF solo admite `.pdf`.

### 6.3 Reproductores y click-to-play

- [x] En `/registro/<slug>/` de un registro **con embed** (YouTube/Vimeo): **no debe haber
      iframe** al cargar. Verás un botón **«▶ Reproducir»** y el aviso de a qué proveedor
      te conecta.
- [x] Pulsa el botón → aparece el reproductor. *(Comprueba en la pestaña **Red** que la
      conexión al tercero ocurre **solo entonces**.)*
- [x] Un registro **con archivo** de audio muestra el reproductor nativo.
- [x] **Grabación inédita:** enlaza a un poema publicado un registro **sin publicar**. En
      `/poema/<slug>/` **no debe aparecer** ni el audio ni el enlace.

> **Comprueba también un poema que SÍ tenga registro publicado.** Sin ese control positivo
> no se distingue «el filtro funciona» de «la página no muestra registros nunca». Y busca
> el marcador correcto: un registro con archivo renderiza `<audio>`, pero uno con embed
> sale como un simple **enlace**, «Escuchar en el registro →», bajo el rótulo «Escuchar el
> poema». Ese enlace lleva a la ficha del registro, no a YouTube. Buscando `<audio>` las
> dos páginas parecen vacías y el filtro parece funcionar por la razón equivocada.

### 6.4 Comando de derivadas

```bash
docker compose exec web python manage.py generate_image_derivatives
```

- [x] Debe generar las derivadas que falten y reparar dimensiones nulas, sin duplicar.

> La reparación de dimensiones **no funcionaba** y no se notaba: `post_init` de Django
> rellena `width`/`height` en memoria al cargar una fila con la columna a NULL, así que la
> condición que decidía reparar nunca se cumplía. El sitio se veía bien y el comando decía
> «Derivados verificados», pero 10 de los 11 recursos tenían la columna vacía y cada carga
> abría la imagen del disco. Arreglado en `fix-dimensiones-nulas`; para comprobarlo, mira
> la **columna** y no el atributo:
>
> ```bash
> docker compose exec web python -c "
> import django,os; os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings'); django.setup()
> from django.db import connection
> with connection.cursor() as c:
>     c.execute('SELECT count(*) FILTER (WHERE width IS NULL) FROM media_mediaasset'); print(c.fetchone())"
> ```

---

## 7. Sindicación y SEO

- [x] **`/feed/`** — RSS de textos.
- [x] **`/feed/registros/`** — Podcast. El `<enclosure>` debe llevar **URL absoluta**
      (`http://…`), no relativa, y el feed declarar el namespace **iTunes**.
- [x] **`/sitemap.xml`** — Debe incluir la portada, los 12 índices y las fichas publicadas;
      **no** borradores.
- [x] **`/robots.txt`** — Debe hacer `Disallow: /admin/` y apuntar al sitemap.
- [x] **Canonical:** en cualquier ficha, `<link rel="canonical">` no debe arrastrar la
      query string. En la segunda página de un listado lleva `?page=2`; en la primera, y en
      una página que no pagina, nunca.
- [x] **Open Graph y JSON-LD:** ver el código fuente de la portada y de un artículo.

```bash
curl -s http://127.0.0.1:8000/feed/registros/ | grep -o '<enclosure[^>]*>'
```

> **Cuidado al contar con `grep -c`:** el sitemap y los feeds salen en **una sola línea**,
> y `grep -c` cuenta líneas, no coincidencias. Devuelve 1 aunque haya 59 URLs. Usa
> `grep -o '<loc>' | wc -l`.
>
> El JSON-LD va en `<script type="application/ld+json" nonce="…">`: una expresión que
> espere `>` justo tras `ld+json"` no lo encuentra y hace creer que falta.

---

## 8. Controles de seguridad

> Estos van en la **vista previa de producción** (`:8090`), que es donde están Caddy y
> `DEBUG=0`.
>
> **Ojo al levantarla en local:** el compose base carga `env_file: .env`, que son valores
> de DESARROLLO, y ese fichero fija `CELERY_BROKER_URL` y `CELERY_RESULT_BACKEND` **sin
> credenciales**, pisando las que `settings.py` construye a partir de `REDIS_PASSWORD`.
> Resultado: `/readyz/` responde 503 con `broker: false` aunque Redis esté sano. No es un
> defecto del proyecto —`.env.prod.example` no define esas URLs justo para que se
> calculen—, pero la vista previa no es fiel si no se reponen. La configuración usada aquí
> vive en `~/.local/share/resenas-prodlocal/override.yml`.

### 8.1 Cabeceras

```bash
curl -sS -D - -o /dev/null http://127.0.0.1:8090/ | grep -iE 'content-security|x-frame|nosniff|referrer|permissions'
```

- [x] Deben aparecer CSP, `X-Frame-Options: DENY`, `nosniff`, `Referrer-Policy` y
      `Permissions-Policy`. **No** debe aparecer la cabecera `Server`.
- [x] **CSP más estricta en público:** `style-src 'self'` en `/`, pero
      `style-src 'self' 'unsafe-inline'` en `/admin/login/`.

### 8.2 Archivos subidos *(la otra mitad del hallazgo ALTO)*

```bash
curl -sS -D - -o /dev/null http://127.0.0.1:8090/media/<algun-archivo>
```

- [x] Debe traer `X-Content-Type-Options: nosniff` y
      `Content-Security-Policy: default-src 'none'; sandbox`.

### 8.3 Estáticos desde el borde

```bash
curl -sS -D - -o /dev/null http://127.0.0.1:8090/static/css/tokens.<hash>.css
```

- [x] `Cache-Control: public, max-age=31536000, immutable`.
- [x] **Prueba decisiva:** para el contenedor `web`. Los estáticos deben **seguir
      respondiendo 200** mientras `/` da 502 → no pasan por gunicorn.

### 8.4 Anti-fuerza-bruta

- [x] En `/admin/login/`, falla la contraseña **6 veces**. A partir del quinto intento
      debe bloquearte (django-axes, bloqueo por IP durante 1 hora).

```bash
docker compose exec web python manage.py axes_reset      # para desbloquearte
```

### 8.5 Guard de arranque

- [x] Intenta levantar producción con la clave de ejemplo: **debe negarse a arrancar** con
      un mensaje que nombre las variables mal puestas.

### 8.6 Redacción de secretos en los logs

- [x] Abre `/novedades/baja/UN-TOKEN-CUALQUIERA/` en `:8090` y luego mira el log del proxy:
      la ruta debe salir como `/novedades/baja/<redactado>/`.

### 8.7 Salud

- [x] **`/healthz/`** → `ok` (no toca la base).
- [x] **`/readyz/`** → JSON con el estado de base y broker. **Para Redis** y debe pasar a
      **503**. Con Redis parado, la búsqueda, el alta al boletín y el envío de propuestas
      responden su página con «El servicio no está disponible en este momento», también con
      **503** y `Retry-After`.

---

## 9. Comandos y tareas

```bash
docker compose exec web python manage.py setup_groups              # idempotente
docker compose exec web python manage.py purge_stale_data --dry-run --days 180
docker compose exec web python manage.py datos_de_desarrollo cargar   # en una base nueva
docker compose exec web python manage.py generate_image_derivatives
```

- [x] **`setup_groups`** — Correrlo dos veces no cambia nada. **Si le quitas un permiso a
      mano a un grupo, no debe restaurarlo.** Un permiso nuevo de la matriz (`apps/people/roles.py`)
      sí llega a un grupo ya configurado. Con `--reset` el grupo queda como dice la matriz.
- [x] **`purge_stale_data`** — Con `--dry-run` solo informa. Purga suscriptores nunca
      confirmados, **los dados de baja**, envíos resueltos (con su adjunto) y los intentos
      de acceso de más de 90 días.
- [x] **Los comandos de desarrollo** (`datos_de_desarrollo`, `seed_material_generico`,
      `seed_textos_largos`) — Con `DEBUG=0` o `DJANGO_ENVIRONMENT=production` **se niegan** (no
      hay `--force`), y la imagen de producción ni siquiera los trae. `cargar` en una base de
      desarrollo ya poblada no hace nada.
- [x] **Tareas automáticas:** `publish_due_items` cada minuto y `purge_stale_pii` los lunes
      a las 04:30 (`docker compose logs beat`).

> **Para probar `purge_stale_data` hay que envejecer registros a mano**: con datos de demo
> recién sembrados no hay nada más antiguo que `--days` y el comando informa de cero, lo
> que parece un éxito y no prueba nada. Retrasa `created_at` y comprueba las dos mitades:
> que se borre lo caducado **y que un suscriptor CONFIRMADO de la misma antigüedad
> sobreviva** —el consentimiento dado no caduca por el paso del tiempo—.
>
> ```bash
> docker compose exec web python -c "
> import django,os; os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings'); django.setup()
> from django.utils import timezone; from datetime import timedelta
> from apps.community.models import NewsletterSubscriber as N
> N.objects.filter(status='pending')[:2].update(created_at=timezone.now()-timedelta(days=400))"
> ```

---

## 10. Respaldos

```bash
docker compose --profile backup run --rm --entrypoint sh backup /scripts/backup.sh
ls -la ./backups/           # o tu BACKUP_DIR
```

- [x] Se crea una carpeta con `db.dump`, `media.tar.gz` y `private_media.tar.gz`.
- [x] **Permisos:** el directorio debe ser `700` y los archivos `600` — contienen la base
      completa y los manuscritos.
- [x] **Restauración sin confirmar** → **debe negarse**:

```bash
docker compose --profile backup run --rm --entrypoint sh backup /scripts/restore.sh latest
```

> **Restaurar sobre un estado idéntico no demuestra nada.** Si respaldas y restauras sin
> tocar nada en medio, el estado final coincide con el inicial — indistinguible de que el
> guion no haya hecho absolutamente nada. Hay que **romper el estado a propósito** entre
> ambas cosas y verificar cuatro marcadores:
>
> | Se rompe así | Debe quedar |
> |---|---|
> | crear un artículo DESPUÉS del respaldo | **ausente** tras restaurar |
> | borrar un artículo que sí está en el respaldo | **presente** |
> | borrar `private_media/MARCADOR.txt` | **presente**, con su contenido |
> | borrar una imagen de `mediafiles` | **presente** |
>
> Crear uno y borrar otro deja el **recuento igual**, así que hay que comprobar por título:
> un total correcto no prueba nada.
>
> **Antes de respaldar, siembra el marcador privado.** `private_media` puede estar vacío
> —lo estaba en la vista previa— y entonces `private_media.tar.gz` pesa 113 bytes y solo
> contiene `./`: se marcaría la casilla sin haber probado que los manuscritos viajan.
>
> ```bash
> docker exec <web> sh -c 'echo MARCADOR-RESPALDO > /app/private_media/MARCADOR.txt'
> ```
>
> Y **para `web`, `worker` y `beat`** antes de restaurar, como pide el propio guion.

- [x] **Restauración confirmada** (⚠️ destructiva, hazla solo en la vista previa):

```bash
docker compose --profile backup run --rm --entrypoint sh \
  -e RESTORE_CONFIRM=SI-DESTRUIR-resenas backup /scripts/restore.sh latest
```

---

## 11. Desarrollo y CI

```bash
docker compose exec web python -m pytest -q                 # 472 tests
docker compose exec web python -m pytest -m integration     # solo los de concurrencia
docker compose exec web sh -c "cd /app && ruff check . && ruff format --check ."
docker compose exec web python manage.py makemigrations --check --dry-run
docker compose exec web python manage.py check --deploy
```

- [x] La suite pasa entera. El orden se **aleatoriza** en cada corrida.
- [x] Los warnings son errores: si aparece una deprecación, la suite se pone roja.

> Ninguna de las dos se comprueba leyendo la configuración. Para la primera, mira dónde
> caen los tests **saltados** en varias corridas: si el bloque se mueve, el orden cambia
> (`addopts = -q` oculta la línea de la semilla). Para la segunda hace falta un **canario**
> temporal, que se borra después:
>
> ```python
> # backend/tests/test_canario_warning.py — NO confirmar al repo
> import warnings
> def test_canario():
>     warnings.warn("deprecación de mentira", DeprecationWarning, stacklevel=2)
> ```
>
> Debe **fallar**. Si pasa, `filterwarnings = error` no está surtiendo efecto y la suite
> lleva quién sabe cuánto tragándose deprecaciones en silencio.
>
> `check --deploy` avisa de `SECURE_HSTS_SECONDS` y `SECURE_SSL_REDIRECT` en la vista
> previa local: es correcto, están desactivadas a propósito para poder probar por HTTP.
- [x] **CI:** cinco jobs en GitHub Actions — `test`, `build-prod`, `security`,
      `prod-runtime` y `backup-restore`.

> **Consúltalo de verdad, no lo deduzcas de los gates locales.** El bucle habitual
> (`pytest`, `ruff`, `bandit`) **no cubre** los dos pasos bloqueantes que más se caen solos:
> `pip-audit`, que se pone rojo cuando se publica un CVE contra dependencias que nadie
> tocó, y `gitleaks`, que escanea el **historial** y por tanto sigue marcando un literal ya
> confirmado aunque lo arregles en el árbol de trabajo. Por eso CI estuvo en rojo del
> 2026-08-17 al 2026-09-02 mientras cada lote pasaba sus gates en verde.
>
> El repositorio es público, así que la API responde sin credenciales:
>
> ```bash
> curl -s "https://api.github.com/repos/<usuario>/<repo>/actions/runs?branch=main&per_page=10" \
>  | python3 -c "import sys,json;[print(r['created_at'][:16],r['head_sha'][:7],r['event'],r['conclusion']) for r in json.load(sys.stdin)['workflow_runs'] if r['name']=='CI']"
> ```
>
> **Filtra por `name == "CI"`.** Las ejecuciones de Dependabot salen con `event: dynamic`
> y sus «success» se confunden con las del proyecto: cuatro de ellas me hicieron dar CI por
> verde cuando la única ejecución real estaba en rojo.

### Recrear la vista previa de producción

```bash
# 1. un .env de prueba (NO uses el tuyo). Con DEBUG=0, el guard de producción exige SITE_URL,
#    SITE_ADDRESS y el remitente, y que se nombren las defensas apagadas: aquí no hay Sentry ni
#    HSTS. Los puertos se abren solo en el propio equipo (127.0.0.1), no en la red.
cat > /tmp/prod.env <<'EOF'
DJANGO_DEBUG=0
DJANGO_SECRET_KEY=<50+ caracteres variados>
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
DJANGO_CSRF_TRUSTED_ORIGINS=https://localhost
DJANGO_SECURE_SSL_REDIRECT=0
DJANGO_HSTS_SECONDS=0
DJANGO_ALLOW_WEAKENED=SENTRY_DSN,DJANGO_HSTS_SECONDS
SITE_URL=https://localhost
DEFAULT_FROM_EMAIL=no-reply@example.com
POSTGRES_DB=resenas
POSTGRES_USER=resenas
POSTGRES_PASSWORD=<contraseña>
REDIS_PASSWORD=<contraseña>
SITE_ADDRESS=:80
PROXY_HTTP_PORT=127.0.0.1:8090
PROXY_HTTPS_PORT=127.0.0.1:8443
EOF

# 2. un override que sustituya el env_file de desarrollo
cat > /tmp/prod.override.yml <<'EOF'
services:
  release: { env_file: !override [/tmp/prod.env] }
  web:     { env_file: !override [/tmp/prod.env] }
  worker:  { env_file: !override [/tmp/prod.env] }
  beat:    { env_file: !override [/tmp/prod.env] }
EOF

# 3. levantar (el release migra y siembra los grupos) y cargar los datos de desarrollo
C="docker compose --env-file /tmp/prod.env -p resenasprod -f docker-compose.yml -f docker-compose.prod.yml -f /tmp/prod.override.yml"
$C up -d --build
# La imagen de producción no trae las herramientas de desarrollo ni la copia: se cargan con la
# imagen de desarrollo y el código montado, en la red y en el volumen de medios de la vista
# previa. El release de producción no crea la tabla de la marca de desarrollo, que `cargar` pone
# al terminar: la crea antes `migrate devtools`.
docker run --rm --network resenasprod_default --env-file /tmp/prod.env -e DJANGO_DEBUG=1 \
  -v "$PWD/backend:/app" -v resenasprod_media:/app/mediafiles \
  resenas-app:dev sh -c "python manage.py migrate devtools && python manage.py datos_de_desarrollo cargar"
$C exec web python manage.py createsuperuser

# bajar y borrar sus datos
$C down -v
```

---

## 12. Lo que NO se puede probar en local

No es que falle: **necesita infraestructura que aún no existe**.

| Funcionalidad                                         | Qué falta                                      |
| ----------------------------------------------------- | ---------------------------------------------- |
| Recibir el correo de confirmación en una bandeja real | Servidor SMTP + SPF/DKIM/DMARC en el DNS       |
| Certificado TLS automático y HSTS de verdad           | Un dominio real apuntando al host              |
| Respaldo off-site cifrado (restic) y alerta de fallo  | Repositorio restic + `BACKUP_PING_URL`         |
| Errores en Sentry                                     | Un `SENTRY_DSN`                                |
| Despliegue continuo con rollback                      | Registro de contenedores + destino             |
| Publicar el podcast en Apple/Spotify                  | Portada cuadrada ≥1400 px y un dominio público |

Y una que **existe pero está latente por decisión de producto**: no hay forma de **enviar**
un boletín. El sistema capta y confirma suscriptores, pero el camino de envío no se
construyó a propósito (minimización de datos, mientras no haya campaña).
