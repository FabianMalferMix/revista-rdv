# Catálogo de los errores de operación — Proyecto «Reseñas»

Para quien opera el sitio, persona o agente. Cada aviso y cada error que el sitio registra lleva
un código, como `site.search_failed`, y aquí cada código tiene su entrada: qué significa, su
causa probable, qué hacer, con las órdenes, y su urgencia. Las entradas van en el orden de
`backend/config/events.py`, el registro de los códigos, con el código como título.
`backend/tests/config/test_error_catalog.py` comprueba que ningún código se quede sin entrada,
que ninguna entrada sea de un código que no existe y que vayan en ese orden: un código nuevo lleva
aquí la suya, en su sitio.

**Dónde se ve el código.**

- **En Sentry**, como la etiqueta `event`: búscalo con `tags[event]:site.search_failed`. Solo
  llegan los de nivel ERROR; los WARNING se quedan en el log.
- **En el log de producción**, que escribe una línea JSON por registro, en el campo `event`:
  `"event": "site.search_failed"`.
- **En el log de desarrollo**, entre corchetes delante del mensaje:

  ```text
  2026-12-22 10:15:02,431 ERROR apps.site.views [site.search_failed] La búsqueda no pudo consultar la base
  ```

- **En `/readyz/`**, que responde con un JSON. Cada comprobación en `false` tiene su entrada,
  `readyz.<nombre>`: con `"database": false`, la entrada es `readyz.database`. El porqué está en
  el log de `web`, con ese mismo código, o con `readyz.check_crashed` si la comprobación misma
  falló. Las comprobaciones solo corren cuando alguien pide `/readyz/`, como el monitor cada
  pocos minutos (`docs/despliegue.md`, «Avisos»), y solo entonces dejan su línea en el log.

**Las órdenes.** Se corren en el servidor, desde la carpeta del repositorio, con la variable de
`docs/despliegue.md`:

```bash
COMPOSE="-f docker-compose.yml -f docker-compose.prod.yml"
docker compose $COMPOSE logs --since 24h web | grep -F site.search_failed
curl -s https://<dominio>/readyz/
```

- `<…>` es un valor que pones tú: el dominio, el número de un recurso, una ruta.
- Las que cambian algo llevan encima un comentario `# Cambia estado:` que dice qué cambian. Las
  demás solo leen.
- `--since` acepta horas, minutos o segundos (`24h`, `30m`), no días: una semana es `168h`.
- Docker guarda unos 50 MB de log por contenedor, y un despliegue recrea `web`, `worker` y `beat`
  con el log vacío. Lo de antes solo queda en Sentry, y solo si era un ERROR.
- `docker compose $COMPOSE exec web python manage.py …` corre en el contenedor en marcha, con su
  código y su configuración. Lo que registra sale en tu terminal, no en `docker compose logs`.
- `docker compose $COMPOSE ps -a <servicio>` dice en la columna STATUS si el contenedor está en
  marcha (`Up … (healthy)`), arrancando (`health: starting`) o parado (`Exited (…)`). Sin `-a`,
  uno parado no sale en la lista.
- `up -d` recrea los contenedores cuya configuración cambió. Dale la versión en marcha: sin
  `APP_VERSION`, Compose buscaría la imagen `resenas-app:local`, que no es la desplegada. La
  etiqueta está en la columna IMAGE de `docker compose $COMPOSE ps web`
  (`resenas-app:<etiqueta>`):

  ```bash
  docker compose $COMPOSE ps web
  # Cambia estado: recrea los contenedores cuya configuración cambió.
  APP_VERSION=<etiqueta> docker compose $COMPOSE up -d
  ```

**La urgencia.** Cada entrada lleva una de tres, con su porqué:

- **ahora**: el sitio o sus datos corren riesgo. Va antes que cualquier otra cosa.
- **en el día**: algo no funciona o alguien espera, y el sitio sigue sirviendo.
- **cuando se pueda**: el sitio funciona; queda algo por ordenar.

## `content.image_not_copied`

**Qué significa.** Al guardar un artículo o una página desde el panel, una imagen de otro sitio
que estaba en el cuerpo no se copió a «Recursos». El texto se guardó sin ella, y el panel se lo
dijo a quien guardaba: «No se copió la imagen de `<sitio>` (`<motivo>`): se quitó del cuerpo.».

**Causa probable.** La imagen o el otro sitio, y el motivo lo dice: no contestó, tardó demasiado
(diez segundos por imagen, treinta por guardado), respondió con un código de error, no es una
imagen, pesa más de 12 MB, pasa de 40 megapíxeles o no es JPEG, PNG ni WebP. Con «apunta a una
dirección interna», la dirección lleva a la red del servidor, y el sitio se niega a pedirla. Con
«no se pudo limpiar de metadatos», la causa está en `media.upload_not_cleaned`, justo antes.

**Qué hacer.** Lee el motivo en el log de `web`:

```bash
docker compose $COMPOSE logs --since 24h web | grep -F content.image_not_copied
```

Si el motivo es de la imagen o del otro sitio, no hay nada que arreglar en el servidor: quien
edita puede descargar la imagen y subirla en «Recursos». Si fallan muchas, de sitios distintos,
con «no contestó», «tardó demasiado» o «el nombre del sitio no existe», el servidor puede haber
perdido la salida a internet. Comprueba que resuelve nombres:

```bash
docker compose $COMPOSE exec web python -c "import socket; print(socket.getaddrinfo('example.com', 443))"
```

Si esa orden falla, el problema es la red o el DNS del servidor, no los otros sitios.

**Urgencia:** cuando se pueda. Quien guardaba ya sabe qué imagen falta y por qué, y el texto quedó
guardado.

## `content.image_copy_failed`

**Qué significa.** La copia de una imagen de otro sitio, al guardar un artículo o una página,
falló por un error que el código no esperaba. El texto se guardó sin esa imagen, y el panel
avisó: «No se copió la imagen de `<sitio>` (un error inesperado, que quedó en el registro): se
quitó del cuerpo.». La traza llega a Sentry.

**Causa probable.** Algo del servidor al guardar la copia, no del otro sitio: el disco de los
medios lleno, la base que no responde o un error del código. La traza dice cuál.

**Qué hacer.** Lee la traza en Sentry (`tags[event]:content.image_copy_failed`) o en el log de
`web`:

```bash
docker compose $COMPOSE logs --since 24h web | grep -F content.image_copy_failed | tail -n 1
```

- Con `No space left on device`, sigue `readyz.disk`.
- Con un error de la base, sigue `readyz.database`.
- Si apunta al código del sitio, avisa a quien lo mantiene, con la traza.

Mientras tanto, quien edita puede descargar la imagen y subirla en «Recursos».

**Urgencia:** en el día. Quien edita espera su imagen, y si la causa es el disco o la base,
tampoco podrá subirla a mano.

## `community.confirmation_not_queued`

**Qué significa.** El correo de confirmación de una suscripción al boletín no se pudo encolar,
porque el broker (el servicio `redis`) no respondió. Pasa al suscribirse alguien desde el sitio, y
al dar de alta o reenviar la confirmación desde el panel. La suscripción quedó guardada como
«Pendiente», pero el correo no salió. En el sitio, la persona vio el mensaje de siempre. En el
panel, quien lo hacía vio en rojo «No se pudo enviar la confirmación a `<correo>`…» o «No se pudo
reenviar la confirmación a `<n>` suscripciones…». El mensaje del log da el número del suscriptor,
no su correo.

Ese intento no cuenta para el tope de diez minutos entre dos correos de confirmación: si la
persona repite el alta, el correo se vuelve a pedir en el acto. Si ya tenía el enlace de un
correo anterior que aún valía, ese enlace sigue valiendo: puede confirmar con él.

**Causa probable.** El broker caído, reiniciándose o inalcanzable en ese momento. `/readyz/` lo
dice con `"broker": false`.

**Qué hacer.** Mira si el broker responde ahora:

```bash
curl -s https://<dominio>/readyz/
docker compose $COMPOSE ps -a redis
```

Si no responde, sigue `readyz.broker`. Cuando responda, con `"broker": true`, el correo sale si la
persona repite el alta. Para no esperar a que lo haga, reenvía la confirmación desde el panel a las
suscripciones que nombra el log. Sus números, separados por comas, de las últimas 24 horas:

```bash
docker compose $COMPOSE logs --since 24h web | grep -F community.confirmation_not_queued \
  | grep -o 'suscriptor id=[0-9][0-9]*' | cut -d= -f2 | sort -un | paste -sd, -
```

Abre la lista con ellos en lugar de `<números>`:
`https://<dominio>/admin/community/newslettersubscriber/?id__in=<números>`. Márcalas todas y elige
la acción «Reenviar la confirmación», que solo envía a las que siguen «Pendiente». Cambia estado:
envía un correo a cada una. No las busques por «Confirmación enviada» vacía: esa columna guarda el
último correo que salió, y quien ya había recibido uno antes la tiene llena. Si el broker vuelve a
fallar, la acción no envía nada más: el aviso dice a cuántas no les llegó, y las que no alcanzó a
intentar quedan como estaban. Repítela cuando `/readyz/` vuelva a dar `"broker": true`.

**Urgencia:** en el día. La persona espera un correo que no le llegará si no repite el alta.

## `media.file_not_deleted`

**Qué significa.** Se borró una fila con archivo (un recurso, un envío, un registro) o se le
cambió el archivo, y el viejo no se pudo borrar del disco: sigue en el volumen y en cada
respaldo. Si era el adjunto de un envío, una petición de supresión no se cumplió del todo. El
sitio lo anotó en la base, en `media.UndeletedFile`, que no sale en el panel, y la purga de los
lunes, a las 04:30 (hora de Chile), lo vuelve a intentar. El mensaje dice el modelo y el número
de la fila, la carpeta y la causa: `No se pudo borrar un archivo de <modelo> pk=<número>, en la
carpeta <carpeta>: <causa>. Quedó anotado. …`. No dice el nombre del archivo ni lleva la traza,
que lo repite con la ruta: el de un adjunto lo puso quien lo envió, y no puede salir al log ni a
Sentry.

**Causa probable.** La causa es la clase del error del sistema y su `errno`:

- `errno 13 (EACCES, …)` o `errno 1 (EPERM, …)`: el usuario del sitio, `app`, no puede escribir
  en la carpeta del archivo, y sin eso no se borra nada de ella. Suele ser una carpeta que cambió
  de dueño, por ejemplo al copiar archivos a mano como root.
- `errno 30 (EROFS, …)`: el volumen está en solo lectura.
- `errno 5 (EIO, …)`: el disco tiene errores.

Si el archivo ya no estaba, no hay aviso.

**Qué hacer.** Busca la línea en Sentry (`tags[event]:media.file_not_deleted`) o en el log. Sale
en `web` si se borró desde el panel, y en `worker` si fue la purga semanal:

```bash
docker compose $COMPOSE logs --since 168h web worker | grep -F media.file_not_deleted
```

Una carpeta que empieza por `submissions/` está en `/app/private_media`; las demás, en
`/app/mediafiles`. La primera orden lista las carpetas de los dos volúmenes en las que el sitio no
puede borrar: si no sale ninguna, los permisos están bien. La segunda dice si los volúmenes
están en solo lectura: `ro` en vez de `rw` al principio de la cuarta columna. La tercera dice de
quién es la carpeta del mensaje, en su tercera columna.

```bash
docker compose $COMPOSE exec web find /app/mediafiles /app/private_media -type d ! -writable
docker compose $COMPOSE exec web grep -E ' /app/(mediafiles|private_media) ' /proc/mounts
docker compose $COMPOSE exec web ls -ld /app/<volumen>/<carpeta>
```

Si la carpeta no es de `app`, devuélvesela. `web` no puede cambiar dueños, porque arranca sin las
capacidades del kernel; el contenedor de los respaldos sí, y monta los mismos volúmenes en
`/volumes/private_media` y `/volumes/media`:

```bash
# Cambia estado: la carpeta y lo que tiene vuelven a ser del usuario del sitio (uid 1000).
docker compose $COMPOSE run --rm --no-deps --entrypoint chown backup -R 1000 /volumes/<private_media o media>/<carpeta>
```

Si un volumen está en solo lectura, o la causa es `EIO`, el problema es el disco del servidor, no
el sitio: el sistema deja en solo lectura un disco con errores, y lo cuenta en `sudo dmesg`.
Arréglalo antes de seguir.

Con el disco arreglado, corre la purga sin esperar al lunes: vuelve a intentar los archivos
anotados y quita la anotación de los que ya no están. `--dry-run` dice cuántos esperan. Termina
con «Purgados: …» si todo salió bien, y si alguno sigue, con `files.deletion_retry_failed`:

```bash
docker compose $COMPOSE exec web python manage.py purge_stale_data --dry-run
# Cambia estado: borra los archivos anotados y, como cada lunes, los datos personales caducados.
docker compose $COMPOSE exec web python manage.py purge_stale_data
```

Si el mensaje dice «Tampoco se pudo anotar (`<motivo>`)», la purga no lo volverá a intentar. El
motivo suele ser la base, que no respondía: sigue `readyz.database`. El archivo está en la
carpeta del mensaje, y ninguna fila lo nombra. Cuando la base responda, compara lo que hay en la
carpeta con lo que nombran las filas del modelo: el que está en la carpeta y no en la lista es el
que quedó. En las imágenes, `foto__640w.jpg` y los demás `foto__…` son copias de `foto.jpg`: las
de un archivo de la lista no se tocan, y las del que quedó también sobran.

```bash
docker compose $COMPOSE exec web ls -l /app/<volumen>/<carpeta>
docker compose $COMPOSE exec web python manage.py shell -c "
from django.apps import apps
from django.db.models import FileField
model = apps.get_model('<modelo>')
for field in model._meta.concrete_fields:
    if isinstance(field, FileField):
        names = model._base_manager.values_list(field.name, flat=True)
        print(*names.filter(**{field.name + '__startswith': '<carpeta>/'}), sep='\n')
"
# Cambia estado: borra el archivo para siempre.
docker compose $COMPOSE exec web rm /app/<volumen>/<carpeta>/<archivo>
```

Si `rm` falla, su mensaje dice por qué: arregla eso primero. Los respaldos ya hechos conservan el
archivo hasta que la rotación los borre (`BACKUP_KEEP`, en `docs/respaldos.md`).

**Urgencia:** en el día. El sitio no se entera, pero un archivo que se pidió borrar sigue en el
disco, y mientras no se arregle la causa, tampoco se borrarán los siguientes.

## `media.image_unreadable`

**Qué significa.** Una imagen de «Recursos» no se pudo abrir para medirla y hacer sus copias (las
del `srcset` y, si es la de la portada, sus copias AVIF y WebP). Se queda sin ellas, y si el
archivo falta o está roto, en el sitio tampoco se ve. El mensaje dice el número del recurso, su
carpeta y la causa, sin el nombre del archivo, que puso quien subió la imagen:
`No se pudo leer la imagen del recurso <número>, en la carpeta <carpeta>: <causa>`. La causa es la
clase del error y, si lo tiene, su `errno`, como `FileNotFoundError con errno 2 (ENOENT, No such
file or directory)`.

**Causa probable.** El archivo ya no está en el disco (`No such file or directory`) o está dañado.
Al subirla se comprobó que se leía entera, así que algo le pasó después: un borrado a mano, una
restauración de solo la base o solo los medios, un disco con errores.

**Qué hacer.** Sale en el log de `worker`, que procesa las imágenes, o en la terminal de
`generate_image_derivatives`. Busca con el número del recurso el nombre de su archivo, y mira con
él, en lugar de `<ruta>`, si el archivo está:

```bash
docker compose $COMPOSE logs --since 24h worker | grep -F media.image_unreadable
docker compose $COMPOSE exec web python manage.py shell -c "from apps.media.models import MediaAsset; print(MediaAsset.objects.get(pk=<número>).file.name)"
docker compose $COMPOSE exec web ls -l /app/mediafiles/<ruta>
```

Si falta o está roto, reemplázalo desde el panel, en la ficha del recurso:
`https://<dominio>/admin/media/mediaasset/<número>/change/`. Cambia estado: al guardar, el
recurso apunta al archivo nuevo y se hacen sus copias. Si fallan muchas a la vez, mira si el
volumen tiene sus archivos:

```bash
docker compose $COMPOSE exec web sh -c "ls /app/mediafiles | head"
```

Si está vacío, recupéralos como dice `docs/respaldos.md`.

**Urgencia:** en el día. Si el archivo falta, el sitio enseña una imagen rota.

## `media.derivative_not_encoded`

**Qué significa.** Una de las copias de una imagen no se pudo codificar en uno de sus formatos
(AVIF, WebP, JPEG o PNG). Las demás copias se hicieron, y el sitio sirve las que hay. El mensaje
dice el formato, el ancho de la copia, el número del recurso y la causa, sin el nombre de la copia,
que sale del que puso quien subió la imagen:
`No se pudo codificar en <formato> la copia de <ancho> px del recurso <número>: <causa>`.

**Causa probable.** Con un `KeyError`, el Pillow de la imagen de Docker no trae el codificador de
ese formato: casi siempre el de AVIF, que solo se usa en las copias de la imagen de la portada.
Con un `OSError`, el codificador falló con esa imagen en concreto.

**Qué hacer.** Mira qué formatos codifica el Pillow de `worker`, que es quien hace las copias:

```bash
docker compose $COMPOSE logs --since 24h worker | grep -F media.derivative_not_encoded
docker compose $COMPOSE exec worker python -m PIL | grep -F support
```

Si el formato sale como `not installed`, hace falta un Pillow con ese codificador, y eso es un
cambio de las dependencias (`backend/requirements.txt`): avisa a quien mantiene el código. Cuando
esté desplegado, haz las copias que faltan:

```bash
# Cambia estado: escribe las copias que faltan; las que ya están no se tocan.
docker compose $COMPOSE exec worker python manage.py generate_image_derivatives
```

**Urgencia:** cuando se pueda. El sitio sirve las copias de los otros formatos.

## `media.upload_not_cleaned`

**Qué significa.** Una imagen recién subida no se pudo reescribir sin sus metadatos (la
ubicación, la fecha y la cámara de la foto), así que no se publicó: se borró su archivo y la
subida se deshizo. Si se subía desde «Recursos», la ficha volvió con lo que se había escrito y,
en el campo de la imagen, qué pasó y qué hacer: «No se guardó la imagen: no se le pudieron quitar
los metadatos, y se publicaría con la ubicación, la fecha y la cámara de la foto. Vuelve a
exportarla en JPEG, PNG o WebP, sin metadatos, y súbela otra vez. Si vuelve a pasar, avisa a quien
administra el sitio». Si era la copia de una imagen de otro sitio, el panel dijo «no se pudo
limpiar de metadatos». El mensaje dice la carpeta, el motivo y dónde saltó el error. No dice el
nombre del archivo, que puso quien subía la imagen, ni trae la traza, que lo repite con la ruta:
`Una imagen recién subida a la carpeta <carpeta> no se pudo limpiar: <motivo>, en
<archivo>:<línea> (<función>). No se guardó ni se publica`.

**Causa probable.** Al subirla se comprobó que es JPEG, PNG o WebP y que se lee entera, así que lo
que falla es lo demás: un bloque de metadatos dañado que Pillow no sabe interpretar, o el disco,
al leer el archivo recién escrito o al escribir su copia limpia. El motivo y el lugar dicen cuál:
`OSError con errno 28 (ENOSPC, …)` es el disco, y un error que salta en un archivo de Pillow, como
`ImageFile.py`, es la imagen.

**Qué hacer.** Lee el mensaje en Sentry (`tags[event]:media.upload_not_cleaned`) o en el log de
`web`:

```bash
docker compose $COMPOSE logs --since 24h web | grep -F media.upload_not_cleaned | tail -n 1
```

Si el motivo es del disco (`ENOSPC`, `No space left on device`), sigue `readyz.disk`. Si es de la
imagen, quien la subía ya leyó en la ficha que la exporte de nuevo, sin metadatos, y la vuelva a
subir: sale sin el bloque dañado. Si te avisa de que se repite con la imagen exportada de nuevo,
avisa a quien mantiene el código, con el mensaje, que dice en qué línea saltó el error. No hay
nada que borrar: el archivo ya se borró.

**Urgencia:** en el día. Quien la subía ya sabe qué hacer con su imagen, pero si la causa es el
disco, ninguna subida va a funcionar hasta que se arregle. La foto no se publicó: no hay nada
expuesto.

## `media.image_not_cleaned`

**Qué significa.** Una imagen que ya estaba en «Recursos», con metadatos (EXIF, XMP o IPTC), no se
pudo reescribir sin ellos. Se sigue sirviendo como está, con lo que digan sus metadatos: pueden
ser la ubicación, la fecha y la cámara de la foto. El mensaje dice el número del recurso, su
carpeta y el motivo, sin el nombre del archivo:
`La imagen del recurso <número>, en la carpeta <carpeta>, no se pudo limpiar: <motivo>`.

**Causa probable.** Una imagen anterior a la limpieza al subir (las de ahora se limpian en la
misma subida, o se rechazan), cuyo archivo está dañado, falta del disco o está en un formato que
la limpieza no sabe reescribir: el motivo dice entonces `formato <nombre>`.

**Qué hacer.** Sale en el log de `worker` o en la terminal de `generate_image_derivatives`:

```bash
docker compose $COMPOSE logs --since 24h worker | grep -F media.image_not_cleaned
```

Reemplaza la imagen desde el panel, en la ficha del recurso
(`https://<dominio>/admin/media/mediaasset/<número>/change/`), con una exportada de nuevo en
JPEG, PNG o WebP. Cambia estado: la nueva se limpia al subirla, y el archivo viejo, con sus
metadatos, se borra.

**Urgencia:** en el día. La foto puede estar publicando dónde y cuándo se tomó.

## `media.derivatives_failed`

**Qué significa.** `generate_image_derivatives`, la orden que procesa las imágenes ya subidas,
falló con una de ellas por un error que no esperaba. Siguió con las demás, y al final salió con
un error que lista las que fallaron: «N de M imágenes no se pudieron limpiar o leer (recursos …):
reemplázalas.».

**Causa probable.** Lo que no es una imagen ilegible (eso es `media.image_unreadable`): el disco al
escribir una copia, la base al anotarla o un error del código. La traza dice cuál.

**Qué hacer.** La traza sale en la terminal donde corriste la orden y en Sentry
(`tags[event]:media.derivatives_failed`).

- Con `No space left on device`, sigue `readyz.disk`.
- Con un error de la base, sigue `readyz.database`.
- Si apunta al código, avisa a quien lo mantiene, con la traza.

Después, repítela. Solo hace lo que falta:

```bash
# Cambia estado: limpia de metadatos y hace las copias que falten; no toca lo que ya está hecho.
docker compose $COMPOSE exec worker python manage.py generate_image_derivatives
```

Si un recurso falla siempre, reemplaza su imagen desde el panel:
`https://<dominio>/admin/media/mediaasset/<número>/change/`.

**Urgencia:** cuando se pueda. Las imágenes se siguen sirviendo; solo les faltan copias.

## `site.search_failed`

**Qué significa.** Una búsqueda no pudo consultar la base y respondió como si no hubiera
resultados: quien buscaba vio la página sin ninguno. El resto del sitio puede estar bien.

**Causa probable.** La conexión con la base se cortó, o la consulta pasó de su plazo de 15
segundos (`DB_STATEMENT_TIMEOUT_MS`) y la base la canceló. La traza dice cuál:
`canceling statement due to statement timeout` es el plazo.

**Qué hacer.** Mira si la base responde y cuántas búsquedas fallaron:

```bash
curl -s https://<dominio>/readyz/
docker compose $COMPOSE logs --since 24h web | grep -c -F site.search_failed
```

Si `/readyz/` da `"database": false`, sigue `readyz.database`. Si la base responde y los plazos
se repiten, mira si su log tiene otros errores a la misma hora:

```bash
docker compose $COMPOSE logs --since 1h db | tail -n 50
```

Si solo fallan las búsquedas, la búsqueda tarda demasiado: avisa a quien mantiene el código, con
la hora y la cuenta. Una suelta, con la base bien, no pide nada.

**Urgencia:** en el día. Quien busca no encuentra nada, y el resto del sitio sigue sirviendo.

## `submissions.attachment_missing`

**Qué significa.** Alguien del equipo quiso descargar desde el panel el adjunto de un envío, y el
archivo no está en el disco: recibió un 404. El mensaje da el número del envío y no el nombre del
archivo, que eligió quien envió la propuesta.

**Causa probable.** El archivo se perdió: se borró a mano, o se restauró la base sin los medios
privados del mismo respaldo.

**Qué hacer.** Busca el número del envío en el log de `web` y, con él, la ruta que espera la fila.
Mira si el archivo está:

```bash
docker compose $COMPOSE logs --since 24h web | grep -F submissions.attachment_missing
docker compose $COMPOSE exec web python manage.py shell -c "from apps.submissions.models import Submission; print(Submission.objects.get(pk=<número>).file.name)"
docker compose $COMPOSE exec web ls -l /app/private_media/<ruta>
```

Si no está, búscalo en los respaldos. Cada uno guarda los medios privados en
`private_media.tar.gz` (`docs/respaldos.md`):

```bash
sudo tar tzf <BACKUP_DIR>/<marca>/private_media.tar.gz | grep -F <ruta>
```

Si está, sácalo a una carpeta vacía y cópialo a su sitio. `restore.sh --media-only` no sirve para
un solo archivo: reemplaza enteros los dos volúmenes de medios. `cp` no crea carpetas: si se
perdió también la del archivo, la crea la segunda orden, que no hace nada si ya está.

```bash
# Cambia estado: escribe el archivo en una carpeta vacía del servidor.
sudo tar xzf <BACKUP_DIR>/<marca>/private_media.tar.gz -C <carpeta-vacía> ./<ruta>
# Cambia estado: crea la carpeta del archivo en el volumen, a nombre del usuario del sitio.
docker compose $COMPOSE exec web mkdir -p "/app/private_media/$(dirname <ruta>)"
# Cambia estado: devuelve el archivo al volumen de los medios privados.
docker compose $COMPOSE cp <carpeta-vacía>/<ruta> web:/app/private_media/<ruta>
```

Si no está en ningún respaldo, se perdió: el equipo editorial puede pedírselo de nuevo a quien lo
envió.

**Urgencia:** en el día. Alguien del equipo espera el archivo.

## `submissions.purge_failed`

**Qué significa.** La purga de los datos personales caducados no borró uno de sus grupos: los
envíos resueltos, los suscriptores pendientes, los dados de baja, los registros de acceso del
panel (axes) o los archivos que no se pudieron borrar antes y quedaron anotados. Los demás se
purgaron igual. Lo que no se borró se queda más tiempo del que promete la política de privacidad.
El mensaje dice el grupo: `La purga de <grupo> falló`.

**Causa probable.** Casi siempre la base: no respondió, o canceló la consulta por su plazo. La
tarea semanal, los lunes a las 04:30 (hora de Chile), reintenta tres veces un fallo de la base
antes de rendirse. Cualquier otro error lo dice la traza.

**Qué hacer.** Lee la traza en Sentry (`tags[event]:submissions.purge_failed`) o en el log de
`worker`, y mira cuánto queda por borrar:

```bash
docker compose $COMPOSE logs --since 168h worker | grep -F submissions.purge_failed
docker compose $COMPOSE exec web python manage.py purge_stale_data --dry-run
```

Arregla la causa (si es la base, sigue `readyz.database`) y repite la purga a mano, con el mismo
plazo que la tarea, 180 días. Termina con «Purgados: …» si todo salió bien:

```bash
# Cambia estado: borra para siempre los datos caducados.
docker compose $COMPOSE exec web python manage.py purge_stale_data
```

**Urgencia:** en el día. El sitio funciona, pero guarda datos personales que ya debía haber
borrado.

## `cache.unavailable`

**Qué significa.** La caché (el servicio `cache`, un Redis aparte del broker) no responde, y el
sitio sigue sin ella: cada lectura sale vacía. La búsqueda, el alta en el boletín y el formulario
de envíos, que cuentan las peticiones en la caché, no pueden contar, y responden 503 con «El
servicio no está disponible en este momento. Prueba en unos minutos.». Cada proceso registra un
ERROR, con su traza, cada cinco minutos, y entre medias un WARNING por operación. Sale sobre todo
en el log de `web`.

**Causa probable.** El contenedor `cache` parado, reiniciándose o sin memoria, o una contraseña
que ya no coincide: `cache` y los contenedores del sitio toman `REDIS_PASSWORD` de `.env` al
crearse, y un cambio en `.env` no les llega hasta recrearlos.

**Qué hacer.** Mira el estado del contenedor y su log:

```bash
docker compose $COMPOSE ps -a cache
docker compose $COMPOSE logs --since 1h cache | tail -n 50
```

Si está parado o no contesta, reinícialo:

```bash
# Cambia estado: la caché arranca vacía, y los contadores de los límites empiezan de cero.
docker compose $COMPOSE restart cache
```

Si cambiaste `REDIS_PASSWORD`, `restart` no basta: recrea los contenedores con `up -d` (ver «Las
órdenes»). Comprueba que volvió: `"cache": true` en `/readyz/`.

**Urgencia:** ahora. La búsqueda, el boletín y los envíos responden 503 a todo el mundo mientras
dure.

## `ratelimit.cache_unavailable`

**Qué significa.** Una vista con límite de peticiones (la búsqueda, el alta en el boletín o el
formulario de envíos) no pudo contar porque la caché no responde, y respondió 503 con «El
servicio no está disponible en este momento. Prueba en unos minutos.». Sentry no recibe cada
503: recibe este ERROR, siempre con el mismo texto, una vez cada cinco minutos por proceso.

**Causa probable.** La de `cache.unavailable`: el contenedor `cache` no responde.

**Qué hacer.** Confirma que es la caché y sigue `cache.unavailable`:

```bash
curl -s https://<dominio>/readyz/
docker compose $COMPOSE ps -a cache
```

**Urgencia:** ahora. Mientras la caché no responda, esas tres vistas no atienden a nadie.

## `clientip.bad_forwarded_for`

**Qué significa.** Llegó a `web` una petición cuya cabecera `X-Forwarded-For` no termina en una
dirección IP. El límite de peticiones y el bloqueo del panel la contaron por la IP de la
conexión, y no por la de quien la mandó.

**Causa probable.** Tras Caddy no debería pasar: Caddy escribe al final de esa cabecera la IP de
quien se conecta. Así que la petición llegó a `web` por otro camino, sin pasar por Caddy, o la
configuración de Caddy cambió (`infra/caddy/Caddyfile`, que Caddy lee de la carpeta del
repositorio). En desarrollo, sin Caddy delante, la cabecera la puede mandar cualquiera.

**Qué hacer.** Cuenta cuántas hubo, mira si el Caddyfile cambió en el servidor y si `web` publica
algún puerto. No debería: en la columna PORTS de `web` no puede haber nada con `->`.

```bash
docker compose $COMPOSE logs --since 24h web | grep -c -F clientip.bad_forwarded_for
git status --short infra/caddy/Caddyfile
git diff -- infra/caddy/Caddyfile
docker compose $COMPOSE ps web
```

Si alguien cambió el Caddyfile en el servidor, pregúntale por qué antes de deshacerlo. Si puso un
CDN o un balanceador delante de Caddy, `backend/config/clientip.py` ya no sabe cuál es la IP del
cliente: es un cambio del código. Si el cambio sobraba, devuelve el archivo al del repositorio:

```bash
# Cambia estado: descarta los cambios locales del Caddyfile.
git restore infra/caddy/Caddyfile
# Cambia estado: Caddy relee su configuración, y el sitio no responde durante unos segundos.
docker compose $COMPOSE restart proxy
```

**Urgencia:** en el día. El sitio sirve, pero algo llega a `web` por un camino que no es el
previsto, y hay que saber cuál.

## `static.version_missing`

**Qué significa.** Solo en desarrollo: falta una de las hojas de estilo propias del sitio, y las
páginas piden sus estáticos sin el sufijo `?v=`, que obliga al navegador a traer la versión nueva.
En producción no se registra: el nombre de cada estático ya lleva su huella.

**Causa probable.** Se borró o se movió un archivo de `backend/static/` que sigue en la lista
`STYLESHEETS` de `backend/config/staticfiles.py`. El mensaje dice cuál.

**Qué hacer.** Lee qué archivo falta en el log de desarrollo. Las órdenes van en tu copia de
desarrollo, sin `$COMPOSE`:

```bash
docker compose logs --since 1h web | grep -F static.version_missing | tail -n 1
git status --short backend/static/
```

Si se borró a propósito, quítalo de `STYLESHEETS`. Si no, recupéralo:

```bash
# Cambia estado: devuelve el archivo a su versión del último commit.
git restore <ruta>
```

**Urgencia:** cuando se pueda. Solo pasa en desarrollo, y lo único que cambia es que el navegador
puede enseñar un estilo viejo.

## `files.rollback_cleanup_failed`

**Qué significa.** Un guardado desde el panel, o un envío desde el formulario público, escribió un
archivo y después se deshizo. Al terminar la petición, el sitio intentó borrar ese archivo, que ya
no es de nadie, y no pudo: quedó en el volumen, y en los respaldos que se hagan mientras siga. Si
era el adjunto de un envío, es un dato personal que nadie podrá borrar desde el panel. El sitio
lo anotó en la base, en `media.UndeletedFile`, con el campo que lo escribió, y la purga de los
lunes lo vuelve a intentar. El mensaje dice el campo, la carpeta y la causa:
`No se pudo borrar un archivo que escribió un guardado que se deshizo (<app>.<Modelo>.<campo>),
en la carpeta <carpeta>: <causa>. Quedó anotado. …`. No dice el nombre ni lleva la traza, que lo
repite con la ruta, por lo mismo que `media.file_not_deleted`.

**Causa probable.** La de `media.file_not_deleted`, y la dice el `errno`: una carpeta en la que
el sitio no puede escribir (13, `EACCES`, o 1, `EPERM`), un volumen en solo lectura (30, `EROFS`)
o un disco con errores (5, `EIO`). El guardado se deshizo por otra causa, que suele estar en el
log justo antes.

**Qué hacer.** Lee la línea en Sentry (`tags[event]:files.rollback_cleanup_failed`) o en el log
de `web`:

```bash
docker compose $COMPOSE logs --since 24h web | grep -F files.rollback_cleanup_failed | tail -n 1
```

Arregla el volumen como dice `media.file_not_deleted` y corre la purga sin esperar al lunes: borra
el archivo y quita su anotación. Termina con «Purgados: …» si todo salió bien.

```bash
# Cambia estado: borra los archivos anotados y, como cada lunes, los datos personales caducados.
docker compose $COMPOSE exec web python manage.py purge_stale_data
```

Si el mensaje dice «Tampoco se pudo anotar», la purga no lo volverá a intentar. Con «campo
desconocido», ninguna de las filas que la petición fue a guardar nombra el archivo, y la purga no
sabría en qué almacenamiento buscarlo; con otro motivo, la base no aceptó la anotación.
Encuéntralo y bórralo como dice `media.file_not_deleted` para uno que no se pudo anotar. Con
«campo desconocido», el modelo es el que guarda sus archivos en esa carpeta, según el `upload_to`
de su campo:

```bash
grep -rn "upload_to" backend/apps --include=models.py
```

**Urgencia:** en el día. El sitio no se entera, pero un archivo sin dueño, quizá con datos
personales, se queda en el disco y en los respaldos.

## `files.rollback_cleaned`

**Qué significa.** Un guardado escribió archivos y después se deshizo, y el sitio los borró al
terminar la petición, como debe. El número entre paréntesis dice cuántos. No dice cuáles: el
nombre del adjunto de un envío lo puso quien lo envió.

**Causa probable.** Lo que deshizo el guardado: un error al guardar (un error 500, que Sentry
recibe con su traza), una consulta que pasó de su plazo, o la copia fallida de una imagen de otro
sitio (`content.image_copy_failed`).

**Qué hacer.** Nada con los archivos: ya se borraron. Busca el error que deshizo el guardado, en
Sentry a la misma hora o en las líneas de antes del log de `web`:

```bash
docker compose $COMPOSE logs --since 24h web | grep -B 20 -F files.rollback_cleaned
```

Si ese error tiene código, sigue su entrada; si se repite y no lo tiene, avisa a quien mantiene
el código, con la traza.

**Urgencia:** cuando se pueda. Los archivos ya se borraron; lo que importa es la causa, que tiene
su propio aviso.

## `files.deletion_retry_failed`

**Qué significa.** La purga de los datos personales caducados, la de los lunes a las 04:30 (hora
de Chile) o una corrida a mano, volvió a intentar borrar los archivos que no se pudieron borrar
antes y quedaron anotados (`media.file_not_deleted` y `files.rollback_cleanup_failed`), y alguno
sigue en el disco. Los que se borraron ya no están anotados; los que siguen, siguen anotados
para la purga siguiente, y la purga termina con error: «La purga no terminó: `<n>` archivos sin
borrar. …». El mensaje dice cuántos, de qué campo y por qué, sin los nombres:
`Siguen sin borrar archivos anotados (<n>). Por campo: <app>.<Modelo>.<campo>: <n>. Por causa:
<causa>: <n>. …`.

**Causa probable.** La que los dejó sin borrar, que sigue ahí: la causa es la clase del error y
su `errno`, como en `media.file_not_deleted`. Una causa «sin errno» no viene del disco: el campo
anotado ya no existe en el código, porque se renombró o se quitó. Con «sigue en el disco tras
borrarlo», el borrado no dio error y el archivo sigue: otro proceso lo volvió a escribir.

**Qué hacer.** Lee la línea en Sentry (`tags[event]:files.deletion_retry_failed`) o en el log de
`worker`. Si corriste la purga a mano, salió en tu terminal.

```bash
docker compose $COMPOSE logs --since 168h worker | grep -F files.deletion_retry_failed | tail -n 1
```

Arregla la causa como dice `media.file_not_deleted` (la carpeta que cambió de dueño, el volumen en
solo lectura, el disco) y repite la purga. `--dry-run` dice cuántos archivos esperan; la purga
termina con «Purgados: …» si se borraron todos:

```bash
docker compose $COMPOSE exec web python manage.py purge_stale_data --dry-run
# Cambia estado: borra los archivos anotados y, como cada lunes, los datos personales caducados.
docker compose $COMPOSE exec web python manage.py purge_stale_data
```

Con una causa «sin errno», avisa a quien mantiene el código, con el campo del mensaje: hay que
decirle a la purga dónde está ahora ese campo.

**Urgencia:** en el día. Un archivo que se pidió borrar, quizá con datos personales, sigue en el
disco y en los respaldos, y la purga lo intentará en vano cada lunes hasta que se arregle la
causa.

## `health.heartbeat_not_saved`

**Qué significa.** La tarea que publica lo programado terminó su corrida, pero no pudo guardar su
latido en el broker (el servicio `redis`). Si vuelve a pasar en las corridas siguientes,
`/readyz/` falla a los cinco minutos con `readyz.heartbeat`.

**Causa probable.** El broker cortó la conexión un momento, o está lleno: es un Redis de 256 MB
que no descarta nada (`noeviction`), y lleno rechaza las escrituras (`OOM command not allowed`).
El motivo va en el mensaje.

**Qué hacer.** Lee el motivo en el log de `worker`, y mira la memoria del broker y su cola. La
segunda orden escribe la memoria usada, el máximo y cuántas tareas esperan:

```bash
docker compose $COMPOSE logs --since 1h worker | grep -F health.heartbeat_not_saved | tail -n 1
docker compose $COMPOSE exec web python manage.py shell -c "
import redis
from django.conf import settings
broker = redis.from_url(settings.CELERY_BROKER_URL)
memory = broker.info('memory')
print(memory['used_memory_human'], memory['maxmemory_human'], broker.llen('celery'))
"
```

Uno suelto, sin más avisos, no pide nada. Si el broker está lleno y la cola crece, el worker no
está sacando tareas: sigue `readyz.heartbeat`.

**Urgencia:** en el día. Uno suelto es un corte pasajero; si se repite, salta `readyz.heartbeat`,
que es para ahora.

## `readyz.check_crashed`

**Qué significa.** Una de las comprobaciones de `/readyz/` falló por un error que no esperaba, en
vez de decir si su parte funciona. El JSON la da como `false`, y el mensaje dice cuál:
`readyz: la comprobación <nombre> falló de forma inesperada`. La traza llega a Sentry.

**Causa probable.** Un error que la comprobación no sabe interpretar: casi siempre un error del
código tras un despliegue, o un servicio que falla de una manera nueva. La traza dice cuál.

**Qué hacer.** Lee qué comprobación es y su traza, en Sentry (`tags[event]:readyz.check_crashed`)
o en el log de `web`:

```bash
curl -s https://<dominio>/readyz/
docker compose $COMPOSE logs --since 1h web | grep -F readyz.check_crashed | tail -n 1
```

Si la traza apunta a un servicio (la base, Redis, el disco), sigue la entrada de esa
comprobación, `readyz.<nombre>`. Si apunta al código y empezó con un despliegue, vuelve a la
versión anterior (`docs/despliegue.md`, «Volver atrás») y avisa a quien mantiene el código.

**Urgencia:** ahora. Esa parte del sitio puede estar caída sin que nada lo diga, y mientras
`/readyz/` dé 503, el monitor no puede avisar de otra caída.

## `readyz.database`

**Qué significa.** `/readyz/` no pudo consultar la base de datos: el JSON dice
`"database": false`, y responde 503. Sin base, casi todas las páginas del sitio dan error.
`"scheduled"` y `"migrations"`, que también consultan la base, salen en `false` con ella, y
vuelven cuando vuelva.

**Causa probable.** El contenedor `db` parado o reiniciándose, sin memoria (`DB_MEM_LIMIT`, 1 GB
por defecto) o sin disco. El motivo, visto desde el sitio, va en el log de `web`; el de
PostgreSQL, en el de `db`.

**Qué hacer.** Mira el contenedor y los dos logs:

```bash
docker compose $COMPOSE ps -a db
docker compose $COMPOSE logs --since 1h web | grep -F readyz.database | tail -n 1
docker compose $COMPOSE logs --since 1h db | tail -n 50
```

- Con `No space left on device` en el log de `db`, sigue `readyz.disk`.
- Con `terminated by signal 9: Killed`, le faltó memoria: sube `DB_MEM_LIMIT` en `.env` y recrea
  los contenedores (ver «Las órdenes»).

Si está parada o no contesta, reiníciala:

```bash
# Cambia estado: corta las conexiones abiertas; las peticiones en curso fallan.
docker compose $COMPOSE restart db
```

Comprueba que volvió: `"database": true` en `/readyz/`.

**Urgencia:** ahora. Sin base, el sitio no sirve casi nada.

## `readyz.broker`

**Qué significa.** `/readyz/` no pudo hablar con el broker de Celery (el servicio `redis`):
`"broker": false`, y responde 503. Sin broker no se encolan tareas: no salen los correos de
confirmación (`community.confirmation_not_queued`), no se procesan las imágenes nuevas y no se
publica lo programado.

**Causa probable.** El contenedor `redis` parado, reiniciándose o sin memoria (`REDIS_MEM_LIMIT`,
384 MB por defecto), o una contraseña que ya no coincide, tras cambiar `REDIS_PASSWORD` en `.env`
sin recrear los contenedores. El motivo va en el log de `web`.

**Qué hacer.** Mira el contenedor, el motivo y el log de Redis:

```bash
docker compose $COMPOSE ps -a redis
docker compose $COMPOSE logs --since 1h web | grep -F readyz.broker | tail -n 1
docker compose $COMPOSE logs --since 1h redis | tail -n 50
```

Si está parado o no contesta, reinícialo. Guarda las tareas en disco (`appendonly`), así que las
encoladas siguen ahí al volver:

```bash
# Cambia estado: mientras arranca, no se puede encolar nada.
docker compose $COMPOSE restart redis
```

Si cambiaste `REDIS_PASSWORD`, recrea los contenedores con `up -d` (ver «Las órdenes»).
Comprueba que volvió: `"broker": true`. Si a los cinco minutos `"heartbeat"` sigue en `false`,
sigue `readyz.heartbeat`.

**Urgencia:** ahora. Sin broker se paran los correos, las imágenes y la publicación programada.

## `readyz.cache`

**Qué significa.** `/readyz/` no pudo hablar con la caché (el servicio `cache`): `"cache": false`,
y responde 503. El sitio sigue sin caché, pero la búsqueda, el alta en el boletín y el formulario
de envíos responden 503 (`cache.unavailable`).

**Causa probable.** Las de `cache.unavailable`: el contenedor `cache` parado o sin memoria, o una
contraseña que ya no coincide.

**Qué hacer.** Mira el motivo y sigue `cache.unavailable`:

```bash
docker compose $COMPOSE ps -a cache
docker compose $COMPOSE logs --since 1h web | grep -F readyz.cache | tail -n 1
```

**Urgencia:** ahora. La búsqueda, el boletín y los envíos no atienden a nadie mientras dure.

## `readyz.heartbeat`

**Qué significa.** La tarea que publica lo programado no deja latido desde hace más de cinco
minutos: `"heartbeat": false`, y `/readyz/` responde 503. La tarea corre cada minuto (la despacha
`beat` y la ejecuta `worker`) y, al terminar, guarda la hora en el broker. Sin latido, lo
programado no se publica, y probablemente tampoco corre ninguna otra tarea: los correos, las
imágenes, la purga.

**Causa probable.** `beat` o `worker` parados o colgados, el broker caído (entonces también
`"broker": false`), o la tarea, que falla en cada corrida antes de guardar el latido. El mensaje
lo distingue: «las tareas no han dejado latido» (no corren desde hace más de un día, o el broker
perdió el dato), «el último latido de las tareas es de hace N min» (se pararon) o «no se pudo
leer el latido de las tareas» (el broker).

**Qué hacer.** Mira `/readyz/`, los dos contenedores y lo último que dijeron:

```bash
curl -s https://<dominio>/readyz/
docker compose $COMPOSE ps -a worker beat
docker compose $COMPOSE logs --since 1h beat | tail -n 20
docker compose $COMPOSE logs --since 1h worker | grep -F publish_due_items | tail -n 5
```

`beat` dice cada minuto `Sending due task publicar-piezas-programadas`, y `worker`, que la tarea
`succeeded`. Si la tarea falla (`raised`), la traza dice por qué; si es la base, sigue
`readyz.database`. Si `"broker"` también está en `false`, empieza por `readyz.broker`. Si no ves
ni lo uno ni lo otro, reinícialos:

```bash
# Cambia estado: el worker termina lo que está haciendo y los dos vuelven a arrancar.
docker compose $COMPOSE restart worker beat
```

Comprueba que volvió: en uno o dos minutos, `"heartbeat": true`.

**Urgencia:** ahora. Lo programado no sale, y los correos, las imágenes y la purga probablemente
tampoco.

## `readyz.scheduled`

**Qué significa.** Hay piezas (artículos, poemas o libros) programadas cuya fecha venció hace más
de cinco minutos y siguen sin publicar: `"scheduled": false`, y `/readyz/` responde 503. El
mensaje dice cuántas: «N pieza(s) programada(s) vencida(s) sin publicar». Si dice «no se pudieron
contar las piezas programadas», no las pudo mirar: la base no respondió (`"database": false`), y
la entrada es `readyz.database`.

**Causa probable.** La publicación programada no corre, o falla en cada corrida: entonces también
falla `heartbeat`, y la causa es la suya. Si el latido está al día, la tarea corrió sin publicar
esas piezas, y no deja línea en el log por ellas. Las piezas de un libro programado esperan al
libro: si el libro no sale, ellas tampoco.

**Qué hacer.** Mira el latido y lista las piezas vencidas, con su tipo, su número y su fecha:

```bash
curl -s https://<dominio>/readyz/
docker compose $COMPOSE exec web python manage.py shell -c "
from django.utils import timezone
from apps.content.models import EditorialStatus, editorial_models
from config.health import OVERDUE_GRACE
limit = timezone.now() - OVERDUE_GRACE
for model in editorial_models():
    for item in model.objects.filter(status=EditorialStatus.SCHEDULED, published_at__lt=limit):
        print(model._meta.verbose_name, item.pk, item.published_at)
"
```

Si `"heartbeat"` está en `false`, sigue `readyz.heartbeat`: cuando la tarea vuelva, las publica
sola en un minuto. Si no, publícalas desde el panel: en la lista de su tipo, márcalas y elige
«Publicar» («Publicar…», en un libro). Cambia estado: quedan publicadas, con su fecha programada.
Avisa a quien mantiene el código: la tarea debería haberlas publicado.

**Urgencia:** ahora. Lo anunciado no sale a su hora, y mientras `/readyz/` dé 503, el monitor no
puede avisar de otra caída.

## `readyz.migrations`

**Qué significa.** El código en marcha trae migraciones que la base no tiene aplicadas:
`"migrations": false`, y `/readyz/` responde 503. El mensaje dice cuántas. Las páginas que usan
lo que crean esas migraciones dan error. Si dice «no se pudieron leer las migraciones aplicadas»,
la base no respondió (`"database": false`): sigue `readyz.database`, y no corras el `release`
hasta que vuelva.

**Causa probable.** El servicio `release`, que migra en cada despliegue, no corrió con este
código: se restauró la base de un respaldo más viejo después de desplegar, o se revirtió una
migración a mano para volver atrás y el código nuevo sigue en marcha.

**Qué hacer.** Mira cuáles faltan y qué dijo el último `release`:

```bash
docker compose $COMPOSE exec web python manage.py showmigrations --plan | grep -F '[ ]'
docker compose $COMPOSE logs release
```

Si estás volviendo atrás (`docs/despliegue.md`, «Volver atrás»), es lo esperado hasta que
termines. Si no, vuelve a correr el `release` con la versión en marcha, que dice la columna IMAGE
de `docker compose $COMPOSE ps web`:

```bash
# Cambia estado: aplica las migraciones que faltan, sincroniza los grupos y recoge los estáticos.
APP_VERSION=<etiqueta> docker compose $COMPOSE run --rm release
```

Si falla, su salida dice por qué. Comprueba que volvió: `"migrations": true`.

**Urgencia:** ahora. El código espera tablas o columnas que la base no tiene, y las páginas que
las usan fallan.

## `readyz.disk`

**Qué significa.** Queda menos del 5 % libre en el disco de los medios (`/app/mediafiles`) o en el
de los adjuntos privados (`/app/private_media`), o no se pudo medir: `"disk": false`, y
`/readyz/` responde 503. El mensaje dice cuál de las dos cosas y en qué carpeta.

**Causa probable.** El disco se llenó: las imágenes y los adjuntos, las imágenes de Docker de los
despliegues viejos, la caché de construcción de Docker o, si `BACKUP_DIR` está en el mismo disco,
los respaldos. Los logs de los contenedores tienen tope. Si no se pudo medir, la carpeta no se
puede leer.

**Qué hacer.** Mira cuánto queda y qué ocupa:

```bash
docker compose $COMPOSE exec web df -h /app/mediafiles /app/private_media
docker system df
docker image ls resenas-app
sudo du -sh <BACKUP_DIR>
```

Lo que se puede liberar sin perder nada del sitio:

```bash
# Cambia estado: borra la imagen de un despliegue viejo, al que ya no podrás volver sin construirla.
docker image rm resenas-app:<etiqueta-vieja>
# Cambia estado: borra la caché de construcción; el próximo despliegue tarda más.
docker builder prune
```

No borres la imagen en marcha ni la anterior, que es la de «Volver atrás». Si los respaldos llenan
el disco, `BACKUP_KEEP` fija cuántos se guardan (`docs/respaldos.md`). Si lo llenan los medios,
hace falta más disco. Comprueba que volvió: `"disk": true`.

**Urgencia:** ahora. Con el disco lleno fallan las subidas y los respaldos, y si la base comparte
el disco, también ella.

## `envguard.weakened`

**Qué significa.** El sitio arrancó en producción con defensas apagadas a propósito: el bloqueo
del panel tras los intentos fallidos (`AXES_ENABLED`), el límite de peticiones
(`RATELIMIT_ENABLE`), HSTS (`DJANGO_HSTS_SECONDS`) o Sentry (`SENTRY_DSN`). Apagar una exige
nombrarla en `DJANGO_ALLOW_WEAKENED`, en `.env`. El mensaje dice cuáles: «Arranca con defensas
apagadas (DJANGO_ALLOW_WEAKENED): …».

**Causa probable.** Alguien las apagó para una prueba o una urgencia, y siguen así. El aviso sale
una vez cada vez que arranca un proceso, en JSON y con su código: en `web` (uno por proceso de
gunicorn), `release`, `worker` y `beat`, y en tu terminal con cada orden de `manage.py`. No llega
a Sentry.

**Qué hacer.** Búscalo por su código y mira qué dice `.env`:

```bash
docker compose $COMPOSE logs web worker beat | grep -F envguard.weakened
grep -E '^DJANGO_ALLOW_WEAKENED=' .env
```

Pregúntale a quien la apagó si sigue haciendo falta. Si no, en `.env` vuelve a encender la
defensa (por ejemplo, `AXES_ENABLED=1`) y quita su nombre de `DJANGO_ALLOW_WEAKENED`. Si quitas
el nombre sin encender la defensa, el arranque se rechaza, y el log de `release` dice por qué.
Después, recrea los contenedores:

```bash
# Cambia estado: recrea los contenedores con la configuración nueva.
APP_VERSION=<etiqueta> docker compose $COMPOSE up -d
```

**Urgencia:** en el día. Alguien lo decidió, pero mientras siga así el sitio está menos protegido,
o nadie se entera de sus errores.
