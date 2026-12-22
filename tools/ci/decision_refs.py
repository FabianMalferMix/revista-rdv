#!/usr/bin/env python3
"""Cuenta, archivo por archivo, los identificadores de decisión, de ticket y de sesión
que hay en el código, y falla si alguno crece.

La regla («Reglas del código» en CONTRIBUTING.md): la historia y los códigos de decisión
van en el mensaje del commit, no en el código. Los que ya estaban quedan en una línea
base que solo puede bajar.

    python3 tools/ci/decision_refs.py            # comprueba (lo corre pre-commit)
    python3 tools/ci/decision_refs.py --update   # baja la línea base tras quitar algunos

Si un archivo suma identificadores, la comprobación falla y los muestra. Si resta, también
falla, para que el PR baje la línea base con --update y no quede margen para volver a subir. En el
CI, cada identificador nuevo deja además una anotación de GitHub en su archivo y su línea.

Cuenta los archivos que git rastrea y también los que aún no rastrea, salvo los que ignora: son lo
que llegaría al CI con el próximo `git add`, y así un archivo nuevo falla en local igual que allí.
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

from annotations import annotation, in_ci

ROOT = Path(__file__).resolve().parents[2]
BASELINE = Path(__file__).with_name("decision_refs_baseline.json")

# Códigos de decisión (D18, C5, hasta con tres cifras) y de ticket (B07, B119), hallazgos y
# sesiones de auditorías anteriores (S-33, qa-23); pasos, lotes, ondas, tickets y decisiones
# numeradas de planes («Lote F2-4», «Onda D», «tickets 1.2», «decisión 3»), y números de PR,
# también sueltos. Un número suelto cuenta si tiene una o dos cifras («#15»), que no pueden ser
# un color (#333 y #151515 tienen tres o más), y no sigue a «&» (la entidad HTML &#15;); con más
# cifras, solo entre paréntesis («(#147)»). Tras «%» va un byte de una dirección codificada
# («%C3%A1» es «á»), no un código.
PATTERN = re.compile(
    r"(?<!%)\b[DC]\d{1,3}\b"
    r"|(?<!%)\bB\d{2,3}\b"
    r"|\bS-\d{2}\b"
    r"|\bqa-\d+\b"
    r"|\b(?:[Tt]ickets?|[Pp]asos?|[Ll]otes?)\s+(?:\d|[A-H]\b|[A-Z]{1,3}-?\d)"
    r"|\b[Oo]ndas?\s+[A-H]\b"
    r"|\b[Dd]ecisi[oó]n(?:es)?\s+\d"
    r"|\b[Hh]allazgos?\b"
    r"|\bPR\s*#\d+"
    r"|(?<![&\w#])#\d{1,2}\b"
    r"|\(#\d+\)"
)

# Las reglas de bandit también son una B con tres cifras: la lista que sigue a `nosec` («# nosec
# B308, B703») le dice a bandit qué avisos callar, y no nombra tickets. Se quita antes de buscar
# códigos; lo demás de la línea se busca igual.
NOSEC_RULES = re.compile(r"\bnosec\b:?(?:[\s,]*\bB\d{3}\b)+")

# La documentación, las migraciones, los datos y lo de terceros pueden citarlos; el código no.
# pyproject.toml nombra reglas de ruff (C4, C90…), que no son decisiones. Esta guarda y su
# prueba los llevan de muestra.
EXCLUDED = re.compile(
    r"\.md$"
    r"|(?:^|/)pyproject\.toml$"
    r"|/migrations/"
    r"|^backend/static/vendor/"
    r"|^backend/datos_de_desarrollo/"
    r"|^backend/tests/infra/saved_ci_run/"
    r"|^backend/apps/devtools/management/commands/textos_largos/"
    r"|^tools/ux/(?:linea-base|final)/"
    r"|^tools/ci/decision_refs"
    r"|^backend/tests/infra/test_decision_refs\.py$"
)


def annotate(path, number, token):
    """En el CI, la anotación de un identificador nuevo, junto a su línea."""
    if in_ci():
        message = (
            f"«{token}» es un identificador de decisión, de ticket o de sesión. Esa historia va en "
            "el mensaje del commit: quítalo de la línea.\nEn local lo repite "
            "python3 tools/ci/decision_refs.py."
        )
        print(annotation(message, file=path, line=number, title="Identificador en el código"))


def git_files(*options):
    listing = subprocess.run(
        ["git", "ls-files", "-z", *options], cwd=ROOT, check=True, capture_output=True
    ).stdout.decode()
    return [name for name in listing.split("\0") if name and not EXCLUDED.search(name)]


def files_to_check():
    return git_files("--cached", "--others", "--exclude-standard")


def find_refs(path):
    try:
        text = (ROOT / path).read_text(encoding="utf-8")
    except (UnicodeDecodeError, FileNotFoundError, IsADirectoryError):
        return []
    return [
        (number, match.group(0), line.strip())
        for number, line in enumerate(text.splitlines(), start=1)
        for match in PATTERN.finditer(NOSEC_RULES.sub("nosec", line))
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--update", action="store_true", help="baja la línea base")
    args = parser.parse_args()

    refs = {path: found for path in files_to_check() if (found := find_refs(path))}
    current = {path: len(found) for path, found in refs.items()}
    if not BASELINE.exists():
        baseline = None
    else:
        baseline = json.loads(BASELINE.read_text(encoding="utf-8"))

    if baseline is not None:
        grown = {p: n for p, n in current.items() if n > baseline.get(p, 0)}
        if grown:
            print("Identificadores de decisión, de ticket o de sesión nuevos en el código.")
            print("Esa historia va en el mensaje del commit. Si el archivo solo se renombró,")
            print(f"renombra también su entrada en {BASELINE.relative_to(ROOT)}.\n")
            untracked = set(git_files("--others", "--exclude-standard"))
            for path, count in sorted(grown.items()):
                note = ""
                if path in untracked:
                    note = (
                        " — git aún no lo rastrea: si no va al repositorio, ignóralo en "
                        ".git/info/exclude"
                    )
                print(f"{path}: {count} (la línea base admite {baseline.get(path, 0)}){note}")
                for number, token, line in refs[path]:
                    print(f"  {path}:{number}: «{token}» en: {line[:100]}")
                    annotate(path, number, token)
            return 1

    if args.update or baseline is None:
        content = json.dumps(dict(sorted(current.items())), ensure_ascii=False, indent=2)
        BASELINE.write_text(content + "\n", encoding="utf-8")
        print(f"Línea base: {sum(current.values())} identificadores en {len(current)} archivos.")
        return 0

    stale = {p: n for p, n in baseline.items() if current.get(p, 0) < n}
    if stale:
        print("La línea base quedó por encima de lo que hay. Bájala con")
        print("  python3 tools/ci/decision_refs.py --update")
        for path, count in sorted(stale.items()):
            print(f"  {path}: {current.get(path, 0)} (la línea base dice {count})")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
