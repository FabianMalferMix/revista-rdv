"""La guía de despliegue corre las órdenes de Django con la imagen desplegada y sin arrastrar
dependencias, y vuelve atrás en el orden en que se puede.

Lee docs/despliegue.md: en el contenedor de desarrollo, que solo monta backend/, se salta; la
corren el CI y tools/ci/checks.py.
"""

import re

from tests.repo_root import read

GUIDE = "docs/despliegue.md"
# Una orden `run` del servicio web, con lo que va antes que ella en su línea.
RUN_WEB = re.compile(
    r"^(?P<before>[^\n]*?)docker compose \$COMPOSE run (?P<options>[^`\n]*?)\bweb\b", re.M
)
REVERT = "manage.py migrate <app> <migración-anterior>"
PREVIOUS = "APP_VERSION=<commit-anterior> docker compose $COMPOSE up -d"


def runs_of_web(text):
    """Las órdenes `run` de `web` del texto: su línea, y lo que les falta de lo que piden."""
    found = []
    for match in RUN_WEB.finditer(text):
        missing = []
        if "APP_VERSION=" not in match.group("before"):
            missing.append("APP_VERSION=<commit> delante")
        if "--no-deps" not in match.group("options").split():
            missing.append("--no-deps antes de `web`")
        found.append((text.count("\n", 0, match.start()) + 1, missing))
    return found


def test_every_django_command_of_the_guide_runs_with_the_deployed_image():
    """Quien despliega copia las órdenes de la guía tal cual. Sin APP_VERSION, una orden corre con
    la imagen resenas-app:local, que no es la desplegada (y Compose la construye si no está); sin
    --no-deps, `run` vuelve a crear el release y migra con esa otra imagen antes de la orden."""
    runs = runs_of_web(read(GUIDE))
    assert runs, (
        f"{GUIDE} ya no tiene órdenes `docker compose $COMPOSE run … web`, y esta prueba no vigila "
        "nada: si cambió cómo se escriben, cambia RUN_WEB para que las encuentre."
    )
    wrong = [f"{GUIDE}:{line}: le falta {' y '.join(missing)}" for line, missing in runs if missing]
    assert not wrong, (
        "Una orden de Django de la guía de despliegue correría con otra imagen o volvería a correr "
        "el release:\n"
        + "\n".join(wrong)
        + "\nEscríbela como las demás: APP_VERSION=$(git rev-parse --short HEAD) docker compose "
        "$COMPOSE run --rm --no-deps --entrypoint python web manage.py …"
    )
    # Control: la orden como estaba escrita, sin las dos, se ve.
    old = "docker compose $COMPOSE run --rm --entrypoint python web manage.py createsuperuser\n"
    assert runs_of_web(old) == [
        (1, ["APP_VERSION=<commit> delante", "--no-deps antes de `web`"])
    ], "runs_of_web ya no ve una orden sin APP_VERSION ni --no-deps"


def test_going_back_reverts_the_migration_before_starting_the_previous_image():
    """Volver atrás revierte la migración con la imagen que todavía está en marcha, y después
    arranca la anterior: la imagen anterior no trae el archivo de esa migración, así que no sabría
    deshacerla, y su código correría sobre el esquema nuevo."""
    text = read(GUIDE)
    revert, previous = text.find(REVERT), text.find(PREVIOUS)
    assert revert != -1 and previous != -1, (
        f"{GUIDE}, «Volver atrás», ya no tiene «{REVERT}» o «{PREVIOUS}»: si cambió cómo se "
        "escriben, cambia REVERT y PREVIOUS para que esta prueba siga mirando su orden."
    )
    assert revert < previous, (
        f"{GUIDE}, «Volver atrás»: la imagen anterior arranca antes de revertir la migración. Pon "
        "primero la orden que la revierte, con la imagen en marcha, y después el `up -d` de la "
        "anterior."
    )
