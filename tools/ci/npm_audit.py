#!/usr/bin/env python3
"""Corre npm audit sobre el lockfile de tools/ux y falla ante un aviso de seguridad alto o crítico,
salvo los de tools/ci/npm_audit_exceptions.txt, cada uno atado a la versión del paquete que lo
justifica.

    python3 tools/ci/npm_audit.py

Lo corre el job `navegador` del CI, tras `npm ci`, y tools/ci/checks.py. Lee solo el lockfile
(`npm audit --package-lock-only`), así que no necesita node_modules, pero sí la red: pregunta al
registro de npm. Los avisos moderados y bajos se listan sin detener nada, porque tools/ux no se
despliega: corre en desarrollo y en el CI.

Una excepción vale mientras el lockfile fije la versión que nombra: si el paquete cambia de versión,
el guion falla y pide quitarla, para que no sobreviva a su motivo.

Sale con 0 si no hay avisos altos ni críticos sin excepción, con 1 si los hay o si una excepción no
vale, y con 2 si no pudo auditar.
"""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOOLS = ROOT / "tools" / "ux"
LOCKFILE = TOOLS / "package-lock.json"
EXCEPTIONS = Path(__file__).with_name("npm_audit_exceptions.txt")

# El nombre de un aviso de npm: el de la base de avisos de GitHub, como GHSA-ghv9-86vm-4v8m.
ADVISORY = re.compile(r"^GHSA(?:-[23456789cfghjmpqrvwx]{4}){3}$")
# Un paquete con su versión exacta, también con ámbito: cross-spawn==7.0.6, @eslint/js==10.0.1.
EXACT_PIN = re.compile(r"^((?:@[a-z0-9._-]+/)?[a-z0-9._-]+)==(\d[^\s=]*)$")
BLOCKING = ("critical", "high")
SEVERITY = {
    "critical": "crítico",
    "high": "alto",
    "moderate": "moderado",
    "low": "bajo",
    "info": "informativo",
}


class CannotAudit(Exception):
    """Lo que impide auditar: npm sin instalar, o sin red."""


def relative(path):
    return path.relative_to(ROOT).as_posix()


def report(message, level="error"):
    """Escribe un aviso. En el CI va como anotación de GitHub, que se ve junto al paso."""
    if os.environ.get("GITHUB_ACTIONS") == "true":
        escaped = message.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
        print(f"::{level} title=npm audit::{escaped}")
    else:
        print(message)


def locked_packages():
    """{ruta en node_modules: versión} de lo que fija el lockfile, también lo anidado."""
    packages = json.loads(LOCKFILE.read_text(encoding="utf-8")).get("packages", {})
    return {
        path: package["version"]
        for path, package in packages.items()
        if "node_modules/" in path and "version" in package
    }


def locked_versions(packages):
    """{paquete: {versiones}}: un paquete puede estar fijado en más de una versión."""
    versions = {}
    for path, version in packages.items():
        versions.setdefault(path.rsplit("node_modules/", 1)[1], set()).add(version)
    return versions


def check_exceptions(locked):
    """{(aviso, paquete, versión)} de las excepciones que valen, y qué está mal en las demás."""
    valid, problems = set(), []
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
                "de la base de avisos de GitHub (GHSA-…), el del enlace que da npm audit, sigue "
                "con el paquete y su versión exacta (cross-spawn==7.0.6) y termina con el motivo."
            )
        elif not pinned:
            problems.append(
                f"{place}: la excepción de {advisory} no fija una versión exacta («{pin}»). "
                f"Escribe el paquete con la versión que fija {relative(LOCKFILE)}, como "
                "cross-spawn==7.0.6: así la excepción caduca sola cuando el paquete cambia de "
                "versión."
            )
        elif not reason.strip():
            problems.append(
                f"{place}: la excepción de {advisory} no dice por qué. Escribe el motivo tras la "
                "versión: qué toca el aviso y por qué no alcanza a tools/ux. Una excepción afloja "
                "una guarda de seguridad: antes de añadirla, pregúntale al dueño."
            )
        elif pinned[2] not in locked.get(pinned[1], set()):
            name, version = pinned.groups()
            current = sorted(locked.get(name, set()))
            now = f"fija {name} {' y '.join(current)}" if current else f"ya no trae {name}"
            problems.append(
                f"{place}: la excepción de {advisory} vale para {name}=={version}, pero "
                f"{relative(LOCKFILE)} {now}. npm audit detiene el CI ante un aviso alto o "
                "crítico, y una excepción solo vale para la versión que la justifica: quita esa "
                "línea. Si la versión nueva sigue afectada y sin corrección, vuelve a ponerla con "
                "esa versión y su motivo; eso afloja una guarda de seguridad, así que antes "
                "pregúntale al dueño."
            )
        else:
            valid.add((advisory, *pinned.groups()))
    return valid, problems


def audit():
    """El informe de npm audit, o un CannotAudit con lo que impidió hacerlo."""
    npm = shutil.which("npm")
    if npm is None:
        raise CannotAudit("npm no está en el PATH: instala Node (el de tools/ux/README.md).")
    command = [npm, "audit", "--json", "--package-lock-only"]
    result = subprocess.run(command, cwd=TOOLS, capture_output=True, text=True)
    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError:
        data = {}
    if "vulnerabilities" not in data:
        detail = (data.get("error") or {}).get("summary") or result.stderr.strip()[-300:]
        raise CannotAudit(
            f"npm audit no dio su informe (salió con {result.returncode}: {detail}). Suele ser "
            "la red: pregunta al registro de npm. Vuelve a correrlo; si sigue, corre "
            f"`npm audit --package-lock-only` en {relative(TOOLS)} para ver el error entero."
        )
    return data


def findings(data, packages):
    """(aviso, paquete, versión, gravedad, título, enlace) de cada aviso de cada paquete fijado."""
    found = []
    for name, entry in data["vulnerabilities"].items():
        nodes = entry.get("nodes", [])
        versions = sorted({packages[node] for node in nodes if node in packages})
        for via in entry.get("via", []):
            # Un texto es el nombre de otro paquete, por el que llega el aviso: ese paquete tiene
            # su propia entrada.
            if not isinstance(via, dict):
                continue
            advisory = via.get("url", "").rstrip("/").rsplit("/", 1)[-1]
            for version in versions:
                found.append(
                    (advisory, name, version, via.get("severity"), via.get("title"), via.get("url"))
                )
    return found


def main():
    packages = locked_packages()
    excepted, problems = check_exceptions(locked_versions(packages))
    if problems:
        for problem in problems:
            report(problem)
        return 1
    try:
        data = audit()
    except CannotAudit as problem:
        report(f"npm audit no auditó: {problem}")
        return 2
    blocking = 0
    for advisory, name, version, severity, title, url in findings(data, packages):
        if (advisory, name, version) in excepted:
            print(f"Exceptuado: {advisory} en {name}=={version} ({relative(EXCEPTIONS)}).")
            continue
        level = SEVERITY.get(severity, severity)
        if severity in BLOCKING:
            blocking += 1
            report(
                f"{relative(LOCKFILE)} fija {name}=={version}, con un aviso {level}: "
                f"{advisory}, «{title}» ({url}). Sube el paquete a una versión corregida: "
                f"`npm audit fix --package-lock-only` en {relative(TOOLS)} sube lo que cabe en los "
                f"rangos de package.json; si no cabe, `npm ls {name}` dice qué paquete lo trae, y "
                f"se sube ese. Si aún no hay versión corregida y el aviso no alcanza a "
                f"{relative(TOOLS)}, la excepción va en {relative(EXCEPTIONS)}, con la versión y el "
                "motivo: afloja una guarda de seguridad, así que antes pregúntale al dueño."
            )
        else:
            report(
                f"{relative(LOCKFILE)} fija {name}=={version}, con un aviso {level}: "
                f"{advisory}, «{title}» ({url}). No detiene el CI, porque {relative(TOOLS)} no "
                "se despliega; súbelo cuando puedas.",
                level="warning",
            )
    if blocking:
        return 1
    print(f"npm audit: ningún aviso alto ni crítico en {relative(LOCKFILE)}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
