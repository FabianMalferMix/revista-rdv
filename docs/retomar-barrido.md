# Cómo retomar el barrido manual (traspaso entre equipos)

Estado a **2026-12-21**. Este documento existe para poder continuar el barrido de
`guia-pruebas-manuales.md` en otra máquina sin releer el historial.

---

## 0. Antes de cambiar de equipo

**Sube los commits pendientes.** El trabajo del barrido vive en `main`, y lo que no esté
empujado se queda en la máquina vieja:

```bash
git log --oneline origin/main..main    # ¿cuántos faltan?
git push origin main
```

Comprueba después que **CI sale verde** en la pestaña Actions (siete jobs). Si no tienes
`gh` instalado, míralo en el navegador.

---

## 1. Dónde vamos

**El barrido se completó el 2026-09-02: 104 de 104 casillas.** La última era un límite
conocido del §4 (un ZIP renombrado a `.docx` pasaba como manuscrito), y la cerró
`fix-firma-zip`. El barrido produjo además varios lotes de código por fallos que ninguna
prueba automática podía ver, entre ellos `admin-acciones-por-rol`, `fix-dimensiones-nulas`,
`feed-identidad-del-sitio` y el propio `fix-firma-zip`.

**Después, el rediseño UX/UI** (25 pasos, del 2026-10-08 al 2026-10-14; su plan sigue en git:
`git show 38fdf03:docs/plan-ejecucion-ux.md`) cambió el sitio público, y la tanda 12 sumó
§5.5 (los libros) y §5.6 (las listas del panel). El 2026-12-21, las publicaciones en la ficha
de cada persona (B131) sumaron cuatro casos en §1.3 y cambiaron uno de §5.5. El editor del
panel sumó nueve en §5.7 (B132 y B133), y el paso de una lectura a otra (B166), uno en §1.2, que
el dueño comprobó en Chrome el 2026-12-24. La guía tiene ahora **165 casillas, y 164 están
comprobadas**: queda sin marcar «Botón derecho sobre esa palabra», en §5.7.

**El 2026-12-17 se comprobaron 45** con un navegador automático (Playwright, con el Chrome del
sistema), a 951 px y a 390 px, en una copia aislada de la base de desarrollo: otra base, su
propio Redis y su propio worker, y la web en `127.0.0.1:8001`. Las 45 coincidieron con la
guía; donde su redacción no describía lo que hay, se corrigió la redacción. Las capturas y los
guiones quedaron en `tools/ux/out/guia-pruebas-manuales/`, que no viaja con el repositorio.

**Las otras 6**, las que piden la mirada del dueño, las comprobó él el mismo día, guiado paso a
paso: a 951 px, con «reducir movimiento» activado en el sistema y en el teléfono (el modo
dispositivo de Chrome, porque el desarrollo solo escucha en el propio equipo). Coincidieron las
seis, y dejaron dos tickets: B129, porque los números bajo los pliegos de la tirada no le sirven
a quien navega, y B130, porque las palabras grandes de los sellos del cierre no caben y se
cortan.

**Los cinco de B131** se recorrieron frase por frase con el mismo navegador automático, a 951 px
y a 390 px, sobre los datos de desarrollo; «Libro de prueba», el libro de §5.5, dentro de una
transacción que se deshizo.

| Bloque | Estado |
|---|---|
| §1 Sitio público | completo; los seis casos visuales, comprobados por el dueño, con lo que dejaron (B129 y B130) en el backlog |
| §2 Buscador | completo |
| §3 a §11 | completos, salvo «Botón derecho sobre esa palabra» (§5.7), sin marcar |

**Lo siguiente:** el barrido está completo. Lo que dejó, B129 y B130, está en
`docs/backlog-codigo.md`. La verificación medida del rediseño sigue en git:
`git show 38fdf03:docs/auditoria-ux-ui-verificacion.md`.

---

## 2. Lo que NO viaja con el repositorio

Al clonar en la máquina nueva faltará todo esto:

**`.env`** (ignorado por git). Créalo desde la plantilla:

```bash
cp .env.example .env
```

**Los volúmenes de Docker.** Se pierden la base de datos, los medios subidos y —esto
importa— la **bitácora editorial** que construimos en §5, con las ocho transiciones de
«Antología del margen»: la copia de desarrollo no la lleva. Para repoblar (el release migra y
reparte los grupos al levantar):

```bash
docker compose up -d
docker compose exec web python manage.py datos_de_desarrollo cargar
```

**Las credenciales.** Las cuentas no viajan con la copia. El superusuario hazlo tú, y las de los
roles (`editor`, `autor`), desde el panel:

```bash
docker compose exec web python manage.py createsuperuser
```

**Los archivos de prueba** de §4 y §6. Se regeneran; su receta está en los commits
`d825f8c` (envíos) y `f91935c` (medios). Hacen falta solo si repites esos bloques.

**El `MARCADOR.txt` de `private_media`.** Es un archivo puesto a mano
(`MARCADOR-RESPALDO-lote1`) que sirve para comprobar que el respaldo incluye el
directorio privado. Recréalo antes de §10:

```bash
docker compose exec web sh -c 'echo MARCADOR-RESPALDO-lote1 > /app/private_media/MARCADOR.txt'
```

---

## 3. La vista previa de producción (`:8090`)

§8, §10 y parte de §11 necesitan Caddy y `DEBUG=0`, que el entorno de desarrollo no tiene
(sus cinco contenedores son web, worker, beat, db y redis: **sin proxy**).

> **Usa mejor la receta del §11 de la guía** («Recrear la vista previa de producción»),
> que es más limpia que lo de abajo: con `env_file: !override [...]` el fichero de
> desarrollo se **sustituye** en vez de fusionarse, así que no hay que ir reponiendo
> variables una a una. Comprobado: con `!override`, `CELERY_BROKER_URL` desaparece del
> servicio y `settings.py` la calcula con la contraseña. Aplícalo a **web, worker y beat**:
> si se deja fuera al worker, este conserva el broker sin autenticar.
>
> Lo de abajo se conserva porque es lo que se usó de hecho durante §8 y §10, y describe
> qué variables acaban haciendo falta.

La configuración vive **fuera del repositorio** y hay que recrearla. Guárdala en
`~/.local/share/resenas-prodlocal/override.yml` (no en `/tmp`, que se limpia):

> **Los puertos NO van en el override.** Las listas `ports` se **suman** entre ficheros
> compose en vez de sustituirse, así que declarar `8090:80` deja también el `80:80` de
> `docker-compose.prod.yml` y el proxy no arranca («address already in use»). `prod.yml`
> ya los parametriza: pásalos como variables, `PROXY_HTTP_PORT=127.0.0.1:8090` y
> `PROXY_HTTPS_PORT=127.0.0.1:8443`, que los abren solo en el propio equipo.

```yaml
# Los valores de producción van en un ancla y los reciben release, web, worker y beat. Si
# faltaran en alguno, ese servicio arrancaría con los de desarrollo (.env) y DEBUG=0, y
# settings.py lo detendría; sin ellos en release, no arranca nada.
x-entorno-prod-local: &entorno-prod-local
  DJANGO_DEBUG: "0"
  DJANGO_SECRET_KEY: local-prod-demo-9f3Kx7mQ2vLpZ4wR8nT3bY6cF1jH5dG0sA2eU7oI4aN
  DJANGO_ALLOWED_HOSTS: localhost,127.0.0.1
  DJANGO_CSRF_TRUSTED_ORIGINS: https://localhost
  DJANGO_SECURE_SSL_REDIRECT: "0"
  DJANGO_HSTS_SECONDS: "0"
  POSTGRES_PASSWORD: local-prod-demo-db-password
  REDIS_PASSWORD: local-prod-demo-redis-password
  # El compose base carga env_file: .env (DESARROLLO), que fija estas dos SIN
  # credenciales y pisa las que settings.py construye a partir de REDIS_PASSWORD.
  # Sin reponerlas, /readyz/ responde 503 con broker:false aunque Redis esté sano.
  # No es un defecto del proyecto: .env.prod.example no las define a propósito.
  CELERY_BROKER_URL: redis://:local-prod-demo-redis-password@redis:6379/0
  CELERY_RESULT_BACKEND: redis://:local-prod-demo-redis-password@redis:6379/1

services:
  release:
    environment: *entorno-prod-local
  web:
    environment: *entorno-prod-local
  worker:
    environment: *entorno-prod-local
  beat:
    environment: *entorno-prod-local
```

> Esas credenciales son **de demostración local**. No las uses en ningún despliegue real.

Para levantarla:

```bash
export REDIS_PASSWORD=local-prod-demo-redis-password \
       POSTGRES_PASSWORD=local-prod-demo-db-password \
       SITE_ADDRESS=:80 \
       PROXY_HTTP_PORT=127.0.0.1:8090 PROXY_HTTPS_PORT=127.0.0.1:8443 \
       DJANGO_SECRET_KEY=local-prod-demo-9f3Kx7mQ2vLpZ4wR8nT3bY6cF1jH5dG0sA2eU7oI4aN \
       DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1 \
       DJANGO_CSRF_TRUSTED_ORIGINS=https://localhost

docker compose -p resenasprod \
  -f docker-compose.yml -f docker-compose.prod.yml \
  -f ~/.local/share/resenas-prodlocal/override.yml up -d
```

Comprobación de que quedó bien: `curl -s localhost:8090/readyz/` debe devolver **200** con
`database` y `broker` en `true`. Si sale 503 con `broker:false`, faltan las dos URLs de
Celery del override.

Ambas pilas **conviven**: desarrollo en `:8000`, vista previa en `:8090`.

---

## 4. Cómo se probaron los respaldos (§10)

Hecho el 2026-08-26. Se deja escrito porque es la parte más delicada del barrido y hay una
**decisión tomada y su porqué**, que sirve si hay que repetirla.

### La decisión

Hacer **también la restauración destructiva**, mientras todos los datos sean ficticios.
Un respaldo que nunca se ha restaurado no es un respaldo, es una suposición; y ésta es la
última ventana barata. En cuanto haya suscriptores reales —correos de personas, datos bajo
la Ley 21.719— ejecutar `pg_restore --clean` y `rm -rf /volumes/media/*` deja de ser una
prueba y pasa a ser una decisión que nadie querrá tomar.

### El método, que NO es el de la guía

Respaldar y restaurar sin tocar nada en medio **no demuestra nada**: el estado final es
idéntico al inicial, que es indistinguible de que el guion no haya hecho nada. Hay que
romper el estado a propósito entre una cosa y otra:

1. **Respaldar** y comprobar los tres archivos (`db.dump`, `media.tar.gz`,
   `private_media.tar.gz`) y los permisos `700` en el directorio y `600` en los archivos.
2. **Restaurar sin confirmar** → debe negarse. Gratis y no destructivo. El guion exige
   `RESTORE_CONFIRM=SI-DESTRUIR-<nombre-de-la-base>`.
3. **Romper el estado**, después del respaldo:
   - crear un artículo «MARCADOR-POST-RESPALDO» → *debe desaparecer*;
   - borrar un artículo existente → *debe reaparecer*;
   - borrar `MARCADOR.txt` de `private_media` → *debe reaparecer* (la única forma de saber
     que el directorio privado viaja de verdad en el respaldo);
   - borrar una imagen de `mediafiles` → *debe reaparecer*.
4. **Parar `web`, `worker` y `beat`** antes de restaurar, como manda el propio guion
   (`infra/backup/restore.sh`), para que no haya conexiones abiertas.
5. **Verificar los cuatro marcadores** uno por uno.

### Lo que esta prueba no demuestra

Que funcione aquí valida **el guion y el procedimiento**, no el entorno real de despliegue:
allí los volúmenes, los permisos y el usuario que corre el sidecar pueden diferir. Sigue
abierto en `deferidos-y-decisiones.md` el punto del sidecar de respaldo corriendo como
root y con el directorio en modo escritura.

---

## 5. Cómo se comprobó §11, desarrollo y CI

Hecho el 2026-09-02. Tres casillas. Las dos primeras se corren solas:

```bash
docker compose exec web pytest                       # el orden se aleatoriza cada vez
docker compose exec web pytest -W error::DeprecationWarning
```

La tercera necesita mirar **Actions** en GitHub: cinco jobs (`test`, `build-prod`,
`security`, y los dos restantes). Instala `gh` si quieres hacerlo por consola.

---

## 6. Cabos sueltos, por si se cierran de camino

- **Las cuatro mejoras que quedaban** en `deferidos-y-decisiones.md` (el 404 en modo DEBUG,
  los rótulos a medias en inglés, `Article` sin `get_absolute_url` y el ZIP que pasaba por
  `.docx`) **están cerradas**; lo que queda abierto está en sus §2 a §4.
- **Los PR de Dependabot** se revisan por tandas, a medida que llegan; el 2026-12-17 no había
  ninguno abierto.
- **Decisiones que siguen siendo del dueño**: la identidad del sitio en la base de producción
  (en desarrollo ya está) y el `chown` del directorio de respaldos para que el sidecar no
  corra como root. La licencia de TinyMCE ya está decidida (C36, 2026-11-10).
- **Los datos de desarrollo se cargan una vez.** `datos_de_desarrollo cargar` puebla una base
  nueva y no toca una de desarrollo que ya tiene contenido; el entorno de diseño se reconstruye
  con `tools/ux/preparar-entorno.sh`, que lo llama.
