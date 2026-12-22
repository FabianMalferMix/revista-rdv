"""Lo que comparten los hooks de Claude Code de este repositorio (.claude/settings.json): dónde
empieza el árbol de un archivo y qué recuerda la sesión entre un hook y otro.

El estado de la sesión, los árboles que tocó el agente y el último fallo que vio el hook del final
del turno, va fuera del repositorio, en $XDG_RUNTIME_DIR/resenas-hooks/<sesión>.json, o en la
carpeta temporal del sistema si esa variable no existe.
"""

import json
import os
import re
import tempfile
from pathlib import Path


def tree_of(path):
    """La raíz del árbol de git de `path`, si es un árbol de este repositorio; si no, None.

    El árbol empieza donde está `.git`: una carpeta en el árbol principal y un archivo en una copia
    de `git worktree`. Se busca sin git, que la imagen de desarrollo no trae.
    """
    path = Path(path).resolve()
    for folder in (path, *path.parents):
        if (folder / ".git").exists():
            return folder if (folder / "tools" / "ci" / "checks.py").is_file() else None
    return None


def state_path(session):
    base = Path(os.environ.get("XDG_RUNTIME_DIR") or tempfile.gettempdir()) / "resenas-hooks"
    # El identificador de la sesión llega en la entrada del hook: solo letras, cifras y guiones,
    # para que no pueda salir de la carpeta.
    name = re.sub(r"[^A-Za-z0-9_-]", "", str(session or "")) or "sin-sesion"
    return base / f"{name}.json"


def load_state(session):
    """Lo que recuerda la sesión: los árboles que tocó el agente, la huella del último fallo en
    rojo y la de lo último que no se pudo comprobar."""
    try:
        state = json.loads(state_path(session).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        state = {}
    return {
        "trees": list(state.get("trees", [])),
        "failure": state.get("failure"),
        "unchecked": state.get("unchecked"),
    }


def save_state(session, state):
    path = state_path(session)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    path.write_text(json.dumps(state), encoding="utf-8")
