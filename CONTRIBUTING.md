# Contribuir a «Reseñas»

Sitio del colectivo de poesía: monolito **Django 5.2 + htmx + PostgreSQL + Celery/Redis**,
servido tras **Caddy** y dockerizado. Este documento resume cómo levantar el entorno,
las convenciones y el flujo de trabajo.

## Requisitos

- Docker y Docker Compose.
- (Opcional, recomendado) [pre-commit](https://pre-commit.com/) en el host.

## Puesta en marcha (desarrollo)

El `docker-compose.override.yml` se carga solo y monta el código con recarga en caliente.

```bash
docker compose up -d                                                  # release, web, worker, beat, db, redis
docker compose exec web python manage.py datos_de_desarrollo cargar   # la copia de desarrollo
docker compose exec web python manage.py createsuperuser
```

El sitio queda en <http://127.0.0.1:8000/> (solo escucha en 127.0.0.1). Cada `docker compose up`
corre antes el servicio `release` (`backend/release.sh`), que aplica las migraciones y sincroniza
los grupos; web, worker y beat esperan a que termine bien.

`datos_de_desarrollo cargar` es el único camino para poblar desarrollo: carga la copia de
`backend/datos_de_desarrollo/`, con la identidad del colectivo y las fechas corridas a hoy, sin
tocar lo que dejan las migraciones; en una base de desarrollo ya poblada no hace nada. Lo usan
también `tools/ux/preparar-entorno.sh`, que deja lista una máquina para trabajar sobre el diseño,
y el job `navegador` del CI. Las cuentas no viajan en la copia: las de los roles se crean en el
panel. Qué viaja, y cómo se cambia y se exporta la copia: «Los datos de desarrollo» en el README.

## Comandos habituales

Lo que corre el CI se corre en local con un comando, desde la raíz del repositorio:

```bash
python3 tools/ci/checks.py                # las partes de los jobs test, security y hygiene, y ESLint
python3 tools/ci/checks.py --browser      # suma la prueba de humo y la de contraste, con su sitio
python3 tools/ci/checks.py --full         # suma la imagen de producción y trivy
python3 tools/ci/checks.py --fast         # en segundos, lo que se puede de los archivos cambiados
python3 tools/ci/checks.py --only bandit  # una parte sola (se repite: --only ruff --only pytest)
python3 tools/ci/checks.py --only humo --solo "tirada"  # de la prueba de humo, solo esas
python3 tools/ci/checks.py --stop         # baja el proyecto de Compose de los chequeos
```

Corre en partes paralelas, en la imagen de desarrollo (`resenas-app:dev`) con el árbol montado en
solo lectura, y contra una base y un Redis propios: el proyecto de Compose `resenas-checks`, de
`tools/ci/checks.compose.yml`. No toca la base de desarrollo ni lee el `.env`. Así ve también las
pruebas que leen archivos de la raíz, que en el contenedor `web` se saltan, y crea la base de
pruebas cada vez, como el CI. Funciona igual desde una copia de `git worktree`.

Al final dice qué quedó en rojo: qué protege, las primeras líneas del error, cómo se arregla y la
orden que repite esa parte sola; si falló la prueba de humo, la que repite solo las comprobaciones
que fallaron. El registro entero de cada parte queda en
`~/.cache/resenas-checks/registros/`, con el de las últimas diez corridas y el de las que siguen en
marcha, que ninguna otra borra. Sale con 0 si todo está en verde, con 1 si algo falló y con 2 si no
pudo comprobar (Docker apagado, la imagen sin construir), y entonces dice qué falta. Si el árbol
cambia mientras corre, no da el resultado por bueno. pip-audit, pre-commit, gitleaks y trivy se
instalan en las versiones de `tools/ci/versions.env`, también en `~/.cache/resenas-checks/`, y los
binarios se verifican con su suma. Al final nombra lo que no corrió y da la orden que ensaya el
arranque de producción y el respaldo.

El arranque de producción tras Caddy (job `prod-runtime`) y el respaldo (job `backup-restore`) se
ensayan en local, con sus pasos tal como están en `.github/workflows/ci.yml`:

```bash
python3 tools/ci/run_step.py prod-runtime                          # el job entero
python3 tools/ci/run_step.py prod-runtime "Cabeceras defensivas"   # un paso: basta un trozo del nombre
python3 tools/ci/run_step.py backup-restore
python3 tools/ci/run_step.py --lista                               # los pasos de cada job
python3 tools/ci/run_step.py --desarmar                            # baja lo suyo, y nada más
```

Cada corrida empieza de cero, como un runner nuevo: copia el árbol, con lo que no tiene commit, a
`~/.cache/resenas-run-step/` y corre cada `run:` con `bash -e`. Con un paso nombrado, antes corren
los que preparan el job. Todo va en su propio proyecto de Compose, `resenas-ensayo`, con los
puertos de `ci/prod.env` solo en 127.0.0.1. Antes de correr le pregunta a Compose qué proyecto
usarían los pasos y se niega si no es ese: `ci/prod.env` trae `resenas`, el del sitio de
desarrollo, y un `down -v` de un paso borraría su base. Al terminar deja el proyecto arriba, para
mirarlo, y `--desarmar` lo baja tras comprobar que lo que borra es suyo. En el CI, cada anotación
de esos dos jobs termina con la orden que repite su paso.

Mientras se trabaja, cada orden corre también, una por una, dentro del contenedor `web`:

```bash
docker compose exec web pytest                                   # tests
docker compose exec web ruff check .                             # lint
docker compose exec web ruff format .                            # formato
docker compose exec web python manage.py makemigrations --check --dry-run   # sin drift
docker compose exec web python manage.py check                  # chequeos del framework
docker compose exec web lint-imports --no-cache                  # aristas entre apps
docker compose exec web python manage.py generate_image_derivatives  # derivados srcset
```

`pytest.ini` reutiliza la base de pruebas de una corrida a la otra (`--reuse-db`). Es más rápido,
pero no vuelve a aplicar las migraciones, y así esconde lo que siembran. Tras cambiar una migración
o lo que una migración siembra, la suite se corre con `--create-db`:
`docker compose exec web pytest --create-db`. `tools/ci/checks.py` la crea siempre, como el CI.

Las guardas de bandit y de pip-audit son los guiones de `tools/ci/` que corre el CI, y ven la
raíz del repositorio, que el contenedor `web` no ve: `python3 tools/ci/checks.py --only bandit` y
`--only pip-audit` los corren en la imagen de desarrollo.

> El contenedor de desarrollo corre como root: si un comando genera archivos (p. ej.
> migraciones), ajusta la propiedad con
> `docker compose exec web chown -R 1000:1000 /app/apps /app/tests`.

## Dependencias (lockfiles con hashes)

Las dependencias se declaran con rangos en `backend/requirements.in` (runtime) y
`backend/requirements-dev.in` (dev/test), y se **compilan** a lockfiles fijados con
hashes (`requirements.txt` / `requirements-dev.txt`). Tras editar un `.in`:

```bash
docker compose exec web bash -c 'cd /app && \
  python -m piptools compile --generate-hashes --strip-extras -o requirements.txt requirements.in && \
  python -m piptools compile --generate-hashes --strip-extras --allow-unsafe \
    -o requirements-dev.txt requirements-dev.in'
docker compose build && docker compose up -d   # reconstruye con --require-hashes
```

pip-tools y bandit están en el lockfile de desarrollo, así que la imagen de `web` los trae. pip
entra en él con pip-tools (`--allow-unsafe` lo fija), y el Dockerfile y el CI fijan la misma
versión: una prueba comprueba que coincidan. Para subirlo se cambia en los tres; en el lockfile,
añadiendo `-P pip==<versión>` a la segunda orden. release, web, worker y beat usan una sola
imagen (`resenas-app:dev` en desarrollo): al reconstruirla se actualizan los cuatro.

Commitea el `.in` y el `.txt` juntos. Dependabot recompila estos lockfiles
automáticamente (Django se mantiene en la línea 5.2 LTS).

Una dependencia que llega con otra no va en los `.in`. Se reconoce porque, en el lockfile, su
«# via» nombra otro paquete: sqlparse, por ejemplo, llega con Django. Para subirla, por ejemplo
porque pip-audit marca la versión fijada, se añade `-P paquete==versión` a las dos órdenes, y solo
cambia esa línea de cada lockfile.

## pre-commit

```bash
pip install pre-commit
pre-commit install            # instala el gancho de git
pre-commit run --all-files    # opcional: corre los hooks sobre todo el repo
```

El gancho de ruff usa el ruff instalado, el del lockfile de desarrollo: pre-commit tiene que
correr donde esté instalado `backend/requirements-dev.txt`. En los guiones de Python de `tools/`,
ruff lee `tools/ruff.toml`, que extiende la configuración de `backend/pyproject.toml`: las mismas
reglas y el mismo ancho, 100. Además de ruff y gitleaks, los ganchos revisan la higiene de los
archivos (espacios, YAML y archivos de más de 2 MB), la sintaxis de los guiones de
`backend/static/js/` (`node --check`), los identificadores de decisión en el código y las
pruebas nuevas sin docstring. El CI los corre todos en el job `hygiene`, salvo ruff y gitleaks,
que tienen sus propios jobs. `tools/ci/checks.py` los corre igual, con un pre-commit propio en
`~/.cache/resenas-checks/`, sin instalarlo. Los dos recuentos se corren también solos, con
`python3 tools/ci/decision_refs.py` y `python3 tools/ci/docstrings.py`. Sus líneas base
(`tools/ci/decision_refs_baseline.json` y `tools/ci/docstrings_baseline.json`) solo pueden bajar:
tras quitar un identificador o escribir un docstring, se bajan con `--update`.

## Flujo de trabajo

1. **Una rama por cambio.** Cada cambio es un ticket de [docs/backlog-codigo.md](docs/backlog-codigo.md),
   o un pedido del dueño, en su propia rama desde `main`, en kebab-case descriptivo:
   `git switch -c <rama>`.
2. **El cambio y sus pruebas.** Las pruebas comprueban comportamiento (ver «Reglas del código»).
3. **Todo en verde:** `python3 tools/ci/checks.py`, desde la raíz del repositorio («Comandos
   habituales»), y con `--browser` si el cambio toca guiones, estilos o plantillas. Corre lo que
   corre el CI: ruff (también en `tools/`), las aristas entre apps, las migraciones y su ida y
   vuelta, la suite con su cobertura, `check --deploy`, pip-audit, bandit, gitleaks, la higiene
   de pre-commit, ESLint y los avisos de seguridad de las herramientas de Node (npm audit).
4. **Commit.** Cada archivo se añade por su nombre, nunca una carpeta entera: en `docs/` hay un
   documento personal que no es del repositorio. Mensaje: `rama: qué cambia (Bxx)`, y en el
   cuerpo, el porqué del cambio, que es lo que no va en los comentarios del código.
5. **Pull Request** contra `main`, titulado `rama — qué cambia (Bxx)`, con la lista de
   [.github/pull_request_template.md](.github/pull_request_template.md) en el cuerpo. El CI corre
   ruff, `pip-audit` (bloqueante), migraciones, tests con cobertura (`--cov-fail-under=80`),
   `check --deploy`, gitleaks, bandit y, en el job `navegador`, ESLint, la prueba de humo y el
   contraste con axe, en navegador.
   El arranque de producción tras Caddy (job `prod-runtime`) y el respaldo (job `backup-restore`)
   no los corre `checks.py`: si el cambio los toca, `tools/ci/run_step.py` los ensaya en local
   («Comandos habituales»). El PR está listo cuando el CI está en verde, no cuando pasan las
   pruebas locales. Tras cada push, `python3 tools/ci/watch.py <sha>` espera el CI de ese commit y, si
   falla, trae de cada job en rojo sus anotaciones (el archivo, la línea y qué falló) y las últimas
   líneas del paso que falló. Las mismas anotaciones salen en la portada del run y junto al código
   del PR: las dejan ruff, pytest, pip-audit, bandit, la guarda de identificadores, ESLint, la
   prueba de humo, la de contraste y cada paso de los jobs de producción.
6. **Lo visual.** Si el cambio se ve, el dueño lo revisa antes de fusionar: a 951 px, que es su
   ventana, y en el teléfono, con alternativas si hay más de una manera.
7. **Fusión** con commit de fusión (no squash) y se borra la rama. En el mismo PR se actualizan
   «Estado» y el avance del backlog.

## Reglas del código

`CLAUDE.md` las resume para los agentes; aquí va cada una con un ejemplo del propio código.
Algunas describen el destino del backlog: mientras su ticket no esté hecho, se sigue el patrón
vigente más cercano y no se agrava la deuda.

1. **Dónde va cada cosa.**
   - Las consultas reutilizables son métodos de QuerySet.
   - Los cambios de estado, servicios (`services.py`, `workflow.py`).
   - Los cálculos visuales, templatetags.
   - Las señales, `signals.py`, conectado desde `ready()`.
   - Lo transversal: la infraestructura, `config/`; lo que pinta el sitio entero (portada,
     búsqueda, pie de las fichas, sitemaps), `apps/site/`.
   - Las parciales que pintan varias apps, `templates/partials/`; la de una sola, en la carpeta
     de su app (`tests/site/test_partial_folders.py`).
   - Cada parcial dice en su cabecera qué recibe, en un bloque «Parámetros» que marca lo
     obligatorio, y se incluye con `only` y sus parámetros por nombre, también lo que da un
     procesador de contexto: `partials/_mapa.html` declara `mapa`, `site_profile` y
     `redes_del_colectivo`, y `base.html` se los pasa. Un parámetro opcional se lee con
     `{% if %}` o `{% firstof %}`, nunca con `|default`, que con `string_if_invalid` hace fallar
     la suite (`tests/site/test_partial_contracts.py`).
   - Las apps se importan solo por las aristas de hoy: `lint-imports --no-cache` (el contrato, en
     `backend/pyproject.toml`) falla ante un import nuevo entre dos apps que no se importaban. Lo
     que dos apps comparten va en `config/` o en `apps/site/`; una arista nueva en
     `ignored_imports` afloja la guarda, y el PR dice por qué.

   Bien: `perform_transition` (`apps/content/workflow.py`) concentra los cambios de estado
   editorial, con su bloqueo y su bitácora. Mal: una vista que cambia el estado y guarda por su
   cuenta, sin el bloqueo ni la bitácora.
2. **Lo publicable.** La regla de visibilidad vive en el QuerySet de cada modelo
   (`config/publishing.py`). Las vistas, el sitemap y los feeds piden `Modelo.objects.published()`,
   también desde las relaciones (`member.events.published()`), y no escriben el filtro a mano:
   `tests/config/test_published_querysets.py` lo vigila. Toda relación hacia algo publicable la
   respeta. Bien: `Poem.published_recording` (`apps/content/models.py`) devuelve el registro solo
   si está publicado. Mal: un `.filter(published=True)` en una vista.
3. **Un dato, una fuente.** Si un valor debe coincidir en varias capas, se decide en un lugar y
   viaja: atributos `data-`, propiedades CSS, `reverse()`. Si no se puede, una prueba de la
   relación entre la fuente y la copia. Mal: los `sizes` de las imágenes copian a mano el ancho que
   les da la hoja, y solo los de la obra de la portada, la tapa del estante y el mosaico de fotos
   tienen una prueba que los ate a ella: el retrato de «Las voces» pide 210 px y a 951 px se pinta a
   114. Bien: cuántos retratos se ven en «Las voces» lo dice `A_LA_VISTA` (`apps/site/portada.py`),
   que llega a `integrantes.js` en atributos `data-` con el corte del teléfono, y la hoja no lo
   repite; los cortes tienen nombre en `config/breakpoints.py`, y como un `@media` no lee
   variables, `tests/static/test_shared_values.py` exige que la hoja corte donde dice ese módulo. Y
   las rutas se resuelven con `{% url %}` y `reverse()` en todo el sitio, y la dirección de cada
   pieza sale de su `get_absolute_url`, que `tests/config/test_get_absolute_url.py` exige a todo
   modelo con ficha.
4. **Idioma.** Los identificadores nuevos de Python y de JavaScript van en inglés. En castellano
   van los textos visibles y el vocabulario del diseño: clases CSS y nombres de componentes
   (tirada, estante, pliego, cápsula), que se usan tal cual también dentro de nombres en inglés,
   como `tirada_items`. Lo existente no se renombra, salvo los nombres trampa que lista el backlog.
5. **Comentarios.** Dicen qué hace el código hoy y qué restricción lo explica. Bien: el comentario
   de `FEEDS` (`apps/site/feeds.py`) explica por qué basta una instancia de cada feed para todos
   los hilos de gunicorn: los feeds no guardan nada de la petición. Mal: los comentarios que
   cuentan qué se hizo en cada sesión o citan una decisión o un ticket («D23», «paso 18»): esa
   historia va en el commit, y el CI falla si un archivo suma identificadores de esos
   (`tools/ci/decision_refs.py`). Una garantía de seguridad o de privacidad se escribe como
   prueba, no como comentario, y esa prueba dice en su docstring qué protege: en los archivos de
   `tools/ci/docstrings_guarantees.txt`, `tools/ci/docstrings.py` lo exige sin línea base. Un
   archivo nuevo de garantías se suma a esa lista.
6. **Errores.** Nada de `except Exception: return` sin registro: lo esperado, `logger.warning`
   sin traza; lo inesperado, `logger.exception`. Los controles de privacidad fallan cerrados, y un
   proceso solo declara éxito cuando lo verificó. Mal: en `infra/backup/backup.sh`,
   `tar … 2>/dev/null || echo "(media vacío)"` convierte cualquier fallo en «vacío», y el respaldo
   informa éxito.

   Cada aviso o error lleva un código estable en `extra={"event": …}`, registrado en
   `config/events.py` con su nivel y una línea que dice qué pasó: el texto del mensaje puede
   cambiar sin romper una búsqueda en el registro o en Sentry. El registro de desarrollo lo enseña
   entre corchetes, el JSON como campo `event`, y Sentry como etiqueta. Bien: en
   `apps/site/views.py`, `logger.exception("La búsqueda no pudo consultar la base",
   extra={"event": "site.search_failed"})`. `tests/config/test_events.py` rechaza una llamada sin
   código, o con uno que no está registrado.

   Un mensaje de error que escribe el proyecto (un chequeo de Django, un guion, una guarda del CI,
   el mensaje de una prueba) dice qué falló y dónde, qué protege y cómo se arregla. Si el arreglo
   afloja una guarda (una línea base, una excepción, un `nosec`, el valor esperado de una prueba),
   el mensaje lo dice y pide el motivo; si la guarda es de seguridad o de privacidad, se le
   pregunta al dueño. Bien: `content.E001` (`apps/content/checks.py`) dice qué página legal falta,
   que el pie y los formularios enlazan a ella y la orden que la crea con su texto vigente, y su
   prueba corre esa misma orden. Mal: un guion que termina en «FALLO» a secas, y obliga a leer su
   código para saber qué arreglar.
7. **Lo que sale del sistema.** Exportaciones, logs, Sentry y archivos servidos llevan listas
   blancas por fila y por campo, y a las tareas se les pasan identificadores, no datos personales.
   Bien: `datos_de_desarrollo exportar` declara qué filas y qué campos de cada modelo viajan, y un
   campo nuevo sin clasificar hace fallar la exportación hasta que alguien decide si es público.
8. **URL públicas.** Son permanentes: renombrar una ruta exige dejar la vieja con
   `RedirectView(permanent=True)`; el slug de lo publicado no se cambia, y el GUID de un ítem de
   feed, nunca. Antes del lanzamiento, `dosieres/` pasó a `colecciones/` sin redirección y no costó
   nada. Después, el mismo cambio rompería los enlaces de la prensa, de los dossiers enviados y de
   los lectores de feeds.
9. **Tareas y migraciones.**
   - Cada tarea declara sus límites de tiempo, su política de reintento y si es idempotente, y se
     encola con `delay_on_commit`.
   - Toda migración de datos usa `apps.get_model` y lleva su prueba, con el fixture `migrate`
     (`conftest.py`): la ida con los modelos de la migración anterior y, si existe, la vuelta.
   - Los cambios de esquema van en dos pasos (primero añadir, después quitar), para que el código
     anterior siga funcionando mientras se despliega. Hasta el lanzamiento pueden ir en uno (C30).
   - Los permisos de un modelo nuevo se reparten a los roles de forma explícita, en la matriz de
     `apps/people/roles.py`: `tests/people/test_roles.py` falla si un modelo queda sin clasificar.

   Bien: `publish_due_items` (`apps/content/tasks.py`) es idempotente ante un doble beat o un
   reintento.
10. **Pruebas.** Comprueban lo que ve o hace una persona.
    - Un `.css` o un `.js` solo se lee para afirmar una invariante. La hoja se lee con
      `tests/css.py`, que da cada regla con su contexto (`@media`, `@supports`, `@container`):
      se busca por contexto y selector, nunca cortando el texto.
    - Toda prueba de «no aparece» lleva un control positivo en la misma respuesta.
    - Los permisos se prueban por HTTP, con los grupos reales.
    - Cada prueba dice en su docstring qué vigila y por qué importa. `tools/ci/docstrings.py`, en
      pre-commit, lo exige a las pruebas nuevas; las que ya estaban sin él lo ganan cuando se tocan.

    Bien: `tests/static/test_contraste_paleta.py` calcula el contraste desde los tokens. Mal:
    afirmar que la hoja contiene `repeat(5, minmax(0, 1fr))`, porque un cambio cosmético la rompe y
    una regresión real la pasa. Si una prueba falla tras un cambio de diseño, no se copia el valor
    nuevo sin preguntarse qué vigilaba: su docstring lo dice. Bien:
    `test_a_warning_from_bandit_fails_even_when_bandit_passes`, en `tests/infra/test_ci_guards.py`,
    dice qué comprueba y qué problema callaría el `nosec` si la guarda se rompiera.
11. **Herramientas de desarrollo.** No viven en las apps de producción ni se protegen con
    `--force`, y hay un solo camino para poblar desarrollo. Bien: los comandos de desarrollo
    viven en `apps/devtools`, que solo se instala con `DEBUG` o `DJANGO_DEV_TOOLS=1` y no entra en
    la imagen de producción, y heredan de `DevelopmentCommand` (`apps/devtools/management/base.py`),
    cuya guarda exige DEBUG y un entorno que no se declare de producción, sin opción que la salte.
    Y toda base de desarrollo se puebla con `datos_de_desarrollo cargar`, también la del guion de
    preparación y la del CI; la identidad del colectivo vive en `apps/devtools/identity.py` y qué
    es un marcador lo decide `is_placeholder` (`apps/devtools/placeholders.py`). Mal: una siembra
    aparte que deja una base distinta de la copia, o que repite la identidad con otros valores.

## Documentación relacionada

- Despliegue: [docs/despliegue.md](docs/despliegue.md)
- Respaldos: [docs/respaldos.md](docs/respaldos.md)
- Errores de operación, qué significa cada código y qué hacer: [docs/errores.md](docs/errores.md)
- Auditoría de código y su backlog: [docs/auditoria-codigo.md](docs/auditoria-codigo.md) y
  [docs/backlog-codigo.md](docs/backlog-codigo.md)
- Decisiones y diferidos, con su porqué: [docs/deferidos-y-decisiones.md](docs/deferidos-y-decisiones.md)
