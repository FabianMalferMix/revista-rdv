# Backlog de la auditoría de código

> **Fuente:** [`docs/auditoria-codigo.md`](auditoria-codigo.md), commit `38fdf03` (2026-10-27), con 113 hallazgos.
> **Decisiones:** C1 a C29, tomadas por el dueño el 2026-10-28; C30, el 2026-10-29, C31 a C33, el 2026-11-04; C34, el 2026-11-05; C35, el 2026-11-11; C36, el 2026-11-10; C37, el 2026-12-14, y C38 a C48, el 2026-12-16. El porqué de cada una está en [`docs/deferidos-y-decisiones.md`](deferidos-y-decisiones.md) §1, y lo diferido, en su §3.
> **Avance:** 174 de 178 tickets cerrados (de los 178: 102 S, 72 M y 4 L). Antes del lanzamiento son imprescindibles 43: los marcados «sí», más B07, que es urgente. B80 se añadió al cerrar la tanda 4, B81 a B84 al cerrar la tanda 5 y B85 al cerrar la tanda 6, por hallazgos que la auditoría no tenía, y B86 a B92 en la tanda 7: B86, por una decisión del dueño en B68; B87, por lo que se vio al hacerla; B88, por lo que se vio en B72; B89 y B90, por la ronda de vistos buenos; B91, por lo que se vio en B77, y B92, por lo que se vio en B78. B93 a B101 se añadieron al cerrar la tanda 7, con lo que el dueño decidió sobre su informe final el 2026-11-19: B93 a B99, por los hallazgos sin ticket, y B100 y B101, por dos de sus preguntas. B102 se añadió el mismo día, porque al registrar D39 se vio que el icono seguía en Syne. B103 y B104 se añadieron al cerrar B93, por dos de sus hallazgos; el tercero entró en B97. Al cerrar B94, B97 sumó otras dos tareas sin sus límites. B105 se añadió al cerrar B101, porque el dueño pidió que la nota del reproductor lleve a la política de cookies. B106 se añadió al cerrar B97, porque el logo de las menciones en prensa no se pinta en ninguna página. B107 se añadió al cerrar B105, porque el mando de la placa tapa el título largo de una carátula. B108 se añadió al cerrar B99, porque ni ruff ni ESLint revisan en el CI las herramientas de `tools/`. B109 se añadió al cerrar B95, porque la editora no puede buscar cuentas en el panel y la autora lee las ajenas en dos listas. B110 se añadió al cerrar B96, porque un registro con archivo y tipo «Video» no suena en producción. B111 a B114 se añadieron el 2026-12-14, por lo que el dueño vio al probar el panel a mano: B111, por dos detalles de las notas editoriales; B112, porque la dirección de lo que ya fue público vuelve a ser editable al despublicarlo (C37); B113, porque borrar una convocatoria deja sus propuestas sin ella y no avisa, y B114, por los textos de Django que no concuerdan en género y número. B115 se añadió al cerrar B114, el 2026-12-15, porque la selección de las listas sigue en masculino y las confirmaciones de borrar arrastran dos erratas de la traducción de Django. B116 y B117 se añadieron el mismo día, por dos PR de Dependabot que no se pueden fusionar tal cual: B116, porque django-ipware 9 declara obsoleto el algoritmo con el que se resuelve la IP del cliente (#345), y B117, porque sentry-sdk 3 quita la lista de claves sobre la que se arma la redacción (#346). B118 se añadió al cerrar B116, porque el bloqueo del panel cuenta cada dirección IPv6 por separado. B119 a B125 se añadieron el 2026-12-16, para llevar al sitio los libros del colectivo (C38 a C48). B126 se añadió el mismo día, porque al armarlos se vio que la guarda de los identificadores en el código no reconoce los de tres cifras. B127 se añadió al cerrar B120, porque a 951 px las listas del panel cortan sus últimas columnas. B128 se añadió al cerrar B127, porque la prueba de selectores no revisa la hoja del libro en el panel. B129 y B130 se añadieron el 2026-12-17, por lo que el dueño vio al probar a mano los seis casos visuales de la guía: B129, porque los números bajo los pliegos de la tirada no le sirven a quien navega, y B130, porque las palabras grandes de los sellos del cierre de la portada no caben y se cortan. B131 se añadió el 2026-12-21, porque el dueño vio en las fichas que la de una persona calla las publicaciones en que participa y enseña como suyo el libro de otra. B132 se añadió el mismo día, porque al poner al día TinyMCE se vio que el editor del panel habla inglés. B133 se añadió al cerrar B132, porque el editor calla cuando un enlace queda roto o una foto no entra, y tiene apagado el corrector ortográfico. B134 se añadió el 2026-12-22, porque un aviso de seguridad contra Pillow, aún sin versión que lo corrija, deja en rojo el CI de todos los PR. B135 a B146 se añadieron el mismo día, por la consulta del dueño sobre cómo maneja el proyecto los errores: que el proyecto diga qué falló y cómo se arregla, y que lo diga en el acto. B147 se añadió con ellos, porque al explorarla se vio que el CI calla un aviso crítico de npm. B148 se añadió el mismo día, porque un aviso de seguridad contra sqlparse, que llega con Django, deja en rojo el CI de todos los PR. B149 a B152 se añadieron al cerrar B144, por lo que se vio al leer las pruebas de las garantías: B149, porque la guarda de las imágenes fijadas deja pasar una imagen sin digest; B150, porque siete pruebas de privacidad o de seguridad pasarían con la garantía rota; B151, porque los permisos de la autora sobre su pieza no se prueban por HTTP en cada estado, y B152, porque tres pruebas copian a mano un dato que tiene su fuente. B153 a B157 se añadieron al cerrar B146, por lo que se vio al catalogar los errores: B153, porque el nombre del adjunto de una propuesta sale en el log y en Sentry cuando su archivo no se puede borrar; B154, porque el aviso de las defensas apagadas sale sin su código fuera de gunicorn; B155, porque la guía de despliegue corre las órdenes de Django con otra imagen; B156, porque una imagen que no se pudo limpiar da un 500 en el panel, y B157, porque si el correo de alta no se pudo encolar, el reintento no lo envía. B158 se añadió el mismo día, porque el aviso del hook del final del turno se repite en cada turno. B159 se añadió al cerrar B152, porque la copia de desarrollo lleva al repositorio el archivo de un campo que no viaja. B160 se añadió al cerrar B156, porque el disco lleno al reescribir una imagen da un 500 sin su código. B161 se añadió al cerrar B157, porque una corrida de checks.py borraba el registro de otra que seguía en marcha. B162 a B165 se añadieron el 2026-12-23, por lo que el dueño decidió sobre los pendientes sin ticket del informe final de la tanda 19: B162, porque si el correo de confirmación nuevo no se pudo encolar, el enlace anterior ya no vale; B163, porque cuatro registros de imágenes llevan el nombre del archivo al log y a Sentry; B164, porque los mensajes de la purga no concuerdan en número, y B165, por tres cabos sueltos de las pruebas. B166 se añadió el mismo día, porque al navegar entre textos y poemas el dueño vio toscas las transiciones de una página a otra. B167 se añadió el 2026-12-29, porque el dueño vio que en la portada los títulos «Poemas» y «Textos» no llevan a su página. B168 se añadió el mismo día, porque al aprobar B167 vio que «Registros» conserva su cabecera propia, con «Todos los registros →» al lado del título. B169 se añadió el mismo día, porque al mirar «Registros» en la portada el dueño vio feas las marcas de corte de las esquinas de cada pliego. B170 se añadió el 2026-12-30, porque sin esas marcas nada decía, al señalar con el ratón un pliego de abajo de la tirada, que pulsarlo lo trae al frente, y el dueño eligió entre cuatro maneras de decirlo. B171 se añadió al cerrar B170, el mismo día, porque con dos pasos seguidos el pliego de la tirada que iba subiendo salta de golpe a su lugar en la pila. B172 a B177 se añadieron el mismo día, porque el dueño pidió que el sitio le dé relevancia a lo literario, con carcaj.cl como referencia, y eligió en un tablero cómo: la obra de la portada como una revista y primero, una portadilla para cada texto, el poema al centro y las listas con las mismas tarjetas. B178 se añadió al cerrar B174, el mismo día, porque entre 1100 y unos 1205 px de ancho el último grupo de enlaces del pie queda bajo el boletín o se sale de su columna.

## Cómo se usa

- **Un ticket, un PR.** Los de tamaño L se hacen por etapas, un PR por etapa, y el ticket dice cuáles son.
- **Antes de empezar, leer en la auditoría las fichas que cita el ticket.** Allí están la evidencia, la recomendación y lo que corrigió la verificación. El ticket solo añade lo que no está en la ficha: el alcance decidido, el orden y cuándo está hecho. Si chocan, manda el ticket, porque recoge las decisiones del dueño.
- **El orden:** las tandas, en orden. Dentro de una tanda se respeta «Depende de», y lo que no depende de nada puede ir en paralelo, en ramas distintas.
- **El lanzamiento:** las tandas 0 a 4 van antes de lanzar. Los tickets con «sí» en «Lanzamiento» no pueden quedar pendientes.
- **Lo visual:** cuando un ticket cambia algo a la vista, o dice «decisión visual», se muestra al dueño antes de fusionar, con alternativas si hay más de una manera. Lo que él apruebe manda.
- **Hecho** quiere decir: el criterio del ticket se cumple, `python3 tools/ci/checks.py` da verde en local y el CI de GitHub Actions está en verde (el arranque de producción tras Caddy y el respaldo solo corren allí).
- **Al cerrar un ticket,** se pone el número del PR en «Estado» y se actualiza el avance. Si una parte del alcance quedó fuera, se dice en el ticket; si se decide no hacerla, va a §3 del registro de decisiones con su motivo.
- **Los identificadores de ticket** van en el título del PR y en el mensaje del commit, nunca en comentarios del código (B02).

## 1. Decisiones

| # | En una línea | Tickets |
| --- | --- | --- |
| C1 | Aún no hay producción: direcciones, identificadores y permisos se corrigen antes de lanzar, sin compatibilidad hacia atrás | B15, B28 |
| C2 | Editor: todo salvo el perfil del sitio y las cuentas. Autor: sus textos y poemas; añade obras al catálogo, no las edita | B15, B16 |
| C3 | Identificadores nuevos en inglés; castellano en los textos visibles y en el vocabulario del diseño | B02, B77 y todo ticket que cree nombres |
| C4 | La copia de desarrollo lleva solo lo público, con nombres ficticios; el historial de git no se reescribe | B07, B64 |
| C5 | `/articulo/<slug>/` pasa a `/texto/<slug>/`; desde el lanzamiento, las rutas públicas son permanentes | B02, B28 |
| C6 | El slug se congela al publicar | B02, B28 |
| C7 | Audio hasta 50 MB, PDF hasta 20 MB, imágenes hasta 12 MB (JPEG, PNG o WebP); los vídeos, solo por enlace | B08, B33 |
| C8 | Sentry y un monitor externo; la redacción, probada antes de definir el DSN | B30, B31, B32 |
| C9 | Campo «Transcripción» en los registros, con aviso en el panel | B51 |
| C10 | Vista previa, «Desprogramar» y «Reabrir» en el flujo editorial | B17, B18 |
| C11 | Fuera los campos sin efecto; se conecta la imagen para compartir del texto | B25 |
| C12 | Fichas de obra, editorial y autor de libro solo con algo publicado detrás | B14 |
| C13 | El original de cada imagen se reescribe sin metadatos, o se rechaza | B08 |
| C14 | El consentimiento y el estado de los envíos no se editan a mano en el panel | B39 |
| C15 | La bitácora editorial guarda título y actor, y es inmutable | B48 |
| C16 | Lo despublicado deja de servirse | B37 |
| C17 | Con Redis caído, las vistas limitadas siguen cerradas, con un mensaje veraz | B36 |
| C18 | `SITE_URL` fijo, sin `www` | B29 |
| C19 | Un servicio `release` migra antes de arrancar | B06 |
| C20 | restic sobre los volúmenes, con la restauración probada | B05 |
| C21 | La galería, paginada | B76 |
| C22 | «Las voces» sin control de pausa; solo se corrige lo del lector de pantalla | B54 |
| C23 | Reabre el FTS por trigger: configuración sin tildes y un solo plegado de acentos | B50 |
| C24 | Reabre qa-21: la redacción de Sentry se prueba | B31 |
| C25 | Reabre `CACHES`: la caché, en un Redis aparte | B36 |
| C26 | Modifica D16 del rediseño: fuera el panel para navegadores sin `:has()` | B72 |
| C27 | Reabre en parte #33: prueba de humo en navegador y axe en el CI | B11, B55 |
| C28 | Reabre la extracción de `SiteProfile` como una app del sitio, por etapas | B67 |
| C29 | «CD real» sigue diferido, con la premisa corregida | B41 |
| C30 | Hasta el lanzamiento, un cambio de esquema puede ir en un solo paso; desde el lanzamiento, siempre en dos | B25 |
| C31 | Las descargas en PDF tienen dirección fija: `/dossier.pdf` y `/publicacion/<slug>.pdf` | B81 |
| C32 | El epígrafe de los poemas, con la dedicatoria, entra en la búsqueda con el peso del cuerpo (D) | B82 |
| C33 | TinyMCE se queda en 7.9.3; el paso a la 8, o a otro editor, es un ticket propio | B84 |
| C34 | Las imágenes de otro sitio en el HTML de autor se admiten copiadas al sitio; mientras no haya copia, se quitan | B68, B86 |
| C35 | En una vista previa, lo que no tiene página pública se nombra sin enlace | B90 |
| C36 | TinyMCE pasa a la 8 y se usa bajo la GPL v2 o posterior (`license_key: 'gpl'`) | B84 |
| C37 | La dirección queda fija desde la primera publicación, aunque la pieza se despublique o se archive. Reabre C6 | B112 |
| C38 | Un libro se lee en el sitio y es siempre una publicación del catálogo: su página es la de la publicación, con el índice | B119, B123 |
| C39 | El equipo abre la ficha del catálogo, y la autora arma el libro entre las publicaciones en que participa. Amplía C2 | B120 |
| C40 | El libro sigue el flujo editorial, y sus acciones arrastran a sus piezas | B120, B122 |
| C41 | Las piezas de un libro son poemas y textos, con libro, parte y posición, y se cargan por partes desde el panel | B119, B120, B121 |
| C42 | Una pieza de un libro se ve solo si están publicados ella, su libro y su publicación; el libro se publica entero, por partes o una selección | B119, B122, B123 |
| C43 | Para llevar una pieza a otro libro, se duplica | B125 |
| C44 | El libro de una pieza queda fijo desde su primera publicación | B119, B125 |
| C45 | La dedicatoria, los epígrafes y el colofón son del libro; cada parte tiene título y epígrafe; el prólogo y las notas son textos con su firma | B119, B123 |
| C46 | Una pieza por página, con anterior y siguiente en el orden del libro; la página de la publicación, con el índice y el aviso de muestra | B123 |
| C47 | Las piezas de un libro salen siempre donde se busca, y en las listas por fecha solo con la casilla; fuera del libro, con su nombre | B119, B124 |
| C48 | Un poema sin título lleva su número como título, y la dirección de una pieza de libro empieza por la de la publicación | B120, B123, B124, B125 |

**Decisiones visuales de los tickets.** La de los sellos de «Prensa y gestión» (B55) la tomó el dueño el 2026-11-04: la palabra pequeña de los sellos azules, en el azul hundido. La de la navegación (B73) la aprobó el 2026-11-11: Prensa y Aliados van en «Prensa y gestión», la sub-fila de cada índice es la de su grupo, Agenda va antes que Trayectoria y Registros antes que Publicaciones (D35, en `docs/deferidos-y-decisiones.md` §1).

## 2. Plan

**Tanda 0 — Preparar el terreno**

| Ticket | Qué | Depende de | Tamaño | Lanzamiento | Estado |
| --- | --- | --- | --- | --- | --- |
| B01 | Retirar las auditorías anteriores sin dejar referencias colgadas | — | S | no | hecho (#172) |
| B02 | Reglas de trabajo para los agentes | — | S | no | hecho (#173) |
| B03 | Guardas baratas en el CI | — | S | no | hecho (#174) |

**Tanda 1 — Lo que puede causar daño**

| Ticket | Qué | Depende de | Tamaño | Lanzamiento | Estado |
| --- | --- | --- | --- | --- | --- |
| B04 | El respaldo falla en voz alta | — | S | sí | hecho (#177) |
| B05 | Restauración probada de punta a punta | B04 | M | sí | hecho (#178) |
| B06 | El despliegue migra antes de arrancar | — | M | sí | hecho (#179) |
| B07 | La copia de desarrollo solo lleva lo público | — | M | urgente | hecho (#176) |
| B08 | Las fotos no publican su ubicación | — | M | sí | hecho (#180) |
| B09 | Comentarios y documentos que afirman lo falso | B07 | S | no | hecho (#182) |
| B10 | Un registro publicado no enseña su evento oculto | — | S | sí | hecho (#181) |

**Tanda 2 — Red de pruebas y reglas de dominio con una sola fuente**

| Ticket | Qué | Depende de | Tamaño | Lanzamiento | Estado |
| --- | --- | --- | --- | --- | --- |
| B11 | Navegador en el CI: prueba de humo | — | M | no | hecho (#183) |
| B12 | Matriz de pruebas del flujo editorial y de la visibilidad | — | M | sí | hecho (#186) |
| B13 | «Publicado», definido en un solo lugar | B12 | M | sí | hecho (#187) |
| B14 | Fichas secundarias solo si algo publicado las respalda | B13 | M | sí | hecho (#188) |
| B15 | Roles declarados y sincronizados | B06 | M | sí | hecho (#189) |
| B16 | Permisos de Django en el flujo y en los envíos | B15 | S | sí | hecho (#190) |
| B17 | Una sola forma de publicar y un flujo sin puertas laterales | B12 | M | sí | hecho (#191) |
| B18 | Vista previa para el equipo | B13, B15 | M | no | hecho (#192) |

**Tanda 3 — Correcciones pequeñas con efecto visible**

| Ticket | Qué | Depende de | Tamaño | Lanzamiento | Estado |
| --- | --- | --- | --- | --- | --- |
| B19 | Las firmas salen en el orden de la coautoría | — | S | sí | hecho (#194) |
| B20 | La búsqueda ordena por relevancia | — | S | sí | hecho (#195) |
| B21 | El poema destacado conserva sus versos | — | S | no | hecho (#196) |
| B22 | Las páginas legales no se rompen desde el panel | — | S | sí | hecho (#197, #200) |
| B23 | `[hidden]` en una sola regla | B11 | S | no | hecho (#198) |
| B24 | Dos fallos de la capa HTTP: HEAD y `next` | — | S | no | hecho (#199) |
| B25 | Campos sin efecto fuera e imagen para compartir conectada | — | S | no | hecho (#201) |
| B26 | Medidas de la portada: lo que hoy falla | B11 | S | no | hecho (#203) |

**Tanda 4 — Antes de lanzar: configuración, identidad pública y canales**

| Ticket | Qué | Depende de | Tamaño | Lanzamiento | Estado |
| --- | --- | --- | --- | --- | --- |
| B27 | Variables de entorno sin ambigüedad | — | M | sí | hecho (#205) |
| B28 | Direcciones e identificadores permanentes | — | M | sí | hecho (#206) |
| B29 | Un origen fijo para las URL absolutas | B27 | M | sí | hecho (#207) |
| B30 | Logs con formato y redacción en todos los procesos | — | M | sí | hecho (#208) |
| B31 | Sentry sin datos personales ni secretos | B29, B30 | M | sí | hecho (#209) |
| B32 | Avisos: monitor, latido y errores visibles | B31 | M | sí | hecho (#210) |
| B33 | Límites de subida por ruta y por campo | — | S | sí | hecho (#211) |
| B34 | Antiabuso del panel | — | S | sí | hecho (#212) |
| B35 | Plazos y procesos acotados | B06 | S | sí | hecho (#213) |
| B36 | Redis: la caché, aparte del broker | B27 | M | sí | hecho (#214) |
| B37 | Lo despublicado deja de servirse | B13 | M | sí | hecho (#215) |
| B38 | Ciclo de vida del suscriptor y de los envíos | — | M | sí | hecho (#216) |
| B39 | El panel respeta el consentimiento y el estado de los envíos | B38 | S | sí | hecho (#217) |
| B40 | Correo de confirmación fiable y con rastro | B27, B38 | M | sí | hecho (#218) |
| B41 | El CI ensaya lo que se despliega | B06 | M | sí | hecho (#219) |

**Tanda 5 — Robustez de archivos, imágenes y datos**

| Ticket | Qué | Depende de | Tamaño | Lanzamiento | Estado |
| --- | --- | --- | --- | --- | --- |
| B80 | El log no cita las direcciones de correo | B30 | S | sí | hecho (#220) |
| B42 | Los archivos se borran después de confirmar | B08 | S | no | hecho (#221) |
| B43 | Un solo servicio de imágenes | B42 | M | no | hecho (#222) |
| B44 | Registro de derivados | B43 | M | no | hecho (#223) |
| B45 | Metapruebas de completitud | — | S | no | hecho (#224) |
| B46 | Lo publicado no se pierde al borrar | — | M | no | hecho (#225) |
| B47 | Comandos de mantenimiento que avisan | — | S | no | hecho (#226) |
| B48 | Bitácora editorial que sobrevive | B17 | M | no | hecho (#227) |
| B49 | El HTML de autor se sanea a la salida | — | S | no | hecho (#228) |
| B50 | Búsqueda: una regla de acentos y tipos declarados | B20 | M | no | hecho (#229) |
| B51 | Transcripción de los registros | — | S | no | hecho (#230) |
| B52 | TinyMCE con la versión en la ruta y lo vendorizado con radar | — | M | no | hecho (#231) |
| B81 | Las descargas en PDF tienen dirección fija | B42 | S | sí | hecho (#237) |
| B82 | El epígrafe se encuentra en la búsqueda | B50 | S | no | hecho (#238) |
| B83 | Las notas ajenas se ven bloqueadas | B48 | S | no | hecho (#239) |

**Tanda 6 — Pruebas y herramientas que vigilan**

| Ticket | Qué | Depende de | Tamaño | Lanzamiento | Estado |
| --- | --- | --- | --- | --- | --- |
| B53 | Mejora progresiva que falla bien | B11 | S | no | hecho (#241) |
| B54 | Anuncios y foco en los componentes con JS | B11 | M | no | hecho (#242) |
| B55 | Contraste de los sellos y axe en el CI | B11 | M | no | hecho (#243) |
| B56 | Formularios públicos de un solo origen y accesibles | — | M | no | hecho (#244) |
| B57 | Configuración de pruebas explícita | — | M | no | hecho (#245) |
| B58 | Un analizador de CSS para las pruebas | — | M | no | hecho (#246) |
| B59 | Selectores muertos | B58 | M | no | hecho (#247) |
| B60 | Migraciones de datos con prueba | — | M | no | hecho (#248) |
| B61 | Higiene de la suite | — | M | no | hecho (#249) |
| B62 | Herramientas de medición que no dan por bueno un error | — | S | no | hecho (#250) |
| B63 | Herramientas de desarrollo en su propia app | B07 | M | no | hecho (#251) |
| B64 | Un solo camino para poblar desarrollo | B63 | M | no | hecho (#252) |
| B65 | Higiene del repositorio | — | S | no | hecho (#253) |

**Tanda 7 — Orden interno**

| Ticket | Qué | Depende de | Tamaño | Lanzamiento | Estado |
| --- | --- | --- | --- | --- | --- |
| B66 | Contratos de entidad completos | — | M | no | hecho (#256) |
| B67 | La app del sitio, por etapas | B15 | L | no | hecho (#258, #259) |
| B68 | Una política de contenido y una tabla de proveedores | — | S | no | hecho (#260) |
| B69 | La composición visual sale de las vistas | B26 | M | no | hecho (#265) |
| B70 | Parciales con contrato y filas sin N+1 | B13 | M | no | hecho (#267) |
| B71 | Recetas de plantilla compartidas | B25, B29 | M | no | hecho (#268) |
| B72 | La cascada de site.css en capas | B11, B58 | L | no | hecho (#269, #271, #272) |
| B73 | Navegación de una sola fuente | — | S | no | hecho (#273) |
| B74 | Guiones con un módulo común | B11 | S | no | hecho (#274) |
| B75 | Convenciones HTTP | — | S | no | hecho (#275) |
| B76 | Rendimiento menor | — | M | no | hecho (#276) |
| B77 | Nombres trampa y rótulos completos | — | S | no | hecho (#277) |
| B78 | Comentarios que dicen el presente | B03 | L | no | hecho (#286, #287, #288, #289, #291, #292, #293) |
| B79 | La suite, por componente | B61 | L | no | hecho (etapa 1: #296; etapa 2: #297; etapa 3: #300; etapa 4: #301; etapa 5: #303; etapa 6: #304; etapa 7: #305) |
| B84 | TinyMCE 8 u otro editor | B52 | M | no | hecho (#298) |
| B85 | La búsqueda recorta la consulta por palabras | — | S | no | hecho (#257) |
| B86 | Las imágenes de otro sitio se copian al guardar | B68 | M | no | hecho (#302) |
| B87 | Los enlaces de YouTube en todas sus formas | B68 | S | no | hecho (#299) |
| B88 | La cápsula que se abre con el teclado busca con todo su ancho | B72 (etapa 1) | S | no | hecho (#270) |
| B89 | Cuatro detalles a la vista | B72 | S | no | hecho (#283) |
| B90 | La vista previa no enlaza a lo que no se ve | B71 | S | no | hecho (#284) |
| B91 | Cuatro detalles del panel | B77 | S | no | hecho (#285) |
| B92 | El reproductor de YouTube y Vimeo suena con un solo clic | — | S | sí | hecho (#290) |

**Tanda 8 — Lo que dejó la tanda 7**

| Ticket | Qué | Depende de | Tamaño | Lanzamiento | Estado |
| --- | --- | --- | --- | --- | --- |
| B93 | Garantías con su prueba | — | M | sí | hecho (#310) |
| B94 | El correo del boletín | — | S | sí | hecho (#312) |
| B95 | El panel en castellano, segunda vuelta | B91 | S | no | hecho (#327) |
| B96 | La suite, segunda vuelta | B79 | M | no | hecho (#341) |
| B97 | Las reglas 1, 2, 6 y 9 en el código | — | M | no | hecho (#318) |
| B98 | Imágenes y medidas | B76, B86 | M | no | hecho (#340) |
| B99 | Diez detalles de las herramientas | B93 | S | no | hecho (#325) |
| B100 | Los huecos de la agenda y del dossier, a 64 px | — | S | no | hecho (#324) |
| B101 | Las páginas legales nombran los reproductores | B92 | S | sí | hecho (#316) |
| B102 | El icono, en la letra de titulares | — | S | no | hecho (#323) |
| B103 | Los handlers de Django, con el filtro de redacción | — | S | sí | hecho (#314) |
| B104 | El respaldo, con las capacidades justas | — | S | no | hecho (#322) |
| B105 | La nota del reproductor enlaza a la política de cookies | B101 | S | no | hecho (#320) |
| B106 | El logo de la prensa | — | S | no | hecho (#338) |
| B107 | El título de la carátula, sin nada encima | — | S | no | hecho (#337) |
| B108 | Las herramientas, revisadas por ruff y ESLint | — | S | no | hecho (#339) |
| B109 | El panel, tercera vuelta | B95 | S | no | hecho (#336) |
| B110 | El archivo de un registro, siempre audio | — | S | sí | hecho (#343) |

**Tanda 9 — Lo que dejó la prueba del panel**

| Ticket | Qué | Depende de | Tamaño | Lanzamiento | Estado |
| --- | --- | --- | --- | --- | --- |
| B111 | Las notas editoriales, en la ficha de solo lectura y en el «Histórico» | — | S | no | hecho (#350) |
| B112 | La dirección, fija desde la primera publicación | — | M | sí | hecho (#349) |
| B113 | Borrar una convocatoria avisa de sus propuestas | — | S | no | hecho (#351) |
| B114 | Los textos del panel concuerdan en género y número | — | M | no | hecho (#352) |
| B115 | La selección de las listas y las confirmaciones de borrar | — | S | no | hecho (#354) |

**Tanda 10 — Dependencias que no se actualizan solas**

| Ticket | Qué | Depende de | Tamaño | Lanzamiento | Estado |
| --- | --- | --- | --- | --- | --- |
| B116 | La IP del cliente, solo la que escribe Caddy | — | S | sí | hecho (#359) |
| B117 | sentry-sdk 3, sin cambiar lo que llega a Sentry | — | M | no | hecho (#361) |

**Tanda 11 — Lo que dejó B116**

| Ticket | Qué | Depende de | Tamaño | Lanzamiento | Estado |
| --- | --- | --- | --- | --- | --- |
| B118 | El bloqueo del panel agrupa las IPv6 por /64 | B116 | S | sí | hecho (#362) |

**Tanda 12 — Los libros en el sitio**

| Ticket | Qué | Depende de | Tamaño | Lanzamiento | Estado |
| --- | --- | --- | --- | --- | --- |
| B119 | El libro: el modelo y su regla de visibilidad | B126 | M | no | hecho (#367) |
| B120 | La autora arma su libro en el panel | B119 | M | no | hecho (#368) |
| B121 | El índice del libro en el panel | B120 | S | no | hecho (#371) |
| B122 | La revisión del libro | B120 | M | no | hecho (#372) |
| B123 | La página del libro y la lectura en orden | B119 | M | no | hecho (#370) |
| B124 | El nombre del libro, fuera del libro | B123 | S | no | hecho (#374) |
| B125 | «Duplicar en un libro…» | B121 | S | no | hecho (#373) |
| B126 | La guarda de identificadores reconoce los de tres cifras | — | S | no | hecho (#366) |

**Tanda 13 — Lo que dejó B120**

| Ticket | Qué | Depende de | Tamaño | Lanzamiento | Estado |
| --- | --- | --- | --- | --- | --- |
| B127 | Las listas del panel caben a 951 px | — | M | no | hecho (#375) |

**Tanda 14 — Lo que dejó B127**

| Ticket | Qué | Depende de | Tamaño | Lanzamiento | Estado |
| --- | --- | --- | --- | --- | --- |
| B128 | La hoja del libro en el panel, en la prueba de selectores | — | S | no | hecho (#377) |

**Tanda 15 — Lo que dejó la prueba de los seis casos visuales**

| Ticket | Qué | Depende de | Tamaño | Lanzamiento | Estado |
| --- | --- | --- | --- | --- | --- |
| B129 | La tirada, sin los números bajo los pliegos | — | S | no | hecho (#380) |
| B130 | Las palabras de los sellos del cierre, enteras | — | M | no | hecho (#381) |

**Tanda 16 — Las publicaciones en la ficha de una persona**

| Ticket | Qué | Depende de | Tamaño | Lanzamiento | Estado |
| --- | --- | --- | --- | --- | --- |
| B131 | Las publicaciones, en la ficha de cada persona | — | M | no | hecho (#387) |

**Tanda 17 — El editor del panel**

| Ticket | Qué | Depende de | Tamaño | Lanzamiento | Estado |
| --- | --- | --- | --- | --- | --- |
| B132 | El editor del panel, en castellano | — | S | no | hecho (#389) |
| B133 | El editor del panel completa los enlaces, avisa de las fotos y subraya las faltas | B132 | S | no | hecho (#390) |

**Tanda 18 — Un aviso de seguridad sin versión que lo corrija**

| Ticket | Qué | Depende de | Tamaño | Lanzamiento | Estado |
| --- | --- | --- | --- | --- | --- |
| B134 | pip-audit deja pasar el aviso de `ImageMath` mientras Pillow sea la 13.0.0 | — | S | no | hecho (#391) |

**Tanda 19 — Errores que enseñan el arreglo**

| Ticket | Qué | Depende de | Tamaño | Lanzamiento | Estado |
| --- | --- | --- | --- | --- | --- |
| B135 | Los mensajes de error dicen qué falló, qué protege y cómo se arregla | — | S | no | hecho (#393) |
| B136 | Las guardas del CI, en guiones que también corren en local | B135 | S | no | hecho (#394) |
| B137 | Un comando corre en local lo que corre el CI | B136 | M | no | hecho (#395) |
| B138 | Lo aprendido al fallar el CI, dentro del repositorio | B137 | S | no | hecho (#396) |
| B139 | Los hooks de Claude Code revisan cada edición y el final del turno | B137 | M | no | hecho (#402) |
| B140 | El CI dice en qué archivo y línea falló, y un guion lo trae | B135 | M | no | hecho (#403) |
| B141 | La prueba de humo repite una comprobación sola | B135 | S | no | hecho (#399) |
| B142 | Los pasos del arranque de producción y del respaldo, ensayados en local | B140 | M | no | hecho (#405) |
| B143 | Cada prueba nueva dice qué vigila | B135 | S | no | hecho (#404) |
| B144 | Las pruebas de las garantías dicen qué protegen | B143 | M | no | hecho (#406) |
| B145 | Códigos estables para los avisos y errores de operación | B135 | M | no | hecho (#401) |
| B146 | El catálogo de los errores de operación | B145 | S | no | hecho (#408) |
| B147 | Los avisos de seguridad de npm detienen el CI, como los de pip | B136 | S | no | hecho (#398) |
| B148 | sqlparse pasa a la 0.6.1, que corrige un aviso de seguridad | — | S | no | hecho (#400) |
| B149 | La guarda de las imágenes fijadas deja pasar una imagen sin digest | B144 | S | no | hecho (#407) |
| B150 | Las pruebas de privacidad que pasarían con la garantía rota | B144 | S | no | hecho (#409) |
| B151 | Los permisos de la autora sobre su pieza, por HTTP en cada estado | B144 | S | no | hecho (#410) |
| B152 | Las pruebas que copian a mano un dato que tiene su fuente | B144 | S | no | hecho (#411) |
| B153 | El nombre de un adjunto sale en el log si su archivo no se puede borrar | — | M | sí | hecho (#417) |
| B154 | El aviso de las defensas apagadas sale sin su código fuera de gunicorn | — | S | no | hecho (#414) |
| B155 | La guía de despliegue corre las órdenes de Django con otra imagen | B142 | S | sí | hecho (#413) |
| B156 | La imagen que no se pudo limpiar da un 500 en el panel | — | S | no | hecho (#415) |
| B157 | Si el correo de alta no se pudo encolar, reintentar antes de diez minutos no envía nada | — | S | no | hecho (#416) |
| B158 | El aviso del hook del final del turno se repite en cada turno | — | S | no | hecho (#412) |
| B159 | La copia de desarrollo lleva al repositorio el archivo de un campo que no viaja | — | S | no | hecho (#418) |
| B160 | El disco lleno al reescribir una imagen da un 500 sin su código | B156 | S | no | hecho (#419) |
| B161 | Una corrida de checks.py borra el registro de otra que sigue en marcha | — | S | no | hecho (#420) |

**Tanda 20 — Lo que dejó la tanda 19**

| Ticket | Qué | Depende de | Tamaño | Lanzamiento | Estado |
| --- | --- | --- | --- | --- | --- |
| B162 | Si el correo de confirmación nuevo no se pudo encolar, el enlace anterior ya no vale | — | S | no | hecho (#422) |
| B163 | Cuatro registros de imágenes llevan el nombre del archivo al log y a Sentry | — | S | no | hecho (#423) |
| B164 | Los mensajes de la purga no concuerdan en número | — | S | no | hecho (#424) |
| B165 | Tres cabos sueltos de las pruebas: los almacenamientos que quedan cambiados, el orden del catálogo y una fixture repetida | — | S | no | hecho (#425) |

**Tanda 21 — Pasar de una lectura a otra**

| Ticket | Qué | Depende de | Tamaño | Lanzamiento | Estado |
| --- | --- | --- | --- | --- | --- |
| B166 | Pasar de una lectura a otra, sin el corte seco | — | M | no | hecho (#427) |

**Tanda 22 — Los títulos de sección que llevan a su página**

| Ticket | Qué | Depende de | Tamaño | Lanzamiento | Estado |
| --- | --- | --- | --- | --- | --- |
| B167 | Los títulos de sección de la portada llevan a su página | — | S | no | hecho (#431) |

**Tanda 23 — Lo que dejó B167**

| Ticket | Qué | Depende de | Tamaño | Lanzamiento | Estado |
| --- | --- | --- | --- | --- | --- |
| B168 | «Registros», en la portada, como las demás secciones | B167 | S | no | hecho (#434) |

**Tanda 24 — La tirada, sin marcas de corte**

| Ticket | Qué | Depende de | Tamaño | Lanzamiento | Estado |
| --- | --- | --- | --- | --- | --- |
| B169 | La tirada, sin marcas de corte | — | S | no | hecho (#436) |

**Tanda 25 — El pliego de abajo se asoma**

| Ticket | Qué | Depende de | Tamaño | Lanzamiento | Estado |
| --- | --- | --- | --- | --- | --- |
| B170 | El pliego de abajo se asoma al señalarlo | B169 | S | no | hecho (#438) |

**Tanda 26 — Lo que dejó B170**

| Ticket | Qué | Depende de | Tamaño | Lanzamiento | Estado |
| --- | --- | --- | --- | --- | --- |
| B171 | Dos pasos seguidos en la tirada, sin saltos | — | S | no | pendiente |

**Tanda 27 — Los textos al frente**

| Ticket | Qué | Depende de | Tamaño | Lanzamiento | Estado |
| --- | --- | --- | --- | --- | --- |
| B172 | «La obra», como una revista: tarjetas y cuartillas | — | M | no | hecho (#442) |
| B173 | «La obra», primero | B172 | S | no | hecho (#443) |
| B174 | Las listas de textos y de poemas, con tarjetas y cuartillas | B172 | M | no | hecho (#444) |
| B175 | La portadilla de un texto | — | M | no | pendiente |
| B176 | El poema al centro | B175 | M | no | pendiente |
| B177 | Quién escribe y Seguir leyendo, al final de un texto y de un poema | B172, B175 y B176 | M | no | pendiente |

**Tanda 28 — Lo que dejó B174**

| Ticket | Qué | Depende de | Tamaño | Lanzamiento | Estado |
| --- | --- | --- | --- | --- | --- |
| B178 | El pie, en una fila solo donde caben sus grupos | — | S | no | hecho (#445) |

## 3. Tickets

### Tanda 0 — Preparar el terreno

#### B01 · Retirar las auditorías anteriores sin dejar referencias colgadas

**Hallazgos:** AGE-3 (referencias a documentos retirados), HER-7 (las 15 menciones), HER-8 (documento personal) · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Alcance.** El 2026-10-27 se retiraron de `docs/` once documentos de auditorías y planes anteriores; el borrado está preparado, sin commit. Reapuntar o quitar sus referencias:

- `README.md` (líneas 155, 167 y 169) y `CONTRIBUTING.md:87`;
- `tools/ux/README.md` (3, 4, 56 y 93) y `tools/ux/preparar-entorno.sh` (3 y 148);
- el docstring de `backend/tests/test_css_sistema.py:4`;
- en `docs/deferidos-y-decisiones.md`, el encabezado, la nota de la tabla D1–D14 y la del cierre del rediseño;
- `docs/guia-pruebas-manuales.md:174`, `docs/retomar-barrido.md` y `docs/arquitectura-contenidos.md:30`. `docs/tarea-identidad-del-sitio.md` no tenía ninguna.

Donde la referencia aporte algo, remitir a `git show 38fdf03:docs/<archivo>`; si no, quitarla. Añadir `docs/Sesión 00 Bootcamp Odoo.md` a `.git/info/exclude`: es local, y el archivo no se mueve. Hacer el commit del borrado junto con la auditoría, este backlog y los cambios del registro de decisiones, nombrando cada archivo: nunca `git add docs/`.

**Hecho cuando.**

- Ninguna referencia a los once documentos apunta a un archivo que no existe: fuera de la auditoría y de este backlog, solo aparecen en párrafos que remiten a `git show 38fdf03:`.
- `git status` no muestra el documento personal.

#### B02 · Reglas de trabajo para los agentes

**Hallazgos:** ARQ-6, MAN-1, AGE-3, PRU-2, COM-12 (la regla de cada una) · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** C3, C5, C6

**Alcance.** Un `CLAUDE.md` en la raíz, corto (unas 60 líneas, porque se carga en cada sesión), con las once convenciones de la sección 6.2 de la auditoría ajustadas a las decisiones: el idioma de C3, las direcciones permanentes de C5 y C6 y las listas blancas para lo que sale del sistema. Debe decir también:

- los comentarios dicen qué hace el código hoy; la historia va en el commit;
- los identificadores de ticket y de decisión no van en el código;
- los cambios de esquema se hacen en dos pasos (primero añadir, después quitar);
- nunca se hace `git add` de carpetas enteras.

Remite a `CONTRIBUTING.md`, que desarrolla cada regla con un ejemplo del propio código. Además: `.github/pull_request_template.md` con la lista de la sección 6.3 de la auditoría, y la regla de las rutas permanentes como comentario en `config/urls.py`.

**Hecho cuando.**

- `CLAUDE.md`, la plantilla de PR y las reglas de `CONTRIBUTING.md` existen.
- Un PR nuevo muestra la lista de comprobación.

#### B03 · Guardas baratas en el CI

**Hallazgos:** PRU-2 (`node --check`), HER-8 (hooks en el CI), AGE-3 (identificadores de decisión nuevos) · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Alcance.** Tres pasos del CI que protegen el resto del backlog:

- `node --check` de los guiones propios de `backend/static/js/` (fuera de `vendor/`);
- `pre-commit run --all-files`, que incluye `check-added-large-files`;
- una prueba que cuenta, archivo por archivo, los identificadores de decisión o de sesión en el código fuera de las migraciones (`D\d+`, `S-\d+`, «ticket», «hallazgo», «paso N», «Lote»), contra una línea base guardada en el repositorio. Falla si un archivo sube; cuando baja, se actualiza la línea base. B78 la lleva a cero.

**Hecho cuando.** Un PR de prueba, que no se fusiona, pone en rojo el job del CI con tres fallos, uno por cada guarda: un guion con un error de sintaxis, un archivo de 3 MB y un comentario nuevo que cita «D35». Va en un PR aparte para que esos cambios no queden en el historial de `main`.

### Tanda 1 — Lo que puede causar daño

#### B04 · El respaldo falla en voz alta

**Hallazgos:** RES-2 · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** sí · **Decisiones:** —

**Alcance.** La recomendación de RES-2 completa, salvo la parte de `restore.sh`, que va en B05:

- sin `2>/dev/null || echo`;
- el código 1 de GNU tar («file changed as we read it»), tratado aparte;
- un umbral mínimo de archivos o de tamaño para detectar un volumen montado vacío;
- `gzip -t` y `pg_restore --list` antes de declarar éxito;
- escritura en `$DEST.partial`, que pasa a `$DEST` con un archivo `OK` al final;
- rotación y `latest` solo entre respaldos con `OK`.

**Hecho cuando.**

- En el job del CI, un volumen de medios ilegible y un volumen vacío terminan con una salida distinta de 0 y disparan el ping de fallo.
- Un respaldo completo deja su `OK`, y es el único que `restore.sh latest` elige.

#### B05 · Restauración probada de punta a punta

**Hallazgos:** OPE-3, OPE-8 (procedimiento de `docs/respaldos.md`) · **Depende de:** B04 · **Tamaño:** M · **Lanzamiento:** sí · **Decisiones:** C20

**Alcance.** La recomendación de OPE-3, con C20:

- restic respalda los volúmenes directamente, sin tar.gz;
- `restic forget` agrupado por host y etiqueta, con `--prune`, y un `restic check` semanal;
- `restore.sh --from-restic <snapshot|latest>`;
- restauración atómica: `pg_restore --single-transaction --exit-on-error`, verificar los archivos antes de borrar nada, extraer en un directorio nuevo y sustituir al final, con `--db-only` y `--media-only`.

En `docs/respaldos.md`, corregir el procedimiento de restauración (en producción nadie migra al arrancar; ver B06) y documentar la restauración desde restic.

**Hecho cuando.**

- El CI construye `infra/backup/`, respalda contra un repositorio restic local, restaura en una base con el esquema vivo y compara los conteos de filas y de archivos.
- Una restauración que falla a mitad deja la base y los medios como estaban.

#### B06 · El despliegue migra antes de arrancar

**Hallazgos:** OPE-1 · **Depende de:** — · **Tamaño:** M · **Lanzamiento:** sí · **Decisiones:** C19

**Alcance.** La recomendación de OPE-1, con C19:

- un servicio `release` de un solo uso, con la misma imagen, que corre `migrate`, `setup_groups` y `collectstatic` con `restart: "no"`; web, worker y beat dependen de él con `service_completed_successfully`;
- `lock_timeout` en la sesión de `migrate` (RES-7);
- el release corre también en desarrollo (con el código montado y sin `collectstatic`), así que `entrypoint.sh` ya no hace falta y se retira, y con él `DJANGO_SKIP_MIGRATE` y `DJANGO_COLLECTSTATIC` (el primero era configuración muerta en worker y beat). Los pasos del release están en un solo guion, `backend/release.sh`, que usan el compose y el CI;
- la imagen etiquetada con el commit (`APP_VERSION`) y el rollback documentado;
- el smoke del CI, en el mismo orden que producción.

Reescribir el redespliegue de `docs/despliegue.md` y la cabecera de `docker-compose.prod.yml`.

**Hecho cuando.**

- En el CI, `up -d` sobre una base con una migración pendiente la aplica antes de que web responda.
- Si `migrate` falla, web, worker y beat no arrancan.

#### B07 · La copia de desarrollo solo lleva lo público

**Hallazgos:** HER-1, HER-2 (nombres reales en las siembras), ARQ-7 (docstring de la exportación) · **Depende de:** — · **Tamaño:** M · **Lanzamiento:** urgente · **Decisiones:** C4

Urgente porque la copia ya está en el repositorio público.

**Alcance.** La recomendación de HER-1 (puntos 1 a 6), con C4:

- un filtro por fila, con una lista explícita `DEMO_UNPUBLISHED` de las piezas de demostración del flujo editorial que se conservan;
- solo los medios que usa alguna fila exportada;
- una guarda que no depende de `DEBUG`: una fila centinela que crean `cargar` y las siembras;
- una lista blanca por campo, que falla con un campo sin clasificar;
- cada archivo, leído con el almacén de su campo;
- escritura en una carpeta temporal, que sustituye a la anterior al final.

En `seed_demo` y en la base de desarrollo, nombres ficticios evidentes en lugar de los medios, fondos, librerías y editoriales reales: hoy El Mercurio de Valparaíso y Radio Universidad, con citas inventadas, y el Fondo Nacional de Fomento del Libro, Casa del Libro y Editorial Overol como aliados. Corregir el docstring y el README, y regenerar `datos.json`. El historial de git no se reescribe (C4).

**Hecho cuando.**

- Una prueba falla si `datos.json` trae filas no públicas fuera de la lista o un campo sin clasificar.
- `exportar` se niega en una base sin la centinela.
- Ninguno de esos cinco nombres aparece en `backend/datos_de_desarrollo/` ni en las siembras.

#### B08 · Las fotos no publican su ubicación

**Hallazgos:** RES-1, RES-8 (lo barato) · **Depende de:** — · **Tamaño:** M · **Lanzamiento:** sí · **Decisiones:** C7, C13

**Alcance.** La recomendación de RES-1 (puntos 1 a 6), con C7 y C13:

- solo JPEG, PNG y WebP, comprobando el formato real y no solo la extensión;
- el original se reescribe siempre al subirlo; si no se puede, la subida se rechaza con un mensaje que pide volver a exportar la imagen;
- un `logger` del módulo que registra el pk y el nombre del archivo;
- el fallo no se guarda en la caché, y el comando cuenta los fallos y sale con un código distinto de 0.

De RES-8: `Image.MAX_IMAGE_PIXELS` a 40 MP en `MediaConfig.ready()`, y las dimensiones validadas en el formulario leyendo solo la cabecera. Reprocesar con el comando las imágenes que ya hay en desarrollo.

**Hecho cuando.** Con un JPEG truncado con GPS, un AVIF con GPS, un JPEG con la ubicación solo en XMP y una imagen de 50 MP, ninguno queda publicado con ubicación, y los que no se admiten se rechazan con el mensaje.

#### B09 · Comentarios y documentos que afirman lo falso

**Hallazgos:** TAR-1 (punto 1), SEG-2, ARQ-7, AGE-3 (afirmaciones falsas), OPE-8 (textos del README) · **Depende de:** B07 · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Alcance.** Corregir las afirmaciones que enumeran las fichas:

- los cuatro comentarios de Celery y la prueba de `test_resilience.py` (TAR-1);
- las cinco de SEG-2, más el comentario caducado de `backend/tests/test_security_uploads.py:28-30`;
- las siete de ARQ-7;
- las cinco de AGE-3: los contrastes escritos a mano en `site.css` se borran, porque ya los calcula `test_contraste_paleta`, y la cifra de D33 en el registro de decisiones se corrige;
- las del README que cita OPE-8: WhiteNoise, `infra/nginx/` y el redespliegue sin `setup_groups`.

Reescribir la «Estructura» del README a partir de `INSTALLED_APPS`, con una prueba que compare las dos listas. Fijar con una prueba las decisiones deliberadas que un agente podría «arreglar», por ejemplo la baja en un clic con `Client(enforce_csrf_checks=True)`.

**Hecho cuando.**

- Ninguna de esas afirmaciones sigue en el código, en el README ni en el registro.
- La prueba del README falla si se instala una app sin documentarla.

#### B10 · Un registro publicado no enseña su evento oculto

**Hallazgos:** AGE-1 (punto 2) · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** sí · **Decisiones:** C3

**Alcance.** Una propiedad `Recording.public_event`, usada en las cinco salidas de `Recording.event`, y lo mismo para las demás claves foráneas hacia algo publicable que señala la ficha. La tirada precarga solo las fotos de los eventos publicados.

**Hecho cuando.** Con un registro publicado cuyo evento está oculto, ninguna página, feed ni JSON-LD contiene el texto marcador del evento.

### Tanda 2 — Red de pruebas y reglas de dominio con una sola fuente

#### B11 · Navegador en el CI: prueba de humo

**Hallazgos:** PRU-2 (navegador), FRO-10 (ESLint mínimo) · **Depende de:** — · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** C27

**Alcance.** Un job que levanta el stack de pruebas con los datos de desarrollo y corre, con el playwright-core que ya trae `tools/ux/`, de 10 a 15 comprobaciones a 951 y a 375 px. Cada una falla ante cualquier error de página o de consola:

- enlaces de la barra de 44 px o más;
- sin desbordamiento horizontal;
- el iframe del reproductor aparece solo tras pulsar;
- el estante cambia de libro con el teclado;
- la tirada responde;
- el menú abre y cierra.

Además, un ESLint mínimo que fija un dialecto para `backend/static/js/`. Es la red de los tickets de interfaz que siguen.

**Hecho cuando.** Romper a propósito un guion (por ejemplo, un selector inexistente en `registros.js`) pone el job en rojo.

#### B12 · Matriz de pruebas del flujo editorial y de la visibilidad

**Hallazgos:** PRU-1 (puntos 1 a 3) · **Depende de:** — · **Tamaño:** M · **Lanzamiento:** sí · **Decisiones:** —

**Alcance.** La recomendación de PRU-1, puntos 1 a 3:

- una prueba parametrizada sobre `TRANSITIONS`: origen válido y destino, un rol permitido y uno denegado, y la entrada en la bitácora;
- una matriz con cada estado no público de Article y Poem contra cada superficie (portada, índices, ficha con 404, búsqueda, RSS, sitemap, ficha de integrante, colección, reseñas de obra o editorial), con un control publicado en la misma prueba;
- lo mismo con `published=False` para eventos, registros (incluido el feed de pódcast), publicaciones y páginas.

Va antes de B13: primero la red y después centralizar el filtro.

**Hecho cuando.** Quitar a propósito el filtro de cualquier superficie hace fallar la matriz. Se comprueba en el PR con una mutación que se revierte.

#### B13 · «Publicado», definido en un solo lugar

**Hallazgos:** AGE-1 (puntos 1, 3, 4 y 5), ARQ-6 (consultas reutilizables) · **Depende de:** B12 · **Tamaño:** M · **Lanzamiento:** sí · **Decisiones:** C3

**Alcance.** La recomendación de AGE-1, con nombres en inglés (C3):

- `EditorialQuerySet.published()` para las piezas editoriales y `PublishableQuerySet.published()` para los booleanos (en Partner, sobre `active`), montados como manager para que funcionen también desde las relaciones;
- `upcoming`, `past`, `members` y `open_now`, como métodos de QuerySet;
- una prueba canario parametrizada por modelo publicable, y otra que falla si aparece `published=True` o `status=…PUBLISHED` fuera de los QuerySets.

La base abstracta común (punto 5) entra solo si no exige migraciones de datos; si no entra, se dice en el ticket.

**Hecho cuando.** La matriz de B12 y el canario pasan, y la prueba que busca filtros escritos a mano no encuentra ninguno.

**Nota (#187).** La base abstracta común no entró: unificar el estado y la casilla, y los valores por defecto (prensa y aliados nacen públicos; lo demás, oculto), exige migrar datos y decidir esos valores.

#### B14 · Fichas secundarias solo si algo publicado las respalda

**Hallazgos:** WEB-1, PRU-1 (punto 4) · **Depende de:** B13 · **Tamaño:** M · **Lanzamiento:** sí · **Decisiones:** C12

**Alcance.** La recomendación de WEB-1, con C12:

- un `visible()` en los QuerySets de Work, Publisher, BookAuthor y Contributor, que usan a la vez la vista, el sitemap y la búsqueda; lo que no es visible responde 404;
- la ficha de una editorial muestra también las publicaciones del colectivo con esa editorial, y la de un colaborador, también sus poemas;
- se reescribe `test_bookauthor_detail_renders_with_its_works`, que fija el comportamiento actual.

**Hecho cuando.** Una obra sin reseña publicada ni publicación del colectivo da 404 y no aparece en el sitemap ni en la búsqueda; al publicarse su reseña, aparece en los tres.

#### B15 · Roles declarados y sincronizados

**Hallazgos:** AGE-2, PRU-4, WEB-1 (el autor edita cualquier obra) · **Depende de:** B06 · **Tamaño:** M · **Lanzamiento:** sí · **Decisiones:** C1, C2

**Alcance.** La recomendación de AGE-2, con C2:

- la matriz de roles en `apps/people/roles.py`, con las constantes de grupo que usan `setup_groups`, `permissions` y `workflow`, y cada modelo del proyecto incluido o excluido de forma explícita;
- el editor gestiona todo salvo el perfil del sitio (`SiteProfile` y sus redes) y las cuentas;
- el autor gestiona sus textos y sus poemas, con sus autorías, y puede añadir obras al catálogo, pero no editar las existentes;
- `setup_groups` sincroniza de forma aditiva: añade lo que falta y nunca restaura lo que el operador retiró (esas exclusiones se guardan aparte). Corre en el release de B06.

De PRU-4: un solo juego de fixtures (`groups`, `autor` y `editor`) y las pruebas HTTP de la ficha. La matriz se prueba con invariantes, no con una igualdad exacta. Como aún no hay producción (C1), no hay grupos que migrar.

**Hecho cuando.**

- Con los grupos reales, el editor entra a `/admin/agenda/event/` y a `/admin/showcase/publication/`, y no al perfil del sitio.
- El autor crea un poema y no puede editar una obra ya creada.
- Un modelo nuevo sin clasificar hace fallar la prueba de la matriz.

#### B16 · Permisos de Django en el flujo y en los envíos

**Hallazgos:** DOM-2 · **Depende de:** B15 · **Tamaño:** S · **Lanzamiento:** sí · **Decisiones:** C2

**Alcance.** La recomendación de DOM-2:

- permisos propios de publicar y de revisar en `EditorialItem.Meta.permissions`, comprobados con `user.has_perm` en lugar del nombre del grupo;
- `allowed_permissions` en las acciones;
- `submission_file` exige `submissions.view_submission`;
- los métodos redefinidos del admin componen con `super()`.

Los permisos nuevos entran en la matriz de B15.

**Hecho cuando.** Retirar cada permiso al grupo editor hace que su vista o su acción responda 403 o 404 (prueba parametrizada).

#### B17 · Una sola forma de publicar y un flujo sin puertas laterales

**Hallazgos:** ARQ-2, DOM-1, AGE-4 (punto 1) · **Depende de:** B12 · **Tamaño:** M · **Lanzamiento:** sí · **Decisiones:** C10

**Alcance.** Las recomendaciones de DOM-1 (puntos 1 a 7) y de ARQ-2, con C10:

- un `CheckConstraint` que exige fecha a lo publicado, programado o archivado, con una migración previa que corrige las filas que lo violan;
- «Programar», con una página intermedia que pide la fecha;
- las transiciones `unschedule` (programada → aprobada) y `reopen` (rechazada → borrador);
- «Publicar» desde programada fija la fecha a ahora;
- `publish_due_items` pasa por `perform_transition` con un actor de sistema;
- las subclases de EditorialItem salen de `apps.get_models()`, también en `ultima_publicacion`, que sigue sumando Recording;
- Recording y Collection rellenan `published_at` al publicarse, y el orden usa `nulls_last`;
- restricciones de rango para las fechas de eventos y de convocatorias;
- `TRANSITIONS`, como NamedTuple, y los efectos asíncronos, encolados con `delay_on_commit`.

**Hecho cuando.**

- La matriz de B12 pasa con las dos transiciones nuevas.
- Para cada subclase, la publicación programada deja la misma bitácora y los mismos efectos que la manual.
- El panel no deja guardar una pieza programada sin fecha: muestra un error del formulario, no un 500.

#### B18 · Vista previa para el equipo

**Hallazgos:** DOM-3 · **Depende de:** B13, B15 · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** C10

**Alcance.** La recomendación de DOM-3, en la propia ficha: si quien la pide es del equipo y puede ver la pieza en el panel, la ficha sirve el borrador con la franja «Vista previa: no publicado», `noindex` y `Cache-Control: private, no-store`, y «Ver en el sitio» funciona también con los borradores. Vale para textos y poemas y para los modelos con casilla de publicado. La franja es un elemento nuevo de la interfaz: se muestra al dueño antes de fusionar.

**Hecho cuando.** Un anónimo recibe 404; la editora y la dueña de la pieza reciben 200, con la franja y `noindex`; una autora no ve los borradores ajenos.

### Tanda 3 — Correcciones pequeñas con efecto visible

#### B19 · Las firmas salen en el orden de la coautoría

**Hallazgos:** DAT-1 · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** sí · **Decisiones:** C3

**Alcance.** La recomendación de DAT-1: una propiedad `bylines` en EditorialItem que lee el puente ordenado por `position` y `pk`; las vistas precargan el puente, no el M2M; el filtro `firmas_sin` trabaja sobre la lista ordenada; se reemplazan las unas 20 ubicaciones.

**Hecho cuando.** Con «Zoe» en la posición 0 y «Ana» en la 1, la ficha, la tarjeta, el pie «Más de», el JSON-LD y el RSS firman «Zoe, Ana».

#### B20 · La búsqueda ordena por relevancia

**Hallazgos:** REN-1 · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** sí · **Decisiones:** —

**Alcance.** `SearchRank(F("search_vector"), query)` en los dos querysets. El peso del título va en B50.

**Hecho cuando.** De dos textos publicados, el que repite el término sale antes que el que lo menciona una vez. Es una prueba de comportamiento: no afirma el SQL.

#### B21 · El poema destacado conserva sus versos

**Hallazgos:** FRO-3 · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Alcance.** La recomendación de FRO-3: el extracto se compone verso a verso con los filtros que ya existen, con clases separadas para la ficha y para el extracto, y el comentario pasa a `.verso`. Se muestra al dueño la portada sin registros destacados.

**Hecho cuando.** Una prueba cuenta los `.verso` del extracto en la portada sin registros destacados.

#### B22 · Las páginas legales no se rompen desde el panel

**Hallazgos:** WEB-2 · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** sí · **Decisiones:** —

**Alcance.** La recomendación de WEB-2:

- las páginas de sistema, declaradas en un solo lugar (`LEGAL_PAGES`);
- en el panel, el slug y el estado de solo lectura, y sin borrado. El texto sigue editable, porque lo revisará un abogado desde allí;
- un check de `manage.py check --deploy` que falla si alguna falta o no está publicada.

**Hecho cuando.** Una prueba intenta despublicar y borrar cada una desde el panel y no puede, y `check --deploy` falla si falta alguna.

#### B23 · `[hidden]` en una sola regla

**Hallazgos:** FRO-7 · **Depende de:** B11 · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Alcance.** `[hidden]{display:none !important}` al principio de `site.css`; se borran los tres parches y la regla queda fijada con una prueba sobre la hoja.

**Hecho cuando.** La prueba falla si se quita la regla, y la prueba de humo de B11 sigue viendo ocultos los tres componentes.

#### B24 · Dos fallos de la capa HTTP: HEAD y `next`

**Hallazgos:** WEB-5, WEB-6 · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Alcance.** Las recomendaciones de WEB-5 (el límite de tasa también para HEAD, y `@require_safe`) y de WEB-6 (`_safe_next` devuelve siempre una ruta local, y la redirección usa `HttpResponseRedirect`).

**Hecho cuando.**

- Tras 61 GET, un HEAD a `/buscar/` no ejecuta ninguna consulta de búsqueda.
- `next="agenda"`, `next="//evil.com"`, `next="feed"` y `next=""` redirigen a una ruta local, nunca a un 500.

#### B25 · Campos sin efecto fuera e imagen para compartir conectada

**Hallazgos:** DAT-5, ARQ-5 (puntos 3 y 4) · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** C3, C11, C30

**Alcance.** Con C11:

- una migración quita `featured` de Article, Poem, Event y PressMention, `ReviewedWork.is_primary` y `Work.language`, junto con su uso en las siembras, el panel y los datos de desarrollo; el procesador deja de entregar `nav_sections`;
- un método `social_image()` por modelo (en Article, `og_image` y, si falta, `cover_image`) y una etiqueta `{% social_meta obj %}` para `og:image`, `twitter:card` y la imagen del JSON-LD, que reemplaza los seis bloques copiados;
- cada modelo documenta el mecanismo de destacado que le queda (registros y publicaciones, con su orden; el perfil del sitio, como respaldo de la tirada y del poema destacado), y `clean()` valida el tope de cinco registros destacados.

**Hecho cuando.**

- El panel ya no ofrece esos campos.
- Las seis fichas emiten la misma combinación de `og:image` y `twitter:card` según tengan imagen propia o no (una prueba por ficha).
- Un sexto registro destacado da un error de validación.

#### B26 · Medidas de la portada: lo que hoy falla

**Hallazgos:** FRO-1 (puntos 1 a 4) · **Depende de:** B11 · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Alcance.** La recomendación de FRO-1, puntos 1 a 4:

- `integrantes.js` toma de atributos `data-` el número de integrantes a la vista, que pone la plantilla desde `A_LA_VISTA`, y el CSS lo lee de una propiedad declarada una sola vez;
- una prueba compara los niveles de la pila de la tirada en `site.css` con `TOPE_TIRADA − 1`;
- el `sizes` de `_foto.html`, correcto para 1, 2, 4 y 5 fotos;
- `font-weight: 800` pasa a 700.

Si algo cambia a la vista, se le muestra al dueño. El resto de FRO-1 va en B69.

**Hecho cuando.** Cambiar `A_LA_VISTA` en Python cambia lo que muestra el navegador sin tocar CSS ni JS (se comprueba con B11), y la prueba de la pila falla si cambia `TOPE_TIRADA` sin su nivel.

### Tanda 4 — Antes de lanzar: configuración, identidad pública y canales

#### B27 · Variables de entorno sin ambigüedad

**Hallazgos:** OPE-6, SEG-5, TAR-7 (valores de plantilla) · **Depende de:** — · **Tamaño:** M · **Lanzamiento:** sí · **Decisiones:** C3

**Alcance.** La recomendación de OPE-6, con un módulo propio y sin dependencias nuevas:

- `config/env.py` con `env_bool`, `env_int` y `env_list`. `env_bool` acepta 1, 0, true, false, yes, no, on y off sin distinguir mayúsculas; ante cualquier otro valor, lanza un error que nombra la variable. Se usa en las 38 lecturas;
- envguard valida los valores ya interpretados;
- `.env.prod.example` deja vacíos los valores del correo.

De SEG-5:

- con `DEBUG=0`, el arranque se niega si axes, ratelimit, el modo report-only o HSTS están apagados, salvo que `DJANGO_ALLOW_WEAKENED` los nombre;
- se comprueba que `PRIVATE_MEDIA_ROOT` no cae dentro de `MEDIA_ROOT`;
- el almacenamiento privado lanza una excepción si se le pide `url()`;
- `report-to`, si se mantiene el modo report-only.

**Hecho cuando.**

- Una prueba parametrizada cubre «true», «TRUE», «1», «yes», «0» y «off», y «verdadero» falla nombrando la variable.
- El guard rechaza cada defensa apagada sin autorización.

#### B28 · Direcciones e identificadores permanentes

**Hallazgos:** COM-12, COM-5, COM-1, COM-8, COM-9 (GUID, slug y redirección) · **Depende de:** — · **Tamaño:** M · **Lanzamiento:** sí · **Decisiones:** C1, C5, C6

**Alcance.**

- La ruta `articulo/<slug>/` pasa a `texto/<slug>/`, sin redirección (C1 y C5), y se actualizan las pruebas, `tools/ux/pages.txt` y los documentos.
- Una prueba con la lista congelada de los prefijos públicos falla si alguno deja de resolver o de redirigir; amplía `test_get_absolute_url.py`.
- El slug pasa a solo lectura cuando la pieza es pública (C6): un mixin para los 13 admins con ruta pública, con `get_readonly_fields` y un `get_prepopulated_fields` vacío (si no, el formulario falla). En Section, Tag, Contributor, Work, Publisher y BookAuthor, en cuanto existen. El campo «dirección» de Recording lleva un texto de ayuda.
- El GUID de los dos feeds es un `tag:` con una autoridad constante (`FEED_GUID_AUTHORITY`), con `isPermaLink="false"` y sin compatibilidad con los GUID viejos (C1).
- `/integrante/<slug>/` de quien no es integrante redirige con un 302 a `/colaborador/<slug>/`. Las dos casillas de membresía llevan `verbose_name` en castellano, y la ayuda de `is_member` remite a `active`.

**Hecho cuando.** Pasan estas pruebas:

- el GUID no cambia al cambiar el slug ni el Host, y lleva `isPermaLink="false"`;
- por HTTP, la ficha de cambio de un texto publicado muestra el slug de solo lectura;
- `/integrante/<ex-integrante>/` redirige con un 302;
- la lista de prefijos está congelada.

#### B29 · Un origen fijo para las URL absolutas

**Hallazgos:** COM-6, WEB-8 (feeds), COM-9 (enclosure y Host) · **Depende de:** B27 · **Tamaño:** M · **Lanzamiento:** sí · **Decisiones:** C3, C18

**Alcance.** La recomendación de COM-6, con C18:

- `SITE_URL` obligatorio con `DEBUG=0`, validado por envguard: https, y el host incluido en `ALLOWED_HOSTS`;
- un ayudante `absolute_url(path)` para el canonical, la base, las `og:image`, el JSON-LD (sin el `&amp;` literal del evento), robots, el `item_link` y el enclosure;
- una clase base de Sitemap con `get_domain` y `get_protocol`;
- los dos feeds, registrados de la misma forma y sin estado en `self`, con el título desde el perfil y el `link` con `reverse_lazy` (WEB-8);
- en Caddy, la redirección de `www` si existe su DNS.

Se reescriben `test_feed_isolation.py` y las pruebas que fijan el Host (COM-9).

**Hecho cuando.** Con `SITE_URL` definido, pedir cualquier página, el sitemap o los feeds con otro Host no cambia ninguna URL absoluta; sin `SITE_URL`, el arranque con `DEBUG=0` falla.

#### B30 · Logs con formato y redacción en todos los procesos

**Hallazgos:** RES-4, ARQ-3 (regex con `reverse()`), OPE-8 (prueba del Caddyfile), RES-3 (filtro de Caddy) · **Depende de:** — · **Tamaño:** M · **Lanzamiento:** sí · **Decisiones:** C8

**Alcance.** La recomendación de RES-4, en su orden:

1. la redacción recursiva del formateador JSON;
2. después, `setup_logging` de Celery;
3. gunicorn con `--log-config-dict`, y la rotación con un ancla `x-logging` en todos los servicios;
4. una prueba del handler raíz tras `setup_logging_subsystem()`.

La regex de redacción se construye con `reverse()` (ARQ-3). Una prueba comprueba que el filtro del Caddyfile cubre las rutas con token de `community/urls.py` (OPE-8), y el filtro añade `Referer` y `Hx-Current-Url` (RES-3).

**Hecho cuando.**

- Una línea del worker con un extra que contiene una URL con token sale en JSON y redactada.
- Cambiar la ruta de confirmación sin tocar la regex no rompe la redacción.

#### B31 · Sentry sin datos personales ni secretos

**Hallazgos:** RES-3, TAR-4 · **Depende de:** B29, B30 · **Tamaño:** M · **Lanzamiento:** sí · **Decisiones:** C8, C24

**Alcance.** Las recomendaciones de RES-3 y de TAR-4, con C24:

- `init_sentry()`, extraída para poder probarla;
- `include_local_variables=False`, `max_request_body_size="never"` y un `EventScrubber` recursivo con la lista ampliada;
- `before_send` quita `Referer`, `Hx-Current-Url` y `request.data`, y ante una excepción no envía nada;
- `Referrer-Policy: no-referrer` en las páginas con token;
- la tarea del correo recibe solo el id del suscriptor y construye las URL con `SITE_URL`; se encola con `delay_on_commit`.

Sacar el token de la ruta queda diferido (§3 del registro).

**Hecho cuando.**

- Con un transporte de prueba del SDK, un error en el alta y otro en el envío del correo producen eventos sin el correo, el nombre, el cuerpo ni los tokens.
- Si `before_send` falla, el evento no se envía.

#### B32 · Avisos: monitor, latido y errores visibles

**Hallazgos:** RES-6, RES-9 · **Depende de:** B31 · **Tamaño:** M · **Lanzamiento:** sí · **Decisiones:** C8

**Alcance.** La recomendación de RES-6, con C8:

- cada comprobación de `/readyz/` registra su causa;
- un latido de punta a punta: `publish_due_items` guarda una marca de tiempo y `/readyz/` falla si tiene más de cinco minutos, o la tarea hace ping al monitor;
- una comprobación de piezas programadas vencidas, y otras de migraciones pendientes y de disco;
- envguard exige `SENTRY_DSN` con `DEBUG=0`;
- `stop_grace_period` por encima de los plazos de gunicorn y de Celery;
- el monitor externo, documentado en `docs/despliegue.md`. No se añade autoheal (§3 del registro).

De RES-9: WARNING sin traza para lo esperado y `logger.exception` para lo inesperado; el buscador captura solo `OperationalError`; la caché registra un ERROR por intervalo; filecleanup registra el modelo, el pk y el archivo.

**Hecho cuando.**

- Con beat detenido, `/readyz/` da 503 antes de seis minutos y el log dice por qué.
- Un error de programación en el buscador llega a Sentry como ERROR (con el transporte de prueba).

#### B33 · Límites de subida por ruta y por campo

**Hallazgos:** OPE-5, WEB-9 (límites del formulario público) · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** sí · **Decisiones:** C7

**Alcance.** La recomendación de OPE-5, con C7:

- validadores por campo (audio 50 MB, PDF 20 MB, imagen 12 MB), con mensajes claros;
- `Recording.file` deja de aceptar vídeo, que se publica por enlace;
- en Caddy, `/admin/*` con un `max_size` algo mayor que el tope más alto (por ejemplo 60 MB) y 12 MB para el resto. `read_body` se elige sabiendo que una subida lenta retiene un hilo;
- `DATA_UPLOAD_MAX_NUMBER_FIELDS` vuelve a 1000;
- `paste_data_images: false` en TinyMCE.

De WEB-9: los textos de ayuda del formulario público se generan desde las constantes, y una prueba compara el `max_size` del Caddyfile con los topes.

**Hecho cuando.** Con el Caddy real del CI, un audio de 40 MB sube desde el panel, uno de 55 MB da el error del formulario (no un 413 sin cuerpo) y un evento con 40 fotos se guarda.

#### B34 · Antiabuso del panel

**Hallazgos:** SEG-3 (axes) · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** sí · **Decisiones:** —

**Alcance.** La parte de axes de SEG-3: `AXES_RESET_ON_SUCCESS = False` (o reiniciar solo la combinación de usuario e IP) y `AXES_LOCKOUT_PARAMETERS = [["username", "ip_address"]]`, con un umbral por usuario alto y un enfriamiento progresivo. El tope de reenvíos de la confirmación va en B38. El segundo factor queda diferido.

**Hecho cuando.** Los intentos fallidos desde una IP contra una cuenta la bloquean para esa IP, y el login correcto de otra cuenta no reinicia el contador.

#### B35 · Plazos y procesos acotados

**Hallazgos:** RES-7, REN-8, REN-4 · **Depende de:** B06 · **Tamaño:** S · **Lanzamiento:** sí · **Decisiones:** —

**Alcance.** La recomendación de RES-7:

- `connect_timeout` y `statement_timeout`, configurables por entorno;
- `CONN_HEALTH_CHECKS = True` (REN-8);
- junto al ajuste de hilos, dejar escrito que con gthread `--timeout` no es un plazo por petición, y corregir el comentario del Caddyfile.

El `lock_timeout` va en la sesión de `migrate` del release (B06, por `PGOPTIONS` en `backend/release.sh`): si `DATABASES` fija `options`, que libpq antepone a `PGOPTIONS`, hay que sumarlo ahí. Los plazos de la caché van en B36. De REN-4: `--concurrency ${CELERY_CONCURRENCY:-2}` y `--max-tasks-per-child 200`, documentados junto a `WORKER_MEM_LIMIT`.

**Hecho cuando.** Una consulta que supera el `statement_timeout` falla con un error (prueba con `pg_sleep`), y el worker arranca con dos procesos aunque la máquina tenga ocho núcleos.

#### B36 · Redis: la caché, aparte del broker

**Hallazgos:** RES-5, OPE-7, TAR-8 · **Depende de:** B27 · **Tamaño:** M · **Lanzamiento:** sí · **Decisiones:** C17, C25

**Alcance.** La recomendación de RES-5, con C25:

- un segundo servicio Redis para la caché, con `allkeys-lru` y su propio `maxmemory`; `noeviction`, solo en el broker;
- `CELERY_TASK_IGNORE_RESULT = True`;
- un envoltorio genérico de RedisCache, con una prueba que compara sus métodos con los de la clase original.

De OPE-7: una sola variable base para las URL de Redis, con la misma regla de sobrescritura; el guard comprueba las URL efectivas; `/readyz/` incluye la caché; se corrigen los comentarios del compose.

De TAR-8, con C17: `socket_timeout` y `socket_connect_timeout` en la caché y en el broker. Con Redis caído, las vistas con límite de tasa responden «El servicio no está disponible en este momento. Prueba en unos minutos.», y la prueba lo afirma.

**Hecho cuando.**

- En el stack local, con el Redis de la caché detenido, el broker sigue encolando, y con el del broker lleno, la caché sigue escribiendo.
- La prueba afirma el mensaje.

#### B37 · Lo despublicado deja de servirse

**Hallazgos:** DOM-4 · **Depende de:** B13 · **Tamaño:** M · **Lanzamiento:** sí · **Decisiones:** C16

**Alcance.** La recomendación de DOM-4, con C16: el audio y los PDF que cita la ficha se sirven desde una vista que da 404 si la pieza no está publicada y delega la entrega en Caddy (X-Accel-Redirect o `handle_response`), o usa `FileResponse`; nombres aleatorios en `upload_to`. El PDF del dossier del perfil sigue siendo público.

**Hecho cuando.** Con el Caddy real del CI, la URL del archivo de un registro despublicado deja de responder 200, y el feed de pódcast sigue entregando los publicados.

#### B38 · Ciclo de vida del suscriptor y de los envíos

**Hallazgos:** TAR-3, WEB-9 (normalizar el correo), SEG-3 (reenvíos), ARQ-6 (lógica del boletín) · **Depende de:** — · **Tamaño:** M · **Lanzamiento:** sí · **Decisiones:** C3

**Alcance.** La recomendación de TAR-3:

- las transiciones del suscriptor, como métodos del modelo (`request_confirmation()`, `confirm()` y `unsubscribe()`) que fijan `status_changed_at` y limpian lo que corresponde; lo que hoy vive en las vistas pasa a `community/services.py` (ARQ-6);
- el correo normalizado y, tras deduplicar, `UniqueConstraint(Lower("email"))`;
- `resolved_at` en Submission, fijado al rechazar o retirar y rellenado por migración;
- la purga mide desde esas fechas, y el comentario invertido se corrige.

De SEG-3: la confirmación no se reenvía si se envió hace menos de N minutos, con la misma respuesta.

**Hecho cuando.** Pasan las pruebas de re-suscripción cruzada con la purga y de resolución tardía, y dos altas con mayúsculas distintas dejan una sola fila.

#### B39 · El panel respeta el consentimiento y el estado de los envíos

**Hallazgos:** DOM-5 · **Depende de:** B38 · **Tamaño:** S · **Lanzamiento:** sí · **Decisiones:** C14

**Alcance.** La recomendación de DOM-5, con C14:

- en los suscriptores, el estado y las fechas de solo lectura, los tokens fuera del formulario y una acción «Dar de baja»; agregar uno a mano le envía la confirmación;
- en los envíos, el autor, el correo, el título y el cuerpo de solo lectura; los cambios de estado, con acciones que fijan `resolved_at` y registran el valor anterior; `reviewer`, asignado a quien revisa.

**Hecho cuando.** Por HTTP, el panel no deja guardar a mano un suscriptor como confirmado, y agregar uno encola su confirmación.

#### B40 · Correo de confirmación fiable y con rastro

**Hallazgos:** TAR-1 (puntos 2, 3 y 5), TAR-7 · **Depende de:** B27, B38 · **Tamaño:** M · **Lanzamiento:** sí · **Decisiones:** C3

**Alcance.** La recomendación de TAR-1, puntos 2, 3 y 5:

- `autoretry_for` con los errores de red y `SoftTimeLimitExceeded`, sin reintentar los rechazos permanentes, con un backoff de 30 a 900 s y unos 8 reintentos;
- `EMAIL_TIMEOUT`, coherente con el límite blando;
- una prueba con un backend de correo que falla, simulando `task.retry`.

De TAR-7:

- envguard exige un `DEFAULT_FROM_EMAIL` explícito y rechaza los valores de plantilla, con un remitente por defecto inofensivo;
- `confirmation_sent_at` y el último error, visibles en el panel con una acción para reenviar;
- el asunto y el cuerpo, en `templates/community/email/`, con el nombre del perfil.

El punto 4 de TAR-1 (el envío masivo) queda diferido.

**Hecho cuando.** Un SMTP que falla dos veces y después acepta entrega el correo y deja `confirmation_sent_at`, y un rechazo permanente no se reintenta y queda visible en el panel.

#### B41 · El CI ensaya lo que se despliega

**Hallazgos:** OPE-4, OPE-8 (versiones de las herramientas), HER-8 (`.dockerignore` de la raíz) · **Depende de:** B06 · **Tamaño:** M · **Lanzamiento:** sí · **Decisiones:** C29

**Alcance.** La recomendación de OPE-4:

- `docker compose -f docker-compose.yml -f docker-compose.prod.yml config -q`, como lint;
- prod-runtime con el compose real y un `ci/prod.env`, o, como mínimo, el comando de gunicorn en `backend/gunicorn.conf.py`;
- las imágenes del CI fijadas por digest, con `test_image_pinning.py` extendido a `.github/workflows/`;
- construir `infra/backup/`;
- una sola `image:` para web, worker y beat, y `pytest -n auto`;
- trivy con `--exit-code 1` para las vulnerabilidades críticas que tienen corrección;
- corregir el comentario de `ci.yml:255-259`.

De OPE-8: el hook de ruff como `repo: local`; pip-tools y pip fijados; un `.python-version` con una prueba contra el `FROM` del Dockerfile; se borra el `.dockerignore` de la raíz. Al terminar, se actualiza la fila «CD real» del registro (C29).

**Hecho cuando.** Un cambio que rompe `docker-compose.prod.yml` pone el CI en rojo, y el CI arranca web con el mismo comando de gunicorn que producción.

### Tanda 5 — Robustez de archivos, imágenes y datos

#### B80 · El log no cita las direcciones de correo

**Hallazgos:** ninguno de la auditoría: se vio al cerrar B40 · **Depende de:** B30 · **Tamaño:** S · **Lanzamiento:** sí · **Decisiones:** —

**Qué pasa.** Cuando el servidor de correo rechaza un destinatario, smtplib lanza `SMTPRecipientsRefused` con la dirección dentro, y Celery la copia en la línea de error del worker: en el mensaje, en la traza y en el extra `data`. El formateador JSON del log de producción (`config/logformat.py`) solo redacta los tokens del boletín, así que la dirección sale en claro. Sentry ya la quita (`_EMAIL` en `config/redaction.py`), y el panel ya dice qué suscriptor falló (B40).

**Alcance.**

- una sola función de redacción de texto en `config/redaction.py`, con los tokens y las direcciones, que usan Sentry y el formateador JSON en el mensaje, la traza y los extras;
- la dirección se sustituye por la misma marca que en Sentry, sin conservar el dominio.

**Hecho cuando.** Una prueba levanta un servidor SMTP que rechaza al destinatario y corre la tarea de confirmación con el log del worker en JSON: la línea de error de la tarea sigue diciendo `SMTPRecipientsRefused` y el código 550, y la dirección no aparece en ninguna línea.

#### B42 · Los archivos se borran después de confirmar

**Hallazgos:** DAT-4 · **Depende de:** B08 · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Alcance.** La recomendación de DAT-4:

- todo borrado va en `transaction.on_commit`;
- el nombre viejo se anota en `pre_save` y se borra en `post_save`, con `on_commit`;
- `strip_metadata` escribe la copia limpia con un nombre temporal y sustituye con `os.replace`.

Se mantiene filecleanup: no se adopta django-cleanup.

**Hecho cuando.** En pruebas con `django_capture_on_commit_callbacks` y con una excepción forzada después del guardado, el original sigue en disco.

#### B43 · Un solo servicio de imágenes

**Hallazgos:** TAR-2, TAR-6, RES-8 (resto), ARQ-6 (señales y servicio) · **Depende de:** B42 · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** C3

**Alcance.** La recomendación de TAR-2:

- un servicio `process_image(asset_id)` que limpia los metadatos y genera el `srcset`, las copias de portada y el color de borde. Se encola con `transaction.on_commit` y lleva su propio `soft_time_limit`;
- excepciones estrechas y registradas, y `getexif()` antes de `load()`;
- un campo `metadata_stripped_at`;
- showcase pide las copias al servicio, y `SiteProfile.save()` deja de llamarlo;
- el comando usa el mismo servicio e informa los fallos.

De TAR-6: el color del lomo pasa a una columna `border_color`, que calcula el servicio y rellena `generate_image_derivatives`; se borra su caché, se corrige el comentario del compose y se actualiza D28 en el registro. De RES-8: las copias se encadenan, con un solo redimensionado por ancho, y el color se calcula sobre una versión reducida.

**Hecho cuando.**

- Guardar un recurso no decodifica la imagen dentro de la petición.
- La portada con Redis caído no abre ninguna imagen (una prueba cuenta las aperturas de Pillow).
- Un archivo ilegible deja un WARNING con su pk y su nombre, y el comando sale con un código distinto de 0.

**Al cerrarlo (2026-11-03).** El dueño eligió que la limpieza de una imagen recién subida siga en la petición, como manda C13: si no se puede limpiar, la subida se rechaza, y ninguna imagen se sirve con sus metadatos mientras espera en la cola. La tarea hace el resto. Así, guardar un recurso sin cambiar su archivo no decodifica la imagen, y subir una la decodifica una vez para limpiarla (el validador ya la leía entera). El comentario del compose ya lo había corregido B36.

#### B44 · Registro de derivados

**Hallazgos:** REN-3, TAR-5 (punto 2) · **Depende de:** B43 · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** —

**Alcance.** La recomendación de REN-3:

- un ancho de 240 px en `SRCSET_WIDTHS`;
- un JSONField con los anchos y los formatos generados, que escriben `ensure_derivatives` y `ensure_portada_derivatives`, y del que sale el `srcset` sin tocar el almacenamiento.

De TAR-5, punto 2: la limpieza borra los derivados según ese registro, no por nombres calculados. Las copias se regeneran con `generate_image_derivatives`. El póster de vídeo no aplica, porque los vídeos van por enlace (C7).

**Hecho cuando.** Una página con 20 imágenes no consulta el almacenamiento para armar el `srcset`, y borrar `foto.jpg` no toca las copias de un `foto.png` del mismo mes.

#### B45 · Metapruebas de completitud

**Hallazgos:** ARQ-1 (puntos 1 a 3), PRU-3, TAR-5 (punto 1), ARQ-3 (tareas de beat) · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** C3

**Alcance.** Las recomendaciones de ARQ-1 y de PRU-3:

- los FileField se registran solos en `MediaConfig.ready()`, con una lista explícita de excepciones;
- todo modelo con página pública está en `SITEMAPS` o en `EXCLUDED_FROM_SITEMAP` (hay que decidir sobre colaboradores y etiquetas);
- todo modelo está en `MODELOS` o en `NOT_EXPORTED`;
- cada entrada de `CELERY_BEAT_SCHEDULE` está registrada, tras forzar el autodiscover;
- toda ruta pública con nombre tiene una categoría.

La pertenencia a la matriz de roles la prueba B15.

**Hecho cuando.** En el PR, dos cambios temporales que se revierten hacen fallar la suite: un FileField nuevo sin registrar y una tarea de beat con el nombre mal escrito.

**Al cerrarlo (2026-11-03).** El dueño eligió que las fichas de colaborador con obra publicada entren en el sitemap y que las de etiqueta queden excluidas, con su motivo.

#### B46 · Lo publicado no se pierde al borrar

**Hallazgos:** DAT-2 · **Depende de:** — · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** —

**Alcance.** La recomendación de DAT-2:

- `on_delete=PROTECT` en las autorías, en `ReviewedWork.work` y en las referencias públicas a MediaAsset;
- el `get_deleted_objects` de MediaAssetAdmin lista los usos, y el listado lleva una columna «Usado en»;
- un `__str__` legible en ArticleContributor, PoemContributor y ReviewedWork.

Borrar a una persona que firma algo publicado queda bloqueado, con un mensaje que pide reasignar sus textos. La anonimización queda diferida (§3 del registro).

**Hecho cuando.** En el panel, intentar borrar una imagen que usa un texto publicado, o a una persona que firma uno, muestra los usos y no borra nada.

**Al cerrarlo (2026-11-03).** El dueño eligió bloquear siempre: también una imagen o una firma que solo usan borradores, y la obra elegida para la portada.

#### B47 · Comandos de mantenimiento que avisan

**Hallazgos:** RES-10, MAN-2 (punto 4) · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Alcance.** La recomendación de RES-10:

- la purga deja el borrado de los archivos a la señal (MAN-2), aísla cada grupo con su `try` y `logger.exception`, y sale con un código distinto de 0 si algo falló; su tarea reintenta ante `OperationalError`;
- el comando de derivados lleva un `try` por recurso, con el pk en el mensaje, y un recuento de fallos.

Lo de `setup_groups` lo cubre B15, y lo de `exportar`, B07.

**Hecho cuando.** Un adjunto que no se puede borrar no impide purgar los suscriptores ni los registros de axes, y la tarea termina con un error visible.

#### B48 · Bitácora editorial que sobrevive

**Hallazgos:** DOM-6 · **Depende de:** B17 · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** C15

**Alcance.** La recomendación de DOM-6, con C15:

- cada transición guarda una copia del título de la pieza y del nombre de quien la hizo, y la GenericRelation se sustituye por una consulta, para que borrar la pieza no borre su bitácora;
- `EditorialTransition.save()` rechaza las actualizaciones y `delete()` lanza una excepción; si cabe, también un trigger `BEFORE UPDATE OR DELETE`;
- el actor de sistema es el de B17;
- en las notas, `author = request.user` en `save_formset`, el autor de solo lectura y sin poder editar ni borrar las notas ajenas.

**Hecho cuando.** Borrar una pieza deja sus transiciones con título y actor, y modificar una transición desde el ORM lanza un error.

#### B49 · El HTML de autor se sanea a la salida

**Hallazgos:** SEG-1 · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** C3

**Alcance.** La primera opción de SEG-1:

- un filtro `authored_html` que llama a `clean_html` y marca el resultado como seguro, memoizado por hash y con el `nosec` justificado;
- una prueba que recorre las plantillas y prohíbe `|safe` salvo ese filtro;
- `hx-disable` en los contenedores de HTML de autor.

**Hecho cuando.** Un cuerpo con `<script>` escrito con `update()` no ejecuta nada en la ficha, y un `|safe` nuevo en una plantilla hace fallar la suite.

#### B50 · Búsqueda: una regla de acentos y tipos declarados

**Hallazgos:** DAT-3, ARQ-1 (tipos de la búsqueda), WEB-3 (resultados por tipo), MAN-2 (punto 5), AGE-4 (punto 3), REN-1 (peso del título) · **Depende de:** B20 · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** C3, C23

**Alcance.** La recomendación de DAT-3, con C23:

- una configuración de búsqueda `spanish_unaccent` creada en una migración, que se usa al indexar y al buscar; fuera `_strip_accents` del FTS, y un único `strip_accents()` en un módulo de utilidades para lo que siga necesitándolo;
- `GeneratedField` se prueba en una rama y, si sirve, sustituye a los triggers. Si no, los triggers se quedan, con una prueba que compara sus columnas con las del modelo;
- el título pesa más que el cuerpo (`setweight` A frente a D), y se reindexa;
- los tipos de la búsqueda salen de una tupla que comparten `services.py` y `views.py`, con un diccionario de tipo a ruta y formateador que lanza un error ante un tipo desconocido.

Al terminar, se actualizan en el registro D3 (técnicas) y la entrada del FTS.

**Hecho cuando.**

- «Wisława», «Søren» y «canción» se encuentran, escritos con y sin diacríticos, en textos, poemas y personas.
- Un texto con el término en el título sale antes que uno que solo lo tiene en el cuerpo.
- Un tipo desconocido lanza un error.

#### B51 · Transcripción de los registros

**Hallazgos:** COM-3 · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** C3, C9

**Alcance.** La recomendación de COM-3, con C9:

- un campo `Recording.transcript`, visible justo después del reproductor;
- el panel avisa, sin bloquear, al publicar un audio sin poema enlazado ni transcripción;
- «Leer el poema» o «Transcripción», junto al reproductor;
- `aria-labelledby` del reproductor hacia el título;
- la ficha del poema emite el elemento que corresponde al tipo de archivo.

Los subtítulos `.vtt` y las varias lecturas por poema quedan fuera (C7 y C9).

**Hecho cuando.** La ficha de un registro con transcripción la muestra después del reproductor, y el panel avisa al guardar un audio publicado sin texto.

**Al cerrarlo (2026-11-03).** El dueño eligió la transcripción plegada en un desplegable «Transcripción», con «Leer el poema →» junto al reproductor cuando hay un poema enlazado.

#### B52 · TinyMCE con la versión en la ruta y lo vendorizado con radar

**Hallazgos:** REN-2, HER-4 · **Depende de:** — · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** —

**Alcance.** La recomendación de REN-2:

- la versión en la ruta (`vendor/tinymce-7.9.3/`), tomada de una constante que usan `unhashed_prefixes` y `RichTextWidget.Media`;
- un paso del CI que pide un archivo de TinyMCE a través de Caddy y falla si llega como inmutable;
- los comentarios del Caddyfile y del compose, corregidos.

De HER-4:

- un manifiesto de lo vendorizado (`manifest.json`, con la versión, el paquete, la integridad y el sha256 de cada archivo), que la prueba compara con el árbol;
- un guion `tools/vendor/update.py`;
- una prueba de los plugins que pide `richtext_init.js`;
- un `package.json` que no se instala, con su entrada npm en `dependabot.yml`.

**Hecho cuando.** Cambiar la versión de TinyMCE cambia su URL; un archivo de más o de menos en `vendor/` hace fallar la prueba; Dependabot ve la versión de TinyMCE.

#### B81 · Las descargas en PDF tienen dirección fija

**Hallazgos:** fuera de la auditoría: se vio al cerrar B42 · **Depende de:** B42 · **Tamaño:** S · **Lanzamiento:** sí · **Decisiones:** C31

**Qué pasa.** Desde B42, el archivo nuevo no puede tomar el nombre del viejo hasta que se confirma el guardado: el almacenamiento le añade un sufijo, y la dirección del dossier en `/media/dossier/` cambia con cada reemplazo. La del PDF de una publicación ya cambiaba, porque lleva el nombre al azar del archivo (`archivo/publicacion/<slug>/<nombre>`). Y el dossier es justo lo que un gestor reenvía. Después del lanzamiento, una dirección pública ya no se cambia (regla 8).

**Alcance.** Con C31:

- `/dossier.pdf` entrega el PDF vigente del dossier, y `/publicacion/<slug>.pdf`, el de cada publicación, con las reglas de visibilidad de hoy: una publicación no publicada da 404 y el equipo la ve como vista previa;
- se entrega el archivo, sin redirigir a `/media/`, y se revalida en cada uso, para que tras un reemplazo ninguna caché retenga el viejo;
- los botones de la portada, del dossier y de la ficha de la publicación apuntan a la dirección fija;
- la ruta vieja `archivo/publicacion/<slug>/<nombre>` queda como redirección permanente;
- las rutas nuevas se clasifican en la tabla de rutas de `tests/test_completeness.py`.

El audio de los registros queda como está.

**Hecho cuando.**

- Tras subir un PDF que se llama igual que el anterior, la dirección fija da el nuevo.
- La portada y la ficha enlazan esa dirección.
- Una publicación no publicada da 404, con su control positivo.
- Con `PROTECTED_MEDIA_ACCEL`, la respuesta lleva lo que Caddy necesita para servir el archivo.

#### B82 · El epígrafe se encuentra en la búsqueda

**Hallazgos:** fuera de la auditoría: el epígrafe que §4 del registro anotaba para el FTS y que B50 no recogió · **Depende de:** B50 · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** C32

**Qué pasa.** El vector de los poemas indexa el título y el cuerpo, pero no el epígrafe, donde también va la dedicatoria: un poema dedicado a alguien no se encuentra por ese nombre.

**Alcance.** Con C32:

- el vector de los poemas suma el epígrafe con el peso del cuerpo (D), desde el ayudante `search_vector()`;
- una columna generada no se altera: la migración la quita y la vuelve a añadir, con su índice GIN, como hizo `content.0016`;
- se actualiza la entrada del registro que dice qué campos se indexan, y se comprueba lo que espera el job `backup-restore` del CI.

**Hecho cuando.** Un poema que nombra a alguien solo en su epígrafe («Para Wisława») se encuentra por ese nombre, con y sin diacríticos, y otro poema con la palabra en el título sale antes.

#### B83 · Las notas ajenas se ven bloqueadas

**Hallazgos:** fuera de la auditoría: se vio al cerrar B48 · **Depende de:** B48 · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** Desde B48, nadie puede cambiar ni borrar en el panel la nota editorial de otra persona: sus campos llegan desactivados. Pero nada lo dice, y quien intenta escribir en ella no sabe por qué no puede.

**Alcance.**

- en la nota de otra persona, el cuadro en gris y la frase «Solo la puede cambiar quien la escribió»;
- los estilos del panel, sin estilo en línea (CSP).

Es visual: pasa por el visto bueno del dueño, con capturas de antes y después a 951 y 390 px.

**Hecho cuando.** Por HTTP y con los grupos reales, en la nota de otra persona el cuadro está desactivado y se lee «Solo la puede cambiar quien la escribió»; en la propia, ni lo uno ni lo otro.

### Tanda 6 — Pruebas y herramientas que vigilan

#### B53 · Mejora progresiva que falla bien

**Hallazgos:** FRO-2 · **Depende de:** B11 · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Alcance.** La recomendación de FRO-2:

- la marca la pone el propio guion al montarse, y el CSS depende de ella; su primera línea va en el `<head>`, para no parpadear;
- `registros.js` deshace su estado si algo falla;
- cada `montar` comprueba los nodos que necesita y sale sin tocar nada si falta alguno;
- el lomo y la ficha del estante se enlazan por id;
- se borra la rama sin IntersectionObserver.

**Hecho cuando.** En la prueba de humo, bloquear la carga de cada guion deja la página usable: la cabecera clásica, la tirada estática y el estante navegable por enlaces.

#### B54 · Anuncios y foco en los componentes con JS

**Hallazgos:** COM-4 (lector de pantalla), COM-7, COM-10 · **Depende de:** B11 · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** C22

**Alcance.**

- De COM-7: al salir el foco del panel abierto, el panel se cierra sin mover el foco.
- De COM-10: fuera el `aria-live` de `#search-results`, y una región `role="status"` aparte con el recuento, que rellena la parcial; `hx-validate` y `minlength`; la tirada anuncia solo al deslizar.
- De COM-4, sin control de pausa (C22): el lector recibe una lista estable de todas las integrantes, y el relevo queda solo en la capa visual.

**Hecho cuando.** En pruebas de Playwright:

- a 375 px, tabular fuera del menú abierto lo cierra, y el foco no queda tapado;
- el árbol de accesibilidad de «Las voces» no cambia entre relevos;
- el buscador anuncia una sola vez «N resultados para “q”».

Si no se prueba con un lector de pantalla real, se dice en el ticket.

**Hecho (2026-11-04).** Sin lector de pantalla real: lo que se comprobó es el árbol de accesibilidad de Playwright y lo que se escribe en las regiones vivas, en la prueba de humo. El relevo ya no mueve los nodos: las que esperan quedan en la lista para el lector (`sr-only`) y fuera del tabulador, y el guion le da a cada retrato su lugar en la fila con `order` (el dueño aceptó que integrantes.js escriba esa propiedad por el CSSOM, que la CSP admite; la prueba prohíbe lo que la CSP bloquea). Como la lista ya no va en el orden de la fila, el tabulador lo maneja el guion, para recorrerla como se ve. Las pruebas que fijaban el mecanismo viejo se reemplazaron por comprobaciones en el navegador de lo mismo que vigilaban.

#### B55 · Contraste de los sellos y axe en el CI

**Hallazgos:** COM-2 · **Depende de:** B11 · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** C27, decisión visual del dueño

**Alcance.** La recomendación de COM-2:

- antes de cambiar nada, se le muestran al dueño los sellos 2 y 3 con el rótulo en `--caratula-rotulo`, y otra alternativa si la hay, porque son un diseño aprobado (D31);
- la prueba de paleta cubre los fondos heredados, o al menos su docstring se corrige;
- un guion de axe-core con la regla de contraste corre sobre `pages.txt` a 951 y a 375 px, en el CI.

**Hecho cuando.** El dueño aprobó los sellos, y axe no encuentra problemas de contraste en `pages.txt`.

**Hecho (2026-11-04).** El dueño eligió, entre cuatro opciones del tablero «Rótulo de los sellos», la palabra pequeña de los sellos azules en `--caratula-rotulo`. axe-core 4.14.0, fijado en `tools/ux`, corre solo la regla de contraste con `tools/ux/contraste.js` en el job `navegador`: antes del cambio marcaba esos dos rótulos y nada más, en las 21 páginas a 951 y a 375 px; el manifiesto azul de la hoja pasa como letra grande. La prueba de paleta ya no se limita a las reglas que declaran color y fondo: una regla que pinta texto en un color que no llega a AA sobre el papel, sin fondo propio, tiene que decir por qué se lee.

#### B56 · Formularios públicos de un solo origen y accesibles

**Hallazgos:** COM-11, WEB-9 (tipos, honeypot y formulario del pie), FRO-5 (punto 4), MAN-1 (punto 3), MAN-2 (punto 3: honeypot), AGE-4 (punto 2) · **Depende de:** — · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** C3

**Alcance.** De COM-11: `autocomplete="email"` y `aria-describedby` hacia el texto de consentimiento; ante un error, se vuelve a `#news-email`, con el error junto al campo, `aria-invalid` y el valor repuesto. De WEB-9 y MAN-1:

- `Submission.Type`, como TextChoices con claves sin tilde, `choices` en el campo y una migración de datos; los tipos que se ofrecen no cambian;
- un `HoneypotMixin` común, siempre como campo de texto oculto con CSS;
- el formulario del pie, pintado desde `SubscribeForm` con una inclusion tag.

**Hecho cuando.** El pie y la página del boletín pintan el mismo formulario desde `SubscribeForm`; un correo inválido vuelve al campo con el mensaje junto a él; ya no quedan valores con tilde en `Submission.type`.

**Hecho (2026-11-04).** No había página del boletín: `/novedades/` solo recibía el alta y, ante un error, redirigía con un aviso arriba. Reponer el correo tras la redirección pedía una sesión para visitantes anónimos, que la política de cookies no declara, así que el alta, con un correo que no sirve o con el límite superado, responde la página del boletín (`community/newsletter.html`): el mismo formulario, con lo escrito, el error junto al campo, `aria-invalid` y el foco en él; tras corregirlo vuelve a la página de origen. El pie y esa página lo pintan con `{% newsletter_form %}`. Además, una restricción en la base (`submission_type_is_offered`) impide que vuelva a guardarse un tipo fuera de los que se ofrecen, y el campo trampa es un `HoneypotMixin` en `config/forms.py`.

#### B57 · Configuración de pruebas explícita

**Hallazgos:** OPE-2, MAN-1 (`string_if_invalid`) · **Depende de:** — · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** —

**Alcance.** La recomendación de OPE-2, sin partir `settings.py` (§3 del registro):

- un `DJANGO_SETTINGS_MODULE` de pruebas en `pytest.ini` que fija `AXES_ENABLED`, `CELERY_TASK_ALWAYS_EAGER` y `CELERY_TASK_EAGER_PROPAGATES` sin mirar `sys.modules`, y un `string_if_invalid` que hace fallar las claves equivocadas en las plantillas;
- una prueba de que existe cada referencia estática de las plantillas, de los Media de los formularios y de los del panel (desde B83, el inline de las notas pide `admin/editorial_notes.css`), y de los `static()`;
- otra que ejecuta `collectstatic` con el almacenamiento de producción en un directorio temporal y renderiza una página de cada tipo.

Al terminar, se actualiza la entrada «`CELERY_TASK_ALWAYS_EAGER` en tests» del registro.

**Hecho cuando.** Una clave de plantilla mal escrita o un `{% static %}` inexistente hacen fallar la suite.

**Hecho (2026-11-04).** `config/settings_test.py`, en `pytest.ini`; `settings.py` ya no mira `sys.modules`. El `string_if_invalid` que falla destapó tres parámetros opcionales de parciales que se leían con `|default` (con un `string_if_invalid` activo, Django devuelve el reemplazo antes de aplicar los filtros): `_mapa.html` recibe `en_menu` siempre, `etiqueta` se lee con `{% firstof %}` y las filas deciden `sin_firma_de` con un `{% if %}`. Las dos pruebas de la pantalla de bloqueo la pintaban sin petición: ahora provocan el bloqueo por HTTP. `tests/test_static_references.py` recorre las plantillas y los Media de los formularios y del panel, y pinta una página de cada tipo con `DEBUG=0` y el manifiesto de producción tras un `collectstatic` en un directorio temporal, con datos que activan los guiones condicionados de la portada.

#### B58 · Un analizador de CSS para las pruebas

**Hallazgos:** PRU-6, PRU-2 (invariantes e instantáneas) · **Depende de:** — · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** —

**Alcance.** La recomendación de PRU-6: un único ayudante basado en tinycss2 que devuelve cada regla con su contexto (`@media`, `@supports` o `@container`); se busca por contexto y selector, nunca por posición ni anclando en comentarios; se borran las seis copias. De PRU-2: las invariantes de hoja completa pasan a la hoja analizada, y las instantáneas de valores y las lápidas de los archivos que se migran se borran o se sustituyen por comprobaciones de B11.

**Hecho cuando.** Ninguna prueba corta `site.css` como texto, y sacar una regla de su `@media` hace fallar la prueba que la vigila.

**Hecho (2026-11-04).** `tests/css.py`, sobre tinycss2 (dependencia de desarrollo), con `css.rule(contexto, selector)`, que exige la regla en ese contexto y dice dónde está si no la encuentra; trece archivos migrados y los analizadores locales borrados. Se borraron cuatro lápidas (la sombra de las bandas, el sello que flotaba, la cinta y el título de 12 px) y las aserciones lápida de otras pruebas; las instantáneas pasaron a aserciones por contexto, selector y propiedad, y en algunos casos a la relación que de verdad importa (los 44 px como letra por interlínea más relleno, el `text-indent` del verso como su `padding-left` en negativo).

#### B59 · Selectores muertos

**Hallazgos:** FRO-8 · **Depende de:** B58 · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** —

**Alcance.** La recomendación de FRO-8: se borran las cinco reglas y se reapunta la aserción de `test_css_sistema.py:285`. Una prueba con bs4 y soupsieve exige que cada selector case en alguna página renderizada, con datos que cubren los estados opcionales y una lista explícita de las marcas que pone el JS.

Las clases de la hoja del panel `admin/editorial_notes.css` (`nota-ajena` y `nota-ajena-aviso`) no las pone una plantilla, sino Python (`LockedNoteWidget`, en `apps/content/admin.py`): si la prueba recorre esa hoja, sus datos incluyen una ficha del panel con la nota de otra persona.

**Hecho cuando.** Una regla nueva que no casa en ninguna página hace fallar la suite.

**Hecho (2026-11-04).** Se borraron cinco reglas con ocho selectores que no casaban en ninguna de 127 páginas de desarrollo ni las pone ningún guion (la banda como hija directa del lienzo, el botón en la cabecera de índice, el monograma en una banda, el subtítulo como primer hijo). `tests/test_css_selectors_match.py` pinta unas 65 páginas con datos que cubren los estados opcionales (también el panel con la nota de otra persona, para la hoja de las notas) y exige que cada selector de `site.css` y de `admin/editorial_notes.css` case en alguna; antes de buscar quita los pseudoelementos, los estados que da el navegador y las 15 marcas que pone un guion, cada una con su motivo, y una invariante comprueba que cada marca de la lista la pone de verdad su guion.

#### B60 · Migraciones de datos con prueba

**Hallazgos:** PRU-5 · **Depende de:** — · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** —

**Alcance.** La recomendación de PRU-5:

- django-test-migrations, o un ayudante con `MigrationExecutor`, y una prueba por cada `RunPython`: la ida con modelos históricos y, si existe, la vuelta;
- el contenido de las páginas legales, en `apps/content/legal.py`, que usan la migración y el fixture.

Al terminar, se actualiza la entrada «`serialized_rollback` descartado» del registro.

**Hecho cuando.** 0007 y 0010 tienen prueba de ida (y de vuelta, si existe), y la migración y el fixture leen el texto legal de la misma función.

**Hecho (2026-11-04).** El fixture `migrate` (`conftest.py`, con `MigrationExecutor`) sustituye a los ayudantes locales. Cada `RunPython` tiene prueba: siete nuevas en `tests/test_data_migrations.py` (community 0003 y content 0004, también de vuelta; content 0007 y 0010, showcase 0004) y las que ya había. `apps/content/legal.py` da el texto vigente y crea las páginas que falten; lo usan 0007, 0010 y el fixture `legal_pages`.

#### B61 · Higiene de la suite

**Hallazgos:** PRU-8, PRU-9, PRU-10, AGE-4 (punto 6) · **Depende de:** — · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** C3

**Alcance.**

- De PRU-8: los cuatro casos de la ficha, y toda prueba de «no aparece», con un control positivo en la misma respuesta.
- De PRU-9: un solo mecanismo de fábricas; `make_published_article` y `make_published_poem`, con fecha; `itertools.count` para los slugs; un `soup(client, url)` que además afirma el 200. El `_form_data` de `test_editorial_log.py` duplica `admin_form_fields` (`tests/factories.py`, desde B81): queda uno solo.
- De PRU-10: `BASE_DIR` apunta a una copia en `tmp_path`; las marcas de base de datos, solo donde se usa; fuera el `cache.clear()` redundante.

**Hecho cuando.** Después de correr la suite, `git status` no muestra cambios, y las fábricas viven en un solo módulo.

**Hecho (2026-11-04).** Las fábricas son solo funciones de `tests/factories.py` (fuera los fixtures `make_article` y `make_poem`), con `make_published_article`, `make_published_poem`, slugs de un contador común y `soup(client, url)`, que exige el 200: así salieron dos pruebas que pasaban mirando un 404. 66 pruebas de «no aparece» ganaron su control positivo, más los cuatro casos de PRU-8 (la portada, ahora con una prueba de consultas con una pieza de cada cosa o con cuatro). La prueba de la versión de los estáticos trabaja sobre una copia. El fixture `frozen_rate_limit_window` fija la ventana de django-ratelimit en las nueve pruebas que agotan o cuentan un límite: fallaban si sus peticiones cruzaban el cambio de minuto. Las dos pruebas de filas que comparaban la fecha local con una en UTC se arreglaron en B60, porque bloqueaban el CI de 21:00 a 24:00 en Santiago.

#### B62 · Herramientas de medición que no dan por bueno un error

**Hallazgos:** HER-6, HER-7 (fuentes) · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** C3

**Alcance.** La recomendación de HER-6:

- `capture.js` y `metrics.py` exigen un 200;
- `mutar.sh` corre primero sin mutar, y trabaja sobre un worktree temporal; admite recrear la base de pruebas, porque la base sale de las migraciones y, con el `--reuse-db` de `pytest.ini`, mutar una migración no surte efecto (se vio en B82);
- un `tools/ux/common.js` con la URL base, la ruta de Chrome y la lectura de las páginas;
- cada `metrics.json` guarda el commit, la versión del navegador y la huella de `datos.json`;
- una prueba de que cada ruta de `pages.txt` existe en `datos.json`.

De HER-7: la fuente de titulares se lee de `--display` en ejecución, una prueba compara los `@font-face` con NOTICE.md y se quita la referencia a `UMBRAL_CINTA`.

**Hecho cuando.** Una página que da 404 hace fallar `capture.js`, y cambiar la fuente de titulares no deja ninguna herramienta midiendo la anterior.

**Hecho (2026-11-04).** `capture.js` y `metrics.py` exigen el 200, y cada medición guarda el commit, el navegador y la huella de `datos.json`. `tools/ux/common.js` reúne la base, Chrome y `pages.txt`. `mutar.sh` corre la prueba primero sin mutar, en un worktree temporal y en un contenedor desechable con su propia base recreada (`test_resenas_mutar`), así que mutar una migración surte efecto sin envoltorios. La fuente de titulares se lee de `--display`; NOTICE.md y LICENSE ya no nombran Syne, y una prueba los ata a los `@font-face`. Otra exige que cada ruta de `pages.txt` exista en los datos de desarrollo.

#### B63 · Herramientas de desarrollo en su propia app

**Hallazgos:** HER-2 (puntos 1 y 2), MAN-2 (punto 3: la guarda común) · **Depende de:** B07 · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** C3

**Alcance.** La recomendación de HER-2:

- una app `apps.devtools` con los cuatro comandos, `seed_assets/` y `textos_largos/`, instalada solo con `DEBUG` o con `DJANGO_DEV_TOOLS=1`, y excluida de la imagen en `backend/.dockerignore`;
- una clase base de comando con una sola guarda y sin `--force`: exige `DEBUG` y que el entorno no se declare de producción (`DJANGO_ENVIRONMENT=production` en `docker-compose.prod.yml`).

Las pruebas fijan `settings.DEBUG = True`.

**Hecho cuando.** En la imagen de producción, `manage.py help` no lista los comandos de desarrollo, y ninguno acepta `--force`.

**Hecho (2026-11-04).** `seed_demo`, `seed_textos_largos`, `datos_de_desarrollo` y `seed_material_generico`, con sus datos, viven en `apps.devtools`, que se instala con `DEBUG` o `DJANGO_DEV_TOOLS=1` y queda fuera de la imagen de producción; `DevelopmentMarker` se queda ahí (en producción su tabla no existe y nada depende de ella). Heredan `DevelopmentCommand`, con una sola guarda (DEBUG, y que `DJANGO_ENVIRONMENT` no sea `production`, fijado en el compose de producción) y sin abreviaturas de opciones: Django aceptaba `--force` como abreviatura de `--force-color`. El job build-prod comprueba que la imagen de producción no ofrezca ninguno de los comandos, también con `DJANGO_DEBUG=1` y `DJANGO_DEV_TOOLS=1`.

#### B64 · Un solo camino para poblar desarrollo

**Hallazgos:** HER-3, HER-5, AGE-4 (punto 7) · **Depende de:** B63 · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** C3, C4

**Alcance.** De HER-3:

- `datos.json`, como estado canónico: el guion de preparación llama a `cargar`;
- la identidad, en un solo módulo;
- `seed_demo` pasa a fixture de pruebas o se retira;
- una función `is_placeholder(asset)` para los marcadores;
- un solo camino en el README y en CONTRIBUTING.

De HER-5:

- las filas que crean las migraciones no se exportan, o viajan con claves naturales;
- una prueba de que `cargar` no pisa las páginas que deja `migrate`;
- `exported_at` en el JSON, y las fechas desplazadas al cargar;
- el JSON no lleva el vector de búsqueda.

**Hecho cuando.** Una base nueva se puebla con un solo comando y queda como la del dueño, y cargar una copia vieja no pisa el texto legal vigente.

**Hecho (2026-11-05).** `datos_de_desarrollo cargar` es el único camino (lo llaman el guion de preparación y el job navegador; en una base ya poblada no hace nada). `seed_demo` se retiró: sus cuentas y sus datos personales no viajan (C4), y lo demás ya estaba en la copia. La identidad vive en `apps/devtools/identity.py` y `is_placeholder` en `apps/devtools/placeholders.py`. `datos.json` lleva `exported_at`, las fechas se desplazan al cargar, solo viajan los campos públicos (nunca una columna generada), las páginas legales no se exportan y las demás páginas viajan por su slug; `cargar` se niega antes de pisar una fila que ya existe. Ensayado en un proyecto aparte con una base nueva: las 258 filas quedan idénticas y el texto legal es el vigente.

#### B65 · Higiene del repositorio

**Hallazgos:** HER-8 (resto) · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Alcance.** Lo que queda de HER-8: la imagen maestra de la lámina, versionada junto al guion de sus variantes (si el dueño la tiene fuera del repositorio, se le pide), y el ruido de las siembras, determinista por pieza. Git LFS queda diferido.

**Hecho cuando.** Regenerar las variantes de la lámina desde el repositorio da los mismos bytes, y `--regenerar` con un elemento nuevo no cambia los bytes de los demás.

**Hecho (2026-11-05).** Las maestras de la lámina se reconstruyeron desde las variantes más grandes (como decidió el dueño) y viven en `apps/devtools/management/commands/lamina/`, en PNG partidas en franjas para no pasar de 2 MB por archivo; `generate_lamina_variants` rehace las 15 copias con parámetros fijos (AVIF con un solo hilo: con los hilos por defecto, los bytes cambiaban de una máquina a otra) y una prueba exige bytes idénticos. Las copias se sustituyeron una vez: no se distinguen de las anteriores (37 dB) y pesan un 12 % menos; visto bueno dado por Claude en nombre del dueño, con capturas en `tools/ux/out/higiene-del-repositorio/`. El grano de las siembras sale de una semilla por pieza, y `--regenerar` ya rehace la copia sin metadatos de cada archivo.

### Tanda 7 — Orden interno

#### B66 · Contratos de entidad completos

**Hallazgos:** ARQ-5 (puntos 1, 2 y 5), MAN-2 (punto 1) · **Depende de:** — · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** C3

**Alcance.**

- `get_absolute_url` en Work, Publisher, BookAuthor, Section y Tag, usado en las plantillas, en los sitemaps (`location` por defecto) y en la búsqueda;
- una sola función `url_for_person(slug, is_member)` para la regla de integrante o colaborador;
- `created_at` y `updated_at` en Event, Publication, PressMention, Partner y Recording, con una base abstracta, y `lastmod` en sus sitemaps.

**Hecho cuando.** Una prueba exige `get_absolute_url` a todo modelo con página, y ninguna plantilla arma con `{% url %}` la dirección de una entidad que lo tiene.

#### B67 · La app del sitio, por etapas

**Hallazgos:** ARQ-4, ARQ-8, WEB-8 (sondas, robots y favicon), ARQ-6 (presentadores) · **Depende de:** B15 · **Tamaño:** L · **Lanzamiento:** no · **Decisiones:** C3, C28

**Alcance.** La recomendación de ARQ-4, con C28, en dos PR.

- **Etapa 1:** `healthz`, `readyz`, `robots` y `favicon` pasan a `config/views.py` (WEB-8); las parciales comunes, a `templates/partials/`; se corrige el comentario de capas de `settings.py`.
- **Etapa 2:** una app `apps.site` con el pie, la portada (un constructor por bloque y una vista delgada), la búsqueda, los procesadores de contexto y los sitemaps. `is_editor` pasa al módulo de roles de B15, y los imports perezosos innecesarios suben al encabezado (ARQ-8). Un contrato de import-linter en el CI congela las aristas actuales.

Mover `SiteProfile` queda diferido.

**Hecho cuando.** El contrato de import-linter falla ante una arista nueva entre apps, y `content` ya no aloja lo transversal.

#### B68 · Una política de contenido y una tabla de proveedores

**Hallazgos:** SEG-4, ARQ-3 (proveedores, aliados y tinta) · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** C3

**Alcance.** La recomendación de SEG-4:

- `config/content_policy.py`, con `EMBED_PROVIDERS` y las listas de etiquetas y atributos;
- `csp.py` construye `frame-src` desde ahí, y `embeds.py`, el `help_text` y `richtext_init.js` leen de la misma fuente;
- decidir de forma explícita si las imágenes que admite nh3 se limitan al mismo origen;
- el prefijo del panel, con `reverse()`;
- pruebas de coherencia.

De ARQ-3: los grupos de aliados salen de `Partner.Kind`, con «Otros» para lo desconocido, y la tinta queda en una constante o comparada con `--ink`.

**Hecho cuando.** Las pruebas comprueban que `frame-src` contiene exactamente los hosts de los proveedores y que los `valid_elements` de TinyMCE coinciden con nh3.

#### B69 · La composición visual sale de las vistas

**Hallazgos:** WEB-3, FRO-1 (resto) · **Depende de:** B26 · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** —

**Alcance.** La recomendación de WEB-3: la vista se queda con las consultas, y los textos, los plurales y las comillas pasan a la plantilla; los números que comparten capas se emiten una vez, como atributo `data-` o propiedad CSS; un ayudante arma la URL del año de la agenda. Lo que queda de FRO-1:

- un módulo de cortes con nombre y una etiqueta `{% sizes … %}`, con una prueba de que cada corte existe en `site.css`;
- `--ease`, leída con `getComputedStyle`;
- pruebas de relación entre la fuente y las copias.

Además, unificar o justificar `TITULO_LARGO = 34` frente al umbral de 90 letras de §4 del registro.

**Hecho cuando.** Ningún `views.py` arma textos visibles, y cada número compartido entre capas tiene una sola fuente y una prueba de relación.

#### B70 · Parciales con contrato y filas sin N+1

**Hallazgos:** FRO-5 (puntos 1 a 3), WEB-4 · **Depende de:** B13 · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** C3

**Alcance.** De FRO-5:

- `include … only`, con parámetros explícitos y el contrato en la cabecera de cada parcial, y una prueba que renderiza cada una solo con lo que declara;
- el nivel de encabezado de las tarjetas, como parámetro;
- `_article_list` recibe la página aparte.

De WEB-4:

- `published().for_row()` en Article y en Poem, que se usa también como Prefetch;
- las reseñas se paginan, o la parcial falla si no recibe una página;
- la prueba de miniaturas cubre las cinco vistas, con 2 y con 6 filas.

**Hecho cuando.** Las cinco vistas cuestan las mismas consultas con 2 y con 6 filas, e incluir una tarjeta sin un parámetro declarado falla.

#### B71 · Recetas de plantilla compartidas

**Hallazgos:** FRO-6 · **Depende de:** B25, B29 · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** —

**Alcance.** La recomendación de FRO-6:

- una etiqueta que une con « · » y omite los vacíos;
- el título de la página, con un solo respaldo del nombre del sitio, el mismo que escribe el 500;
- las URL absolutas, con el ayudante de B29, y la imagen social, con la etiqueta de B25;
- `_index_head.html` en sección, etiqueta y colección;
- parciales para participantes, tapa y retrato o monograma;
- la cejilla y el umbral de título largo, como propiedades del modelo;
- en la vista previa de un texto sin publicar, la obra que reseña se enlaza solo si tiene ficha (hoy puede llevar a un 404; visto en B66);
- una clase de enlace total que incluye la regla de los enlaces secundarios.

**Hecho cuando.** Un separador sin año o sin país ya no deja un « · » colgando, y todas las páginas y el 500 toman el nombre del sitio de la misma fuente.

#### B72 · La cascada de site.css en capas

**Hallazgos:** FRO-4 · **Depende de:** B11, B58 · **Tamaño:** L · **Lanzamiento:** no · **Decisiones:** C26

**Alcance.** La recomendación de FRO-4, por etapas y con B11 como red:

- la página, marcada en el `<body>` (`data-pagina`) y usada por el CSS y por `cabecera.js`;
- la cascada en `@layer` (tokens, base, lienzo, componentes, estados e impresión), sin los prefijos que solo existen para ganar a reglas posteriores;
- los resultados de la búsqueda, estilizados por clase;
- fuera el panel para navegadores sin `:has()` (C26);
- `site.css`, partido por capas, y una escala de `z-index` en tokens.

La poda de comentarios va en B78.

**Hecho cuando.** Ninguna regla usa especificidad de más solo para ganarle a otra, la prueba de humo sigue pasando y las capturas de `tools/ux/` a 951 px no cambian.

#### B73 · Navegación de una sola fuente

**Hallazgos:** FRO-9 · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** D35 (decisión visual del dueño)

**Alcance.** La recomendación de FRO-9. Antes de unificar, se le muestra al dueño, con alternativas, dónde van Prensa y Aliados («Colectivo» o «Prensa y gestión») y en qué orden van Agenda y Trayectoria y Registros y Publicaciones, que hoy difieren entre la barra, la sub-fila y el mapa. Después, una estructura en Python de la que salen la barra, la sub-fila, el mapa del pie y el menú del teléfono.

**Hecho cuando.** Cambiar un enlace en la estructura lo cambia en la barra, en el pie y en el menú del teléfono (prueba).

#### B74 · Guiones con un módulo común

**Hallazgos:** FRO-10 · **Depende de:** B11 · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** C3

**Alcance.** La recomendación de FRO-10:

- un `static/js/common.js`, o módulos ES (compatibles con `script-src 'self'`), con los ayudantes que hoy están copiados, que conservan sus nombres;
- un montaje idempotente, registrado también con `htmx.onLoad`;
- ESLint pasa a exigir el dialecto que fijó B11.

**Hecho cuando.** Ningún ayudante está copiado en dos guiones, y montar dos veces un componente no duplica sus escuchas.

#### B75 · Convenciones HTTP

**Hallazgos:** WEB-7, WEB-8 (resto), MAN-2 (punto 2), AGE-4 (punto 4) · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** C3

**Alcance.** De WEB-7: un ayudante `paginate(request, qs, per_page=12)` en todas las vistas, que responde 404 ante valores no enteros o fuera de rango y deja en la petición la página servida; el canonical añade `?page=N` solo si esa página se sirvió. Lo que queda de WEB-8:

- `@vary_on_headers("HX-Request")`, y el fragmento decidido por `HX-Target`;
- `require_http_methods` y `require_safe`;
- 429 con `Retry-After` en las páginas completas, desde un decorador `rate_limited(rate)` que envuelve ratelimit (MAN-2);
- `FileNotFoundError` convertido en `Http404` en `submission_file`;
- el bloque de texto completo, en `transaction.atomic()`.

De la ronda de vistos buenos del 2026-11-11: la cuenta de la paginación dice «13 de 13 textos», y no «13–13 de 13 textos», cuando la página enseña una sola pieza.

**Hecho cuando.** `?page=0`, `?page=99999` y `?page=01` dan 404, y la respuesta de `/buscar/` declara `Vary: HX-Request`.

#### B76 · Rendimiento menor

**Hallazgos:** REN-2 (lo opcional), REN-5, REN-6, REN-7, AGE-4 (punto 5) · **Depende de:** — · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** C21

**Alcance.**

- De REN-5: el perfil se lee una vez por petición, de forma perezosa y con sus relaciones precargadas, con un ayudante para las vistas y los feeds; fuera la copia `profile` del contexto del dossier.
- De REN-6: la galería precarga tres fotos por evento, con un `Count` aparte, y la tirada, una; la galería se pagina como los demás índices (C21); `only()` en los sitemaps; `cache_page` de una hora en el sitemap y en los feeds; respuestas 304 con `ConditionalGetMiddleware`.
- De REN-7: las hojas del sitio (`STYLESHEETS`, en `config/staticfiles.py`) se sirven sin comentarios ni espacios, quitados en `post_process` antes del hash, comprobando los `url()` de las fuentes y las precargas.
- De REN-2, lo opcional que B52 no hizo: Caddy sirve los `.gz` que ya escribe el almacenamiento (`precompressed gzip` en el `file_server` de `/static/`), o el almacenamiento deja de escribirlos.
- Los `sizes` que no coinciden con lo que se pinta, medidos en B69 a 951 px: la galería pide 294 px y pinta 579, y las tapas del catálogo, 240 y 273 (salen borrosas); el pliego, el retrato de «Las voces», la cubierta del texto y el mosaico piden de más; en el teléfono, la hoja de contactos pide 96 y pinta 64; y `MOSAIC_WIDTH` (1320) no sigue al carril de 1440 desde 1600 px. Cambia la imagen que se descarga: se le enseña al dueño.
- La ficha de una editorial hace una consulta por publicación, vista en B70: `publisher_detail` trae las publicaciones solo con su tapa (`select_related("cover")`), y `_publication_card` pinta `pub.publisher.name`.
- Los índices de publicaciones y de registros precargan a quienes participan, que sus tarjetas no enseñan: una consulta de más por página, vista en B71.

Medir el LCP en la vista previa de producción antes y después, como pide §4 del registro.

**Hecho cuando.** La portada y el dossier leen el perfil una vez; la galería con 30 eventos cuesta las mismas consultas que con 3; ninguna hoja servida tiene comentarios; un estático pedido a Caddy con `Accept-Encoding: gzip` sale del `.gz` ya escrito, o en `staticfiles/` no queda ningún `.gz`.

#### B77 · Nombres trampa y rótulos completos

**Hallazgos:** MAN-1 (punto 2), AGE-4 (punto 8) · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** C3

**Alcance.** Con C3:

- `stats()` devuelve `festivals_and_fairs` para la suma y `festivals` solo para los festivales, y se corrigen su docstring y los comentarios de `test_agenda.py`;
- fuera la clave `integrantes` del contexto de la portada;
- se completan los `verbose_name` que faltan, con una prueba de rótulos que recorre todos los campos (hoy salen en inglés, por ejemplo, «Type» y «Author email» en la ficha de un envío y las cabeceras de las notas editoriales);
- `EditorialNote`, `CollectionArticle` y `CollectionPoem`, los modelos del panel que usan el `__str__` de Django, tienen uno propio: hoy cada fila de las notas editoriales dice «EditorialNote object (N)».

Las anotaciones de tipo del punto 4 de MAN-1 no entran: siguen diferidas («mypy + type hints incremental», §3 del registro). De ese punto, `string_if_invalid` va en B57.

**Hecho cuando.** Ninguna clave del contexto tiene una gemela con otro significado, y un campo sin `verbose_name` o un modelo del panel sin `__str__` propio hacen fallar la prueba de rótulos.

#### B78 · Comentarios que dicen el presente

**Hallazgos:** AGE-3 (la pasada), ARQ-7 (docstrings de módulo), OPE-8 (identificadores externos), SEG-2 (referencias «S-NN») · **Depende de:** B03 · **Tamaño:** L · **Lanzamiento:** no · **Decisiones:** —

**Alcance.** El punto 2 de AGE-3, área por área, con un PR por app y otro para las hojas del sitio:

- fuera los «Antes…», «Medía…» y «el dueño…», y los identificadores de decisión y de sesión;
- queda, en una frase, la restricción vigente que explica el código;
- el registro de decisiones se enlaza solo donde hace falta.

Cada PR baja la línea base de B03.

**Hecho cuando.** La línea base de identificadores queda en cero fuera de las migraciones (o en una lista corta de excepciones justificadas), y los comentarios de las hojas solo explican restricciones.

#### B79 · La suite, por componente

**Hallazgos:** PRU-7 · **Depende de:** B61 · **Tamaño:** L · **Lanzamiento:** no · **Decisiones:** —

**Alcance.** La recomendación de PRU-7, con un PR por app:

- `tests/<app>/test_<comportamiento>.py`, con los duplicados fusionados y docstrings que enuncian la regla vigente;
- `__init__.py` en cada subcarpeta (conservando `import tests.factories`), o `--import-mode=importlib`;
- comparar `pytest --co -q` antes y después;
- actualizar las referencias del registro de decisiones a los archivos de prueba.

**Hecho cuando.** El número de pruebas no baja, salvo por duplicados fusionados que el PR lista, y ningún archivo de prueba se llama como una decisión o un lote.

#### B84 · TinyMCE 8 u otro editor

**Hallazgos:** fuera de la auditoría: el PR #233 de Dependabot, abierto al cerrar B52 · **Depende de:** B52 · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** C33

**Qué pasa.** TinyMCE se queda en 7.9.3 (C33). La 8 es un salto mayor y cambia la licencia: la 8.10.1 ofrece «GPL v2 o posterior, o los términos de Tiny», pero añade que usarla supone aceptar los términos de Tiny, y npm ya no la registra como GPL.

**Alcance.**

- el dueño lee la licencia y decide;
- si sigue TinyMCE, se prueba el editor del panel con la 8 (los complementos que pide `richtext_init.js`, la configuración de la licencia y la CSP) y se actualiza con `tools/vendor/update.py`;
- si no, se elige otro editor, autoalojado y compatible con la CSP del panel.

**Hecho cuando.** El panel edita y guarda un texto con el editor elegido, sin errores de consola ni de CSP, y `tools/vendor/update.py check` pasa.

#### B85 · La búsqueda recorta la consulta por palabras

**Hallazgos:** fuera de la auditoría: visto en B61, al probar la búsqueda larga · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** La vista recorta la consulta a `SEARCH_MAX_QUERY` (120 caracteres) carácter a carácter. Si el corte cae a mitad de una palabra, el pedazo que queda entra en la búsqueda, que exige todas las palabras (`SearchQuery` en modo `plain`), y no encuentra nada: pegar un verso largo puede no encontrar el poema que lo contiene. La prueba de la búsqueda larga (`test_search_hardening.py`) alinea la consulta para no caer en ese caso.

**Alcance.**

- el tope sigue en 120 caracteres, pero si el corte parte una palabra, esa palabra queda fuera entera; una consulta sin espacios dentro del tope se recorta como hoy;
- el cambio va donde viva la vista de la búsqueda: hoy `apps/content/views.py`, y la etapa 2 de B67 la muda a `apps.site`;
- una prueba con el carácter 120 a mitad de una palabra, que falla si se vuelve a cortar por carácter.

**Hecho cuando.** Una búsqueda de más de 120 caracteres cuyo corte cae a mitad de una palabra encuentra el texto que piden sus palabras enteras, y al SQL siguen llegando como mucho 120 caracteres.

#### B86 · Las imágenes de otro sitio se copian al guardar

**Hallazgos:** fuera de la auditoría: la decisión de B68 sobre las imágenes del HTML de autor · **Depende de:** B68 · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** C34

**Qué pasa.** Desde B68, el HTML de autor solo muestra imágenes del propio sitio: una imagen de otro sitio pegada en el editor se quita al sanear. Cargarla desde fuera le daría a ese sitio la IP y el navegador de quien lee, y la política de seguridad la bloquea. El dueño eligió admitirlas copiadas al sitio (C34).

**Alcance.**

- al guardar un texto o un poema, cada imagen de otro sitio se descarga y se guarda como imagen del sitio por el servicio de imágenes (sin metadatos, C13; hasta 12 MB, JPEG, PNG o WebP, C7), y el HTML pasa a apuntar a la copia;
- la descarga, acotada: solo `https`, sin direcciones internas ni redirecciones hacia ellas, con tiempo y tamaño máximos;
- si no se puede copiar, la imagen se quita y el panel lo dice, sin impedir el guardado;
- la limpieza de archivos y la exportación de desarrollo conocen las copias.

**Hecho cuando.** Un texto guardado con una imagen de otro sitio la muestra desde el propio sitio; ninguna página pública pide una imagen a otro origen (prueba), y una dirección interna o un archivo que no es una imagen no se descargan.

#### B87 · Los enlaces de YouTube en todas sus formas

**Hallazgos:** fuera de la auditoría: visto en B68, al atar los reproductores a `config/content_policy.py` · **Depende de:** B68 · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** El patrón de YouTube de `EMBED_PROVIDERS` no reconoce los enlaces de los *shorts* (`/shorts/<id>`), los de `/embed/<id>` y `/live/<id>`, ni un `watch` con el `v` después de otro parámetro (`watch?si=…&v=<id>`). Un registro con un enlace así no muestra el reproductor: cae al botón «Ver / escuchar ↗».

**Alcance.**

- el patrón de YouTube reconoce esas formas y saca de todas el mismo identificador, y el reproductor sigue saliendo de `youtube-nocookie.com`;
- una prueba por cada forma de enlace, con su control: un enlace que no es de un video sigue cayendo al botón.

**Hecho cuando.** Un registro con cualquiera de esas formas muestra el reproductor, y `frame-src` no cambia.

#### B88 · La cápsula que se abre con el teclado busca con todo su ancho

**Hallazgos:** fuera de la auditoría: visto en B72, al comparar los estados de la cabecera · **Depende de:** B72 (etapa 1: la marca de la portada) · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** D16

**Qué pasa.** Arriba de la portada no hay cabecera: la cápsula aparece cuando el teclado llega a ella. Si desde ahí se abre la lupa, la cápsula se queda en 167 px a 951, con un campo de 30 px y los resultados en una columna de una letra. La regla que le da a la cápsula su ancho mientras se busca solo cubría la cápsula al bajar.

**Alcance.**

- la cápsula busca con el mismo ancho en sus dos estados: al bajar y, abierta con el teclado, arriba de la portada;
- la prueba de humo abre la lupa con el teclado arriba de la portada, busca y compara el ancho de la cápsula, del campo y de los resultados con los de la cápsula al bajar, a 951 y a 375 px.

**Hecho cuando.** Arriba de la portada, abrir la lupa con el teclado y buscar se ve igual que en la cápsula al bajar.

#### B89 · Cuatro detalles a la vista

**Hallazgos:** fuera de la auditoría: vistos en la tanda 7 y aprobados por el dueño en la ronda de vistos buenos (2026-11-11) · **Depende de:** B72 · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.**

- En la página de quien colabora (`/colaborador/<slug>/`), los poemas no repiten su firma y los textos sí: `contributor_detail.html` no le pasa `sin_firma_de` a la lista de textos. La ficha de integrante sí se lo pasa.
- En las fichas de obra, editorial y autor quedan unos 96 px entre el filete y el título de la sección, más que en las demás fichas.
- El borde de error del campo del boletín no se ve nunca: `.newsletter input[type=email]` le gana a `.newsletter [aria-invalid="true"]`, que va después. La prueba de las reglas que ganan por una parte de su selector que no elige nada lo tolera (`TOLERATED`, en `test_css_selectors_match.py`).
- Con el foco, un `.btn` cambia sus esquinas de 3 a 2 px, porque le gana el anillo de foco. El botón del formulario conserva las suyas (`--r-1`).

**Alcance.**

- en la página de quien colabora, los textos no repiten su firma, como los poemas;
- en esas tres fichas, entre el filete y el título, el mismo aire que en las demás;
- el campo del boletín con un error lleva su borde de error, y sale la tolerancia de la prueba;
- con el foco, cada botón conserva sus esquinas.

**Hecho cuando.** Cada caso tiene capturas de antes y después a 951 y 390 px, y la prueba de especificidad no tolera nada.

#### B90 · La vista previa no enlaza a lo que no se ve

**Hallazgos:** fuera de la auditoría: visto en la tanda 7 y aprobado por el dueño en la ronda de vistos buenos (2026-11-11) · **Depende de:** B71 · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** C35

**Qué pasa.** En la vista previa de un texto o de un poema sin publicar, el nombre de quien firma sin nada publicado enlaza a su página, que da 404. Pasa en `_firmas_lectura` y en el «Más de» de `article_pie` y de `poem_pie`. En la vista previa de una publicación sin publicar pasa lo mismo con su editorial.

**Alcance.**

- en una vista previa, lo que no tiene página pública se nombra sin enlace (C35), y lo que la tiene sigue enlazado;
- pruebas por HTTP con los grupos reales del equipo, cada una con su control positivo.

**Hecho cuando.** Ningún enlace de una vista previa lleva a un 404.

#### B91 · Cuatro detalles del panel

**Hallazgos:** fuera de la auditoría: vistos en B77 · **Depende de:** B77 · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** C3

**Qué pasa.**

- El aviso de Django para un campo único lleva su rótulo, y desde B77 no concuerda en género: «Ya existe Artículo con este Dirección.», «… con este Cuenta». Pasa con los 16 campos únicos del panel: las 14 direcciones, la cuenta de quien colabora y la publicación del colectivo de una obra. Con la dirección de un registro ya pasaba desde D21.
- La bitácora de un texto o de un poema (`EditorialTransitionInline`) enseña los estados sin traducir (`in_review`, `changes_requested`): `from_status` y `to_status` no tienen `choices`, y el nombre de cada entrada los copia tal cual.
- Los cinco selectores dobles del panel (`filter_horizontal`: las etiquetas, los participantes de un registro, de un evento y de una publicación, y la autoría de una obra) dicen, por ejemplo, «etiquetas Disponibles», «etiquetas elegidos» y «Eliminar todos etiquetas». Son las traducciones de Django, que ponen el rótulo en minúscula delante de un adjetivo en masculino.
- A 951 px, las columnas «Autor» y «Fecha» de las notas editoriales de un artículo quedan fuera hasta desplazarse a la derecha. Además, cada nota lee a su autor con una consulta.

**Alcance.**

- cada campo único lleva su propio aviso, que concuerda con su rótulo («Ya hay un artículo con esta dirección.»), y una prueba recorre los campos únicos de los modelos del proyecto y falla si uno usa el de Django, con su control;
- la bitácora nombra cada estado como el resto del panel, en sus columnas y en el nombre de cada entrada;
- los selectores dobles se leen en castellano correcto;
- las notas editoriales caben a 951 px con sus cuatro columnas a la vista, y sus autores llegan en la misma consulta que las notas.

**Hecho cuando.** El aviso de un campo único, la bitácora y los selectores dobles se leen en castellano correcto, cada uno con su prueba por HTTP con los grupos reales, y a 951 px las notas editoriales enseñan sus cuatro columnas sin desplazarse, con capturas de antes y después.

#### B92 · El reproductor de YouTube y Vimeo suena con un solo clic

**Hallazgos:** fuera de la auditoría: visto en B78 (etapa 4), al cotejar el comentario del reproductor · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** sí · **Decisiones:** —

**Qué pasa.**

- Tras el clic en la placa, `embeds.js` inserta el iframe sin `referrerpolicy`. Rige entonces la política de la página, `same-origin` (la de Django por defecto), y la petición a `youtube-nocookie.com` sale sin `Referer`.
- YouTube exige ese dato a sus reproductores incrustados: sin él enseña «Video player configuration error · Error 153» en lugar del video. Se probó en Chromium con un video que admite incrustarse. Sin el atributo, falla; con `referrerpolicy="strict-origin-when-cross-origin"` en el iframe, la petición lleva solo el origen del sitio y el video carga.
- Vimeo pide lo mismo a los videos que restringen en qué dominios se ven.
- El iframe tampoco delega `autoplay`, así que tras pulsar la placa hay que volver a pulsar dentro del reproductor.

**Alcance.**

- el iframe que inserta `embeds.js` lleva `referrerpolicy="strict-origin-when-cross-origin"`: el proveedor recibe solo el origen del sitio, y solo después del clic;
- el iframe delega `autoplay` y pide reproducir al cargar, porque el clic en la placa ya es la orden de la persona;
- una comprobación en `tools/ux/browser-smoke.js`, en un navegador real y sin depender de la red del proveedor, de la política de referente y de los permisos del iframe insertado, con su mutación;
- los comentarios del reproductor (`embeds.js`, `_player.html` y `test_embed_consent.py`) dicen lo que recibe el proveedor tras el clic.

**Hecho cuando.** Un registro con un video de YouTube se reproduce con un solo clic en la placa, y antes del clic la página sigue sin contactar con el proveedor.

### Tanda 8 — Lo que dejó la tanda 7

#### B93 · Garantías con su prueba

**Hallazgos:** fuera de la auditoría: vistos en la tanda 7, al repasar los comentarios (B78) y al mudar la suite (B79) · **Depende de:** — · **Tamaño:** M · **Lanzamiento:** sí · **Decisiones:** —

**Qué pasa.**

- `RedactTokensFilter` (`config/redaction.py`) falla abierto. Si `record.getMessage()` lanza, el filtro deja pasar el registro, y `logging` escribe en stderr su `msg` y sus `args` sin redactar. La regla 6 pide que los controles de privacidad fallen cerrados.
- Estas garantías se afirman en el código, y ninguna prueba las vigila (regla 5):
  - las notas editoriales no salen del panel;
  - la tarea del boletín recibe solo el id;
  - el correo de quien se suscribe es de solo lectura en el panel;
  - la descarga de un adjunto lleva `attachment` y `nosniff`;
  - la purga de `AccessLog` y de `AccessFailureLog`;
  - el validador de docx y odt no descomprime;
  - las respuestas por `X-Accel-Redirect` (el audio y los PDF protegidos): el CI no comprueba su `nosniff` ni su CSP;
  - el servicio de respaldo no recibe `env_file`;
  - el paso de `/media/` del CI no comprueba `Referrer-Policy` ni `X-Frame-Options`;
  - los SVG del panel que quedan en `STATIC_ROOT` no traen guiones;
  - `tools/ci/decision_refs.py`, que hace fallar el CI si crecen las referencias, no tiene prueba propia.
- Dos copias de un dato, sin una prueba que las ate (regla 3):
  - la página del enlace de confirmación caducado dice «48 horas», que es `CONFIRM_TOKEN_TTL`;
  - el compose de producción rechaza un `SITE_ADDRESS` vacío (`:?`), y envguard lo acepta.
- A `.env.prod.example` le faltan `CACHE_MEM_LIMIT` y `CACHE_CPUS`. El servicio `cache` de producción no lleva `cap_drop`, aunque no guarda nada en disco: el motivo por el que no lo llevan `db` y `redis`, preparar su directorio de datos, no le aplica.

**Alcance.**

- el filtro falla cerrado: un registro cuyo mensaje no se puede formatear no deja en la salida nada sin redactar, y una prueba lo vigila, con el control de que un mensaje que sí se formatea sigue saliendo, redactado;
- cada garantía de la lista, con su prueba y su control positivo: por HTTP cuando la ve o la usa una persona, y en el CI cuando es de Caddy o del compose de producción;
- «48 horas» sale de `CONFIRM_TOKEN_TTL`, y envguard y el compose dicen lo mismo de `SITE_ADDRESS`, o una prueba ata cada copia a su fuente;
- `.env.prod.example` documenta los límites del servicio `cache`, y el servicio arranca sin capacidades (`cap_drop: [ALL]`).

**Hecho cuando.** Romper cualquiera de esas garantías hace fallar una prueba (cada una con su mutación en el PR), y un registro que no se puede formatear no deja en la salida nada sin redactar.

#### B94 · El correo del boletín

**Hallazgos:** fuera de la auditoría: visto en B79 (etapa 5), al mudar las pruebas del boletín · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** sí · **Decisiones:** —

**Qué pasa.**

- Los reintentos de `send_confirmation_email` (`apps/community/tasks.py`) van al revés. Un rechazo temporal del destinatario (un 4xx, como el de una lista gris) llega como `SMTPRecipientsRefused`, que no se reintenta nunca. Un `SMTPDataError` con un 5xx, que es definitivo, se reintenta ocho veces, porque hereda de `OSError`.
- El `help_text` de `confirmation_error` dice que solo el rechazo de la dirección no se reintenta, y tampoco se reintentan el remitente rechazado, unas credenciales que no valen ni una extensión que el servidor no admite. Corregirlo pide una migración.
- La página de un enlace de confirmación caducado dice «o ya se usó», pero un enlace usado da 404, porque el token es de un solo uso: esa frase no la ve nadie.
- `test_email_task_does_not_swallow_smtp_errors` (`tests/community/test_newsletter.py`) promete «sin fail_silently», pero parchea `EmailMessage.send`: con `fail_silently=True`, sigue pasando.

**Alcance.**

- se reintenta lo temporal (4xx) y no lo definitivo (5xx), sea cual sea la excepción que lo trae, con una prueba de cada caso que simula la respuesta del servidor;
- el `help_text` dice lo que se reintenta y lo que no, con su migración;
- el aviso del enlace caducado dice solo lo que puede pasar;
- la prueba del correo sin `fail_silently` falla si la tarea se lo pone.

**Hecho cuando.** Una lista gris no le cuesta la confirmación a nadie, porque el correo sale al reintentar, y un rechazo definitivo queda en el panel al primer intento.

#### B95 · El panel en castellano, segunda vuelta

**Hallazgos:** fuera de la auditoría: vistos en B91, fuera de su alcance · **Depende de:** B91 · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** C3

**Qué pasa.**

- Las restricciones condicionales y las de expresiones no tienen aviso propio: al violarse, el panel enseña su nombre interno («uniq_work_isbn», «suscriptor_email_ci»).
- En siete inlines, un duplicado nombra los campos por su nombre interno: «Por favor corrija el dato duplicado para article y contributor…».
- En las notas editoriales, la columna «Autor» enlaza a `/admin/auth/user/N/change/`, que solo puede abrir un superusuario.
- Dos mensajes del flujo editorial enseñan claves internas: «No se puede 'publish' desde el estado 'in_review'.» (`apps/content/workflow.py`) y «1 artículos → 'submit'.» (`apps/content/admin.py`), que además no concuerda en número.
- Dos textos de Django: «Agregar Nota editorial adicional» lleva una mayúscula a media frase, y la ayuda «Mantenga presionado "Control"…» sale bajo los selectores dobles, donde no aplica.

**Alcance.**

- cada restricción condicional o de expresiones lleva su aviso, que concuerda con sus rótulos, y la prueba de B91 que recorre los campos únicos recorre también estas restricciones, con su control;
- los duplicados de un inline se nombran con los rótulos de sus campos;
- la columna «Autor» no enlaza a donde quien mira no puede entrar;
- los mensajes del flujo editorial nombran las acciones y los estados como el resto del panel, y concuerdan en número;
- «Agregar nota editorial adicional», y la ayuda del selector múltiple fuera de los selectores dobles.

**Hecho cuando.** Cada caso tiene su prueba por HTTP con los grupos reales, y en el panel no queda a la vista ninguno de esos nombres internos.

#### B96 · La suite, segunda vuelta

**Hallazgos:** fuera de la auditoría: lo que dejaron fuera las etapas 2 a 7 de B79, caso por caso y con sus líneas, en «Lo que queda fuera» de los PR #297, #300, #301, #303, #304 y #305 · **Depende de:** B79 · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** C3

**Qué pasa.** B79 mudaba pruebas y fusionaba duplicados sin cambiar lo que comprueba ninguna. Lo que vio y no cumple la regla 10 (las rutas, desde `backend/tests/`):

- `RequestFactory` donde hace falta HTTP: `config/test_security_csp.py`, `config/test_antiabuse.py`, `content/test_admin.py`, `content/test_admin_acciones_por_rol.py`, `showcase/test_showcase.py` y el `_peticion` de `people/test_admin_hardening.py`;
- pruebas que leen la declaración y no lo que pasa: `resp.context`, `_meta`, los ajustes, el accesor del ORM, el fuente de las plantillas o literales de `estante.js` y `dossier.js`;
- pruebas de «no aparece» sin control positivo, y pruebas que buscan en la página entera y pasan gracias al pie;
- ninguna prueba ejercita el reintento de una tarea: tres solo leen su política;
- datos que no distinguen lo que vigilan (`submissions/test_constraint_migrations.py`) y un nivel de registro sin afirmar (`media/test_image_service.py`);
- nadie prueba `embed_provider("")`: si con el enlace vacío diera «YouTube», la suite no lo vería;
- el techo de consultas de la búsqueda no tiene holgura y depende del orden;
- `test_bounded_waits` falla si no existe la base que nombra `POSTGRES_DB`;
- `test_contraste_paleta` mide «sobre las bandas» contra el blanco.

Y de orden:

- ayudantes repetidos que caben en `tests/factories.py` (`_imagen`, `_form_data`, `_pending`, `_body`, `_publish`, `_submission` y los de imagen);
- imports dentro de las pruebas, `noqa` que sobran y líneas de más de 100 caracteres;
- mensajes de `assert` y nombres que cuentan historia. Dos, con su nombre propuesto: `test_los_formatos_sin_contenedor_no_cambian` (`submissions/test_firma_zip.py`) → `test_formats_without_a_container_skip_the_index_check`, y `test_the_types_on_offer_keep_their_names_and_their_keys_lose_the_accents` (`submissions/test_submissions.py`) → `test_each_type_on_offer_has_its_name_and_an_unaccented_key`;
- seis archivos de `content/` sin docstring de módulo: admin, models, permissions, poems, views y workflow.

**Alcance.** Cada caso de esas listas, corregido o descartado con su motivo en el PR. Una prueba que cambia lo que comprueba lleva su mutación. Los solapes parciales que B79 dejó como estaban siguen fuera.

**Hecho cuando.** Ninguna prueba de las listas lee lo que la regla 10 no deja leer, cada prueba de «no aparece» tiene su control positivo, y no queda ninguno de los ayudantes repetidos.

#### B97 · Las reglas 1, 2, 6 y 9 en el código

**Hallazgos:** fuera de la auditoría: vistos en B78 y B79, al repasar los comentarios y al mudar la suite; en B93 (#310), la copia de los entornos del CI, y en B94 (#312), las dos tareas sin sus límites · **Depende de:** — · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** C8, C17

**Qué pasa.**

- Tres tareas declaran su reintento, pero no sus límites de tiempo, y corren con los globales, 30 s el blando y 60 s el duro (regla 9): `publish_due_items` (`apps/content/tasks.py`), `send_confirmation_email` (`apps/community/tasks.py`) y `purge_stale_pii` (`apps/submissions/tasks.py`).
- Dos lecturas a mano de lo publicado (regla 2): `published_recording` (`apps/content/models.py`) lee `.published`, y `event_detail` (`apps/agenda/views.py`) filtra `r.published`.
- El `except OSError` de `version_estaticos` (`config/context_processors.py`) vuelve sin registrar nada (regla 6).
- Dos cosas fuera de su sitio (regla 1): `seccion_aporta` es un cálculo visual dentro del modelo, y la etiqueta `social`, que pinta el sitio entero, vive en `apps/media`.
- Código que no hace nada que se vea: `SanitizedBodyMixin` (`apps/content/admin.py`) no añade nada observable, `press_index` pide `select_related("logo")` y no pinta logos, y `available_transitions` solo la usan las pruebas.
- El reproductor de Vimeo no pide `dnt=1`.
- Con Redis caído, cada 503 deja un ERROR de `django.request` solo en la consola, porque Sentry ignora ese logger.
- El id `search-results` está en `apps/site/views.py`, en `buscador.js` y en `tools/ux/browser-smoke.js`, sin una prueba que los ate (regla 3).
- `ENTORNOS_CI` (`tests/config/test_envguard.py`) copia a mano los entornos de los tres pasos del CI que arrancan con `DEBUG=0`, y ninguna prueba ata la copia a `ci.yml`: si un paso cambia su entorno, la prueba sigue pasando con el viejo (regla 3).

**Alcance.**

- las tres tareas declaran sus límites;
- lo publicado se lee con su QuerySet, también en esas dos;
- `version_estaticos` registra el error con su nivel;
- `seccion_aporta`, a un templatetag, y la etiqueta `social`, a `apps/site`;
- fuera lo que no hace nada, o una prueba de lo que hace;
- el reproductor de Vimeo pide `dnt=1`;
- con Redis caído, el 503 llega a Sentry, agrupado y sin datos personales;
- el id del panel de resultados sale de una fuente, o una prueba ata las copias;
- los entornos de esos tres pasos se leen de `ci.yml`, o una prueba ata la copia.

**Hecho cuando.** Cada caso tiene su prueba, con su mutación, y la regla que rompía se cumple.

#### B98 · Imágenes y medidas

**Hallazgos:** fuera de la auditoría: medido en B76 (#276) y en B86 (#302), fuera de su alcance · **Depende de:** B76, B86 · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.**

- Donde las columnas dependen de cuántas piezas hay (`:has`, `auto-fit`), `sizes` no puede saberlo y pide de más. Pasa con la galería entre 987 y 1100 px (de un 79 a un 100 % de más), con los registros del índice, el retrato del colectivo, las tapas del catálogo, el afiche de la agenda y la miniatura de una fila, recortada con `cover`.
- Las tapas de la ficha de una editorial piden 241 px y se pintan a 174 cuando hay cuatro títulos. La rejilla cambia a 900 px con `:has`, un corte que no está en `breakpoints.py`.
- Las copias de 240, 480, 960 y 1440 px saltan de archivo por un píxel junto al límite. Una copia de 720 obligaría a regenerar los derivados.
- El HTML crece de 1,4 a 4,9 KB (de 95 a 170 B con gzip) por los `sizes` más largos.
- Si el guardado de un texto falla después de copiar sus imágenes de otro sitio (una consulta que pasa de `statement_timeout`), la fila de la copia se deshace y su archivo queda en el volumen sin dueño, como pasa hoy con una subida que falla igual.
- TinyMCE reescribe una dirección propia como `../../../../media/…` (`convert_urls` y `relative_urls`). El registro de imágenes la resuelve desde la ficha, como el navegador, y una prueba lo vigila.
- Un guardado que esté copiando durante un despliegue tiene el `graceful_timeout` de gunicorn (30 s), lo mismo que el presupuesto del guardado.

**Alcance.**

- donde las columnas dependen de cuántas piezas hay, `sizes` pide lo que se pinta, medido antes y después en cada lista a 951 y a 390 px;
- el corte de 900 px, con nombre en `breakpoints.py`;
- con la medida, se decide si la escalera de copias gana una de 720 px, que regenera los derivados;
- los archivos de una copia cuyo guardado falla no quedan sin dueño;
- TinyMCE guarda las direcciones propias desde `/media/`;
- el `graceful_timeout` de gunicorn deja terminar al guardado más largo.

**Hecho cuando.** En cada lista medida, `sizes` no pide más de lo que se pinta; un guardado que falla no deja archivos sin dueño, y el editor guarda direcciones que empiezan por `/media/`.

#### B99 · Diez detalles de las herramientas

**Hallazgos:** fuera de la auditoría: vistos en la tanda 7 · **Depende de:** B93 · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.**

- bandit corre en el CI, fijado en 1.9.4, pero no está en `requirements-dev`: en el contenedor `web` hay que instalarlo a mano, y se pierde al reconstruirlo.
- El `# nosec B308, B703` de `apps/content/templatetags/authored.py` tapa un aviso que no existe: bandit dice «nosec encountered (B703), but no failed test».
- `tools/ci/decision_refs.py` cuenta como la decisión C3 el `%C3` de una dirección codificada, el primer byte de una letra con tilde (`%C3%A1` es «á»).
- pip-compile avisa de que pip no va fijado, y lo fijan el Dockerfile y el CI.
- Dos líneas de `tools/vendor/update.py` pasan de 100 caracteres.
- La prueba de humo no entra al panel: el editor y los guiones del panel no se prueban en un navegador.
- La prueba de humo mira el foco del correo rechazado en cuanto carga la página, y el foco lo pone `autofocus`, que Chrome puede aplicar después. En main falló una vez a 951 px («el foco está en «undefined»», ejecución 44525216836, en `1172282`) y pasó al relanzarla sobre el mismo commit.
- El `notices.txt` de TinyMCE dice DOMPurify 3.3.2, y se sirve la 3.4.11.
- Dos filas de la tabla de `tools/ux/README.md` cuentan historia («pasos 13 y siguientes»).
- El video de YouTube de los datos de desarrollo sale como «no disponible».

**Alcance.**

- bandit en `requirements-dev`, con la versión del CI de una sola fuente, o una prueba que las ate;
- fuera el `nosec` que no tapa nada;
- `decision_refs.py` no cuenta lo que va codificado en una dirección, con su caso en la prueba que le da B93;
- pip-compile compila sin ese aviso;
- las dos líneas de `update.py`, partidas;
- la prueba de humo entra al panel y abre el editor de un texto;
- la prueba del correo rechazado espera al foco, con un plazo;
- lo vendorizado dice la versión de DOMPurify que se sirve;
- el README de `tools/ux` dice el presente;
- los datos de desarrollo llevan un video que se puede ver incrustado.

**Hecho cuando.** bandit corre en el contenedor recién reconstruido sin instalar nada a mano y sin avisos, y la prueba de humo pasa por el editor del panel.

#### B100 · Los huecos de la agenda y del dossier, a 64 px

**Hallazgos:** fuera de la auditoría: vistos al cerrar la tanda 7; el dueño eligió igualarlos el 2026-11-19 · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.**

- En `/agenda/`, sin eventos próximos, «Lo más reciente» queda a 104 px del aviso vacío.
- En `/dossier/`, «Contacto» queda a 88 px de la sección anterior.
- En las demás secciones, el aire es de 64 px.

**Alcance.** Los dos huecos, a 64 px, a 951 y a 390 px, sin mover nada más.

**Hecho cuando.** A 951 y a 390 px los dos huecos miden 64 px, con capturas de antes y después, y el resto de las dos páginas no se mueve (comparadas píxel a píxel).

#### B101 · Las páginas legales nombran los reproductores

**Hallazgos:** fuera de la auditoría: visto al cerrar la tanda 7 · **Depende de:** B92 · **Tamaño:** S · **Lanzamiento:** sí · **Decisiones:** —

**Qué pasa.**

- Un registro o un texto puede llevar un video de YouTube o de Vimeo. Antes del clic en su placa, la página no contacta con el proveedor. Tras el clic, el reproductor se carga desde el sitio del proveedor, que recibe el origen de la página (B92) y puede guardar en el navegador sus propias cookies y datos.
- Las páginas legales no lo dicen. La de cookies afirma que no se comparte información con terceros mediante cookies, y la de términos solo dice que el sitio puede enlazar a plataformas de video.
- Su texto vive en la base de datos: lo escriben las migraciones de datos desde `apps/content/legal.py`, y una base que ya migró no vuelve a leer ese archivo.

**Alcance.**

- un párrafo en la política de cookies, y en la de privacidad si hace falta, que nombra los reproductores de YouTube y de Vimeo, qué reciben tras el clic y qué no se carga antes. El texto es del dueño: lo redacta Claude y el dueño lo aprueba antes de fusionar;
- `apps/content/legal.py` con el texto nuevo, y una migración de datos que actualiza las bases existentes sin pisar una página editada en el panel, con su prueba.

**Hecho cuando.** Las páginas legales nombran los reproductores con el texto que aprobó el dueño, una base recién migrada y una que ya migró dicen lo mismo, y una página editada en el panel no cambia.

#### B102 · El icono, en la letra de titulares

**Hallazgos:** fuera de la auditoría: visto al registrar D39 (#308); el dueño pidió redibujarlo el 2026-11-19 · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** D17, D39

**Qué pasa.**

- El icono de la pestaña (`icono-32.png`), el de la pantalla del teléfono (`icono-180.png`) y `favicon.ico` (16, 32 y 48 px) se dibujaron el 2026-10-13, en Syne. Desde D17 (2026-10-20), los titulares van en Bricolage Grotesque.
- La tarjeta para compartir salió ese día en la misma letra. La dibuja también `tools/ux/iconos.js`, pero no está en el repositorio: queda en `tools/ux/out/` y se sube desde el panel, como imagen para compartir del perfil, al lanzar.
- Desde B62, `iconos.js` toma la letra de titulares de `--display`: si se vuelve a correr, dibuja los iconos en la letra de hoy.

**Alcance.**

- los tres iconos, dibujados de nuevo con `tools/ux/iconos.js`, y la tarjeta, en `tools/ux/out/`, lista para subirla al lanzar;
- comprobar que «RdV» se lee a 16, 32 y 180 px (en Syne, a 16 px la «d» apenas se leía), con capturas de antes y después;
- una nota fechada en D39, con la fecha de los iconos nuevos.

**Hecho cuando.** Los tres iconos y la tarjeta salen en Bricolage Grotesque, el informe trae las capturas de antes y después a 16, 32 y 180 px, y D39 dice desde cuándo.

#### B103 · Los handlers de Django, con el filtro de redacción

**Hallazgos:** fuera de la auditoría: visto en B93 (#310) · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** sí · **Decisiones:** —

**Qué pasa.** `LOGGING` (`config/settings.py`) pone el filtro de redacción solo en el handler de la raíz. Los handlers que Django configura por su cuenta (`DEFAULT_LOGGING`) siguen colgados de sus loggers y escriben sin él:

- `console`, del logger `django`, que solo escribe con `DEBUG`: en desarrollo, `Not Found: /novedades/baja/<token>/` sale en claro, junto a la línea redactada de la raíz;
- `django.server`, que escribe la línea de cada petición de runserver, también con el token;
- `mail_admins`, que con `DEBUG=0` manda a `ADMINS` los errores 500. Hoy no manda nada, porque `ADMINS` está vacío; si alguien lo llena, el correo lleva la ruta con el token, en el asunto y en los datos de la petición.

Los dos handlers de `gunicorn.conf.py` tampoco llevan el filtro, y no lo necesitan: su formateador, `JsonFormatter`, redacta el mensaje, la traza y los extras, y `test_gunicorn_logs_json_with_redaction` (`tests/config/test_logging_pipeline.py`) lo prueba con la línea `Error handling request`.

**Alcance.**

- ningún handler de Django escribe un registro sin redactar. Un handler que arme su salida con algo más que el mensaje, como `mail_admins`, que copia en el correo los datos de la petición, se redacta entero o se apaga;
- una prueba por cada salida (la consola con `DEBUG` y sin él, la línea de runserver y el correo con `ADMINS` lleno), que registra la ruta de un enlace del boletín y comprueba que el token no sale, con su control positivo: la ruta redactada sí sale.

**Hecho cuando.** Con `DEBUG` o sin él, y aunque se llene `ADMINS`, el token de un enlace del boletín no sale en claro por ningún handler.

#### B104 · El respaldo, con las capacidades justas

**Hallazgos:** fuera de la auditoría: visto en B93 (#310) · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.**

- En producción, cada contenedor suelta las capacidades del kernel (`cap_drop: [ALL]`) y lleva `no-new-privileges`. db y redis llevan solo lo segundo, porque sus imágenes oficiales arrancan como root y después bajan de usuario. El servicio backup (`docker-compose.yml`) no lleva ninguna de las dos: corre como root, con las capacidades que Docker da por defecto, sobre los volúmenes de la app y la carpeta del host.
- `tests/infra/test_compose_production.py` lo exime (`KEEP_CAPABILITIES`).
- El job backup-restore del CI corre `backup.sh` y `restore.sh` con `docker run` y sus propias opciones, no con las del compose: el CI no prueba el respaldo con las capacidades que tiene en producción.

**Alcance.**

- backup suelta todas las capacidades, añade solo las que necesitan `backup.sh` y `restore.sh`, cada una con su porqué, y lleva `no-new-privileges`;
- la prueba de las capacidades deja de eximirlo y comprueba las que añade;
- el job backup-restore corre el respaldo y la restauración con esas mismas opciones, tomadas del compose o atadas a él por una prueba.

**Hecho cuando.** El respaldo y la restauración pasan en el CI con las capacidades del compose de producción, y una capacidad de más hace fallar una prueba.

#### B105 · La nota del reproductor enlaza a la política de cookies

**Hallazgos:** fuera de la auditoría: visto al cerrar B101 (#316); el dueño lo pidió el 2026-11-24 · **Depende de:** B101 · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.**

- Antes del clic, la placa del reproductor de un registro (`media/partials/_player.html`) avisa: «Al reproducir se conecta con YouTube, que podrá registrar tu visita.», o Vimeo. Desde B101, la política de cookies lo explica en su sección «Videos de YouTube y Vimeo», pero la nota no lleva a ella: el enlace a esa política está en el pie.
- La nota va en el mando, el panel sólido abajo a la izquierda de la placa, junto al botón de 64 px y con un ancho máximo de 44ch. Sin JavaScript, lleva además el enlace «Ver en YouTube ↗», dentro de un `<noscript>`.
- `embeds.js` solo carga el reproductor cuando el clic cae en el botón (`.embed-play`). Un enlace en la nota queda fuera de él, así que pulsarlo no conecta con el proveedor, pero ninguna prueba lo vigila.
- El `h2` de la sección no tiene `id`, y el saneo del HTML de autor no deja poner atributos en los titulares (`ALLOWED_ATTRIBUTES`, `config/content_policy.py`). El enlace puede llevar a la página, o a la sección con un fragmento de texto (`#:~:text=`) en los navegadores que lo entienden; los demás abren la página por arriba.

**Alcance.**

- el enlace en la nota, con la dirección de `{% url 'content:page_detail' 'cookies' %}`, como el del pie. El texto del enlace es del dueño: Claude le muestra alternativas, con capturas a 951 y a 390 px, y él elige;
- si lleva a la sección con un fragmento de texto, una prueba de que el fragmento coincide con el titular de `apps/content/legal.py`;
- una prueba en el navegador de que pulsar el enlace lleva a la política de cookies sin insertar el iframe ni contactar con el proveedor, con su control positivo: pulsar el botón sí lo carga;
- la nota se lee y el enlace se puede pulsar a 951 y a 390 px, con JavaScript y sin él.

**Hecho cuando.** La nota del reproductor lleva a la política de cookies con el texto que eligió el dueño, y una prueba en el navegador comprueba que pulsar el enlace no carga el reproductor.

#### B106 · El logo de la prensa

**Hallazgos:** fuera de la auditoría: visto en B97 (#318) · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.**

- Una mención en prensa (`PressMention`) tiene un campo `logo`, una imagen de la biblioteca que el panel deja elegir. Ninguna plantilla lo pinta. `/prensa/` (`showcase/press_index.html`) muestra el tipo, el medio, el título, la cita y la firma. El dossier imprime de la prensa solo las citas, con el medio y el año.
- Los logos de los aliados sí se ven, en `/aliados/` y en el dossier. El de la prensa es un control del panel que no cambia nada en el sitio, como los campos que C11 quitó en B25.
- El campo protege su imagen (`on_delete=PROTECT`): una imagen elegida como logo de una mención no se puede borrar de la biblioteca, aunque no se vea en ninguna parte.
- La siembra de imágenes (`seed_material_generico`) le pone un logo provisional a cada mención, y los datos de desarrollo exportan el campo: las dos menciones de `datos.json` lo traen.

**Alcance.** Una de dos, que se decide al hacerlo, con el dueño:

- pintar el logo del medio en `/prensa/` y, si se decide, en el dossier, con capturas a 951 y a 390 px y una prueba por HTTP de que se ve, con su control sin logo;
- o quitar el campo, como C11 hizo con los otros: una migración (C30 deja hacerlo en un paso antes del lanzamiento), y fuera del panel, de la siembra y de los datos de desarrollo (`PUBLIC_FIELDS` y `datos.json`).

**Hecho cuando.** El logo de una mención se ve donde decidió el dueño, o el panel ya no lo ofrece. En los dos casos, una prueba lo comprueba.

#### B107 · El título de la carátula, sin nada encima

**Hallazgos:** fuera de la auditoría: visto en B105 (#320) · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** D10

**Qué pasa.**

- Un registro sin póster lleva en su placa la carátula tipográfica (D10): el rótulo y el título, en blanco sobre el azul. La misma carátula va en la miniatura del índice (`media/partials/_caratula.html`). El título está oculto al lector de pantalla, porque la página ya lo dice.
- El título no se achica con la placa ni se corta. Si es largo, o la pantalla es estrecha, baja más allá del espacio que la carátula le reserva, y le quedan encima el mando de la placa en la ficha (el botón y el aviso) o la marca de reproducción en el índice.
- En la ficha, la carátula reserva abajo 88 px (`calc(64px + var(--s3))`), pensados para un mando de 64 px. Pero el mando mide 64 px solo con JavaScript y desde 360 px de ancho:
  - por debajo de 360, el aviso pasa a tres renglones y el mando mide 69;
  - sin JavaScript, el aviso suma «Ver en YouTube ↗» y el mando mide 71, u 88 por debajo de 360.
- Medido en B105 sobre la ficha y el índice reales, con la carátula en lugar del póster. Las cifras son las mismas con el aviso de antes de B105.
  - En la ficha, con el título de desarrollo (33 caracteres, dos renglones):
    - con JavaScript, el mando lo tapa por debajo de 360 px (5 px a 352, 23 a 320);
    - sin JavaScript, por debajo de 365 (3 px a 360, 43 a 320).
  - En la ficha, con un título de 60 caracteres, que ocupa tres renglones a 390: el mando lo tapa también a 390, 10 px con JavaScript y 17 sin él.
  - En el índice:
    - la marca tapa 8 px de un título de 60 caracteres a 360 px, y 20 px de uno de 90 a 390;
    - a 320, el de 60 ya se sale de la miniatura, que lo corta.
  - A 951 px caben todos.

**Alcance.**

- El título de la carátula se ve entero, o cortado con puntos suspensivos, siempre por encima del mando y de la marca. Vale para la ficha y el índice, a cualquier ancho desde 320 px, con JavaScript y sin él.
  - Maneras posibles:
    - achicarlo con la placa, con unidades de contenedor, como ya hace la placa desde 600 px;
    - cortarlo en un número de renglones;
    - reservarle el alto real del mando.
  - Claude le muestra al dueño las maneras, con capturas a 951, a 390 y a 320 px, y él elige.
- Una prueba en el navegador, con un título largo, comprueba que el pie del título queda por encima del mando y de la marca. Lleva su control: un título corto.

**Hecho cuando.** Un título de carátula largo se lee sin nada encima, en la ficha y en el índice, a 951, a 390 y a 320 px, y una prueba en el navegador lo vigila.

#### B108 · Las herramientas, revisadas por ruff y ESLint

**Hallazgos:** fuera de la auditoría: visto en B99 (#325) · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.**

- El CI corre ruff solo sobre `backend/`: el job `test` lo corre con `working-directory: backend`, y el job `hygiene` salta los ganchos de ruff de pre-commit. Los cuatro archivos de Python de `tools/` no pasan por él: `ci/decision_refs.py`, `ux/metrics.py`, `ux/smoke.py` y `vendor/update.py`.
- En local, pre-commit sí los pasa por ruff, pero con la configuración por defecto de ruff, porque la de `backend/pyproject.toml` (ancho 100) no los alcanza. Por eso siguen dos anchos:
  - `decision_refs.py` va formateado a 88, y `update.py`, a 100;
  - `metrics.py` y `smoke.py`, a ninguno de los dos.
- Medido con ruff 0.17.5 sobre `main` tras B99:
  - con la configuración por defecto, `ruff check` da cinco avisos: tres EXE001 (`metrics.py`, `smoke.py` y `update.py` empiezan por `#!` y no son ejecutables), un PLC0206 (`metrics.py:68`) y un RUF100 (el `# noqa: S310` de `update.py:34` no tapa nada). `ruff format` cambiaría `metrics.py`, `smoke.py` y `update.py`;
  - con la de `backend/pyproject.toml`, `ruff check` pasa, y `ruff format` cambiaría `decision_refs.py`, `metrics.py` y `smoke.py`.
- ESLint tiene una sola configuración, `tools/ux/eslint.config.mjs`, la del código del navegador: ES2020, guiones clásicos y los globales del navegador. El CI la corre sobre `backend/static/js` y `backend/static/admin/richtext_init.js`.
- Los nueve guiones de Node de `tools/ux` no pasan por ninguna: `browser-smoke.js`, `capture.js`, `common.js`, `contraste.js`, `hoja.js`, `iconos.js`, `superficies.js`, `variantes.js` y `ver.js`.
  - Con la configuración del navegador darían errores falsos: 35 solo en `browser-smoke.js`.
  - El gancho `js-syntax` de pre-commit solo mira `backend/static/js`.
  - Con las reglas recomendadas de ESLint, los globales de Node y los del navegador (los usan las funciones que corren en la página), los nueve dan hoy 0 problemas. Lo que falta es que el CI lo vigile.

**Alcance.**

- Una sola configuración de ruff para `tools/`, con un solo ancho, que use también pre-commit en local. Claude la elige (lo natural es extender la de `backend/pyproject.toml`) y la deja para el veto del dueño.
- El CI corre `ruff check` y `ruff format --check` sobre `tools/` con esa configuración, y falla si no pasan. Lo que hoy no pasa se arregla en el mismo PR.
- Una configuración de ESLint para los guiones de Node de `tools/ux` (CommonJS, globales de Node y del navegador), que el CI corre también.
- Cada paso nuevo se prueba con una mutación: un archivo de `tools/` sin formatear, uno con un aviso de ruff y un guion de Node con una variable sin usar hacen fallar su paso.

**Hecho cuando.** El CI revisa con ruff los archivos de Python de `tools/`, con un solo ancho, y con ESLint sus guiones de Node; los dos pasos están en verde, y una mutación de cada uno los hace fallar.

#### B109 · El panel, tercera vuelta

**Hallazgos:** fuera de la auditoría: vistos en B95 (#327) · **Depende de:** B95 · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** C2, C3

**Qué pasa.** Comprobado por HTTP con los grupos reales sobre `main` tras B95:

- La editora no puede buscar cuentas en los tres autocompletados que las eligen: la cuenta dueña de un texto, la de un poema y la de una persona del colectivo.
  - La ficha le enseña el campo, pero `/admin/autocomplete/` le responde 403.
  - Para buscar, Django pide el permiso de ver las cuentas (`auth.view_user`). Su grupo no lo tiene, porque la editora no administra las cuentas (C2).
  - Con el grupo «admin», la misma búsqueda responde.
- La autora lee el nombre de usuario de otras cuentas en dos listas que su grupo puede ver: «Subido por», en las imágenes, y «Cuenta», en el colectivo.
  - Ninguna de las dos listas se filtra por la cuenta.
  - En las fichas, esas cuentas ya no se enumeran, y `tests/people/test_admin_hardening.py` pide que un rol bajo no enumere cuentas ajenas.
- La acción que mueve envíos avisa con éxito «0 envíos pasaron a «Rechazado».» cuando los elegidos ya estaban en ese estado.
- En el alta de un suscriptor desde el panel, `save_model` (`apps/community/admin.py`) prevé un correo que ya existe. El formulario lo rechaza antes, con «Ya hay un suscriptor con este correo.», así que esa rama no se alcanza.

**Alcance.**

- la editora busca y elige la cuenta en esos tres campos por su nombre de usuario, sin poder abrir la lista de cuentas (C2);
- la autora no lee en las listas del panel el nombre de usuario de otra cuenta;
- mover envíos que ya estaban en el estado elegido no se anuncia como un éxito: el aviso dice que no cambió ninguno;
- el alta de un suscriptor desde el panel, sin la rama que no se alcanza.

**Hecho cuando.** Cada caso tiene su prueba por HTTP con los grupos reales:

- la editora encuentra una cuenta en cada autocompletado, y la lista de cuentas le sigue respondiendo 403;
- la autora no lee una cuenta ajena en ninguna lista, con un control que sí la lee como editora;
- el aviso de los envíos dice lo que pasó.

#### B110 · El archivo de un registro, siempre audio

**Hallazgos:** fuera de la auditoría: visto en B96 (#341) · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** sí · **Decisiones:** C7, C30

**Qué pasa.** Comprobado sobre `main` tras B96:

- En la ficha de un registro, uno con archivo y tipo «Video» se pinta en un `<video>` con la dirección cruda del archivo, `/media/recordings/…` (`templates/media/partials/_player.html`).
  - Caddy responde 404 a esa ruta (`infra/caddy/Caddyfile`): el audio de un registro solo lo entrega Django, por la vista que mira si el registro es público. En producción, el reproductor no suena.
  - En desarrollo sí suena, porque Django sirve todo `/media/`.
- Es fácil llegar ahí: «Video» es el tipo por defecto, y el archivo solo acepta audio, porque los videos se publican por enlace (C7). En la base de desarrollo hay dos registros así.
- Un audio con el tipo «Video» se anuncia como video en su ficha, en el índice, en la carátula, en la ficha de su evento y en la de quienes participan.
  - Queda fuera del pódcast, que solo lleva los de «Audio».
  - El panel no avisa si se publica sin transcripción.
- La ficha del poema lo reproduce por la vista con puerta, pero también en un `<video>`.

**Alcance.**

- La base no guarda un registro «Video» con archivo. Es una restricción, con su aviso en el panel, como la de «un archivo o un enlace».
- Los registros que ya lo son pasan a «Audio», con una migración de datos y su prueba. Hasta el lanzamiento, el esquema puede cambiar en un paso (C30).
- El archivo suena siempre en un `<audio>`, por la vista con puerta, en la ficha del registro y en la del poema. Sale la rama `<video>` de un archivo.

**Hecho cuando.**

- La base y el panel no guardan un registro «Video» con archivo. El panel dice por qué, y el mismo registro como «Audio» se guarda.
- La migración pasa a «Audio» los registros «Video» con archivo y deja como están los de enlace.
- La ficha del registro y la del poema reproducen el archivo en un `<audio>`, desde la vista que mira si el registro es público.

### Tanda 9 — Lo que dejó la prueba del panel

#### B111 · Las notas editoriales, en la ficha de solo lectura y en el «Histórico»

**Hallazgos:** fuera de la auditoría: vistos al probar el panel a mano, el 2026-12-10 · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** Comprobado sobre `main` (`73d084f`) con las cuentas de desarrollo:

- En una ficha que no puede editar («Vista poema»), la autora ve en «Notas editoriales» un cuadro de «Nota» vacío, sin botón para guardarlo.
  - Le pasa con cada poema suyo que no está en Borrador ni en Cambios pedidos. Los textos llevan el mismo inline.
  - Django arma ese formulario antes de quitarlo. `ModelAdmin._create_formsets` recorre `formset.initial_forms` de los inlines que la autora no puede cambiar, y eso construye los formularios con `extra = 1`. Después, `get_inline_formsets` pone `extra` y `max_num` en 0 porque la ficha es de solo lectura, pero los formularios ya están hechos: el formulario de gestión dice `TOTAL_FORMS` 2 y se pinta una tercera fila.
  - Si se envía a mano, el panel responde 403 y no guarda nada.
- En el «Histórico» de un poema, la línea de una nota dice «Agregado nota editorial “Nota de editora, Dec. 10, 2026”.».
  - `construct_change_message` arma el mensaje con `translation_override(None)`, y `EditorialNote.__str__` formatea la fecha con `date_format`, que sin idioma activo la escribe en inglés.
  - En la ficha, con el idioma activo, la misma nota se llama «Nota de editora, 10 de diciembre de 2026».

**Alcance.**

- En una ficha que quien entra no puede editar, «Notas editoriales» no pinta filas nuevas. En las que sí puede editar, sigue la fila vacía para escribir.
- El nombre de una nota lleva la fecha en castellano aunque no haya un idioma activo, y el «Histórico» dice lo mismo que la ficha. Las líneas que ya están en el «Histórico» no se reescriben.

**Hecho cuando.** Con su prueba por HTTP y los grupos reales:

- la autora no ve un cuadro de nota vacío en «Vista poema», con un control: en Cambios pedidos sí lo ve, y lo que escribe se guarda;
- al agregar una nota, el «Histórico» la nombra con la fecha en castellano.

#### B112 · La dirección, fija desde la primera publicación

**Hallazgos:** fuera de la auditoría: visto al probar el panel a mano, el 2026-12-14 · **Depende de:** — · **Tamaño:** M · **Lanzamiento:** sí · **Decisiones:** C37 (reabre C6), C30

**Qué pasa.** Comprobado sobre `main` (`73d084f`) con las cuentas de desarrollo:

- `FrozenSlugAdminMixin.slug_is_frozen` (`config/publishing.py`) deja la dirección de solo lectura mientras la pieza está publicada, y solo entonces.
  - Al despublicar un poema (Publicado → Borrador), «Dirección:» vuelve a ser editable, para la autora y para la editora.
  - La editora también puede cambiar la de un poema archivado, que vuelve a ser público al restaurarlo.
  - Si la pieza vuelve a publicarse con otra dirección, la que se difundió da 404 (regla 8). El GUID del feed no cambia, porque se arma con el `pk` (`stable_guid`).
- Por el mismo código pasa con las colecciones y las páginas, que se publican por su estado, y con lo que se publica con una casilla (registros, eventos y publicaciones) al desmarcarla.
- De los textos y los poemas, la bitácora (`EditorialTransition`, inmutable) ya dice si se publicaron alguna vez. De los demás, nada lo guarda: el estado o la casilla se pisan.

**Alcance.**

- La dirección de lo que se publicó alguna vez es de solo lectura en el panel, aunque hoy no sea público (C37). Lo que nunca se publicó la sigue pudiendo editar.
- Textos y poemas: lo dice la bitácora, sin un dato nuevo (regla 3).
- Colecciones, páginas, registros, eventos y publicaciones: un campo que guarda la primera publicación. Se fija al publicar y no se borra al despublicar.
  - Hasta el lanzamiento, el esquema puede cambiar en un paso (C30).
  - La migración de datos marca lo que hoy está publicado, con su prueba. Lo que se publicó y hoy no lo está no deja rastro, y queda sin marcar.
- Lo que se congela en cuanto existe (secciones, etiquetas, personas y obras) no cambia.

**Hecho cuando.** Con su prueba por HTTP y los grupos reales:

- un poema publicado y después despublicado no deja cambiar «Dirección:» ni a la autora ni a la editora, y uno archivado tampoco a la editora, con un control: un borrador que nunca se publicó sí deja;
- lo mismo con un modelo que se publica con una casilla;
- la migración marca lo publicado y deja sin marcar lo que no lo está.

#### B113 · Borrar una convocatoria avisa de sus propuestas

**Hallazgos:** fuera de la auditoría: visto al probar el panel a mano, el 2026-12-14 · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.**

- `Submission.call` es `on_delete=SET_NULL`. Al borrar una convocatoria, sus propuestas se quedan, pero sin ella («-» en la lista de envíos): se pierde a cuál respondieron.
- La confirmación de Django solo muestra lo que se borra («Convocatorias: 1»), así que no avisa.

**Alcance.** Decidido por el dueño el 2026-12-14: el borrado se permite, pero avisa antes.

- Las dos confirmaciones dicen cuántas propuestas se quedarán sin convocatoria: la de la ficha («Eliminar») y la de la acción «Eliminar convocatorias seleccionado/s».
- Sin propuestas, no hay aviso.

**Hecho cuando.** Con su prueba por HTTP, como editora:

- con propuestas, cada confirmación dice cuántas se quedan sin convocatoria, y tras borrar siguen ahí, sin ella;
- sin propuestas, la confirmación no lleva el aviso.

#### B114 · Los textos del panel concuerdan en género y número

**Hallazgos:** fuera de la auditoría: vistos al probar el panel a mano, del 2026-12-10 al 2026-12-14 · **Depende de:** — · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** C3

**Qué pasa.** Los textos que Django arma con el nombre del modelo usan su traducción genérica, en masculino y sin plural propio. B91 ya lo resolvió en los avisos de campo único y en los selectores dobles. Estos siguen así:

- al guardar: «El convocatoria “Convocatoria de prueba del panel” fue agregado correctamente.» y «El convocatoria “…” se cambió correctamente.»;
- lo que no existe: «Convocatoria con el ID “999999” no existe. ¿Quizás fue eliminado?»;
- la confirmación de borrar desde la lista: «¿Está usted seguro que quiere eliminar el poemas seleccionado?», y «… el convocatoria seleccionado?»;
- la acción de borrar y su mensaje: «Eliminar convocatorias seleccionado/s» y «Eliminado/s 2 poemas satisfactoriamente.»;
- el «Histórico»: «Agregado nota editorial “…”.».

**Alcance.**

- Cada uno de esos textos concuerda con el género y el número del modelo que nombra, en todos los modelos del panel.
- El género de cada modelo se declara en un solo lugar, y de ahí lo leen todos esos textos (regla 3).

**Hecho cuando.**

- Una prueba por HTTP recorre esos textos con un modelo femenino y uno masculino, en singular y en plural.
- Otra prueba falla si un modelo del panel no declara su género.

#### B115 · La selección de las listas y las confirmaciones de borrar

**Hallazgos:** fuera de la auditoría: vistos al cerrar B114, el 2026-12-15 · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** C3

**Qué pasa.** B114 hizo concordar los textos de Django que nombran el modelo. Quedan estos, comprobados sobre `main` (`8d1fb5a`):

- El contador de la selección, que sale en toda lista con acciones, va en masculino: «0 de 3 seleccionados», también en una lista de convocatorias.
  - Lo escribe `admin/js/actions.js` al cargar la página, con el catálogo de JavaScript de Django.
  - Antes de que corra el guion, el servidor pinta otro orden: «seleccionados 0 de 3».
- En una lista de más de 100 filas, al marcar la página entera, aparece el enlace «Seleccionar todos los 150 convocatorias». Al pulsarlo, el contador pasa a «150 seleccionados en total».
  - El título del enlace dice «Pulse aquí para seleccionar los objetos a través de todas las páginas».
- En las dos confirmaciones de borrar, el botón dice «Si, estoy seguro», sin tilde.
  - Ese «seguro», como el de la pregunta («¿Está seguro de que quiere borrar…?»), da por hecho que responde un hombre.
- La confirmación de borrar desde la lista se titula «Eliminar múltiples objetos.», con punto y sin nombrar lo que se borra. Lo dicen el título de la página, el de la pestaña y la miga de pan.

**Alcance.**

- Los textos de la selección concuerdan con el modelo de la lista, como los de B114, o se dicen sin género, como los selectores dobles de B91. Lo que pinta el servidor y lo que escribe el guion dicen lo mismo.
- Las confirmaciones de borrar no dan por hecho quién responde, y el botón lleva su tilde. La redacción se decide al hacerlo, con alternativas para el dueño.
- La confirmación de borrar desde la lista se titula con lo que se borra, en concordancia y sin punto, como la acción: «Eliminar las convocatorias seleccionadas».

**Hecho cuando.**

- Una prueba por HTTP recorre la selección de una lista de más de 100 filas y las dos confirmaciones de borrar, con un modelo femenino y uno masculino.
- El contador que escribe el guion también tiene su prueba.

### Tanda 10 — Dependencias que no se actualizan solas

Dos PR de Dependabot, abiertos el 2026-12-14, que no se pueden fusionar tal cual: los dos fallan en el CI y piden cambios en el código. Cada ticket cierra el suyo apuntando a su propio PR.

#### B116 · La IP del cliente, solo la que escribe Caddy

**Hallazgos:** fuera de la auditoría: el PR #345 de Dependabot, revisado el 2026-12-15 · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** sí · **Decisiones:** —

**Qué pasa.** Comprobado sobre `main` (`1906762`):

- `config/clientip.py` resuelve la IP con la que cuentan el límite de tasa y el bloqueo de axes. Usa a propósito el algoritmo «legacy» de django-ipware: el de por defecto se salta las direcciones privadas y se queda con una entrada más a la izquierda de `X-Forwarded-For`, que puede escribir el cliente.
- django-ipware 9 (PR #345) declara obsoleto ese algoritmo y lo quitará en una versión mayor. Su aviso es un error en las pruebas: con la 9, la suite da 165 fallos y 2 errores.
- La 9.0.0 corrige el aviso de seguridad GHSA-4wmw-3q4r-jq9c, de gravedad alta, del 2026-11-29. Afecta a la 8 con el algoritmo por defecto y `proxy_count` o `proxy_trusted_ips`, que no usamos. Pero pip-audit marca por versión: cuando el aviso llegue a su base de datos, el CI fallará en todos los PR.
- Con «legacy», si la última dirección de `X-Forwarded-For` es privada, la IP sale de `Client-IP`, una cabecera que escribe el cliente.
  - Detrás de Caddy, quien llega desde internet trae una dirección pública, así que hoy no pasa.
  - Si Caddy llega a ver una dirección privada (otro proxy delante, o la red de Docker), cualquiera elige la IP con la que cuentan el límite de tasa y el bloqueo.

**Alcance.**

- La IP es la última entrada de `X-Forwarded-For`, la que escribe Caddy, también si es privada. Ninguna otra cabecera la decide. Sin `X-Forwarded-For`, la de la conexión (`REMOTE_ADDR`).
- Sin el algoritmo «legacy». La forma se decide al hacerlo y va para el veto del dueño:
  - el algoritmo por defecto de la 9, si con `X-Forwarded-For` como única cabecera da esa entrada;
  - si no, una función propia en `config/clientip.py`, sin django-ipware.
- El PR #345 se cierra apuntando al propio.

**Hecho cuando.**

- La prueba de suplantación cubre, además de lo que ya cubre, una última entrada privada, una `Client-IP` y una `X-Real-IP` del cliente, y una última entrada que no es una dirección: en ningún caso la IP sale de otra entrada de la lista ni de otra cabecera.
- La suite pasa sin el aviso de obsolescencia, y el CI, con pip-audit, está en verde.

#### B117 · sentry-sdk 3, sin cambiar lo que llega a Sentry

**Hallazgos:** fuera de la auditoría: el PR #346 de Dependabot, revisado el 2026-12-15 · **Depende de:** — · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** sentry-sdk 3 (PR #346) es un salto mayor:

- La aplicación no arranca. `config/redaction.py` arma su lista de claves sensibles sobre `DEFAULT_DENYLIST`, del módulo `sentry_sdk.scrubber`, que la 3 quitó. El logging importa ese archivo al arrancar, así que fallan los cinco jobs del CI que levantan la aplicación.
- La guía de migración de la 3 trae otros dos cambios que tocan lo que hoy se garantiza:
  - La integración de logging ya no se activa sola, y sin ella un `logger.exception` deja de llegar a Sentry. Al activarla, manda además cada registro de nivel INFO o más como «log» de Sentry, salvo que se apague.
  - La integración de Django anota por defecto las operaciones de caché con su clave. La del contador del límite de tasa es el hash de la IP por el que B97 apagó la integración de Redis. Solo sale con `SENTRY_TRACES_SAMPLE_RATE` mayor que 0.
- `config/sentry.py` ya dice qué se recoge con `data_collection`, que es la forma de la 3.

**Alcance.**

- sentry-sdk 3 a mano: el techo de `requirements.in` y los dos lockfiles. El PR #346 se cierra apuntando al propio.
- La lista de claves sensibles es nuestra, con lo que hoy trae `DEFAULT_DENYLIST`.
- A Sentry llega lo mismo que hoy y nada más: los errores, también los de `logger.exception`, como eventos, sin «logs» de Sentry y sin las claves de la caché.

**Hecho cuando.**

- Las pruebas de `tests/config/test_sentry_redaction.py` pasan con la 3. Ya fallan si un error del alta o del correo no llega a Sentry, o si llega con datos de una persona.
- Una prueba nueva, con las trazas activadas, falla si sale un «log» de Sentry o la clave de una caché.

**Al cerrarlo (2026-12-16).** Al prepararlo se vio que, con las trazas activadas, el token de baja del boletín sale en la URL de cada traza, con la 2 y con la 3: las trazas no pasan por la redacción de los eventos. El dueño eligió redactarlas aquí. Cada tramo pasa por la misma limpieza que los eventos, y la prueba nueva también falla si sale el token. De la caché, la 3.1.0 solo anota `get`, `set`, `get_many` y `set_many`. El contador del límite de tasa usa `add` e `incr`, así que su clave no habría salido; sí las de la caché del sitemap y de los feeds, que la prueba también vigila.

### Tanda 11 — Lo que dejó B116

#### B118 · El bloqueo del panel agrupa las IPv6 por /64

**Hallazgos:** fuera de la auditoría: visto en B116, el 2026-12-15 · **Depende de:** B116 · **Tamaño:** S · **Lanzamiento:** sí · **Decisiones:** —

**Qué pasa.** Visto en el código de `main` (`1cff5b8`) y en el de django-axes 9.1.0:

- axes bloquea por cuenta e IP (`AXES_LOCKOUT_PARAMETERS`), con la IP de `config/clientip.py` tal cual, y no agrupa las direcciones IPv6.
  - Quien conecta por IPv6 suele tener un /64 entero.
  - Cambiando de dirección en cada intento, prueba contraseñas contra una cuenta sin que se bloquee.
- El límite de peticiones sí agrupa las IPv6 por /64 (`RATELIMIT_IPV6_MASK`, 64 por defecto). Pero no se aplica al inicio de sesión del panel: solo a la búsqueda, al alta al boletín y a los envíos.
- Lo que Caddy ve de una IPv6 depende del Docker del servidor, que aún no existe («CD real», en §2 del registro de decisiones):
  - si Docker conserva la dirección de quien conecta, cada IPv6 cuenta por separado, que es lo de arriba;
  - si no, todas las IPv6 llegan como una sola IPv4 privada de Docker y comparten el cupo y el bloqueo: quien falle por IPv6 bloquea esa cuenta para todos los que entran por IPv6.

**Alcance.**

- El bloqueo cuenta cada IPv6 por su /64, como el límite de peticiones. Las IPv4, una por una, como hoy.
- La forma se decide al hacerlo y va para el veto del dueño.
- En «CD real», el registro de decisiones dice que el servidor tiene que conservar la dirección IPv6 de quien conecta, o no publicar IPv6.

**Hecho cuando.**

- Una prueba por HTTP: los intentos fallidos desde direcciones distintas del mismo /64 bloquean la cuenta en todo ese /64, y desde otro /64 se sigue entrando.
- Las pruebas del bloqueo con IPv4 siguen pasando.

### Tanda 12 — Los libros en el sitio

Aplica las decisiones C38 a C48, que el dueño tomó el 2026-12-16. Antes que nada va B126, que no es de los libros: sin él, la guarda de los identificadores en el código no vería los de esta tanda, que tienen tres cifras. Después va B119, porque crea el libro y su regla. Luego pueden ir en paralelo B120 y B123. Tras B120 van B121 y B122; tras B121, B125, y tras B123, B124. No se publica ningún libro real hasta tener B123 y B124: antes, la página de la publicación no tendría índice, y un poema sin título se vería como «IV», sin su libro, en la búsqueda y en las fichas de las personas.

Las «decisiones técnicas propuestas» de cada ticket caben dentro de lo que decidió el dueño y van para su veto: si no las veta, se hacen así.

#### B119 · El libro: el modelo y su regla de visibilidad

**Hallazgos:** fuera de la auditoría: los libros en el sitio, decididos por el dueño el 2026-12-16 · **Depende de:** B126 · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** C3, C30, C38, C41, C42, C44, C45, C47

**Qué pasa.** Comprobado sobre `main` (`daabb23`):

- Un poema o un texto no puede pertenecer a un libro. Una colección (`Collection`, `apps/content/models.py:538`) ordena piezas, pero cada una sigue suelta en las listas y puede estar en varias colecciones.
- Que un poema o un texto esté publicado lo decide solo su estado:
  - `EditorialQuerySet.published()` (`config/publishing.py:36`) filtra `status="published"`, e `is_published()` (`:39` y `:91`) responde lo mismo con la pieza ya cargada.
  - De ahí lo leen las vistas, la vista previa del equipo (`piece_for`, `:97`), el poema destacado de la portada (`apps/site/portada.py:155`) y la ficha de quien firma (`apps/people/models.py:25-26`).
- Las listas por fecha enseñan todo lo publicado:
  - `/textos/` (`apps/content/views.py:29`), las secciones (`:68`), las etiquetas (`:82`) y el RSS (`apps/content/feeds.py:42`);
  - `/poemas/` (`apps/content/views.py:117`);
  - en la portada, los tres últimos poemas y los tres últimos textos (`apps/site/portada.py:175-176`).
- Las vecinas de un texto y de un poema van también por fecha (`apps/content/views.py:52` y `:136`).
- `EditorialItem` (`apps/content/models.py:129`) da a cada pieza del flujo su estado, su dueño, su fecha, su bitácora y sus notas. También le da las firmas (`bylines_prefetch` y `bylines`, `:181-212`), que suponen una relación `authors`: un modelo del flujo sin firmas fallaría al pedirlas.
- `editorial_models()` (`:223`) lo recorren:
  - la publicación programada (`apps/content/tasks.py:29`);
  - la salud (`config/health.py:93`);
  - el «Actualizado el…» (`apps/site/services.py:27`);
  - `tests/content/test_editorial_flow.py`, cuyo `_piece` crea cada modelo con `slug`, `title` y `body`.
- `FrozenSlugAdminMixin` (`config/publishing.py:146`) congela solo la dirección. La añade a los campos de solo lectura de todo lo que ya se publicó, así que en un modelo sin dirección rompería la ficha.
- La caché del sitemap y de los feeds se invalida cuando se guarda un modelo de los que listan (`listed_models()`, `apps/site/signals.py:14`). Si se guarda un modelo que solo decide qué se ve, no.

**Alcance.**

- **Los modelos**, en `apps/content`, con una migración (`content.0026`) en un solo paso (C30):
  - `Edition`, que en el panel se llama «libro», como en «Añadir poema a este libro» (C41). Es una pieza del flujo editorial (`EditorialItem`), con estado, dueña, fecha, bitácora y notas.
    - `publication`, uno a uno con `showcase.Publication` (`related_name="edition"`).
    - `dedication` («dedicatoria») y `colophon` («colofón»), opcionales.
    - `title` es una propiedad que lee el título de la publicación. La usan la bitácora (`item_title`) y el panel. El libro no repite título, cubierta, año ni autoría (C38).
    - Los permisos `review_edition` y `publish_edition`, como los de poemas y textos.
  - `EditionEpigraph` («epígrafe»): libro, texto, fuente opcional y posición.
  - `EditionPart` («parte»): libro, título y un epígrafe opcional, con su fuente.
  - `Poem` y `Article` suman cuatro campos:
    - `edition` («libro») y `part` («parte»), opcionales;
    - `position` («posición en el libro»);
    - `in_listings` («Sale también en las listas y en la portada»), sin marcar por defecto. Su ayuda dice que solo cuenta en las piezas de un libro.
  - Una restricción: si una pieza tiene parte, también tiene libro. `clean()` comprueba que la parte sea de ese libro.
  - Borrar protege: no se borra un libro con piezas, ni una parte con piezas, ni una publicación con libro.
  - Las firmas (`bylines_prefetch`, `bylines`) pasan de `EditorialItem` a una base de lo que se firma, que comparten `Article` y `Poem`.
- **El orden de lectura.** `Edition.reading_order()` devuelve juntos los poemas y los textos del libro:
  - van por `position` y, a igual posición, por fecha de alta, cada uno con su parte;
  - lo hace en dos consultas, sobre los QuerySets que reciba: en el panel, todas las piezas (B121); en el sitio, solo las publicadas (B123).
- **La regla, en los QuerySets** (regla 2). No se escribe en ningún otro sitio:
  - `Edition.objects.published()`: el libro publicado, con su publicación en `Publication.objects.published()`.
  - `Poem.objects.published()` y `Article.objects.published()`: lo de hoy, y además que la pieza no tenga libro o que su libro esté en `Edition.objects.published()`.
  - `is_published()` responde lo mismo en los tres modelos con la pieza cargada. Quien lo llama trae en la misma consulta el libro y su publicación. Por ejemplo, la portada pide `featured_poem__edition__publication` (`apps/site/views.py:37`).
  - `for_listings()` devuelve lo suelto y lo de un libro con `in_listings`. Lo usan las listas por fecha de arriba y las vecinas por fecha de lo suelto.
  - Donde se busca algo sigue `published()`, sin `for_listings()`: la búsqueda, las fichas de las personas, la página del registro y el poema de cada registro en la portada, el sitemap, las colecciones y las reseñas de una obra o de una publicación. El poema destacado de la portada, también, porque lo elige la editora.
- **Lo que queda fijo.** El mixin congela, desde la primera publicación, los campos que declara cada ficha:
  - en poemas y textos, la dirección y el libro (C44);
  - en el libro, la publicación.

  La parte y la posición se siguen pudiendo editar.
- **El panel de la editora:**
  - `EditionAdmin`, con los epígrafes y las partes en línea, las notas y la bitácora. La publicación se elige entre las que no tienen libro. Hasta B122, sus acciones mueven solo el libro.
  - Las fichas de poemas y textos tienen los cuatro campos nuevos. Cada parte se elige con su libro delante («Nombre del libro — II»).
  - Para la autora, `edition`, `part` y `position` son de solo lectura hasta B120, e `in_listings`, siempre (C47).
- **Lo que acompaña a un modelo nuevo:**
  - Los roles (`apps/people/roles.py`): la editora recibe `EDITORIAL` sobre `content.Edition` y `ALL` sobre las partes y los epígrafes. La autora no recibe nada hasta B120.
  - Los datos de desarrollo: los tres modelos entran en `MODELOS`. El libro viaja si está publicado, y sus partes y epígrafes, con él (`OWNED_ROWS`). Su `owner` no viaja.
  - `listed_models()` suma `Edition`: al publicar o despublicar un libro, cambia lo que lista el sitemap.
  - El género de «libro», «parte» y «epígrafe», en `config/panel_agreement.py`.
  - En `docs/arquitectura-contenidos.md`, el libro va en §4.2 y su regla en §7.

**Decisiones técnicas propuestas, para el veto del dueño.**

- Cada libro tiene un solo orden: la posición de cada pieza, que comparten poemas y textos. La parte no tiene posición propia: dice bajo qué título va cada tramo. Así, un prólogo antes de la primera parte y unas notas después de la última no necesitan parte.
- Borrar protege, en vez de dejar sueltas las piezas: si no, un libro borrado volcaría de golpe sus poemas en `/poemas/` y en la portada.
- La publicación de un libro queda fija desde su primera publicación, como el libro de una pieza: si cambiara, el libro pasaría a otra dirección.
- En lo suelto, `in_listings` no cambia nada: sale siempre en las listas.

**Hecho cuando.**

- `tests/config/test_published_querysets.py`:
  - `BUILDERS` suma `Edition`, con sus canarios por estado;
  - poemas y textos suman dos canarios: uno en un libro sin publicar y otro en un libro cuya publicación no está publicada;
  - `test_is_published_answers_like_published` pasa en todos.
- La matriz de visibilidad (`tests/site/test_visibility_matrix.py`) suma estos casos, cada uno con su control:
  - un poema y un texto publicados, en un libro sin publicar, no salen en ninguna superficie, y su página da 404;
  - en un libro publicado y sin la casilla, salen en la búsqueda, en las fichas de las personas y del registro, en el sitemap y en las colecciones. No salen en `/poemas/`, `/textos/`, las secciones, las etiquetas, el RSS ni la portada;
  - con la casilla marcada, salen también ahí.
- `tests/content/test_editorial_flow.py` recorre también el libro: su `_piece` crea cada modelo con lo que este pide.
- Un prólogo, dos partes y unas notas salen en su orden, cada pieza con su parte.
- La caché: al publicar un libro, sus poemas aparecen en el sitemap que ya estaba en caché.
- Por HTTP, con los grupos reales:
  - la editora crea un libro con partes y epígrafes y pone en él un poema;
  - la autora recibe un 403 en la lista de libros, y un POST armado a mano no cambia el libro de su poema.
- Las pruebas que exigen clasificar cada modelo pasan sin excepciones nuevas: roles, datos de desarrollo, rótulos en castellano y completitud.

#### B120 · La autora arma su libro en el panel

**Hallazgos:** fuera de la auditoría: los libros en el sitio, decididos por el dueño el 2026-12-16 · **Depende de:** B119 · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** C2, C39, C40, C41, C48

**Qué pasa.** Comprobado sobre `main` (`daabb23`), con lo que deja B119:

- La autora (`AUTHOR_PERMISSIONS`, `apps/people/roles.py:78`) añade, cambia y ve poemas y textos, y no ve nada del catálogo. Tras B119, tampoco ve los libros: solo la editora los arma.
- El panel le enseña solo lo suyo (`owner`, `apps/content/admin.py:294`), y la deja editarlo en borrador o con cambios pedidos (`apps/content/permissions.py:8`).
- La persona de cada cuenta es `Contributor.user` (`related_name="contributor_profile"`, `apps/people/models.py:73`). Quienes participan en una publicación están en `Publication.participants` (`apps/showcase/models.py:266`).
- La lista de poemas enseña solo el título, el estado y la fecha, y filtra solo por estado (`apps/content/admin.py:445-447`). Los sesenta poemas de un libro se mezclarían con los demás.
- La dirección se propone a partir del título (`prepopulated_fields`, `apps/content/admin.py:430` y `:448`). Un poema sin título lleva su número (C48), así que daría `iv`, que choca con el IV de cualquier otro libro.
- El panel nombra un poema por su título. En los autocompletados (el de las colecciones y el del poema destacado) y en los mensajes, un «IV» no dice de qué libro es.

**Alcance.**

- **Los roles** (C39, que amplía C2): la autora recibe `add`, `change` y `view` sobre `content.Edition`, y `ALL` sobre las partes y los epígrafes. Sobre las publicaciones no recibe nada.
- **Su libro:**
  - Lo crea eligiendo entre las publicaciones en que participa la persona de su cuenta y que aún no tienen libro. La ayuda del campo dice que, si la suya no está, pida al equipo que abra su ficha en el catálogo.
  - Ve y edita solo sus libros, con las reglas de estado de poemas y textos. No toca la dueña, la fecha ni el estado.
- **Sus poemas y textos:** elige el libro entre los suyos que puede editar, y la parte, entre las de sus libros. Un POST armado a mano con un libro o una parte ajenos no valida.
- **La dueña de una pieza de libro es la del libro.** Cuando una pieza entra en un libro, pasa a ser de su dueña. Si la editora cambia la dueña de un libro, cambia también la de sus piezas.
- **«Añadir poema a este libro» y «Añadir texto a este libro»**, en la ficha del libro (C41):
  - abren la ficha nueva con el libro, la parte de la última pieza y la posición siguiente (la última más 10);
  - proponen como firma a la persona de la cuenta de la dueña del libro, si participa en la publicación.
- **La dirección** (C48):
  - Al guardar una pieza de libro que nunca se publicó, el panel hace que su dirección empiece por la de la publicación. Si no empieza así, se la antepone: `iv` pasa a `nombre-del-libro-iv`. Si esa dirección ya existe, le añade `-2`, `-3`…
  - Si la pieza cambia de libro antes de publicarse, cambia también ese comienzo.
  - La función va en `apps/content/services.py`, porque B125 también la usa.
- **El nombre en el panel.** Una pieza de libro se nombra con su libro («IV · Nombre del libro») en las listas, en los autocompletados y en los mensajes, sin una consulta más por fila.
- **Las listas de poemas y de textos** suman la columna «Libro», el filtro por libro y la búsqueda por el título del libro.
- `docs/guia-pruebas-manuales.md` suma en §5 el caso «5.5 Un libro», en que la autora arma uno con dos partes y cinco poemas.

**Decisiones técnicas propuestas, para el veto del dueño.**

- La firma que se propone es la de la persona de la dueña del libro, y solo si participa en la publicación. En una antología, la autora la cambia en cada poema.
- Lo que la autora escribe en la dirección se respeta como final: el panel solo le antepone la publicación.
- Las piezas siguen a la dueña del libro: si no, la autora no vería en su panel el prólogo que cargue la editora.

**Hecho cuando.**

- Por HTTP, con los grupos reales:
  - la autora crea un libro sobre una publicación en que participa, y no puede crearlo sobre una en que no participa ni sobre una que ya tiene libro, tampoco con un POST armado a mano;
  - añade un poema con «Añadir poema a este libro», y la ficha llega con el libro, la parte, la posición y la firma;
  - no ve ni puede elegir el libro de otra autora;
  - cuando la editora cambia la dueña de un libro, la nueva dueña ve sus piezas y la anterior ya no.
- La dirección:
  - el poema «IV» de «Nombre del libro» queda en `nombre-del-libro-iv`;
  - un segundo «IV» en el mismo libro queda en `nombre-del-libro-iv-2`;
  - la de un poema suelto no cambia.
- La lista de poemas filtra por libro y busca por su título, y hace las mismas consultas con 3 poemas que con 30.

#### B121 · El índice del libro en el panel

**Hallazgos:** fuera de la auditoría: los libros en el sitio, decididos por el dueño el 2026-12-16 · **Depende de:** B120 · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** C41

**Qué pasa.** Con lo que deja B120:

- Cada pieza de un libro se coloca desde su propia ficha, cambiando su parte y su posición una por una. Para ordenar un libro de sesenta poemas hay que abrir sesenta fichas, y ninguna enseña el orden completo.
- Cada formulario del panel envía como mucho 1000 campos (`DATA_UPLOAD_MAX_NUMBER_FIELDS`, `config/settings.py:199`).

**Alcance.**

- La ficha del libro suma, en línea, «Poemas del libro» y «Textos del libro», con estas columnas:
  - el título, con un enlace a la ficha de la pieza;
  - el estado;
  - la parte;
  - la posición.

  Ahí no se añaden ni se borran piezas: se añaden con los enlaces de B120.
- La ficha suma también un «Índice» de solo lectura:
  - enseña el orden completo, con poemas y textos juntos (`Edition.reading_order()`), y el título de cada parte donde empieza su tramo;
  - si una parte sale dos veces porque sus piezas no van seguidas, lo avisa.
- Al guardar, las posiciones se renumeran de 10 en 10 en el orden de lectura, para que quepa una pieza entre dos. La función va en `apps/content/services.py`, porque B125 también la usa.
- El índice se puede editar mientras se pueda editar el libro: la autora, en borrador o con cambios pedidos; la editora, siempre.
- El desplegable de la parte ofrece solo las partes de ese libro, y las trae en una sola consulta para todas las filas.
- Se mide cuántos campos envía un libro de 150 piezas. Si pasa de 1000, hay dos salidas: subir el límite en `config/settings.py`, con su motivo, o que la ficha diga hasta cuántas piezas caben.

**Hecho cuando.**

- Por HTTP:
  - la autora reordena su libro desde su ficha, y el índice sale en el nuevo orden, renumerado;
  - con el libro en revisión, la autora no puede reordenarlo, y la editora sí.
- Un POST armado a mano con una parte de otro libro no valida.
- La ficha del libro hace las mismas consultas con 3 piezas que con 30.
- Un libro de 150 piezas se guarda sin error.
- El caso 5.5 de la guía suma el índice.

#### B122 · La revisión del libro

**Hallazgos:** fuera de la auditoría: los libros en el sitio, decididos por el dueño el 2026-12-16 · **Depende de:** B120 · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** C40, C42

**Qué pasa.** Comprobado sobre `main` (`daabb23`), con lo que deja B119:

- `perform_transition` (`apps/content/workflow.py:84`) mueve una pieza, con su fila bloqueada, y deja su línea en la bitácora.
- Las acciones del panel (`_run`, `apps/content/admin.py:330`) recorren lo seleccionado de a una pieza. La que falla queda como estaba, con un aviso, y las demás se mueven. No hay «todo o nada».
- Tras B119, las acciones de un libro mueven solo el libro:
  - para publicar un libro de sesenta poemas, además hay que seleccionar y publicar los sesenta;
  - para publicar una parte, hay que encontrar sus poemas entre los demás.

**Alcance.**

- `workflow.perform_book_transition(edition, name, user, note="", when=None, parts=None)` mueve, en una transacción, el libro y aquellas de sus piezas que estén en un estado de origen de la transición:
  - cada pieza deja su línea en la bitácora, con la nota «Con el libro.» o con la que se dé;
  - si una pieza falla, no se mueve nada, y el aviso dice cuál falló y por qué.
- Las acciones del libro arrastran a estas piezas:

  | Acción del libro | Sus piezas que se mueven |
  | --- | --- |
  | Enviar a revisión | las que están en borrador o con cambios pedidos |
  | Pedir cambios, aceptar, rechazar | las que están en revisión |
  | Reabrir | las rechazadas |
  | Programar… | las aceptadas, con la misma fecha |
  | Desprogramar | las programadas |
  | Publicar… | las aceptadas o programadas de las partes elegidas |
  | Despublicar, archivar, restaurar | ninguna: el libro las oculta o las vuelve a enseñar (C42) |

- «Publicar…» lleva a una página intermedia, como la de «Programar…» (`templates/admin/content/schedule.html`):
  - tiene una casilla por parte y otra para «Sin parte»;
  - cada casilla dice cuántas piezas aceptadas tiene, y todas llegan marcadas;
  - al confirmar, se publican las piezas de lo marcado, y el libro, si no lo estaba.
- La editora puede seguir moviendo una pieza sola desde la lista de poemas o de textos.
- Cuando la autora envía su libro a revisión, el libro arrastra a sus piezas.
- Los mensajes dicen cuántas piezas de cada clase se movieron y cuántas quedaron como estaban, por ejemplo: «Libro publicado con 38 poemas y un texto; 2 poemas siguen en revisión». El género sale de `config/panel_agreement.py`.
- Los avisos:
  - al publicar o programar un libro cuya publicación del catálogo no está publicada, que no se verá hasta publicarla;
  - al publicar una pieza cuyo libro no está publicado, que no se verá hasta publicar el libro.
- El caso 5.5 de la guía suma la revisión y la publicación por partes.

**Decisiones técnicas propuestas, para el veto del dueño.**

- Rechazar, reabrir, programar y desprogramar el libro también arrastran a sus piezas, aunque C40 solo nombra enviar, pedir cambios, aceptar y publicar. Si no, un libro rechazado dejaría sus poemas en revisión.
- Despublicar, archivar y restaurar mueven solo el libro. Sus piezas conservan su estado y, cuando el libro vuelve, vuelven como estaban.
- Todo o nada: un libro publicado a medias sería una muestra que nadie eligió.

**Hecho cuando.**

- Por HTTP, con los grupos reales y mirando la bitácora de cada pieza:
  - la autora envía su libro a revisión, y con él pasan sus piezas en borrador, pero no las que ya estaban aceptadas;
  - la editora lo acepta y publica la parte I y no la II: el sitio enseña el libro con las piezas de la parte I y nada de la II. Después publica el resto;
  - quien tiene `publish_edition` y no `publish_poem` no publica nada: ni el libro ni ninguna pieza;
  - al despublicar el libro, sus piezas se ocultan en todas las superficies. Al volver a publicarlo, reaparecen sin que se toque su bitácora.
- Un libro programado se publica a su hora con sus piezas, por `publish_due_items` y con el actor del sistema.

#### B123 · La página del libro y la lectura en orden

**Hallazgos:** fuera de la auditoría: los libros en el sitio, decididos por el dueño el 2026-12-16 · **Depende de:** B119 · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** C38, C42, C45, C46, C48, decisión visual del dueño

**Qué pasa.** Comprobado sobre `main` (`daabb23`):

- La página de una publicación (`templates/showcase/publication_detail.html`, con su vista en `apps/showcase/views.py:32`) enseña:
  - la cubierta, la cejilla, los datos y la sinopsis;
  - «Participan», «Dónde conseguirlo» y «Reseñas»;
  - el pie (`publication_pie`).

  No enseña nada del libro.
- La página de un poema (`templates/content/poem_detail.html`):
  - lleva la cejilla «Poemas», que lleva a `/poemas/`;
  - sus vecinas van por fecha (`apps/content/views.py:136`);
  - la primera puerta de su pie es «Índice · Todos los poemas» (`poem_pie`, `apps/site/templatetags/pie.py:60`).
- La de un texto funciona igual, con «Todos los textos» (`article_pie`, `:50`).
- Las vecinas son siempre de una sola clase:
  - sus puertas dicen «Poema anterior» o «Texto anterior» (`puertas_vecinas`, `:36`);
  - `vecinos_en_lista` (`apps/site/pie.py:12`) busca en un solo modelo.
- El `<title>` y el og:title de una pieza son su título (`templates/content/poem_detail.html:4` y `:9`): un poema «IV» se compartiría como «IV».
- La vista previa de una página la abre quien puede ver la pieza en el panel (`can_preview`, `config/publishing.py:110`). La de una publicación pide el permiso de las publicaciones, que la autora no tiene: no podría ver su libro antes de publicarlo.

**Alcance.**

- **La página de la publicación**, cuando su libro está publicado, suma:
  - la dedicatoria;
  - los epígrafes, con su fuente;
  - el índice por partes: cada parte, con su título y su epígrafe, y cada pieza, con su título y un enlace;
  - el colofón.

  Además:
  - el índice tiene su propia dirección (`#indice`);
  - enseña solo lo publicado, con `Edition.reading_order()` sobre `published()` y con un número fijo de consultas;
  - si alguna pieza del libro está sin publicar, el índice avisa que es una muestra (C46).
- **La página de una pieza de libro:**
  - la cejilla nombra el libro y lleva a su índice;
  - nombra su parte;
  - «anterior» y «siguiente» siguen el orden del libro, de una parte a otra y de un poema a un texto, y se saltan lo no publicado. Cada rótulo dice si la vecina es un poema o un texto;
  - la primera puerta del pie es «Índice · Nombre del libro», y lleva al índice;
  - si la pieza no tiene un `<title>` y un og:title propios, son «IV · Nombre del libro»;
  - en los textos, el JSON-LD suma `isPartOf`, con el libro.
- **La vista previa:**
  - la de la página de la publicación la abre también quien puede ver el libro en el panel. Así, la autora ve la de su libro aunque la publicación no esté publicada;
  - va sin caché y sin indexar (`marked_as_preview`);
  - lo que no tiene página pública se nombra sin enlace (C35).
- **Un libro de ejemplo** en los datos de desarrollo (`backend/datos_de_desarrollo/datos.json`), de ficción (C4):
  - tiene dedicatoria, dos epígrafes, un prólogo, dos partes con su epígrafe, poemas sin título numerados y un colofón;
  - tiene también un poema sin publicar (`DEMO_UNPUBLISHED`), para que se vea la muestra;
  - su página y uno de sus poemas entran en `tools/ux/pages.txt`.
- **Decisión visual del dueño**, con alternativas a 951 px y en el teléfono:
  - dónde va el índice en la página de la publicación;
  - cómo se ven las partes y sus epígrafes;
  - cómo se ven la cejilla y la parte en la página de la pieza;
  - cómo se ve el aviso de la muestra.
- En `docs/guia-pruebas-manuales.md`, §1 suma la página de una publicación con libro.

**Hecho cuando.**

- Por HTTP:
  - la página de una publicación con su libro publicado enseña la dedicatoria, los epígrafes, el índice con sus partes y el colofón;
  - una pieza sin publicar no sale en el índice, y la página avisa de la muestra; con todas las piezas publicadas, no avisa;
  - con el libro sin publicar, la página no tiene índice. El equipo y la autora del libro lo ven en la vista previa, sin caché y sin indexar; otra autora no;
  - la página del poema «IV» tiene la cejilla del libro, su parte, el `<title>` «IV · Nombre del libro» y la puerta al índice. Sus vecinas siguen el orden del libro: se saltan una pieza sin publicar, pasan de una parte a otra y de un poema a un texto.
- `tests/config/test_performance.py`: la página de la publicación y la de una pieza hacen las mismas consultas con 3 piezas que con 30.
- La prueba de humo en el navegador (`tools/ux/browser-smoke.js`) pasa por las dos páginas nuevas.
- El dueño aprobó una de las alternativas.

#### B124 · El nombre del libro, fuera del libro

**Hallazgos:** fuera de la auditoría: los libros en el sitio, decididos por el dueño el 2026-12-16 · **Depende de:** B123 · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** C47, C48, decisión visual del dueño

**Qué pasa.** Comprobado sobre `main` (`daabb23`):

- Una pieza se nombra solo por su título:
  - en las filas de poemas y textos (`templates/partials/_poem_card.html` y `_article_card.html`), que salen en las listas, en las fichas de las personas, en las colecciones y en las reseñas;
  - en los resultados de la búsqueda (`templates/site/partials/_search_results.html`);
  - en las puertas «Poema registrado» de la página de un registro (`recording_pie`, `apps/site/templatetags/pie.py:69`);
  - en la portada, en el poema de la tirada (`templates/site/partials/_tirada.html:40`) y en el poema destacado (`templates/site/home.html:99`).
- En todos esos sitios, un poema «IV» se leería como «IV», sin su libro.
- Las fichas de las personas enseñan todos sus poemas, sin paginar (`apps/people/views.py:28` y `apps/content/views.py:98`): un libro de sesenta poemas les suma sesenta filas.

**Alcance.**

- Cada pieza de libro lleva el nombre del libro junto a su título, en todos esos sitios.
- `for_row()` (`apps/content/models.py:228` y `:406`) y las consultas de la búsqueda (`apps/site/views.py:206` y `:213`) traen el libro y su publicación en la misma consulta.
- **Decisión visual del dueño**, con alternativas a 951 px y en el teléfono:
  - cómo se nombra el libro en una fila y en un resultado de la búsqueda;
  - en las fichas de las personas, una de dos formas: una fila por pieza, con su libro, como hoy, o un bloque por libro, con sus piezas en el orden del libro y un enlace a su índice. Las dos enseñan cada pieza, como pide C47.

**Hecho cuando.**

- Por HTTP, en cada uno de estos sitios: las filas de `/poemas/` con la casilla marcada, una colección, la ficha de una persona, la búsqueda, la página del registro, y la tirada y el poema destacado de la portada. En todos, una pieza de libro sale con el nombre del libro y una suelta sale sin él.
- `tests/config/test_performance.py`: esas páginas hacen las mismas consultas con piezas de libro que sin ellas.
- El dueño aprobó una de las alternativas.

#### B125 · «Duplicar en un libro…»

**Hallazgos:** fuera de la auditoría: los libros en el sitio, decididos por el dueño el 2026-12-16 · **Depende de:** B121 · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** C43, C44, C48

**Qué pasa.** Comprobado sobre `main` (`daabb23`):

- Las acciones de poemas y textos son solo las del flujo (`apps/content/admin.py:265`).
- Copiar una pieza a mano obliga a escribir otra vez el título, el cuerpo, el epígrafe y las firmas en su orden. En un texto, también la bajada, el tipo, la sección, las etiquetas, las obras reseñadas y la imagen.
- Tras B119, el libro de una pieza publicada queda fijo (C44). Para llevarla a otro libro, hay que duplicarla (C43).

**Alcance.**

- Las listas de poemas y de textos suman la acción «Duplicar en un libro…». Lleva a una página intermedia donde se elige el libro, entre los que puede editar quien la usa, y, si se quiere, la parte.
- Cada copia:
  - nace en borrador, es de la dueña del libro y lleva sin marcar la casilla `in_listings`;
  - lleva todo lo que se escribe: el título, el cuerpo, el epígrafe, las firmas en su orden, la imagen para redes y los campos para buscadores. En un texto, también la bajada, el extracto, el tipo, la sección, las etiquetas, las obras reseñadas y la imagen de portada;
  - no lleva la dirección del original: la arma la función de B120. Tampoco lleva la bitácora, las notas, la fecha, las colecciones ni el registro;
  - va tras la última pieza de la parte elegida, o al final del libro, y el libro se renumera con la función de B121;
  - en un texto, las imágenes de su cuerpo quedan anotadas para la copia (`sync_body_images`, `apps/content/services.py:120`).
- El original no cambia.
- El mensaje enlaza a cada copia.
- El caso 5.5 de la guía suma el duplicado.

**Decisiones técnicas propuestas, para el veto del dueño.**

- El registro no se copia, porque graba una versión y la copia es otra.
- Se puede duplicar una pieza suelta o una de un libro, publicada o no, y varias a la vez.

**Hecho cuando.**

- Por HTTP, con los grupos reales:
  - la autora duplica su poema publicado en su libro en borrador. La copia tiene todo lo que se escribe, las firmas en su orden, una dirección con la de la publicación delante y su sitio en la parte elegida. No tiene bitácora, notas, fecha, colecciones ni registro;
  - el original conserva su dirección, su estado y su bitácora;
  - un POST armado a mano con el libro de otra autora no copia nada.
- La copia de un texto lleva sus etiquetas, sus obras reseñadas y las imágenes de su cuerpo anotadas.

#### B126 · La guarda de identificadores reconoce los de tres cifras

**Hallazgos:** fuera de la auditoría: visto al armar la tanda 12, el 2026-12-16 · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** Comprobado sobre `main` (`746c38e`):

- `tools/ci/decision_refs.py` cuenta, archivo por archivo, los identificadores de decisión, de ticket y de sesión que hay en el código. El CI falla si un archivo suma alguno (job `hygiene`, por pre-commit). Es la guarda de la regla 5 de CLAUDE.md.
- Su patrón (`tools/ci/decision_refs.py:33-45`) reconoce los tickets de dos cifras (`B\d{2}`) y las decisiones de una o dos (`[DC]\d{1,2}`):
  - un comentario que nombre B100 o un ticket posterior pasa sin aviso;
  - lo mismo pasará con C100 y D100 en adelante, cuando los haya.
- Los tickets B100 a B118 se hicieron sin esa guarda, y no se coló ninguno: hoy no hay identificadores de tres cifras en el código. Pero la tanda 12 suma mucho código nuevo.
- Las reglas de bandit también son una B con tres cifras, de B101 a B703, y se pisan con los números de nuestros tickets:
  - dos comentarios las nombran para callar un aviso, como pide bandit: `# nosec B308, B703`, en `backend/apps/content/templatetags/authored.py:31` y en `backend/config/panel_agreement.py:181`;
  - si el patrón solo se ampliara a tres cifras, esos dos comentarios contarían como tickets.

**Alcance.**

- El patrón reconoce los tickets de dos y tres cifras (B07, B119) y las decisiones de una a tres (C5, C48, C100).
- La lista de reglas que sigue a `nosec` en un comentario es de bandit y no cuenta. Un ticket en otro lugar de esa misma línea sí cuenta.
- El comentario del patrón explica las formas nuevas y por qué se salta la lista de `nosec`.
- La línea base no cambia: con el código de hoy, los conteos son los mismos.

**Hecho cuando.**

- `backend/tests/infra/test_decision_refs.py` suma estos casos, con su control:
  - B119 y C100 en el código cuentan;
  - `# nosec B308, B703` no cuenta;
  - en una línea con `nosec`, un ticket fuera de la lista de reglas sí cuenta.
- `python3 tools/ci/decision_refs.py` pasa sobre el repositorio sin que haya que tocar la línea base.

### Tanda 13 — Lo que dejó B120

#### B127 · Las listas del panel caben a 951 px

**Hallazgos:** fuera de la auditoría: visto al hacer B120, el 2026-12-16 · **Depende de:** — · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** decisión visual del dueño

**Qué pasa.** Comprobado sobre `main` (`e11eb6d`), a 951 px (la ventana del dueño), con los datos de desarrollo y una cuenta de editora:

- Cada lista del panel va entre dos columnas: el menú lateral de Django, abierto de inicio, a la izquierda, y el filtro, a la derecha. A la tabla le quedan 382 px, y 612 en las listas sin filtro.
- No caben 14 de las 21 listas que ve la editora. Las columnas que no caben solo se ven desplazando la tabla a lo ancho, y con el ratón ese desplazamiento casi no se nota:
  - la fecha de publicación en poemas, textos, colecciones y libros, y también el estado en textos;
  - «Empieza el», «Ciudad» y «Publicado» en eventos;
  - «Convocatoria» y «Recibido el» en envíos, y «Cierra el» y «Abierta» en convocatorias;
  - «Grabado el» en registros y «Subido el» en la biblioteca de medios;
  - «En activo», «Rol», «Integrante desde» y «Cuenta» en personas;
  - «Editorial», «Año de publicación» y «Publicación del colectivo» en obras;
  - «Fecha» y «Publicada» en prensa, y «Edición propia», «Publicada» y «Destacada» en publicaciones;
  - en suscriptores, cinco de sus seis columnas: la tabla pide 1161 px.
- A 1280 px todavía no caben cuatro: suscriptores, personas, obras y envíos.
- La flecha doble que hay junto al menú lo cierra, y Django recuerda lo elegido en ese navegador. Pero nada lo dice, y en otro navegador el menú vuelve a empezar abierto.
- B120 sumó la columna «Libro» a poemas y textos, que corta un poco más la fecha.

**Alcance.**

- A 951 px, las listas del panel enseñan sus columnas sin desplazar la tabla. Se mide con el guion que dio las cifras de arriba, que pasa a `tools/ux/`.
- En el teléfono, como hoy: Django ya esconde el menú y pone el filtro bajo la tabla.
- Lo que se cambie va en los estáticos y las plantillas propias del panel (`backend/static/admin/`, `backend/templates/admin/`), y no toca los archivos de Django.
- **Decisión visual del dueño**, con alternativas a 951 px. Las cifras son de una prueba, inyectando el cambio en el navegador:
  - **A · El filtro sobre la tabla.** En las ventanas estrechas, el filtro pasa arriba, en una franja. A la tabla le quedan 612 px, y siguen sin caber 9 listas.
  - **B · El menú cerrado de inicio.** En las ventanas estrechas, el menú empieza cerrado y la flecha doble lo abre; quien lo abre lo encuentra abierto la vez siguiente. A la tabla le quedan 658 px, y siguen sin caber 4 listas: suscriptores, personas (por 11 px), obras y envíos.
  - **C · Las dos (recomendada).** A la tabla le quedan 888 px, y solo no cabe suscriptores, con sus seis columnas.
- Si con la alternativa elegida alguna lista sigue sin caber, el PR dice cuál y qué se hace con ella: quitar o juntar columnas, o dejar que se desplace.

**Hecho cuando.**

- A 951 px, las listas del panel caben en su caja, salvo las que el PR deje dichas.
- La prueba de humo en el navegador (`tools/ux/browser-smoke.js`) lo comprueba en las listas que caben.
- El dueño aprobó una de las alternativas.

### Tanda 14 — Lo que dejó B127

#### B128 · La hoja del libro en el panel, en la prueba de selectores

**Hallazgos:** fuera de la auditoría: visto al hacer B127, el 2026-12-17 · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** Comprobado sobre `main` (`4fed8ca`):

- `tests/static/test_css_selectors_match.py` exige que cada selector de cada hoja case en alguna página de su vitrina. Del panel revisa las hojas de `PANEL_SHEETS`: `admin/editorial_notes.css` y, desde B127, `admin/lists.css`.
- `admin/book_index.css`, de B121 y B122, no está en esa lista, y ninguna otra prueba la lee. Estila tres cosas:
  - el índice del libro en su ficha: `.indice-del-libro`, `.indice-aviso`, `.indice-tramos`, `.indice-posicion` y `.indice-clase`;
  - las tablas de sus piezas: `.tabla-del-libro`, con `td.original` y `tr.has_original` de Django;
  - la página de «Publicar…» de los libros: `.libro-por-publicar`, `.partes-por-publicar`, `.libro-estado`, `.parte-cuenta` y `.libro-aviso`.
- Si una plantilla cambia una de esas clases, o Django cambia las suyas, la regla deja de aplicarse sin que falle nada. Es lo que la prueba de selectores vigila en las demás hojas.

**Alcance.**

- `admin/book_index.css` pasa a `PANEL_SHEETS`.
- La vitrina suma, con la cuenta de una editora, las páginas en que se ven los estados opcionales de la hoja:
  - la ficha de un libro con partes y piezas en sus tablas, y con una parte en dos tramos, que da el aviso del índice;
  - la página de «Publicar…» de un libro con partes y la de un libro en un estado que no se puede publicar, que da su aviso.
- Si un selector no casa en ningún estado posible, se corrige o se quita, y el PR dice por qué.

**Hecho cuando.**

- La prueba de selectores revisa `admin/book_index.css`, y cada selector de la hoja casa en alguna página de la vitrina.
- Cambiar en una plantilla una clase de la hoja hace fallar la prueba (mutación).

### Tanda 15 — Lo que dejó la prueba de los seis casos visuales

#### B129 · La tirada, sin los números bajo los pliegos

**Hallazgos:** fuera de la auditoría: visto por el dueño al probar a mano la tirada, el 2026-12-17 · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** decisión del dueño, que se registra al hacerlo

**Qué pasa.** Comprobado sobre `main` (`e4c8e82`), a 951 px y en el teléfono, con los datos de desarrollo:

- Bajo cada pliego de la tirada de la portada va su folio: «Nº 01», «Nº 02»… Es `p.pliego-folio`, en `templates/site/partials/_tirada.html`.
- El número sale de contar los pliegos. El orden lo pone la «Posición» de cada registro en el panel, y nada lee el folio.
- Desde 1100 px, los folios de los pliegos ya vistos se esconden, porque se montaban. A 951 px y en el teléfono esa regla no llega: al elegir otro registro, los números quedan unos encima de otros o tapados.
- El dueño, al probarla: es información que sirve para el programa, no para quien navega. Pidió quitarlos.
- Ninguna decisión registrada los pide: D19 y D20, las de la tirada, no los nombran.

**Alcance.**

- Fuera el folio de cada pliego: el párrafo de la plantilla y sus reglas en `static/css/componentes.css`, también la que lo escondía desde 1100 px.
- Si al quitarlo queda un hueco bajo la pila, se ajusta, y el PR dice cómo.
- `tests/site/test_tirada.py` deja de afirmar «Nº 01»: afirma que el pliego no lleva folio, con el control positivo de que sigue llevando su título y su sello.
- La decisión del dueño, con su porqué, va a `docs/deferidos-y-decisiones.md`.

**Hecho cuando.**

- Ningún pliego de la tirada lleva número, a ningún ancho.
- La prueba lo vigila, con su control positivo.
- El dueño vio el antes y el después a 951 px y en el teléfono, y lo aprobó.

#### B130 · Las palabras de los sellos del cierre, enteras

**Hallazgos:** fuera de la auditoría: visto al probar a mano los sellos con el dueño, el 2026-12-17 · **Depende de:** — · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** decisión visual del dueño

**Qué pasa.** Comprobado sobre `main` (`e4c8e82`) con los datos de desarrollo, midiendo en el navegador el ancho que tiene la palabra grande dentro de su sello y el que pide entera:

- A 390 px, en el teléfono, donde van de dos en dos, a la palabra le caben 93 px. A 28 px de cuerpo, «DOSSIER» pide 124, «PRENSA» 116, «ALIADOS» 122 y «ESCRÍBENOS» 182.
- A 951 px, con los cuatro en fila, le caben 135: las tres primeras caben, y «ESCRÍBENOS» pide 185.
- A 1440 px le caben 246, y «ESCRÍBENOS», a 40 px, pide 256.
- La regla general de `static/css/base.css` (`overflow-wrap: break-word`, para que una dirección de correo larga no se salga a 320 px) parte la palabra donde se acaba el sitio, sin guion: «DOSSI / ER», «PREN / SA», «ALIAD / OS» y «ESCRÍ / BENO / S» en el teléfono; «ESCRÍBE / NOS» a 951 y 1024 px; «ESCRÍBEN / OS» de 1100 a 1280, y «ESCRÍBENO / S» a 1440.
- En el teléfono también se parte una palabra pequeña: «ENTREVIST / AS».
- D31, la decisión de los sellos, da por hecha la palabra entera.
- El barrido con navegador del mismo día no lo vio: midió la posición, los giros y las tintas de los sellos, no si las palabras cabían.

**Alcance.**

- Las palabras de los sellos, la grande y la pequeña, van enteras a todo ancho, del teléfono a 1920 px.
- **Decisión visual del dueño**, con capturas a 951 px y en el teléfono. Alternativas a medir, que se pueden combinar:
  - **A · La palabra se ajusta a su sello.** El tamaño de la palabra grande depende del ancho del sello, el mismo para los cuatro, y cabe la más larga. A 951 px, «ESCRÍBENOS» bajaría a unos 21 px, y en el teléfono a unos 14, cerca de los 12 de la palabra pequeña.
  - **B · Más sitio para cada sello.** En el teléfono, un sello por fila; en pantalla ancha, de dos en dos hasta que quepan los cuatro en fila. Cambia la rejilla que fija D31.
  - **C · Otra palabra para el sello de contacto.** Una más corta que «ESCRÍBENOS»; las otras tres caben desde 951 px.
- La prueba de humo en el navegador (`tools/ux/browser-smoke.js`) comprueba que ninguna palabra de los sellos se parte, a 390, a 951 y a 1440 px.

**Hecho cuando.**

- A 390, 951 y 1440 px, ninguna palabra de los sellos se parte.
- La prueba de humo lo vigila, y con la regla de hoy falla (mutación).
- El dueño aprobó una de las alternativas, vista a 951 px y en el teléfono, y D31 dice lo que cambie.

### Tanda 16 — Las publicaciones en la ficha de una persona

#### B131 · Las publicaciones, en la ficha de cada persona

**Hallazgos:** fuera de la auditoría: visto por el dueño al mirar las fichas de quienes publicaron un libro, el 2026-12-21 · **Depende de:** — · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** C42, C45, C46, C47, D43

**Qué pasa.** Comprobado sobre `main` (`d86f45c`) con los datos de desarrollo:

- La ficha de una persona arma «Libros» con las piezas que firma dentro de un libro que se lee en el sitio (`by_book`, `apps/content/models.py`), en `/integrante/` y en `/colaborador/`. Ninguna de las dos vistas lee las publicaciones en que participa (`Publication.participants`):
  - Fernanda Soto participa en seis publicaciones del catálogo, y su ficha no nombra ninguna;
  - de las seis de Andrés Cáceres, la suya nombra una, «Lengua de sal», la única que se lee en el sitio.
- Un libro ajeno se enseña igual que uno propio. Paula Miranda firma el prólogo de «Lengua de sal», que es de Andrés, y su ficha dice «Libros · Lengua de sal · Libro · 2021», sin nombrarlo a él.
- El bloque de un libro crece con su índice: una fila por pieza, sin tope. Un libro de sesenta poemas llevaría el resto de la ficha varias pantallas más abajo.
- La forma de ese bloque se decidió en B124, con el dueño ausente.

**Alcance.** El dueño eligió la forma entre alternativas, en cuatro tableros, y aprobó la regla completa: se construye como en el tablero.

- **«Publicaciones»**, en lugar de «Libros», en las dos fichas, con las publicaciones del catálogo en que la persona participa, de la más reciente a la más antigua:
  - abierta, la que se lee en el sitio: su cubierta grande, qué es, de qué año y de qué editorial, su título, con quién la hizo, su sinopsis y, bajo «Se lee aquí», lo que la persona firma en ella. Si ninguna se lee en el sitio, la más reciente, sin índice;
  - las demás, debajo, en cubiertas pequeñas: cinco por fila, y en el teléfono, en una tira que se desliza. Cada una con su título, qué es, de qué año y con quién.
- **«En otros libros»**, aparte: lo que la persona firma en un libro en el que no participa. Cada fila dice de qué libro es y de quién.
- **El índice no alarga la ficha.** Lo que va en una parte del libro queda tras el nombre de la parte; lo que no va en ninguna, a la vista:

  | El libro | Lo que se ve al entrar |
  | --- | --- |
  | Con partes | Una línea cerrada por parte, con cuántos poemas tiene |
  | Sin partes | Los cinco primeros poemas, con su primer verso, y el botón «Ver los 12 poemas», que abierto dice «Mostrar menos» |
  | Con partes y poemas sueltos | Las dos cosas, en el orden del libro: un poema suelto es una línea que lleva a su página |
  | Con ocho poemas o menos | Todo abierto, con el nombre de cada parte encima |
  | Los libros anteriores de la misma persona | La cubierta más pequeña y ningún poema a la vista: sus partes, cerradas, o solo el botón |

- **La cubierta no se mueve** al abrir o cerrar el índice, y abrir una parte no cierra otra.
- Sin JavaScript: son `<details>`, como «Ver las N fotos» de una actividad.
- **Los datos de desarrollo** suman dos libros que se leen, de ficción, porque hoy ninguno pasa de ocho poemas: «Hilo de cobre» (sin partes) y «Cartografía del eco» (con partes y un poema suelto).
- La decisión del dueño, con su porqué, va a `docs/deferidos-y-decisiones.md`. `docs/arquitectura-contenidos.md` y `docs/guia-pruebas-manuales.md` se ponen al día.

**Decisiones técnicas propuestas, para el veto del dueño.**

- El índice enseña lo que la persona firma en el libro, no el libro entero: el índice completo está en la página del libro (C46). Quien participa en un libro sin firmar ninguna pieza lo ve entre las cubiertas pequeñas.
- En un libro con partes, más de ocho poemas sueltos seguidos se pliegan igual que en uno sin partes: los cinco primeros a la vista y los demás en una línea cerrada, «15 poemas más».
- «En otros libros» se pliega con la misma regla: con más de ocho piezas, las cinco primeras y el botón. A un libro largo le pueden faltar sus participantes en el panel, y entonces todos sus poemas caen ahí. El campo «participantes» explica ahora quién va en él.
- Un índice con poemas y textos cuenta los dos: «12 poemas y 1 texto».
- «Con quién» nombra hasta cuatro personas. De más, nombra a tres y cuenta el resto: «con Andrés Cáceres, Paula Miranda, Inés Rojas y 9 más». Una colectiva puede tener veinte.

**Hecho cuando.**

- Por HTTP, en la ficha de una integrante y en la de quien colabora sin serlo:
  - salen las publicaciones en que participa, con quién las hizo, y no sale una sin publicar;
  - lo que firma en un libro ajeno va en «En otros libros», con el nombre del libro y el de su gente, y no en «Publicaciones»;
  - cada fila de la tabla se cumple, y un poema sin publicar no sale ni se cuenta.
- `tests/config/test_performance.py`: la ficha hace las mismas consultas con dos piezas de libro que con veinte, y con dos publicaciones que con doce.
- La prueba de humo en el navegador (`tools/ux/browser-smoke.js`), a 951 px y en el teléfono: al abrir y cerrar cada parte y el botón, ni la cubierta ni la línea que se pulsa cambian de sitio, y abrir una parte no cierra otra.
- El dueño vio la ficha construida a 951 px y en el teléfono, y la aprobó.

### Tanda 17 — El editor del panel

#### B132 · El editor del panel, en castellano

**Hallazgos:** fuera de la auditoría: visto al comparar el editor antes de pasar a TinyMCE 8.12.0 (#388), el 2026-12-21 · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** D21

**Qué pasa.** Comprobado sobre `main` (`43f10d3`), en el editor del cuerpo de un texto:

- El panel se lee en castellano desde D21 y B77, salvo el editor, que comparten los textos y las páginas. Están en inglés los rótulos de sus botones («Bold», «Heading 2», «Undo»), el cuadro del enlace («Insert/Edit Link», «Text to display», «Save»), lo que pregunta si a una dirección le falta «https://» o «mailto:», el menú del botón derecho («Remove link») y el aviso al soltar un archivo.
- El cuadro del enlace ofrece dos cosas que no se guardan:
  - «Open link in… · New window». El enlace sale igual que sin elegirlo: el sitio no admite `target` en los enlaces;
  - los títulos del texto, que sugiere al escribir la dirección. El enlace queda en `#h_9745…`, y el título se publica sin ese `id`: no lleva a nada.

**Alcance.**

- Los textos del editor, en castellano: los que una persona puede ver, u oír con un lector de pantalla, con los botones y los complementos que usa el panel. Son 32.
- El cuadro del enlace pide solo lo que se guarda: la dirección, el texto y lo que sale al pasar el ratón.
- La guía de pruebas manuales suma el caso.

**Decisiones técnicas propuestas, para el veto del dueño.**

- Un guion propio, `backend/static/admin/richtext_es.js`, y no el paquete de idiomas de TinyMCE: se baja aparte, porque el de npm no lo incluye, y sería otra dependencia que vigilar.
- El botón del cuadro del enlace dice «Aceptar» y no «Guardar»: «Guardar» es el de la ficha, y el enlace no queda guardado hasta pulsarlo.
- El tercer campo del enlace dice «Texto al pasar el cursor» y no «Título», para que se sepa qué es y dónde sale.
- «Título 2» y «Título 3», con el nombre que tienen en Word y en Google Docs.
- «Notifications», el nombre de la zona de los avisos, se queda en inglés. TinyMCE lo trae fijo, y solo lo lee un lector de pantalla mientras hay un aviso.

**Hecho cuando.**

- La prueba de humo en el navegador (`tools/ux/browser-smoke.js`) recorre los botones, el pie, el cuadro del enlace y sus preguntas, el menú del botón derecho y el aviso. Falla si el editor dice algo que no está traducido, y si queda una traducción que ya no usa.
- La misma prueba comprueba que cada campo del cuadro del enlace llega al enlace y que, al escribir la dirección, no sugiere los títulos del texto.
- El dueño lo vio a 951 px y en el teléfono, y lo aprobó.

#### B133 · El editor del panel completa los enlaces, avisa de las fotos y subraya las faltas

**Hallazgos:** fuera de la auditoría: visto al hacer B132, el 2026-12-21 · **Depende de:** B132 · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** Comprobado sobre `main` (`20cfb1d`), en el editor del cuerpo de un texto:

- **Enlaces.** Si en «Dirección» se escribe `ejemplo.cl/poema`, el enlace queda en `/ejemplo.cl/poema`, una página que no existe, y nadie avisa. El editor solo pregunta por el «https://» si la dirección empieza por «www.».
- **Fotos.** Las fotos se suben en Recursos, y el editor lo dice al soltar un archivo, pero no siempre:
  - una foto soltada sobre el texto, o pegada sola, desaparece sin aviso;
  - la que viene dentro de un texto pegado queda en el editor como una imagen rota, y al guardar desaparece, también sin aviso. Si pesa más de unos 2 MB, no se guarda nada: viaja dentro del texto, el formulario admite 3 MB y el panel responde con un error 400.
- **Faltas.** TinyMCE apaga el corrector ortográfico del navegador, que en los demás cuadros del panel está encendido. Aunque estuviera encendido, no se verían sus sugerencias: el botón derecho sobre el texto abre el menú del editor, que solo dice «Enlace…», y tapa el del navegador, con el que además se copia y se pega.

**Alcance.**

- A la dirección que empieza por un dominio y no dice «https://», el editor se lo pone sin preguntar. Las del sitio (`/textos/`) y las que ya dicen cómo se abren (`http://…`, `mailto:…`) no cambian.
- Una foto soltada o pegada no entra nunca, y el editor siempre lo dice. El texto que venía con ella sí entra.
- El corrector del navegador revisa el texto, y el botón derecho abre el menú del navegador. Sobre un enlace sigue saliendo el del editor.
- La guía de pruebas manuales suma los casos.

**Decisiones técnicas propuestas, para el veto del dueño.**

- El editor no pregunta por el «https://»: lo pone. Para preguntar por `ejemplo.cl`, TinyMCE tendría que hacerlo también con las direcciones del sitio. La pregunta sobre los correos («mailto:») se queda.
- Un nombre de archivo sin su carpeta, como `poema.pdf`, se parece a un dominio y queda en `https://poema.pdf`. Hoy queda en `/poema.pdf`, que tampoco existe: los archivos del sitio están en `/media/…`.
- La imagen copiada de otra página entra sin aviso, porque al guardar se copia a Recursos (B86).
- El corrector se enciende solo si el español está entre los idiomas del navegador. Usa los diccionarios del navegador, y sin el de español subrayaría casi todo.
- Para enlazar una palabra quedan el botón y Ctrl+K; el menú del botón derecho ya no lo ofrece.

**Hecho cuando.**

- La prueba de humo en el navegador (`tools/ux/browser-smoke.js`) escribe en el cuadro del enlace direcciones de los tres tipos y comprueba cómo quedan.
- La misma prueba suelta una foto, y pega una sola y otra dentro de un texto: no entra ninguna y siempre hay aviso. La imagen copiada de una página y el texto sin fotos entran sin él.
- Y comprueba que el corrector está encendido en un navegador con español y apagado en uno sin él, y qué menú abre el botón derecho sobre el texto y sobre un enlace.
- El dueño lo vio a 951 px y en el teléfono, y lo aprobó.

### Tanda 18 — Un aviso de seguridad sin versión que lo corrija

Un aviso publicado el 2026-12-22 contra Pillow deja en rojo el CI de todos los PR, y aún no hay una versión de Pillow que lo corrija.

#### B134 · pip-audit deja pasar el aviso de `ImageMath` mientras Pillow sea la 13.0.0

**Hallazgos:** fuera de la auditoría: visto en el CI de B133 (#390), el 2026-12-22 · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** Comprobado sobre `main` (`20cfb1d`):

- El aviso GHSA-rr9w-vmjp-9cg9 (CVE-2026-137940), de gravedad moderada, se publicó el 2026-12-22 a las 00:26 UTC. En `ImageMath`, la división y el resto enteros de `INT32_MIN` entre `-1` desbordan y tumban el proceso; una imagen con ese valor sale de un TIFF preparado.
- Afecta a toda versión de Pillow hasta la 13.0.0, la que fija el lockfile. El arreglo ya está en Pillow, pero ninguna versión publicada lo trae; según su calendario, la próxima sale el 2 de enero.
- pip-audit marca por versión, así que el job `test` del CI falla en `main` y en todo PR. Como pip-audit va antes que pytest, el CI tampoco corre la suite.
- Ni el sitio ni sus dependencias usan `ImageMath`: en el contenedor `web`, fuera de su propio módulo, ningún paquete instalado lo nombra.

**Alcance.**

- pip-audit deja pasar ese aviso, y solo ese, mientras el lockfile fije Pillow 13.0.0. Con otra versión, el paso falla y pide quitar la excepción, para que no sobreviva a su motivo.
- ruff prohíbe importar `PIL.ImageMath` en el código del sitio y en `tools/` (TID251, la regla de las API prohibidas), con un mensaje que dice por qué.

**Decisiones técnicas propuestas, para el veto del dueño.** El dueño eligió, el 2026-12-22, esta excepción acotada en vez de esperar la versión corregida.

- La excepción va en el mismo paso del CI, con el número del aviso, y no en un archivo aparte: se ve donde se aplica.
- La guarda lee la línea de Pillow del lockfile que audita pip-audit (`backend/requirements-dev.txt`), no la versión instalada.
- Con otra versión, el paso falla en vez de dejar la excepción sin efecto: el PR que suba Pillow tiene que quitarla.
- La prohibición de `ImageMath` se queda después de quitar la excepción: es el módulo que evalúa expresiones, y ya tuvo avisos de ejecución de código en 2022 y en 2023.

**Hecho cuando.**

- El CI del PR de este ticket está en verde, con pip-audit, y el job `test` vuelve a correr la suite.
- Una prueba comprueba que ruff rechaza importar `PIL.ImageMath` de las tres maneras (`import PIL.ImageMath`, `from PIL import ImageMath` y `from PIL.ImageMath import …`), en el sitio y en `tools/`, y que acepta el resto de Pillow.
- Con otra versión de Pillow en el lockfile, el paso de pip-audit falla con el aviso de quitar la excepción.

### Tanda 19 — Errores que enseñan el arreglo

El 2026-12-22 el dueño preguntó cómo maneja el proyecto los errores, a la luz de una práctica del trabajo con agentes: que el propio proyecto diga qué falló y cómo se arregla, y que lo diga mientras se trabaja, para que quien programa, persona o agente, se corrija en el acto. Las guías consultadas coinciden en tres cosas:

- **El error dice cómo se arregla.** OpenAI escribe los mensajes de sus chequeos «to inject remediation instructions into agent context» ([fuente](https://openai.com/index/harness-engineering/)). Anthropic pide errores con «specific and actionable improvements» ([fuente](https://www.anthropic.com/engineering/writing-tools-for-agents)). Django pone el arreglo en el `hint` de cada chequeo ([fuente](https://docs.djangoproject.com/en/5.2/topics/checks/)), y Rust separa el error de la ayuda y marca qué arreglo se puede aplicar sin pensarlo ([fuente](https://rustc-dev-guide.rust-lang.org/diagnostics.html)).
- **El error llega en el acto.** Los chequeos rápidos corren «on every change, alongside the agent» ([Böckeler](https://martinfowler.com/articles/harness-engineering.html)). Los hooks de Claude Code le devuelven al agente lo que dijo el chequeo antes de que dé el trabajo por terminado ([documentación](https://code.claude.com/docs/en/hooks)).
- **Un error que se repite se vuelve un chequeo o una guía** dentro del repositorio, y no una nota de quien lo sufrió.

En ejecución, el manejo de los errores está bien, y esta tanda no lo toca:

- el registro sale en JSON y redactado;
- Sentry recibe solo lo de su lista blanca;
- el guardia de arranque dice cómo arreglar cada problema;
- `/readyz/` deja la causa en el registro;
- los 15 `except Exception` registran el error, lo convierten en un mensaje o fallan cerrados.

La tanda trabaja en lo que rodea al código: los mensajes, los chequeos en local, el CI y las pruebas.

**El orden.** Primero va B135, porque su regla rige los mensajes que escriben los demás tickets. Después hay tres líneas, que pueden ir en paralelo:

- **En local:** B136, B137 y, tras él, B138 y B139. B147 va cuando esté B136.
- **En el CI:** B140 y, tras él, B142. B141 va cuando se quiera.
- **En las pruebas y en el registro de operación:** B143 y B144, y B145 y B146.

B148 se sumó a la tanda cuando ya corría. Va antes que los pendientes, porque sin él el CI de todo PR queda en rojo.

B149 a B152 se sumaron al cerrar B144, por lo que se vio al leer las pruebas de las garantías. Van después de B144, en cualquier orden.

B153 a B157 se sumaron al cerrar B146, por lo que se vio al catalogar los errores. B153 y B155 son imprescindibles antes del lanzamiento: uno saca del log un dato de quien envía una propuesta, y el otro corrige las órdenes del primer despliegue. B155 va después de B142, que trae el ensayo de producción en que se prueban sus órdenes; los demás, en cualquier orden.

B158 se sumó el mismo día, porque el dueño vio que el aviso del hook del final del turno se repite en cada turno. No depende de nada.

B159 se sumó al cerrar B152, por lo que se vio al leer cómo decide la copia de desarrollo qué viaja. No depende de nada.

B160 se sumó al cerrar B156, por lo que se vio al probar la subida que no se puede limpiar. Depende de B156: usa su error del formulario.

B161 se sumó al cerrar B157, por lo que se vio al correr la suite entera de B150 antes de abrir su PR. No depende de nada.

Coordinación:

- B136, B137, B140, B142 y B147 tocan `.github/workflows/ci.yml`. Si dos van a la vez, el segundo se pone al día con `main` antes de fusionar.
- Ninguno cambia algo a la vista del sitio, así que no llevan tablero.
- Ninguno es imprescindible para lanzar.

**Lo que queda fuera:**

- las mutaciones que comprueban si las pruebas detectan un fallo, porque son otra herramienta;
- darle a un agente acceso al registro o a Sentry de producción, porque pide una decisión del dueño sobre privacidad.

Las «decisiones técnicas propuestas» de cada ticket van para el veto del dueño: si no las veta, se hacen así.

#### B135 · Los mensajes de error dicen qué falló, qué protege y cómo se arregla

**Hallazgos:** fuera de la auditoría: la consulta del dueño sobre el manejo de errores, el 2026-12-22 · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** Comprobado sobre `main` (`39f5c56`):

- La regla 6 («Errores», en CLAUDE.md y en CONTRIBUTING.md) dice cómo se registra un error, pero no qué dice su mensaje.
- Hay mensajes del proyecto que dicen qué falló, pero no cómo se arregla:
  1. La prohibición de `PIL.ImageMath` (`backend/pyproject.toml:15`) dice por qué está prohibido, no qué usar en su lugar.
  2. El nombre del contrato de import-linter (`backend/pyproject.toml:63`) es el único texto propio que se ve al romperlo. No dice que lo compartido va en `config/` o en `apps/site` (regla 1), ni que una arista nueva en `ignored_imports` pide motivo.
  3. El `hint` de `content.E001` (`backend/apps/content/checks.py`) dice por qué importa la página legal, no cómo se crea o se publica.
  4. Cuando la prueba de humo no entra al panel (`tools/ux/common.js:83`), no dice que cada intento fallido cuenta para el bloqueo del panel, ni cómo se levanta.
  5. `tools/ci/defensive_headers.sh:22` dice qué cabecera falta, pero no qué protege ni dónde se pone (`infra/caddy/Caddyfile`).
  6. `tools/vendor/update.py check` termina en un «FALLO» suelto (línea 73), sin la orden que lo arregla.
  7. Si la prueba de humo o la de contraste no pueden ni empezar (`tools/ux/browser-smoke.js:2295`, `tools/ux/contraste.js:67`), enseñan la traza y salen con 2. No dicen las dos causas de siempre: el sitio no responde en `--base`, o falta Chrome.
- La plantilla del PR no pregunta por los mensajes.

**Alcance.**

- **La regla 6** de CLAUDE.md y de CONTRIBUTING.md suma qué dice un mensaje de error que escribe el proyecto: un chequeo de Django, un guion, una guarda del CI o el mensaje de una prueba.
  - Dice qué falló y dónde (archivo y línea, si los hay), qué protege y cómo se arregla.
  - Si el arreglo es aflojar una guarda (una línea base, una excepción, un `nosec`, el valor esperado de una prueba), lo dice y pide el motivo. Si la guarda es de seguridad o de privacidad, se le pregunta al dueño.
  - CONTRIBUTING.md lleva un ejemplo «Mal/Bien», como las demás reglas, con uno de los mensajes de esta lista.
- **Los siete mensajes** de «Qué pasa», corregidos con la regla.
- **La plantilla del PR** suma la pregunta: «Si añade o cambia un chequeo, una guarda o un error esperado, ¿su mensaje dice qué falló, qué protege y cómo se arregla?».

**Decisiones técnicas propuestas, para el veto del dueño.**

- La regla separa dos clases de arreglo, como Rust. El que cambia el código se aplica. El que afloja una guarda pide motivo.
- No se reescriben los mensajes de las herramientas de otros (ruff, ESLint, pytest). Sí se reescribe lo que el proyecto les da para decir: el mensaje de una prohibición, el nombre de un contrato, el `hint` de un chequeo.
- Quedan fuera dos clases de texto:
  - los que ve quien visita el sitio, que tienen sus propias reglas;
  - los avisos del registro de operación, que son de B145 y B146.
- El contrato de import-linter se renombra, y con él su mención en CONTRIBUTING.md («Reglas del código») y el comentario de `backend/pyproject.toml:55`.
- El `hint` de `content.E001` lleva al panel por el camino que se ve, «Contenido › Páginas», con la dirección de la página que falta.

**Hecho cuando.**

- La regla está en CLAUDE.md y en CONTRIBUTING.md, y la plantilla del PR suma su pregunta.
- Cada uno de los siete mensajes, provocado a mano, dice qué falló, qué protege y cómo se arregla. El PR copia cada uno, antes y después.
- `test_banned_imports.py` y `test_legal_pages_protected.py` leen dos de esos mensajes. Siguen vigilando lo mismo, y si cambian, el PR dice por qué (regla 10).

**Al cerrarlo (2026-12-22, #393).** import-linter ya daba una guía propia al romperse el contrato (`broken_contract_guidance`, en `backend/pyproject.toml`), con dónde va lo compartido y cómo se añade una arista: en eso, «Qué pasa» se equivocó. El contrato conserva su nombre, y su guía suma que una arista nueva afloja la guarda y que el PR dice por qué. El aviso de `content.E001` da dos órdenes de terminal, una para crear la página y otra para publicarla, porque el panel no deja cambiar el estado de una página legal, y su prueba corre esas mismas órdenes.

#### B136 · Las guardas del CI, en guiones que también corren en local

**Hallazgos:** fuera de la auditoría: la consulta del dueño sobre el manejo de errores, el 2026-12-22 · **Depende de:** B135 · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** Comprobado sobre `main` (`39f5c56`):

- Dos guardas viven solo en el YAML del CI, así que no se pueden correr ni probar en local:
  - **La de pip-audit** (`.github/workflows/ci.yml:75-89`) deja pasar el aviso de `ImageMath` mientras el lockfile fije Pillow 13.0.0 (B134). Su lógica está escrita en el mismo paso.
  - **La de bandit** (`ci.yml:402-416`) guarda los avisos de bandit en un archivo y falla si alguno es `WARNING` o `ERROR`. En local, `bandit -r apps config -ll` («Comandos habituales» de CONTRIBUTING.md) no falla por eso. Un `nosec` que sobra pasa en local y rompe el CI: pasó en B114.
- Las versiones de lo que el CI baja están escritas solo en sus pasos: pip-audit 2.10.1, pre-commit 4.7.0, gitleaks 8.21.2 y trivy 0.72.0. Las dos últimas llevan además la suma sha256 de su archivo. Para correrlas en local habría que copiarlas.

**Alcance.**

- **`tools/ci/pip_audit.py`** corre pip-audit sobre `backend/requirements-dev.txt`, con las excepciones de `tools/ci/pip_audit_exceptions.txt`.
  - Cada excepción dice el aviso, el paquete con su versión exacta y el motivo.
  - Si el lockfile ya no fija esa versión, el guion falla y pide quitar la excepción.
  - Rechaza una excepción sin versión o sin motivo.
- **`tools/ci/bandit.py`** corre bandit como el CI y falla ante un `WARNING` o un `ERROR`. El mensaje da la causa de siempre (un `nosec` que ya no hace falta, o el nombre de una regla que no existe) y cómo se arregla.
- **`tools/ci/versions.env`** fija las versiones y las sumas. El CI lo carga en `$GITHUB_ENV` en los jobs que las usan, y `checks.py` (B137) lo lee.
- El CI llama a los dos guiones, en vez de llevar su lógica.

**Decisiones técnicas propuestas, para el veto del dueño.**

- Los guiones van en Python, sin dependencias, como `decision_refs.py`, y se prueban igual que él: se carga el módulo y se cambia por un doble lo que corre.
- La excepción de Pillow pasa al archivo de excepciones, que generaliza la guarda de B134. Cada excepción caduca sola cuando cambia la versión que la justifica.
- Las versiones van en un archivo que leen el CI y el comando local (regla 3). Dependabot tampoco las mira hoy, porque están dentro de órdenes `run:`, así que no se pierde nada.
- pip sigue fijado donde está: `test_tool_versions.py` ya ata sus copias.

**Hecho cuando.**

- El CI del PR está en verde con los guiones. Una prueba comprueba que `ci.yml` ya no lleva la lógica de las guardas ni las versiones escritas.
- Las pruebas de los guiones (`backend/tests/infra/test_ci_guards.py`), cada una con su control:
  - una excepción cuya versión ya no está en el lockfile hace fallar a `pip_audit.py`, con el mensaje que pide quitarla; con la versión del lockfile, pasa;
  - una excepción sin motivo se rechaza;
  - un `WARNING` en la salida de bandit hace fallar a `bandit.py`; sin él, pasa.
- Corridos en local con las versiones de `versions.env`, los dos dan lo mismo que en el CI.

**Al cerrarlo (2026-12-22, #394).**

- `pip_audit.py` también comprueba que pip-audit sea la versión de `versions.env`. Si no lo es, no audita y sale con 2, porque con otra versión el resultado podría no ser el del CI.
- Los dos guiones salen con 0, 1 o 2, como `checks.py`.
- La versión de gitleaks se repite en el gancho de `.pre-commit-config.yaml`, que no puede leer `versions.env`: una prueba ata esa copia.
- Las versiones se cargan con un paso propio en cada uno de los cuatro jobs que las usan.
- En local, los guiones corren desde la raíz, en la imagen de desarrollo, con las órdenes de «Comandos habituales» de CONTRIBUTING.md. En «Antes de abrir el PR», CLAUDE.md los pide en lugar de `bandit -r apps config -ll`.

#### B137 · Un comando corre en local lo que corre el CI

**Hallazgos:** fuera de la auditoría: la consulta del dueño sobre el manejo de errores, el 2026-12-22 · **Depende de:** B136 · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** Comprobado sobre `main` (`39f5c56`):

- «Antes de abrir el PR» (CLAUDE.md) pide siete órdenes, más ESLint y la prueba de humo si el cambio toca guiones, estilos o plantillas. Se corren a mano, una por una, y nada resume al final qué quedó en rojo.
- Hay cosas que el CI corre y en local no se corren:
  - pip-audit y gitleaks: «solo corren allí», dice CONTRIBUTING.md en «Flujo de trabajo»;
  - la higiene de pre-commit (los espacios y el salto de línea final), porque pre-commit no está instalado ni en la máquina ni en la imagen;
  - las pruebas que leen archivos de la raíz (`backend/tests/repo_root.py`), que se saltan en el contenedor `web` porque este monta solo `backend/`;
  - la ida y vuelta de las migraciones, los umbrales de cobertura por módulo, `check --deploy` con el entorno del CI y trivy sobre la imagen de producción.
- `pytest.ini` reutiliza la base de pruebas (`--reuse-db`), y eso esconde lo que siembran las migraciones. El CI la crea cada vez.
- Medido en la máquina de desarrollo:

  | Chequeo | Tiempo |
  | --- | --- |
  | ruff, un archivo | 0,2 s |
  | ESLint, un archivo | 0,4 s |
  | `decision_refs.py` | 1 s |
  | `manage.py check` | 1,4 s |
  | `makemigrations --check` | 1,6 s |
  | la suite, con seis procesos | unos 6 min |

**Alcance.**

- **`tools/ci/checks.py`** (Python 3, sin dependencias) corre, en partes paralelas, lo que corre el CI. Funciona desde cualquier árbol, también desde una copia de `git worktree`.

  | Parte | Qué corre | Job del CI |
  | --- | --- | --- |
  | `ruff` | `ruff check` y `ruff format --check`, en `backend/` y en `tools/` | `test` |
  | `imports` | `lint-imports --no-cache` | `test` |
  | `migraciones` | `makemigrations --check --dry-run`, y la ida y vuelta sobre una base nueva | `test` |
  | `pytest` | la suite entera, con las pruebas de la raíz y una base nueva; la cobertura y sus umbrales | `test` |
  | `deploy` | `check --deploy --fail-level WARNING` con el entorno del CI, sobre la base de `migraciones` | `test` |
  | `pip-audit` | el guion de B136 | `test` |
  | `bandit` | el guion de B136 | `security` |
  | `gitleaks` | todo el historial, con `.gitleaks.toml` | `security` |
  | `higiene` | `pre-commit run --all-files`, con lo que el CI salta | `hygiene` |
  | `eslint` | las dos configuraciones del CI | `navegador` |

- **Con `--browser`**, hace lo mismo que el job `navegador`: levanta su propio sitio con los datos de desarrollo y una cuenta del panel de clave al azar, y corre la prueba de humo y la de contraste.
- **Con `--full`**, suma la imagen de producción: la construye, comprueba que no trae las herramientas de desarrollo y la escanea con trivy.
- **Lo que no puede correr** (el arranque de producción tras Caddy y el respaldo) lo nombra al final, con la orden de B142 para ensayarlo.
- **El resumen final** da cada parte en verde o en rojo, con su tiempo. De cada parte en rojo dice:
  - qué protege;
  - las primeras líneas del error;
  - cómo se arregla;
  - la orden que la repite sola, como `--only pytest`.

  El registro entero de cada parte queda en una carpeta fuera del repositorio, y el resumen da su ruta.
- **Con `--fast`**, corre en segundos lo que se puede:
  - ruff sobre los archivos cambiados;
  - ESLint sobre los guiones cambiados;
  - `decision_refs.py`;
  - `manage.py check` y `makemigrations --check`.
- **Al salir**, el código dice el resultado: 0 si todo está en verde, 1 si algo falló y 2 si no pudo comprobar (Docker apagado, la imagen sin construir). En el último caso, dice qué falta.
- **Si el árbol cambia mientras corre**, el resumen lo dice y no da el resultado por bueno.
- **La documentación** nombra el comando:
  - CLAUDE.md, en «Antes de abrir el PR»;
  - CONTRIBUTING.md, en «Comandos habituales» y en «Flujo de trabajo»;
  - la definición de «Hecho» de este backlog, que ya no dice que pip-audit y gitleaks solo corren en el CI. Lo dice del arranque de producción y del respaldo.

**Decisiones técnicas propuestas, para el veto del dueño.**

- **Todo corre en la imagen de desarrollo** (`resenas-app:dev`), con el árbol montado en solo lectura, y no en el contenedor `web`. Así se ven las pruebas de la raíz y las copias de `git worktree`.
  - Antes de empezar, el comando comprueba que la imagen tiene las versiones del lockfile.
  - Si no las tiene, pide `docker compose build web`.
- **La base y Redis salen de un proyecto de Compose propio** (`resenas-checks`), con las imágenes del compose, sin puertos publicados y con las claves de ejemplo del CI.
  - El comando nunca toca la base de desarrollo ni lee los secretos del `.env`.
  - El proyecto queda levantado para la próxima vez, y `--stop` lo baja.
- **pytest corre en un solo contenedor**, con `-n` según los núcleos, como en el CI. Las demás partes corren al mismo tiempo.
- **pip-audit, pre-commit, gitleaks y trivy** se bajan en las versiones de `tools/ci/versions.env`, se verifican con su suma y se guardan en `~/.cache/resenas-checks/`, nunca dentro del repositorio.
- **El sitio de `--browser` es propio**, no el de desarrollo: tiene los datos del CI, y una clave equivocada no bloquea la cuenta del dueño.
- **El CI conserva sus pasos**, porque son lo que se lee cuando falla. Una prueba compara las órdenes, las versiones y los umbrales de `checks.py` con los de `ci.yml` (regla 3).
- **`--fast` mira lo cambiado** respecto de `origin/main`, también lo que aún no está rastreado.

**Hecho cuando.**

- `python3 tools/ci/checks.py` da verde sobre `main`, y el PR dice cuánto tardó, también con `--browser` y con `--full`.
- Con un error sembrado en cada parte, solo esa parte queda en rojo. El resumen dice qué protege, cómo se arregla y la orden que la repite sola. El PR lista los errores sembrados, uno por parte:
  - un import sin usar;
  - un import entre apps fuera de las aristas;
  - un campo sin migración;
  - una prueba rota;
  - un ajuste inseguro;
  - un `subprocess` con `shell=True`;
  - un paquete con un aviso;
  - un token de prueba;
  - un archivo sin salto de línea final;
  - un `var` en un guion.
- `--fast` tarda menos de 5 s con un archivo cambiado.
- Con Docker apagado, sale con 2 y dice cómo levantarlo.
- La prueba de la relación con el CI falla si se cambia un umbral solo en `ci.yml` (control).

**Al cerrarlo (2026-12-22, #395).**

- Los tiempos, en una máquina de 8 núcleos:
  - sin opciones, de 14 a 15 min, lo que tarda la suite: lo demás termina en menos de 2 min;
  - con `--browser --full`, 18 min 44 s, porque la prueba de humo (4 min 43 s) y la de contraste (23 s) corren al final;
  - `--fast`, con un archivo cambiado, de 3,2 a 3,5 s.
- El navegador corre al final, cuando lo demás terminó. En la primera corrida con `--browser`, en paralelo con la suite, dos comprobaciones de humo cayeron por `net::ERR_NETWORK_CHANGED`: Chrome corta lo que carga cuando Docker crea o quita un contenedor. Además, la suite tardó 21 min y el humo 9 min 41 s.
- El candado solo cubre lo que usa la base, el sitio o la imagen de producción: `--only ruff` corre mientras corre la suite.
- gitleaks lee también lo que aún no está en un commit. Corre con `--verbose`, para que el resumen diga el archivo y la línea, y con `--redact`, que tapa el valor. El CI también pasa a `--verbose`.
- El resumen enseña las líneas enteras, partidas a 100 columnas y sin los colores de la terminal. De una parte que no pudo comprobar, dice por qué. Un módulo bajo su mínimo de cobertura dice cuál es y cuál es el mínimo.
- Lo que solo corre el CI, el arranque de producción tras Caddy y el respaldo, lo nombra al final: ensayarlo en local es B142.
- La imagen de desarrollo no trae git: las pruebas que lo necesitan se saltan en ella y corren en el CI.

#### B138 · Lo aprendido al fallar el CI, dentro del repositorio

**Hallazgos:** fuera de la auditoría: la consulta del dueño sobre el manejo de errores, el 2026-12-22 · **Depende de:** B137 · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** Comprobado sobre `main` (`39f5c56`). Unas diez trampas aparecieron al fallar el CI, y se anotaron en las notas de memoria del agente, no en el repositorio. Otra sesión, u otra persona, vuelve a caer en ellas.

B137 vuelve imposibles la mayoría: la base que se reutiliza, las pruebas de la raíz, bandit, la higiene, gitleaks y trivy. Quedan estas:

- `decision_refs.py` cuenta solo los archivos rastreados (`git ls-files`). Un archivo nuevo con un identificador pasa en local hasta el `git add`, y falla en el CI.
- La tabla de §2 del backlog, sus fichas de §3 y la línea de avance se cuadran a mano, con un guion que solo tiene el agente.
- El runner del CI pinta el panel en DejaVu Sans, más ancha que la Noto Sans de la máquina de desarrollo. Lo que depende del ancho del texto se mide distinto: pasó en B127. `tools/ux/README.md` no lo dice.
- `docker compose exec web pytest` («Comandos habituales») hereda `--reuse-db`, y nada avisa de lo que esconde.
- Nada pide que un fallo del CI que no se vio en local se vuelva un chequeo local.

**Alcance.**

- **`decision_refs.py`** cuenta también los archivos sin rastrear que Git no ignora.
- **Una prueba cuadra el backlog** (`backend/tests/infra/test_backlog.py`):
  - cada fila de §2 tiene su ficha en §3, con el mismo título, tamaño y lanzamiento;
  - los números van seguidos, sin huecos ni repetidos;
  - la línea de avance dice cuántos tickets hay, cuántos están hechos y cuántos hay de cada tamaño.

  Su mensaje dice qué línea cambiar y a qué.
- **`tools/ux/README.md`** dice cómo medir con la letra del runner: la regla CSS que se inyecta con `page.route`.
- **CONTRIBUTING.md**, en «Comandos habituales», dice cuándo usar `--create-db`.
- **CLAUDE.md**, en «Flujo»: si el CI falla por algo que `checks.py` no vio, el arreglo suma el chequeo local que lo habría visto.

**Decisiones técnicas propuestas, para el veto del dueño.**

- Lo no rastreado cuenta en `decision_refs.py` porque es lo que llegaría al CI con el próximo `git add`. Siguen sin contar dos cosas:
  - lo que excluye `.gitignore`;
  - los `.md`, así que el documento personal de `docs/` no entra.
- La prueba del backlog vive con las pruebas de la raíz: corre en el CI y en `checks.py`, no en el contenedor.
- No entran las trampas del entorno del agente (`gh`, `jq`), que no son del repositorio.

**Hecho cuando.**

- **`decision_refs.py`**, probado con un repositorio temporal:
  - un archivo nuevo con un identificador de ticket, sin `git add`, lo hace fallar;
  - el mismo archivo, ignorado por `.gitignore`, no.
- **La prueba del backlog** da verde sobre este backlog, y da rojo, con su mensaje, en cada uno de estos casos:
  - una fila con otro tamaño que su ficha;
  - un número que falta;
  - un avance que no cuadra.
- Las dos líneas nuevas de CLAUDE.md y CONTRIBUTING.md y la de `tools/ux/README.md` están.

**Al cerrarlo (2026-12-22, #396).**

- `python3 tools/ci/checks.py`, sin opciones, en verde en 13 min 18 s: la suite es casi todo el tiempo.
- La prueba del backlog ya revisó su propio cierre: este commit de estado pasa por ella, con la fila, el avance y el recuento por tamaño.
- En la imagen de desarrollo, que no trae git, la prueba de `decision_refs.py` con un repositorio temporal se salta; la corren el CI y el anfitrión.

#### B139 · Los hooks de Claude Code revisan cada edición y el final del turno

**Hallazgos:** fuera de la auditoría: la consulta del dueño sobre el manejo de errores, el 2026-12-22 · **Depende de:** B137 · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** Comprobado sobre `main` (`39f5c56`) y en la documentación de los hooks de Claude Code:

- El repositorio no tiene `.claude/settings.json`, así que no hay hooks. `.gitignore:37` ignora solo `.claude/settings.local.json`, la configuración personal.
- Un agente se entera de su error cuando corre los chequeos a mano, o cuando falla el CI, minutos después del push.
- Lo que ofrecen los hooks:
  - **Tras una edición** (`PostToolUse`, con `Edit|Write`), un hook que sale con 2 le muestra al agente lo que escribió en stderr, en el mismo turno.
  - **Al terminar el turno** (`Stop`), salir con 2 impide terminar y le da al agente el motivo. La entrada trae `stop_hook_active` cuando ya se siguió por un hook. Tras ocho bloqueos seguidos sin un paso entre medio, Claude Code deja de hacerle caso.
  - Lo que un hook escribe al salir con 0 no lo ve el agente.
  - El hook de edición no corre cuando un archivo cambia por una orden de la terminal. El del final del turno es la red.

**Alcance.**

- **`.claude/settings.json`** entra al repositorio solo con los dos hooks, en forma de lista de argumentos y con `${CLAUDE_PROJECT_DIR}`:
  - tras `Edit|Write`: `tools/agent/after_edit.py`, con un tope de 30 s;
  - al terminar: `tools/agent/before_stop.py`, con un tope de 120 s.
- **`after_edit.py`** lee el archivo tocado (`tool_input.file_path`) y su árbol (`git rev-parse --show-toplevel` desde su carpeta). Según el archivo:
  - un `.py` de `backend/` o de `tools/`: `ruff check` y `ruff format --check` de ese archivo, con la configuración de su árbol;
  - un `.js` o un `.mjs` de los que revisa el CI: ESLint con su configuración, desde la raíz del árbol;
  - cualquier otro: sale con 0, en silencio.

  Después:
  - Si el chequeo falla, sale con 2, con el error (archivo, línea y regla) y cómo se arregla.
  - Si no puede comprobar, no bloquea: se lo dice al agente por `additionalContext`, con cómo arreglarlo.
  - Anota el árbol en el estado de la sesión, para el hook del final.
- **`before_stop.py`** toma el árbol de la sesión y los que anotó el otro hook. En cada uno con cambios sin commit, corre `checks.py --fast`. Si algo falla, sale con 2 y da el resumen como motivo.
  - Si `stop_hook_active` llega con el mismo fallo que la vez anterior, deja terminar y se lo dice a la persona (`systemMessage`), para no dar vueltas.
  - Si no puede comprobar, deja terminar y lo dice.
- **CLAUDE.md** dice en una línea qué hacen los hooks y cómo se apagan en la configuración personal (`"disableAllHooks": true`).

**Decisiones técnicas propuestas, para el veto del dueño.**

- **Los hooks avisan, pero no reescriben archivos.** Un archivo que cambia solo tras una edición obliga a releerlo antes de la siguiente, y ese cambio no lo decidió nadie.
- **El del final del turno solo bloquea con cambios pendientes, y solo con chequeos de segundos.** La suite sigue en `checks.py`.
- **ruff corre en la imagen de desarrollo**, con el árbol del archivo montado, porque no está en la máquina; tarda 0,7 s. El contenedor `web` sería más rápido, pero solo ve el árbol principal.
- **El estado de la sesión** (qué árboles tocó) va en `${XDG_RUNTIME_DIR:-/tmp}/resenas-hooks/<session_id>.json`, fuera del repositorio.
- **El `settings.json` del repositorio solo lleva hooks.** Los permisos y las variables siguen en la configuración personal.
- **`MultiEdit` y `NotebookEdit` no entran:** el primero no está en la documentación, y el repositorio no tiene cuadernos.

**Hecho cuando.**

- Las pruebas de los dos guiones (`backend/tests/infra/test_agent_hooks.py`) usan la entrada JSON de la documentación, un repositorio temporal y ruff directo, que está en la imagen. Comprueban:
  - un `.py` con un import sin usar: sale con 2 y da archivo, línea y regla;
  - uno limpio, o un `.md`: sale con 0 y en silencio;
  - en una copia de `git worktree`, se revisa con su configuración (control: una regla apagada solo en esa copia);
  - al terminar, con un cambio que rompe `decision_refs.py`: sale con 2;
  - al terminar, sin cambios: sale con 0 en menos de un segundo;
  - el mismo fallo dos veces, con `stop_hook_active`: deja terminar y avisa;
  - sin Docker: no bloquea y lo dice.
- Se probó en una sesión real de Claude Code. El PR copia el turno en que el hook devolvió un error y el agente lo corrigió.

**Al cerrarlo (2026-12-22, #402).**

- `.claude/settings.json` entra al repositorio solo con los dos hooks; los permisos y las variables siguen en la configuración personal, y `CLAUDE.md` dice cómo se apagan.
- Una decisión de la ficha cambió: ruff corre en la máquina y no en la imagen de desarrollo, porque revisar un archivo tarda 0,18 s frente a 0,72 s en un contenedor, en cada edición, y así el hook no depende de Docker. Si falta el ruff del lockfile, se instala una vez, verificado con sus sumas.
- `checks.py` anota en su candado cuándo corre el navegador, y mientras tanto `--fast` no crea contenedores.
- Siete mutaciones de los guiones, cada una vista por su prueba.
- En una sesión real de Claude Code, el hook devolvió el error de ruff con archivo, línea, regla y cómo se arregla, y el agente lo corrigió; el PR copia el turno.
- `python3 tools/ci/checks.py`, en verde en 16 min 12 s; pip-audit, repetido solo tras un corte de la red.

#### B140 · El CI dice en qué archivo y línea falló, y un guion lo trae

**Hallazgos:** fuera de la auditoría: la consulta del dueño sobre el manejo de errores, el 2026-12-22 · **Depende de:** B135 · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** Comprobado sobre `main` (`39f5c56`) y en su CI (run 51064352861):

- Solo ruff (`--output-format=github`) y la guarda de pip-audit (`ci.yml:86`) dejan una anotación, que GitHub enseña junto al archivo y la línea. No la dejan:
  - pytest, bandit, `decision_refs.py` y ESLint. El registro de `actions/setup-node@v7` no da de alta nada que lea la salida de ESLint (no hay `add-matcher`);
  - la prueba de humo y la de contraste;
  - las 53 órdenes `echo "FALLO: …"` de `build-prod`, `security`, `prod-runtime` y `backup-restore`.
- Para saber por qué falló un job hay que leer su registro. El de `navegador` tiene 753 líneas.
- El agente espera el CI con un guion de sus notas de memoria, con el nombre del repositorio escrito a mano.
- `gh pr checks --watch`, justo después de un push, puede leer los checks del commit anterior.

**Alcance.**

- **Una anotación por fallo**, con su archivo y su línea cuando los hay:
  - **pytest:** un hook en `backend/conftest.py` (`pytest_terminal_summary`), activo solo con `GITHUB_ACTIONS=true`, deja una por prueba fallida. Lleva el archivo desde la raíz, la línea donde falló, el nombre de la prueba como título y la primera línea del error.
  - **bandit:** `tools/ci/bandit.py` usa el formato propio de bandit (`--msg-template`) para dejar `::error file=…,line=…`.
  - **`decision_refs.py`:** una por cada identificador nuevo.
  - **ESLint:** un formateador propio, `tools/ux/eslint-github.js`, que el CI usa en sus dos pasadas.
  - **La prueba de humo y la de contraste:** una por cada comprobación en rojo, con su ancho y su nombre.
  - **Las 53 órdenes `FALLO`** pasan a `::error title=<paso>::<qué falló>. <cómo se mira o se arregla>`, con la regla de B135. Una prueba vigila que no vuelva un `echo "FALLO`.
- **`tools/ci/watch.py <PR o SHA>`** espera el run del workflow «CI» de ese commit exacto y lo sigue.
  - Si falla, trae de cada job en rojo sus anotaciones, por la API de check-runs, y las últimas 40 líneas del paso que falló.
  - Sale con 0, 1 o 2, como `checks.py`.
- **CLAUDE.md**, en «Flujo», pide después del push `python3 tools/ci/watch.py <sha>`.

**Decisiones técnicas propuestas, para el veto del dueño.**

- Las anotaciones solo salen en el CI. En local, la salida no cambia.
- Para pytest, un hook propio en `conftest.py`, y no el paquete `pytest-github-actions-annotate-failures`. Es una dependencia menos, y funciona con `pytest-xdist` porque corre en el proceso que reúne los resultados.
- El formateador de ESLint es propio, porque ESLint 10 ya no trae los formatos de una línea por error, y setup-node no da de alta el suyo.
- `watch.py` saca el repositorio de `git remote get-url origin`, y espera por SHA y no por PR, para no leer el commit anterior.
- Las anotaciones no llevan secretos ni datos de nadie: dicen lo mismo que el registro del job, que ya es público.

**Hecho cuando.**

- En el PR, un commit temporal rompe a la vez cinco cosas: una prueba, una regla de bandit, la guarda de identificadores, ESLint y un paso de `prod-runtime`.
  - Cada fallo deja su anotación con archivo y línea, y el PR enseña la lista.
  - Después se revierte, y el CI queda en verde.
- `watch.py`, sobre ese commit, trae las cinco anotaciones sin abrir el registro.
- Las pruebas de `watch.py`, con respuestas de `gh` guardadas, y la de las órdenes `FALLO`, con su control.

**Al cerrarlo (2026-12-22, #403).**

- Dejan anotación con archivo y línea pytest, bandit, `decision_refs.py`, ESLint, pip-audit, npm audit, la prueba de humo y la de contraste. Los `echo "FALLO` de `ci.yml` pasan a 52 anotaciones con la regla de los mensajes.
- El commit que rompe cinco cosas fue a un PR aparte, #397, cerrado sin fusionar, para que `main` no lleve el commit roto ni su reversión. Las cinco anotaciones llegaron con su archivo y su línea, y `watch.py` las trajo sin abrir el registro. Ese PR destapó tres errores de la rama, arreglados en ella.
- La prueba de humo y la de contraste, con una comprobación rota a propósito a 951 px, escribieron su anotación en un navegador de verdad.
- Tres mutaciones, cada una vista por su prueba.
- `python3 tools/ci/checks.py --browser`, en verde en 18 min 41 s.
- El primer CI del PR falló en tres pruebas de los hooks de Claude Code: su repositorio temporal no copiaba `annotations.py`, que `decision_refs.py` importa desde ahora. `checks.py` no lo vio porque la imagen de desarrollo no traía git, y esas pruebas se saltaban en ella. Ahora la imagen trae git y `checks.py` no da por buena una sin él. Con la imagen nueva, las tres fallan en local sin el arreglo y pasan con él.

#### B141 · La prueba de humo repite una comprobación sola

**Hallazgos:** fuera de la auditoría: la consulta del dueño sobre el manejo de errores, el 2026-12-22 · **Depende de:** B135 · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** Comprobado sobre `main` (`39f5c56`):

- `tools/ux/browser-smoke.js` tiene 44 comprobaciones; con sus anchos, son 78 en el CI de `main`.
- Solo acepta `--base` (`tools/ux/common.js:17`). Para repetir una comprobación que falló hay dos caminos:
  - correrlas todas;
  - armar a mano una copia que filtre, como hace el agente con un guion de sus notas.
- Cada comprobación abre su propia pestaña (`browser-smoke.js:2273-2289`), así que se puede correr sola sin cambiar lo que mide.
- Al fallar, el resumen no dice cómo repetirla.

**Alcance.**

- **`--solo "<texto>"`** corre las comprobaciones cuyo nombre contiene ese texto, sin distinguir mayúsculas, y se puede repetir. Si ninguna lo contiene, sale con 2 y lista las más parecidas.
- **`--lista`** lista los nombres.
- **`--parte k/n`** corre una de n partes, para repartir la prueba en varios procesos a la vez. `checks.py --browser` la usa.
- **Al final**, si algo falló, da la orden que repite solo lo que falló.
- **`tools/ux/README.md`** lo documenta.

**Decisiones técnicas propuestas, para el veto del dueño.**

- Se elige por el nombre, no por el número: los números cambian cuando se suma una comprobación.
- La prueba de contraste no cambia: recorre páginas, no comprobaciones.

**Hecho cuando.**

- Probado a mano, y copiado en el PR:
  - `--lista`;
  - `--solo` con una comprobación y con dos;
  - `--solo` con un texto que no está;
  - `--parte 1/3`, `2/3` y `3/3`, que juntas corren las 78.
- Con una comprobación rota a propósito, el resumen da la orden que la repite, y esa orden la corre sola.
- El job `navegador` sigue en verde sin cambios.

**Al cerrarlo (2026-12-22, #399).**

- `--parte 1/3`, `2/3` y `3/3`, a la vez, corren 26 pasadas cada una, sin repetir ni dejar ninguna de las 78. `checks.py --browser` reparte así la prueba de humo: 2 min 23 s, en vez de unos 4 min 40 s.
- Romper la tirada a propósito, solo a 951 px, destapó un error del recuento en verde: contaba en rojo todas las pasadas de una comprobación que falló a un solo ancho. Se arregló antes del PR.
- `python3 tools/ci/checks.py --browser`, en verde en 16 min 17 s.
- El job `navegador` del CI, en verde con el PR, sin cambios en su paso.

#### B142 · Los pasos del arranque de producción y del respaldo, ensayados en local

**Hallazgos:** fuera de la auditoría: la consulta del dueño sobre el manejo de errores, el 2026-12-22 · **Depende de:** B140 · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** Comprobado sobre `main` (`39f5c56`):

- Dos jobs solo corren en el CI, y un fallo en ellos se conoce minutos después del push:
  - **`prod-runtime`** (`ci.yml:427-658`) tiene 11 pasos. Entre ellos: el compose de producción, Caddy, las cabeceras, lo despublicado, los PDF, las subidas, la IP del cliente y el release que falla.
  - **`backup-restore`** (`ci.yml:659` en adelante) prueba el respaldo y la restauración.
- Para ensayarlos en local hay una receta en las notas del agente, de B93: una copia del árbol, un `.env` hecho de `ci/prod.env`, un proyecto de Compose propio, puertos en 127.0.0.1 y el `run:` de cada paso sacado del YAML.
- Esa receta tiene una trampa peligrosa: `ci/prod.env` trae `COMPOSE_PROJECT_NAME=resenas`, el del sitio de desarrollo. Un `docker compose down -v` descuidado borraría su base.

**Alcance.**

- **`tools/ci/run_step.py <job> ["<paso>" …]`** corre en local los pasos de `prod-runtime` o de `backup-restore`, tal como están en `ci.yml`:
  - arma una copia del árbol fuera del repositorio, con los cambios sin commit;
  - le da un `.env` hecho de `ci/prod.env`, con su propio proyecto de Compose y los puertos solo en 127.0.0.1;
  - corre cada `run:` con `bash -e`, como GitHub, con `docker compose` atado a su proyecto;
  - sin pasos, corre el job entero;
  - al final, dice qué pasó y cómo desarmarlo.
- **`--desarmar`** baja solo su proyecto. Antes comprueba que todo lo que va a borrar es suyo.
- **Se niega a correr** si el proyecto resultante es el de desarrollo.
- **Las anotaciones** de `prod-runtime` y de `backup-restore` (B140) terminan con la orden que repite ese paso en local. `checks.py` la da para lo que no corre.

**Decisiones técnicas propuestas, para el veto del dueño.**

- Los pasos se sacan de `ci.yml` por su sangría, sin PyYAML, que la imagen no trae. Una prueba comprueba que se encuentran todos los pasos de los dos jobs, y que cada bloque es el del YAML.
- Lo propio de GitHub (`$GITHUB_ENV`, `$RUNNER_TEMP`) tiene su equivalente local, en una carpeta de la copia.
- La copia y sus imágenes llevan el nombre del proyecto, para que se sepa de quién son y se borren con él.

**Hecho cuando.**

- `run_step.py prod-runtime` y `run_step.py backup-restore` dan verde en local, y el PR dice cuánto tardaron.
- Sin la cabecera `X-Content-Type-Options` en el Caddyfile de la copia, el paso «Cabeceras defensivas de /media/» falla en local igual que en el CI.
- `--desarmar` no deja contenedores, volúmenes ni imágenes de su proyecto. `docker compose ps` del sitio de desarrollo da lo mismo antes y después.
- Las pruebas de la extracción de los pasos y de la negativa a usar el proyecto de desarrollo, cada una con su control.

**Al cerrarlo (2026-12-22, #405).**

- `tools/ci/run_step.py` corre los pasos de `prod-runtime` y de `backup-restore` tal como están en `ci.yml`, en el proyecto de Compose «resenas-ensayo», con los puertos solo en 127.0.0.1. Cada corrida empieza de cero, y `--desarmar` baja solo lo suyo.
- Los pasos se leen de `ci.yml` por su sangría, sin PyYAML, porque el `python3` de la máquina no la trae. La ficha decía que la imagen de desarrollo tampoco: sí la trae, por bandit, y tres comentarios que decían lo contrario quedan corregidos. Una prueba compara, en la imagen, lo que lee el guion con lo que lee PyYAML.
- Cuatro decisiones que no estaban en la ficha: los nombres que `backup-restore` crea fuera de Compose pasan a `env:` del job, para que en local lleven el prefijo del proyecto; cada corrida empieza de cero; con pasos nombrados corren antes los que preparan el job, y el entorno de los pasos se hereda por lista blanca.
- En local, `prod-runtime` quedó en verde en 2 min 25 s y `backup-restore` en 1 min 4 s. Con el Caddyfile del PR de prueba #397, «Cabeceras defensivas de /media/» falló en local con el mensaje de su anotación del CI.
- `--desarmar` bajó 8 contenedores, 7 volúmenes, 1 red y 3 imágenes, y el sitio de desarrollo quedó igual.
- `python3 tools/ci/checks.py`, en verde en 14 min 38 s.

#### B143 · Cada prueba nueva dice qué vigila

**Hallazgos:** fuera de la auditoría: la consulta del dueño sobre el manejo de errores, el 2026-12-22 · **Depende de:** B135 · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** Comprobado sobre `main` (`39f5c56`), contando con `ast` las funciones de prueba de `backend/tests/`:

- 741 de las 1443 pruebas no tienen docstring. Por carpeta, las que no lo tienen, sobre el total:

  | Carpeta | Sin docstring |
  | --- | --- |
  | `content` | 162 de 221 |
  | `site` | 157 de 343 |
  | `config` | 140 de 299 |
  | `media` | 68 de 111 |
  | `static` | 39 de 160 |
  | `devtools` | 31 de 54 |
  | `community` | 27 de 49 |
  | `infra` | 27 de 45 |
  | `people` | 26 de 35 |
  | `submissions` | 24 de 47 |
  | `showcase` | 17 de 36 |
  | `reviews` | 14 de 18 |
  | `agenda` | 9 de 25 |

- 679 de los 4037 `assert` llevan mensaje.
- La regla 10 pide no copiar el valor nuevo de una prueba en rojo «sin preguntarse qué vigilaba». Sin docstring, la respuesta no está en el código.

**Alcance.**

- **`tools/ci/docstrings.py`** cuenta, por archivo, las pruebas sin docstring, y las compara con `tools/ci/docstrings_baseline.json`, como hace `decision_refs.py`:
  - falla si un archivo tiene más que su línea base, o si un archivo nuevo tiene alguna. Da el archivo y la línea de cada una, y qué escribir;
  - `--update` baja la línea base, y nunca la sube.
- Corre en pre-commit, y por él en el job `hygiene` y en `checks.py`.
- La regla 10 de CLAUDE.md y de CONTRIBUTING.md suma: «Cada prueba dice en su docstring qué vigila y por qué importa».

**Decisiones técnicas propuestas, para el veto del dueño.**

- Cuenta como prueba lo que recoge pytest: las funciones `test…` del módulo y los métodos `test…` de las clases `Test…`. Una prueba con varios casos cuenta una vez.
- La línea base es por archivo, para que tocar un archivo no esconda una prueba nueva en otro.
- No se exige mensaje en cada `assert`, porque pytest ya enseña los valores comparados. Se recomienda donde no puede enseñarlos: un bucle, un `any`, un booleano.
- Las demás pruebas ganan su docstring cuando se tocan. Reescribirlas todas de una vez cuesta mucho, y muchas se explican con su nombre.

**Hecho cuando.**

- `docstrings.py` da verde sobre `main`, con su línea base.
- Sus pruebas (`backend/tests/infra/test_docstrings.py`), sobre un árbol temporal, comprueban tres cosas:
  - una prueba nueva sin docstring lo pone en rojo, con archivo, línea y qué escribir;
  - con docstring, queda en verde;
  - `--update` no sube la línea base.

**Al cerrarlo (2026-12-22, #404).**

- `docstrings.py` cuenta, archivo por archivo, las pruebas sin docstring y las compara con `tools/ci/docstrings_baseline.json`: 744 de 1506, en 175 archivos. Falla si un archivo suma alguna, si la línea base sobra o si falta, y `--update` solo la baja.
- En el CI, cada prueba sin docstring de un archivo que pasó su línea base deja su anotación en su línea, como las de `decision_refs.py`. Corre en pre-commit, y por él en el job `hygiene`, y en `checks.py`, también con `--fast`.
- Ocho pruebas sobre un árbol temporal, y siete mutaciones de la guarda, cada una vista por su prueba.
- `python3 tools/ci/checks.py`, en verde en 17 min 0 s.

#### B144 · Las pruebas de las garantías dicen qué protegen

**Hallazgos:** fuera de la auditoría: la consulta del dueño sobre el manejo de errores, el 2026-12-22 · **Depende de:** B143 · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** Comprobado sobre `main` (`39f5c56`). La regla 5 pide escribir una garantía de seguridad o de privacidad como prueba, y no como comentario. Esa prueba es el único lugar donde la garantía queda escrita. En los 42 archivos que las guardan, 209 de las 367 pruebas no tienen docstring.

Por archivo, las que no lo tienen, sobre el total:

- **Seguridad** (22 archivos, 115 de 189):
  - `config/`: `test_antiabuse` 3/14 · `test_envguard` 15/26 · `test_security_csp` 4/12 · `test_remote_fetch` 16/22 · `test_http_methods` 1/2 · `test_media_aislado` 1/3 · `test_error_visibility` 4/4
  - `media/`: `test_security_uploads` 4/5 · `test_upload_limits` 6/9 · `test_protected_deletion` 5/6
  - `people/`: `test_roles` 10/10 · `test_admin_hardening` 4/9
  - `content/`: `test_permissions` 6/6 · `test_django_permissions` 2/2 · `test_admin_acciones_por_rol` 1/4 · `test_legal_pages_protected` 13/13 · `test_sanitize_hardening` 6/11 · `test_authored_html` 3/3
  - `site/`: `test_search_hardening` 2/13
  - `infra/`: `test_image_pinning` 2/5 · `test_vendored_assets` 5/8 · `test_banned_imports` 2/2
- **Lo no publicado no se ve** (6 archivos, 28 de 51):
  - `config/`: `test_published_querysets` 5/12 · `test_team_preview` 4/9
  - `media/`: `test_unpublished_files` 6/7
  - `content/`: `test_poem_recording_visibility` 1/4
  - `site/`: `test_visibility_matrix` 10/16 · `test_feed_isolation` 2/3
- **Privacidad** (14 archivos, 66 de 127):
  - `config/`: `test_sentry_redaction` 3/11 · `test_log_redaccion_extra` 4/6 · `test_logging_pipeline` 5/14 · `test_smtp_rejection_log` 2/2
  - `infra/`: `test_caddy_redaction` 2/2
  - `media/`: `test_embed_consent` 5/13
  - `community/`: `test_newsletter` 3/12 · `test_newsletter_consent` 5/10 · `test_panel_consent` 6/8 · `test_subscriber_lifecycle` 4/4
  - `submissions/`: `test_retention` 7/10 · `test_purge_clock` 1/3 · `test_submission_file` 2/4
  - `devtools/`: `test_datos_de_desarrollo` 17/28

**Alcance.**

- Cada una de las 209 pruebas suma un docstring de una o dos frases: qué protege, de quién, y qué pasaría si se rompiera.
- `docstrings.py` (B143) exige cero en esos 42 archivos, que lista aparte de la línea base.
- Un archivo nuevo de garantías se suma a esa lista, y la plantilla del PR lo pregunta.

**Decisiones técnicas propuestas, para el veto del dueño.**

- El docstring dice el porqué, y no repite el nombre de la prueba.
- Solo cambian los docstrings. Si al leer una prueba se ve que no vigila lo que dice su nombre, va a los hallazgos del PR, y no se arregla aquí.
- El PR va en tres commits, uno por grupo, para revisarlo por partes.

**Hecho cuando.**

- `docstrings.py` da cero en los 42 archivos, y una prueba de garantía sin docstring lo pone en rojo (control).
- El árbol sintáctico de cada archivo, sin los docstrings, es idéntico antes y después. Lo comprueba un guion, y el PR copia su salida.
- La suite sigue en verde.

**Al cerrarlo (2026-12-22, #406).**

- 209 docstrings en los 42 archivos de garantías, en tres commits, uno por grupo: seguridad (115, en 22 archivos), lo no publicado (28, en 6) y privacidad (66, en 14). Sin los docstrings, cada archivo es idéntico al de `main`, y lo comprobó un guion que compara los árboles sintácticos.
- `tools/ci/docstrings_guarantees.txt` lista los 42 archivos, y `docstrings.py` exige cero pruebas sin docstring en ellos, sin línea base. La línea base baja de 744 a 535 pruebas, y de 175 a 133 archivos.
- Una decisión que no estaba en la ficha: la lista es un archivo de texto con un comentario por grupo, como las excepciones de pip-audit y de npm, y no va en la línea base, porque esta solo puede bajar. Sacar un archivo de la lista afloja la guarda, así que su cabecera y el mensaje piden decir por qué y preguntar al dueño.
- Cuatro hallazgos entraron a la tanda como B149 a B152, y otros cinco se descartaron con su motivo, en el PR.
- Cinco mutaciones de la guarda, cada una vista por su prueba.
- `python3 tools/ci/checks.py`, en verde en 14 min 38 s.

#### B145 · Códigos estables para los avisos y errores de operación

**Hallazgos:** fuera de la auditoría: la consulta del dueño sobre el manejo de errores, el 2026-12-22 · **Depende de:** B135 · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** Comprobado sobre `main` (`39f5c56`):

- Hay 23 llamadas de aviso o de error en `backend/apps/` y en `backend/config/`: 22 `logger.warning`, `error` o `exception`, y el aviso de `config.envguard` en `settings.py:429`.
  - Todas son texto libre.
  - Una búsqueda en Sentry o en el registro por su texto deja de encontrarlas en cuanto cambia una palabra.
  - Nada ata cada una a qué hacer.
- Los únicos códigos son los de los chequeos de Django: `content.E001` y `content.E002`.
- El formato JSON del registro ya saca los campos extra (`config/logformat.py:66`). sentry-sdk 3.1.0 los pone en `extra`, no en las etiquetas, que son por donde se filtra.
- `/readyz/` dice en su JSON qué comprobación falla: `database`, `broker`, `cache`, `heartbeat`, `scheduled`, `migrations` o `disk`. Su aviso en el registro (`config/health.py:155`), en cambio, es solo «readyz: <motivo>».

**Alcance.**

- **`config/events.py`** es el registro de los códigos: cada uno con su nivel y una línea que dice qué pasó.
- **Cada una de las 23 llamadas** pasa `extra={"event": …}` con su código. Los propuestos, con las rutas desde `backend/`:

  | Dónde | Nivel | Código |
  | --- | --- | --- |
  | `apps/content/services.py:67` | warning | `content.image_not_copied` |
  | `apps/content/services.py:70` | exception | `content.image_copy_failed` |
  | `apps/community/views.py:107` | exception | `community.confirmation_not_queued` |
  | `apps/media/filecleanup.py:38` | exception | `media.file_not_deleted` |
  | `apps/media/services.py:102` | warning | `media.image_unreadable` |
  | `apps/media/services.py:157` | warning | `media.derivative_not_encoded` |
  | `apps/media/models.py:234` | exception | `media.upload_not_cleaned` |
  | `apps/media/models.py:243` | warning | `media.image_not_cleaned` |
  | `apps/media/management/commands/generate_image_derivatives.py:35` | exception | `media.derivatives_failed` |
  | `apps/site/views.py:263` | exception | `site.search_failed` |
  | `apps/submissions/views.py:79` | warning | `submissions.attachment_missing` |
  | `apps/submissions/management/commands/purge_stale_data.py:89` | exception | `submissions.purge_failed` |
  | `config/cache.py:60` y `:62` | error y warning | `cache.unavailable` |
  | `config/ratelimit.py:63` | error | `ratelimit.cache_unavailable` |
  | `config/clientip.py:38` | warning | `clientip.bad_forwarded_for` |
  | `config/context_processors.py:40` | warning | `static.version_missing` |
  | `config/uncommitted_files.py:85` | exception | `files.rollback_cleanup_failed` |
  | `config/uncommitted_files.py:90` | warning | `files.rollback_cleaned` |
  | `config/health.py:49` | warning | `health.heartbeat_not_saved` |
  | `config/health.py:151` | exception | `readyz.check_crashed` |
  | `config/health.py:155` | warning | `readyz.<comprobación>`, uno por cada una de las siete |
  | `config/settings.py:429` | warning | `envguard.weakened` |

- **El registro** enseña el código: el de desarrollo, entre corchetes; el JSON, como campo `event`.
- **En Sentry**, `sentry_before_send` copia el código a la etiqueta `event`.
- **Una prueba** recorre con `ast` `backend/apps/` y `backend/config/`, y rechaza una llamada de aviso o de error sin un código del registro. Su mensaje da el archivo, la línea y qué añadir.

**Decisiones técnicas propuestas, para el veto del dueño.**

- El código va en `extra={"event": …}`, no en el texto. Así el texto puede cambiar sin romper las búsquedas ni el catálogo.
- Los códigos van en inglés (regla 4), con la forma `<área>.<qué pasó>`, y nunca llevan datos de nadie (regla 7).
- Solo llevan código los avisos y los errores. `info` y `debug` siguen libres.
- Los registros de Django y de Celery no llevan código: no son del proyecto, y Sentry ya los agrupa.
- El registro de los códigos va en `config/`, porque es transversal (regla 1).

**Hecho cuando.**

- Las 23 llamadas llevan su código, y la prueba de `ast` da verde. Da rojo, con su mensaje, ante una llamada sin código y ante un código que no está en el registro (controles).
- En la prueba del registro JSON, el código sale como campo; en la del registro de desarrollo, entre corchetes.
- En la prueba de la redacción de Sentry, con su transporte de pruebas, el código llega como etiqueta, y el evento sigue sin datos de nadie.

**Al cerrarlo (2026-12-22, #401).**

- `config/events.py` registra 28 códigos: 21 de llamadas fijas y 7 de `/readyz/`, uno por comprobación. El código armado al correr de `/readyz/` es el único que admite la prueba, por la lista `DYNAMIC`, y tiene su propia prueba.
- Solo los códigos del registro llegan a Sentry como etiqueta, y la prueba exige también que el registro no guarde códigos que nadie usa.
- Cinco mutaciones, cada una vista por su prueba: una llamada sin código, el registro de desarrollo sin corchetes, Sentry sin la etiqueta, `/readyz/` sin código y la etiqueta con un código sin registrar.
- `python3 tools/ci/checks.py`, en verde en 11 min 19 s.

#### B146 · El catálogo de los errores de operación

**Hallazgos:** fuera de la auditoría: la consulta del dueño sobre el manejo de errores, el 2026-12-22 · **Depende de:** B145 · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** Comprobado sobre `main` (`39f5c56`):

- `docs/despliegue.md` describe los tres avisos del sitio (líneas 96 a 112): «El JSON de la respuesta dice qué comprobación falla, y el log de `web`, por qué».
- Nada dice, para cada aviso o error esperado, qué significa y qué hacer. Quien lo recibe, persona o agente, tiene que leer el código.

**Alcance.**

- **`docs/errores.md`** lleva una entrada por cada código de B145, con el código como título. Cada entrada dice:
  - qué significa;
  - la causa probable;
  - qué hacer, con las órdenes;
  - si es urgente.

  Las siete comprobaciones de `/readyz/` tienen la suya.
- **Una prueba** exige una entrada por cada código del registro, y un código por cada entrada (regla 3). Su mensaje dice qué añadir y dónde.
- **`docs/despliegue.md`** lleva al catálogo desde sus avisos, y CONTRIBUTING.md lo suma a «Documentación relacionada».

**Decisiones técnicas propuestas, para el veto del dueño.**

- El catálogo es para quien opera el sitio: va en castellano llano, con las órdenes listas para copiar.
- Tres grados de urgencia: «ahora», si el sitio o los datos corren riesgo; «en el día», y «cuando se pueda».
- El catálogo se escribe a mano. Un texto generado desde el código no diría la causa probable ni qué hacer.

**Hecho cuando.**

- La prueba da verde. Da rojo, con su mensaje, ante un código sin entrada y ante una entrada sin código (controles).
- Cada entrada dice las cuatro cosas, y sus órdenes se probaron en el sitio de desarrollo.

**Al cerrarlo (2026-12-22, #408).**

- `docs/errores.md`: una entrada por cada código de `config/events.py` (28), con qué significa, su causa probable, qué hacer (las órdenes que cambian algo, marcadas) y su urgencia con su porqué; `test_error_catalog.py` lo exige. «Avisos» de `docs/despliegue.md` lleva a él y nombra la caché.
- Las órdenes, probadas en el ensayo de producción (`run_step.py prod-runtime`): las que leen, tal cual; las que cambian algo, provocando su caso. El ensayo corrigió tres cosas del catálogo (`ps -a`, la base caída que arrastra `scheduled` y `migrations`, y el `mkdir -p` antes de devolver un adjunto).
- Decidido para el veto del dueño: cada entrada describe el sitio de hoy y el ticket que lo cambie la pone al día; las órdenes se probaron en el ensayo y no en el sitio de desarrollo.
- Lo que se vio, al backlog: B153 a B157, y B158, que vio el dueño. `python3 tools/ci/checks.py`, en verde en 11 min 36 s.

#### B147 · Los avisos de seguridad de npm detienen el CI, como los de pip

**Hallazgos:** fuera de la auditoría: visto al explorar esta tanda, en el CI de `main`, el 2026-12-22 · **Depende de:** B136 · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** Comprobado sobre `main` (`39f5c56`) y en su CI (run 51064352861):

- En el job `navegador`, `npm ci --prefix tools/ux` escribe «1 critical severity vulnerability», y el job sigue en verde. Nadie lo lee.
- Es `cross-spawn` 7.0.6, la versión que fija `tools/ux/package-lock.json`, que llega con ESLint 10.17.0. Tiene tres avisos: GHSA-ghv9-86vm-4v8m, GHSA-m6qr-m48x-3xhh y GHSA-w3gc-668g-rf8f.
  - Los tres son de Windows.
  - Hay una versión que los corrige.
- `tools/ux` solo corre en desarrollo y en el CI, en Linux, y no se despliega, así que el riesgo real es bajo. Pero el aviso pasa en silencio, y el próximo puede no ser de Windows.
- Para Python, pip-audit detiene el CI; para npm no hay nada.
- Dependabot pone al día `tools/ux` (`.github/dependabot.yml:90`), pero no subió `cross-spawn`, que no es una dependencia directa.

**Alcance.**

- `cross-spawn` sube a la versión corregida, en `tools/ux/package-lock.json`.
- `tools/ci/npm_audit.py` corre `npm audit` sobre `tools/ux` y falla ante un aviso alto o crítico. Admite excepciones como las de pip-audit (B136): el aviso, el paquete con su versión exacta y el motivo.
- El job `navegador` lo corre después de `npm ci`, y `checks.py` lo suma como parte.

**Decisiones técnicas propuestas, para el veto del dueño.**

- Falla con los avisos altos y críticos. Los moderados y los bajos quedan como anotación de aviso, sin detener el CI, porque `tools/ux` no se despliega.
- Las excepciones tienen el mismo formato y caducan igual que las de pip-audit.

**Hecho cuando.**

- `npm audit` sobre `tools/ux` no da avisos altos ni críticos, y el CI del PR está en verde.
- Las pruebas del guion comprueban tres casos:
  - un aviso crítico sin excepción lo pone en rojo, con el aviso y cómo se arregla;
  - con su excepción y la versión exacta, queda en verde;
  - con otra versión, queda en rojo y pide quitar la excepción.

**Al cerrarlo (2026-12-22, #398).**

- `npm audit --package-lock-only` sobre el lockfile de antes daba los tres avisos de `cross-spawn` 7.0.6; con la 7.1.2, ninguno. Hoy no hay excepciones.
- `python3 tools/ci/checks.py`, sin opciones, con la parte «npm-audit», en verde en 11 min 49 s.
- `npm_audit.py` lleva por ahora su propio escape de las anotaciones; B140 lo pasa a `tools/ci/annotations.py`.

#### B148 · sqlparse pasa a la 0.6.1, que corrige un aviso de seguridad

**Hallazgos:** fuera de la auditoría: visto en el CI de `main` al fusionar B141 (#399), el 2026-12-22 · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** Comprobado sobre `main` (`2ba58a6`) y en su CI (run 51139870929):

- pip-audit marca el aviso CVE-2026-112307 contra sqlparse 0.6.0, la versión que fijan los dos lockfiles. Alcanza a toda versión hasta la 0.6.0; la 0.6.1, publicada el 2026-11-01, lo corrige.
- El aviso: `sqlparse.format(…, output_format="php")` pone el SQL que recibe en una cadena de PHP entre comillas dobles sin escapar el signo `$`, así que quien escribe ese SQL puede colar código PHP, que corre al ejecutar el fragmento.
- sqlparse llega con Django, que lo usa para partir y formatear SQL. Ni Django ni el sitio piden la salida en PHP, y el código del sitio no importa sqlparse: el riesgo real es nulo. Pero pip-audit marca por versión.
- El job `test` falla en `main` y en todo PR. Como pip-audit va antes que pytest, el CI tampoco corre la suite.
- `checks.py` corre pip-audit, así que lo habría visto. El CI del PR #399 pasó pip-audit con la misma versión: el aviso llegó a la base que consulta pip-audit entre esa corrida y la de `main`.
- El mensaje de pip-audit pide subir la versión en `backend/requirements.in` o en `backend/requirements-dev.in`, y la sección «Dependencias» de CONTRIBUTING.md solo explica eso. sqlparse no está en ninguno de los dos: añadirlo lo haría pasar por una dependencia directa.

**Alcance.**

- sqlparse sube a la 0.6.1 en `backend/requirements.txt` y en `backend/requirements-dev.txt`, recompilados con `-P sqlparse==0.6.1`, que no mueve ninguna otra línea.
- El mensaje de `tools/ci/pip_audit.py` y la sección «Dependencias» de CONTRIBUTING.md dicen también cómo se sube una dependencia que llega con otra.
- Tras fusionar, la imagen de desarrollo se reconstruye (`docker compose build web`). `checks.py` compara la imagen con el lockfile, y no corre si no coinciden.

**Decisiones técnicas propuestas, para el veto del dueño.**

- Se sube la versión, sin excepción: hay versión corregida, y una excepción aflojaría una guarda de seguridad sin motivo.
- Sin piso en `requirements.in` (`sqlparse>=0.6.1`): recompilar conserva lo fijado y solo sube, y un piso haría pasar a sqlparse por una dependencia directa.

**Hecho cuando.**

- pip-audit da verde con los lockfiles nuevos y rojo con los de `main` (control).
- El CI del PR está en verde, con la suite completa.

**Al cerrarlo (2026-12-22, #400).**

- pip-audit, como lo corre `checks.py`: sobre `main`, rojo con sqlparse 0.6.0; con los lockfiles nuevos, verde, con solo la excepción de Pillow.
- `python3 tools/ci/checks.py`, en verde en 10 min 55 s.
- La imagen de desarrollo (`resenas-app:dev`) se reconstruyó con el lockfile nuevo antes de esa corrida, porque `checks.py` no corre si no coinciden. Los contenedores del sitio de desarrollo siguen con la anterior hasta que se recreen.

#### B149 · La guarda de las imágenes fijadas deja pasar una imagen sin digest

**Hallazgos:** fuera de la auditoría: visto en B144, al leer las pruebas de las garantías, el 2026-12-22 · **Depende de:** B144 · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** Comprobado sobre `main` (`a78b01d`), pasando Dockerfiles de ensayo por la lógica de la prueba:

- `tests/infra/test_image_pinning.py::test_las_imagenes_base_van_por_digest` salta todo `FROM` cuya imagen no lleve `:` ni `/`, porque la toma por una etapa interna (`FROM base AS dev`). Así pasan sin digest:
  - `FROM alpine`, sin etiqueta: la `latest` del día;
  - `from python:3.12-slim`: Docker acepta las instrucciones en minúsculas, y la expresión solo busca `FROM`;
  - `FROM --platform=$BUILDPLATFORM python:3.12-slim`: toma la opción por la imagen;
  - `FROM ${BASE}`, con la imagen en un `ARG`.
- Nada exige haber revisado alguna imagen. Si la expresión dejara de encontrar los `FROM`, la prueba pasaría sin mirar nada. En los compose pasa lo mismo: `docker-compose.override.yml` solo nombra la imagen propia, y su caso pasa sin revisar ninguna.
- Hoy los dos Dockerfile y los tres compose están bien fijados: el hueco es de la guarda, no de las imágenes.

**Alcance.**

- La prueba lee los `FROM` sin distinguir mayúsculas y salta las opciones (`--platform=…`). Solo toma por etapa interna un nombre declarado antes con `AS`.
- Una imagen que sale de un `ARG` se comprueba con su valor por omisión; sin valor, se rechaza.
- Cada Dockerfile tiene al menos una imagen de registro revisada, y los compose, entre todos, al menos una (control).
- La lógica se prueba con Dockerfiles de ensayo. Los cuatro casos de arriba fallan, con el archivo y la imagen; una etapa interna y una imagen con digest pasan.
- El mensaje dice cómo sacar el digest de una imagen (`docker buildx imagetools inspect <imagen>`), y que Dependabot propone después cada digest nuevo.

**Decisiones técnicas propuestas, para el veto del dueño.**

- La lectura de los `FROM` queda en la prueba, sin dependencia nueva: un analizador completo de Dockerfile es más de lo que hacen falta estos casos.

**Hecho cuando.**

- Los cuatro casos de ensayo ponen la prueba en rojo, con un mensaje que nombra el archivo, la imagen y cómo sacar su digest. Los Dockerfile y los compose del repositorio pasan.
- Con la expresión de los `FROM` rota a propósito, la prueba falla por el control de «al menos una imagen».

**Al cerrarlo (2026-12-22, #407).**

- `test_image_pinning.py` lee los `FROM` como Docker: sin distinguir mayúsculas, salta las opciones y resuelve las variables con los `ARG` de antes del primer `FROM`. Solo toma por etapa interna un nombre declarado antes con `AS`. Una variable sin valor no pasa.
- Tres decisiones que no estaban en la ficha: los Dockerfile y los compose se encuentran recorriendo el repositorio, en vez de una lista a mano; en los compose, una imagen que sale de una variable se revisa con su valor; fuera del repositorio, las pruebas de los archivos se saltan con su motivo, y las de la lectura corren igual.
- Cinco Dockerfiles de ensayo, uno por camino, ponen la prueba en rojo con el archivo, la línea, la imagen y cómo fijarla. Ocho mutaciones de la lectura, cada una vista por su prueba.
- `python3 tools/ci/checks.py`, en verde en 11 min 17 s.

#### B150 · Las pruebas de privacidad que pasarían con la garantía rota

**Hallazgos:** fuera de la auditoría: visto en B144, al leer las pruebas de las garantías, el 2026-12-22 · **Depende de:** B144 · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** Comprobado sobre `main` (`a78b01d`). Siete pruebas de privacidad o de seguridad seguirían en verde con la garantía rota:

- **El token en el log.** `tests/config/test_log_redaccion_extra.py::test_ambas_rutas_del_boletin` comprueba que la petición formateada lleve `<redactado>`, pero no que el token (`abc123`) falte. La pasaría una redacción que tapara solo una parte del token, o una de dos apariciones.
- **A quién llega la visita.** `tests/media/test_embed_consent.py::test_el_reproductor_ofrece_el_boton_y_avisa_del_tercero` y `::test_reconoce_vimeo_como_proveedor` buscan «YouTube» y «Vimeo» en toda la placa, y el enlace de `<noscript>` («Ver en YouTube ↗») ya los trae. Si el aviso «Al reproducir se conecta con…» dejara de nombrar al proveedor, quien pulsa no sabría a quién llega su visita, y las dos seguirían en verde.
- **La purga en seco.** `tests/submissions/test_retention.py::test_purge_dry_run_deletes_nothing` comprueba que el suscriptor siga en la base tras la corrida en seco, pero no que la corrida lo habría borrado. La pasaría una purga que no seleccionara nada.
- **Quién está en la lista.** En `tests/community/test_subscriber_lifecycle.py::test_the_confirmation_is_not_resent_within_ten_minutes`, un comentario dice «la misma respuesta», pero la prueba solo compara el código 302. Si quien ya está pendiente recibiera otra redirección, cualquiera podría saber qué direcciones están en la lista.
- **El audio despublicado tras Caddy.** `tests/media/test_unpublished_files.py::test_behind_caddy_django_only_names_the_file` solo comprueba el 404 una vez despublicado el registro. Caddy sirve el archivo de toda respuesta con `X-Accel-Redirect`, sea cual sea su código (`infra/caddy/Caddyfile:122`), así que lo que protege es que esa cabecera falte.
  - Hoy la vista lanza el 404 antes de ponerla, y el job `prod-runtime` lo prueba de punta a punta tras Caddy.
  - En local, nada lo vigila.
- **Los PDF.** `tests/media/test_security_uploads.py::test_publication_pdf_solo_admite_pdf` y `::test_dossier_pdf_solo_admite_pdf` comprueban que un HTML no pase, pero no tienen control. También las pasaría un validador que rechazara todo archivo. La del audio tiene el suyo (`test_recording_acepta_audio_legitimo`).
- **La miniatura del proveedor.** `tests/media/test_embed_consent.py::test_sin_poster_la_placa_lleva_su_caratula` no comprueba que la placa sin póster no pida la miniatura del proveedor. La placa con póster sí lo comprueba (`test_con_poster_la_placa_lo_ensena_y_es_propio`). Es el hueco menor de los siete: la CSP (`img-src 'self' data:`) bloquearía la miniatura igual.

**Alcance.** Cada prueba suma, en ella misma, la aserción o el control que le falta:

- el token falta de la salida, en las dos rutas;
- el nombre del proveedor está en el aviso, fuera de `<noscript>`;
- la corrida en seco cuenta al suscriptor en su salida, y la corrida real, después, lo borra;
- las dos respuestas del alta repetida llevan a la misma dirección, con el mismo aviso;
- despublicado el registro, la respuesta no trae `X-Accel-Redirect`;
- un PDF de verdad pasa los dos formularios;
- sin póster, la placa no pide imágenes a `ytimg` ni a la de Vimeo.

**Decisiones técnicas propuestas, para el veto del dueño.**

- Cada aserción va en la prueba que vigila la garantía, y no en una nueva: el docstring que escribió B144 ya dice qué protege.
- El Caddyfile no pasa a exigir un 200 además de la cabecera. La aserción local y el paso de `prod-runtime` vigilan la misma garantía, y un cambio en Caddy pediría su propio ensayo.

**Hecho cuando.**

- Cada aserción nueva pasa con el código de hoy y falla con su garantía rota a propósito, una mutación por prueba:
  - la redacción deja el token;
  - el aviso no nombra al proveedor;
  - la purga no selecciona nada;
  - la redirección cambia para quien ya está pendiente;
  - el 404 lleva la cabecera;
  - el validador rechaza todo archivo;
  - la placa pide la miniatura.

**Al cerrarlo (2026-12-22, #409).**

- Las siete pruebas suman la aserción o el control que les faltaba, sin cambiar el código de la app: el token del boletín, que no queda en la línea del log; el proveedor, nombrado en el aviso y no solo en el enlace de `<noscript>`; la purga en seco, que cuenta lo que borraría; el alta repetida, con la misma redirección y el mismo aviso; el 404 del archivo despublicado, sin `X-Accel-Redirect`; un PDF de verdad, que pasa los dos formularios que rechazan un HTML, y la placa sin póster, que no pide imágenes de fuera.
- Siete mutaciones, una por garantía: con cada una, la prueba de antes seguía en verde y la nueva falla.
- `python3 tools/ci/checks.py`, en verde (pytest en 14 min 48 s; «deploy», aparte, porque la corrida cayó cuando otra borró su registro → B161).

#### B151 · Los permisos de la autora sobre su pieza, por HTTP en cada estado

**Hallazgos:** fuera de la auditoría: visto en B144, al leer las pruebas de las garantías, el 2026-12-22 · **Depende de:** B144 · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** Comprobado sobre `main` (`a78b01d`):

- La regla 10 pide probar los permisos por HTTP, con los grupos reales. `tests/content/test_permissions.py` prueba quién edita una pieza según su estado, pero llama a `can_edit_item` directamente, en sus seis pruebas.
- La regla vive en `apps/content/permissions.py`. La autora edita lo suyo en dos de los ocho estados de `EditorialStatus`: «Borrador» y «Cambios pedidos» (`EDITABLE_BY_OWNER`). El panel la aplica en `EditorialItemAdmin.has_change_permission`, que comparten los textos, los poemas y los libros.
- Por HTTP, `tests/content/test_admin.py::test_change_permission_state_scoped_for_author` solo cubre dos casos de la autora con un texto: lo guarda si es borrador y recibe un 403 si está publicado. Nadie prueba por HTTP los otros seis estados, ni los poemas ni los libros.
- `test_non_owner_cannot_edit` usa una cuenta sin grupo. No prueba que otra autora, con los permisos reales de su grupo, no edite la pieza ajena.

**Alcance.**

- Una prueba por HTTP recorre cada estado de `EditorialStatus` con la autora del grupo real, en un texto, un poema y un libro suyos:
  - en «Borrador» y «Cambios pedidos», guardar desde el panel la cambia;
  - en los demás, responde 403 y no la cambia.
- Otra autora del mismo grupo no cambia la pieza ajena en ningún estado. La editora la cambia en todos.
- Las pruebas de `can_edit_item` se quedan como prueba de la regla, y las de HTTP prueban que el panel la aplica.

**Decisiones técnicas propuestas, para el veto del dueño.**

- La prueba escribe a mano en qué estados edita la autora, sin leer `EDITABLE_BY_OWNER`: es la regla que se prueba. Los estados los recorre todos desde `EditorialStatus`, así que uno nuevo cae del lado de «no edita» hasta que alguien decida otra cosa.

**Hecho cuando.**

- La prueba pasa con el código de hoy.
- Falla si `EDITABLE_BY_OWNER` gana «En revisión» o pierde «Cambios pedidos», y si `has_change_permission` deja de mirar el estado (tres mutaciones).

**Al cerrarlo (2026-12-22, #410).**

- Una prueba guarda desde el panel un texto, un poema y un libro de una autora en cada estado, con la misma ficha enviada por la dueña, otra autora y la editora, de los grupos reales. Los dos estados de la autora van escritos en la prueba, y los estados se recorren desde el enum.
- Cuatro decisiones que no estaban en la ficha: los tipos salen de `editorial_models()`, y uno nuevo hace fallar la prueba hasta sumarlo; un caso por tipo, que recorre los estados; las tres cuentas envían la ficha de la editora, y en el libro se reescribe la dedicatoria.
- Las tres mutaciones de la ficha, cada una vista por la prueba en los tres tipos. Con `has_change_permission` sin mirar el estado, las seis pruebas de `can_edit_item` seguían en verde.
- `python3 tools/ci/checks.py`, en verde en 12 min 14 s.

#### B152 · Las pruebas que copian a mano un dato que tiene su fuente

**Hallazgos:** fuera de la auditoría: visto en B144, al leer las pruebas de las garantías, el 2026-12-22 · **Depende de:** B144 · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** Comprobado sobre `main` (`a78b01d`). Tres pruebas comprueban contra una copia a mano, o buscan en toda la página, y seguirían en verde aunque cambie lo que vigilan (regla 3):

- **Las páginas legales.** `tests/content/test_legal_pages_protected.py::test_legal_pages_published` escribe a mano las tres páginas, en vez de recorrer `LEGAL_PAGES` (`apps/content/models.py:972`). Una página legal nueva quedaría sin prueba de que se lee sin sesión.
- **Los archivos de la copia de desarrollo.** `tests/devtools/test_datos_de_desarrollo.py::test_cada_archivo_que_nombra_viaja_con_el` toma los campos de archivo de `ARCHIVOS`, una copia a mano.
  - Hoy coincide con los modelos que viajan, pero un campo de archivo nuevo en uno de ellos quedaría sin revisar.
  - Tampoco comprueba que alguna fila nombre un archivo: con una copia sin archivos, pasaría sin mirar nada.
- **Los formatos del formulario público.** `tests/media/test_upload_limits.py::test_the_public_form_help_comes_from_its_limits` busca cada formato, en mayúsculas, en toda la página. «DOC» lo encuentra dentro de «DOCX», y cualquier formato puede aparecer en otro texto de la página. Si la ayuda dejara de nombrar uno, la prueba seguiría en verde.

**Alcance.**

- La prueba de las páginas legales recorre `LEGAL_PAGES`.
- Los campos de archivo salen de los modelos que viajan (sus `FileField`, por `_meta`), y la prueba exige que al menos una fila nombre un archivo.
- Los formatos se buscan como palabras, en el texto de ayuda del campo.

**Hecho cuando.** Cada prueba pasa con el código de hoy y falla en su caso:

- una página legal más en `LEGAL_PAGES`, sin publicar;
- un campo de archivo nuevo en un modelo que viaja, con su archivo fuera de la copia;
- la ayuda sin «DOC».

**Al cerrarlo (2026-12-22, #411).**

- Las páginas legales se recorren desde `LEGAL_PAGES`, un caso por página. Los campos de archivo de la copia de desarrollo salen de `MODELOS` por `_meta`, y alguna fila tiene que nombrar un archivo. Los formatos se buscan como palabras en la ayuda del adjunto, la que le asocia su `aria-describedby`.
- Una decisión que no estaba en la ficha: el tope «Máximo N MB» también se busca en la ayuda, porque tenía el mismo defecto que los formatos.
- Al leer cómo decide la copia qué viaja, se vio que `exportar` junta los archivos de todos los campos de archivo, también los que no viajan: B159.
- Mutaciones de las tres pruebas, cada una vista por su prueba.
- `python3 tools/ci/checks.py`, en verde en 9 min 19 s.

#### B153 · El nombre de un adjunto sale en el log si su archivo no se puede borrar

**Hallazgos:** fuera de la auditoría: visto en B146, al catalogar los errores, el 2026-12-22 · **Depende de:** — · **Tamaño:** M · **Lanzamiento:** sí · **Decisiones:** —

**Qué pasa.** Comprobado sobre `main` (`542e67e`):

- Cuando se borra una fila, `apps/media/filecleanup.py` borra sus archivos al confirmarse la transacción. Si el almacenamiento falla, `_borrar` registra `logger.exception("No se pudo borrar el archivo %r de %s pk=%s", name, …)`. El nombre va en el mensaje, y la traza lo repite con la ruta entera (`PermissionError: [Errno 13] Permission denied: '/…/submissions/2026/12/<nombre>'`).
- El nombre de un adjunto de propuesta es el que le puso quien la envió (`upload_to="submissions/%Y/%m/"`), y puede llevar su nombre o su RUT. La redacción de `config/redaction.py` solo tapa tokens y direcciones de correo: el nombre sale tal cual al log JSON y, como es un ERROR, a Sentry.
- `config/uncommitted_files.py` (`files.rollback_cleanup_failed`) deja fuera los nombres a propósito, pero registra con `logger.exception`, y la traza trae la ruta.
- `apps/submissions/views.py` calla la ruta a propósito («el nombre del archivo lo puso quien envió la propuesta»). Los dos registros se saltan esa decisión.
- El archivo que no se pudo borrar se queda en el disco y nada vuelve a intentarlo. La purga de retención (`purge_stale_data`) avisa de los adjuntos que siguen ahí, pero con la fila ya borrada nadie sabe cuál es.

**Alcance.**

- Los dos registros llevan solo campos de una lista blanca: el modelo y el pk de la fila, la carpeta que fija el proyecto (`submissions/2026/12`), la clase del error y su `errno`. No llevan el nombre ni la traza. Siguen en ERROR, como en `config/events.py`.
- Lo que no se pudo borrar se anota en la base, dentro del sistema y con la misma protección que el archivo: un modelo con el campo de origen (`app.Modelo.campo`), el nombre y la fecha. La purga semanal (los lunes a las 04:30) reintenta borrarlo y quita la anotación cuando el archivo ya no está. Si sigue sin poder, lo dice con su código y su cuenta, sin nombres.
- El mensaje dice cómo se arregla: revisar los permisos del volumen de medios, o si quedó en solo lectura, y que la próxima purga lo reintenta (con la orden que la corre ya).
- El modelo nuevo no se reparte a ningún rol, y `apps/people/roles.py` lo dice.
- La entrada de `docs/errores.md` se pone al día.

**Decisiones técnicas propuestas, para el veto del dueño.**

- Anotar y reintentar, y no barrer los huérfanos comparando el disco con las filas: un barrido así borraría también las copias responsivas de las imágenes, que ningún campo nombra.
- La clase y el `errno` bastan para saber la causa (permiso, disco lleno, solo lectura) sin la ruta.

**Hecho cuando.**

- Una prueba con un almacenamiento que falla al borrar comprueba que el registro no trae el nombre ni la ruta: ni en el mensaje, ni en la traza, ni en la línea JSON formateada. Su control positivo: trae la fila, la carpeta y el `errno`. Lo mismo para `files.rollback_cleanup_failed`.
- Tras el fallo, la anotación existe. Con el almacenamiento arreglado, la purga borra el archivo y la anotación.
- Con el nombre de vuelta en el mensaje, o con la traza, la prueba falla.

**Al cerrarlo (2026-12-22, #417).**

- `media.file_not_deleted` y `files.rollback_cleanup_failed`: ERROR sin traza, con la fila o el campo, la carpeta y la clase y el `errno` del error; sin el nombre del archivo (`config/undeleted_files.py`).
- Lo que no se pudo borrar se anota en `media.UndeletedFile` (migración `media.0022`, `ADMIN_ONLY`, fuera de la copia de desarrollo), y `purge_stale_data` lo vuelve a intentar; si sigue, `files.deletion_retry_failed` con la cuenta, sin nombres.
- Decidido para el veto del dueño: el campo de un guardado deshecho sale de las filas que la petición fue a guardar (`pre_save`); el nombre en un `TextField`; un ERROR por purga; el `chown` del catálogo desde el contenedor de respaldos.
- Seis pruebas nuevas en la lista de garantías y 16 mutaciones, cada una vista. `python3 tools/ci/checks.py`, en verde en 12 min 26 s.

#### B154 · El aviso de las defensas apagadas sale sin su código fuera de gunicorn

**Hallazgos:** fuera de la auditoría: visto en B146, al catalogar los errores, el 2026-12-22 · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** Comprobado sobre `main` (`542e67e`):

- `config/settings.py` registra `envguard.weakened` mientras se importan los ajustes, cuando Django aún no configuró el log. Su comentario lo admite: «sale por el manejador de último recurso, a stderr».
- Ese manejador escribe solo el texto, sin JSON y sin el código. Así sale en el worker, en beat, en el release y en cada `manage.py`. Solo gunicorn, que configura su log antes, lo saca con su `event`.
- Una alerta que busque `envguard.weakened` (la razón de los códigos estables, B145) no ve producción arrancando con defensas apagadas en esos procesos. Contradice el docstring de `config/events.py`.

**Alcance.**

- Los ajustes guardan lo que se apagó (p. ej., `WEAKENED_DEFENSES`) y no registran nada al importarse.
- El aviso sale desde el `ready()` de una app de `config/`, cuando el log ya está configurado: una vez por proceso, con su código y en JSON en producción.
- Si hace falta una app propia para ese `ready()`, va en `config/` (lo transversal), sin modelos.

**Hecho cuando.**

- Una prueba con `DJANGO_ALLOW_WEAKENED` comprueba que el registro sale con `event="envguard.weakened"` y nombra lo apagado. Su control: sin la variable, no sale.
- Otra comprueba que importar los ajustes no escribe nada en stderr.
- Con el registro de vuelta en `settings.py`, la prueba del código falla.

**Al cerrarlo (2026-12-22, #414).**

- `settings.py` guarda lo apagado en `WEAKENED_DEFENSES` sin registrar nada; `config.apps.StartupConfig` (config como app, sin tablas) lo avisa desde su `ready()`, una vez por proceso, en JSON y con su código. La entrada del catálogo, al día.
- Decidido para el veto del dueño: una app propia y no el `ready()` del panel; el logger sigue siendo `config.envguard`.
- Dos pruebas (importar no escribe; arrancar avisa una vez, en JSON, con su control) y tres mutaciones, cada una vista. En el ensayo de producción, el aviso salió en JSON y con su código tres veces en `web` (tres procesos de gunicorn), una en `worker`, una en `beat` y tres en `release` (sus tres órdenes de `manage.py`). `python3 tools/ci/checks.py`, en verde en 12 min 20 s.

#### B155 · La guía de despliegue corre las órdenes de Django con otra imagen

**Hallazgos:** fuera de la auditoría: visto en B146, al catalogar los errores, el 2026-12-22 · **Depende de:** B142 · **Tamaño:** S · **Lanzamiento:** sí · **Decisiones:** —

**Qué pasa.** Comprobado sobre `main` (`542e67e`):

- `docs/despliegue.md` corre las órdenes de Django con `docker compose $COMPOSE run --rm --entrypoint python web manage.py …`, sin `APP_VERSION`: en el primer despliegue (`createsuperuser`, `generate_image_derivatives`), en cada actualización (`generate_image_derivatives`) y al volver atrás (`migrate <app> <migración-anterior>`).
- Sin `APP_VERSION`, la imagen es `resenas-app:local` (`docker-compose.yml`), no la desplegada (`resenas-app:<commit>`). Si no existe, Compose la construye con lo que haya en el árbol. Si existe, puede ser de otro commit.
- `run` arranca también las dependencias de `web`, y una es `release`: con la imagen cambiada, Compose vuelve a crearlo y corre `release.sh` (migra, sincroniza grupos, recoge estáticos) con esa otra imagen, antes de la orden.
- Al volver atrás es lo más delicado: la guía pide revertir la migración «con el código nuevo todavía en marcha», pero la orden puede correr con otro código y después de migrar hacia adelante. Además, en el bloque de órdenes, la vuelta a la imagen anterior va antes que esa reversión, al revés de lo que dice el texto.

**Alcance.**

- Cada orden de Django de la guía corre con la imagen que está desplegada y sin arrastrar dependencias: `APP_VERSION=<commit> docker compose $COMPOSE run --rm --no-deps …`, en un contenedor aparte, para que una orden pesada no comparta la memoria de gunicorn. Si `exec web` resulta mejor para alguna, va con su motivo.
- La vuelta atrás, en el orden correcto: primero se revierte la migración con la imagen nueva y después se arranca la anterior.
- Una prueba lee la guía y falla si una orden `run` de `web` va sin `--no-deps` o sin `APP_VERSION`, con su control.
- Las órdenes se prueban en el ensayo de producción de `tools/ci/run_step.py`.

**Hecho cuando.**

- En el ensayo, cada orden de la guía corre con la imagen del commit desplegado y no vuelve a correr `release`.
- La prueba de la guía falla con la orden de hoy y pasa con la nueva.

**Al cerrarlo (2026-12-22, #413).**

- `docs/despliegue.md`: cada orden de Django con `APP_VERSION=$(git rev-parse --short HEAD)` y `--no-deps`, con su porqué; la vuelta atrás revierte la migración con la imagen en marcha antes de arrancar la anterior.
- `test_deploy_guide.py` lo vigila, con su control; tres mutaciones, cada una vista. En el ensayo de producción, las órdenes de la guía (derivados, superusuario, migrar atrás y adelante) corrieron con la imagen desplegada sin volver a correr el release ni crear `resenas-app:local`; la orden de antes, de control, sí lo volvió a correr.
- Decidido para el veto del dueño: `run --rm --no-deps` y no `exec web` (contenedor aparte); `APP_VERSION` en cada línea, no un `export`.
- `python3 tools/ci/checks.py`, en verde en 10 min 44 s.

#### B156 · La imagen que no se pudo limpiar da un 500 en el panel

**Hallazgos:** fuera de la auditoría: visto en B146, al catalogar los errores, el 2026-12-22 · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** Comprobado sobre `main` (`542e67e`):

- Al guardar una imagen nueva, `MediaAsset.strip_metadata(force=True)` reescribe el original sin metadatos. Si no puede, borra el archivo, registra `media.upload_not_cleaned` y lanza `ImageCleanupError`, que deshace el guardado: falla cerrado, como debe.
- `MediaAssetAdmin.save_model` no la atrapa. Quien sube la foto en el panel recibe un error 500, sin saber qué pasó ni qué hacer.
- La copia desde otro sitio (`apps/media/services.py`) sí la atrapa y la convierte en un aviso.
- Es raro: `validate_image` ya rechaza, con su mensaje, las imágenes que Pillow no puede leer enteras. Queda lo que falla después: un EXIF que `exif_transpose` no entiende, o un error del disco al reescribir.

**Alcance.**

- El panel convierte `ImageCleanupError` en un error del formulario, sin 500. El mensaje dice qué pasó, por qué no se publica (la foto saldría con su ubicación) y qué hacer: volver a exportarla en JPEG, PNG o WebP sin metadatos, o avisar si se repite.
- Lo de hoy no cambia: no queda archivo ni fila, y el ERROR sigue llegando a Sentry.

**Hecho cuando.**

- Una prueba por HTTP, con los grupos reales y la reescritura que falla a propósito, ve el formulario con el mensaje (código 200), sin fila ni archivo. Su control: la misma subida, con la reescritura en orden, guarda la imagen.
- Sin la captura, la prueba falla con el 500.

**Al cerrarlo (2026-12-22, #415).**

- `MediaAssetAdmin.changeform_view` atrapa `ImageCleanupError` y pinta otra vez la ficha, con el motivo en el campo de la imagen (`UploadNotCleanedField`, que nunca es válido y no vuelve a leer lo subido). El ERROR sigue llegando una vez a Sentry, y no queda fila ni archivo.
- Decidido para el veto del dueño: la captura en `changeform_view` y no en `save_model`; la ficha pintada con la vista de Django; el mensaje en el campo de la imagen.
- La prueba nueva, por HTTP con el grupo `autor` y con su control, y cinco mutaciones, cada una vista. `python3 tools/ci/checks.py`, en verde en 9 min 54 s.
- Lo que se vio: el disco lleno al reescribir sigue dando un 500 sin su código, y el registro nombra un recurso que no se guardó → B160.

#### B157 · Si el correo de alta no se pudo encolar, reintentar antes de diez minutos no envía nada

**Hallazgos:** fuera de la auditoría: visto en B146, al catalogar los errores, el 2026-12-22 · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** Comprobado sobre `main` (`542e67e`):

- `services.subscribe` no reenvía la confirmación si ya se pidió hace menos de diez minutos (`RESEND_AFTER`), para que nadie pueda llenar de correos el buzón de otro.
- `request_confirmation()` fija `confirm_token_at` antes de encolar el correo. Si el encolado falla (`BrokerError`), `_send_confirmation` lo registra (`community.confirmation_not_queued`) y su comentario promete que «el usuario puede reintentar el alta si no llega el correo».
- Pero el reintento antes de diez minutos cae en la ventana: no se encola nada, y quien se da de alta ve el mismo aviso neutro de siempre. El correo no llega, y nadie lo sabe.
- En el panel, el alta a mano (`NewsletterSubscriberAdmin.save_model`) y la acción «Reenviar la confirmación» (`do_resend`) encolan sin atrapar `BrokerError`: con el broker caído, quien opera recibe un error 500, y el suscriptor queda con la confirmación pedida y sin correo. `docs/errores.md` (`community.confirmation_not_queued`) manda a esa acción para reenviar.

**Alcance.**

- La ventana solo cuenta un correo que se encoló: si el encolado falla, `confirm_token_at` vuelve a dejar pasar el reintento.
- En el panel, el alta a mano y «Reenviar la confirmación» no responden 500 con el broker caído: dicen qué pasó, a cuántas suscripciones no se les pudo enviar y qué hacer (esperar a que `/readyz/` dé `"broker": true` y repetir la acción). El ERROR con su código sigue llegando a Sentry.
- El aviso neutro no cambia, para no revelar qué direcciones están en la lista.
- El comentario dice lo que pasa de verdad.

**Hecho cuando.**

- Una prueba por HTTP: con el broker caído en el primer alta y en pie en el segundo, a menos de diez minutos, el segundo encola el correo. Su control: con el primer encolado en orden, el segundo no encola otro.
- Otra, por HTTP con los grupos reales: con el broker caído, la acción del panel responde con su aviso y sin 500, y con el broker en pie encola el correo.
- Sin el arreglo, la prueba falla.

**Al cerrarlo (2026-12-22, #416).**

- `services.send_confirmation` (sitio y panel) encola con `delay_on_commit` y, si el broker no responde, registra el ERROR y borra la hora del enlace que no salió: el tope de diez minutos cuenta solo un correo que se encoló. El alta a mano encola desde `transaction.on_commit` y avisa en rojo; «Reenviar la confirmación» para tras el primer fallo y dice a cuántas no les llegó.
- Decidido para el veto del dueño: el error se atrapa en el servicio, sin transacción abierta; el enlace que no salió deja de valer; la acción para tras el primer fallo; el aviso de éxito del reenvío, en número.
- Pruebas transaccionales con la fixture `broker` y diez mutaciones, cada una vista. `docs/errores.md`: los números del log y la lista abierta con `?id__in=`. `python3 tools/ci/checks.py`, en verde en 9 min 49 s.

#### B158 · El aviso del hook del final del turno se repite en cada turno

**Hallazgos:** fuera de la auditoría: visto por el dueño el 2026-12-22, mientras se hacía la tanda («Veo muchos 'Stop says'») · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** Comprobado sobre `main` (`eeaf9d0`), con la entrada de la sesión en que pasó:

- `tools/agent/before_stop.py` corre `checks.py --fast` al final de cada turno, en cada árbol con cambios sin commit: el de la sesión y los que tocaron el agente y sus subagentes. Si una parte no se pudo comprobar, deja terminar el turno y se lo dice a la persona (`systemMessage`, que Claude Code enseña como «Stop says»).
- Lo dice en cada final de turno, aunque el aviso sea el mismo. En la tanda, una copia de `git worktree` sin `tools/ux/node_modules` dejó ESLint «sin comprobar», y el aviso salió al final de cada turno durante una hora. El dueño vio «muchos Stop says» y preguntó qué pasaba.
- Con un fallo en rojo, el hook ya recuerda su huella (`state["failure"]`) para no dar vueltas. Con «sin comprobar», no recuerda nada.
- Un aviso que se repite igual en cada turno enseña a no leerlo.

**Alcance.**

- El hook recuerda la huella de lo que no pudo comprobar: el árbol y la parte, sin los tiempos ni la carpeta de los registros. Solo lo dice la primera vez y cuando cambia. Cuando todo se vuelve a comprobar, la olvida.
- El aviso conserva el arreglo que trae el resumen de `checks.py` (en este caso, el enlace al `node_modules` del árbol principal) y dice que no se repetirá mientras no cambie.

**Hecho cuando.**

- Una prueba con dos finales de turno seguidos con el mismo «sin comprobar»: el primero lo dice y el segundo no. Sus controles: con otro motivo, el segundo lo dice, y tras un final en verde, el mismo motivo se vuelve a decir.
- Con la huella sin recordar, la prueba falla.

**Al cerrarlo (2026-12-22, #412).**

- `before_stop.py` recuerda la huella de lo que no pudo comprobar (`state["unchecked"]`): el árbol y la línea `sin comprobar:` del resumen, sin el tiempo ni la carpeta de los registros. La dice la primera vez, con el resumen entero, y de nuevo si cambia o si vuelve tras una corrida en verde, que la olvida.
- Decidido para el veto del dueño: un turno sin cambios no olvida la huella; un fallo en rojo no la toca.
- La prueba nueva de `test_agent_hooks.py` y tres mutaciones, cada una vista (la tercera, tras corregir su control). `python3 tools/ci/checks.py`, en verde en 12 min 15 s.

#### B159 · La copia de desarrollo lleva al repositorio el archivo de un campo que no viaja

**Hallazgos:** fuera de la auditoría: visto en B152, al leer cómo decide la copia de desarrollo qué viaja, el 2026-12-22 · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** Comprobado sobre `main` (`0af0971`):

- `datos_de_desarrollo exportar` escribe en `backend/datos_de_desarrollo/`, que va al repositorio, que es público. Cada campo de los modelos que viajan está en `PUBLIC_FIELDS` o en `PRIVATE_FIELDS`, y la fila exportada solo lleva los públicos.
- Los archivos no siguen esa lista. El bucle que los junta (`apps/devtools/management/commands/datos_de_desarrollo.py`, tras resolver las relaciones) recorre todos los `FileField` de cada fila con `obj._meta.get_fields()`. Si un campo de archivo del almacén público estuviera marcado como privado, su archivo quedaría en `media/` aunque la fila no lo nombre.
- En B152 se comprobó con una exportación de ensayo: con `Publication.pdf` pasado a `PRIVATE_FIELDS`, la fila salió sin `pdf`, pero el PDF quedó en la copia.
- Hoy no sale nada de más, porque los cuatro campos de archivo que viajan son públicos. Pero la regla 7 pide listas blancas por campo, y hoy la única barrera que queda es que el archivo esté en el almacén público.

**Alcance.**

- El bucle de los archivos solo junta los de los campos de `PUBLIC_FIELDS` de cada modelo.
- Una prueba exporta una fila con un campo de archivo marcado como privado y comprueba que su archivo no queda en la copia. Su control: con el campo público, el archivo sí queda.

**Hecho cuando.**

- La prueba pasa, y con el bucle de hoy falla.

**Al cerrarlo (2026-12-22, #418).**

- El bucle que junta los archivos de `datos_de_desarrollo exportar` recorre solo los campos de `PUBLIC_FIELDS` de cada modelo, como la fila. Hoy no cambia la copia: los cuatro campos de archivo que viajan son públicos.
- Una prueba nueva, con su control (el PDF de un campo público viaja), y dos mutaciones, cada una vista. `python3 tools/ci/checks.py`, en verde en 13 min 0 s.

#### B160 · El disco lleno al reescribir una imagen da un 500 sin su código

**Hallazgos:** fuera de la auditoría: visto en B156, al probar la subida que no se puede limpiar, el 2026-12-22 · **Depende de:** B156 · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** Comprobado en la rama de B156 (`0e7d740`):

- `MediaAsset.strip_metadata` (`apps/media/models.py`) atrapa lo que falla al abrir la imagen y al aplicar `exif_transpose`, pero no lo que falla después. La codificación de la copia limpia (`limpia.save`) y `_replace_original`, que la escribe al lado y la pone en lugar del original, quedan fuera del `try`.
- Con una subida nueva (`force=True`), un error del disco al reescribir no se convierte en `ImageCleanupError`. El panel responde 500, en lugar de la ficha con el motivo que pinta B156, y el registro no lleva `media.upload_not_cleaned`: solo el de `django.request`. Se comprobó con una prueba de borrador que hace fallar `os.replace` con ENOSPC (`No space left on device`): 500, ningún registro con el código y ninguna fila.
- El original, con sus metadatos, lo borra al terminar la petición el middleware de los archivos sin confirmar (`config/uncommitted_files.py`). Fuera de una petición, nadie lo anota.
- La entrada `media.upload_not_cleaned` de `docs/errores.md` dice «Si la traza es del disco (`No space left on device`), sigue `readyz.disk`». Con el código de hoy, esa traza casi nunca llega con ese código.
- El registro dice «La imagen recién subida … (recurso N) no se pudo limpiar». N es la clave de una fila que la transacción deshace, así que quien opere buscaría en el panel un recurso que no existe.

**Alcance.**

- En `strip_metadata`, con una subida nueva, un fallo al codificar o al reemplazar el original sigue el mismo camino que uno al leerla: se borra el archivo, se registra `media.upload_not_cleaned` con su traza y se lanza `ImageCleanupError`, que el panel convierte en el error del formulario de B156.
- Con una imagen ya publicada (la tarea `process_image`), lo de hoy: el fallo al escribir sube, y la tarea reintenta los del disco (`autoretry_for=(OSError,)`). Si `strip_metadata` lo atrapara y devolviera `False`, un disco lleno dejaría de reintentarse.
- El registro de una subida nueva no nombra la clave de la fila: dice el archivo y que la subida no se guardó.
- Decisión técnica, para el veto del dueño: quien sube lee el mismo mensaje de B156. Para el disco lleno, su «Si vuelve a pasar, avisa a quien administra el sitio» es el camino, y quien opere ve la traza.

**Hecho cuando.**

- Una prueba por HTTP, con el grupo `autor` y un `os.replace` que falla con ENOSPC, ve la ficha con el motivo (200), sin fila ni archivo, y un solo ERROR en Sentry con `media.upload_not_cleaned`. Su control: la misma subida, con el disco en orden, se guarda.
- Otra prueba lee el registro de esa subida: nombra el archivo y no un recurso.
- Con el reemplazo fuera del manejo de fallos, la primera prueba falla con el 500.

**Al cerrarlo (2026-12-22, #419).**

- `strip_metadata`, con una subida nueva, trata un fallo al codificar o al reemplazar el original (un disco lleno) como uno al leerla: `_reject_upload` registra el ERROR con su código, borra el archivo y lanza `ImageCleanupError`, que el panel convierte en el error del formulario. Con una imagen ya publicada el fallo sigue subiendo, para que `process_image` lo reintente.
- El registro de la subida rechazada nombra el archivo y no la fila que se deshace.
- Decidido para el veto del dueño: el mismo mensaje de B156 también para el disco lleno.
- Tres pruebas nuevas y tres mutaciones, cada una vista. `python3 tools/ci/checks.py`, en verde en 10 min 36 s.

#### B161 · Una corrida de checks.py borra el registro de otra que sigue en marcha

**Hallazgos:** fuera de la auditoría: visto en B150, al correr la suite entera antes de abrir su PR, el 2026-12-22 · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** Comprobado en la corrida entera de `checks.py` de B150:

- Cada corrida de `tools/ci/checks.py` crea al empezar su carpeta en `~/.cache/resenas-checks/registros/` y borra las que quedan fuera de las diez últimas (`KEEP_RUNS`), sin mirar si su corrida sigue en marcha.
- La corrida entera dura cerca de un cuarto de hora (la suite, 14 min 48 s en B150). Mientras corría, el hook del final del turno (`tools/agent/before_stop.py`) corrió `checks.py --fast` en nueve copias de trabajo, y la poda se llevó la carpeta de la corrida larga. Esa corrida murió con `FileNotFoundError` al escribir `deploy.log` y no dio su resumen.
- Las nueve copias no tenían cambios: salían en `git status --porcelain` solo por su enlace `tools/ux/node_modules`. El patrón de `.gitignore`, `/tools/ux/node_modules/`, termina en barra y solo toma carpetas, y para git un enlace no lo es.

**Alcance.**

- Cada corrida tiene tomado, mientras dura, un candado compartido (`flock`) sobre un archivo de su carpeta de registro. La poda salta las carpetas cuyo candado sigue tomado. El sistema suelta el candado al terminar el proceso, también si muere.
- Las carpetas de antes del candado, que no tienen el archivo, se podan como hasta ahora.
- El resumen lee los registros: el candado se suelta después de él.
- `.gitignore` ignora `tools/ux/node_modules` también cuando es un enlace.
- `CONTRIBUTING.md` dice que, además de las diez últimas, se guardan las de las corridas en marcha.
- Decisión técnica, para el veto del dueño: el candado es compartido, no exclusivo, porque dos corridas que empiezan en el mismo segundo comparten carpeta.

**Hecho cuando.**

- Una prueba por `main()` deja una corrida en marcha mientras empiezan más de diez. Su carpeta sigue; de las que terminaron quedan las diez últimas, y una carpeta sin candado se poda. Su control: cuando la larga termina, la corrida siguiente la poda.
- Una prueba del hook del final del turno, en un repositorio con el `.gitignore` del proyecto y el enlace a node_modules, no corre `checks.py`. Su control: un archivo nuevo junto al enlace sí lo corre.
- Alguna de las dos falla en cada uno de estos casos: la poda sin mirar el candado, el candado comprobado como compartido, una carpeta sin candado contada como en marcha, el patrón de antes en `.gitignore`.

**Al cerrarlo (2026-12-22, #420).**

- Cada corrida de `checks.py` tiene tomado un candado compartido sobre un archivo de su carpeta de registro, y la poda salta las carpetas cuyo candado sigue tomado. `.gitignore` toma también el enlace `tools/ux/node_modules` de las copias de trabajo.
- Dos pruebas nuevas, cada una con su control, y cuatro mutaciones, cada una vista. `python3 tools/ci/checks.py`, en verde en 10 min 20 s.

### Tanda 20 — Lo que dejó la tanda 19

El 2026-12-23 el dueño leyó el informe final de la tanda 19 y decidió qué hacer con los pendientes que no tenían ticket. Los cuatro que tocan el código son esta tanda, y ninguno cambia nada a la vista. Los demás no son del código:

- su entorno de desarrollo se puso al día el mismo día: la migración que faltaba (`media.0022`) y la imagen con git y sqlparse 0.6.1;
- se borraron tres bases de prueba de tandas anteriores;
- las cuatro ramas que quedaron en GitHub las borra él, porque al agente se le bloquea borrar ramas remotas;
- el commit de fusión de #395, sin «(B137)», se queda como está: arreglarlo obliga a reescribir `main`, y el PR y los commits de la rama ya llevan el ticket.

#### B162 · Si el correo de confirmación nuevo no se pudo encolar, el enlace anterior ya no vale

**Hallazgos:** fuera de la auditoría: visto en B157, el 2026-12-22 · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** Comprobado sobre `main` (`5383cbf`):

- `NewsletterSubscriber.request_confirmation()` (`apps/community/models.py`) cambia el enlace de confirmación por uno nuevo y lo guarda antes de que se encole el correo. Desde ese momento, el anterior ya no vale.
- `services.send_confirmation` encola el correo. Si el broker no responde, registra `community.confirmation_not_queued` y anula el enlace nuevo (`confirm_token_at=None`), para que no cuente en el tope de diez minutos entre dos correos (B157).
- Quien ya tenía un enlace vigente se queda sin ninguno si repite el alta pasados diez minutos, dentro de las 48 horas que vale el enlace, justo cuando el broker no responde: el anterior ya no vale y el nuevo no salió. El sitio le responde lo de siempre, a propósito, así que no sabe que tiene que repetir el alta.
- Pasa lo mismo con la acción «Reenviar la confirmación» del panel (`do_resend`, en `apps/community/admin.py`), que también llama a `request_confirmation()` antes de encolar.

**Alcance.**

- Si el correo nuevo no se pudo encolar y el enlace anterior seguía vigente, ese enlace vuelve a valer, con su hora: la persona confirma con el correo que ya tiene. Si no había uno vigente, todo sigue como hoy: el enlace que no salió no vale y no cuenta para el tope.
- La vuelta es condicional, como la anulación de hoy: solo si la fila sigue con el enlace que no salió, porque otra alta pudo pedir uno nuevo que sí salió.
- El tope de diez minutos no cambia. Con el enlace anterior de vuelta, repetir el alta pide otro en el acto, porque el anterior tiene más de diez minutos.
- El sitio responde lo mismo de siempre, para no revelar qué direcciones están en la lista. Los avisos del panel no cambian.
- La entrada `community.confirmation_not_queued` de `docs/errores.md` y los docstrings de `send_confirmation` y de la vista `subscribe` dicen lo que pasa de verdad.

**Decisiones técnicas propuestas, para el veto del dueño.**

- Se devuelve el enlace anterior y se sigue cambiando el enlace en cada reenvío. El cambio es lo que hace que solo valga el último correo, y el tope de reenvío se mide con la hora del enlace.
- El enlace anterior pasa de `request_confirmation()` al encolado en memoria, sin un campo nuevo en la base.

**Hecho cuando.**

- Una prueba por HTTP: el alta con el broker en pie envía el enlace A; pasados diez minutos, el alta con el broker caído no envía nada, y el enlace A confirma la suscripción (el POST de la página de confirmar). Su control: con el broker en pie en la segunda alta, el enlace A ya no vale y el nuevo sí.
- Otra, por HTTP con los grupos reales: con el broker caído, «Reenviar la confirmación» deja valer el enlace anterior; con el broker en pie, lo cambia.
- Sin la vuelta del enlace anterior, las dos pruebas fallan.

**Al cerrarlo (2026-12-23, #422).**

- `request_confirmation()` deja en memoria, en `previous_confirm`, el enlace que sustituye si aún valía, y `services.send_confirmation` lo devuelve a la fila, con su hora, si el correo con el nuevo no se encola y la fila sigue con el enlace que no salió. Sin un enlace anterior vigente, todo sigue como en B157. El sitio y los avisos del panel responden lo mismo.
- Tres pruebas nuevas, cada una con su control: el alta repetida del sitio y el reenvío del panel con el broker caído dejan valer el enlace ya enviado, y repetir el alta en seguida manda el correo sin esperar los diez minutos. Seis mutaciones, las seis vistas; la del enlace devuelto con la hora nueva solo la vio la tercera prueba, que se sumó por eso. `python3 tools/ci/checks.py`, en verde en 14 min 41 s.

#### B163 · Cuatro registros de imágenes llevan el nombre del archivo al log y a Sentry

**Hallazgos:** fuera de la auditoría: visto en B153, el 2026-12-22 · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** Comprobado sobre `main` (`5383cbf`):

- Cuatro registros de `apps/media` llevan en el mensaje el nombre del archivo de una imagen de «Recursos». Tres llevan además el texto de la excepción, que en un `OSError` o en un error de Pillow repite la ruta entera:
  - `media.image_unreadable` (WARNING, `services.py`): «No se pudo leer la imagen <nombre> (recurso <n>): <error>»;
  - `media.derivative_not_encoded` (WARNING, `services.py`): «No se pudo codificar <copia> en <formato>: <error>», donde el nombre de la copia sale del de la imagen;
  - `media.image_not_cleaned` (WARNING, `models.py`): «La imagen <nombre> (recurso <n>) no se pudo limpiar: <motivo>»;
  - `media.upload_not_cleaned` (ERROR, `models.py`): «La imagen recién subida <nombre> no se pudo limpiar…», con la traza, que trae el texto de la excepción.
- El nombre lo pone quien sube la imagen, y puede llevar el nombre de una persona o delatar algo sin publicar. La redacción (`config/redaction.py`) solo tapa tokens y direcciones de correo. El nombre llega tal cual al log JSON y a Sentry: el ERROR, como evento con su traza; los WARNING, como migas del siguiente error.
- Desde B153, `media.file_not_deleted` y `files.rollback_cleanup_failed` registran solo la fila, la carpeta y la causa, que es la clase y el `errno` del error (`folder()` y `cause()`, en `config/undeleted_files.py`). Estos cuatro se quedaron fuera porque aquel ticket era de los adjuntos de las propuestas.
- `ImageCleanupError` se lanza con el nombre como texto (`raise ImageCleanupError(self.file.name)`). Hoy lo atrapan, sin registrarlo, la ficha del panel y la copia de imágenes de otro sitio, pero cualquier traza que lo alcance llevaría el nombre.

**Alcance.**

- Los cuatro registros llevan solo campos de una lista blanca, como los de B153: el número del recurso, si ya existe; la carpeta; el ancho y el formato de la copia, en `media.derivative_not_encoded`, y la causa. No llevan el nombre ni el texto de la excepción.
- `media.upload_not_cleaned` deja de llevar la traza, que repite la ruta. En su lugar dice la causa y el archivo y la línea del código donde saltó el error: con eso se distingue un disco lleno, una imagen dañada o un fallo del código.
- `ImageCleanupError` deja de llevar el nombre.
- La carpeta y la causa salen de `folder()` y `cause()` de `config/undeleted_files.py`, la misma fuente que usan los registros de B153.
- Las cuatro entradas de `docs/errores.md` muestran el mensaje nuevo y explican cómo se llega al archivo desde el número del recurso: la ficha del panel, o `MediaAsset.objects.get(pk=…).file.name` en un `shell`.

**Decisiones técnicas propuestas, para el veto del dueño.**

- `media.upload_not_cleaned` lleva la causa y la línea del código, y no la traza. La regla 6 pide la traza para lo inesperado, pero esta trae la ruta, como pasaba en B153.

**Hecho cuando.**

- En cada uno de los cuatro, una prueba hace fallar una imagen cuyo nombre lleva una marca, como «retrato-de-ana-perez.jpg», y comprueba que la marca y la ruta no salen en el registro: ni en el mensaje, ni en sus argumentos, ni en la traza, ni en la línea JSON formateada. Su control positivo: el registro trae el número del recurso (donde lo hay), la carpeta y la causa.
- Con el nombre de vuelta en el mensaje, o con el texto de la excepción, la prueba falla.
- El archivo de esas pruebas entra en el grupo «Privacidad» de `tools/ci/docstrings_guarantees.txt`, si no está ya.

**Al cerrarlo (2026-12-23, #423).**

- Los cuatro registros de las imágenes (`media.image_unreadable`, `media.derivative_not_encoded`, `media.image_not_cleaned` y `media.upload_not_cleaned`) dicen el número del recurso, la carpeta y la causa, sin el nombre del archivo ni el texto del error; el de la copia que no se pudo codificar, su formato y su ancho. `media.upload_not_cleaned` va sin la traza y dice dónde saltó el error, y `ImageCleanupError` lleva el motivo, sin el nombre y sin el error de origen encadenado.
- Cuatro pruebas nuevas en `tests/media/test_image_logs.py`, en «Privacidad», que miran cada salida del registro y el evento de Sentry; la de B160 que exigía el nombre se quita, y la de la imagen ilegible busca el número del recurso. Nueve mutaciones, las nueve vistas. `python3 tools/ci/checks.py`, en verde en 14 min 12 s.

#### B164 · Los mensajes de la purga no concuerdan en número

**Hallazgos:** fuera de la auditoría: visto en B153, el 2026-12-22 · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** Comprobado sobre `main` (`5383cbf`):

- `purge_stale_data` (`apps/submissions/management/commands/purge_stale_data.py`) dice en tres mensajes cuántas filas borró o borraría: el de `--dry-run`, el de éxito y el error con que sale si algo quedó. Los tres ponen el número delante de un plural fijo. Con una sola fila dicen «1 suscriptores PENDING», «1 dados de baja», «1 envíos (1 adjuntos)», «1 intentos de acceso», «1 archivos sin borrar» y «1 adjuntos (envíos 12)».
- Dicen además «PENDING», el nombre interno del estado, donde el panel dice «Pendiente».
- Los lee quien opera: en la terminal de la orden; en el log de `worker`, cuando la corre la tarea de los lunes, y en Sentry, si sale con error.
- B157 hizo concordar en número los avisos de «Reenviar la confirmación», con un condicional por palabra.

**Alcance.**

- Cada cuenta de los tres mensajes concuerda con su número: «1 envío (1 adjunto)» y «2 envíos (2 adjuntos)», «1 adjunto (envío 12)» y «2 adjuntos (envíos 12, 15)».
- «suscriptores PENDING» pasa a «suscriptores pendientes», con la palabra del panel.
- Las pruebas que buscan esos textos se ponen al día. Antes de copiar el texto nuevo, cada una se pregunta qué vigilaba (regla 10).

**Decisiones técnicas propuestas, para el veto del dueño.**

- Una función pequeña en el comando elige entre el singular y el plural de cada palabra, sin `ngettext`, porque el sitio no se traduce. Las palabras no se toman del `verbose_name` de cada modelo: la mitad de lo que se cuenta (adjuntos, intentos de acceso, dados de baja) no tiene un modelo propio con nombre en castellano.

**Hecho cuando.**

- Una prueba corre la orden con una fila de cada clase y otra con dos, con `--dry-run` y sin él, y comprueba que cada cuenta concuerda: el singular con 1 y el plural con 2.
- El error de un adjunto que no se pudo borrar dice «1 adjunto (envío N)».
- Con el plural fijo de vuelta, la prueba falla.

**Al cerrarlo (2026-12-23, #424).**

- `purge_stale_data` pone cada número con la palabra que concuerda en sus tres mensajes (el de `--dry-run`, el de éxito y el error con que sale si algo quedó), también con 0, y dice «pendientes» en lugar de «PENDING».
- Dos pruebas nuevas que comparan los mensajes enteros: con 0, 1 y 2 de cada cosa que cuenta la purga, con `--dry-run` y sin él, y el error con 1 y con 2. Las tres que buscaban esos textos, puestas al día sabiendo qué vigilaban. Ocho mutaciones, las ocho vistas. `python3 tools/ci/checks.py`, en verde en 12 min 54 s.

#### B165 · Tres cabos sueltos de las pruebas: los almacenamientos que quedan cambiados, el orden del catálogo y una fixture repetida

**Hallazgos:** fuera de la auditoría: los almacenamientos y el orden del catálogo, vistos en B153, y la fixture, en B151, el 2026-12-22 · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** Comprobado sobre `main` (`5383cbf`):

- **Los almacenamientos que quedan cambiados.**
  - Tres pruebas cambian con `monkeypatch.setattr` un método de la instancia de un almacenamiento: `delete` en `tests/submissions/test_retention.py` y en `tests/config/test_undeleted_files.py` (`_refuse`), y `save` en `tests/media/test_file_lifecycle.py`.
  - Al deshacer el cambio, monkeypatch no borra el atributo: deja en la instancia el método de antes, que `getattr` le dio ya ligado. Ese atributo dura toda la sesión de pytest, porque la instancia es la del campo.
  - Desde ese momento, lo que otra prueba cambie en la clase no llega a esa instancia. Es lo que hacen con `FileSystemStorage.delete` `tests/config/test_error_visibility.py` y `tests/media/test_derivatives_registry.py`.
  - pytest-randomly baraja el orden en cada corrida, así que una prueba así puede pasar o fallar según qué corrió antes. B153 lo esquivó cambiando también la instancia.
- **El orden del catálogo.** La introducción de `docs/errores.md` promete las entradas «en el orden de `backend/config/events.py`», y el mensaje de `tests/config/test_error_catalog.py` pide añadir cada entrada nueva en ese orden, pero la prueba no lo comprueba. Hoy se cumple: los 29 códigos están en el mismo orden.
- **La fixture repetida.** `other_author`, una autora del grupo real con la cuenta `otra_autora`, está copiada igual en cuatro archivos: `tests/content/test_book_reading.py`, `tests/content/test_book_authoring.py`, `tests/content/test_permissions.py` y `tests/config/test_team_preview.py`. `tests/content/test_editorial_transitions.py` crea la misma cuenta a mano.

**Alcance.**

- Las tres pruebas cambian el método de forma que, al terminar, la instancia queda como estaba, sin atributo propio. Sirve `unittest.mock.patch.object`, que lo borra al salir, o una fixture común en `backend/conftest.py`.
- Una guarda en `backend/conftest.py` hace fallar la prueba que deje un método cambiado en la instancia de un almacenamiento. El mensaje dice qué método quedó y cómo se cambia bien. Así el problema no vuelve.
- `test_error_catalog` comprueba el orden. Una entrada fuera de su sitio falla con su línea y con la entrada tras la que va. Su control: el catálogo de hoy pasa.
- `other_author` pasa a `backend/conftest.py`, junto a `groups`, y se quitan las cuatro copias. `test_editorial_transitions.py` la usa si encaja con su prueba.

**Decisiones técnicas propuestas, para el veto del dueño.**

- La guarda revisa solo los almacenamientos: los de `django.core.files.storage.storages` y los de los campos de archivo. Son los que duran toda la sesión y los que cambian las pruebas.

**Hecho cuando.**

- Si una prueba cambia `delete` en la instancia con `monkeypatch.setattr`, la guarda falla y lo dice. Con `mock.patch.object`, pasa.
- Un cambio de `delete` en la clase llega a la instancia aunque antes haya corrido cualquiera de las tres pruebas.
- Con dos entradas del catálogo cambiadas de sitio, `test_error_catalog` falla y nombra la primera.
- `python3 tools/ci/checks.py` da verde en dos corridas, cada una con su orden aleatorio.

**Al cerrarlo (2026-12-23, #425).**

- `test_error_catalog` comprueba que el catálogo va en el orden del registro: cada entrada fuera de su sitio falla con su línea y con la entrada tras la que va. `other_author` vive en `backend/conftest.py`, y la guarda de red de la suite (`_no_network`) lleva su propio `MonkeyPatch`: un `monkeypatch.undo()` a media prueba, que hay en cinco, ya no la apaga.
- Lo que esta ficha suponía de los almacenamientos no pasa: con pytest 9.2.0, `monkeypatch.setattr` sobre la instancia anota la entrada de su `__dict__` y al deshacer la borra (el issue 10644 de pytest), también con un `LazyObject`. Un ensayo lo confirmó, y no se añadieron ni la fixture ni la guarda. Tres pruebas nuevas: la del orden, con tres casos; su control, y la de la guarda de red; seis mutaciones, las seis vistas. `python3 tools/ci/checks.py`, en verde dos veces, cada una con su orden aleatorio (en 13 min 7 s y en 12 min 28 s).

### Tanda 21 — Pasar de una lectura a otra

El 2026-12-23, al navegar entre textos y poemas, el dueño vio toscas las transiciones de una página a otra y pidió opciones. Eligió una en el tablero «Transiciones entre textos y poemas» (D44). Esta tanda la construye, y cambia lo que se ve: se le muestra antes de fusionar.

#### B166 · Pasar de una lectura a otra, sin el corte seco

**Hallazgos:** fuera de la auditoría: visto por el dueño al navegar entre textos y poemas, el 2026-12-23 · **Depende de:** — · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** D44

**Qué pasa.** Comprobado sobre `main` (`66f0654`) con los datos de desarrollo, a 951 px y a 390 px, grabando en Chrome cada cambio de página:

- Cambiar de página no es lento ni descoloca nada: la página nueva no salta al cargar, las fuentes no parpadean, lo primero se pinta entre 0,18 y 0,34 s y «atrás» sale entero de la memoria del navegador.
- Lo tosco es el corte. La página vieja se queda quieta entre 0,25 y 0,4 s, y la nueva la reemplaza en un solo cuadro, con tres saltos a la vez:
  - el pie oscuro, que al final de una lectura ocupa hasta media pantalla, pasa a papel claro;
  - la cápsula pasa a cabecera completa;
  - el final de una lectura pasa al principio de otra.
- En un texto con imagen, la foto llega unos 60 ms después que el resto.

**Alcance.** De cuatro maneras, el dueño eligió la recomendada: la hoja que pasa y el título que viaja, con el fundido para todo lo demás. Se construye como en el tablero, con las transiciones de vista entre documentos (`@view-transition`), que tienen Chrome, Edge y Safari, y Firefox todavía no:

- **La hoja que pasa**, con «siguiente» y «anterior» en «Seguir leyendo», entre poemas y textos, también dentro de un libro:
  - con «siguiente», la página nueva entra desde la derecha y cubre a la vieja, que retrocede un poco y se oscurece;
  - con «anterior», la de encima se retira hacia la derecha y descubre la anterior;
  - 560 ms, con la curva de la tirada.
- **El título que viaja**, desde una lista: los índices de poemas y de textos, la portada, las fichas, el índice de un libro y los resultados de la búsqueda. El título que se pulsa sube y crece hasta ser el de la página, en 520 ms, mientras lo demás se funde.
- **El fundido**, en todo lo demás: la página nueva aparece sobre la vieja en 300 ms.
- **La cabecera** no desaparece: pasa de la cápsula a la cabecera completa en 360 ms.
- **La hoja vieja es la pantalla de antes del clic.** Nada desplaza la página antes ni durante la transición, y la hoja vieja nunca se mueve en vertical: sale desde donde quedó la lectura. Lo pidió el dueño al ver el tablero.
- Con «reducir movimiento», ninguna transición: el cambio es instantáneo, como hoy. En un navegador sin transiciones entre documentos, también.
- La guía de pruebas manuales suma el caso.

**Decisiones técnicas propuestas, para el veto del dueño.**

- La hoja pasa solo entre poemas y textos: las vecinas de un registro, una actividad, una publicación o una persona siguen con el fundido. Los enlaces «siguiente» y «anterior» de una pieza lo dicen con `rel="next"` y `rel="prev"`, y la transición lo lee de ahí.
- Viaja el título que la lista marca como título de una pieza, y llega al título de un poema o de un texto. Un enlace en medio de un texto y la tirada van con el fundido.
- La página vieja le dice a la nueva qué enlace se pulsó, en `sessionStorage`, y la nueva lo borra al leerlo: la nueva, que es la que anima, no lo sabe. Sin almacenamiento, el fundido.
- «Atrás» y «adelante» del navegador entre dos vecinas también pasan la hoja donde el navegador dice adónde va, como Chrome; donde no lo dice, el fundido.
- Quedan fuera, porque el dueño no los eligió: las fotos que llegan con un fundido y la precarga de las vecinas.

**Hecho cuando.**

- La prueba de humo en el navegador (`tools/ux/browser-smoke.js`), a 951 px y en el teléfono:
  - con «Poema siguiente», «Poema anterior» y «Texto siguiente», pulsados con el enlace recién asomado y no al fondo de la página, el primer cuadro de la transición es idéntico a la pantalla de antes del clic, la hoja pasa en su sentido y la vieja no se mueve en vertical;
  - desde el índice de poemas y desde el índice de un libro, el título pulsado viaja hasta el de la página;
  - con «reducir movimiento», no hay transición.
- Por HTTP: «siguiente» y «anterior» de un poema y de un texto llevan su `rel`, y las vecinas de una actividad no; las listas marcan los títulos de sus piezas.
- Las pruebas de la cabecera siguen pasando: la página no entra en la transición de la cápsula.
- El dueño lo probó en su navegador a 951 px, vio el teléfono y lo aprobó.

**Al cerrarlo (2026-12-24, #427).**

- Lo pide `estados.css` («Entre páginas») con `@view-transition`, solo sin «reducir movimiento», y `static/js/transitions.js` le pone a cada paso su tipo: la hoja, por `rel="next"` y `rel="prev"` en las vecinas de una pieza; el título, de `data-titulo-viaja` en las listas a `data-titulo-llega` en la lectura, que la primera pintura espera (`<link rel="expect">`), y en todo lo demás, el fundido. La página lleva nombre solo mientras dura el paso. Los tiempos están en `tokens.css` (`--dur-pagina`, `--dur-cabecera`, `--dur-hoja` y `--dur-titulo`), y la hoja que se retira toma su altura de la escala (`--z-hoja-que-sale`). Con la lupa o «Menú» abiertos, la cabecera va con la página: su foto llevaría el panel desplegado.
- La prueba de humo suma tres comprobaciones, a 951 y a 390 px, y `tests/site/test_page_transitions.py`, siete pruebas. Nueve mutaciones, las nueve vistas. La comprobación del correo rechazado ahora mide cuando terminó la transición: mientras dura, su foto cubre la página nueva. `python3 tools/ci/checks.py --browser`, en verde salvo esa comprobación, y la prueba de humo entera, en verde tras arreglarla.
- La ficha decía que Firefox ya hace transiciones de una página a otra, y no es así: la 149 solo las hace dentro de una misma página, y no se encontró una versión que las traiga. Ahí el sitio cambia de golpe, como antes. Se corrigieron el alcance y las dos decisiones que lo nombraban.
- El dueño lo probó en Chrome, con los cuadros a 951 px y en el teléfono a la vista, y lo aprobó el 2026-12-24.

### Tanda 22 — Los títulos de sección que llevan a su página

El 2026-12-29 el dueño vio que en la portada cada poema y cada texto lleva a su página, pero los títulos «Poemas» y «Textos» no llevan a ninguna, y preguntó si deberían. Eligió en el tablero «Títulos de sección que llevan a su página» (D45). Esta tanda lo construye, y cambia lo que se ve: se le muestra antes de fusionar.

#### B167 · Los títulos de sección de la portada llevan a su página

**Hallazgos:** fuera de la auditoría: visto por el dueño en la portada, el 2026-12-29 · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** D45

**Qué pasa.** Comprobado sobre `main` (`5e52c86`) con los datos de desarrollo, a 951 px y a 390 px:

- Ningún título de sección de la portada es enlace: la parcial `site/partials/_cabeza_de_seccion.html` pinta el título sin dirección. Las piezas que encabeza sí llevan a su página.
- Cada sección termina con su salida: «Todos los poemas →», «Todos los textos →», «Conoce al colectivo →» y «Ver todo el catálogo →». Quedan lejos del título: a 951 px, de «Poemas» a su enlace hay 687 px y de «Textos» al suyo, 1.056; en el teléfono, 760 y 1.168.

**Alcance.** Como en el tablero, con lo que eligió el dueño:

- El título de cada sección que enseña parte de una página lleva a ella: «Poemas», a los poemas; «Textos», a los textos; «Las voces», a las integrantes, y «Publicaciones», al catálogo.
- «Para programadores y jurados» no es enlace: abre varias puertas, no una página.
- El enlace del final de cada sección se queda.
- En reposo, el título se ve como hoy: en tinta, sin subrayado y con su filete corto.
- Al pasar el puntero, el filete de su territorio (magenta en la obra, azul en el colectivo) se alarga con suavidad hasta el ancho del título, y vuelve al retirarlo. El título no cambia de color ni se subraya.
- Con «reducir movimiento», el filete cambia de largo de golpe.
- En el teléfono se ve como hoy, y tocar el título lleva a su página.
- Con el teclado, el anillo de foco del sitio.
- La guía de pruebas manuales suma el caso.

**Decisiones técnicas propuestas, para el veto del dueño.**

- La dirección la recibe la parcial de la cabecera (`url`): las cuatro secciones usan la misma pieza y reaccionan igual.
- El filete se alarga descubriéndose, con un recorte que se abre (`clip-path`), y no cambiando su ancho: así el navegador no rehace la página en cada cuadro y el movimiento sale parejo.
- El tiempo y la curva son los del sitio: `--dur-base` (220 ms) y `--ease`, que arranca rápido y se asienta despacio. Es el mismo paso que el de los demás cambios de estado, por debajo de los 300 ms que pide una respuesta al puntero.
- La reacción al puntero va solo donde hay un puntero que se posa (`hover: hover` y `pointer: fine`): en una pantalla táctil, el toque dejaría el filete largo al volver a la página.
- Con el teclado, además del anillo de foco, el filete también se alarga: la misma respuesta para quien no usa el puntero. En el tablero, el teclado solo mostraba el anillo.

**Hecho cuando.**

- Por HTTP: los cuatro títulos llevan a su página, el de «Para programadores y jurados» no es enlace y el enlace del final de cada sección sigue ahí.
- En la hoja: el filete de un título que es enlace solo anima su recorte, nunca su ancho, y solo sin «reducir movimiento»; responde al puntero solo donde el puntero se posa, y en reposo enseña el mismo largo que el filete de un título que no es enlace.
- La prueba de humo en el navegador (`tools/ux/browser-smoke.js`):
  - a 951 px, al pasar el puntero sobre «Poemas», el filete se alarga en una transición del sitio hasta el ancho del título y vuelve al retirarlo, y el título no cambia de color ni se subraya; con el teclado, también se alarga;
  - con «reducir movimiento», cambia de largo sin transición;
  - en el teléfono, no reacciona.
- El dueño lo probó en su navegador a 951 px, vio el teléfono y lo aprobó.

**Al cerrarlo (2026-12-29, #431).**

- La parcial de la cabecera recibe `url`, y la portada calcula cada dirección una vez y la usa en el título y en el enlace del final. En `componentes.css`, junto a la firma de territorio, el título enlazado mide lo que su texto y su filete el 100 %, con un recorte (`clip-path: inset()`) que en reposo deja ver el largo de la firma. La transición del recorte (`--dur-base` y `--ease`) va dentro de `prefers-reduced-motion: no-preference`, y la regla de `:hover`, dentro de `(hover:hover) and (pointer:fine)`. El teclado también lo abre (`:focus-visible`): estaba para su veto y lo aprobó así.
- La prueba de humo suma una comprobación, a 951 y a 390 px; `tests/site/test_portada.py` y `tests/static/test_css_sistema.py`, una prueba cada una, y el contrato de la parcial la pinta con `url`. Catorce mutaciones, las catorce vistas. `python3 tools/ci/checks.py --browser`, en verde.
- La prueba del estante afirmaba que su cabeza no lleva enlaces, por D25: «Ver todo el catálogo →» salió de ella, donde era un enlace discreto, y pasó a ser un botón lleno bajo la tabla. El tablero enseñaba «Publicaciones» como enlace, con el botón bajo el estante; se le preguntó al dueño y lo dejó así. La prueba vigila ahora que el botón sigue y que en la cabeza el único enlace es el título.
- Medido cuadro a cuadro a 951 px, en Chrome y en el Firefox 149 del dueño: el filete pasa de 64 px a los 107 de «Poemas» en unos 230 ms, frenando al llegar, y vuelve igual; con «reducir movimiento», en un cuadro.
- El dueño lo aprobó el 2026-12-29, con la vista previa de la rama y las capturas a 951 px y en el teléfono a la vista.

### Tanda 23 — Lo que dejó B167

El 2026-12-29, al aprobar B167, el dueño vio que en la portada «Registros» conserva su cabecera propia, sin el trato de las demás secciones y con «Todos los registros →» al lado del título, y pidió aplicarle lo mismo y quitar ese enlace. De dos maneras, en capturas a 951 px y en el teléfono, eligió la suya: solo el título (D46). Esta tanda lo construye, y cambia lo que se ve.

#### B168 · «Registros», en la portada, como las demás secciones

**Hallazgos:** fuera de la auditoría: visto por el dueño al aprobar B167, el 2026-12-29 · **Depende de:** B167 · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** D46

**Qué pasa.** Comprobado sobre `main` (`c1376c6`) con los datos de desarrollo, a 951 px y a 390 px:

- La tirada (`site/partials/_tirada.html`) tiene su cabecera propia: «Registros» (`h2.tirada-h`), sin filete y sin enlace, y «Todos los registros →» (`.tirada-todos`), a su derecha a 951 px y debajo en el teléfono.
- Las demás secciones de la portada usan la parcial `site/partials/_cabeza_de_seccion.html`, con el filete de su territorio bajo el título. Desde B167, su título lleva a su página y alarga su filete al señalarlo (D45).

**Alcance.** Como en las capturas que eligió el dueño, «solo el título»:

- «Registros» lleva a los registros, con la cabecera de las demás secciones: el filete de la obra (magenta), que al señalarlo se alarga con suavidad hasta el ancho del título y vuelve al retirarlo, como en D45.
  - Con «reducir movimiento», el filete cambia de largo de golpe.
  - En el teléfono no reacciona, y tocar el título lleva a los registros.
  - Con el teclado, el anillo de foco del sitio y el filete largo.
- «Todos los registros →» se quita, y no se repone en otro lugar de la sección.
- Sin cejilla, como hoy.
- Para el lector de pantalla, la sección se sigue llamando «Registros».
- La guía de pruebas manuales pone al día el caso de la tirada y el de los títulos.

**Decisiones técnicas propuestas, para el veto del dueño.**

- La tirada usa la parcial de la cabeza de sección, que recibe, opcional, el `id` de su título: con él, la sección se sigue nombrando con `aria-labelledby`, como hoy.
- Salen las reglas que quedan sin uso: `.tirada-h`, `.tirada-todos` y la rejilla de dos áreas de `.tirada-cabeza`.
- La comprobación de la prueba de humo que mide el filete de «Poemas» mide también el de «Registros»: la tirada tiene sus propias reglas, y así se ve que ninguna cambia la reacción del título.

**Hecho cuando.**

- Por HTTP: «Registros» lleva a los registros, que responden, y en la tirada no hay otro enlace a ellos; la sección se nombra con su título. La prueba de los títulos de sección de la portada lo cuenta con los demás.
- La prueba de humo en el navegador (`tools/ux/browser-smoke.js`):
  - a 951 px, al señalar «Registros», su filete se alarga como el de «Poemas», y también con el teclado;
  - con «reducir movimiento», cambia de largo sin transición;
  - en el teléfono, no reacciona.
- Las capturas a 951 px y en el teléfono, en el informe al dueño.

**Al cerrarlo (2026-12-29, #434).**

- La tirada usa la parcial de la cabeza de sección, que recibe `id`. Salen `.tirada-h`, `.tirada-todos` y la rejilla de `.tirada-cabeza`, y dentro de la tirada la cabeza de sección va sin su margen.
- La pila se corre unos píxeles, como en las capturas que eligió el dueño: a 951 px baja 6 (la cabecera pasa de 44 a 50,4 px de alto), y en el teléfono sube 3 (de 52,9 a 49,8 px).
- Las pruebas:
  - `tests/site/test_tirada.py` suma una;
  - la de los títulos de sección de `tests/site/test_portada.py` cuenta «Registros», sin enlace al final;
  - el contrato de la parcial la pinta con `id`;
  - la comprobación de humo de los títulos mide también «Registros».
- Seis mutaciones, las seis vistas. `python3 tools/ci/checks.py --browser`, en verde.
- La guía deja sin marcar el caso de los títulos hasta probarlo a mano.
- Las capturas a 951 px y en el teléfono van en el informe al dueño, con su visto bueno asumido.

### Tanda 24 — La tirada, sin marcas de corte

El 2026-12-29, al mirar «Registros» en la portada, el dueño vio feas las marcas de corte de las esquinas de cada pliego, «líneas negras que quedan como flotando y sin propósito», y pidió quitarlas y nada más (D47). Esta tanda lo hace, y cambia lo que se ve.

#### B169 · La tirada, sin marcas de corte

**Hallazgos:** fuera de la auditoría: visto por el dueño al mirar «Registros» en la portada, el 2026-12-29 · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** D47

**Qué pasa.** Comprobado sobre `main` (`4d41138`) con los datos de desarrollo, a 951 px, a 390 px y a 1440 px:

- Fuera de las cuatro esquinas de cada pliego de la tirada (`site/partials/_tirada.html`) van sus marcas de corte: ocho trazos de 1 px, de 10 px de largo (6 en el teléfono) y a 4 px de la esquina. Las dibuja `.pliego::before`, en `componentes.css`, con su propia tinta, `--marca`.
- Con JavaScript, las lleva en tinta el pliego de arriba. Los de abajo no las llevan, y al señalarlos salen en gris azulado (`--edge`): es lo único que cambia en ellos, además de la mano del puntero.
- Sin JavaScript, las llevan en tinta todos los pliegos de la fila.
- `--corte` (14 px; 10 en el teléfono) da el largo de las marcas y el aire en que caben: entre pliego y pliego de la fila, y arriba y abajo de la fila y de la pila.

**Alcance.**

- Las marcas se quitan en todos los pliegos, a todo ancho, con JavaScript y sin él, también las que salen al señalar un pliego de abajo.
- Nada más cambia. El aire alrededor del pliego se queda, para que la tirada no se mueva ni cambie de alto. El fechador, el sello, la sombra, el giro de la pila y las demás tintas siguen como están.
- Un pliego de abajo, al señalarlo, se queda como está: lo dice la mano del puntero.

**Decisiones técnicas propuestas, para el veto del dueño.**

- Sale la tinta de las marcas, `--marca`, con su registro (`@property`) y su paso en la transición del entintado. Las demás tintas siguen registradas.
- `--corte` se queda, con su nombre, como el aire que rodea al pliego, y los comentarios que hablaban de las marcas dicen lo que hace hoy.
- Una comprobación de la prueba de humo mira lo que se ve: junto a las dos esquinas de la izquierda del pliego de arriba, solo el papel de la página. Las de la derecha tienen al lado el fechador y los pliegos de abajo. Su control: en la misma captura se ve el filete de 1 px del sello del tipo, del grueso de una marca.

**Hecho cuando.**

- La prueba de humo en el navegador (`tools/ux/browser-smoke.js`), a 951 px y en el teléfono: junto a las esquinas de la izquierda del pliego de arriba, ningún píxel se aparta del papel de la página, y el control ve el filete del sello.
- La tirada no se mueve: el pliego de arriba, la pila y la sección miden y caen igual que en `main`, a 951 px, en el teléfono y a 1440 px.
- Las capturas a 951 px y en el teléfono, en el informe al dueño.

**Al cerrarlo (2026-12-29, #436).**

- Salen `.pliego::before` y la tinta de las marcas, `--marca`: su registro, sus valores en el pliego de arriba, en los de abajo y en el de abajo señalado, y su paso en el entintado. `--corte` se queda como el aire que rodea al pliego, y los comentarios dicen lo que hace hoy.
- Nada se mueve: a 951, a 390 y a 1440 px, con JavaScript y sin él, la sección, el carril, la pista, cada pliego y la hoja de contactos caen y miden igual que en `main`.
- Junto a las esquinas del pliego de arriba, los píxeles que no son el papel pasan de 20 a 0 (de 12 a 0 en el teléfono); arriba a la derecha quedan los del fechador, como antes.
- Al señalar un pliego de abajo ya no cambia nada en pantalla: antes cambiaban 134 píxeles, sus marcas en gris. Queda la mano del puntero.
- La prueba de las tintas de `tests/static/test_css_sistema.py` deja de nombrar `--marca`, y la comprobación nueva de la prueba de humo vigila las esquinas a 951 y a 390 px.
- Tres mutaciones, las tres vistas. `python3 tools/ci/checks.py --browser`, en verde.
- Las capturas a 951 px y en el teléfono van en el informe al dueño, con su visto bueno asumido.

### Tanda 25 — El pliego de abajo se asoma

El 2026-12-30, ya sin las marcas de corte (D47), el dueño pidió ver maneras de que un pliego de abajo de la tirada cambie al señalarlo con el ratón, para decir que se puede pulsar. Entre cuatro, vistas en un tablero y en la tirada real, eligió «Se asoma» (D48). Esta tanda lo hace, y cambia lo que se ve.

#### B170 · El pliego de abajo se asoma al señalarlo

**Hallazgos:** fuera de la auditoría: pedido por el dueño tras quitar las marcas de corte, el 2026-12-30 · **Depende de:** B169 · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** D48

**Qué pasa.** Comprobado sobre `main` (`0cdf050`) con los datos de desarrollo, a 951 y a 1440 px:

- Con JavaScript, la tirada (`site/partials/_tirada.html`) es una pila. El pliego de arriba lleva `aria-current`; los de abajo son pruebas a una tinta, colocadas con `translate` y `rotate` en `componentes.css`. Pulsar uno de abajo lo trae al frente: `static/js/registros.js` lo saca de la pila por su lado y lo pone encima (el reparto, de 0,7 s), y los demás se acomodan en tres `--dur-base`. Su título lleva a la ficha.
- Al señalar un pliego de abajo con el ratón solo cambia la mano del puntero. Desde B169 no cambia nada más.
- La regla del movimiento del sitio (`base.css`) es «solo color, fondo y borde». La pila tiene su excepción para acomodarse (D20), solo con movimiento permitido.

**Alcance.**

- Con el ratón y con movimiento permitido, un pliego de abajo, al señalarlo, sale 16 px (`--s2`) hacia el lado por el que sale al pulsarlo: los que siguen, a la derecha; los ya vistos, a la izquierda. Va en `--dur-base`, con `--ease`, y vuelve igual al dejarlo.
- Con menos movimiento no se mueve: toma la tinta del pliego de arriba (el título, el sello y el fechador en tinta, y la placa sin trama), sin el corrimiento magenta, que sigue siendo solo del de arriba. El póster sigue a una tinta.
- El pliego de arriba no cambia. En el teléfono, sin puntero, nada cambia: tocar un pliego lo sigue trayendo al frente. El título de un pliego de abajo sigue llevando a su ficha.

**Decisiones técnicas propuestas, para el veto del dueño.**

- El asomo va en `transform`, aparte del `translate` y el `rotate` que colocan cada pliego en la pila. Así tiene su propio tiempo, `--dur-base` y no las tres del acomodo, y no cambia las posiciones que lee el reparto.
- Al pulsar un pliego asomado, el reparto sale de donde está el pliego: mientras dura, el asomo vuelve a cero con su transición. Si se cortara de golpe, el pliego saltaría 16 px hacia atrás al empezar.
- La señal va solo con `(hover:hover) and (pointer:fine)`, para que un toque en el teléfono no deje un pliego asomado.
- Una prueba de `tests/static/test_css_sistema.py` vigila dónde puede moverse un pliego al señalarlo: solo con el ratón y con movimiento permitido, y nunca el de arriba; con menos movimiento, la señal es solo de color. Una comprobación de la prueba de humo mira lo que se ve.

**Hecho cuando.**

- La prueba de humo en el navegador (`tools/ux/browser-smoke.js`), a 951 px: al señalar el segundo pliego, se corre `--s2` hacia la derecha y vuelve al dejarlo, y el de arriba no se mueve; con menos movimiento no se mueve y toma la tinta; al pulsarlo, no retrocede en los primeros cuadros del reparto. En el teléfono, el puntero encima no lo mueve.
- La prueba de la tirada de `tests/static/test_css_sistema.py` admite el asomo como su única excepción nueva.
- Las capturas a 951 px, en reposo y con el pliego señalado, y en el teléfono, en el informe al dueño.

**Al cerrarlo (2026-12-30, #438).**

- El asomo va en `transform`, solo en `(hover:hover) and (pointer:fine) and (prefers-reduced-motion:no-preference)`. Con «reducir movimiento», en la misma consulta del puntero, el pliego señalado toma la tinta del de arriba. Mientras dura el reparto, el pliego que sube conserva solo la transición de `transform`: el asomo vuelve a cero mientras el reparto arranca, y el pliego no retrocede (medido en Chrome y en Firefox 149). `registros.js` no cambia.
- Una decisión que no estaba en la ficha, para el veto del dueño: lo que el pliego deja libre al asomarse sigue siendo suyo para el puntero. Es un `::before` transparente, del ancho del asomo y del lado que deja, que solo existe mientras se señala. Girados, los pliegos de abajo asoman por alguna esquina bajo el de encima, y ahí, sin la franja, el pulso de la mano lo hacía temblar: de 21 a 28 cambios en 1,5 s, a 951 y a 1440 px y hacia los dos lados. Con ella, ninguno.
- La prueba de la tirada de `tests/static/test_css_sistema.py` admite `transform`, la excepción de D48. Una prueba nueva vigila dónde puede ir el asomo, la franja, la señal con menos movimiento y la transición que conserva el reparto. La comprobación nueva de la prueba de humo mide lo que se ve a 951 y a 390 px. Espera a que la pila quede quieta tras montarse: al montarse, la pila se acomoda con su transición.
- Diez mutaciones, todas vistas por al menos una de las dos pruebas. `python3 tools/ci/checks.py --browser`, en verde salvo una prueba de tiempo de los hooks del agente (1,06 s con el equipo cargado), que sola pasa.
- Un hallazgo sin ticket, anterior a B170, para que el dueño decida si va a un ticket. Al pasar dos veces de registro en menos de 0,7 s (dos flechas seguidas), el pliego que subió primero salta en un cuadro a su lugar en la pila, en vez de deslizarse desde donde termina su reparto. Conserva la marca del reparto (`pliego--repartiendo`) hasta el cuadro siguiente, y con ella no tiene la transición del acomodo. Medido en Chrome: con la segunda flecha a los 150 ms, pasa de unos 357 px a 40 px en un cuadro; a los 900 ms, se desliza de 66 a 40 px. El dueño lo mandó a un ticket el mismo día: B171.
- Las capturas a 951 px, en reposo y señalado (en Chrome y en Firefox 149), y en el teléfono van en el informe al dueño, con su visto bueno asumido.

### Tanda 26 — Lo que dejó B170

Al cerrar B170, el 2026-12-30, se vio que con dos pasos seguidos el pliego de la tirada que iba subiendo salta de golpe a su lugar en la pila, en vez de deslizarse. El dueño pidió un ticket. Esta tanda lo arregla, y cambia lo que se ve: un movimiento.

#### B171 · Dos pasos seguidos en la tirada, sin saltos

**Hallazgos:** fuera de la auditoría: visto al cerrar B170, el 2026-12-30 · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** Comprobado sobre `main` (`8f11f90`) con los datos de desarrollo, a 951 px, en Chrome y en Firefox 149, con dos flechas del teclado seguidas:

- Al pasar de registro, `static/js/registros.js` reparte el pliego que pasa arriba: en 0,7 s lo saca de la pila por su lado y lo vuelve a poner encima, con una animación del guion. Mientras dura, el pliego lleva la marca `pliego--repartiendo`, que le quita las transiciones de `translate` y `rotate` de `componentes.css`, porque le ganarían a la del guion. La marca se quita cuando la animación avisa que terminó, y el aviso llega en un cuadro posterior.
- Si se pasa otra vez antes de que acabe el reparto, `marcar()` lo termina de golpe, lee dónde quedó cada pliego y mueve `aria-current`. El pliego que iba subiendo todavía lleva la marca, así que no tiene transición: salta en un cuadro desde donde iba hasta su lugar nuevo en la pila. Con la segunda flecha a los 150 ms, su borde izquierdo salta más de 300 px en los dos navegadores, y a los 400 ms, más de 200. A los 900 ms, con el reparto terminado, se desliza: nunca más de 13 px entre dos cuadros.
- A los 150 ms, además, pasa de golpe por encima del pliego que baja, mientras se tapan: `marcar()` lee la altura de cada pliego después de terminar el reparto, y no la que tenía en pantalla.
- Las demás maneras de pasar de registro (la hoja de contactos, el dedo, un clic sobre un pliego de abajo) pasan por el mismo `marcar()`.
- Quitar la marca en el mismo momento no basta: terminar el reparto ya lleva el pliego a su final, arriba de la pila, y la transición sale de ahí. En Chrome, con esa variante del guion servida al vuelo, el pliego salta igual, unos 260 px a los 150 ms y 174 a los 400, hasta arriba de la pila, y desde ahí se desliza. Cancelar el reparto en vez de terminarlo da lo mismo.

**Alcance.**

- Con movimiento permitido, si se pasa de registro mientras un pliego todavía se reparte, ese pliego va desde donde está en ese cuadro hasta su lugar nuevo en la pila, sin saltos. El que pasa arriba se reparte como siempre.
- Mientras va, conserva la altura que tenía en pantalla, como en el reparto: no pasa de golpe por encima ni por debajo de otro pliego.
- Vale para todas las maneras de pasar de registro, y para tres o más pasos seguidos.
- Un solo paso, y dos pasos separados por más de 0,7 s, se ven como hoy. Con menos movimiento no hay reparto, y nada cambia. El asomo (D48) tampoco cambia.
- El estante de «Publicaciones» no se toca. También corta un cambio a medias, pero sus libros no saltan: con dos pulsaciones seguidas, a los 120 o a los 300 ms, ningún libro se corrió más de 10 px entre dos cuadros, como con una sola.

**Decisiones técnicas propuestas, para el veto del dueño.**

- `marcar()` lee dónde está cada pliego (su posición, su giro y su altura) antes de terminar los repartos a medias, y no después.
- El pliego que iba en vuelo recibe del guion una animación desde ahí hasta su lugar nuevo, en `translate` y `rotate`, con el tiempo y la curva del reparto (`REPARTO` y `CURVA`, que el guion ya tiene). Esa curva arranca suave, así que el pliego no da la vuelta de golpe, y termina a la vez que la altura que el reparto le sostiene. Lleva la marca mientras dura.
- La marca se quita cuando termina la última animación del guion sobre ese pliego: el aviso de una que ya se dio por terminada no se la quita a la que sigue en curso.
- Probado con el guion servido al vuelo, sin tocar el repositorio. En Chrome, con la segunda flecha a los 150 y a los 400 ms, el mayor corrimiento entre dos cuadros fue de 39 y 17 px, y el pliego no cambió de orden con el que baja. En Firefox 149 hizo el camino en una decena de cuadros (de 470 a 56 px en unos 800 ms), sin cambiar de orden. Leer las posiciones después de terminar, como hoy, quita el salto de posición pero no el de altura: el pliego sigue pasando de golpe por encima del que baja.
- Una comprobación nueva de la prueba de humo (`tools/ux/browser-smoke.js`) mide, cuadro a cuadro, el borde y la altura del pliego que subió primero, con dos flechas seguidas.

**Hecho cuando.**

- La prueba de humo en el navegador, a 951 px y en el teléfono: con la segunda flecha a los 150 y a los 400 ms, el pliego que subió primero llega a su lugar nuevo sin saltos y sin pasar de golpe por encima del que baja. El umbral del corrimiento entre dos cuadros deja pasar el deslizamiento, y no los saltos de hoy ni los que quedan si solo se quita la marca a tiempo. Su control: el pliego recorre el camino entero hasta su lugar.
- Tres mutaciones, vistas por esa comprobación: el guion de hoy, quitar la marca a tiempo sin más, y leer las posiciones después de terminar el reparto.
- Medido también en Firefox 149.
- La guía de pruebas manuales suma un caso: dos pasos seguidos en la tirada, sin saltos.
- En el informe al dueño, el camino del pliego cuadro a cuadro, antes y después, a 951 px y en el teléfono.

### Tanda 27 — Los textos al frente

El 2026-12-30 el dueño pidió reorientar el sitio a lo literario: que se note a la vista la relevancia que se les da a los textos, con carcaj.cl como referencia. En el tablero «Los textos al frente: propuestas a partir de Carcaj» eligió lo recomendado en sus cinco piezas: la obra de la portada como una revista (D49) y primero (D50), una portadilla para cada texto (D51), el poema al centro (D52) y las listas con las mismas tarjetas (D53), y autorizó cambiar D40. Esta tanda lo construye, y cambia lo que se ve: cada ticket se le muestra con capturas a 951 px y en el teléfono.

#### B172 · «La obra», como una revista: tarjetas y cuartillas

**Hallazgos:** fuera de la auditoría: pedido por el dueño, con carcaj.cl como referencia, el 2026-12-30 · **Depende de:** — · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** D49, D40

**Qué pasa.** Comprobado sobre `main` (`8cd7d66`) con los datos de desarrollo, a 951 px y a 390:

- «La obra» pone los poemas y los textos lado a lado desde 900 px, como filas: el título, tres versos o la bajada, las firmas y la fecha. La imagen de un texto, si la tiene, es una miniatura de 56 px.
- En desarrollo, 8 de los 13 textos tienen imagen: en una tarjeta, los otros cinco quedarían con un hueco arriba.

**Alcance.** Como en el tablero:

- **La tarjeta de un texto.** Arriba, su imagen en 3:2, a una tinta, que toma su color al señalarla. Sin imagen, la tapa de la obra reseñada, de pie y entera sobre el papel, con su sombra. Sin ninguna de las dos, una frase del texto en la serif cursiva y en azul, con el grano de la hoja, sobre una superficie blanca con sombra. Debajo, la cejilla, el título, la bajada, la firma en la letra de lectura y, en una línea, los minutos y la fecha. Toda la tarjeta es el enlace del título; la cejilla y las firmas siguen siendo enlaces propios.
- **La frase.** El extracto autoral, si el texto lo tiene. Si no, la primera línea de una cita del cuerpo que no anuncie otra (que no termine en «:»), sin la coma o el punto y coma que la ataba a la siguiente. Sin cita, la primera oración del cuerpo. Hasta 150 letras, cortada en una palabra, con puntos suspensivos.
- **La cuartilla de un poema.** Sus primeros versos en una hoja blanca con la sombra plana de los objetos del sitio: hasta cinco, o 150 letras, con sus estrofas, su sangría y su sangría francesa; el verso que no cabe se corta en una palabra. Debajo, el título, la firma y la fecha, con «♫ con registro» si su registro está publicado.
- **«La obra».** «Poemas», con sus tres cuartillas de a tres, alineadas: los versos, el título y los datos empiezan a la misma altura en las tres. Debajo, «Textos», en una plana que abre a lo ancho con el último texto que tiene imagen, la imagen a la izquierda y el texto a la derecha, y sigue con los otros dos de a dos, por fecha. En el teléfono, todo en una columna.
- «Poemas» y «Textos» siguen siendo enlaces con su filete (D45), y «Todos los poemas →» y «Todos los textos →» siguen al final.

**Decisiones técnicas propuestas, para el veto del dueño.**

- Las parciales son `partials/_tarjeta.html` y `partials/_cuartilla.html`, y sus clases, `.tarjeta`, `.plana`, `.cuartilla` y `.cuartillas`: «ficha» ya nombra la página de una persona, de una actividad o de una publicación (`.ficha-medio`, `.ficha-texto`), y `.hoja`, la hoja de contactos de la tirada.
- Lo que lleva arriba la tarjeta (la imagen, la tapa o la frase) lo decide una etiqueta (`{% card_media %}`), con sus pruebas; la plantilla solo lo pinta. La frase se saca del cuerpo al pintar, sin columna nueva: el cuerpo ya llega con la lista, y la búsqueda se detiene en la primera cita o en el primer párrafo.
- La tapa es la de la primera obra reseñada con cubierta, en el orden en que se enlazaron. Llega con la lista: `Article.objects.for_card()` suma a `for_row()` una consulta para todas las tarjetas.
- Los versos de la cuartilla salen de un filtro nuevo (`opening_verses`), que comparte con los demás la lectura de las estrofas y el corte en una palabra, y se componen con `versos`, como en la página del poema.
- El orden de la plana, la tarjeta que abre y las que siguen, lo decide `build_obra()`, en Python.
- Los cortes son los de la hoja (`config/breakpoints.py`): la plana va de a dos desde 720 px; la tarjeta que abre pone su imagen al lado desde 900, y las cuartillas van de a dos desde 720 y de a tres desde 900. La maqueta cortaba en 760.
- Cada imagen nueva tiene su hueco en `{% sizes %}`: la de la tarjeta que abre, las de la plana y sus tapas.
- La cuartilla y la frase se suman a lo que puede ir en blanco (`BLANCO_PERMITIDO` en `tests/static/test_css_sistema.py`): son objetos sobre la página, como una cubierta. `_tarjeta.html` se suma a las plantillas con duotono: lleva la imagen de un texto en un listado.
- Lo que la portada deja de usar se quita: los versos de `_poem_card.html`, con el filtro `adelanto`, y el hueco `miniatura-obra`, el de la miniatura de un texto con los poemas al lado.

**Hecho cuando.**

- Por HTTP, en la portada: tres cuartillas, con cinco versos como mucho y sus estrofas, y una plana con tres tarjetas, la primera la del último texto con imagen. Una tarjeta sin imagen lleva la tapa de su obra reseñada y, sin tapa, la frase. Las firmas, en su orden; los títulos, con `data-titulo-viaja`; «♫ con registro», solo con el registro publicado, con su control.
- La frase y los versos, con una prueba de cada caso: el extracto; la cita que anuncia otra; la coma final; la primera oración; el corte en 150 letras; los cinco versos; el corte por letras; las estrofas y la sangría.
- La hoja cumple las invariantes del sistema (la escala, el blanco, el duotono, el movimiento y la tarjeta entera como enlace) y corta donde `config/breakpoints.py`.
- La prueba de humo, a 951 px y en el teléfono: las tres cuartillas alinean sus títulos; la tarjeta que abre lleva la imagen al lado a 951 y encima en el teléfono; cada imagen nueva pide con su `sizes` el ancho al que se pinta, y nada desborda.
- Capturas a 951 px y en el teléfono, en el informe.

**Al cerrarlo (2026-12-30, #442).**

- La obra va en cuartillas y en una plana, como en el tablero, con las parciales `_tarjeta.html` y `_cuartilla.html`, la etiqueta `{% card_media %}` y el filtro `opening_verses`. `for_card()` trae con cada lista lo que pintan: la obra cuesta las mismas consultas con tres piezas que con seis.
- Decisiones que no estaban en la ficha, para el veto del dueño:
  - La letra de la frase sube por pasos con el ancho de su recuadro: 16 px en el más angosto, 19 desde 250 px de ancho útil, 22 desde 290 y 26 desde 340. En el tablero iba siempre en 26, y así la frase más larga, de 150 letras, no cabe en una tarjeta angosta. A 951 px va en 26; en un teléfono de 390, en 22, y en uno de 320, en 16.
  - El interlineado de la frase es 1,22, como en el tablero, aunque no sea uno de los del sistema.
  - La tapa va en 5:7, como las cubiertas del catálogo, al 39 % del ancho de la tarjeta: una cubierta de otra proporción se recorta un poco.
  - La tapa es la de la primera obra reseñada que la tiene, por título, y no «en el orden en que se enlazaron», como decía la ficha: el puente entre un texto y sus obras no lleva posición, y la página del texto las enseña por título.
  - La regla que separa la cuarta cuartilla de las de arriba, para `/poemas/`, va en B174: la portada lleva tres, y la prueba de selectores no deja una regla que no pinta nada.
- Dos garantías van a sus archivos, porque la portada ya no comparte la parcial con el índice de poemas. Que la cuartilla no anuncie un registro inédito va a `test_poem_recording_visibility.py`, y que la frase llegue escapada, a `test_authored_html.py`.
- La prueba de humo suma dos comprobaciones:
  - la obra: las cuartillas alineadas y la tarjeta que abre, a 390, 720, 951 y 1366 px;
  - la frase más larga, barriendo la ventana de 2 en 2 px de 320 a 1600.

  «Toda la tarjeta lleva a su ficha» suma la tarjeta y la cuartilla de la portada. Seis mutaciones, todas vistas. `python3 tools/ci/checks.py --browser`, en verde salvo tres pasadas de la prueba de humo cortadas por un cambio de red (`net::ERR_NETWORK_CHANGED`), que repetidas pasan.
- Un hallazgo sin ticket, para que el dueño decida si va a uno. La prueba de humo falla con `net::ERR_NETWORK_CHANGED` cuando, mientras corre, se crea o se quita un contenedor en la máquina: Docker cambia la red y Chrome corta lo que cargaba. Pasó dos veces en este ticket:
  - en la corrida completa, al terminar el contenedor de pytest de la misma corrida, cuando la prueba de humo ya había empezado;
  - en una repetición, al arrancar el hook del final del turno del agente su `checks.py --fast`.

  `checks.py` ya reconoce otra corrida en marcha por el candado de su carpeta de registros, y el mensaje de la prueba de humo explica el error. Faltaría que la prueba de humo no se solape con lo que arranca o quita contenedores.
- Las capturas a 951 px y en el teléfono van en el informe al dueño, con su visto bueno asumido.

#### B173 · «La obra», primero

**Hallazgos:** fuera de la auditoría: pedido por el dueño, el 2026-12-30 · **Depende de:** B172 · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** D50, D40

**Qué pasa.** En la portada, la obra va después de la tirada de registros y de la próxima actividad. A 951 px, con los datos de desarrollo, empieza a unos 1936 px de alto, y su primer poema, a unos 2100.

**Alcance.** La obra pasa a ir justo después de la presentación del colectivo (la hoja). Los registros (o el poema destacado, cuando no hay registros destacados) y la próxima actividad bajan un lugar; lo demás sigue en su orden, y nada cambia dentro de cada sección.

**Decisiones técnicas propuestas, para el veto del dueño.**

- Solo se mueve el bloque en `site/home.html`. La prueba del orden de la portada suma la tirada y la próxima actividad, que hoy no mira.
- Lo que la hoja une a la presentación por estar a su lado (el aire entre bandas, el telón) se revisa con la obra en su lugar nuevo, y lo que dependía de la tirada se mueve con ella.

**Hecho cuando.**

- Por HTTP, el orden de la portada: la hoja, la obra, los registros, la próxima actividad, «Las voces», las publicaciones y el cierre; y, sin registros destacados, el poema destacado en lugar de los registros.
- La prueba de humo, a 951 px: el primer poema empieza antes de los 1500 px de alto, y el telón sigue subiendo como antes.
- Capturas a 951 px y en el teléfono, en el informe.

**Al cerrarlo (2026-12-30, #443).**

- La obra va justo después de la hoja: a 951 px empieza a 1212 px de alto, y su primer poema, a 1377. Solo se movió su bloque en `site/home.html`.
- Una decisión para el veto del dueño: la tirada lleva arriba el aire de `.home-block`, como las demás secciones (48 px a 951 y en el teléfono; desde 960 px de ancho crece con la ventana hasta 80 a 1600). Con los 24 px que tenía, el aire corto que le bastaba tras la hoja, «Registros» quedaba pegado a la banda de la obra. Abajo sigue con 24.
- Nada más dependía de que la tirada fuera junto a la hoja: el telón sigue igual, y ninguna regla de la hoja ni de las bandas mira qué bloque la sigue. La prueba de selectores pide la portada una vez más, sin integrantes ni poema destacado: es ahora el estado en que quedan seguidas la obra y el estante, y sin él la regla de dos bandas seguidas no casaba en ninguna página.
- La prueba del orden de la portada suma la tirada (o el poema destacado) y la próxima actividad. La prueba de humo suma una comprobación a 951 y a 390 px, con y sin «reducir movimiento»: la obra tras la hoja, el primer poema antes de los 1500 px a 951, el mismo aire arriba de cada bloque y el telón al bajar. Cinco mutaciones, todas vistas.
- Un hallazgo sin ticket, para que el dueño decida si va a uno. La prueba que mide que el hook del final del turno, sin cambios, termine en menos de un segundo (`tests/infra/test_agent_hooks.py`) falló en una corrida completa de `checks.py`: tardó 1,13 s con la máquina cargada por pytest. Sola pasa. Con un tope fijo, el resultado depende de cuán ocupada esté la máquina que la corre.
- Las capturas a 951 px y en el teléfono van en el informe al dueño, con su visto bueno asumido.

#### B174 · Las listas de textos y de poemas, con tarjetas y cuartillas

**Hallazgos:** fuera de la auditoría: pedido por el dueño, el 2026-12-30 · **Depende de:** B172 · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** D53

**Qué pasa.** `/textos/` y `/poemas/` son filas: la fecha, el título, la bajada o el primer verso, las firmas y, en un texto, una miniatura de 56 px. A 951 px, la primera página de `/textos/` mide unos 3043 px de alto.

**Alcance.**

- `/textos/`, con las tarjetas de la portada (B172): de a dos desde 720 px y de a tres desde 1100; en el teléfono, de a una. La frase de una tarjeta sin imagen ni tapa, un paso más grande que en la portada.
- `/poemas/`, con las cuartillas: de a dos desde 720 px y de a tres desde 900; en el teléfono, de a una.
- La paginación, el título y la presentación de cada índice siguen como están.
- Las secciones, las etiquetas y las páginas de una persona, una obra, una editorial o una colección siguen en filas.

**Decisiones técnicas propuestas, para el veto del dueño.**

- Las dos vistas piden lo que pintan las tarjetas (`for_card()` en los textos) y sus plantillas incluyen las parciales de B172. `_article_list.html` y `_poem_list.html` siguen para las demás listas.
- El título de cada tarjeta y de cada cuartilla es un `h2`, bajo el `h1` del índice.
- Las imágenes de la primera fila se cargan de inmediato y las demás, al acercarse.
- Los huecos nuevos en `{% sizes %}`: las tarjetas del índice y sus tapas.

**Hecho cuando.**

- Por HTTP: `/textos/` lleva tarjetas y `/poemas/`, cuartillas, con su `h2` y su `data-titulo-viaja`, y la paginación sigue; una sección y una etiqueta siguen en filas (el control).
- La prueba de humo: las columnas a 951, a 1100 y en el teléfono, nada desborda, y cada imagen pide con su `sizes` el ancho al que se pinta.
- Capturas de `/textos/` y de `/poemas/` a 951 px y en el teléfono, en el informe.

**Al cerrarlo (2026-12-30, #444).**

- `/textos/` va en las tarjetas de la portada: de a una en el teléfono, de a dos desde 720 px y de a tres desde 1100. `/poemas/`, en las cuartillas: de a una, de a dos desde 720 y de a tres desde 900. A 951 px, la primera página de `/textos/` mide 4551 px de alto, como preveía D53, y su primera fila empieza a 332 px, como en la maqueta.
- Una decisión para el veto del dueño: la frase de una tarjeta sin imagen ni tapa usa la escala de la portada (16, 19, 22 o 26 px, según su recuadro), no un paso más grande. La frase sube de tamaño mientras quepa entera en su recuadro, y en el índice las tarjetas no son más anchas que en la portada: 417 px a 951, y de 310 a 463 de a tres, entre 1100 y 1599. Para que las tres frases más largas de desarrollo quepan a 28,5 px, el paso siguiente, la tarjeta debería medir 432 px. Si la prefiere más grande, dos maneras: cortar la frase del índice en unas 130 letras (a 28,5 px cabría desde 408 px de tarjeta), o subir un paso solo las frases cortas.
- El realce de la sombra al señalar una tarjeta o una cuartilla, también en la portada, responde a un puntero que se posa y al teclado, y no al toque: en el teléfono, tocar una cuartilla la dejaba magenta al volver, y el paso a la página que abre empezaba con otra pantalla que la tocada. Lo vio la prueba de humo de los títulos que viajan, a 390 px.
- Bajo la cabeza del índice, la primera fila deja 40 px más de aire que en las otras rejillas (72 px bajo el filete; en `/integrantes/` y `/publicaciones/`, 32), como en la maqueta: sus recuadros blancos quedaban pegados al filete. Es lo único sin guarda automática: ninguna relación lo explica (en la maqueta, las filas de tarjetas van a 96 px una de otra), y lo pide el caso de la guía de pruebas manuales.
- `content/partials/_poem_list.html` se borró: solo la usaba `/poemas/` (la ficha decía que seguía para las demás listas). `_article_list.html` sigue en las listas de textos de las secciones, las etiquetas y las páginas de una persona, una obra, una editorial o un autor.
- Las imágenes de la primera fila (tres, las que lleva la fila más ancha) se cargan de inmediato; las demás, al acercarse. Las cuenta un filtro de las tarjetas, `in_first_row`, con las columnas que comparten la hoja y `{% sizes %}`.
- Las pruebas que miraban `/textos/` y `/poemas/` como filas vigilan lo mismo donde siguen las filas (una sección o una colección) y, si vale también para las tarjetas y las cuartillas, en los índices: las firmas en orden, el registro inédito, el libro, el primer verso escapado, un solo enlace por pieza y la tarjeta entera como enlace. Las dos de la letra de los títulos se extienden a las tarjetas y las cuartillas, que desde ahora llevan un `h2` en los índices y un `h3` en la portada.
- La prueba de humo suma la ventana de 1100 px y una comprobación de los índices a 390, 951 y 1100: las columnas, el mismo aire entre filas, las partes alineadas de las cuartillas y nada que desborde. Once mutaciones, todas vistas.
- Las capturas de `/textos/` y de `/poemas/` a 951 px, a 1100 y en el teléfono van en el informe al dueño, con su visto bueno asumido.

#### B175 · La portadilla de un texto

**Hallazgos:** fuera de la auditoría: pedido por el dueño, el 2026-12-30 · **Depende de:** — · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** D51

**Qué pasa.** La página de un texto es una sala de dos columnas desde 840 px. A la izquierda, en unos 300 px que acompañan al bajar, la cejilla, el título, la bajada, las firmas, los minutos y la fecha, la obra reseñada y las etiquetas; a la derecha, la imagen (527 px a 951) y el cuerpo. En el teléfono, todo va en una columna.

**Alcance.**

- **La portadilla**, en una columna de lectura centrada: la cejilla, el título a 44 px a 951 px, la bajada y, tras un filete, las firmas con sus retratos, los minutos y la fecha. Una reseña suma debajo la obra reseñada, con su tapa.
- **La imagen**, a todo el carril ancho, en 16:9, con su pie en la columna; en el teléfono, a sangre.
- **El cuerpo**, en la misma columna, con las etiquetas al final.
- Sin imagen, la portadilla queda tipográfica: el título grande sobre el papel.
- El título sigue siendo el destino del que viaja desde una lista (D44), y un título muy largo baja un paso y se divide con guion donde el navegador sabe.

**Decisiones técnicas propuestas, para el veto del dueño.**

- La columna mide `--medida`, la medida de lectura de todo el sitio, en la letra del cuerpo: 551 px a 951. La maqueta la escribía a mano en 600 px; con la medida del sitio, la línea del cuerpo queda en unas 58 letras de ancho, como en las demás páginas, y no se crea una segunda medida.
- La sala de dos columnas y la ancla que acompaña al bajar dejan de usarse en los textos; las reglas que solo la sirven se quitan en B176, cuando el poema también la deja.
- La imagen pide su tamaño a un hueco nuevo de `{% sizes %}`, el carril ancho, en lugar de `cubierta-texto`.

**Hecho cuando.**

- Por HTTP, en un texto con imagen, en una reseña y en uno sin imagen: la portadilla con la cejilla, el título con `data-titulo-llega`, la bajada, las firmas y la fecha; la obra reseñada, con su tapa, en la reseña; la imagen, entre la portadilla y el cuerpo; las etiquetas, después del cuerpo.
- La hoja: la columna toma `--medida`; la imagen, el carril ancho, y nada queda fijo al bajar en la página de un texto.
- La prueba de humo, a 951 px y en el teléfono: la portadilla y el cuerpo empiezan en el mismo borde; la imagen ocupa el carril ancho a 951 y llega a los bordes en el teléfono; la hoja que pasa (D44) y el título que viaja siguen.
- Capturas a 951 px y en el teléfono de un texto con imagen, de una reseña y de uno sin imagen, en el informe.

#### B176 · El poema al centro

**Hallazgos:** fuera de la auditoría: pedido por el dueño, el 2026-12-30 · **Depende de:** B175 · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** D52

**Qué pasa.** La página de un poema usa la misma sala de dos columnas: a la izquierda, el título, el epígrafe, la firma, la fecha y el registro, si lo tiene; a la derecha, los versos, a 19 px.

**Alcance.**

- El poema va en medio de la página, como en un libro: un bloque centrado, con los versos alineados a la izquierda, a 22 px, con su sangría y su sangría francesa, también en el teléfono.
- Arriba, el título grande, la firma, la fecha y «Escuchar», a la vista, si el poema tiene un registro publicado.
- El epígrafe, a la derecha, justo antes de los versos.
- Un poema de un libro sigue nombrando su libro en la cejilla.

**Decisiones técnicas propuestas, para el veto del dueño.**

- El bloque toma la misma columna que la portadilla de un texto (B175), con `--medida`.
- «Escuchar» es el enlace al registro que ya está en la página, con la forma de un botón; el reproductor, si el registro es de audio, sigue donde está.
- Con el poema fuera de la sala, sus reglas se quitan de la hoja (`.lectura-sala`, la ancla que acompaña al bajar y el corte `LECTURA_SALA`), con las pruebas que las vigilaban: las garantías que siguen valiendo (el título largo, la sangría francesa, nada fijo que tape la cabecera) se vigilan en la página nueva.

**Hecho cuando.**

- Por HTTP: el título con `data-titulo-llega`, la firma, «Escuchar» solo con el registro publicado (con su control), y el epígrafe antes de los versos.
- La hoja: los versos a `--t3` con sangría francesa, y ninguna regla de la sala que ya no se usa.
- La prueba de humo, a 951 px y en el teléfono: el bloque del poema queda centrado en la página, un verso largo sigue con sangría francesa, y la hoja que pasa y el título que viaja siguen.
- Capturas a 951 px y en el teléfono, con y sin registro, en el informe.

#### B177 · Quién escribe y Seguir leyendo, al final de un texto y de un poema

**Hallazgos:** fuera de la auditoría: pedido por el dueño, el 2026-12-30 · **Depende de:** B172, B175 y B176 · **Tamaño:** M · **Lanzamiento:** no · **Decisiones:** D51, D52, D44

**Qué pasa.** Al final de un texto o de un poema va un pie de enlaces de texto (`nav.pie-entidad`): el índice o el del libro, la sección o las colecciones, cada firma, el anterior y el siguiente. Las páginas de un registro, una actividad, una publicación o una persona usan el mismo pie.

**Alcance.** En un texto y en un poema, el pie deja su lugar a dos secciones:

- **Quién escribe.** De cada firma, en su orden: el retrato 4:5 con su sombra plana, el nombre (enlace a su página, si la tiene), su presentación corta, su poética en azul, entre comillas, y, si es del colectivo, su rol y desde cuándo está en él.
- **Seguir leyendo.** Tres tarjetas (B172), con su rótulo: la pieza anterior y la siguiente, con `rel="prev"` y `rel="next"` (la hoja pasa como hoy, D44), y una más: de un texto, de la misma sección o, si no tiene, de quien firma primero, o del índice; de un poema, de quien firma primero, o del índice. Un poema lleva cuartillas, y un texto, tarjetas; dentro de un libro, la vecina puede ser de la otra clase. Debajo, los enlaces al índice (o al del libro) y a la sección o a las colecciones.
- Las demás páginas conservan su pie.

**Decisiones técnicas propuestas, para el veto del dueño.**

- Los rótulos y los `rel` de las vecinas salen de lo que hoy arma el pie (`apps/site/templatetags/pie.py`): la parte del libro cuando cambia, el título con su libro cuando la vecina es de otro, y el índice del libro en lugar del de todos.
- Las vecinas y la tercera se piden con lo que pintan sus tarjetas, en una consulta por clase, y la tercera nunca repite la pieza, la anterior ni la siguiente.
- En la vista previa de un borrador, como hoy, los nombres van sin enlace.
- La prueba de humo sigue la hoja que pasa desde «Seguir leyendo» en lugar del pie.

**Hecho cuando.**

- Por HTTP: «Quién escribe» con las firmas en orden y sin enlace a quien no tiene página; las tres tarjetas, con sus rótulos y sus `rel`; la tercera, de la misma sección, de quien firma o del índice, sin repetir; dentro de un libro, el índice del libro y la parte; en la vista previa, sin enlaces; y el pie sigue en un registro (el control).
- Las pruebas de hoy del pie de un texto y de un poema (el orden de las firmas, el libro, la vista previa, las transiciones) siguen, sobre las secciones nuevas.
- La prueba de humo, a 951 px y en el teléfono: la hoja pasa desde «Texto siguiente» y «Poema anterior».
- Capturas del final de un texto y de un poema, a 951 px y en el teléfono, en el informe.

#### B178 · El pie, en una fila solo donde caben sus grupos

**Hallazgos:** fuera de la auditoría: visto al cerrar B174, el 2026-12-30 · **Depende de:** — · **Tamaño:** S · **Lanzamiento:** no · **Decisiones:** —

**Qué pasa.** Desde 1100 px de ancho, el pie del sitio va en una sola fila: la identidad, los cuatro grupos de enlaces y, a la derecha, el boletín con la línea legal debajo (`.site-foot > .wrap-wide`, en componentes.css). Los grupos van a la medida de su contenido y no caben en su columna hasta unos 1205 px: a 1100, el último («Seguir»: RSS y Podcast) se mete 53 px bajo el formulario del boletín; hacia 1160 deja de tocarlo, y hasta unos 1205 se sale de su columna. A 951 px y en el teléfono, el pie está bien. Se vio al medir `/textos/` a 1100 px, la ventana nueva de la prueba de humo; pasa en todas las páginas, también en `main`.

**Alcance.** El pie va en una fila solo desde un ancho en que sus cuatro grupos caben en su columna; antes, como a 951 px: la identidad y los grupos en una fila, y el boletín y lo legal en otra. Nada cambia a 951 px ni en el teléfono.

**Decisiones técnicas propuestas, para el veto del dueño.**

- La fila única del pie empieza en `ESTANTE_WIDE` (1400 px), el primer corte de la hoja por encima de los 1205 px en que caben los grupos, en lugar de un corte nuevo para el pie.
- La prueba de humo suma una comprobación que recorre el pie de 720 a 1600 px.

**Hecho cuando.**

- La prueba de humo, de 720 a 1600 px, de 10 en 10: ningún grupo del pie sale de su columna ni toca el boletín; su control, que desde 1400 px el pie va en una fila.
- Capturas del pie a 1100, 1200 y 1400 px, en el informe.

**Al cerrarlo (2026-12-30, #445).**

- El pie va en una sola fila desde 1400 px (`ESTANTE_WIDE`); más angosto, como a 951: la identidad y los grupos en una fila, y el boletín y la línea legal en otra. Los grupos caben al lado del boletín desde 1210 px. Antes, de 1100 a 1150 «Seguir» tocaba el boletín y la línea legal, y hasta 1200 se salía de su columna (93 px a 1100).
- La prueba de humo recorre el pie de 320 a 1600 px, de 10 en 10: ningún grupo sale de su columna ni toca otra pieza del pie. Su control es que a 1600 px el boletín va en la fila de los grupos; dónde empieza esa fila lo fija la prueba de las áreas del pie, que ahora toma `ESTANTE_WIDE` de `config/breakpoints.py`. Dos mutaciones, la fila única desde 1100 y desde 1200, vistas.
- Las capturas del pie a 951, 1100, 1200 y 1400 px, y las de antes a 1100 y 1200, van en el informe al dueño, con su visto bueno asumido.

## 4. Cobertura de los hallazgos

Cada hallazgo de la auditoría y los tickets que lo cierran. Un hallazgo queda cerrado cuando todos sus tickets lo están. Si un ticket cubre solo una parte, su ficha dice cuál.

- **Arquitectura y límites entre módulos (ARQ):** ARQ-1 → B45, B50 · ARQ-2 → B17 · ARQ-3 → B30, B45, B68 · ARQ-4 → B67 · ARQ-5 → B25, B66 · ARQ-6 → B02, B13, B38, B43, B67 · ARQ-7 → B07, B09, B78 · ARQ-8 → B67
- **Modelo de datos, migraciones e integridad (DAT):** DAT-1 → B19 · DAT-2 → B46 · DAT-3 → B50 · DAT-4 → B42 · DAT-5 → B25
- **Capa HTTP: vistas, URLs, formularios y consultas (WEB):** WEB-1 → B14, B15 · WEB-2 → B22 · WEB-3 → B50, B69 · WEB-4 → B70 · WEB-5 → B24 · WEB-6 → B24 · WEB-7 → B75 · WEB-8 → B29, B67, B75 · WEB-9 → B33, B38, B56
- **Plantillas, CSS y JavaScript (FRO):** FRO-1 → B26, B69 · FRO-2 → B53 · FRO-3 → B21 · FRO-4 → B72 · FRO-5 → B56, B70 · FRO-6 → B71 · FRO-7 → B23 · FRO-8 → B59 · FRO-9 → B73 · FRO-10 → B11, B74
- **Seguridad como propiedad del código (SEG):** SEG-1 → B49 · SEG-2 → B09, B78 · SEG-3 → B34, B38 · SEG-4 → B68 · SEG-5 → B27
- **Tareas en segundo plano, correo, caché y ciclo de vida de archivos (TAR):** TAR-1 → B09, B40 · TAR-2 → B43 · TAR-3 → B38 · TAR-4 → B31 · TAR-5 → B44, B45 · TAR-6 → B43 · TAR-7 → B27, B40 · TAR-8 → B36
- **Configuración, despliegue, CI y operación (OPE):** OPE-1 → B06 · OPE-2 → B57 · OPE-3 → B05 · OPE-4 → B41 · OPE-5 → B33 · OPE-6 → B27 · OPE-7 → B36 · OPE-8 → B05, B09, B30, B41, B78
- **Calidad y estrategia de la suite de pruebas (PRU):** PRU-1 → B12, B14 · PRU-2 → B02, B03, B11, B58 · PRU-3 → B45 · PRU-4 → B15 · PRU-5 → B60 · PRU-6 → B58 · PRU-7 → B79 · PRU-8 → B61 · PRU-9 → B61 · PRU-10 → B61
- **Mantenibilidad y salud del código Python (MAN):** MAN-1 → B02, B56, B57, B77 · MAN-2 → B47, B50, B56, B63, B66, B75
- **Huellas de código generado por agentes de IA (AGE):** AGE-1 → B10, B13 · AGE-2 → B15 · AGE-3 → B01, B02, B03, B09, B78 · AGE-4 → B17, B50, B56, B61, B64, B75, B76, B77
- **Rendimiento y eficiencia (REN):** REN-1 → B20, B50 · REN-2 → B52, B76 · REN-3 → B44 · REN-4 → B35 · REN-5 → B76 · REN-6 → B76 · REN-7 → B76 · REN-8 → B35
- **Manejo de errores, resiliencia y observabilidad (RES):** RES-1 → B08 · RES-2 → B04 · RES-3 → B30, B31 · RES-4 → B30 · RES-5 → B36 · RES-6 → B32 · RES-7 → B35 · RES-8 → B08, B43 · RES-9 → B32 · RES-10 → B47
- **Dominio editorial: flujo de estados, visibilidad, permisos y admin (DOM):** DOM-1 → B17 · DOM-2 → B16 · DOM-3 → B18 · DOM-4 → B37 · DOM-5 → B39 · DOM-6 → B48
- **Herramientas de desarrollo, datos de demostración y salud del repositorio (HER):** HER-1 → B07 · HER-2 → B07, B63 · HER-3 → B64 · HER-4 → B52 · HER-5 → B64 · HER-6 → B62 · HER-7 → B01, B62 · HER-8 → B01, B03, B41, B65
- **Auditorías complementarias: accesibilidad y permanencia de las URL (COM):** COM-1 → B28 · COM-2 → B55 · COM-3 → B51 · COM-4 → B54 · COM-5 → B28 · COM-6 → B29 · COM-7 → B54 · COM-8 → B28 · COM-9 → B28, B29 · COM-10 → B54 · COM-11 → B56 · COM-12 → B02, B28
- **Fuera de la auditoría:** la dirección rechazada en el log del worker, vista al cerrar la tanda 4 → B80 · la dirección del PDF que cambia con cada reemplazo, vista al cerrar B42 → B81 · el epígrafe fuera de la búsqueda → B82 · las notas ajenas que no dicen por qué no se pueden cambiar, vistas al cerrar B48 → B83 · TinyMCE 8 y su licencia (PR #233) → B84 · el recorte de la búsqueda a mitad de palabra, visto en B61 → B85 · las imágenes de otro sitio en el HTML de autor, decididas en B68 → B86 · los enlaces de YouTube que el patrón no reconocía, vistos en B68 → B87 · la cápsula abierta con el teclado que buscaba en 167 px, vista en B72 → B88 · los cuatro detalles a la vista de la ronda de vistos buenos → B89 · los enlaces de la vista previa que llevaban a un 404 → B90 · los avisos, los estados y los selectores del panel que se leían mal, y las notas editoriales que no caben a 951 px, vistos en B77 → B91 · el reproductor de YouTube que no cargaba tras el clic, visto en B78 → B92 · el filtro de redacción que falla abierto y las garantías sin prueba, vistos en B78 y B79 → B93 · los reintentos y los avisos del correo del boletín, vistos en B79 → B94 · los nombres internos y los textos de Django que quedan en el panel, vistos en B91 → B95 · lo que B79 vio en la suite y no le tocaba cambiar → B96 · lo que no cumple las reglas 1, 2, 6 y 9, visto en B78 y B79, la copia de los entornos del CI, vista en B93, y las dos tareas sin sus límites, vistas en B94 → B97 · lo que pide de más `sizes`, medido en B76, y los cabos de la copia de imágenes, vistos en B86 → B98 · los detalles de las herramientas, vistos en la tanda 7 → B99 · los dos huecos de la agenda y del dossier → B100 · los reproductores que las páginas legales no nombran → B101 · el icono y la tarjeta para compartir, todavía en Syne, vistos al registrar D39 → B102 · los handlers que escriben sin el filtro de redacción, vistos en B93 → B103 · el respaldo con las capacidades por defecto, visto en B93 → B104 · la nota del reproductor, que no lleva a la política de cookies, vista al cerrar B101 → B105 · el logo de las menciones en prensa, que no se pinta, visto en B97 → B106 · el título de la carátula que tapan el mando y la marca, visto en B105 → B107 · las herramientas de `tools/`, que ni ruff ni ESLint revisan en el CI, vistas en B99 → B108 · las cuentas que la editora no puede buscar y las ajenas que la autora lee en las listas, vistas en B95 → B109 · el registro con archivo y tipo «Video», que no suena en producción, visto en B96 → B110 · el cuadro de nota sin botón de la ficha de solo lectura y la fecha en inglés del «Histórico», vistos al probar el panel → B111 · la dirección que vuelve a ser editable al despublicar, vista al probar el panel → B112 · las propuestas que pierden su convocatoria sin aviso, vistas al probar el panel → B113 · los textos de Django que no concuerdan en género y número, vistos al probar el panel → B114 · la selección de las listas, en masculino, y las dos erratas de las confirmaciones de borrar, vistas al cerrar B114 → B115 · el algoritmo que django-ipware 9 declara obsoleto y la IP que puede salir de una cabecera del cliente, vistos en el PR #345 de Dependabot → B116 · la lista de claves que sentry-sdk 3 quita y lo que deja de llegar a Sentry, vistos en el PR #346 de Dependabot → B117 · las IPv6 que el bloqueo del panel cuenta una por una, vistas en B116 → B118 · los libros en el sitio, decididos por el dueño el 2026-12-16 (C38 a C48) → B119 a B125 · la guarda de los identificadores en el código, que no reconoce los de tres cifras, vista al armar la tanda 12 → B126 · las listas del panel que no caben a 951 px, vistas en B120 → B127 · la hoja del libro en el panel, que la prueba de selectores no revisa, vista en B127 → B128 · los números bajo los pliegos de la tirada, vistos por el dueño al probarla a mano → B129 · las palabras de los sellos del cierre, que se parten, vistas al probarlos a mano con el dueño → B130 · las publicaciones en que participa una persona, que su ficha calla, y el libro ajeno que enseña como suyo, vistos por el dueño en las fichas → B131 · el editor del panel, que habla inglés, visto al poner al día TinyMCE (#388) → B132 · los enlaces sin «https://», las fotos que se pierden sin aviso y el corrector apagado, en el mismo editor, vistos en B132 → B133 · el aviso de seguridad contra `ImageMath` de Pillow 13.0.0, aún sin versión que lo corrija, visto en el CI de B133 → B134 · la consulta del dueño sobre cómo maneja el proyecto los errores, el 2026-12-22 → B135 a B146 · el aviso crítico de npm que el CI calla, visto al explorarla → B147 · el aviso de seguridad contra sqlparse 0.6.0, visto en el CI de `main` al fusionar B141 → B148 · la guarda de las imágenes fijadas, que deja pasar una imagen sin digest, vista en B144 → B149 · siete pruebas de privacidad o de seguridad que pasarían con la garantía rota, vistas en B144 → B150 · los permisos de la autora sobre su pieza, que no se prueban por HTTP en cada estado, vistos en B144 → B151 · tres pruebas que copian a mano un dato que tiene su fuente, vistas en B144 → B152 · el nombre del adjunto de una propuesta en el log y en Sentry cuando su archivo no se puede borrar, visto en B146 → B153 · el aviso de las defensas apagadas, sin su código fuera de gunicorn, visto en B146 → B154 · las órdenes de Django de la guía de despliegue, con otra imagen y arrastrando el release, vistas en B146 → B155 · el 500 del panel con una imagen que no se pudo limpiar, visto en B146 → B156 · el reintento del alta que no envía el correo tras un encolado fallido, y el 500 del panel con el broker caído, vistos en B146 → B157 · el aviso del hook del final del turno, que se repite en cada turno, visto por el dueño en los avisos del final del turno → B158 · el archivo de un campo que no viaja, que la copia de desarrollo lleva igual al repositorio, visto en B152 → B159 · el disco lleno al reescribir una imagen, que da un 500 sin su código, y el registro que nombra un recurso que no se guardó, visto en B156 → B160 · la poda de los registros de checks.py, que borraba el de una corrida en marcha, y el enlace a node_modules de cada copia de trabajo, que contaba como un cambio, visto en B150 → B161 · el enlace anterior que deja de valer si el correo nuevo no se pudo encolar, visto en B157 → B162 · los nombres de archivo de cuatro registros de imágenes, vistos en B153 → B163 · los mensajes de la purga que no concuerdan en número, vistos en B153 → B164 · los almacenamientos que quedan cambiados tras su prueba y el orden del catálogo sin prueba, vistos en B153, y la fixture `other_author` repetida, vista en B151 → B165 · las transiciones toscas de una página a otra, vistas por el dueño al navegar entre textos y poemas → B166 · los títulos de sección de la portada, que no llevan a su página, vistos por el dueño → B167 · «Registros», con su cabecera propia y «Todos los registros →» al lado, visto por el dueño al aprobar B167 → B168 · las marcas de corte de los pliegos de la tirada, que el dueño vio feas al mirar «Registros» → B169 · el pliego de abajo que, sin las marcas de corte, no cambia al señalarlo, pedido por el dueño → B170 · el pliego de la tirada que salta de golpe a su lugar en la pila con dos pasos seguidos, visto al cerrar B170 → B171 · los textos de la portada y de sus listas, que el dueño vio como filas de una planilla, y la página de un texto y de un poema, vistos a partir de carcaj.cl → B172 a B177 · el último grupo de enlaces del pie, que entre 1100 y unos 1205 px de ancho queda bajo el boletín o se sale de su columna, visto al cerrar B174 → B178

## 5. Lo diferido

Lo que se decidió no hacer ahora está, con su motivo y cómo retomarlo, en §3 del registro de decisiones, bajo «De la auditoría de código (2026-10-28)»:

- la fiabilidad del envío masivo del boletín (TAR-1, punto 4);
- sacar los tokens del boletín de la ruta (RES-3);
- sustituir django-ratelimit antes de Django 6 (OPE-8);
- el segundo factor para el panel (SEG-3);
- la anonimización de una persona con obra publicada (DAT-2);
- Git LFS para los medios de desarrollo (HER-8);
- los subtítulos `.vtt` y las varias lecturas por poema (COM-3);
- autoheal y la división de `settings.py`, que no se harán (RES-6, OPE-2).

Siguen diferidos además: mover `SiteProfile` de app (ARQ-4, etapa 3), el «CD real» (OPE-4) y las anotaciones de tipo (MAN-1, punto 4).
