"""Las guardas del CI que viven en guiones (tools/ci/pip_audit.py, tools/ci/bandit.py y
tools/ci/npm_audit.py), y el CI, que los llama en vez de llevar su lógica.

Los guiones se cargan como módulos sobre un árbol de prueba, y lo que corren (pip-audit y npm, que
la imagen no trae, y bandit) se cambia por un doble con una salida guardada, como en
test_decision_refs.py. Viven en la raíz del repositorio: en el contenedor de desarrollo, que solo
monta backend/, estas pruebas se saltan.
"""

import json
import re
from types import SimpleNamespace

import pytest

from tests.repo_root import load as load_script
from tests.repo_root import read

# Las reglas de bandit se escriben por partes: una B con tres cifras es también el código de un
# ticket, y tools/ci/decision_refs.py la contaría en este archivo.
RULE = f"B{703}"
HEADER = "# Los avisos que pip-audit deja pasar.\n\n"
GUARDED = "CVE-2026-137940 pillow==13.0.0 Está en ImageMath, que el sitio no usa.\n"
LOCKFILE = "pillow=={} \\\n    --hash=sha256:0000\n    # via -r requirements.in\n"
INFO = "[main]\tINFO\tprofile include tests: None\n[main]\tINFO\trunning on Python 3.12\n"


def load(name):
    return load_script(f"tools/ci/{name}.py")


@pytest.fixture
def pip_audit(tmp_path, monkeypatch):
    """`pip_audit(excepciones, pillow, salida)`: el guion sobre un árbol con esas excepciones y un
    lockfile que fija esa versión de Pillow, y un pip-audit doble que sale con (código, texto).
    Devuelve con qué código sale el guion, y las órdenes que corrió."""
    module = load("pip_audit")
    (tmp_path / "backend").mkdir()
    (tmp_path / "tools" / "ci").mkdir(parents=True)
    monkeypatch.setattr(module, "ROOT", tmp_path)
    monkeypatch.setattr(module, "LOCKFILE", tmp_path / "backend" / "requirements-dev.txt")
    monkeypatch.setattr(module, "EXCEPTIONS", tmp_path / "tools/ci/pip_audit_exceptions.txt")
    monkeypatch.setattr(module, "VERSIONS", tmp_path / "tools/ci/versions.env")
    monkeypatch.setattr(module, "installed_pip_audit", lambda: "2.10.1")
    # El CI la define, y con ella los fallos salen como anotaciones.
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    commands = []

    def run(exceptions, pillow="13.0.0", output=(0, "No known vulnerabilities found, 1 ignored")):
        module.LOCKFILE.write_text(LOCKFILE.format(pillow), encoding="utf-8")
        module.EXCEPTIONS.write_text(exceptions, encoding="utf-8")
        module.VERSIONS.write_text("# Versiones.\nPIP_AUDIT_VERSION=2.10.1\n", encoding="utf-8")
        code, text = output

        def fake_run(command, **kwargs):
            commands.append(command)
            return SimpleNamespace(returncode=code, stdout="", stderr=text)

        monkeypatch.setattr(module, "subprocess", SimpleNamespace(run=fake_run))
        return module.main(), commands

    run.module = module
    return run


def test_an_exception_for_a_version_the_lockfile_no_longer_pins_fails(pip_audit, capsys):
    """Una excepción vale para la versión que la justifica: si el lockfile cambia la versión, el
    guion pide quitarla y no audita, para que no sobreviva a su motivo."""
    code, commands = pip_audit(HEADER + GUARDED, pillow="13.0.1")
    out = capsys.readouterr().out
    assert code == 1 and commands == []
    assert (
        "tools/ci/pip_audit_exceptions.txt:3: la excepción de CVE-2026-137940 vale para "
        "pillow==13.0.0, pero backend/requirements-dev.txt fija pillow==13.0.1" in out
    )
    assert "quita esa línea" in out and "antes pregúntale al dueño" in out
    # Control: con la versión del lockfile, la excepción vale y pip-audit deja pasar ese aviso.
    code, commands = pip_audit(HEADER + GUARDED)
    assert code == 0 and len(commands) == 1
    assert commands[0][-2:] == ["--ignore-vuln", "CVE-2026-137940"]


@pytest.mark.parametrize(
    ("line", "complaint"),
    [
        ("CVE-2026-137940 pillow==13.0.0\n", "la excepción de CVE-2026-137940 no dice por qué"),
        (
            "CVE-2026-137940 pillow Lo usa ImageMath.\n",
            "la excepción de CVE-2026-137940 no fija una versión exacta («pillow»)",
        ),
        ("pillow==13.0.0 Lo usa ImageMath.\n", "«pillow==13.0.0» no es el nombre de un aviso"),
    ],
)
def test_an_exception_without_advisory_exact_version_or_reason_is_rejected(
    pip_audit, capsys, line, complaint
):
    code, commands = pip_audit(line)
    out = capsys.readouterr().out
    assert code == 1 and commands == []
    assert f"tools/ci/pip_audit_exceptions.txt:1: {complaint}" in out
    # Control: la excepción completa vale.
    assert pip_audit(GUARDED)[0] == 0


@pytest.mark.parametrize(
    ("output", "code", "says"),
    [
        ((1, "Found 1 known vulnerability in 1 package"), 1, "recompila los lockfiles"),
        ((1, "ConnectionError: Max retries exceeded"), 2, "pip-audit no pudo auditar"),
    ],
)
def test_a_failed_audit_says_why_and_how_to_fix_it(pip_audit, capsys, output, code, says):
    """Un aviso sin excepción hace fallar al guion, que dice cómo se arregla; si pip-audit no pudo
    auditar, sale con 2, como lo que no pudo comprobar."""
    assert pip_audit("", output=output)[0] == code
    assert says in capsys.readouterr().out
    # Control: sin avisos, pasa y no dice nada.
    assert pip_audit("", output=(0, "No known vulnerabilities found"))[0] == 0
    assert capsys.readouterr().out == ""


def test_pip_audit_in_another_version_does_not_audit(pip_audit, capsys, monkeypatch):
    """Con otra versión de pip-audit, el resultado podría no ser el del CI."""
    monkeypatch.setattr(pip_audit.module, "installed_pip_audit", lambda: "2.9.0")
    code, commands = pip_audit(GUARDED)
    out = capsys.readouterr().out
    assert code == 2 and commands == []
    assert "tools/ci/versions.env fija pip-audit 2.10.1" in out and "tiene la 2.9.0" in out
    assert "-m pip install pip-audit==2.10.1" in out
    # Control: con la versión de versions.env, audita.
    monkeypatch.setattr(pip_audit.module, "installed_pip_audit", lambda: "2.10.1")
    code, commands = pip_audit(GUARDED)
    assert code == 0 and len(commands) == 1


def test_in_the_ci_a_failure_is_an_annotation_on_one_line(pip_audit, capsys, monkeypatch):
    """GitHub enseña la anotación junto al paso que falló; su texto no puede llevar saltos de
    línea."""
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    pip_audit(GUARDED, pillow="13.0.1")
    out = capsys.readouterr().out
    assert out.startswith("::error title=pip-audit::tools/ci/pip_audit_exceptions.txt:1: ")
    assert out.count("\n") == 1
    # Control: en local, el mismo fallo es texto llano.
    monkeypatch.delenv("GITHUB_ACTIONS")
    pip_audit(GUARDED, pillow="13.0.1")
    assert capsys.readouterr().out.startswith("tools/ci/pip_audit_exceptions.txt:1: ")


@pytest.fixture
def bandit(tmp_path, monkeypatch):
    """`bandit(registro, código, informe, lista)`: el guion sobre un árbol de prueba, con un bandit
    doble que escribe ese registro y ese informe y sale con ese código; cuando se le pide el formato
    propio (`--msg-template`), escribe esa lista. Devuelve con qué código sale el guion."""
    module = load("bandit")
    monkeypatch.setattr(module, "ROOT", tmp_path)
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)

    def run(log, code=0, report="", listing=""):
        def fake_run(command, **kwargs):
            if "--msg-template" in command:
                return SimpleNamespace(returncode=code, stdout=listing, stderr=log)
            return SimpleNamespace(returncode=code, stdout=report, stderr=log)

        monkeypatch.setattr(module, "subprocess", SimpleNamespace(run=fake_run))
        return module.main()

    return run


def test_a_warning_from_bandit_fails_even_when_bandit_passes(bandit, capsys):
    """bandit sale con 0 ante un `nosec` que no calla nada, pero ese `nosec` callaría un problema
    que aparezca después en su línea: el guion falla y dice dónde está y cómo se quita."""
    unused = (
        f"[tester]\tWARNING\tnosec encountered ({RULE}), but no failed test on file "
        "backend/apps/content/templatetags/authored.py:31\n"
    )
    assert bandit(INFO + unused + unused) == 1
    out = capsys.readouterr().out
    assert (
        f"- backend/apps/content/templatetags/authored.py:31: el `nosec` calla {RULE}, que no "
        f"salta en esa línea. Quita {RULE} del comentario." in out
    )
    assert out.count("authored.py:31") == 1  # bandit lo repite; el guion lo dice una vez
    # Control: sin el aviso, pasa y no dice nada.
    assert bandit(INFO) == 0
    assert capsys.readouterr().out == ""


def test_a_nosec_naming_something_that_is_not_a_rule_says_where_it_is(bandit, tmp_path, capsys):
    """bandit no dice en qué línea está el nombre que no es una regla: el guion lo busca."""
    views = tmp_path / "backend" / "apps" / "site" / "views.py"
    views.parent.mkdir(parents=True)
    views.write_text("x = 1\nhtml = mark_safe(text)  # nosec: mark_safo\n", encoding="utf-8")
    log = "[manager]\tWARNING\tTest in comment: mark_safo is not a test name or id, ignoring\n"
    assert bandit(INFO + log) == 1
    assert (
        "- backend/apps/site/views.py:2: el `nosec` nombra «mark_safo», que no es una regla de "
        "bandit" in capsys.readouterr().out
    )


def test_a_finding_fails_and_a_nosec_for_it_goes_through_the_owner(bandit, capsys):
    report = f">> Issue: [{RULE}:django_mark_safe] Potential XSS on mark_safe function.\n"
    assert bandit(INFO, code=1, report=report) == 1
    out = capsys.readouterr().out
    assert "bandit encontró problemas de seguridad de severidad media o alta" in out
    assert "afloja una guarda de seguridad, así que antes pregúntale al dueño" in out


def test_in_the_ci_each_finding_is_an_annotation_on_its_line(bandit, capsys, monkeypatch):
    """GitHub la enseña junto a la línea: quien abre el PR ve dónde está sin leer el registro."""
    report = f">> Issue: [{RULE}:django_mark_safe] Potential XSS on mark_safe function.\n"
    listing = (
        f"backend/apps/site/views.py\t2\t{RULE}\tPotential XSS on mark_safe function.\n"
        "Run started:2026-12-22 15:00:00\n"
    )
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    assert bandit(INFO, code=1, report=report, listing=listing) == 1
    out = capsys.readouterr().out
    annotations = [line for line in out.splitlines() if line.startswith("::")]
    assert annotations == [
        f"::error file=backend/apps/site/views.py,line=2,title=bandit {RULE}::Potential XSS on "
        f"mark_safe function.%0AArréglalo. Si es un falso positivo, `# nosec {RULE}` en la línea, "
        "con el motivo, afloja una guarda de seguridad: antes, pregúntale al dueño.%0AEn local lo "
        "repite python3 tools/ci/checks.py --only bandit."
    ]
    # Control: en local, el mismo problema falla igual, con su explicación y sin anotación.
    monkeypatch.delenv("GITHUB_ACTIONS")
    assert bandit(INFO, code=1, report=report, listing=listing) == 1
    out = capsys.readouterr().out
    assert "bandit encontró problemas de seguridad" in out and "::error" not in out


def test_when_bandit_cannot_run_it_says_so(bandit, capsys):
    """Sin bandit, el código queda sin revisar: el guion sale con 2, como lo que no pudo
    comprobar, y dice cómo se instala."""
    assert bandit("/usr/bin/python: No module named bandit\n", code=1) == 2
    out = capsys.readouterr().out
    assert "bandit no pudo correr" in out and "backend/requirements-dev.txt" in out


def test_the_ci_runs_the_guards_instead_of_carrying_their_logic():
    """La lógica de las guardas vive en los guiones, que corren igual en local."""
    workflow = read(".github/workflows/ci.yml")
    # Control positivo: el CI corre los tres guiones.
    assert "python tools/ci/pip_audit.py" in workflow
    assert "python tools/ci/bandit.py" in workflow
    assert "python3 tools/ci/npm_audit.py" in workflow
    # npm audit, como orden: en una línea de un `run:`, no en el nombre de un paso.
    called = re.findall(r"^\s+(?:run: )?(npm audit\b.*)$", workflow, re.M)
    for logic in ("--ignore-vuln", "pip-audit -r", "bandit -r", "WARNING|ERROR", *called):
        assert logic not in workflow, (
            f"«{logic}» está en .github/workflows/ci.yml, pero la lógica de las guardas de "
            "pip-audit, bandit y npm audit vive en tools/ci/pip_audit.py, tools/ci/bandit.py y "
            "tools/ci/npm_audit.py, para que corra igual en local: llévala al guion."
        )


NPM_ADVISORY = "GHSA-ghv9-86vm-4v8m"
NPM_EXCEPTION = f"{NPM_ADVISORY} cross-spawn==7.0.6 Es de Windows, y tools/ux corre en Linux.\n"


def npm_report(severity):
    """Un informe de npm audit, con la forma de su --json: un aviso de cross-spawn 7.0.6."""
    advisory = {
        "source": 1,
        "name": "cross-spawn",
        "title": "Command injection on Windows",
        "url": f"https://github.com/advisories/{NPM_ADVISORY}",
        "severity": severity,
        "range": ">=7.0.0 <7.1.0",
    }
    entry = {"name": "cross-spawn", "severity": severity, "via": [advisory]}
    entry["nodes"] = ["node_modules/cross-spawn"]
    return json.dumps({"auditReportVersion": 2, "vulnerabilities": {"cross-spawn": entry}})


@pytest.fixture
def npm_audit(tmp_path, monkeypatch):
    """`npm_audit(excepciones, versión, gravedad)`: el guion sobre un árbol cuyo lockfile fija esa
    versión de cross-spawn, con un npm doble que da un aviso de esa gravedad si es la 7.0.6.
    Devuelve con qué código sale el guion."""
    module = load("npm_audit")
    (tmp_path / "tools" / "ux").mkdir(parents=True)
    (tmp_path / "tools" / "ci").mkdir(parents=True)
    monkeypatch.setattr(module, "ROOT", tmp_path)
    monkeypatch.setattr(module, "TOOLS", tmp_path / "tools" / "ux")
    monkeypatch.setattr(module, "LOCKFILE", tmp_path / "tools/ux/package-lock.json")
    monkeypatch.setattr(module, "EXCEPTIONS", tmp_path / "tools/ci/npm_audit_exceptions.txt")
    monkeypatch.setattr(module, "shutil", SimpleNamespace(which=lambda name: "/usr/bin/npm"))
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)

    def run(exceptions="", version="7.0.6", severity="critical"):
        lockfile = {"packages": {"": {}, "node_modules/cross-spawn": {"version": version}}}
        module.LOCKFILE.write_text(json.dumps(lockfile), encoding="utf-8")
        module.EXCEPTIONS.write_text("# Los avisos que npm deja pasar.\n" + exceptions, "utf-8")
        report = npm_report(severity) if version == "7.0.6" else '{"vulnerabilities": {}}'
        result = SimpleNamespace(returncode=1, stdout=report, stderr="")
        monkeypatch.setattr(module, "subprocess", SimpleNamespace(run=lambda *a, **k: result))
        return module.main()

    return run


def test_a_high_or_critical_npm_advisory_without_exception_fails_and_says_how(npm_audit, capsys):
    """Las herramientas de tools/ux corren en el CI y en las máquinas de quien trabaja: un aviso
    alto o crítico en ellas detiene el CI, como uno de pip, y el mensaje dice cómo se corrige."""
    assert npm_audit() == 1
    out = capsys.readouterr().out
    assert (
        "tools/ux/package-lock.json fija cross-spawn==7.0.6, con un aviso crítico: "
        f"{NPM_ADVISORY}" in out
    )
    assert "`npm audit fix --package-lock-only` en tools/ux" in out
    assert "antes pregúntale al dueño" in out
    # Control: con la versión corregida, no hay aviso.
    assert npm_audit(version="7.1.2") == 0
    assert "ningún aviso alto ni crítico" in capsys.readouterr().out


def test_an_npm_exception_with_the_exact_version_lets_its_advisory_through(npm_audit, capsys):
    """Un aviso que no toca al proyecto, con su motivo y su versión exacta, no detiene el CI, y
    la salida dice qué se dejó pasar, para que no quede escondido."""
    assert npm_audit(NPM_EXCEPTION) == 0
    assert f"Exceptuado: {NPM_ADVISORY} en cross-spawn==7.0.6" in capsys.readouterr().out


def test_an_npm_exception_for_another_version_fails_and_asks_to_remove_it(npm_audit, capsys):
    """Como las de pip-audit: una excepción solo vale para la versión que la justifica."""
    assert npm_audit(NPM_EXCEPTION.replace("7.0.6", "7.0.5")) == 1
    out = capsys.readouterr().out
    assert (
        f"tools/ci/npm_audit_exceptions.txt:2: la excepción de {NPM_ADVISORY} vale para "
        "cross-spawn==7.0.5, pero tools/ux/package-lock.json fija cross-spawn 7.0.6" in out
    )
    assert "quita esa línea" in out


def test_a_moderate_npm_advisory_is_listed_without_stopping_the_ci(npm_audit, capsys):
    """tools/ux no se despliega: un aviso moderado se ve, pero no detiene nada."""
    assert npm_audit(severity="moderate") == 0
    out = capsys.readouterr().out
    assert "con un aviso moderado" in out and "No detiene el CI" in out


def test_in_the_ci_each_npm_advisory_is_an_annotation_on_the_run(npm_audit, monkeypatch, capsys):
    """En el CI, el aviso que detiene el paso va como error y el moderado como aviso, en la portada
    del run y con la sintaxis de los demás pasos."""
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    assert npm_audit() == 1
    assert capsys.readouterr().out.startswith(
        "::error title=npm audit::tools/ux/package-lock.json fija cross-spawn==7.0.6, con un "
        f"aviso crítico: {NPM_ADVISORY}"
    )
    assert npm_audit(severity="moderate") == 0
    assert capsys.readouterr().out.startswith(
        "::warning title=npm audit::tools/ux/package-lock.json fija cross-spawn==7.0.6, con un "
        "aviso moderado"
    )
    # Control: fuera del CI, el mismo aviso sin la sintaxis de GitHub.
    monkeypatch.delenv("GITHUB_ACTIONS")
    assert npm_audit() == 1
    out = capsys.readouterr().out
    assert out.startswith("tools/ux/package-lock.json fija") and "::error" not in out


# Un fallo de un paso del CI que solo queda en el registro del job.
BARE_FAILURE = re.compile(r"""\b(?:echo|printf)\s+["']?FALLO""")


def bare_failures(workflow):
    return [n for n, line in enumerate(workflow.splitlines(), 1) if BARE_FAILURE.search(line)]


def test_a_failing_ci_step_says_so_with_an_annotation():
    """Un paso que falla escribe `::error title=<paso>::<qué falló>. <cómo se arregla>`, que GitHub
    enseña en la portada del run, y no un `echo "FALLO: …"`, que solo queda en el registro."""
    workflow = read(".github/workflows/ci.yml")
    lines = bare_failures(workflow)
    assert not lines, (
        f".github/workflows/ci.yml escribe un fallo con echo en sus líneas {lines}: GitHub solo lo "
        'enseña en el registro del job. Escríbelo como echo "::error title=<paso>::<qué falló>. '
        '<cómo se mira o se arregla>".'
    )
    untitled = [line.strip() for line in workflow.splitlines() if 'echo "::error::' in line]
    assert not untitled, f"Estas anotaciones no dicen de qué paso son (title=<paso>): {untitled}"
    # Control: la búsqueda encuentra un fallo escrito así, y el CI escribe los suyos como
    # anotaciones con el nombre de su paso.
    assert bare_failures('          || { echo "FALLO: el sitio no contesta"; exit 1; }') == [1]
    titles = set(re.findall(r'echo "::error title=([^:]+)::', workflow))
    assert {"Imagen de producción", "Respaldo y restauración"} <= titles
