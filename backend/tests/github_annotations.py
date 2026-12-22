"""Un plugin de pytest para el CI: una anotación de GitHub Actions por prueba fallida, que GitHub
enseña junto a su archivo y su línea. Lo carga backend/conftest.py, y no importa Django, para que
una prueba pueda correrlo en una sesión de pytest propia.

Solo escribe con GITHUB_ACTIONS=true: en local, la salida no cambia. Corre en el proceso que reúne
los resultados, así que también da una anotación por fallo con pytest-xdist.

`annotation` es una copia de tools/ci/annotations.py, que este módulo no puede importar porque en
el contenedor de desarrollo tools/ no está: backend/tests/infra/test_annotations.py vigila que las
dos escriban lo mismo.
"""

import os
from pathlib import Path

# Cuando el fallo no es de la prueba misma, el título lo dice.
PHASES = {
    "setup": "al prepararla",
    "teardown": "al cerrarla",
    "collect": "al reunir las pruebas del archivo",
}


def annotation(message, level="error", **properties):
    """La línea de una anotación. `properties` son `file`, `line`, `col` y `title`; las vacías no
    se escriben. En el mensaje se escapan `%`, el retorno y el salto de línea; en las propiedades,
    también `:` y `,`."""

    def escaped(text, prop):
        text = str(text).replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
        return text.replace(":", "%3A").replace(",", "%2C") if prop else text

    fields = ",".join(
        f"{name}={escaped(value, True)}"
        for name, value in properties.items()
        if value is not None and value != ""
    )
    return f"::{level}{' ' + fields if fields else ''}::{escaped(message, False)}"


def _failed_line(report, path):
    """La línea del archivo de la prueba donde falló: la de la última entrada de la traza que está
    en ese archivo. Si la traza no la da, la de la definición de la prueba."""
    line = report.location[1] + 1 if report.location[1] is not None else None
    traceback = getattr(report.longrepr, "reprtraceback", None)
    for entry in getattr(traceback, "reprentries", []):
        location = getattr(entry, "reprfileloc", None)
        if location is not None and Path(location.path).as_posix().endswith(path):
            line = location.lineno
    return line


def _first_line(report):
    crash = getattr(report.longrepr, "reprcrash", None)
    text = crash.message if crash is not None else str(report.longrepr)
    lines = text.strip().splitlines()
    return lines[0] if lines else "falló"


def failure_annotations(reports, rootdir):
    """Una anotación por informe fallido: el archivo desde la raíz del repositorio (la carpeta de
    arriba de `rootdir`, que es backend/), la línea donde falló, el nombre de la prueba de título, y
    la primera línea del error con la orden que la repite."""
    rootdir = Path(rootdir)
    lines = []
    for report in reports:
        path = report.location[0]
        title = report.nodeid.split("::", 1)[-1]
        if report.when in PHASES:
            title = f"{title} ({PHASES[report.when]})"
        lines.append(
            annotation(
                f"{_first_line(report)}\nPara repetirla: pytest {report.nodeid}, desde backend/.",
                file=Path(os.path.relpath(rootdir / path, rootdir.parent)).as_posix(),
                line=_failed_line(report, path),
                title=title,
            )
        )
    return lines


def pytest_terminal_summary(terminalreporter):
    if os.environ.get("GITHUB_ACTIONS") != "true":
        return
    reports = [
        *terminalreporter.stats.get("failed", []),
        *terminalreporter.stats.get("error", []),
    ]
    for line in failure_annotations(reports, terminalreporter.config.rootpath):
        terminalreporter.write_line(line)
