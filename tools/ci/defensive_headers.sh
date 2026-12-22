#!/usr/bin/env bash
# Comprueba las cabeceras defensivas de un archivo que Caddy sirve del volumen de medios: lo de
# /media/ y lo que Django entrega por X-Accel-Redirect (el audio de un registro publicado, el PDF
# de una publicación). Esas respuestas no pasan por Django, así que ni su SecurityMiddleware ni
# config.csp las tocan: las cabeceras salen de infra/caddy/Caddyfile, y aquí se comprueban con el
# Caddy de producción delante (job prod-runtime del CI).
#
#   curl -fsS -D - -o /dev/null "$URL" | tools/ci/defensive_headers.sh "<qué se sirve>" "<paso>"
#
# Lee las cabeceras de la respuesta en la entrada. Sale con 1 si falta alguna o llega con otro
# valor, y entonces enseña las que llegaron; en el CI, deja además una anotación. El segundo
# argumento, el nombre del paso del CI que lo llama, le suma la orden que lo repite en local.
set -uo pipefail
[ $# -eq 1 ] || [ $# -eq 2 ] \
  || { echo "uso: curl -fsS -D - -o /dev/null URL | $0 '<qué se sirve>' ['<paso del CI>']"; exit 2; }
headers="$(tr -d '\r')"
missing=()
for expected in \
  "X-Content-Type-Options: nosniff" \
  "Content-Security-Policy: default-src 'none'; sandbox" \
  "Referrer-Policy: no-referrer" \
  "X-Frame-Options: DENY"; do
  grep -qiFx -- "$expected" <<<"$headers" \
    || { echo "FALLO: $1 se sirve sin «$expected»"; missing+=("«$expected»"); }
done
if [ ${#missing[@]} != 0 ]; then
  echo "Estas cabeceras impiden que un archivo subido se abra como una página del sitio o dentro"
  echo "de un marco, y que su dirección viaje a otros sitios. Salen de infra/caddy/Caddyfile: el"
  echo "bloque «handle_path /media/*» y el «handle_response @archivo_publicado». Llegaron estas:"
  printf '%s\n' "$headers"
  if [ "${GITHUB_ACTIONS:-}" = true ]; then
    repeat=""
    [ $# -eq 2 ] && repeat="
En local lo repite python3 tools/ci/run_step.py ${GITHUB_JOB:-prod-runtime} \"$2\"."
    python3 "$(dirname "$0")/annotations.py" --title "Cabeceras defensivas" \
      "$1 se sirve sin $(IFS=,; echo "${missing[*]}" | sed 's/,/, /g').
Estas cabeceras impiden que un archivo subido se abra como una página del sitio o dentro de un marco, y que su dirección viaje a otros sitios. Salen de infra/caddy/Caddyfile: el bloque «handle_path /media/*» y el «handle_response @archivo_publicado». Las que llegaron, en el registro del paso.$repeat"
  fi
  exit 1
fi
echo "OK: $1 se sirve con nosniff, la CSP de aislamiento, sin referente y sin marcos"
