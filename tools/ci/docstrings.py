#!/usr/bin/env python3
"""Cuenta, archivo por archivo, las pruebas de backend/tests/ sin docstring, y falla si alguna
crece.

La regla 10 («Reglas del código» en CONTRIBUTING.md): cada prueba dice en su docstring qué vigila
y por qué importa. Así, quien la ve en rojo tras un cambio sabe qué protegía antes de tocar el
valor esperado. Las que ya estaban sin él quedan en una línea base que solo puede bajar: ganan su
docstring cuando se tocan.

    python3 tools/ci/docstrings.py            # comprueba (lo corre pre-commit)
    python3 tools/ci/docstrings.py --update   # baja la línea base tras escribir algunos

Cuenta como prueba lo que recoge pytest: las funciones `test…` de los archivos `test_*.py` y los
métodos `test…` de sus clases `Test…`. Una prueba con varios casos cuenta una vez. Si un archivo
suma pruebas sin docstring, la comprobación falla y dice dónde están. Si resta, también falla, para
que el PR baje la línea base con --update y no quede margen para volver a subir. --update nunca la
sube.

Sale con 0 si todo está en su línea base, con 1 si no, y con 2 si no pudo contar.
"""

import argparse
import ast
import json
import subprocess
import sys
from pathlib import Path

from annotations import annotation, in_ci

ROOT = Path(__file__).resolve().parents[2]
BASELINE = Path(__file__).with_name("docstrings_baseline.json")
TESTS = "backend/tests"
EXAMPLE = '''\
    def test_a_draft_is_not_in_the_feed(client):
        """Un borrador no sale en el feed: si saliera, cualquiera leería un texto sin publicar."""'''


def annotate(path, line, name, count, allowed):
    """En el CI, la anotación de una prueba sin docstring de un archivo que pasó su línea base,
    junto a su línea."""
    if in_ci():
        message = (
            f"{name} no dice en su docstring qué vigila. En este archivo, sin docstring: {count} "
            f"(la línea base admite {allowed}). Escríbele, como primera línea, una o dos frases: "
            "qué comprueba y qué se rompería si fallara.\nEn local lo repite "
            "python3 tools/ci/docstrings.py."
        )
        print(annotation(message, file=path, line=line, title="Prueba sin docstring"))


class CannotCount(Exception):
    """No se pudo contar: el mensaje dice por qué y cómo se arregla."""


def listed_files():
    """Los archivos de prueba que llegan al CI: los que git rastrea y los nuevos que no ignora,
    que llegarán con el próximo `git add`."""
    try:
        listing = subprocess.run(
            ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", TESTS],
            cwd=ROOT,
            check=True,
            capture_output=True,
        ).stdout.decode()
    except (FileNotFoundError, subprocess.CalledProcessError) as error:
        raise CannotCount(
            f"`git ls-files` no pudo listar {TESTS} ({error}). Corre el guion desde un árbol del "
            "repositorio, con git instalado."
        ) from None
    names = {name for name in listing.split("\0") if name}
    return sorted(
        name for name in names if Path(name).name.startswith("test_") and name.endswith(".py")
    )


def undocumented(path):
    """[(línea, nombre)] de las pruebas del archivo sin docstring."""
    try:
        tree = ast.parse((ROOT / path).read_text(encoding="utf-8"), filename=path)
    except FileNotFoundError:
        return []
    except SyntaxError as error:
        raise CannotCount(
            f"{path}:{error.lineno}: Python no puede leerlo ({error.msg}). Arregla la sintaxis "
            "del archivo y vuelve a correr el guion."
        ) from None
    found = []

    def visit(body, prefix=""):
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if node.name.startswith("test") and ast.get_docstring(node) is None:
                    found.append((node.lineno, prefix + node.name))
            elif isinstance(node, ast.ClassDef) and node.name.startswith("Test"):
                visit(node.body, f"{prefix}{node.name}.")

    visit(tree.body)
    return found


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--update", action="store_true", help="baja la línea base")
    args = parser.parse_args(argv)
    try:
        missing = {path: found for path in listed_files() if (found := undocumented(path))}
    except CannotCount as problem:
        print(f"No se pudieron contar las pruebas sin docstring: {problem}")
        return 2
    current = {path: len(found) for path, found in missing.items()}
    baseline_name = BASELINE.relative_to(ROOT).as_posix()
    if BASELINE.exists():
        baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
    elif args.update:
        baseline = None
    else:
        print(
            f"Falta {baseline_name}, la línea base de las pruebas sin docstring: sin ella, esta "
            "guarda no puede comparar. Recupérala de git (`git checkout -- "
            f"{baseline_name}`); si de verdad hay que crearla, `python3 tools/ci/docstrings.py "
            "--update`, y di en el PR por qué."
        )
        return 1

    if baseline is not None:
        grown = {path: count for path, count in current.items() if count > baseline.get(path, 0)}
        if grown:
            print(
                "Pruebas sin docstring de más en backend/tests/. Cada prueba dice en su docstring "
                "qué vigila y por qué importa (regla 10 de CLAUDE.md): así, quien la vea en rojo "
                "tras un cambio sabe qué protegía antes de tocar el valor esperado.\n"
            )
            for path, count in sorted(grown.items()):
                print(
                    f"{path}: {count} sin docstring (la línea base admite {baseline.get(path, 0)})"
                )
                for line, name in missing[path]:
                    print(f"  {path}:{line}: {name}")
                    annotate(path, line, name, count, baseline.get(path, 0))
            print(
                "\nEscribe en cada una, como primera línea, una o dos frases: qué comprueba y qué "
                f"se rompería si fallara. Por ejemplo:\n{EXAMPLE}\n\nSi el archivo solo se "
                f"renombró, renombra también su entrada en {baseline_name}. Subir la línea base "
                "afloja esta guarda: --update no la sube, y si de verdad hace falta, se edita a "
                "mano y el PR dice por qué."
            )
            return 1

    if args.update:
        content = json.dumps(dict(sorted(current.items())), ensure_ascii=False, indent=2)
        BASELINE.write_text(content + "\n", encoding="utf-8")
        print(
            f"Línea base: {sum(current.values())} pruebas sin docstring en {len(current)} archivos."
        )
        return 0

    stale = {path: count for path, count in baseline.items() if current.get(path, 0) < count}
    if stale:
        print(
            f"{baseline_name} quedó por encima de lo que hay: alguien escribió docstrings, o se "
            "borró o renombró un archivo. Bájala, para que no quede margen para una prueba nueva "
            "sin docstring:\n  python3 tools/ci/docstrings.py --update"
        )
        for path, count in sorted(stale.items()):
            print(f"  {path}: {current.get(path, 0)} (la línea base dice {count})")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
