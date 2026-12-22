"""La guarda de los identificadores de decisión, de ticket y de sesión (tools/ci/decision_refs.py).

La corre pre-commit en el job hygiene del CI. Aquí se carga como módulo sobre un árbol de prueba,
y la lista de archivos de git, que la imagen no trae, sale de ese árbol.
"""

import json
import shutil
import subprocess
import sys
from types import SimpleNamespace

import pytest

from tests.repo_root import load, locate

CODE = "backend/apps/content/views.py"


@pytest.fixture
def guard(tmp_path, monkeypatch):
    """`guard(archivos, línea_base)`: la guarda sobre un árbol con esos archivos, que son los que
    lista git, y esa línea base. Devuelve con qué código sale."""
    module = load("tools/ci/decision_refs.py")
    monkeypatch.setattr(module, "ROOT", tmp_path)
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    monkeypatch.setattr(module, "BASELINE", tmp_path / "baseline.json")
    monkeypatch.setattr(sys, "argv", ["decision_refs.py"])

    def run(files, baseline):
        for name, text in files.items():
            (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
            (tmp_path / name).write_text(text, encoding="utf-8")
        (tmp_path / "baseline.json").write_text(json.dumps(baseline), encoding="utf-8")
        listing = SimpleNamespace(stdout="\0".join(files).encode())
        monkeypatch.setattr(module, "subprocess", SimpleNamespace(run=lambda *a, **k: listing))
        return module.main()

    return run


def test_a_new_identifier_in_the_code_fails_and_says_where(guard, capsys):
    files = {CODE: "x = 1\n# Como se decidió en D18, la portada va primero.\n"}
    assert guard(files, {}) == 1
    out = capsys.readouterr().out
    assert f"{CODE}: 1 (la línea base admite 0)" in out
    assert f"{CODE}:2: «D18»" in out
    # Control: la misma línea, ya contada en la línea base, pasa.
    assert guard(files, {CODE: 1}) == 0


def test_in_the_ci_each_new_identifier_is_an_annotation_on_its_line(guard, capsys, monkeypatch):
    """GitHub la enseña junto a la línea: quien abre el PR ve dónde está sin leer el registro."""
    files = {CODE: "x = 1\n# Como se decidió en D18, la portada va primero.\n"}
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    assert guard(files, {}) == 1
    annotations = [line for line in capsys.readouterr().out.splitlines() if line.startswith("::")]
    assert annotations == [
        f"::error file={CODE},line=2,title=Identificador en el código::«D18» es un identificador "
        "de decisión, de ticket o de sesión. Esa historia va en el mensaje del commit: quítalo de "
        "la línea.%0AEn local lo repite python3 tools/ci/decision_refs.py."
    ]
    # Control: en local, el mismo identificador falla igual, sin anotación.
    monkeypatch.delenv("GITHUB_ACTIONS")
    assert guard(files, {}) == 1
    out = capsys.readouterr().out
    assert f"{CODE}:2: «D18»" in out and "::error" not in out


def test_a_baseline_above_the_count_has_to_be_lowered(guard, capsys):
    """Así no queda margen para que vuelva a subir."""
    assert guard({CODE: "# D18\n"}, {CODE: 2}) == 1
    out = capsys.readouterr().out
    assert "Bájala con" in out and f"{CODE}: 1 (la línea base dice 2)" in out


def test_documents_migrations_colours_and_entities_do_not_count(guard, capsys):
    """Los documentos y las migraciones pueden citar decisiones, y un color, una entidad HTML o un
    byte de una dirección codificada no son un código; en el código, un número con una o dos
    cifras o entre paréntesis, sí, y un código suelto también."""
    quiet = {
        "docs/notas.md": "Se decidió en D18 (#147).\n",
        "backend/apps/content/migrations/0002_datos.py": "# B07\n",
        "backend/static/css/sitio.css": ".a { color: #333; background: #151515; }\n",
        "backend/templates/pie.html": "<p>&#15; &#147;</p>\n",
        "backend/apps/site/views.py": 'URL = "/buscar/?q=Poes%C3%ADa+%D0%B0+%B10"\n',
    }
    assert guard(quiet, {}) == 0
    # Control: en el código, los números de PR y los códigos sueltos cuentan.
    files = {**quiet, CODE: "# Visto en #15 y en (#147); lo pide C3, como B10.\n"}
    assert guard(files, {}) == 1
    assert f"{CODE}: 4 (la línea base admite 0)" in capsys.readouterr().out


def test_three_digit_codes_count_but_the_rules_a_nosec_silences_do_not(guard, capsys):
    """Los tickets y las decisiones con tres cifras cuentan como los demás. Las reglas de bandit
    también son una B con tres cifras: la lista que sigue a `nosec` no cuenta, y lo demás de esa
    línea, sí."""
    quiet = {CODE: "x = mark_safe(y)  # nosec B308, B703\nz = mark_safe(w)  # nosec: B703\n"}
    assert guard(quiet, {}) == 0
    # Control: un ticket y una decisión con tres cifras cuentan, también tras la lista de un nosec.
    files = {CODE: "# Lo pide B119, como C100.\nx = mark_safe(y)  # nosec B308, B703 (B126)\n"}
    assert guard(files, {}) == 1
    out = capsys.readouterr().out
    assert f"{CODE}: 3 (la línea base admite 0)" in out
    assert f"{CODE}:2: «B126»" in out


@pytest.mark.skipif(
    shutil.which("git") is None, reason="la imagen de desarrollo no trae git: la corre el CI"
)
def test_a_new_file_counts_before_git_add_unless_git_ignores_it(tmp_path):
    """Lo que git aún no rastrea llega al CI con el próximo `git add`: falla en local antes, igual
    que fallaría allí. Lo que git ignora no llega nunca, y no cuenta."""
    repo = tmp_path / "repo"
    script = repo / "tools" / "ci" / "decision_refs.py"
    script.parent.mkdir(parents=True)
    shutil.copy(locate("tools/ci/decision_refs.py"), script)
    # Importa a su vecina, la que escribe las anotaciones del CI, como cuando corre en el repositorio.
    shutil.copy(locate("tools/ci/annotations.py"), script.with_name("annotations.py"))
    script.with_name("decision_refs_baseline.json").write_text("{}\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    (repo / "nuevo.py").write_text("# Como se decidió en D18.\n", encoding="utf-8")

    def run():
        return subprocess.run(
            [sys.executable, str(script)], cwd=repo, capture_output=True, text=True
        )

    result = run()
    assert result.returncode == 1 and "nuevo.py:1: «D18»" in result.stdout, result.stdout
    assert "git aún no lo rastrea: si no va al repositorio, ignóralo en" in result.stdout
    # Control: el mismo archivo, ignorado por .gitignore, no cuenta.
    (repo / ".gitignore").write_text("nuevo.py\n", encoding="utf-8")
    result = run()
    assert result.returncode == 0, result.stdout
