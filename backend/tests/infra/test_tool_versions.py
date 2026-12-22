"""Las versiones de las herramientas son las mismas donde se repiten.

El CI instala Python con la versión de .python-version, y la imagen parte de una base de
Python: si divergieran, el CI probaría con otro intérprete que el de producción. pip va
fijado en el Dockerfile, en cada job del CI que lo instala y en el lockfile de desarrollo, con
la misma versión. bandit va fijado solo en el lockfile: el CI lo instala desde ahí, como la
imagen de desarrollo. Lo que el CI instala aparte (pip-audit, pre-commit, gitleaks y trivy) va
fijado en tools/ci/versions.env, que el CI carga en el entorno y los guiones leen; la versión de
gitleaks se repite en .pre-commit-config.yaml.

Leen archivos de la raíz del repositorio: corren en el CI y se saltan en el contenedor de
desarrollo, que solo monta backend/.
"""

import re

import pytest
from django.conf import settings

RAIZ = settings.BASE_DIR.parent
_PIP = re.compile(r"(?<![\w-])pip==([\d.]+)")
# Una línea de tools/ci/versions.env, como la carga el CI en el entorno.
_VARIABLE = re.compile(r"^([A-Z][A-Z0-9_]*)=(\S+)$")


def _read(relative):
    path = RAIZ / relative
    if not path.exists():
        pytest.skip(f"{relative} vive en la raíz del repositorio, fuera del contenedor")
    return path.read_text(encoding="utf-8")


def _workflows():
    folder = RAIZ / ".github" / "workflows"
    if not folder.exists():
        pytest.skip("los workflows viven en la raíz del repositorio, fuera del contenedor")
    return "\n".join(path.read_text(encoding="utf-8") for path in sorted(folder.glob("*.yml")))


def _versions():
    lines = _read("tools/ci/versions.env").splitlines()
    return dict(match.groups() for line in lines if (match := _VARIABLE.match(line)))


def _jobs():
    """{job: su bloque} de cada workflow, por la sangría: PyYAML solo llega a la imagen de rebote."""
    folder = RAIZ / ".github" / "workflows"
    texts = (path.read_text(encoding="utf-8") for path in sorted(folder.glob("*.yml")))
    blocks = (re.search(r"^jobs:\n((?:(?:  .*)?\n)+)", text, re.M).group(1) for text in texts)
    return {
        job: body
        for block in blocks
        for job, body in re.findall(r"^  ([\w-]+):\n((?:(?:    .*)?\n)*)", block, re.M)
    }


def _uses(name, text):
    return re.search(rf"\$\{{?{name}\b", text)


def test_the_ci_python_is_the_image_python():
    version = _read(".python-version").strip()
    base = re.search(r"^FROM python:(\d+\.\d+)", _read("backend/Dockerfile"), re.M)
    assert base and version == base.group(1)
    # Ningún job fija otra: todos la leen de .python-version.
    workflows = _workflows()
    assert "python-version-file: .python-version" in workflows
    assert "python-version:" not in workflows


def test_pip_is_pinned_to_one_version():
    dockerfile, workflows = _read("backend/Dockerfile"), _workflows()
    lockfile = _read("backend/requirements-dev.txt")
    # Control positivo: cada uno lo fija.
    assert _PIP.search(dockerfile) and _PIP.search(workflows) and _PIP.search(lockfile)
    assert len(set(_PIP.findall(dockerfile + workflows + lockfile))) == 1
    assert "--upgrade pip" not in dockerfile + workflows


def test_bandit_is_pinned_only_in_the_dev_lockfile():
    lockfile, workflows = _read("backend/requirements-dev.txt"), _workflows()
    assert re.search(r"^bandit==[\d.]+ ", lockfile, re.M)
    assert "python tools/ci/bandit.py" in workflows  # control positivo: el CI lo corre
    # Ningún workflow lo instala por su nombre, con otra versión o con la última.
    assert not re.search(r"install\b[^\n]*\bbandit\b", workflows)


def test_each_line_of_versions_env_is_a_variable_or_a_comment():
    lines = _read("tools/ci/versions.env").splitlines()
    for number, line in enumerate(lines, start=1):
        assert not line or line.startswith("#") or _VARIABLE.match(line), (
            f"tools/ci/versions.env:{number}: «{line}» no es un comentario ni NOMBRE=valor. El CI "
            "solo carga en el entorno las líneas con esa forma, y una versión que no carga deja "
            "el paso que la usa sin versión: escríbela así, sin comillas ni espacios."
        )
    assert "PIP_AUDIT_VERSION" in _versions()  # control positivo: las lee


def test_the_ci_tool_versions_live_only_in_versions_env():
    """Un dato, una fuente: las versiones y las sumas que el CI usa salen de versions.env, y cada
    job que las usa lo carga."""
    versions, workflows = _versions(), _workflows()
    for name, value in versions.items():
        assert value not in workflows, (
            f"{value}, el valor de {name}, está escrito en un workflow: va solo en "
            f"tools/ci/versions.env, que el CI carga en el entorno. Usa ${{{name}}}."
        )
        assert _uses(name, workflows), (
            f"Ningún workflow usa {name}, de tools/ci/versions.env: quítalo de ahí, o úsalo "
            "donde haga falta."
        )
    for job, block in _jobs().items():
        used = [name for name in versions if _uses(name, block)]
        assert not used or 'tools/ci/versions.env >> "$GITHUB_ENV"' in block, (
            f"El job {job} usa {', '.join(used)} sin cargar tools/ci/versions.env, y se quedaría "
            "sin versión: añádele el paso «Versiones de las herramientas», tras el checkout."
        )


def test_the_pre_commit_gitleaks_is_the_ci_gitleaks():
    """El gancho de pre-commit no puede leer versions.env: esta prueba ata su copia."""
    config = _read(".pre-commit-config.yaml")
    rev = re.search(r"repo: https://github\.com/gitleaks/gitleaks\n\s+rev: v(\S+)", config)
    assert rev, "No encontré el gancho de gitleaks en .pre-commit-config.yaml."
    ci = _versions()["GITLEAKS_VERSION"]
    assert rev.group(1) == ci, (
        f"El gancho de gitleaks de .pre-commit-config.yaml es la v{rev.group(1)}, y el CI corre "
        f"la {ci} (GITLEAKS_VERSION, en tools/ci/versions.env): en local y en el CI buscarían "
        "secretos con reglas distintas. Pon las dos en la misma versión; en versions.env, también "
        "GITLEAKS_SHA256, la suma de su archivo linux_x64."
    )
