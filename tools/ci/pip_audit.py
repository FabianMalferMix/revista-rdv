#!/usr/bin/env python3
"""Corre pip-audit sobre el lockfile de desarrollo y falla ante un aviso de seguridad, salvo los
de tools/ci/pip_audit_exceptions.txt, cada uno atado a la versión del paquete que lo justifica.

    python3 tools/ci/pip_audit.py

Lo corre el job `test` del CI. pip-audit tiene que estar instalado en el intérprete que corre el
guion, en la versión de tools/ci/versions.env: con otra, el resultado podría no ser el del CI, y
el guion no audita. Cómo correrlo en local, en «Comandos habituales» de CONTRIBUTING.md.

Audita backend/requirements-dev.txt, que fija lo de producción y lo de desarrollo. Una excepción
vale mientras ese lockfile fije la versión que nombra: si el paquete cambia de versión, el guion
falla y pide quitarla, para que no sobreviva a su motivo.

Sale con 0 si no hay avisos sin excepción, con 1 si los hay o si una excepción no vale, y con 2 si
no pudo auditar.
"""

import importlib.metadata
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOCKFILE = ROOT / "backend" / "requirements-dev.txt"
EXCEPTIONS = Path(__file__).with_name("pip_audit_exceptions.txt")
VERSIONS = Path(__file__).with_name("versions.env")

# Una línea del lockfile que fija un paquete, como «pillow==13.0.0 \»: las de los hashes y los
# comentarios empiezan con espacios o con «#».
PINNED = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)==([^\s;\\]+)", re.M)
# Una línea de tools/ci/versions.env, como la carga el CI.
VARIABLE = re.compile(r"^([A-Z][A-Z0-9_]*)=(\S+)$", re.M)
# El nombre de un aviso, como lo da pip-audit: CVE-2026-137940, GHSA-rr9w-vmjp-9cg9, PYSEC-2024-1.
ADVISORY = re.compile(r"^(?:CVE|GHSA|PYSEC)-[\w-]+$")
EXACT_PIN = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)==([^\s=]+)$")
# Lo que dice pip-audit cuando encuentra avisos: «Found 1 known vulnerability in 1 package».
FOUND = re.compile(r"Found \d+ known vulnerabilit")


def normalize(name):
    """El nombre de un paquete como lo compara pip: sin mayúsculas, y «_» y «.» como «-»."""
    return re.sub(r"[-_.]+", "-", name).lower()


def relative(path):
    return path.relative_to(ROOT).as_posix()


def report(message):
    """Escribe un fallo. En el CI va como anotación de GitHub, que se ve junto al paso."""
    if os.environ.get("GITHUB_ACTIONS") == "true":
        escaped = message.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
        print(f"::error title=pip-audit::{escaped}")
    else:
        print(message)


def locked_versions():
    """{paquete: versión} de lo que fija el lockfile."""
    text = LOCKFILE.read_text(encoding="utf-8")
    return {normalize(name): version for name, version in PINNED.findall(text)}


def check_exceptions(locked):
    """Los avisos de las excepciones que valen, y qué está mal en las demás."""
    valid, problems = [], []
    lines = EXCEPTIONS.read_text(encoding="utf-8").splitlines()
    for number, line in enumerate(lines, start=1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        advisory, pin, reason = [*line.split(maxsplit=2), "", ""][:3]
        place = f"{relative(EXCEPTIONS)}:{number}"
        pinned = EXACT_PIN.match(pin)
        if not ADVISORY.match(advisory):
            problems.append(
                f"{place}: «{advisory}» no es el nombre de un aviso. Cada línea empieza con el "
                "que da pip-audit (CVE-…, GHSA-… o PYSEC-…), sigue con el paquete y su versión "
                "exacta (pillow==13.0.0) y termina con el motivo."
            )
        elif not pinned:
            problems.append(
                f"{place}: la excepción de {advisory} no fija una versión exacta («{pin}»). "
                f"Escribe el paquete con la versión que fija {relative(LOCKFILE)}, como "
                "pillow==13.0.0: así la excepción caduca sola cuando el paquete cambia de versión."
            )
        elif not reason.strip():
            problems.append(
                f"{place}: la excepción de {advisory} no dice por qué. Escribe el motivo tras la "
                "versión: qué toca el aviso y por qué no alcanza al sitio. Una excepción afloja "
                "una guarda de seguridad: antes de añadirla, pregúntale al dueño."
            )
        elif (current := locked.get(normalize(pinned[1]))) != pinned[2]:
            name, version = pinned.groups()
            now = f"fija {name}=={current}" if current else f"ya no trae {name}"
            problems.append(
                f"{place}: la excepción de {advisory} vale para {name}=={version}, pero "
                f"{relative(LOCKFILE)} {now}. pip-audit detiene el CI ante un aviso de seguridad "
                "en una dependencia, y una excepción solo vale para la versión que la justifica: "
                "quita esa línea. Si la versión nueva sigue afectada y sin corrección, vuelve a "
                "ponerla con esa versión y su motivo; eso afloja una guarda de seguridad, así que "
                "antes pregúntale al dueño."
            )
        else:
            valid.append(advisory)
    return valid, problems


def installed_pip_audit():
    """La versión de pip-audit de este intérprete, o None si no lo tiene."""
    try:
        return importlib.metadata.version("pip-audit")
    except importlib.metadata.PackageNotFoundError:
        return None


def main():
    advisories, problems = check_exceptions(locked_versions())
    if problems:
        for problem in problems:
            report(problem)
        return 1

    expected = dict(VARIABLE.findall(VERSIONS.read_text(encoding="utf-8")))["PIP_AUDIT_VERSION"]
    installed = installed_pip_audit()
    if installed != expected:
        found = f"tiene la {installed}" if installed else "no lo tiene"
        report(
            f"pip-audit no auditó: {relative(VERSIONS)} fija pip-audit {expected}, y "
            f"{sys.executable} {found}. Con otra versión, el resultado podría no ser el del CI. "
            f"Instálala con: {sys.executable} -m pip install pip-audit=={expected}"
        )
        return 2

    ignored = [arg for advisory in advisories for arg in ("--ignore-vuln", advisory)]
    command = [sys.executable, "-m", "pip_audit", "-r", relative(LOCKFILE), *ignored]
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    sys.stdout.write(result.stdout)
    sys.stderr.write(result.stderr)
    if result.returncode == 0:
        return 0
    if FOUND.search(result.stdout + result.stderr):
        report(
            f"pip-audit encontró avisos de seguridad en lo que fija {relative(LOCKFILE)} (arriba, "
            "cada paquete con su aviso y la versión que lo corrige). Sube cada paquete a una "
            "versión corregida. Si es una dependencia directa, sube su versión mínima en "
            "backend/requirements.in o backend/requirements-dev.in, y recompila los lockfiles. Si "
            "llega con otro paquete (en el lockfile, su «# via» lo nombra), no lo añadas a los "
            ".in: recompila los lockfiles con -P paquete==versión («Dependencias», en "
            "CONTRIBUTING.md). Si aún no hay versión corregida y el aviso no alcanza al sitio, la "
            f"excepción va en {relative(EXCEPTIONS)}, con la versión y el motivo: afloja una "
            "guarda de seguridad, así que antes pregúntale al dueño."
        )
        return 1
    report(
        f"pip-audit no pudo auditar {relative(LOCKFILE)} (arriba, su error; salió con "
        f"{result.returncode}), así que las dependencias quedaron sin revisar. Si falta la red o "
        "no encontró un paquete, vuelve a correrlo; si se repite, su error dice qué falta."
    )
    return 2


if __name__ == "__main__":
    sys.exit(main())
