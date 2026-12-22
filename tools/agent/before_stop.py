#!/usr/bin/env python3
"""Al terminar el turno de Claude Code (el hook Stop, en .claude/settings.json): en cada árbol con
cambios sin commit, el de la sesión y los que tocó el agente, corre `tools/ci/checks.py --fast`. Si
algo falla, no deja terminar: le da al agente el resumen, que dice qué falló, dónde y cómo se
arregla.

Es la red del hook de edición, que no ve lo que cambia una orden de la terminal.

- Si el mismo fallo vuelve después de que el agente siguió por este hook (`stop_hook_active`), deja
  terminar y se lo dice a la persona, para no dar vueltas.
- Si no puede comprobar (Docker apagado, otra corrida con el navegador en marcha), deja terminar y
  lo dice.
"""

import hashlib
import json
import subprocess
import sys
import time

from common import load_state, save_state, tree_of

# De los 120 segundos que le da .claude/settings.json, lo que pueden tardar los chequeos.
BUDGET = 100


def has_changes(tree):
    status = subprocess.run(
        ["git", "status", "--porcelain"], cwd=tree, capture_output=True, text=True
    )
    if status.returncode != 0:
        raise OSError(status.stderr.strip() or f"git status salió con {status.returncode}")
    return bool(status.stdout.strip())


def fingerprint(summaries):
    """Lo que dicen los resúmenes de lo que falló, sin los tiempos ni la carpeta de los registros,
    que cambian en cada corrida."""
    lines = [
        line
        for summary in summaries
        for line in summary.splitlines()
        if line.startswith(("    ", "  rojo:"))
    ]
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()


def red_parts(summary):
    return next((line.strip() for line in summary.splitlines() if line.startswith("  rojo:")), "")


def tell(message):
    """Deja terminar el turno, y le dice `message` a la persona."""
    print(json.dumps({"systemMessage": message}, ensure_ascii=False))
    return 0


def main():
    data = json.load(sys.stdin)
    session = data.get("session_id")
    state = load_state(session)
    trees = []
    for place in [data.get("cwd"), *state["trees"]]:
        tree = tree_of(place) if place else None
        if tree and tree not in trees:
            trees.append(tree)
    deadline = time.monotonic() + BUDGET
    red, unchecked = [], []
    for tree in trees:
        try:
            if not has_changes(tree):
                continue
        except OSError as problem:
            unchecked.append(f"{tree}: git status no contestó ({problem}).")
            continue
        command = [sys.executable, "tools/ci/checks.py", "--fast"]
        try:
            run = subprocess.run(
                command,
                cwd=tree,
                capture_output=True,
                text=True,
                timeout=max(deadline - time.monotonic(), 1),
            )
        except subprocess.TimeoutExpired:
            unchecked.append(f"{tree}: checks.py --fast no terminó en {BUDGET} s.")
            continue
        if run.returncode == 1:
            red.append((tree, run.stdout.strip()))
        elif run.returncode != 0:
            unchecked.append(f"{tree}:\n{(run.stdout + run.stderr).strip()}")

    if red:
        seen = fingerprint(summary for _, summary in red)
        if data.get("stop_hook_active") and seen == state["failure"]:
            state["failure"] = None
            save_state(session, state)
            where = "; ".join(f"en {tree}, {red_parts(summary)}" for tree, summary in red)
            return tell(
                "El turno terminó con un fallo de `python3 tools/ci/checks.py --fast` que el agente "
                f"no arregló al seguir ({where}). El CI lo rechazaría: corre esa orden en ese árbol "
                "para ver el resumen."
            )
        state["failure"] = seen
        save_state(session, state)
        report = "\n\n".join(f"== {tree}:\n{summary}" for tree, summary in red)
        also = "\n\nAdemás, no se pudo comprobar:\n" + "\n".join(unchecked) if unchecked else ""
        print(
            "Antes de terminar: `python3 tools/ci/checks.py --fast` encontró algo que el CI "
            "rechazaría. Arréglalo antes de terminar el turno; el resumen dice qué falló, dónde y "
            f"cómo se arregla.\n\n{report}{also}",
            file=sys.stderr,
        )
        return 2
    if state["failure"]:
        state["failure"] = None
        save_state(session, state)
    if unchecked:
        return tell(
            "El hook del final del turno no pudo correr `python3 tools/ci/checks.py --fast`, así "
            "que no comprobó los cambios sin commit:\n" + "\n".join(unchecked)
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
