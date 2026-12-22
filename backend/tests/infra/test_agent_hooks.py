"""Los hooks de Claude Code del repositorio (.claude/settings.json): tras cada edición, ruff o
ESLint sobre el archivo, y al terminar el turno, checks.py --fast donde haya cambios sin commit.

Cada prueba le da al guion la entrada JSON que describe la documentación de los hooks, en un árbol
temporal. ruff corre directo: está en la imagen de desarrollo y en el job test del CI. Las del
final del turno necesitan git, que la imagen no trae: las corre el CI.
"""

import json
import os
import shutil
import subprocess
import sys
import time

import pytest

from tests.repo_root import locate

needs_git = pytest.mark.skipif(
    shutil.which("git") is None, reason="la imagen de desarrollo no trae git: la corre el CI"
)


def hook(name, event, tmp_path):
    """Corre el guion del hook con `event` en la entrada, como lo corre Claude Code."""
    env = {**os.environ, "XDG_RUNTIME_DIR": str(tmp_path / "run"), "HOME": str(tmp_path)}
    env["CHECKS_CORRIDAS"] = str(tmp_path / "corridas.txt")
    return subprocess.run(
        [sys.executable, str(locate(f"tools/agent/{name}"))],
        input=json.dumps(event),
        capture_output=True,
        text=True,
        env=env,
    )


def edited(path, session="sesion-de-prueba"):
    return {
        "session_id": session,
        "transcript_path": "/tmp/transcript.jsonl",
        "cwd": str(path.parent),
        "hook_event_name": "PostToolUse",
        "tool_name": "Edit",
        "tool_input": {"file_path": str(path), "old_string": "x", "new_string": "y"},
        "tool_response": {"filePath": str(path), "success": True},
    }


def stopping(cwd, active=False, session="sesion-de-prueba"):
    return {
        "session_id": session,
        "transcript_path": "/tmp/transcript.jsonl",
        "cwd": str(cwd),
        "hook_event_name": "Stop",
        "stop_hook_active": active,
    }


def a_tree(root, pyproject=None, gitfile=False):
    """Un árbol de este repositorio: su .git (una carpeta, o el archivo de una copia de git
    worktree), tools/ci/checks.py, el lockfile y la configuración de ruff de backend/."""
    root.mkdir(parents=True)
    if gitfile:
        (root / ".git").write_text("gitdir: /otro/lugar/.git/worktrees/copia\n", encoding="utf-8")
    else:
        (root / ".git").mkdir()
    for name in ("tools/ci/checks.py", "backend/requirements-dev.txt"):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(locate(name), root / name)
    config = root / "backend" / "pyproject.toml"
    if pyproject is None:
        shutil.copy(locate("backend/pyproject.toml"), config)
    else:
        config.write_text(pyproject, encoding="utf-8")
    return root


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_an_edit_the_ci_would_reject_comes_back_with_its_file_line_and_rule(tmp_path):
    """El agente se entera en la misma edición, con el archivo, la línea y la regla, de lo que
    el CI rechazaría minutos después del push; y de cómo se arregla."""
    tree = a_tree(tmp_path / "arbol")
    module = write(tree / "backend" / "apps" / "nuevo.py", "import os\n")
    result = hook("after_edit.py", edited(module), tmp_path)
    assert result.returncode == 2, result.stderr
    assert "backend/apps/nuevo.py:1:8: F401" in result.stderr
    assert "ruff, que corre en el job test del CI, rechaza backend/apps/nuevo.py" in result.stderr
    assert (
        "Cómo se arregla:" in result.stderr and "check --fix backend/apps/nuevo.py" in result.stderr
    )
    # Control: el mismo archivo, arreglado, pasa en silencio.
    write(module, "import os\n\nprint(os.sep)\n")
    result = hook("after_edit.py", edited(module), tmp_path)
    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")


def test_a_file_without_a_check_passes_in_silence_and_the_tree_is_remembered(tmp_path):
    """Un archivo que nada revisa no interrumpe al agente; su árbol queda anotado para que el
    hook del final del turno lo revise entero."""
    tree = a_tree(tmp_path / "arbol")
    # Un documento con lo que en Python sería un error.
    note = write(tree / "docs" / "nota.md", "import os\n")
    result = hook("after_edit.py", edited(note), tmp_path)
    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")
    # Para el hook del final del turno, que revisa los árboles que tocó el agente.
    state = tmp_path / "run" / "resenas-hooks" / "sesion-de-prueba.json"
    assert json.loads(state.read_text(encoding="utf-8"))["trees"] == [str(tree)]


def test_a_worktree_copy_is_checked_with_its_own_configuration(tmp_path):
    """Una copia de `git worktree` puede llevar otra configuración de ruff que la principal:
    revisarla con la de la principal daría errores que su CI no da, o callaría los que sí."""
    rules = '[tool.ruff]\nline-length = 100\n\n[tool.ruff.lint]\nselect = ["F"]\n'
    main = a_tree(tmp_path / "principal", pyproject=rules)
    copy = a_tree(tmp_path / "copia", pyproject=rules + 'ignore = ["F401"]\n', gitfile=True)
    for tree, expected in ((main, 2), (copy, 0)):
        module = write(tree / "backend" / "apps" / "nuevo.py", "import os\n")
        result = hook("after_edit.py", edited(module), tmp_path)
        assert result.returncode == expected, (tree, result.stderr)
    # Control: la copia sí se revisa, y lo que su configuración no apaga, falla.
    module = write(copy / "backend" / "apps" / "nuevo.py", "print(sin_definir)\n")
    result = hook("after_edit.py", edited(module), tmp_path)
    assert result.returncode == 2 and "F821" in result.stderr, result.stderr


def test_when_it_cannot_check_it_does_not_block_and_tells_the_agent_why(tmp_path):
    """Sin ESLint instalado, bloquear dejaría al agente sin poder editar: el hook lo deja
    seguir y le dice qué falta y cómo se instala."""
    tree = a_tree(tmp_path / "arbol")
    script = write(tree / "backend" / "static" / "js" / "nuevo.js", "var a = 1;\n")
    result = hook("after_edit.py", edited(script), tmp_path)
    assert result.returncode == 0, result.stderr
    context = json.loads(result.stdout)["hookSpecificOutput"]
    assert context["hookEventName"] == "PostToolUse"
    assert "No pude revisar backend/static/js/nuevo.js" in context["additionalContext"]
    assert "npm ci" in context["additionalContext"]


# Un checks.py de mentira para el árbol temporal: cumple su contrato (sale con 0, 1 o 2, y el
# resumen va en la salida) y su parte «identificadores» corre la guarda de verdad.
FAKE_CHECKS = """
import os, subprocess, sys
from pathlib import Path

with open(os.environ["CHECKS_CORRIDAS"], "a", encoding="utf-8") as log:
    log.write(" ".join(sys.argv[1:]) + "\\n")
if Path("docker-apagado").exists():
    print("No se comprobó nada: Docker no contesta (Cannot connect to the Docker daemon).")
    sys.exit(2)
if Path("sin-comprobar").exists():
    # Como el resumen de verdad: cada corrida tarda otro tiempo y deja sus registros en otra
    # carpeta, y las partes que no pudo comprobar van en su línea.
    parts = Path("sin-comprobar").read_text(encoding="utf-8").strip()
    folder = f"/tmp/registros/{os.getpid()}"
    print(f"Resumen, en {os.getpid() % 60} s. El registro de cada parte está en {folder}/.")
    print(f"  sin comprobar: {parts}")
    for part in parts.split(", "):
        print()
        print(f"{part}, sin comprobar (job hygiene del CI).")
        print(f"  Por qué, de {folder}/{part}.log:")
        print("    falta tools/ux/node_modules: enlaza el del árbol principal.")
    sys.exit(2)
guard = subprocess.run(
    [sys.executable, "tools/ci/decision_refs.py"], capture_output=True, text=True
)
if guard.returncode == 0:
    sys.exit(0)
print("Resumen, en 1 s. El registro de cada parte está en /tmp/registros/.")
print("  rojo: identificadores")
print()
print("identificadores, rojo (job hygiene del CI).")
for line in guard.stdout.splitlines():
    print("    " + line)
sys.exit(1)
"""


def a_repository(root):
    root.mkdir()
    git = ["git", "-C", str(root), "-c", "user.name=prueba", "-c", "user.email=p@example.invalid"]
    subprocess.run([*git, "init", "-q"], check=True)
    write(root / "tools" / "ci" / "checks.py", FAKE_CHECKS)
    shutil.copy(locate("tools/ci/decision_refs.py"), root / "tools" / "ci" / "decision_refs.py")
    # Importa a su vecina, la que escribe las anotaciones del CI, como cuando corre en el repositorio.
    shutil.copy(locate("tools/ci/annotations.py"), root / "tools" / "ci" / "annotations.py")
    write(root / "tools" / "ci" / "decision_refs_baseline.json", "{}\n")
    write(root / "backend" / "config" / "texto.py", "TEXTO = 1\n")
    subprocess.run([*git, "add", "."], check=True)
    subprocess.run([*git, "commit", "-q", "-m", "inicio"], check=True)
    return root


@needs_git
def test_at_the_end_without_changes_it_lets_the_turn_end_in_under_a_second(tmp_path):
    """Sin cambios que revisar, el final del turno no espera a checks.py: si esperara, cada
    respuesta corta tardaría lo que tarda una corrida."""
    repository = a_repository(tmp_path / "repo")
    started = time.monotonic()
    result = hook("before_stop.py", stopping(repository), tmp_path)
    assert time.monotonic() - started < 1
    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")
    assert not (tmp_path / "corridas.txt").exists(), "corrió checks.py sin cambios que revisar"
    # Control: con un cambio, sí corre, y con --fast.
    write(repository / "backend" / "config" / "texto.py", "TEXTO = 2\n")
    assert hook("before_stop.py", stopping(repository), tmp_path).returncode == 0
    assert (tmp_path / "corridas.txt").read_text(encoding="utf-8") == "--fast\n"


@needs_git
def test_at_the_end_a_change_the_ci_would_reject_keeps_the_turn_going(tmp_path):
    """El agente no da por terminado un turno que el CI rechazaría: sigue, con el motivo, y lo
    arregla antes de contestar."""
    repository = a_repository(tmp_path / "repo")
    write(repository / "backend" / "config" / "texto.py", f"TEXTO = 1  # Lo decidió la D{18}.\n")
    result = hook("before_stop.py", stopping(repository), tmp_path)
    assert result.returncode == 2
    assert "Antes de terminar: `python3 tools/ci/checks.py --fast` encontró" in result.stderr
    assert f"backend/config/texto.py:1: «D{18}»" in result.stderr
    # Control: arreglado, deja terminar.
    write(repository / "backend" / "config" / "texto.py", "TEXTO = 2\n")
    result = hook("before_stop.py", stopping(repository, active=True), tmp_path)
    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")


@needs_git
def test_the_same_failure_after_going_on_lets_the_turn_end_and_tells_the_person(tmp_path):
    """Si el agente siguió y no lo arregló, otra vuelta no lo arreglaría: el turno termina, y
    la persona lo sabe, en vez de un bucle sin fin."""
    repository = a_repository(tmp_path / "repo")
    write(repository / "backend" / "config" / "texto.py", f"TEXTO = 1  # D{18}\n")
    assert hook("before_stop.py", stopping(repository), tmp_path).returncode == 2
    result = hook("before_stop.py", stopping(repository, active=True), tmp_path)
    assert result.returncode == 0
    message = json.loads(result.stdout)["systemMessage"]
    assert "que el agente no arregló al seguir" in message and "rojo: identificadores" in message
    # Control: un fallo distinto, aunque siga por el hook, no deja terminar.
    assert hook("before_stop.py", stopping(repository), tmp_path).returncode == 2
    write(repository / "backend" / "config" / "texto.py", f"TEXTO = 1  # D{19}\n")
    assert hook("before_stop.py", stopping(repository, active=True), tmp_path).returncode == 2


@needs_git
def test_without_docker_it_lets_the_turn_end_and_says_so(tmp_path):
    """Sin Docker no se puede comprobar: bloquear dejaría el turno sin fin, y callarlo lo
    daría por bueno. El turno termina y la persona sabe que quedó sin revisar."""
    repository = a_repository(tmp_path / "repo")
    write(repository / "backend" / "config" / "texto.py", "TEXTO = 2\n")
    write(repository / "docker-apagado", "")
    result = hook("before_stop.py", stopping(repository), tmp_path)
    assert result.returncode == 0
    message = json.loads(result.stdout)["systemMessage"]
    assert "no pudo correr `python3 tools/ci/checks.py --fast`" in message
    assert "Docker no contesta" in message


@needs_git
def test_what_it_could_not_check_is_told_once_until_it_changes(tmp_path):
    """Un «sin comprobar» que sale igual al final de cada turno se deja de leer: se dice la
    primera vez, con el arreglo que trae el resumen, y otra vez solo si cambia lo que no se pudo
    comprobar o si vuelve a pasar después de una corrida en verde."""
    repository = a_repository(tmp_path / "repo")
    write(repository / "backend" / "config" / "texto.py", "TEXTO = 2\n")
    write(repository / "sin-comprobar", "eslint\n")

    def told():
        result = hook("before_stop.py", stopping(repository), tmp_path)
        assert result.returncode == 0, f"un «sin comprobar» no deja de terminar: {result.stderr}"
        return json.loads(result.stdout)["systemMessage"] if result.stdout else ""

    first = told()
    assert "sin comprobar: eslint" in first, first
    assert "enlaza el del árbol principal" in first, (
        "el aviso perdió el arreglo que trae el resumen de checks.py: sin él, la persona no sabe "
        "qué hacer. El aviso debe llevar el resumen entero."
    )
    assert "No lo repetirá" in first, first
    assert told() == "", (
        "el mismo «sin comprobar» se volvió a decir en el turno siguiente. La huella que recuerda "
        "before_stop.py debe quedarse con el árbol y las partes, sin el tiempo ni la carpeta de los "
        "registros, que cambian en cada corrida."
    )
    # Control: si cambia lo que no se pudo comprobar, se dice.
    write(repository / "sin-comprobar", "eslint, pruebas\n")
    assert "sin comprobar: eslint, pruebas" in told(), "un motivo nuevo de «sin comprobar» se calló"
    # Control: tras una corrida en verde, el mismo motivo, el último que se dijo, se vuelve a decir.
    (repository / "sin-comprobar").unlink()
    assert told() == "", "una corrida en verde no dice nada"
    write(repository / "sin-comprobar", "eslint, pruebas\n")
    assert "sin comprobar: eslint, pruebas" in told(), (
        "después de una corrida en verde, el mismo «sin comprobar» se calló: el hook debe olvidar "
        "la huella cuando todo se vuelve a comprobar."
    )


@needs_git
def test_a_worktree_whose_only_change_is_its_link_to_the_packages_is_not_checked(tmp_path):
    """Vigila que el enlace a node_modules que lleva cada copia de trabajo no cuente como un
    cambio: si contara, cada final de turno correría checks.py en cada copia sin cambios, y esas
    corridas de más podaban el registro de la que estaba en marcha."""
    repository = a_repository(tmp_path / "repo")
    git = [
        "git",
        "-C",
        str(repository),
        "-c",
        "user.name=prueba",
        "-c",
        "user.email=p@example.invalid",
    ]
    shutil.copy(locate(".gitignore"), repository / ".gitignore")
    subprocess.run([*git, "add", ".gitignore"], check=True)
    subprocess.run([*git, "commit", "-q", "-m", "lo que no se sigue"], check=True)
    (tmp_path / "paquetes").mkdir()
    (repository / "tools" / "ux").mkdir()
    (repository / "tools" / "ux" / "node_modules").symlink_to(tmp_path / "paquetes")
    assert hook("before_stop.py", stopping(repository), tmp_path).returncode == 0
    assert not (tmp_path / "corridas.txt").exists(), "el enlace a node_modules contó como un cambio"
    # Control: un archivo nuevo junto al enlace sí se revisa.
    write(repository / "tools" / "ux" / "medir.mjs", "export {};\n")
    assert hook("before_stop.py", stopping(repository), tmp_path).returncode == 0
    assert (tmp_path / "corridas.txt").read_text(encoding="utf-8") == "--fast\n"
