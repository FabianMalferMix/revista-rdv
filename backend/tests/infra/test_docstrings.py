"""La guarda de las pruebas sin docstring (tools/ci/docstrings.py).

La corren pre-commit, en el job hygiene del CI, y `checks.py`. Aquí se carga como módulo sobre un
árbol de prueba, y la lista de archivos de git, que la imagen no trae, sale de ese árbol.
"""

import json
import subprocess
from types import SimpleNamespace

import pytest

from tests.repo_root import load

FILE = "backend/tests/site/test_portada.py"
GUARANTEE = "backend/tests/content/test_permissions.py"
LISTED = f"# Seguridad\n{GUARANTEE}\n"
DOCUMENTED = '''\
def test_the_cover_shows_the_latest_issue(client):
    """La portada enseña el último número: si no, nadie vería lo nuevo."""
    assert client
'''
UNDOCUMENTED = """\
def test_the_cover_links_to_the_catalogue(client):
    assert client
"""
NOW_DOCUMENTED = '''\
def test_the_cover_links_to_the_catalogue(client):
    """La portada lleva al catálogo: si no, las publicaciones quedan escondidas."""
    assert client
'''


@pytest.fixture
def guard(tmp_path, monkeypatch):
    """`guard(archivos, línea_base, *opciones, guarantees="")`: la guarda sobre un árbol con esos
    archivos, que son los que lista git, esa línea base y esa lista de archivos de garantías (None:
    no se escribe). Devuelve con qué código sale; `guard.baseline()` da la línea base que quedó."""
    module = load("tools/ci/docstrings.py")
    monkeypatch.setattr(module, "ROOT", tmp_path)
    monkeypatch.setattr(module, "BASELINE", tmp_path / "tools/ci/docstrings_baseline.json")
    monkeypatch.setattr(module, "GUARANTEES", tmp_path / "tools/ci/docstrings_guarantees.txt")
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    module.BASELINE.parent.mkdir(parents=True)

    def run(files, baseline, *options, guarantees=""):
        for name, text in files.items():
            (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
            (tmp_path / name).write_text(text, encoding="utf-8")
        if baseline is not None:
            module.BASELINE.write_text(json.dumps(baseline), encoding="utf-8")
        if guarantees is not None:
            module.GUARANTEES.write_text(guarantees, encoding="utf-8")
        listing = SimpleNamespace(stdout="\0".join(files).encode())
        fake = SimpleNamespace(
            run=lambda *a, **k: listing, CalledProcessError=subprocess.CalledProcessError
        )
        monkeypatch.setattr(module, "subprocess", fake)
        return module.main(list(options))

    run.baseline = lambda: json.loads(module.BASELINE.read_text(encoding="utf-8"))
    return run


def test_a_new_test_without_a_docstring_fails_and_says_where_and_what_to_write(guard, capsys):
    """Sin docstring, quien vea la prueba en rojo tras un cambio no sabe qué protegía, y puede
    copiar el valor nuevo sin preguntárselo: la guarda dice cuál es y qué escribirle."""
    files = {FILE: f"{DOCUMENTED}\n\n{UNDOCUMENTED}"}
    assert guard(files, {}) == 1
    out = capsys.readouterr().out
    assert f"{FILE}: 1 sin docstring (la línea base admite 0)" in out
    assert f"{FILE}:6: test_the_cover_links_to_the_catalogue" in out
    assert "una o dos frases: qué comprueba y qué se rompería si fallara" in out
    # Control: con su docstring, la misma prueba pasa, y la guarda no dice nada.
    assert guard({FILE: f"{DOCUMENTED}\n\n{NOW_DOCUMENTED}"}, {}) == 0
    assert capsys.readouterr().out == ""


def test_in_the_ci_each_test_without_a_docstring_is_an_annotation_on_its_line(
    guard, capsys, monkeypatch
):
    """GitHub la enseña junto a la línea de la prueba: quien abre el PR ve cuál es sin leer el
    registro."""
    files = {FILE: f"{DOCUMENTED}\n\n{UNDOCUMENTED}"}
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    assert guard(files, {}) == 1
    annotations = [line for line in capsys.readouterr().out.splitlines() if line.startswith("::")]
    assert annotations == [
        f"::error file={FILE},line=6,title=Prueba sin docstring::test_the_cover_links_to_the_"
        "catalogue no dice en su docstring qué vigila. En este archivo, sin docstring: 1 (la "
        "línea base admite 0). Escríbele, como primera línea, una o dos frases: qué comprueba y "
        "qué se rompería si fallara.%0AEn local lo repite python3 tools/ci/docstrings.py."
    ]
    # Control: en local, la misma prueba falla igual, sin anotación.
    monkeypatch.delenv("GITHUB_ACTIONS")
    assert guard(files, {}) == 1
    out = capsys.readouterr().out
    assert f"{FILE}:6: test_the_cover_links_to_the_catalogue" in out and "::error" not in out


def test_the_old_tests_pass_while_they_stay_in_the_baseline(guard, capsys):
    """Las que ya estaban sin docstring no paran el trabajo: ganan el suyo cuando se tocan."""
    assert guard({FILE: UNDOCUMENTED}, {FILE: 1}) == 0
    # Control: una más en el mismo archivo ya no cabe.
    files = {FILE: f"{UNDOCUMENTED}\n\n{UNDOCUMENTED.replace('catalogue', 'agenda')}"}
    assert guard(files, {FILE: 1}) == 1
    assert f"{FILE}: 2 sin docstring (la línea base admite 1)" in capsys.readouterr().out


def test_update_lowers_the_baseline_and_never_raises_it(guard, capsys):
    """Subir la línea base aflojaría la guarda: --update no lo hace, y falla como sin él."""
    files = {FILE: f"{UNDOCUMENTED}\n\n{UNDOCUMENTED.replace('catalogue', 'agenda')}"}
    assert guard(files, {FILE: 1}, "--update") == 1
    assert guard.baseline() == {FILE: 1}
    assert "--update no la sube" in capsys.readouterr().out
    # Control: tras escribir un docstring, --update baja la línea base de 2 a 1.
    assert guard({FILE: f"{DOCUMENTED}\n\n{UNDOCUMENTED}"}, {FILE: 2}, "--update") == 0
    assert guard.baseline() == {FILE: 1}


def test_a_baseline_above_the_count_has_to_be_lowered(guard, capsys):
    """Si sobra margen, una prueba nueva sin docstring cabría en él sin que nadie lo vea."""
    assert guard({FILE: DOCUMENTED}, {FILE: 1}) == 1
    out = capsys.readouterr().out
    assert "python3 tools/ci/docstrings.py --update" in out
    assert f"{FILE}: 0 (la línea base dice 1)" in out


def test_without_its_baseline_the_guard_fails_instead_of_passing(guard, capsys):
    """Borrar la línea base no puede servir para empezar de cero sin que se vea."""
    assert guard({FILE: UNDOCUMENTED}, None) == 1
    assert "Falta tools/ci/docstrings_baseline.json" in capsys.readouterr().out
    # Control: --update la crea con lo que hay, y entonces pasa.
    assert guard({FILE: UNDOCUMENTED}, None, "--update") == 0
    assert guard.baseline() == {FILE: 1}
    assert guard({FILE: UNDOCUMENTED}, None) == 0


def test_it_counts_what_pytest_collects_once_each(guard, capsys):
    """Cuenta como prueba lo que recoge pytest: las funciones y los métodos de las clases Test…,
    y una prueba con varios casos, una vez. Lo demás no se cuenta."""
    text = """\
import pytest


@pytest.mark.parametrize("n", [1, 2, 3])
def test_three_cases(n):
    assert n


async def test_waits():
    pass


def helper_for_tests():
    pass


class TestGroup:
    def test_in_a_class(self):
        pass

    def helper(self):
        pass


class Helper:
    def test_is_not_collected(self):
        pass
"""
    other = "backend/tests/factories.py"
    assert guard({FILE: text, other: "def test_helper():\n    pass\n"}, {}) == 1
    out = capsys.readouterr().out
    assert f"{FILE}: 3 sin docstring" in out
    for line, name in [
        (5, "test_three_cases"),
        (9, "test_waits"),
        (18, "TestGroup.test_in_a_class"),
    ]:
        assert f"{FILE}:{line}: {name}\n" in out
    for name in ("helper_for_tests", "TestGroup.helper", "Helper.test_is_not_collected", other):
        assert name not in out


def test_a_file_python_cannot_read_stops_the_count(guard, capsys):
    """Una prueba que no se puede leer no se puede contar: sale con 2, como lo que no pudo
    comprobar, y dice dónde está el error."""
    assert guard({FILE: "def test_broken(:\n    pass\n"}, {}) == 2
    out = capsys.readouterr().out
    assert f"{FILE}:1: Python no puede leerlo" in out


def test_a_guarantee_without_a_docstring_fails_even_if_the_baseline_admits_it(guard, capsys):
    """La prueba de una garantía de seguridad, de privacidad o de lo no publicado es el único lugar
    donde queda escrita: en su archivo no vale la línea base, ni una subida a mano."""
    files = {GUARANTEE: UNDOCUMENTED}
    assert guard(files, {GUARANTEE: 1}, guarantees=LISTED) == 1
    out = capsys.readouterr().out
    assert f"{GUARANTEE}: 1 sin docstring (es un archivo de garantías: no admite ninguna)" in out
    assert f"{GUARANTEE}:1: test_the_cover_links_to_the_catalogue" in out
    assert "antes se le pregunta al dueño" in out
    # Controles: fuera de la lista, el mismo archivo cabe en su línea base; en ella, con su
    # docstring, pasa.
    assert guard(files, {GUARANTEE: 1}) == 0
    assert guard({GUARANTEE: NOW_DOCUMENTED}, {}, guarantees=LISTED) == 0


def test_in_the_ci_a_guarantee_without_a_docstring_is_an_annotation_on_its_line(
    guard, capsys, monkeypatch
):
    """GitHub la enseña junto a la línea, y dice que en ese archivo no hay línea base."""
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    assert guard({GUARANTEE: UNDOCUMENTED}, {}, guarantees=LISTED) == 1
    annotations = [line for line in capsys.readouterr().out.splitlines() if line.startswith("::")]
    assert annotations == [
        f"::error file={GUARANTEE},line=1,title=Garantía sin docstring::test_the_cover_links_to_"
        "the_catalogue guarda una garantía de seguridad, de privacidad o de lo no publicado, y no "
        "dice en su docstring qué protege. Los archivos de tools/ci/docstrings_guarantees.txt no "
        "tienen línea base. Escríbele, como primera línea, una o dos frases: qué protege, de quién "
        "y qué pasaría si se rompiera.%0AEn local lo repite python3 tools/ci/docstrings.py."
    ]


def test_a_listed_guarantee_that_is_gone_fails(guard, capsys):
    """Si el archivo de una garantía se renombra o se borra y la lista no se entera, la garantía
    queda sin vigilar."""
    assert guard({FILE: DOCUMENTED}, {}, guarantees=LISTED) == 1
    out = capsys.readouterr().out
    assert f"tools/ci/docstrings_guarantees.txt:2: {GUARANTEE}" in out
    assert "di en el PR dónde quedó la garantía que guardaba" in out
    # Control: con el archivo en su sitio, pasa.
    assert guard({FILE: DOCUMENTED, GUARANTEE: NOW_DOCUMENTED}, {}, guarantees=LISTED) == 0


def test_without_the_list_of_guarantees_the_guard_fails(guard, capsys):
    """Borrar la lista no puede servir para que las garantías vuelvan a la línea base sin que se
    vea."""
    assert guard({FILE: DOCUMENTED}, {}, guarantees=None) == 1
    assert "Falta tools/ci/docstrings_guarantees.txt" in capsys.readouterr().out
    # Control: con la lista, aunque no nombre ningún archivo, pasa.
    assert guard({FILE: DOCUMENTED}, {}) == 0
