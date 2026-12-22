#!/usr/bin/env python3
"""Corre bandit sobre el código del sitio y falla ante un problema de severidad media o alta, y
también ante un aviso suyo, aunque bandit salga con 0.

    python3 tools/ci/bandit.py

Lo corre el job `security` del CI, con bandit del lockfile de desarrollo. En local corre en la
imagen de desarrollo, que lo trae, con el árbol montado («Comandos habituales» de CONTRIBUTING.md).

Un aviso de bandit casi siempre es un `nosec` que no calla nada: el de una regla que ya no salta en
esa línea, o el de un nombre que no es una regla. bandit lo escribe en su registro y sigue, pero un
`nosec` de más callaría sin que nadie lo vea un problema que aparezca después en esa línea.

En el CI deja además una anotación de GitHub por problema, con su archivo y su línea, que GitHub
enseña junto al código. En local, la salida no cambia.

Sale con 0 si no hay problemas ni avisos, con 1 si los hay y con 2 si bandit no pudo correr.
"""

import re
import subprocess
import sys
from pathlib import Path

from annotations import annotation, in_ci

ROOT = Path(__file__).resolve().parents[2]
TARGETS = ("backend/apps", "backend/config")

# Una línea del registro de bandit que avisa: «[tester]<TAB>WARNING<TAB>el aviso».
LOG_LINE = re.compile(r"^\[\w+\]\t(WARNING|ERROR)\t(.*)$", re.M)
UNUSED_NOSEC = re.compile(r"nosec encountered \((B\d+)\), but no failed test on file (.+):(\d+)$")
UNKNOWN_RULE = re.compile(r"Test in comment: (\S+) is not a test name or id, ignoring$")


def nosec_lines(word):
    """Dónde nombra `word` un comentario `nosec` del código que se escanea."""
    pattern = re.compile(rf"nosec.*\b{re.escape(word)}\b")
    for target in TARGETS:
        for path in sorted((ROOT / target).rglob("*.py")):
            lines = path.read_text(encoding="utf-8").splitlines()
            for number, line in enumerate(lines, start=1):
                if pattern.search(line):
                    yield f"{path.relative_to(ROOT).as_posix()}:{number}"


def explain(level, text):
    """Dónde está lo que avisa bandit y cómo se arregla."""
    if match := UNUSED_NOSEC.search(text):
        rule, path, line = match.groups()
        return (
            f"{path}:{line}: el `nosec` calla {rule}, que no salta en esa línea. Quita {rule} del "
            "comentario. Si la línea tiene otra llamada que sí salta, deja solo la regla de esa; "
            "si la llamada que tapaba se movió, lleva el `nosec` a su línea."
        )
    if match := UNKNOWN_RULE.search(text):
        word = match.group(1)
        where = ", ".join(nosec_lines(word)) or "un comentario `nosec`"
        return (
            f"{where}: el `nosec` nombra «{word}», que no es una regla de bandit, y bandit lo "
            "ignora. Escribe el código o el nombre de la regla que salta en esa línea, los dos que "
            "da bandit entre corchetes en su informe."
        )
    return f"bandit avisa ({level}): {text}"


def annotate(command):
    """Una anotación por problema, con el formato propio de bandit: una línea por problema, con sus
    campos separados por tabuladores."""
    template = ["--format", "custom", "--msg-template", "{relpath}\t{line}\t{test_id}\t{msg}"]
    listing = subprocess.run(command + template, cwd=ROOT, capture_output=True, text=True)
    for row in listing.stdout.splitlines():
        if row.count("\t") != 3:
            continue
        path, line, rule, message = row.split("\t")
        print(
            annotation(
                f"{message}\nArréglalo. Si es un falso positivo, `# nosec {rule}` en la línea, con "
                "el motivo, afloja una guarda de seguridad: antes, pregúntale al dueño.\nEn local "
                "lo repite python3 tools/ci/checks.py --only bandit.",
                file=path,
                line=line,
                title=f"bandit {rule}",
            )
        )


def main():
    command = [sys.executable, "-m", "bandit", "-r", *TARGETS, "-ll"]
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    sys.stdout.write(result.stdout)
    sys.stderr.write(result.stderr)

    # bandit repite a veces el mismo aviso.
    warnings = list(dict.fromkeys(LOG_LINE.findall(result.stderr)))
    if warnings:
        print(
            "\nbandit avisó, y el CI falla con cualquier aviso suyo, aunque bandit salga con 0: "
            "un `nosec` de más callaría sin que nadie lo vea un problema nuevo en su línea."
        )
        for level, text in warnings:
            print(f"- {explain(level, text)}")

    if result.returncode == 1 and ">> Issue:" in result.stdout:
        if in_ci():
            annotate(command)
        print(
            "\nbandit encontró problemas de seguridad de severidad media o alta (arriba, cada uno "
            "con su archivo, su línea, su regla y un enlace que la explica). Arréglalos. Si uno es "
            "un falso positivo, un comentario `# nosec <regla>` en su línea lo calla, con el "
            "motivo al lado: eso afloja una guarda de seguridad, así que antes pregúntale al "
            "dueño, y el PR dice por qué."
        )
        return 1
    if result.returncode != 0:
        print(
            f"\nbandit no pudo correr (arriba, su error; salió con {result.returncode}), así que "
            "el código quedó sin revisar. Si dice «No module named bandit», este intérprete no lo "
            "tiene: instala el lockfile de desarrollo (backend/requirements-dev.txt), o corre el "
            "guion en la imagen de desarrollo («Comandos habituales» de CONTRIBUTING.md)."
        )
        return 2
    return 1 if warnings else 0


if __name__ == "__main__":
    sys.exit(main())
