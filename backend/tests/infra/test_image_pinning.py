"""Las imágenes de contenedor van fijadas por digest.

Un tag como `postgres:16` o `python:3.12-slim` es MUTABLE: el mismo texto puede resolver
mañana a una imagen distinta, así que ni la construcción es reproducible ni se puede
afirmar qué se está ejecutando. Con el digest fijado, además, Dependabot propone cada imagen
nueva; con un tag sin componente de parche no tendría nada que proponer.

Estas comprobaciones son de formato y no consultan la red: existen para que nadie
desfije una imagen sin darse cuenta.

DÓNDE CORREN: en el CI, que hace checkout del repositorio completo y lanza pytest desde
`backend/`, de modo que la raíz queda accesible. En el contenedor de desarrollo se
SALTAN, porque solo monta `backend/` y los ficheros de la raíz no existen ahí. El salto
es explícito (`pytest.skip` con motivo) y no un falso verde.
"""

import re

import pytest
from django.conf import settings

RAIZ = settings.BASE_DIR.parent

DOCKERFILES = ["backend/Dockerfile", "infra/backup/Dockerfile"]
COMPOSES = ["docker-compose.yml", "docker-compose.prod.yml", "docker-compose.override.yml"]

_FROM = re.compile(r"^FROM\s+(\S+)", re.MULTILINE)
_IMAGE = re.compile(r"^\s*image:\s*(\S+)", re.MULTILINE)
_DIGEST = re.compile(r"@sha256:[0-9a-f]{64}$")
# La imagen que construye el propio compose (`build: ./backend`) no se descarga de ningún
# registro: su etiqueta es la del commit desplegado (APP_VERSION) y el digest no aplica.
OWN_IMAGE = "resenas-app:"


def _leer(relativa):
    ruta = RAIZ / relativa
    if not ruta.exists():
        pytest.skip(f"{relativa} no existe en este árbol")
    return ruta.read_text(encoding="utf-8")


@pytest.mark.parametrize("relativa", DOCKERFILES)
def test_las_imagenes_base_van_por_digest(relativa):
    """Cada `FROM` de los Dockerfile que nombra una imagen de un registro (con `:` o `/`; las etapas
    internas no) va fijado por digest: una etiqueta es mutable, y la construcción podría traer otra
    imagen sin que nadie lo notara."""
    for imagen in _FROM.findall(_leer(relativa)):
        # Los stages internos (`FROM base AS dev`) no son imágenes remotas.
        if "/" not in imagen and ":" not in imagen:
            continue
        assert _DIGEST.search(imagen), f"{relativa}: {imagen} no está fijada por digest"


@pytest.mark.parametrize("relativa", COMPOSES)
def test_las_imagenes_de_compose_van_por_digest(relativa):
    """Cada `image:` de los compose va fijada por digest, salvo la que construye el propio compose
    (`resenas-app`) y las que vienen de una variable: con una etiqueta, el despliegue podría
    arrancar otra imagen que la probada."""
    for imagen in _IMAGE.findall(_leer(relativa)):
        if imagen.startswith("$") or imagen.startswith(OWN_IMAGE):
            continue
        assert _DIGEST.search(imagen), f"{relativa}: {imagen} no está fijada por digest"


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
        del_repositorio |= set(_FROM.findall(_leer(relativa)))
    for relativa in COMPOSES:
        del_repositorio |= set(_IMAGE.findall(_leer(relativa)))
    for ruta in sorted(carpeta.glob("*.yml")):
        for imagen in _imagenes_de_workflow(ruta.read_text(encoding="utf-8")):
            if imagen.startswith("$") or imagen.startswith(OWN_IMAGE):
                continue
            assert _DIGEST.search(imagen) and imagen in del_repositorio, (
                f"{ruta.name}: {imagen} no es una imagen del compose ni de un Dockerfile"
            )
