"""Las imágenes de contenedor van fijadas por digest.

Un tag como `postgres:16` o `python:3.12-slim` es MUTABLE: el mismo texto puede resolver
mañana a una imagen distinta, así que ni la construcción es reproducible ni se puede
afirmar qué se está ejecutando. Con el digest fijado, además, Dependabot propone cada imagen
nueva; con un tag sin componente de parche no tendría nada que proponer.

Estas comprobaciones son de formato y no consultan la red: existen para que nadie
desfije una imagen sin darse cuenta.

Los Dockerfile y los compose se encuentran recorriendo el repositorio, y no con una lista a
mano: uno nuevo entra solo. Los `FROM` se leen como los lee Docker: sin distinguir mayúsculas,
saltando las opciones (`--platform=…`) y con las variables resueltas por su valor por omisión.

DÓNDE CORREN: en el CI, que hace checkout del repositorio completo y lanza pytest desde
`backend/`, de modo que la raíz queda accesible. En el contenedor de desarrollo se
SALTAN, porque solo monta `backend/` y los ficheros de la raíz no existen ahí. El salto
es explícito (`pytest.skip` con motivo) y no un falso verde. Las pruebas de la lectura, con
Dockerfiles y compose de ensayo, corren en todas partes.
"""

import os
import re
from pathlib import Path

import pytest
from django.conf import settings

RAIZ = settings.BASE_DIR.parent
# Al buscar los Dockerfile y los compose no se entra en lo que no es del repositorio.
SKIPPED_DIRS = {".git", "node_modules", "__pycache__"}

_IMAGE = re.compile(r"^\s*image:\s*(\S+)", re.MULTILINE)
_DIGEST = re.compile(r"@sha256:[0-9a-f]{64}$")
# `$X`, `${X}`, `${X:-valor}` o `${X-valor}`, en un Dockerfile o en un compose.
_VARIABLE = re.compile(r"\$(?:\{(\w+)(?::?-([^}]*))?\}|(\w+))")
# La imagen que construye el propio compose (`build: ./backend`) no se descarga de ningún
# registro: su etiqueta es la del commit desplegado (APP_VERSION) y el digest no aplica.
OWN_IMAGE = "resenas-app:"


def repository_files(matches):
    """Las rutas, relativas a la raíz y ordenadas, de los archivos del repositorio cuyo nombre
    cumple `matches`. Fuera del repositorio (el contenedor de desarrollo) no hay ninguna."""
    if not (RAIZ / "docker-compose.yml").exists():
        return []
    found = []
    for folder, dirs, files in os.walk(RAIZ):
        dirs[:] = [name for name in dirs if name not in SKIPPED_DIRS]
        found += [
            (Path(folder) / name).relative_to(RAIZ).as_posix() for name in files if matches(name)
        ]
    return sorted(found)


DOCKERFILES = repository_files(lambda name: name.startswith("Dockerfile"))
COMPOSES = repository_files(lambda name: "compose" in name and name.endswith((".yml", ".yaml")))
# Fuera del repositorio no hay archivos que revisar: la prueba se salta, con su motivo.
OUTSIDE = [
    pytest.param(
        "",
        marks=pytest.mark.skip(
            reason="los Dockerfile y los compose viven en la raíz, fuera del contenedor"
        ),
    )
]


def resolve(reference, values):
    """La referencia con cada variable cambiada por su valor: el de `values` o, si no lo tiene, el
    que trae la propia referencia (`${X:-valor}`). Una variable sin ninguno queda tal cual."""

    def value(match):
        name = match.group(1) or match.group(3)
        return values.get(name) or match.group(2) or match.group(0)

    return _VARIABLE.sub(value, reference)


def registry_images(text):
    """[(línea, imagen)] de los `FROM` de un Dockerfile que traen una imagen de un registro. Las
    variables se resuelven con los `ARG` de antes del primer `FROM`, los únicos que Docker deja
    usar en él. No cuentan `scratch` ni las etapas declaradas antes con `AS`."""
    args, stages, images, before_from = {}, set(), [], True
    for number, line in enumerate(text.splitlines(), start=1):
        words = line.split()
        if not words:
            continue
        instruction = words[0].upper()
        if instruction == "ARG" and before_from and len(words) > 1:
            name, _, default = words[1].partition("=")
            args[name] = default.strip("\"'")
        elif instruction == "FROM":
            before_from = False
            rest = [word for word in words[1:] if not word.startswith("--")]
            image = resolve(rest[0], args) if rest else ""
            if image.lower() not in stages | {"scratch"}:
                images.append((number, image))
            if len(rest) >= 3 and rest[1].upper() == "AS":
                stages.add(rest[2].lower())
    return images


def compose_images(text):
    """[(línea, imagen)] de los `image:` de un compose, con sus variables resueltas por el valor
    que trae cada una. No cuenta la imagen que construye el propio compose."""
    images = []
    for number, line in enumerate(text.splitlines(), start=1):
        match = _IMAGE.match(line)
        if match:
            image = resolve(match.group(1).strip("\"'"), {})
            if not image.startswith(OWN_IMAGE):
                images.append((number, image))
    return images


def unpinned(path, images):
    """El aviso de cada imagen sin digest: dónde está, qué falla y cómo se fija."""
    notes = []
    for number, image in images:
        if _DIGEST.search(image):
            continue
        if "$" in image:
            notes.append(
                f"{path}:{number}: {image} sale de una variable sin valor por omisión, así que no "
                "se sabe qué imagen trae. Dale a la variable un valor fijado por digest."
            )
        else:
            notes.append(
                f"{path}:{number}: {image} no está fijada por digest: una etiqueta es mutable, y "
                "podría traer otra imagen sin que nadie lo note. Saca el digest con `docker buildx "
                f"imagetools inspect {image}` y escríbela con su etiqueta y el digest "
                "(`python:3.12-slim@sha256:…`); con los dos, Dependabot propone cada digest nuevo."
            )
    return notes


def _leer(relativa):
    ruta = RAIZ / relativa
    if not ruta.exists():
        pytest.skip(f"{relativa} no existe en este árbol")
    return ruta.read_text(encoding="utf-8")


@pytest.mark.parametrize("relativa", DOCKERFILES or OUTSIDE)
def test_las_imagenes_base_van_por_digest(relativa):
    """Cada `FROM` de un Dockerfile que trae una imagen de un registro va fijado por digest: una
    etiqueta es mutable, y la construcción podría traer otra imagen sin que nadie lo notara. Cada
    Dockerfile tiene al menos una: si la lectura de los `FROM` se rompiera, la prueba pasaría sin
    mirar nada."""
    texto = _leer(relativa)
    imagenes = registry_images(texto)
    assert imagenes, (
        f"{relativa}: la prueba no encontró ninguna imagen de registro en sus FROM. Si el archivo "
        "las tiene, se rompió su lectura (registry_images, en esta prueba): arréglala, porque así "
        "la prueba pasaría sin revisar nada."
    )
    avisos = unpinned(relativa, imagenes)
    assert not avisos, "\n".join(avisos)


@pytest.mark.parametrize("relativa", COMPOSES or OUTSIDE)
def test_las_imagenes_de_compose_van_por_digest(relativa):
    """Cada `image:` de los compose va fijada por digest, salvo la que construye el propio compose
    (`resenas-app`): con una etiqueta, el despliegue podría arrancar otra imagen que la probada. Una
    imagen que sale de una variable se revisa con el valor que trae, y sin valor no pasa."""
    avisos = unpinned(relativa, compose_images(_leer(relativa)))
    assert not avisos, "\n".join(avisos)


def test_la_busqueda_encuentra_los_dockerfile_y_los_compose():
    """Control de las dos anteriores: si la búsqueda dejara de encontrar los archivos, no revisarían
    ninguno y pasarían. Entre todos los compose, además, hay alguna imagen de registro que
    revisar."""
    _leer("docker-compose.yml")
    assert {"backend/Dockerfile", "infra/backup/Dockerfile"} <= set(DOCKERFILES)
    assert {"docker-compose.yml", "docker-compose.prod.yml"} <= set(COMPOSES)
    assert any(compose_images(_leer(relativa)) for relativa in COMPOSES), (
        "Ningún compose tiene una imagen de registro que revisar: si las tienen, se rompió su "
        "lectura (compose_images, en esta prueba), y la prueba de los compose pasaría sin mirar nada."
    )


DIGEST_A = "@sha256:" + "a" * 64
DIGEST_B = "@sha256:" + "b" * 64
SIN_DIGEST = {
    "sin etiqueta": ("FROM alpine\n", "alpine"),
    "en minúsculas": ("from python:3.12-slim\n", "python:3.12-slim"),
    "con opciones": (
        "FROM --platform=$BUILDPLATFORM python:3.12-slim AS build\n",
        "python:3.12-slim",
    ),
    "por un ARG": ("ARG BASE=python:3.12-slim\nFROM ${BASE}\n", "python:3.12-slim"),
    "por un ARG sin valor": ("ARG BASE\nFROM ${BASE}\n", "${BASE}"),
}


@pytest.mark.parametrize("texto, imagen", SIN_DIGEST.values(), ids=SIN_DIGEST.keys())
def test_una_imagen_sin_digest_no_pasa_por_ningun_camino(texto, imagen):
    """Cada forma que Docker acepta de nombrar una imagen sin digest pone la prueba en rojo, con el
    archivo, la línea, la imagen y cómo fijarla. Sin esto, una imagen desfijada entraría por el
    camino que la lectura no conoce."""
    avisos = unpinned("ensayo/Dockerfile", registry_images(texto))
    assert len(avisos) == 1, avisos
    linea = texto.count("\n")
    assert avisos[0].startswith(f"ensayo/Dockerfile:{linea}: {imagen} ")
    arreglo = (
        "Dale a la variable" if "$" in imagen else f"docker buildx imagetools inspect {imagen}"
    )
    assert arreglo in avisos[0]


def test_pasan_las_etapas_internas_scratch_y_las_imagenes_con_digest():
    """Control de la anterior: lo que no se descarga sin fijar no la pone en rojo, y lo que se
    descarga sí se revisa, también por un ARG con su valor."""
    texto = (
        f"ARG BASE=python:3.12-slim{DIGEST_A}\n"
        "FROM ${BASE} AS base\n"
        "from base as dev\n"
        f"FROM --platform=linux/amd64 postgres:16{DIGEST_B}\n"
        "FROM scratch\n"
    )
    assert registry_images(texto) == [
        (2, f"python:3.12-slim{DIGEST_A}"),
        (4, f"postgres:16{DIGEST_B}"),
    ]
    assert unpinned("ensayo/Dockerfile", registry_images(texto)) == []


def test_en_un_compose_una_variable_se_revisa_con_su_valor():
    """Una imagen que sale de una variable no se salta: se revisa con el valor que trae, y sin
    valor no pasa. La que construye el propio compose no se revisa."""
    texto = (
        "services:\n"
        "  db:\n"
        "    image: ${DB_IMAGE:-postgres:16}\n"
        "  cache:\n"
        "    image: ${CACHE_IMAGE}\n"
        f"  proxy:\n    image: caddy:2-alpine{DIGEST_A}\n"
        "  app:\n"
        "    image: resenas-app:${APP_VERSION:-local}\n"
    )
    avisos = unpinned("ensayo/compose.yml", compose_images(texto))
    assert [aviso.split(" ", 2)[:2] for aviso in avisos] == [
        ["ensayo/compose.yml:3:", "postgres:16"],
        ["ensayo/compose.yml:5:", "${CACHE_IMAGE}"],
    ]


def test_el_digest_de_postgres_es_el_mismo_en_todas_partes():
    """El sidecar de respaldos y la base de datos deben compartir imagen: si divergen,
    un `pg_dump` puede generar un volcado que la otra versión no restaure."""
    compose = _leer("docker-compose.yml")
    dockerfile = _leer("infra/backup/Dockerfile")
    en_compose = re.search(r"image:\s*(postgres:\S+)", compose)
    en_backup = re.search(r"FROM\s+(postgres:\S+)", dockerfile)
    assert en_compose and en_backup
    assert en_compose.group(1) == en_backup.group(1)


# Las imágenes de un registro que un workflow podría nombrar: las que usa el repositorio y las
# de base más comunes. Se buscan con etiqueta o con digest, para no confundirlas con un comando
# (`python -c`) ni con una URL (`redis://…`); las de base, también sueltas (`alpine sh`).
_EN_WORKFLOW = re.compile(
    r"(?<![\w./-])(?:postgres|redis|caddy|python|alpine|debian|ubuntu|node|busybox)"
    r"(?::[\w.-]+(?:@sha256:[0-9a-f]{64})?|@sha256:[0-9a-f]{64})"
)
_BASE_SUELTA = re.compile(r"(?<=\s)(?:alpine|debian|ubuntu|busybox)(?=\s|$)", re.MULTILINE)


def _imagenes_de_workflow(texto):
    return set(_EN_WORKFLOW.findall(texto) + _IMAGE.findall(texto) + _BASE_SUELTA.findall(texto))


def test_el_detector_encuentra_las_imagenes_de_un_workflow():
    """Control positivo de la siguiente: reconoce una imagen y no confunde lo demás."""
    texto = "docker run --rm alpine sh\n    image: postgres:16\n  caddy:2-alpine caddy validate\n"
    assert _imagenes_de_workflow(texto) == {"alpine", "postgres:16", "caddy:2-alpine"}
    otros = "redis://localhost:6379/0 python -c x actions/setup-python@v7 ubuntu-latest\n"
    assert _imagenes_de_workflow(otros) == set()


def test_los_workflows_usan_las_imagenes_del_repositorio():
    """El CI toma sus imágenes del compose y de los Dockerfile, que Dependabot mantiene, o las
    nombra con esa misma referencia, fijada por digest. Una etiqueta suelta en un workflow
    probaría otra imagen que la desplegada."""
    carpeta = RAIZ / ".github" / "workflows"
    if not carpeta.exists():
        pytest.skip(".github/workflows no existe en este árbol")
    del_repositorio = set()
    for relativa in DOCKERFILES:
        del_repositorio |= {imagen for _, imagen in registry_images(_leer(relativa))}
    for relativa in COMPOSES:
        del_repositorio |= set(_IMAGE.findall(_leer(relativa)))
    for ruta in sorted(carpeta.glob("*.yml")):
        for imagen in _imagenes_de_workflow(ruta.read_text(encoding="utf-8")):
            if imagen.startswith("$") or imagen.startswith(OWN_IMAGE):
                continue
            assert _DIGEST.search(imagen) and imagen in del_repositorio, (
                f"{ruta.name}: {imagen} no es una imagen del compose ni de un Dockerfile"
            )
