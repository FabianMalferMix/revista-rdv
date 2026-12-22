#!/usr/bin/env python3
"""Ensaya en local los jobs del CI que solo corren en GitHub: el arranque de producción tras Caddy
(prod-runtime) y el respaldo (backup-restore), con sus pasos tal como están en
.github/workflows/ci.yml.

    python3 tools/ci/run_step.py prod-runtime                  # el job entero
    python3 tools/ci/run_step.py prod-runtime "Cabeceras defensivas de /media/"
    python3 tools/ci/run_step.py backup-restore
    python3 tools/ci/run_step.py --lista                       # los pasos de cada job
    python3 tools/ci/run_step.py --desarmar                    # baja lo suyo, y nada más

Cada corrida empieza de cero, como un runner nuevo: baja lo que dejó la anterior, copia el árbol,
con lo que no tiene commit, a ~/.cache/resenas-run-step/arbol/ y corre cada `run:` con `bash -e`
desde esa copia. Con pasos nombrados (basta un trozo del nombre), corren antes los que preparan
el job: PREPARATION.

Todo va en su propio proyecto de Compose, «resenas-ensayo», con los puertos solo en 127.0.0.1, y
lo que los pasos crean fuera de Compose lleva ese nombre delante. Antes de correr, le pregunta a
Compose qué proyecto usarían los pasos, y se niega si no es ese: nunca toca el del sitio de
desarrollo. Al terminar deja el proyecto arriba, para mirarlo, y --desarmar lo baja tras comprobar
que lo que va a borrar es suyo.

Sale con 0 si todo quedó en verde, con 1 si falló un paso y con 2 si no pudo correrlos.
"""

import argparse
import difflib
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ".github/workflows/ci.yml"
JOBS = ("prod-runtime", "backup-restore")
PROJECT = "resenas-ensayo"
HOME = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "resenas-run-step"
COPY = HOME / "arbol"
TEMP = HOME / "temp"
LOGS = HOME / "registros"
GITHUB_ENV = HOME / "github_env"
# Los pasos que preparan lo que miran los demás: con pasos nombrados, corren antes que ellos.
PREPARATION = {
    "prod-runtime": (
        "El compose de producción se carga",
        "El Caddyfile es válido",
        "Levantar producción con su compose",
    ),
    "backup-restore": ("Construir imagen de producción",),
}
# Lo del entorno de quien corre el guion que pasa a los pasos; lo demás no, como en un runner
# nuevo: una POSTGRES_PASSWORD exportada en la terminal, por ejemplo, le ganaría al .env.
INHERITED = (
    "PATH",
    "HOME",
    "USER",
    "LOGNAME",
    "LANG",
    "LC_ALL",
    "TERM",
    "TZ",
    "DOCKER_HOST",
    "DOCKER_CONTEXT",
    "DOCKER_CONFIG",
    "DOCKER_CERT_PATH",
    "DOCKER_TLS_VERIFY",
    "XDG_RUNTIME_DIR",
)
# Las variables de un job que nombran lo que crea fuera de Compose: en local llevan delante el
# nombre del proyecto, para que se sepa de quién son y se borren con él.
NAMED = ("PROD_IMAGE", "BACKUP_IMAGE", "BK_NET", "BK_DB", "BK_PING")
LABEL = "com.docker.compose.project"
COMMAND = re.compile(r"^::(error|warning|notice)(?: ([^:]*))?::(.*)$")
LEVELS = {"error": "FALLO", "warning": "AVISO", "notice": "NOTA"}
KEY = re.compile(r"^([A-Za-z_][\w-]*):(?:[ \t]+(.*?))?[ \t]*$")


class CannotRun(Exception):
    """No se pudo ensayar: el mensaje dice por qué y cómo se arregla."""


def say(text=""):
    print(text, flush=True)


@dataclass
class Step:
    """Un paso de un job, con lo que dice cada una de sus claves."""

    name: str
    line: int  # la de su «- » en el workflow, contada desde 1
    fields: dict = field(default_factory=dict)

    @property
    def label(self):
        return self.name or self.fields.get("uses") or f"el paso de la línea {self.line}"


@dataclass
class Result:
    step: Step
    status: str  # verde, rojo, saltado o sin correr
    detail: str = ""
    seconds: float | None = None
    log: Path | None = None


# ── Los pasos, leídos del workflow por su sangría ────────────────────────────────────────────
# El guion corre con el python3 de la máquina, sin dependencias: no cuenta con PyYAML.
# backend/tests/infra/test_run_step.py compara lo que lee con lo que lee PyYAML.


def _indent(line):
    return len(line) - len(line.lstrip(" "))


def _scalar(value):
    """Un escalar de una línea, sin sus comillas ni el comentario que lo siga."""
    if value.startswith('"'):
        return json.JSONDecoder().raw_decode(value)[0]
    if value.startswith("'"):
        found = re.match(r"'((?:[^']|'')*)'", value)
        return found.group(1).replace("''", "'") if found else value
    return re.split(r"[ \t]#", value, maxsplit=1)[0].rstrip()


def _mapping(lines, where):
    """Un mapa de YAML en bloque, con sus claves en la columna 0 (`lines` ya va sin la sangría
    del mapa). Lee escalares de una línea, bloques literales (`|`, `|-`) y mapas de escalares."""
    result = {}
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        match = KEY.match(line)
        if not match:
            raise CannotRun(
                f"{WORKFLOW}, {where}: no sé leer «{line.strip()}». run_step.py lee los pasos por su "
                "sangría, sin PyYAML: escribe el paso como los demás."
            )
        key, value = match.group(1), match.group(2) or ""
        body = []
        i += 1
        while i < len(lines) and (not lines[i].strip() or _indent(lines[i]) > 0):
            body.append(lines[i])
            i += 1
        while body and not body[-1].strip():
            body.pop()
        depth = min((_indent(text) for text in body if text.strip()), default=0)
        inner = [text[depth:] if text.strip() else "" for text in body]
        if value in ("|", "|-"):
            result[key] = "\n".join(inner) + ("\n" if value == "|" and inner else "")
        elif not value:
            result[key] = _mapping(inner, where)
        elif body:
            raise CannotRun(
                f"{WORKFLOW}, {where}: «{key}» sigue en la línea de abajo. run_step.py solo lee "
                "valores de una línea o bloques con «|»."
            )
        else:
            result[key] = _scalar(value)
    return result


def _job_lines(lines, job):
    """Dónde empieza y dónde termina el cuerpo del job: hasta la próxima línea con dos espacios
    de sangría o menos."""
    try:
        start = lines.index(f"  {job}:") + 1
    except ValueError:
        raise CannotRun(
            f"{WORKFLOW} no tiene el job «{job}». Los que ensaya run_step.py: {', '.join(JOBS)}."
        ) from None
    end = next(
        (i for i in range(start, len(lines)) if lines[i].strip() and _indent(lines[i]) <= 2),
        len(lines),
    )
    return start, end


def job_fields(text, job):
    """Las claves del job que no son sus pasos: `env`, `timeout-minutes`…"""
    lines = text.splitlines()
    start, end = _job_lines(lines, job)
    body = [line[4:] if line.strip() else "" for line in lines[start:end]]
    if "steps:" in body:
        body = body[: body.index("steps:")]
    return _mapping(body, f"el job {job}")


def job_steps(text, job):
    """Los pasos del job, en orden."""
    lines = text.splitlines()
    start, end = _job_lines(lines, job)
    try:
        first = lines.index("    steps:", start, end) + 1
    except ValueError:
        raise CannotRun(f"{WORKFLOW}: el job «{job}» no tiene «    steps:».") from None
    steps = []
    for i in (i for i in range(first, end) if lines[i].startswith("      - ")):
        stop = next(
            (j for j in range(i + 1, end) if lines[j].strip() and _indent(lines[j]) <= 6), end
        )
        body = [lines[i][8:]] + [line[8:] if line.strip() else "" for line in lines[i + 1 : stop]]
        fields = _mapping(body, f"el paso de la línea {i + 1}")
        steps.append(Step(name=fields.get("name", ""), line=i + 1, fields=fields))
    return steps


def workflow():
    path = ROOT / WORKFLOW
    if not path.is_file():
        raise CannotRun(f"No encuentro {WORKFLOW}: corre el guion desde el árbol del repositorio.")
    return path.read_text(encoding="utf-8")


# ── Qué pasos corren ─────────────────────────────────────────────────────────────────────────


def select(job, steps, wanted):
    """Los pasos que corren: todos, o los nombrados con los que preparan el job delante. Cada
    nombre vale entero o por un trozo que esté en uno solo."""
    if not wanted:
        return steps
    names = [step.name for step in steps if step.name]
    chosen = set()
    for piece in wanted:
        matches = [name for name in names if name == piece] or [
            name for name in names if piece.casefold() in name.casefold()
        ]
        if len(matches) == 1:
            chosen.add(matches[0])
            continue
        if matches:
            raise CannotRun(
                f"«{piece}» está en {len(matches)} pasos de {job}: "
                f"{', '.join(f'«{name}»' for name in matches)}. Escribe más de su nombre."
            )
        close = difflib.get_close_matches(piece, names, n=3, cutoff=0.4)
        hint = f" Los más parecidos: {', '.join(f'«{name}»' for name in close)}." if close else ""
        raise CannotRun(
            f"«{piece}» no es un paso de {job}.{hint} Todos, con python3 tools/ci/run_step.py "
            "--lista."
        )
    keep = chosen | set(PREPARATION[job])
    return [
        step
        for step in steps
        if step.name in keep
        or "uses" in step.fields
        or step.fields.get("if", "").strip() == "failure()"
    ]


def check_supported(job, steps):
    """Se niega a ensayar lo que bash no correría igual que GitHub."""
    for step in steps:
        shell = step.fields.get("shell", "bash")
        if shell != "bash":
            raise CannotRun(
                f"El paso «{step.label}» de {job} corre con `shell: {shell}`, y run_step.py solo "
                "ensaya pasos de bash."
            )
        if "${{" in step.fields.get("run", ""):
            raise CannotRun(
                f"El paso «{step.label}» de {job} usa una expresión de GitHub (${{{{ … }}}}), "
                "que bash no entiende y run_step.py no resuelve. Pásala por el `env:` del paso, "
                "con un valor que valga también en local."
            )


# ── El entorno de los pasos y la copia del árbol ─────────────────────────────────────────────


def prod_env():
    """Lo que dice ci/prod.env, el entorno de producción del CI."""
    values = {}
    for line in (ROOT / "ci" / "prod.env").read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.lstrip().startswith("#") and "=" in line:
            name, value = line.split("=", 1)
            values[name.strip()] = value.strip()
    return values


def step_environment(job, job_env, written):
    """El entorno de cada paso: lo de un runner de GitHub, atado al proyecto del ensayo. Le gana
    al .env que el primer paso de prod-runtime copia de ci/prod.env."""
    env = {name: os.environ[name] for name in INHERITED if name in os.environ}
    ports = prod_env()
    env.update(
        CI="true",
        GITHUB_ACTIONS="true",
        GITHUB_JOB=job,
        GITHUB_WORKSPACE=str(COPY),
        RUNNER_TEMP=str(TEMP),
        GITHUB_ENV=str(GITHUB_ENV),
        COMPOSE_PROJECT_NAME=PROJECT,
        APP_VERSION=PROJECT,
        PROXY_HTTP_PORT=f"127.0.0.1:{ports['PROXY_HTTP_PORT']}",
        PROXY_HTTPS_PORT=f"127.0.0.1:{ports['PROXY_HTTPS_PORT']}",
    )
    for name, value in job_env.items():
        env[name] = f"{PROJECT}-{value}" if name in NAMED else str(value)
    env.update(written)
    return env


def read_github_env():
    """Lo que los pasos dejaron en $GITHUB_ENV, como NOMBRE=valor."""
    if not GITHUB_ENV.exists():
        return {}
    pairs = (line.split("=", 1) for line in GITHUB_ENV.read_text(encoding="utf-8").splitlines())
    return {pair[0]: pair[1] for pair in pairs if len(pair) == 2}


def listed_files():
    """Lo que iría en un commit: lo rastreado y lo nuevo que no ignora .gitignore."""
    try:
        listing = subprocess.run(
            ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
            cwd=ROOT,
            capture_output=True,
            check=True,
            timeout=60,
        ).stdout
    except (OSError, subprocess.SubprocessError) as error:
        raise CannotRun(
            f"git no pudo listar los archivos del árbol ({error}): corre el guion desde el árbol "
            "del repositorio, con git instalado."
        ) from None
    return [name for name in listing.decode().split("\0") if name]


def copy_tree():
    """Copia el árbol fuera del repositorio, con lo que no tiene commit: es el del runner."""
    COPY.mkdir(parents=True)
    for name in listed_files():
        source, target = ROOT / name, COPY / name
        if not source.is_symlink() and not source.exists():
            continue  # borrado del árbol, y todavía en el índice
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.is_symlink():
            target.symlink_to(os.readlink(source))
        else:
            shutil.copy2(source, target)


# ── Lo de Docker ─────────────────────────────────────────────────────────────────────────────


def docker(*args, timeout=600):
    """La salida de `docker` con esos argumentos."""
    try:
        result = subprocess.run(["docker", *args], capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        raise CannotRun("docker no está instalado, y los dos jobs lo usan.") from None
    except subprocess.TimeoutExpired:
        raise CannotRun(f"`docker {' '.join(args)}` no terminó en {timeout} s.") from None
    if result.returncode != 0:
        raise CannotRun(f"`docker {' '.join(args)}` falló: {result.stderr.strip()[-400:]}")
    return result.stdout


def development_project():
    """El proyecto del sitio de desarrollo: el `name:` de docker-compose.yml."""
    found = re.search(r"^name: *(\S+)", (ROOT / "docker-compose.yml").read_text(), re.M)
    return found.group(1) if found else ROOT.name


def resulting_project(env):
    """El proyecto que usarían los pasos, preguntado a Compose desde la copia: con el .env que
    deja el primer paso de prod-runtime (ci/prod.env, tal cual) y el entorno de los pasos."""
    shutil.copy2(COPY / "ci" / "prod.env", COPY / ".env")
    try:
        result = subprocess.run(
            ["docker", "compose", "config", "--format", "json"],
            cwd=COPY,
            env=env,
            capture_output=True,
            text=True,
            timeout=120,
        )
    except FileNotFoundError:
        raise CannotRun("docker no está instalado, y los dos jobs lo usan.") from None
    finally:
        (COPY / ".env").unlink()
    if result.returncode != 0:
        raise CannotRun(
            "`docker compose config` falló en la copia, y sin él no sé qué proyecto usarían los "
            f"pasos: {result.stderr.strip()[-400:]}"
        )
    return json.loads(result.stdout)["name"]


def refuse_foreign_project(env):
    """Se niega si los pasos no usarían el proyecto del ensayo: un `down -v` en el del sitio de
    desarrollo borraría su base."""
    project, development = resulting_project(env), development_project()
    if project == development:
        raise CannotRun(
            f"Los pasos usarían el proyecto «{project}», el del sitio de desarrollo, y su "
            "`docker compose down -v` borraría tu base: no corro nada. COMPOSE_PROJECT_NAME, en "
            "el entorno de los pasos (step_environment, en tools/ci/run_step.py), tiene que "
            "ganarle al de ci/prod.env."
        )
    if project != PROJECT:
        raise CannotRun(
            f"Los pasos usarían el proyecto «{project}», y el del ensayo es «{PROJECT}»: no corro "
            "nada en un proyecto que no es el mío. Revisa COMPOSE_PROJECT_NAME en "
            "step_environment, en tools/ci/run_step.py."
        )


def ours():
    """Lo que hay del proyecto en Docker, por su nombre. Antes comprueba que los contenedores con
    la etiqueta del proyecto los armó este guion, desde su copia."""
    for line in docker(
        "ps",
        "-a",
        "--filter",
        f"label={LABEL}={PROJECT}",
        "--format",
        '{{.Names}}\t{{.Label "com.docker.compose.project.working_dir"}}',
    ).splitlines():
        name, workdir = (line.split("\t") + [""])[:2]
        if Path(workdir).resolve() != COPY.resolve():
            raise CannotRun(
                f"El contenedor {name} es del proyecto «{PROJECT}», pero no lo armó este guion: su "
                f"carpeta es «{workdir}». No toco nada. Si es tuyo y lo puedes perder, "
                f"`docker compose -p {PROJECT} down -v` desde esa carpeta."
            )

    def names(*listing, labelled=False):
        found = set(docker(*listing).split())
        if labelled:
            return found
        return {name for name in found if name.startswith(f"{PROJECT}-")}

    tagged = f"label={LABEL}={PROJECT}"
    images = docker("image", "ls", "--format", "{{.Repository}}:{{.Tag}}").split()
    return {
        "contenedores": sorted(
            names("ps", "-a", "--filter", tagged, "--format", "{{.Names}}", labelled=True)
            | names("ps", "-a", "--format", "{{.Names}}")
        ),
        "volúmenes": sorted(
            names("volume", "ls", "--filter", tagged, "--format", "{{.Name}}", labelled=True)
        ),
        "redes": sorted(
            names("network", "ls", "--filter", tagged, "--format", "{{.Name}}", labelled=True)
            | names("network", "ls", "--format", "{{.Name}}")
        ),
        "imágenes": sorted(
            image
            for image in images
            if image.startswith(f"{PROJECT}-") or image == f"resenas-app:{PROJECT}"
        ),
    }


def wipe(path):
    """Borra una carpeta del ensayo. Lo que escribió un contenedor como root se borra desde otro."""
    if not path.exists():
        return
    try:
        shutil.rmtree(path)
        return
    except PermissionError:
        pass
    compose = (ROOT / "docker-compose.yml").read_text()
    image = re.search(r"^\s+image: (postgres:\S+)", compose, re.M).group(1)
    docker(
        "run",
        "--rm",
        "-v",
        f"{path}:/borrar",
        image,
        "sh",
        "-c",
        "rm -rf /borrar/* /borrar/.[!.]* /borrar/..?*",
    )
    shutil.rmtree(path)


SINGULAR = {
    "contenedores": "contenedor",
    "volúmenes": "volumen",
    "redes": "red",
    "imágenes": "imagen",
}


def teardown(images):
    """Baja lo del proyecto y borra su copia; con `images`, también sus imágenes. Comprueba que no
    quedó nada, y devuelve cuánto borró de cada cosa."""
    found = ours()
    if not images:
        found["imágenes"] = []
    commands = {
        "contenedores": ("rm", "-f"),
        "volúmenes": ("volume", "rm"),
        "redes": ("network", "rm"),
        "imágenes": ("rmi",),
    }
    for kind, command in commands.items():
        if found[kind]:
            docker(*command, *found[kind])
    for folder in (COPY, TEMP, LOGS):
        wipe(folder)
    GITHUB_ENV.unlink(missing_ok=True)
    if HOME.exists() and not any(HOME.iterdir()):
        HOME.rmdir()
    left = ours()
    if not images:
        left["imágenes"] = []
    if any(left.values()):
        rest = "; ".join(f"{kind}: {', '.join(items)}" for kind, items in left.items() if items)
        raise CannotRun(
            f"Tras desarmar quedan cosas del proyecto «{PROJECT}» ({rest}). Míralas con "
            "docker ps -a, docker volume ls, docker network ls y docker image ls."
        )
    return {kind: len(items) for kind, items in found.items()}


def busy_ports():
    """Los puertos de ci/prod.env que ya usa alguien en 127.0.0.1."""
    ports = prod_env()
    busy = []
    for port in (ports["PROXY_HTTP_PORT"], ports["PROXY_HTTPS_PORT"]):
        with socket.socket() as probe:
            try:
                probe.bind(("127.0.0.1", int(port)))
            except OSError:
                busy.append(port)
    return busy


# ── Correr los pasos ─────────────────────────────────────────────────────────────────────────


def _unescape(text, is_property=False):
    if is_property:
        text = text.replace("%3A", ":").replace("%2C", ",")
    return text.replace("%0D", "\r").replace("%0A", "\n").replace("%25", "%")


def readable(line):
    """Una línea de la salida de un paso, como se lee en la terminal: una anotación de GitHub,
    con su título y sus líneas."""
    match = COMMAND.match(line)
    if not match:
        return line
    level, properties, message = match.groups()
    values = dict(item.split("=", 1) for item in (properties or "").split(",") if "=" in item)
    title = _unescape(values.get("title", ""), is_property=True)
    first, *rest = _unescape(message).split("\n")
    head = f"{LEVELS[level]} ({title}): {first}" if title else f"{LEVELS[level]}: {first}"
    return "\n".join([head, *(f"    {text}" for text in rest)])


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:50] or "paso"


def run_one(step, index, env, deadline):
    """Corre el `run:` de un paso con `bash -e`, desde la copia, como GitHub. Devuelve si pasó,
    dónde quedó su registro y si se le acabó el tiempo del job."""
    LOGS.mkdir(parents=True, exist_ok=True)
    script = TEMP / f"paso-{index:02d}.sh"
    script.write_text(step.fields["run"], encoding="utf-8")
    log = LOGS / f"{index:02d}-{slug(step.label)}.txt"
    process = subprocess.Popen(
        ["bash", "-e", str(script)],
        cwd=COPY / step.fields.get("working-directory", "."),
        env=env | {name: str(value) for name, value in step.fields.get("env", {}).items()},
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        errors="replace",
        start_new_session=True,
    )
    late = threading.Event()

    def stop():
        late.set()
        os.killpg(process.pid, signal.SIGKILL)

    watchdog = threading.Timer(max(deadline - time.monotonic(), 0), stop)
    watchdog.start()
    try:
        with log.open("w", encoding="utf-8") as written:
            for line in process.stdout:
                written.write(line)
                say("    " + readable(line.rstrip("\n")).replace("\n", "\n    "))
        process.wait()
    finally:
        watchdog.cancel()
    return process.returncode == 0, log, late.is_set()


def duration(seconds):
    seconds = round(seconds)
    return f"{seconds // 60} min {seconds % 60} s" if seconds >= 60 else f"{seconds} s"


def rehearse(job, wanted):
    text = workflow()
    fields = job_fields(text, job)
    chosen = select(job, job_steps(text, job), wanted)
    check_supported(job, chosen)
    timeout = int(fields.get("timeout-minutes", 360))

    if " " in str(HOME):
        raise CannotRun(
            f"La carpeta del ensayo, {HOME}, tiene espacios, y backup-restore arma sus órdenes "
            "con ella sin comillas, como en el runner. Define XDG_CACHE_HOME con una ruta sin "
            "espacios."
        )
    say(f"Ensayo de {job}, en el proyecto «{PROJECT}». Primero, bajo lo de la corrida anterior.")
    teardown(images=False)
    copy_tree()
    TEMP.mkdir(parents=True)
    refuse_foreign_project(step_environment(job, fields.get("env", {}), {}))
    if job == "prod-runtime" and (busy := busy_ports()):
        raise CannotRun(
            f"El puerto {busy[0]} de 127.0.0.1 está ocupado, y los pasos llaman al sitio ahí, como "
            f"en el runner (ci/prod.env). `ss -ltnp 'sport = :{busy[0]}'` dice quién lo usa: "
            "páralo, o espera a que termine."
        )
    say(f"La copia del árbol: {COPY}\n")

    started = time.monotonic()
    deadline = started + timeout * 60
    results = []
    failed = None
    for index, step in enumerate(chosen, start=1):
        condition = step.fields.get("if", "").strip()
        if "uses" in step.fields:
            results.append(Result(step, "saltado", "lo hace la copia del árbol"))
        elif condition == "failure()" and failed is None:
            results.append(Result(step, "saltado", "solo corre si algo falló"))
        elif condition and condition != "failure()":
            results.append(Result(step, "saltado", f"if: {condition}"))
        elif failed is not None and condition != "failure()":
            results.append(Result(step, "sin correr", "falló un paso anterior"))
        else:
            say(f"▶ {step.label}")
            began = time.monotonic()
            env = step_environment(job, fields.get("env", {}), read_github_env())
            passed, log, late = run_one(step, index, env, deadline)
            took = time.monotonic() - began
            detail = f"pasó de los {timeout} min del job" if late else ""
            results.append(Result(step, "verde" if passed else "rojo", detail, took, log))
            if not passed and failed is None:
                failed = results[-1]
            say(f"  {'verde' if passed else 'rojo'}, en {duration(took)}\n")

    say(f"{job}, en {duration(time.monotonic() - started)}:")
    for result in results:
        when = duration(result.seconds) if result.seconds is not None else ""
        note = f"  ({result.detail})" if result.detail else ""
        say(f"  {result.status:<11}{result.step.label[:60]:<62}{when}{note}")
    if failed is not None:
        say(
            f"\nFalló «{failed.step.label}». Su registro: {failed.log}\n"
            f'Para repetirlo: python3 tools/ci/run_step.py {job} "{failed.step.name}"'
        )
    else:
        say(f"\nTodo {job} en verde.")
    say(
        f"El proyecto «{PROJECT}» sigue arriba, para mirarlo: docker compose -p {PROJECT} ps. "
        "Para desarmarlo: python3 tools/ci/run_step.py --desarmar"
    )
    return 1 if failed is not None else 0


def listing():
    text = workflow()
    for job in JOBS:
        say(f"{job}:")
        for step in job_steps(text, job):
            say(f"  {step.label}{'  (prepara)' if step.name in PREPARATION[job] else ''}")
        say("")
    say('Uno solo, con los que preparan delante: python3 tools/ci/run_step.py <job> "<paso>"')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("job", nargs="?", choices=JOBS, help="el job que se ensaya")
    parser.add_argument("steps", nargs="*", metavar="PASO", help="su nombre, o un trozo de él")
    parser.add_argument("--lista", action="store_true", help="los pasos de cada job")
    parser.add_argument(
        "--desarmar", action="store_true", help="baja el proyecto del ensayo y borra su copia"
    )
    args = parser.parse_args(argv)
    try:
        if args.lista:
            listing()
            return 0
        if args.desarmar:
            removed = teardown(images=True)
            counts = ", ".join(
                f"{count} {kind if count != 1 else SINGULAR[kind]}"
                for kind, count in removed.items()
            )
            say(
                f"Desarmado el proyecto «{PROJECT}» ({counts}): no queda nada suyo en Docker, ni "
                f"su copia en {HOME}."
            )
            return 0
        if not args.job:
            parser.error("falta el job: prod-runtime o backup-restore (o --lista, o --desarmar)")
        return rehearse(args.job, args.steps)
    except CannotRun as problem:
        say(f"No se pudo ensayar: {problem}")
        return 2
    except KeyboardInterrupt:
        say(
            f"\nInterrumpido. Lo que alcanzó a levantar sigue en el proyecto «{PROJECT}»: "
            "python3 tools/ci/run_step.py --desarmar lo baja."
        )
        return 2


if __name__ == "__main__":
    sys.exit(main())
