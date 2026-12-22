#!/usr/bin/env python3
"""Espera el run del workflow «CI» de un commit y lo sigue. Si falla, trae lo que dice cada job en
rojo, sin abrir su registro: sus anotaciones (archivo, línea y qué falló) y las últimas líneas del
paso que falló.

    python3 tools/ci/watch.py 1a2b3c4      # el run de ese commit
    python3 tools/ci/watch.py HEAD         # el del commit en que estás, ya con push
    python3 tools/ci/watch.py 395          # el del último commit de ese PR

Espera por el commit exacto, y no por el PR: justo después de un push, el PR todavía puede enseñar
los checks del commit anterior. El repositorio sale de `git remote get-url origin`, y lo de GitHub
se pide con `gh`, con su sesión.

Sale con 0 si el run quedó en verde, con 1 si falló y con 2 si no pudo seguirlo.
"""

import argparse
import json
import re
import subprocess
import sys
import time

WORKFLOW = ".github/workflows/ci.yml"
POLL = 20  # segundos entre una consulta y la siguiente
APPEAR = 300  # lo que espera a que aparezca el run tras el push
TAIL = 40  # las líneas del paso que falló que trae
# Un número de PR tiene menos cifras que el SHA abreviado más corto que da git.
PR_NUMBER = re.compile(r"^\d{1,6}$")
# Cada línea del registro de un job empieza con su hora.
STAMP = re.compile(r"^\d{4}-\d\d-\d\dT[\d:.]+Z ")
FAILED = ("failure", "timed_out", "cancelled", "startup_failure", "action_required")
STATES = {
    "queued": "en cola",
    "waiting": "esperando",
    "pending": "esperando",
    "in_progress": "corriendo",
    "success": "en verde",
    "failure": "en rojo",
    "cancelled": "cancelado",
    "skipped": "saltado",
    "timed_out": "pasado de tiempo",
    "neutral": "neutro",
}


class CannotWatch(Exception):
    """No se pudo seguir el run: el mensaje dice por qué y cómo se arregla."""


def say(text=""):
    print(text, flush=True)


def gh(*args):
    """La salida de `gh` con esos argumentos."""
    try:
        result = subprocess.run(["gh", *args], capture_output=True, text=True, timeout=120)
    except FileNotFoundError:
        raise CannotWatch(
            "gh no está instalado. Instálalo (https://cli.github.com) y entra con `gh auth login`."
        ) from None
    except subprocess.TimeoutExpired:
        raise CannotWatch(f"`gh {' '.join(args)}` no contestó en dos minutos.") from None
    if result.returncode != 0:
        detail = result.stderr.strip()[-300:]
        raise CannotWatch(
            f"`gh {' '.join(args)}` falló: {detail}. Si dice que falta la sesión, entra con "
            "`gh auth login`; si es la red, vuelve a correr el comando."
        )
    return result.stdout


def api(path):
    return json.loads(gh("api", path))


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True)


def repository():
    """El dueño y el nombre del repositorio de `origin`, como «dueño/nombre»."""
    url = git("remote", "get-url", "origin").stdout.strip()
    match = re.search(r"github\.com[:/]([\w.-]+/[\w.-]+?)(?:\.git)?/?$", url)
    if not match:
        raise CannotWatch(
            f"`git remote get-url origin` da «{url}», que no es un repositorio de GitHub: corre "
            "el comando desde el árbol del repositorio."
        )
    return match.group(1)


def resolve(repo, target):
    """El SHA entero del commit: el último de un PR, o el que nombra `target`."""
    if PR_NUMBER.match(target):
        return api(f"repos/{repo}/pulls/{target}")["head"]["sha"]
    local = git("rev-parse", "--verify", "--quiet", f"{target}^{{commit}}")
    if local.returncode == 0:
        return local.stdout.strip()
    return api(f"repos/{repo}/commits/{target}")["sha"]


def latest_run(repo, sha):
    """El último run del workflow CI de ese commit, o None si todavía no hay ninguno."""
    runs = api(f"repos/{repo}/actions/runs?head_sha={sha}&per_page=50")["workflow_runs"]
    ours = [run for run in runs if run["path"] == WORKFLOW and run["head_sha"] == sha]
    return max(ours, key=lambda run: (run["id"], run["run_attempt"]), default=None)


def follow(repo, sha, timeout):
    """Espera a que el run termine, y dice cada cambio de sus jobs. Devuelve el run y sus jobs."""
    started = time.monotonic()
    states = {}
    while True:
        run = latest_run(repo, sha)
        waited = time.monotonic() - started
        if run is None:
            if waited > APPEAR:
                raise CannotWatch(
                    f"en {APPEAR // 60} min no apareció ningún run del CI para {sha[:12]}. ¿Llegó "
                    "el push? `git push` lo sube; `git log origin/<rama> -1` dice qué hay allá."
                )
        else:
            if not states:
                say(f"El run {run['html_url']}:")
            jobs = api(f"repos/{repo}/actions/runs/{run['id']}/jobs?per_page=100")["jobs"]
            for job in jobs:
                state = job["conclusion"] or job["status"]
                if states.get(job["name"]) != state:
                    states[job["name"]] = state
                    say(f"  {job['name']}: {STATES.get(state, state)}")
            if run["status"] == "completed":
                return run, jobs
        if waited > timeout:
            raise CannotWatch(
                f"el run del CI de {sha[:12]} no terminó en {timeout // 60} min. Míralo en GitHub, "
                "o vuelve a correr el comando, que lo sigue desde donde va."
            )
        time.sleep(POLL)


def failed_step_tail(log, size=TAIL):
    """Las últimas `size` líneas del paso que falló, sin la hora: el registro de un job marca el
    principio de cada paso con «##[group]Run» y el final del que falló con «##[error]Process
    completed»."""
    lines = [STAMP.sub("", line) for line in log.splitlines()]
    end = next(
        (i for i, line in enumerate(lines) if line.startswith("##[error]Process completed")),
        len(lines) - 1,
    )
    start = max((i for i in range(end) if lines[i].startswith("##[group]Run ")), default=0)
    return lines[max(start, end - size + 1) : end + 1]


def annotations(repo, job):
    """Lo que el job anotó, sin la anotación genérica de GitHub de cada paso que falla."""
    notes = api(f"repos/{repo}/check-runs/{job['id']}/annotations?per_page=100")
    return [
        note for note in notes if not note["message"].startswith("Process completed with exit code")
    ]


def describe(note):
    where = f"{note['path']}:{note['start_line']}: " if note["path"] != ".github" else ""
    title = f"{note['title']}: " if note["title"] else ""
    return f"{where}{title}{note['message']}"


def report(repo, jobs):
    for job in jobs:
        if job["conclusion"] not in FAILED:
            continue
        say(f"\n{job['name']}, {STATES.get(job['conclusion'], job['conclusion'])}:")
        notes = annotations(repo, job)
        for note in notes:
            # Un mensaje puede tener varias líneas: las de después van sangradas bajo la primera.
            first, *rest = describe(note).splitlines() or [""]
            say(f"  {first}")
            for line in rest:
                say(f"    {line}")
        if not notes:
            say("  Sin anotaciones: lo que falló está en las líneas de abajo.")
        say("  Las últimas líneas del paso que falló:")
        for line in failed_step_tail(gh("api", f"repos/{repo}/actions/jobs/{job['id']}/logs")):
            say(f"    {line}")
        say(f"  El registro entero: {job['html_url']}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("target", metavar="SHA|PR", help="el commit, o el número del PR")
    parser.add_argument(
        "--timeout", type=int, default=60, metavar="MIN", help="cuánto esperar (60 min)"
    )
    args = parser.parse_args(argv)
    try:
        repo = repository()
        sha = resolve(repo, args.target)
        say(f"Espero el CI de {sha[:12]}, en {repo}.")
        run, jobs = follow(repo, sha, args.timeout * 60)
        if run["conclusion"] == "success":
            say(f"\nEl CI de {sha[:12]} quedó en verde.")
            return 0
        report(repo, jobs)
        say(f"\nEl CI de {sha[:12]} quedó {STATES.get(run['conclusion'], run['conclusion'])}.")
        return 1
    except CannotWatch as problem:
        say(f"No se pudo seguir el CI: {problem}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
