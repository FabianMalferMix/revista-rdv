"""tools/ci/watch.py, que espera el CI de un commit y, si falla, trae lo que dice cada job en rojo sin
abrir su registro.

Las respuestas de `gh` son las de un run de verdad, guardadas en saved_ci_run/: el del PR de prueba
que rompió a propósito una prueba, una regla de bandit, la guarda de identificadores, ESLint y un
paso de prod-runtime. Los registros van recortados al paso que falló.
"""

import json
import re
import subprocess
from pathlib import Path

import pytest

from tests.repo_root import load

SAVED = Path(__file__).with_name("saved_ci_run")
REPO = "FabianMalferMix/revista-rdv"
SHA = "6525b18f4cc6f7fdc62e32af145494687f01aa86"
RUN = json.loads((SAVED / "runs.json").read_text(encoding="utf-8"))["workflow_runs"][0]


def run_as(status, conclusion=None, **changes):
    """El run guardado, en otro momento de su vida: en cola, corriendo o terminado."""
    return {**RUN, "status": status, "conclusion": conclusion, **changes}


class FakeGitHub:
    """`gh api` con las respuestas guardadas. `runs` son las respuestas sucesivas a la consulta de
    los runs del commit, una por cada vuelta de watch.py; la última se repite."""

    def __init__(self, *runs, conclusion="failure"):
        self.runs = list(runs)
        self.conclusion = conclusion
        self.asked = []

    def __call__(self, *args):
        assert args[0] == "api", args
        path = args[1]
        self.asked.append(path)
        if path == f"repos/{REPO}/actions/runs?head_sha={SHA}&per_page=50":
            runs = self.runs.pop(0) if len(self.runs) > 1 else self.runs[0]
            return json.dumps({"workflow_runs": runs})
        if path == f"repos/{REPO}/actions/runs/{RUN['id']}/jobs?per_page=100":
            jobs = json.loads((SAVED / "jobs.json").read_text(encoding="utf-8"))["jobs"]
            if self.conclusion == "success":
                jobs = [{**job, "conclusion": "success"} for job in jobs]
            return json.dumps({"jobs": jobs})
        if found := re.fullmatch(rf"repos/{REPO}/check-runs/(\d+)/annotations\?per_page=100", path):
            return (SAVED / f"annotations-{found.group(1)}.json").read_text(encoding="utf-8")
        if found := re.fullmatch(rf"repos/{REPO}/actions/jobs/(\d+)/logs", path):
            return (SAVED / f"log-{found.group(1)}.txt").read_text(encoding="utf-8")
        raise AssertionError(f"gh api {path}: la prueba no lo espera")


def fake_git(*args):
    """git, en un clon del repositorio con el commit del run."""
    if args[:2] == ("remote", "get-url"):
        return subprocess.CompletedProcess(args, 0, f"git@github.com:{REPO}.git\n", "")
    if args[0] == "rev-parse":
        return subprocess.CompletedProcess(args, 0, f"{SHA}\n", "")
    raise AssertionError(f"git {' '.join(args)}: la prueba no lo espera")


@pytest.fixture
def watch(monkeypatch):
    """watch.py, sin esperas de verdad: sus vueltas pasan en el acto."""
    module = load("tools/ci/watch.py")
    clock = iter(range(0, 100_000, 20))
    monkeypatch.setattr(module, "git", fake_git)
    monkeypatch.setattr(module.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(module.time, "monotonic", lambda: next(clock))
    return module


def test_a_red_run_brings_what_each_job_says_without_opening_its_log(watch, monkeypatch, capsys):
    """Lo que falló en el CI, con su archivo y su línea, en la terminal: una prueba, bandit, la
    guarda de identificadores, ESLint y un paso de prod-runtime."""
    github = FakeGitHub([run_as("completed", "failure")])
    monkeypatch.setattr(watch, "gh", github)
    assert watch.main([SHA[:7]]) == 1
    out = capsys.readouterr().out
    rule, ticket = f"B{324}", f"B{999}"
    for line in (
        "  Cabeceras defensivas: /media/evil.html se sirve sin «X-Content-Type-Options: nosniff».",
        f"  backend/apps/site/views.py:275: bandit {rule}: Use of weak MD5 hash for security. "
        "Consider usedforsecurity=False",
        f"  backend/config/staticfiles.py:20: Identificador en el código: «{ticket}» es un "
        "identificador de decisión, de ticket o de sesión. Esa historia va en el mensaje del "
        "commit: quítalo de la línea.",
        "  backend/tests/config/test_rotulos_espanol.py:72: "
        "test_cada_app_propia_tiene_rotulo_en_espanol: AssertionError: assert {'content': "
        "[...unidad'], ...} == {'content': [...unidad'], ...}",
        "  backend/static/js/buscador.js:11: ESLint no-unused-vars: 'sinUso' is assigned a value "
        "but never used. (regla no-unused-vars)",
        # Las líneas de después de la primera, sangradas bajo ella.
        "    En local lo repite python3 tools/ci/checks.py --only eslint; tools/ux/README.md "
        "explica las dos configuraciones.",
        # El final del paso que falló, sin la hora de cada línea.
        "    backend/static/js/buscador.js:11:9  error  'sinUso' is assigned a value but never "
        "used.  no-unused-vars",
        "  El registro entero: https://github.com/FabianMalferMix/revista-rdv/actions/runs/"
        "51130599753/job/157899997261",
        "El CI de 6525b18f4cc6 quedó en rojo.",
    ):
        assert line in out.splitlines(), line
    # La anotación que GitHub pone a cada paso que falla no dice nada que el resto no diga.
    assert "Process completed with exit code" not in out.replace("##[error]Process completed", "")
    # Control: de los jobs en verde no trae nada.
    for job in ("build-prod", "backup-restore"):
        assert f"\n{job}, " not in out
        assert f"  {job}: en verde" in out


def test_it_waits_for_the_ci_run_of_that_exact_commit(watch, monkeypatch, capsys):
    """Justo después de un push, el run todavía no existe, y los checks del PR pueden ser los del
    commit anterior. watch.py espera el del commit exacto, del workflow del CI, y lo sigue hasta
    que termina."""
    other_workflow = run_as("completed", "success", id=1, path=".github/workflows/otro.yml")
    previous_commit = run_as("completed", "success", id=2, head_sha="0" * 40)
    github = FakeGitHub(
        [],
        [other_workflow, previous_commit],
        [other_workflow, previous_commit, run_as("queued")],
        [run_as("in_progress")],
        [run_as("completed", "success")],
        conclusion="success",
    )
    monkeypatch.setattr(watch, "gh", github)
    assert watch.main([SHA]) == 0
    out = capsys.readouterr().out
    assert "El CI de 6525b18f4cc6 quedó en verde." in out
    assert f"El run {RUN['html_url']}:" in out
    # Siguió el run hasta el final: preguntó por él en cada vuelta, y por sus jobs.
    runs = [path for path in github.asked if "/actions/runs?" in path]
    assert len(runs) == 5
    assert all(f"/runs/{RUN['id']}/" in path for path in github.asked if "/jobs?" in path)
    # Control: en verde no pide anotaciones ni registros.
    assert not [path for path in github.asked if "annotations" in path or "/logs" in path]


def test_without_a_run_it_says_how_to_check_the_push(watch, monkeypatch, capsys):
    """Si el run no aparece, lo más probable es que el push no haya llegado: el mensaje lo dice,
    con la orden que lo comprueba, y sale con 2."""
    monkeypatch.setattr(watch, "gh", FakeGitHub([]))
    assert watch.main([SHA]) == 2
    out = capsys.readouterr().out
    assert "no apareció ningún run del CI para 6525b18f4cc6" in out
    assert "git log origin/<rama> -1" in out


def test_the_tail_is_the_end_of_the_step_that_failed(watch):
    """Las últimas líneas del paso que falló, desde su «Run» hasta el error, sin la hora."""
    log = (SAVED / "log-157899997261.txt").read_text(encoding="utf-8")
    tail = watch.failed_step_tail(log)
    assert tail[0].startswith("##[group]Run tools/ux/node_modules/.bin/eslint")
    assert tail[-1] == "##[error]Process completed with exit code 1."
    assert not any(re.match(r"\d{4}-\d\d-\d\dT", line) for line in tail)
    # Control: con un tope menor, las últimas de ese paso, no las de otro.
    assert watch.failed_step_tail(log, size=3) == tail[-3:]
