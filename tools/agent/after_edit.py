#!/usr/bin/env python3
"""Tras cada edición de Claude Code (el hook PostToolUse de Edit y Write, en .claude/settings.json),
revisa el archivo tocado como lo revisa el CI. Si falla, se lo dice al agente en el mismo turno:
sale con 2, con el error en stderr, que Claude Code le muestra.

- Un .py de backend/ o de tools/: ruff check y ruff format --check, con la configuración de su
  árbol (backend/pyproject.toml o tools/ruff.toml) y en la versión que fija el lockfile.
- Un guion de las carpetas que revisa ESLint en el CI: ESLint, con su configuración.
- Cualquier otro archivo: nada.

No reescribe el archivo: uno que cambia solo obliga a releerlo antes de la siguiente edición, y
ese cambio no lo decidió nadie. Si no puede comprobar, no bloquea: se lo dice al agente, con cómo
arreglarlo. Y anota el árbol para el hook del final del turno (before_stop.py).

ruff corre en la máquina, y no en la imagen de desarrollo: revisa una edición en dos décimas de
segundo, en vez de las siete de un contenedor, y no depende de que Docker esté arriba. Si no está
el ruff de la versión del lockfile, se instala una vez en ~/.cache/resenas-checks/, verificado
con las sumas del lockfile.
"""

import importlib.util
import json
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from common import load_state, save_state, tree_of

CACHE = Path.home() / ".cache" / "resenas-checks"
SCRIPTS = (".js", ".mjs", ".cjs")


class CannotCheck(Exception):
    """No se pudo comprobar: el mensaje dice por qué y cómo se arregla."""


def locked(tree, package):
    """La versión de `package` que fija backend/requirements-dev.txt, y su bloque con las sumas."""
    lockfile = tree / "backend" / "requirements-dev.txt"
    lines = lockfile.read_text(encoding="utf-8").splitlines()
    for start, line in enumerate(lines):
        if line.startswith(f"{package}=="):
            block = [line]
            while block[-1].rstrip().endswith("\\"):
                block.append(lines[start + len(block)])
            return line.split("==", 1)[1].split()[0], "\n".join(block) + "\n"
    raise CannotCheck(f"{lockfile} no fija {package}, y el CI lo instala de ahí.")


def ruff_binary(tree):
    """El ruff de la versión del lockfile: el del PATH si es esa (en la imagen y en el CI), o uno
    instalado en la caché."""
    version, block = locked(tree, "ruff")
    found = shutil.which("ruff")
    if found:
        reported = subprocess.run([found, "--version"], capture_output=True, text=True).stdout
        if reported.split()[-1:] == [version]:
            return found
    binary = CACHE / f"ruff-{version}" / "bin" / "ruff"
    if binary.exists():
        return str(binary)
    CACHE.mkdir(parents=True, exist_ok=True)
    # Se instala aparte y después se le da su nombre: dos hooks a la vez no se pisan.
    staging = Path(tempfile.mkdtemp(prefix=f"ruff-{version}-", dir=CACHE))
    try:
        requirements = staging / "requirements.txt"
        requirements.write_text(block, encoding="utf-8")
        pip = [str(staging / "venv" / "bin" / "pip"), "install", "--quiet"]
        pip += ["--disable-pip-version-check", "--require-hashes", "--no-deps"]
        for command in (
            [sys.executable, "-m", "venv", str(staging / "venv")],
            [*pip, "--only-binary", ":all:", "-r", str(requirements)],
        ):
            result = subprocess.run(command, capture_output=True, text=True)
            if result.returncode != 0:
                raise CannotCheck(
                    f"no se pudo instalar ruff {version} en {CACHE}: "
                    f"{result.stderr.strip()[-300:]} Si falta la red, vuelve a intentarlo con ella."
                )
        try:
            (staging / "venv").rename(binary.parent.parent)
        except OSError as problem:
            if not binary.exists():  # si existe, otro hook lo dejó antes
                raise CannotCheck(
                    f"no se pudo dejar ruff en {binary.parent.parent}: {problem}"
                ) from None
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    return str(binary)


def check_python(tree, relative):
    ruff = ruff_binary(tree)
    found = []
    for command in (
        [ruff, "check", "--no-cache", "--force-exclude", "--output-format=concise", relative],
        [ruff, "format", "--no-cache", "--check", "--force-exclude", relative],
    ):
        result = subprocess.run(command, cwd=tree, capture_output=True, text=True)
        if result.returncode == 1:
            found.append(result.stdout.strip())
        elif result.returncode != 0:
            raise CannotCheck(f"ruff no corrió: {(result.stdout + result.stderr).strip()[-300:]}")
    if not found:
        return None
    again = f"{shlex.quote(ruff)} {{}} {shlex.quote(relative)}"
    return (
        f"ruff, que corre en el job test del CI, rechaza {relative}:\n"
        + "\n".join(found)
        + "\nCómo se arregla: corrígelo en el archivo. Lo marcado con [*] lo arregla "
        f"`{again.format('check --fix')}`, y el formato, `{again.format('format')}`, desde "
        f"{tree}. Si usas esas órdenes, vuelve a leer el archivo antes de editarlo otra vez."
    )


def eslint_settings(tree):
    """Las carpetas y la configuración de ESLint del CI, de tools/ci/checks.py de ese árbol."""
    spec = importlib.util.spec_from_file_location("resenas_checks", tree / "tools/ci/checks.py")
    checks = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(checks)
    folders = [folder for group in checks.ESLINT_TARGETS for folder in group]
    return folders, checks.ESLINT_CONFIG


def check_script(tree, relative):
    folders, config = eslint_settings(tree)
    if not any(relative.startswith(f"{folder}/") for folder in folders):
        return None
    eslint = tree / "tools" / "ux" / "node_modules" / ".bin" / "eslint"
    if not eslint.exists():
        raise CannotCheck(
            f"ESLint no está en {eslint.parent.parent}. Lo instala `npm ci` en tools/ux; en una "
            "copia de git worktree, basta un enlace a la carpeta node_modules del árbol principal."
        )
    if not shutil.which("node"):
        raise CannotCheck("node no está en el PATH, y ESLint corre con él.")
    command = [str(eslint), "-c", config, "--no-warn-ignored", relative]
    result = subprocess.run(command, cwd=tree, capture_output=True, text=True)
    if result.returncode == 0:
        return None
    if result.returncode != 1:
        raise CannotCheck(f"ESLint no corrió: {(result.stdout + result.stderr).strip()[-300:]}")
    return (
        f"ESLint, que corre en el job navegador del CI, rechaza {relative}:\n"
        f"{result.stdout.strip()}\n"
        "Cómo se arregla: corrígelo en el archivo; cada línea dice dónde, qué y la regla. "
        f"`{shlex.join(command[:3] + ['--fix', relative])}`, desde {tree}, arregla una parte: si "
        "la usas, vuelve a leer el archivo antes de editarlo otra vez."
    )


def main():
    data = json.load(sys.stdin)
    name = (data.get("tool_input") or {}).get("file_path") or ""
    path = Path(name).resolve() if name else None
    if path is None or not path.is_file():
        return 0
    tree = tree_of(path)
    if tree is None:
        return 0
    session = data.get("session_id")
    state = load_state(session)
    if str(tree) not in state["trees"]:
        state["trees"].append(str(tree))
        save_state(session, state)
    relative = path.relative_to(tree).as_posix()
    try:
        if relative.endswith(".py") and relative.startswith(("backend/", "tools/")):
            problem = check_python(tree, relative)
        elif relative.endswith(SCRIPTS):
            problem = check_script(tree, relative)
        else:
            return 0
    except CannotCheck as reason:
        context = (
            f"No pude revisar {relative} como lo revisa el CI: {reason} Revísalo con "
            f"`python3 tools/ci/checks.py --fast`, desde {tree}."
        )
        output = {"hookEventName": "PostToolUse", "additionalContext": context}
        print(json.dumps({"hookSpecificOutput": output}, ensure_ascii=False))
        return 0
    if problem:
        print(problem, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
