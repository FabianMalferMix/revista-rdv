"""El comando que corre en local lo que corre el CI (tools/ci/checks.py).

Sus órdenes, sus versiones y sus umbrales son copias de los de .github/workflows/ci.yml, que
conserva sus pasos porque son lo que se lee cuando el CI falla: estas pruebas atan cada copia a su
fuente. Lo demás se prueba cargando el comando como módulo y cambiando por dobles lo que corre.
Leen archivos de la raíz del repositorio: en el contenedor de desarrollo, que solo monta
backend/, se saltan.
"""

import hashlib
import importlib.util
import io
import re
import subprocess
import time
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.repo_root import load, locate, read


@pytest.fixture
def checks(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("ci_checks", locate("tools/ci/checks.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    # Sin Docker ni red: el registro, en una carpeta de la prueba; el árbol, siempre el mismo.
    monkeypatch.setattr(module, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(module, "fingerprint", lambda: "el mismo árbol")
    return module


def _step(ci, title):
    """El bloque de un paso de ci.yml, por su sangría: PyYAML solo llega a la imagen de rebote."""
    match = re.search(
        rf"^      - name: {re.escape(title)}[^\n]*\n((?:(?:        .*)?\n)*)", ci, re.M
    )
    assert match, f"No encontré el paso «{title}» en .github/workflows/ci.yml."
    return match.group(1)


def _env(block, indent):
    """Las variables del bloque `env:` que empieza con esa sangría."""
    pad = " " * indent
    match = re.search(rf"^{pad}env:\n((?:(?:{pad}  .*)?\n)*)", block, re.M)
    values = {}
    for line in match.group(1).splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        name, value = (part.strip() for part in line.split(":", 1))
        values[name] = value[1 : value.index('"', 1)] if value.startswith('"') else value
        values[name] = values[name].split(" #")[0].strip()
    return values


def _same(copy, source, what):
    return (
        f"{what}: tools/ci/checks.py dice {copy!r} y .github/workflows/ci.yml, {source!r}. "
        "Cámbialo en los dos: si no, el comando local da otro resultado que el CI."
    )


def test_the_tests_and_their_coverage_are_those_of_the_ci(checks):
    """El comando y el CI corren pytest con las mismas opciones, los mismos umbrales de
    cobertura y el mismo entorno: si se separaran, el verde local dejaría de anunciar el del
    CI."""
    ci = read(".github/workflows/ci.yml")
    # Cada orden se compara entera, hasta el final de su línea: una opción de más también cuenta.
    commands = re.findall(r"^\s+run: (pytest .*?)\s*$", ci, re.M)
    expected = [f"pytest -n auto {' '.join(checks.PYTEST)}"]
    assert commands == expected, _same(expected, commands, "La orden de pytest")
    floors = re.findall(r'coverage report --include="([^"]+)" --fail-under=(\d+)', ci)
    expected = [(path, str(floor)) for path, floor in checks.COVERAGE_FLOORS]
    assert floors == expected, _same(expected, floors, "Los umbrales de cobertura por módulo")
    job = _env(re.search(r"^  test:\n((?:(?:    .*)?\n)*)", ci, re.M).group(1), 4)
    for name, value in checks.TEST_ENV.items():
        assert job.get(name) == value, _same(value, job.get(name), f"{name} del job test")


def test_the_migrations_and_the_production_check_are_those_of_the_ci(checks):
    """La ida y vuelta de las migraciones y `check --deploy` corren como en el CI: si no, una
    migración sin vuelta atrás o un ajuste de producción roto pasarían en local."""
    ci = read(".github/workflows/ci.yml")
    round_trip = re.findall(r"python manage\.py (.+)", _step(ci, "Reversibilidad de migraciones"))
    expected = [" ".join(command) for command in checks.MIGRATIONS]
    assert round_trip == expected, _same(expected, round_trip, "La ida y vuelta de las migraciones")
    deploy = _step(ci, "Validar configuración de producción")
    command = f"python manage.py {' '.join(checks.DEPLOY)}"
    assert command in deploy, _same(command, "otra orden", "El chequeo de producción")
    env = _env(deploy, 8)
    assert env == checks.DEPLOY_ENV, _same(checks.DEPLOY_ENV, env, "Su entorno")


def test_the_other_jobs_run_what_the_command_runs(checks):
    """pre-commit, ESLint, gitleaks, trivy y los binarios descargados son los del CI: una
    opción o una versión distinta daría en local otro resultado."""
    ci = read(".github/workflows/ci.yml")
    skip = re.findall(r"^\s+SKIP: (.*?)\s*$", ci, re.M)
    assert skip == [checks.HYGIENE_SKIP], _same([checks.HYGIENE_SKIP], skip, "SKIP de pre-commit")
    # En el CI, ESLint escribe con el formateador que deja anotaciones; en local, con el suyo.
    eslint = re.findall(r"/eslint -c (\S+) (?:-f (\S+) )?(.*?)\s*$", ci, re.M)
    expected = [
        (checks.ESLINT_CONFIG, "./tools/ux/eslint-github.js", " ".join(targets))
        for targets in checks.ESLINT_TARGETS
    ]
    assert eslint == expected, _same(expected, eslint, "ESLint")
    gitleaks = re.findall(r"^\s+\./gitleaks (.*?)\s*$", ci, re.M)
    expected = [" ".join(checks.GITLEAKS)]
    assert gitleaks == expected, _same(expected, gitleaks, "gitleaks, sobre el historial")
    trivy = re.findall(r"^\s+\./trivy image (.*?) resenas-prod\s*$", ci, re.M)
    expected = [" ".join(options) for options in checks.TRIVY]
    assert trivy == expected, _same(expected, trivy, "trivy")
    tarballs = re.findall(r'^\s+TARBALL="([^"]+)"', ci, re.M)
    expected = [
        url.rsplit("/", 1)[1].replace("{version}", f"${{{prefix}_VERSION}}")
        for prefix, url in checks.DOWNLOADS.values()
    ]
    assert sorted(tarballs) == sorted(expected), _same(expected, tarballs, "Los binarios")


def test_without_docker_it_exits_2_and_says_how_to_start_it(checks, monkeypatch, capsys):
    """Sin Docker no se comprueba nada, y eso no es un verde ni un rojo."""

    class DockerDown:
        returncode = 1
        stderr = b"Cannot connect to the Docker daemon. Is the docker daemon running?"

    fake = SimpleNamespace(run=lambda *args, **kwargs: DockerDown(), STDOUT=subprocess.STDOUT)
    monkeypatch.setattr(checks, "subprocess", fake)
    assert checks.main(["--only", "gitleaks"]) == 2
    out = capsys.readouterr().out
    assert "No se comprobó nada: Docker no contesta" in out
    assert "sudo systemctl start docker" in out


def test_an_image_without_git_is_not_taken_as_current(checks, monkeypatch):
    """Sin git en la imagen, las pruebas que arman un repositorio temporal se saltan, y el comando
    daría por bueno lo que el CI rechaza en ellas: la imagen no se da por buena, y el mensaje dice
    cómo reconstruirla."""
    lockfile = locate("backend/requirements-dev.txt").read_text(encoding="utf-8")
    pinned = re.findall(r"^([A-Za-z0-9][\w.-]*)==([^\s;\\]+)", lockfile, re.M)
    freeze = "".join(f"{name}=={version}\n" for name, version in pinned)
    inside = {}

    def run(command, **kwargs):
        if command[:3] == ["docker", "image", "inspect"]:
            return SimpleNamespace(returncode=0, stdout="sha256:la-imagen\n")
        return SimpleNamespace(returncode=0, stdout=inside["salida"])

    monkeypatch.setattr(checks, "subprocess", SimpleNamespace(run=run))
    checks.CACHE.mkdir(parents=True)
    # Un sello de esta misma imagen que solo cubría el lockfile no ahorra la revisión de git.
    digest = hashlib.sha256(lockfile.encode()).hexdigest()
    (checks.CACHE / "imagen-al-dia.txt").write_text(f"sha256:la-imagen {digest}", encoding="utf-8")
    inside["salida"] = freeze
    with pytest.raises(checks.CannotCheck, match="no trae git") as problem:
        checks.image_is_current(None)
    assert "Reconstrúyela con `docker compose build web`" in str(problem.value)
    # Control: con git, la misma imagen está al día.
    inside["salida"] = freeze + "git version 2.47.3\n"
    checks.image_is_current(None)


@pytest.fixture
def docker_up(checks, monkeypatch):
    """Docker contesta y la imagen está al día; las partes son dobles."""

    class DockerUp:
        returncode = 0
        stderr = b""

    fake = SimpleNamespace(run=lambda *args, **kwargs: DockerUp(), STDOUT=subprocess.STDOUT)
    monkeypatch.setattr(checks, "subprocess", fake)
    monkeypatch.setattr(checks, "image_is_current", lambda ctx: None)
    return checks


def test_a_red_part_says_what_it_protects_what_failed_how_to_fix_it_and_how_to_repeat_it(
    docker_up, monkeypatch, capsys
):
    """Quien ve el rojo sabe, sin abrir el registro, qué protege la parte, dónde está lo que
    falló, cómo se arregla y la orden que la repite sola."""

    def leak(ctx, log):
        log.write("$ gitleaks detect\nFinding:     TOKEN: REDACTED\nRuleID:      github-pat\n")
        log.write("File:        docs/nota.md\nLine:        3\n\x1b[31mWRN\x1b[0m leaks found: 1\n")
        return 1

    monkeypatch.setitem(docker_up.RUNNERS, "gitleaks", leak)
    assert docker_up.main(["--only", "gitleaks"]) == 1
    out = capsys.readouterr().out
    assert "gitleaks, rojo (job security del CI). Protege que ningún secreto" in out
    # Dónde está y qué regla lo encontró, sin la orden ni los colores de la terminal.
    assert "    File:        docs/nota.md\n    Line:        3\n" in out
    assert "    RuleID:      github-pat" in out and "    WRN leaks found: 1" in out
    assert "$ gitleaks" not in out and "\x1b[" not in out
    assert "Cómo se arregla: Si el secreto aún no está en un commit, sácalo" in out
    assert "Para repetirla sola: python3 tools/ci/checks.py --only gitleaks" in out
    # Control: la misma parte en verde no dice nada de ella.
    monkeypatch.setitem(docker_up.RUNNERS, "gitleaks", lambda ctx, log: 0)
    assert docker_up.main(["--only", "gitleaks"]) == 0
    out = capsys.readouterr().out
    assert "Todo en verde." in out and "Cómo se arregla" not in out


def test_a_tool_that_could_not_check_says_why(docker_up, monkeypatch, capsys):
    """Una herramienta que sale con 2 no comprobó nada: el resumen dice por qué, con sus palabras."""

    def unreachable(ctx, log):
        log.write("$ node tools/ux/contraste.js\nEl sitio no contesta en http://127.0.0.1:8090\n")
        return 2

    monkeypatch.setitem(docker_up.RUNNERS, "gitleaks", unreachable)
    assert docker_up.main(["--only", "gitleaks"]) == 2
    out = capsys.readouterr().out
    assert "gitleaks, sin comprobar (job security del CI)." in out
    assert "    El sitio no contesta en http://127.0.0.1:8090" in out
    # Control: si no corrió porque otra parte falló, lo dice la nota, sin el registro.
    monkeypatch.setitem(docker_up.RUNNERS, "migraciones", lambda ctx, log: 1)
    assert docker_up.main(["--only", "deploy"]) == 1
    out = capsys.readouterr().out
    assert "no corrió, porque migraciones no quedó en verde" in out and "Por qué, de" not in out


def test_a_second_run_that_uses_the_database_waits_for_the_first_one(
    docker_up, monkeypatch, capsys
):
    """Dos corridas a la vez se borrarían la base una a la otra."""
    monkeypatch.setitem(docker_up.RUNNERS, "migraciones", lambda ctx, log: 0)
    monkeypatch.setitem(docker_up.RUNNERS, "gitleaks", lambda ctx, log: 0)
    first = docker_up.hold_lock()
    assert docker_up.main(["--only", "migraciones"]) == 2
    assert "ya hay una corrida del comando en marcha (proceso" in capsys.readouterr().out
    # Tampoco baja el proyecto mientras la otra lo usa.
    assert docker_up.main(["--stop"]) == 2
    assert "No se bajó el proyecto resenas-checks" in capsys.readouterr().out
    # Lo que no usa la base corre igual.
    assert docker_up.main(["--only", "gitleaks"]) == 0
    # Control: cuando la primera termina, la segunda corre.
    first.close()
    assert docker_up.main(["--only", "migraciones"]) == 0


def test_a_run_in_progress_keeps_its_log_while_the_newer_ones_prune_the_old_logs(
    docker_up, monkeypatch
):
    """Vigila que las corridas que empiezan no borren el registro de una que sigue en marcha: la
    suite entera dura un cuarto de hora, y si mientras tanto empezaban más de diez corridas cortas
    (las de --fast al final de cada turno), la poda se llevaba su carpeta y la corrida larga moría
    al escribir en ella."""
    monkeypatch.setitem(docker_up.RUNNERS, "gitleaks", lambda ctx, log: 0)
    moments = (datetime(2026, 1, 1, 12, 0, second) for second in range(60))
    monkeypatch.setattr(docker_up, "datetime", SimpleNamespace(now=lambda: next(moments)))
    runs = docker_up.CACHE / "registros"
    # La carpeta de una corrida de antes del candado, que no lo tiene.
    older = runs / "2025-12-31-235959"
    older.mkdir(parents=True)
    long_run, running = docker_up.prepare_logs()
    for _ in range(docker_up.KEEP_RUNS + 2):
        assert docker_up.main(["--only", "gitleaks"]) == 0
    folders = sorted(runs.iterdir())
    assert long_run in folders, "la poda borró el registro de una corrida en marcha"
    # Control: de las que terminaron quedan las diez últimas, y la de antes del candado se fue.
    assert len(folders) == 1 + docker_up.KEEP_RUNS and older not in folders
    # Y la larga, cuando termina, entra en la poda como las demás.
    running.close()
    assert docker_up.main(["--only", "gitleaks"]) == 0
    assert long_run not in sorted(runs.iterdir())


def test_the_browser_runs_last_with_the_machine_quiet(docker_up, monkeypatch):
    """Como en su job del CI: Chrome corta lo que carga cuando Docker cambia la red de la máquina
    (net::ERR_NETWORK_CHANGED), y con la máquina cargada, lo que mide tiempos falla."""
    events = []
    # Sin Docker ni node: la imagen de las pruebas no trae node.
    monkeypatch.setattr(docker_up, "preflight", lambda ctx, parts, fast: None)

    def migrations(ctx, log):
        time.sleep(0.2)
        events.append("migraciones terminó")
        return 0

    def suite(ctx, log):
        time.sleep(0.3)
        events.append("pytest terminó")
        # Control: antes del navegador, el candado no lo dice.
        events.append(docker_up.browser_running() != "")
        return 0

    def smoke(ctx, log):
        events.append("humo empezó")
        # Lo dice en el candado, para que --fast no cree contenedores mientras tanto.
        events.append(docker_up.browser_running() != "")
        return 0

    runners = {"migraciones": migrations, "pytest": suite, "humo": smoke}
    runners["sitio"] = lambda ctx, log: 0
    for name, runner in runners.items():
        monkeypatch.setitem(docker_up.RUNNERS, name, runner)
    assert docker_up.main(["--only", "migraciones", "--only", "pytest", "--only", "humo"]) == 0
    assert events == ["migraciones terminó", "pytest terminó", False, "humo empezó", True]


def test_fast_does_not_start_containers_while_another_run_uses_the_browser(
    docker_up, monkeypatch, capsys
):
    """Un contenedor nuevo cambia la red de la máquina, y Chrome corta lo que carga
    (net::ERR_NETWORK_CHANGED): el hook del final del turno corre --fast en cualquier momento."""
    started = []
    real_run = docker_up.subprocess.run

    def run(command, *args, **kwargs):
        started.append(command)
        return real_run(command, *args, **kwargs)

    monkeypatch.setattr(docker_up.subprocess, "run", run)
    monkeypatch.setattr(docker_up, "changed_files", lambda: ["backend/config/text.py"])
    monkeypatch.setattr(docker_up, "services_healthy", lambda: True)
    other = docker_up.hold_lock()
    other.write(f"; {docker_up.BROWSER_PHASE}")
    other.flush()
    assert docker_up.main(["--fast", "--only", "ruff", "--only", "django"]) == 2
    out = capsys.readouterr().out
    assert "otra corrida del comando está en la prueba de humo o en la de contraste" in out
    assert not [command for command in started if command[:2] == ["docker", "run"]]
    # Control: cuando esa corrida termina, sí los crea.
    other.close()
    assert docker_up.main(["--fast", "--only", "ruff", "--only", "django"]) == 0
    assert [command for command in started if command[:2] == ["docker", "run"]]


def test_the_smoke_runs_in_three_parts_and_repeats_only_what_failed(docker_up, monkeypatch, capsys):
    """Tres procesos a la vez, que juntos corren todas sus pasadas; si una comprobación falla, la
    orden del final repite solo esa, con el sitio y la cuenta que levanta el comando."""
    started = []

    def popen(args, stdout, env, **kwargs):
        started.append(args)
        failing = "2/3" in args
        stdout.write("✗ 951 px · La tirada «sube» al teclado\n    no sube\n" if failing else "")
        return SimpleNamespace(wait=lambda: 1 if failing else 0, env=env)

    def site(ctx, log):
        ctx.browser_env = {"BASE": "http://127.0.0.1:8090"}
        return 0

    # Sin Docker ni node: la imagen de las pruebas no trae node.
    monkeypatch.setattr(docker_up, "preflight", lambda ctx, parts, fast: None)
    monkeypatch.setattr(docker_up.subprocess, "Popen", popen, raising=False)
    monkeypatch.setitem(docker_up.RUNNERS, "sitio", site)
    assert docker_up.main(["--only", "humo"]) == 1
    assert [args[-2:] for args in started] == [["--parte", f"{k}/3"] for k in (1, 2, 3)]
    out = capsys.readouterr().out
    assert "    ✗ 951 px · La tirada «sube» al teclado" in out
    again = "python3 tools/ci/checks.py --only humo --solo 'La tirada «sube» al teclado'"
    assert f"Para repetir solo lo que falló: {again}" in out
    # Control: esa orden corre solo esa, en un proceso, y queda en verde.
    started.clear()
    assert docker_up.main(["--only", "humo", "--solo", "La tirada «sube» al teclado"]) == 0
    assert started == [
        [
            "node",
            "tools/ux/browser-smoke.js",
            "--base",
            "http://127.0.0.1:8090",
            "--solo",
            "La tirada «sube» al teclado",
        ]
    ]
    assert "Todo en verde." in capsys.readouterr().out


def test_the_command_reads_the_failures_as_the_smoke_writes_them(checks):
    """La orden que repite lo que falló sale de las líneas que escribe la prueba de humo."""
    smoke = read("tools/ux/browser-smoke.js")
    line = "console.log(`${problems.length ? '✗' : '✓'} ${width} px · ${check.name}`);"
    assert line in smoke, (
        "tools/ux/browser-smoke.js ya no escribe «✗ <ancho> px · <nombre>» al fallar una "
        "comprobación, y FAILED_CHECK, en tools/ci/checks.py, lee ese formato para dar la orden "
        "que repite solo lo que falló. Si cambiaste esa línea, cambia también FAILED_CHECK y esta "
        "prueba."
    )
    assert checks.FAILED_CHECK.findall("✗ 951 px · Una, con · y «comillas»") == [
        "Una, con · y «comillas»"
    ]
    assert "process.env.UX_REPEAT" in smoke, (
        "tools/ux/browser-smoke.js ya no lee UX_REPEAT, con que tools/ci/checks.py le pide que la "
        "orden de repetir sea la suya, que levanta el sitio y su cuenta. Si la renombraste, "
        "renómbrala también en run_smoke."
    )


def test_solo_without_the_smoke_is_refused(checks, capsys):
    """Un --solo en una corrida sin la prueba de humo no elegiría nada: callarlo daría por bueno
    algo que no se miró. El comando lo rechaza y dice cómo sumar la prueba."""
    assert checks.main(["--only", "ruff", "--solo", "tirada"]) == 2
    out = capsys.readouterr().out
    assert "--solo elige comprobaciones de la prueba de humo" in out
    assert "súmala con --browser o con --only humo" in out


def test_gitleaks_also_reads_what_is_not_in_a_commit_yet(checks, tmp_path, monkeypatch):
    """Un secreto se ve antes de entrar al historial, que es público: también en un archivo nuevo
    que git aún no rastrea. Solo se leen los archivos que git lista, en una copia."""
    root = tmp_path / "arbol"
    for name in ("tools/nuevo.py", "docs/cambiado.md", "docs/igual.md"):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text("x\n", encoding="utf-8")
    listings = {"diff": "docs/cambiado.md\ndocs/borrado.md\n", "ls-files": "tools/nuevo.py\n"}
    monkeypatch.setattr(checks, "ROOT", root)
    monkeypatch.setattr(checks, "git", lambda *args: listings[args[0]])
    read, verdict = [], {"pending": 1}

    class Ctx:
        def download(self, name):
            return "gitleaks"

        def host(self, log, command, **kwargs):
            if "--no-git" not in command:
                return 0  # el historial, limpio
            folder = Path(kwargs.get("cwd", "."), command[command.index("--source") + 1])
            files = sorted(
                str(path.relative_to(folder)) for path in folder.rglob("*") if path.is_file()
            )
            if files == [".github/workflows/fuga.yml"]:
                return 1  # el token inventado se detecta
            read.extend(files)
            return verdict["pending"]

    assert checks.run_gitleaks(Ctx(), io.StringIO()) == 1
    assert read == ["docs/cambiado.md", "tools/nuevo.py"]
    # Control: sin nada en lo que no está en un commit, la parte queda en verde.
    read.clear()
    verdict["pending"] = 0
    assert checks.run_gitleaks(Ctx(), io.StringIO()) == 0 and read


def test_a_tree_that_changed_while_running_is_not_given_as_green(docker_up, monkeypatch, capsys):
    """Si el árbol cambió mientras corría, lo comprobado ya no es lo que hay: dar el verde
    dejaría pasar lo que se editó a mitad de corrida."""
    trees = iter(["antes", "después"])
    monkeypatch.setattr(docker_up, "fingerprint", lambda: next(trees))
    monkeypatch.setitem(docker_up.RUNNERS, "gitleaks", lambda ctx, log: 0)
    assert docker_up.main(["--only", "gitleaks"]) == 2
    out = capsys.readouterr().out
    assert "El árbol cambió mientras corría" in out and "Todo en verde." not in out


def test_a_part_does_not_run_when_the_one_it_needs_failed(docker_up, monkeypatch, capsys):
    """El chequeo de producción consulta la base que dejan las migraciones."""
    ran = []
    monkeypatch.setattr(docker_up, "preflight", lambda ctx, parts, fast: None)
    monkeypatch.setitem(docker_up.RUNNERS, "migraciones", lambda ctx, log: 1)
    monkeypatch.setitem(docker_up.RUNNERS, "deploy", lambda ctx, log: ran.append("deploy") or 0)
    assert docker_up.main(["--only", "deploy"]) == 1
    out = capsys.readouterr().out
    assert ran == [] and "rojo: migraciones" in out and "sin comprobar: deploy" in out
    assert "no corrió, porque migraciones no quedó en verde" in out
    # Control: con las migraciones en verde, corre.
    monkeypatch.setitem(docker_up.RUNNERS, "migraciones", lambda ctx, log: 0)
    assert docker_up.main(["--only", "deploy"]) == 0 and ran == ["deploy"]


def test_fast_looks_at_what_changed_and_at_what_git_does_not_track_yet(
    checks, tmp_path, monkeypatch
):
    """--fast revisa lo cambiado y también lo nuevo que git aún no rastrea, que llegará al CI
    con el próximo `git add`; lo borrado no se revisa."""
    for name in ("backend/apps/site/views.py", "tools/ux/nuevo.js", "docs/notas.md"):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text("x\n", encoding="utf-8")
    listings = {
        "diff": "backend/apps/site/views.py\ndocs/borrado.md\n",
        "ls-files": "tools/ux/nuevo.js\ndocs/notas.md\n",
    }
    monkeypatch.setattr(checks, "ROOT", tmp_path)
    monkeypatch.setattr(checks, "git", lambda *args: listings[args[0]])
    # Lo borrado no se revisa; lo nuevo, sí.
    assert checks.changed_files() == [
        "backend/apps/site/views.py",
        "docs/notas.md",
        "tools/ux/nuevo.js",
    ]


def test_an_unknown_part_is_rejected_with_the_list_of_parts(checks, capsys):
    """Una parte mal escrita no puede correr «nada» y dar verde: el comando la rechaza y
    lista las que hay."""
    assert checks.main(["--only", "pytets"]) == 2
    out = capsys.readouterr().out
    assert "no hay partes llamadas pytets" in out and "pytest" in out


def test_a_full_run_says_how_to_rehearse_the_jobs_it_does_not_run(checks, capsys):
    """El arranque de producción y el respaldo no caben en este comando: la corrida entera da la
    orden que ensaya en local cada job de tools/ci/run_step.py."""
    run_step = load("tools/ci/run_step.py")
    assert checks.summarize([], Path("registros"), 1.0, changed=False) == 0
    out = capsys.readouterr().out
    for job in run_step.JOBS:
        assert f"python3 tools/ci/run_step.py {job}" in out, job
    # Control: con --fast, que corre lo que puede, lo que falta no se dice.
    checks.summarize([], Path("registros"), 1.0, changed=False, fast=True)
    assert "run_step.py" not in capsys.readouterr().out
