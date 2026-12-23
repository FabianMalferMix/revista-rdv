#!/usr/bin/env python3
"""Corre en local, en partes paralelas, lo que corre el CI, y al final dice qué quedó en rojo: qué
protege, las primeras líneas del error, cómo se arregla y la orden que repite esa parte sola.

    python3 tools/ci/checks.py              # lo de los jobs test, security y hygiene, y ESLint
    python3 tools/ci/checks.py --browser    # suma la prueba de humo y la de contraste, con su sitio
    python3 tools/ci/checks.py --full       # suma la imagen de producción y trivy
    python3 tools/ci/checks.py --fast       # en segundos, lo que se puede de los archivos cambiados
    python3 tools/ci/checks.py --only pytest --only ruff
    python3 tools/ci/checks.py --only humo --solo "tirada"   # esas comprobaciones de la de humo
    python3 tools/ci/checks.py --stop       # baja el proyecto de Compose de los chequeos

Lo de Python corre en la imagen de desarrollo (resenas-app:dev), con el árbol montado en solo
lectura: así se ven las pruebas que leen archivos de la raíz, y funciona desde cualquier árbol,
también desde una copia de `git worktree`. La base y Redis son de un proyecto de Compose propio
(tools/ci/checks.compose.yml), sin puertos publicados y con las claves de ejemplo del CI: el
comando nunca toca la base de desarrollo ni lee el .env. El proyecto queda levantado para la
próxima vez, y --stop lo baja.

pip-audit, pre-commit, gitleaks y trivy se instalan en las versiones de tools/ci/versions.env, los
binarios se verifican con su suma, y todo se guarda fuera del repositorio, en
~/.cache/resenas-checks/, con el registro de las últimas corridas.

Sale con 0 si todo está en verde, con 1 si algo falló y con 2 si no pudo comprobar.
"""

import argparse
import concurrent.futures
import fcntl
import hashlib
import io
import os
import platform
import re
import secrets
import shlex
import shutil
import string
import subprocess
import sys
import tarfile
import tempfile
import textwrap
import threading
import time
import traceback
import urllib.request
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CI = ROOT / "tools" / "ci"
IMAGE = "resenas-app:dev"
PROD_IMAGE = "resenas-checks:prod"
PROJECT = "resenas-checks"
NETWORK = f"{PROJECT}_default"
CACHE = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / PROJECT
KEEP_RUNS = 10
# El archivo de la carpeta de registro que la corrida tiene tomado mientras dura: la poda de las
# demás corridas no borra una carpeta cuyo candado sigue tomado.
RUN_LOCK = "en-marcha.lock"
COMPOSE = (
    "docker",
    "compose",
    "-p",
    PROJECT,
    "--env-file",
    str(CI / "checks.env"),
    "-f",
    str(CI / "checks.compose.yml"),
)

# Lo que corre el CI, con sus valores: backend/tests/infra/test_checks.py los compara con
# .github/workflows/ci.yml, para que no se separen.
TEST_ENV = {
    "DJANGO_SECRET_KEY": "ci-secret-key",
    "DJANGO_DEBUG": "1",
    "POSTGRES_PORT": "5432",
    "POSTGRES_PASSWORD": "ci-strong-db-password",
}
# En el CI, pytest corre en la máquina y llega a la base y a Redis por localhost; aquí corre en un
# contenedor de la red del proyecto, y llega a ellos por el nombre de su servicio.
SERVICE_HOSTS = {
    "POSTGRES_HOST": "db",
    "CELERY_BROKER_URL": "redis://redis:6379/0",
    "CELERY_RESULT_BACKEND": "redis://redis:6379/1",
}
PYTEST = ("--cov=apps", "--cov=config", "--cov-report=term-missing", "--cov-fail-under=80")
COVERAGE_FLOORS = (
    ("*/content/sanitize.py", 100),
    ("*/content/feeds.py", 100),
    ("*/site/sitemaps.py", 90),
)
MIGRATIONS = (("migrate",), ("migrate", "content", "0008"), ("migrate",))
DEPLOY_ENV = {
    "DJANGO_DEBUG": "0",
    "DJANGO_SECRET_KEY": "ci-prod-secret-Kx7mQ9vLpZ4wR8nT3bY6cF1jH5dG0sA2eU7oI4aN9qW",
    "POSTGRES_PASSWORD": "ci-strong-db-password",
    "DJANGO_ALLOWED_HOSTS": "ci.example.com",
    "DJANGO_CSRF_TRUSTED_ORIGINS": "https://ci.example.com",
    "SITE_URL": "https://ci.example.com",
    "SITE_ADDRESS": "ci.example.com",
    "DJANGO_ALLOW_WEAKENED": "SENTRY_DSN",
    "DEFAULT_FROM_EMAIL": "no-reply@ci.example.com",
    "CELERY_BROKER_URL": "redis://:ci-check-password@localhost:6379/0",
    "CACHE_URL": "redis://:ci-check-password@localhost:6379/2",
}
DEPLOY = ("check", "--deploy", "--fail-level", "WARNING")
HYGIENE_SKIP = "ruff-check,ruff-format,gitleaks"
ESLINT_CONFIG = "tools/ux/eslint.config.mjs"
ESLINT_TARGETS = (("backend/static/js", "backend/static/admin"), ("tools/ux",))
# --verbose dice en qué archivo y en qué línea está lo que encontró; --redact tapa el valor.
GITLEAKS = ("detect", "--no-banner", "--redact", "--verbose", "-c", ".gitleaks.toml")
TRIVY = (
    ("--severity", "HIGH", "--ignore-unfixed", "--format", "table"),
    ("--severity", "CRITICAL", "--ignore-unfixed", "--exit-code", "1", "--format", "table"),
)
# Los binarios que se bajan, con el nombre de su variable en versions.env.
DOWNLOADS = {
    "gitleaks": (
        "GITLEAKS",
        "https://github.com/gitleaks/gitleaks/releases/download/v{version}/"
        "gitleaks_{version}_linux_x64.tar.gz",
    ),
    "trivy": (
        "TRIVY",
        "https://github.com/aquasecurity/trivy/releases/download/v{version}/"
        "trivy_{version}_Linux-64bit.tar.gz",
    ),
}
# El suscriptor que el job navegador crea para la prueba de humo: llena la lista más ancha del
# panel, que la prueba mide a 951 px.
SUBSCRIBER = """
from django.utils import timezone
from apps.community.models import NewsletterSubscriber
now = timezone.now()
NewsletterSubscriber.objects.create(
    email="lectora@example.invalid",
    status=NewsletterSubscriber.Status.CONFIRMED,
    confirmation_sent_at=now,
    confirmed_at=now,
)
"""
# Los chequeos de Django de --fast, en un solo proceso: Django arranca una vez, y no dos.
FAST_DJANGO = """
import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
from django.core.management import ManagementUtility
ManagementUtility(["manage.py", "check"]).execute()
ManagementUtility(["manage.py", "makemigrations", "--check", "--dry-run"]).execute()
"""
VARIABLE = re.compile(r"^([A-Z][A-Z0-9_]*)=(\S+)$", re.M)


class CannotCheck(Exception):
    """Lo que impide comprobar: Docker apagado, una imagen sin construir, una descarga."""


@dataclass(frozen=True)
class Part:
    name: str
    job: str
    protects: str
    fix: str
    needs: tuple = ()
    image: bool = False
    services: bool = False
    node: bool = False
    # Corre al final, con la máquina quieta, como en su job del CI: Chrome corta lo que carga
    # cuando Docker cambia la red de la máquina (al crear o quitar un contenedor), y con la máquina
    # cargada, las comprobaciones que miden tiempos fallan sin que falle el sitio.
    calm: bool = False
    # Las líneas del registro que dicen qué falló; sin ellas, las últimas.
    excerpt: str = ""


@dataclass
class Result:
    part: Part
    status: str
    seconds: float
    log: Path
    note: str = ""
    # Lo que repite solo lo que falló, si no es la parte entera (--only <parte>).
    repeat: str = ""


PARTS = {
    part.name: part
    for part in (
        Part(
            "ruff",
            "test",
            "el estilo y los errores que se ven sin correr el código: imports sin usar, nombres "
            "sin definir, el formato",
            "`ruff check --fix` y `ruff format` arreglan casi todo: en el contenedor web para "
            "backend/, y desde la raíz para tools/.",
            image=True,
            excerpt=r"^[A-Z]+\d+ |-->|^help:|^Would reformat|would be reformatted",
        ),
        Part(
            "imports",
            "test",
            "las aristas entre apps: que ninguna importe a otra por un camino nuevo",
            "Lo que comparten dos apps va en config/ o en apps/site/. Si la arista hace falta de "
            "verdad, va en ignored_imports de backend/pyproject.toml: eso afloja la guarda, y el "
            "PR dice por qué.",
            image=True,
            excerpt=r"is not allowed to import|->|BROKEN",
        ),
        Part(
            "migraciones",
            "test",
            "que los modelos tengan sus migraciones, y que cada migración se pueda deshacer y "
            "volver a aplicar sobre una base nueva",
            "Si falta una, `python manage.py makemigrations`, en el contenedor web, la crea. Si "
            "falla la vuelta atrás, la migración necesita su operación inversa (reverse_code en "
            "RunPython, reverse_sql en RunSQL).",
            image=True,
            services=True,
            excerpt=r"Migrations for|Error|error|Traceback|^\s+\S+\.py",
        ),
        Part(
            "pytest",
            "test",
            "el comportamiento del sitio, y la cobertura del código, entera y la de los módulos "
            "sensibles",
            "El registro dice qué prueba falló y por qué. Si bajó la cobertura, falta probar el "
            "código nuevo. Si una prueba falla tras un cambio de diseño, no copies el valor nuevo "
            "sin preguntarte qué vigilaba.",
            image=True,
            services=True,
            excerpt=r"^(FAILED|ERROR) |coverage of \S+ not reached|^La cobertura de|"
            r"passed|failed",
        ),
        Part(
            "deploy",
            "test",
            "la configuración de producción: los ajustes de seguridad de Django y la guarda del "
            "entorno, con DEBUG=0",
            "Cada aviso dice qué ajuste falta. Aflojar uno a propósito va en "
            "DJANGO_ALLOW_WEAKENED y afloja una guarda de seguridad: antes, pregúntale al dueño.",
            needs=("migraciones",),
            image=True,
            services=True,
            excerpt=r"\(\w+\.[EW]\d+\)|HINT|System check identified",
        ),
        Part(
            "pip-audit",
            "test",
            "que ninguna dependencia fijada tenga un aviso de seguridad conocido",
            "El mensaje de tools/ci/pip_audit.py, arriba, dice cómo.",
            image=True,
            excerpt=r"pip-audit|pip_audit|Found \d+|^\w[\w.-]* +\d",
        ),
        Part(
            "bandit",
            "security",
            "los patrones de código inseguro, y los `nosec` que no callan nada",
            "El mensaje de tools/ci/bandit.py, arriba, dice cómo.",
            image=True,
            excerpt=r">> Issue|Location:|^- |bandit",
        ),
        Part(
            "gitleaks",
            "security",
            "que ningún secreto (una clave, un token) entre al historial, que es público",
            "Si el secreto aún no está en un commit, sácalo del archivo: va en el .env, que git "
            "ignora. Si ya llegó a un commit, se revoca y se cambia, aunque se borre del árbol. Si "
            "es un valor de prueba, va exacto en la allowlist de .gitleaks.toml: eso afloja una "
            "guarda de seguridad, así que antes pregúntale al dueño.",
            excerpt=r"^== |RuleID|File|Line|Commit|leaks found|gitleaks no",
        ),
        Part(
            "higiene",
            "hygiene",
            "los espacios al final, el salto de línea final, el YAML, los archivos de más de 2 MB, "
            "la sintaxis de los guiones, los identificadores de decisión en el código y que cada "
            "prueba nueva diga en su docstring qué vigila",
            "El diff del registro dice qué cambiar. `pre-commit install` hace que los ganchos lo "
            "arreglen solos en cada commit.",
            node=True,
            excerpt=r"Failed|- hook id|- files were modified|^\+|^-[^-]|Identificadores|"
            r"\(la línea base|sin docstring|^  backend/tests/|docstrings_guarantees",
        ),
        Part(
            "eslint",
            "navegador",
            "los errores de los guiones del sitio (ES2020, sin módulos) y de las herramientas "
            "(Node, CommonJS)",
            "`eslint --fix` arregla una parte. tools/ux/README.md explica las dos configuraciones.",
            node=True,
            excerpt=r"^\s+\d+:\d+|^/|problems?",
        ),
        Part(
            "npm-audit",
            "navegador",
            "que ninguna herramienta de Node de tools/ux tenga un aviso de seguridad alto o crítico",
            "El mensaje de tools/ci/npm_audit.py, arriba, dice cómo.",
            node=True,
            excerpt=r"npm audit|GHSA-|aviso",
        ),
        Part(
            "sitio",
            "navegador",
            "que el sitio arranque y se pueble con los datos de desarrollo, como en el CI",
            "El registro dice qué paso falló. Si el puerto está ocupado, cámbialo en "
            "tools/ci/checks.env.",
            image=True,
            services=True,
            excerpt=r"Error|error|Traceback",
        ),
        Part(
            "humo",
            "navegador",
            "que los guiones del sitio y del panel funcionen en un navegador de verdad, a 951, 390 "
            "y 375 px",
            "El registro dice qué comprobación falló y a qué ancho. Un "
            "«net::ERR_NETWORK_CHANGED» no es del sitio: Chrome corta lo que carga cuando cambia "
            "la red de la máquina, y Docker la cambia al crear o quitar un contenedor. Vuelve a "
            "correr la parte sola, sin arrancar contenedores mientras corre.",
            needs=("sitio",),
            node=True,
            calm=True,
            excerpt=r"^✗|^    \S",
        ),
        Part(
            "contraste",
            "navegador",
            "el contraste de los textos de cada página (WCAG AA), a 951 y a 375 px",
            "El registro dice qué texto, en qué página y con qué contraste. Un "
            "«net::ERR_NETWORK_CHANGED» no es del sitio: Chrome corta lo que carga cuando cambia "
            "la red de la máquina, y Docker la cambia al crear o quitar un contenedor. Vuelve a "
            "correr la parte sola, sin arrancar contenedores mientras corre.",
            needs=("sitio",),
            node=True,
            calm=True,
            excerpt=r"^✗|^    \S",
        ),
        Part(
            "imagen",
            "build-prod",
            "que la imagen de producción se construya y no traiga las herramientas de desarrollo",
            "El registro dice qué paso falló. El código de las herramientas de desarrollo no entra "
            "en la imagen: lo excluye backend/.dockerignore.",
            excerpt=r"FALLO|ERROR|error",
        ),
        Part(
            "trivy",
            "build-prod",
            "que la imagen de producción no traiga vulnerabilidades críticas que ya tengan "
            "corrección",
            "Sube la imagen base del Dockerfile o el paquete afectado. Las altas se listan sin "
            "detener.",
            needs=("imagen",),
            excerpt=r"CRITICAL|Total:",
        ),
    )
}
BASE = ("ruff", "imports", "migraciones", "pytest", "deploy", "pip-audit", "bandit")
BASE += ("gitleaks", "higiene", "eslint", "npm-audit")
BROWSER = ("sitio", "humo", "contraste")
FULL = ("imagen", "trivy")

FAST_PARTS = {
    part.name: part
    for part in (
        Part(
            "ruff",
            "test",
            PARTS["ruff"].protects,
            PARTS["ruff"].fix,
            image=True,
            excerpt=PARTS["ruff"].excerpt,
        ),
        Part(
            "eslint",
            "navegador",
            PARTS["eslint"].protects,
            PARTS["eslint"].fix,
            node=True,
            excerpt=PARTS["eslint"].excerpt,
        ),
        Part(
            "identificadores",
            "hygiene",
            "que la historia de las decisiones y los tickets vaya en el commit y no en el código",
            "El mensaje de tools/ci/decision_refs.py, arriba, dice dónde están.",
            excerpt=r".",
        ),
        Part(
            "docstrings",
            "hygiene",
            "que cada prueba nueva diga en su docstring qué vigila y por qué importa",
            "El mensaje de tools/ci/docstrings.py, arriba, dice qué pruebas son y qué escribir.",
            excerpt=r".",
        ),
        Part(
            "django",
            "test",
            "los chequeos de Django y que los modelos tengan sus migraciones",
            "Cada aviso dice qué arreglar. Si falta una migración, `python manage.py "
            "makemigrations`, en el contenedor web, la crea.",
            image=True,
            services=True,
            excerpt=r"\(\w+\.[EW]\d+\)|Migrations for|HINT|Error",
        ),
    )
}

PRINT = threading.Lock()


def say(text=""):
    with PRINT:
        print(text, flush=True)


def duration(seconds):
    if seconds < 60:
        return f"{seconds:.0f} s"
    return f"{seconds // 60:.0f} min {seconds % 60:.0f} s"


def read_env(path):
    return dict(VARIABLE.findall(path.read_text(encoding="utf-8")))


def git(*args):
    result = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    if result.returncode != 0:
        raise CannotCheck(f"git {' '.join(args)} falló: {result.stderr.strip()}")
    return result.stdout


def fingerprint():
    """Lo que identifica al árbol: cada archivo que git ve, con su fecha y su tamaño."""
    listing = git("ls-files", "-z", "--cached", "--others", "--exclude-standard")
    digest = hashlib.sha256(git("rev-parse", "HEAD").encode())
    for name in sorted(set(listing.split("\0")) - {""}):
        try:
            stat = (ROOT / name).stat()
            digest.update(f"{name}\0{stat.st_mtime_ns}\0{stat.st_size}\0".encode())
        except FileNotFoundError:
            digest.update(f"{name}\0-\0".encode())
    return digest.hexdigest()


def uncommitted_files():
    """Lo que aún no está en un commit: lo cambiado respecto de HEAD y lo que git no rastrea."""
    tracked = git("diff", "--name-only", "--diff-filter=d", "HEAD").split("\n")
    untracked = git("ls-files", "--others", "--exclude-standard").split("\n")
    return sorted(name for name in set(tracked + untracked) if name and (ROOT / name).is_file())


def copy_files(names, destination):
    """Copia esos archivos del árbol, con sus carpetas, en `destination`."""
    for name in names:
        source = ROOT / name
        if name and source.is_file():
            (destination / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination / name)


def changed_files():
    """Lo cambiado respecto de origin/main, también lo que git aún no rastrea."""
    try:
        tracked = git("diff", "--name-only", "--diff-filter=d", "origin/main").split("\n")
    except CannotCheck:
        tracked = git("diff", "--name-only", "--diff-filter=d", "HEAD").split("\n")
    untracked = git("ls-files", "--others", "--exclude-standard").split("\n")
    return sorted(name for name in set(tracked + untracked) if name and (ROOT / name).is_file())


class Context:
    """Lo que comparten las partes: las versiones, el registro, y cómo se corre cada cosa."""

    def __init__(self, logs):
        self.logs = logs
        self.versions = read_env(CI / "versions.env")
        self.checks_env = read_env(CI / "checks.env")
        self.browser_env = {}
        self.downloads = threading.Lock()
        self.solo = ()
        self.repeats = {}
        self.fast = False
        self.lock = None
        self.marking = threading.Lock()

    def host(self, log, command, cwd=ROOT, env=None):
        """Corre una orden en la máquina y escribe su salida en el registro."""
        log.write(f"$ {' '.join(str(arg) for arg in command)}\n")
        log.flush()
        result = subprocess.run(
            [str(arg) for arg in command],
            cwd=cwd,
            env=env,
            stdout=log,
            stderr=subprocess.STDOUT,
            text=True,
        )
        log.write(f"[salió con {result.returncode}]\n")
        return result.returncode

    def image(self, log, command, workdir="/repo", env=None, services=False, mounts=()):
        """Corre una orden en la imagen de desarrollo, con el árbol montado en solo lectura."""
        if self.fast and (owner := browser_running()):
            raise CannotCheck(
                f"otra corrida del comando está en la prueba de humo o en la de contraste ({owner}), "
                "y un contenedor nuevo cambia la red de la máquina: Chrome cortaría lo que carga. "
                "Vuelve a correrlo cuando termine."
            )
        args = ["docker", "run", "--rm", "--user", f"{os.getuid()}:{os.getgid()}"]
        args += ["-e", "HOME=/tmp", "-e", "PYTHONDONTWRITEBYTECODE=1"]
        args += ["-v", f"{ROOT}:/repo:ro", "-w", workdir]
        if services:
            args += ["--network", NETWORK]
        for name, value in (env or {}).items():
            args += ["-e", f"{name}={value}"]
        for host_path, inside in mounts:
            args += ["-v", f"{host_path}:{inside}"]
        code = self.host(log, [*args, IMAGE, *command])
        # 125 a 127 son de Docker o del intérprete de órdenes: la orden ni empezó.
        return 2 if code in (125, 126, 127) else code

    def browser_starts(self):
        """Lo anota en el candado: mientras corre el navegador, --fast no crea contenedores."""
        with self.marking:
            if self.lock and not self.lock.closed:
                self.lock.write(f"; {BROWSER_PHASE}")
                self.lock.flush()
                self.lock = None

    def compose(self, log, *args, env=None):
        environment = {**os.environ, **(env or {})}
        return self.host(log, [*COMPOSE, *args], env=environment)

    def fresh_database(self, log, name):
        """Una base vacía en el proyecto de los chequeos."""
        code = self.compose(
            log,
            "exec",
            "-T",
            "db",
            "psql",
            "-U",
            "resenas",
            "-d",
            "postgres",
            "-v",
            "ON_ERROR_STOP=1",
            "-c",
            f"DROP DATABASE IF EXISTS {name} WITH (FORCE)",
            "-c",
            f"CREATE DATABASE {name}",
        )
        if code != 0:
            raise CannotCheck(f"no se pudo crear la base {name} del proyecto {PROJECT}")

    def download(self, name):
        """El binario `name`, en la versión de versions.env, verificado con su suma."""
        prefix, url = DOWNLOADS[name]
        version = self.versions[f"{prefix}_VERSION"]
        expected = self.versions[f"{prefix}_SHA256"]
        binary = CACHE / f"{name}-{version}" / name
        with self.downloads:
            if binary.exists():
                return binary
            if platform.system() != "Linux" or platform.machine() not in ("x86_64", "AMD64"):
                raise CannotCheck(
                    f"{name}: tools/ci/versions.env fija el binario para Linux x86_64, y esta "
                    f"máquina es {platform.system()} {platform.machine()}."
                )
            address = url.format(version=version)
            try:
                with urllib.request.urlopen(address, timeout=120) as response:
                    data = response.read()
            except OSError as error:
                raise CannotCheck(f"no se pudo bajar {address}: {error}") from error
            actual = hashlib.sha256(data).hexdigest()
            if actual != expected:
                raise CannotCheck(
                    f"la suma de {address} es {actual}, y tools/ci/versions.env dice {expected}: "
                    "no se ejecuta. Si subiste la versión, la suma es la del archivo de "
                    "checksums de esa release."
                )
            binary.parent.mkdir(parents=True, exist_ok=True)
            with tarfile.open(fileobj=io.BytesIO(data)) as archive:
                member = archive.extractfile(name)
                binary.write_bytes(member.read())
            binary.chmod(0o755)
            return binary

    def pre_commit(self):
        version = self.versions["PRE_COMMIT_VERSION"]
        venv = CACHE / f"pre-commit-{version}"
        executable = venv / "bin" / "pre-commit"
        with self.downloads:
            if executable.exists():
                return executable
            for command in (
                [sys.executable, "-m", "venv", str(venv)],
                [venv / "bin" / "pip", "install", "--quiet", "--disable-pip-version-check"]
                + [f"pre-commit=={version}"],
            ):
                result = subprocess.run([str(arg) for arg in command], capture_output=True)
                if result.returncode != 0:
                    shutil.rmtree(venv, ignore_errors=True)
                    raise CannotCheck(
                        f"no se pudo instalar pre-commit {version} en {venv}: "
                        f"{result.stderr.decode(errors='replace').strip()[-300:]}"
                    )
            return executable


def run_ruff(ctx, log, files=None):
    if files is None:
        script = (
            "cd backend && ruff check --no-cache . && ruff format --no-cache --check . && "
            "cd .. && ruff check --no-cache tools && ruff format --no-cache --check tools"
        )
        return ctx.image(log, ["sh", "-c", script])
    if not files:
        log.write("Ningún archivo de Python cambió.\n")
        return 0
    check = ctx.image(log, ["ruff", "check", "--no-cache", "--force-exclude", *files])
    return check or ctx.image(
        log, ["ruff", "format", "--no-cache", "--check", "--force-exclude"] + files
    )


def run_imports(ctx, log):
    return ctx.image(log, ["lint-imports", "--no-cache"], workdir="/repo/backend")


def manage(*commands):
    return " && ".join("python manage.py " + " ".join(command) for command in commands)


def run_migrations(ctx, log):
    ctx.fresh_database(log, "checks_migraciones")
    script = manage(("makemigrations", "--check", "--dry-run"), *MIGRATIONS)
    env = {**TEST_ENV, **SERVICE_HOSTS, "POSTGRES_DB": "checks_migraciones"}
    return ctx.image(log, ["sh", "-c", script], workdir="/repo/backend", env=env, services=True)


def run_pytest(ctx, log):
    floors = " && ".join(
        f'{{ coverage report --include="{path}" --fail-under={floor} || {{ echo "La cobertura de '
        f'{path} quedó bajo su mínimo, {floor} %: falta probar lo nuevo."; false; }}; }}'
        for path, floor in COVERAGE_FLOORS
    )
    script = f"pytest -p no:cacheprovider --create-db -n auto {' '.join(PYTEST)} && {floors}"
    env = {**TEST_ENV, **SERVICE_HOSTS, "POSTGRES_DB": "checks", "COVERAGE_FILE": "/tmp/.coverage"}
    return ctx.image(log, ["sh", "-c", script], workdir="/repo/backend", env=env, services=True)


def run_deploy(ctx, log):
    env = {**TEST_ENV, **SERVICE_HOSTS, **DEPLOY_ENV, "POSTGRES_DB": "checks_migraciones"}
    command = ["python", "manage.py", *DEPLOY]
    return ctx.image(log, command, workdir="/repo/backend", env=env, services=True)


def run_pip_audit(ctx, log):
    version = ctx.versions["PIP_AUDIT_VERSION"]
    base = CACHE / f"pip-audit-{version}"
    base.mkdir(parents=True, exist_ok=True)
    script = (
        'python -c "import pip_audit" 2>/dev/null || pip install --quiet --user '
        "--no-warn-script-location --disable-pip-version-check "
        f'"pip-audit=={version}"; python tools/ci/pip_audit.py'
    )
    env = {"PYTHONUSERBASE": "/cache"}
    return ctx.image(log, ["sh", "-c", script], env=env, mounts=[(base, "/cache")])


def run_bandit(ctx, log):
    return ctx.image(log, ["python", "tools/ci/bandit.py"])


def run_gitleaks(ctx, log):
    gitleaks = ctx.download("gitleaks")
    config = ROOT / ".gitleaks.toml"
    log.write("== El historial, como en el CI:\n")
    code = ctx.host(log, [gitleaks, *GITLEAKS, "--no-color"])
    if code != 0:
        return code
    # Lo que aún no está en un commit, en una copia: lo ignorado (el .env, node_modules) queda
    # fuera. Así el secreto se ve antes de entrar al historial.
    pending = uncommitted_files()
    if pending:
        log.write(f"== Lo que aún no está en un commit ({len(pending)} archivos):\n")
        with tempfile.TemporaryDirectory(prefix="resenas-sin-commit-") as folder:
            copy_files(pending, Path(folder))
            # Desde la copia, para que diga cada archivo con su ruta en el árbol.
            scan = ["detect", "--no-git", "--source", ".", "-c", config, "--no-banner"]
            options = ["--redact", "--verbose", "--no-color"]
            code = ctx.host(log, [gitleaks, *scan, *options], cwd=folder)
        if code != 0:
            return code
    # Como el CI: la allowlist perdona valores exactos, no archivos. Un token inventado, con forma
    # de token de GitHub, en un workflow, tiene que detectarse.
    with tempfile.TemporaryDirectory(prefix="resenas-fuga-") as folder:
        workflows = Path(folder, ".github", "workflows")
        workflows.mkdir(parents=True)
        token = "ghp_" + "".join(
            secrets.choice(string.ascii_letters + string.digits) for _ in range(36)
        )
        (workflows / "fuga.yml").write_text(f"env:\n  TOKEN: {token}\n", encoding="utf-8")
        log.write("== Un token inventado, en un workflow, tiene que detectarse:\n")
        found = ctx.host(
            log,
            [
                gitleaks,
                "detect",
                "--no-git",
                "--source",
                folder,
                "-c",
                config,
                "--no-banner",
                "--redact",
                "--no-color",
            ],
        )
    if found == 0:
        log.write(
            "gitleaks no detectó un token inventado en un workflow: la allowlist de "
            ".gitleaks.toml perdona de más. Perdona valores exactos, nunca archivos.\n"
        )
        return 1
    return 0


def run_hygiene(ctx, log):
    """pre-commit sobre una copia de lo que está en el índice de git: sus ganchos corrigen los
    archivos, y el árbol de quien corre el comando no se toca. Lo que git no rastrea queda fuera,
    como en el CI."""
    pre_commit = ctx.pre_commit()
    work = Path(tempfile.mkdtemp(prefix="resenas-higiene-"))
    try:
        copy_files(git("ls-files", "-z", "--cached").split("\0"), work)
        for command in (["git", "init", "-q"], ["git", "add", "-A"]):
            subprocess.run(command, cwd=work, check=True, capture_output=True)
        env = {
            **os.environ,
            "PRE_COMMIT_HOME": str(CACHE / "pre-commit-home"),
            "SKIP": HYGIENE_SKIP,
        }
        command = [pre_commit, "run", "--all-files", "--show-diff-on-failure", "--color", "never"]
        return ctx.host(log, command, cwd=work, env=env)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def eslint_binary():
    binary = ROOT / "tools" / "ux" / "node_modules" / ".bin" / "eslint"
    if not binary.exists():
        raise CannotCheck(
            "falta tools/ux/node_modules: corre `npm ci --prefix tools/ux`. En una copia de git "
            "worktree, también sirve un enlace al del árbol principal."
        )
    return binary


def run_eslint(ctx, log, files=None):
    eslint = eslint_binary()
    if files is None:
        codes = [
            ctx.host(log, [eslint, "-c", ESLINT_CONFIG, *targets]) for targets in ESLINT_TARGETS
        ]
        return max(codes)
    if not files:
        log.write("Ningún guion cambió.\n")
        return 0
    return ctx.host(log, [eslint, "-c", ESLINT_CONFIG, "--no-warn-ignored", *files])


def run_site(ctx, log):
    """El sitio del job navegador, en el proyecto de los chequeos: base nueva, los datos de
    desarrollo, una cuenta del panel con clave al azar y un suscriptor."""
    # Sin el release de la vez anterior, el de ahora vuelve a migrar la base nueva antes de que
    # arranque web.
    steps = [
        ("rm", "-f", "-s", "web", "release"),
        (
            "exec", "-T", "db", "psql", "-U", "resenas", "-d", "postgres", "-v", "ON_ERROR_STOP=1",
            "-c", "DROP DATABASE IF EXISTS resenas WITH (FORCE)", "-c", "CREATE DATABASE resenas",
        ),
        ("up", "-d", "--wait", "web"),
        ("exec", "-T", "web", "python", "manage.py", "datos_de_desarrollo", "cargar"),
    ]  # fmt: skip
    for step in steps:
        if code := ctx.compose(log, *step):
            return code
    account = {
        "DJANGO_SUPERUSER_USERNAME": "humo",
        "DJANGO_SUPERUSER_PASSWORD": secrets.token_hex(24),
        "DJANGO_SUPERUSER_EMAIL": "humo@example.invalid",
    }
    variables = [arg for name in account for arg in ("-e", name)]
    create = (
        "exec",
        "-T",
        *variables,
        "web",
        "python",
        "manage.py",
        "createsuperuser",
        "--noinput",
    )
    if code := ctx.compose(log, *create, env=account):
        return code
    if code := ctx.compose(
        log, "exec", "-T", "web", "python", "manage.py", "shell", "-c", SUBSCRIBER
    ):
        return code
    address = f"http://127.0.0.1:{ctx.checks_env['CHECKS_WEB_PORT']}"
    for _ in range(60):
        try:
            with urllib.request.urlopen(f"{address}/healthz/", timeout=5):
                break
        except OSError:
            time.sleep(1)
    else:
        log.write(f"El sitio no contestó en {address}/healthz/ en un minuto.\n")
        return 1
    ctx.browser_env = {**account, "BASE": address}
    return 0


def run_browser_tool(ctx, log, script):
    env = {**os.environ, **ctx.browser_env}
    return ctx.host(log, ["node", script, "--base", ctx.browser_env["BASE"]], env=env)


# La prueba de humo corre en tres procesos a la vez, cada uno con una parte de sus pasadas
# (`--parte k/3`): juntas, todas, en la mitad de tiempo. En el CI corre entera en uno.
SMOKE_SPLIT = 3
# Cómo dice la prueba de humo que falló una comprobación: «✗ <ancho> px · <nombre>».
FAILED_CHECK = re.compile(r"^✗ \d+ px · (.+)$", re.M)


def run_smoke(ctx, log):
    """La prueba de humo, repartida en SMOKE_SPLIT procesos; con --solo, en uno. Si algo falla,
    deja en ctx.repeats la orden que repite solo eso."""
    again = "--only humo"
    env = {**os.environ, **ctx.browser_env, "UX_REPEAT": f"python3 tools/ci/checks.py {again}"}
    command = ["node", "tools/ux/browser-smoke.js", "--base", ctx.browser_env["BASE"]]
    command += [arg for text in ctx.solo for arg in ("--solo", text)]
    split = 1 if ctx.solo else SMOKE_SPLIT
    commands = [command + ["--parte", f"{k}/{split}"] for k in range(1, split + 1)]
    if split == 1:
        commands = [command]
    with tempfile.TemporaryDirectory() as folder:
        outputs = [Path(folder) / f"{k}.log" for k in range(len(commands))]
        processes = []
        for args, output in zip(commands, outputs, strict=True):
            with output.open("w", encoding="utf-8") as out:
                processes.append(
                    subprocess.Popen(
                        args, cwd=ROOT, env=env, stdout=out, stderr=subprocess.STDOUT, text=True
                    )
                )
        codes = [process.wait() for process in processes]
        texts = [output.read_text(encoding="utf-8", errors="replace") for output in outputs]
    for args, text, code in zip(commands, texts, codes, strict=True):
        log.write(f"$ {shlex.join(args)}\n{text}[salió con {code}]\n")
    failed = dict.fromkeys(name for text in texts for name in FAILED_CHECK.findall(text))
    if failed:
        ctx.repeats["humo"] = " ".join([again, *(f"--solo {shlex.quote(n)}" for n in failed)])
    if 1 in codes:
        return 1
    return next((code for code in codes if code != 0), 0)


def run_image_part(ctx, log):
    code = ctx.host(log, ["docker", "build", "--target", "prod", "-t", PROD_IMAGE, "./backend"])
    if code != 0:
        return code
    commands = ROOT / "backend" / "apps" / "devtools" / "management" / "commands"
    development = sorted(path.stem for path in commands.glob("[!_]*.py"))
    if not development:
        log.write(f"FALLO: no se encontraron los comandos de desarrollo en {commands}.\n")
        return 1
    for request in ([], ["-e", "DJANGO_DEBUG=1", "-e", "DJANGO_DEV_TOOLS=1"]):
        listing = subprocess.run(
            ["docker", "run", "--rm", "--env-file", "ci/prod.env", *request]
            + ["--entrypoint", "python", PROD_IMAGE, "manage.py", "help", "--commands"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        log.write(listing.stdout + listing.stderr)
        offered = set(listing.stdout.split())
        mode = " ".join(request) or "DEBUG=0"
        if "setup_groups" not in offered:
            log.write(f"FALLO: manage.py help no listó los comandos ({mode}).\n")
            return 1
        if leaked := [command for command in development if command in offered]:
            log.write(f"FALLO: la imagen de producción ofrece {', '.join(leaked)} ({mode}).\n")
            return 1
    check = [
        "docker",
        "run",
        "--rm",
        "--entrypoint",
        "sh",
        PROD_IMAGE,
        "-c",
        "! test -e apps/devtools",
    ]
    if ctx.host(log, check) != 0:
        log.write("FALLO: apps/devtools está en la imagen de producción.\n")
        return 1
    return 0


def run_trivy(ctx, log):
    trivy = ctx.download("trivy")
    env = {**os.environ, "TRIVY_CACHE_DIR": str(CACHE / "trivy-cache")}
    codes = [ctx.host(log, [trivy, "image", *args, PROD_IMAGE], env=env) for args in TRIVY]
    return max(codes)


RUNNERS = {
    "ruff": run_ruff,
    "imports": run_imports,
    "migraciones": run_migrations,
    "pytest": run_pytest,
    "deploy": run_deploy,
    "pip-audit": run_pip_audit,
    "bandit": run_bandit,
    "gitleaks": run_gitleaks,
    "higiene": run_hygiene,
    "eslint": run_eslint,
    "npm-audit": lambda ctx, log: ctx.host(log, [sys.executable, CI / "npm_audit.py"]),
    "sitio": run_site,
    "humo": run_smoke,
    "contraste": lambda ctx, log: run_browser_tool(ctx, log, "tools/ux/contraste.js"),
    "imagen": run_image_part,
    "trivy": run_trivy,
}


def fast_runners(files):
    python = [name for name in files if name.endswith(".py")]
    scripts = [name for name in files if name.endswith((".js", ".mjs", ".cjs"))]
    # La base de mantenimiento siempre existe, y sin tablas de Django la comprobación de
    # makemigrations no encuentra nada que contradiga.
    env = {**TEST_ENV, **SERVICE_HOSTS, "POSTGRES_DB": "postgres"}
    return {
        "ruff": lambda ctx, log: run_ruff(ctx, log, python),
        "eslint": lambda ctx, log: run_eslint(ctx, log, scripts),
        "identificadores": lambda ctx, log: ctx.host(
            log, [sys.executable, CI / "decision_refs.py"]
        ),
        "docstrings": lambda ctx, log: ctx.host(log, [sys.executable, CI / "docstrings.py"]),
        "django": lambda ctx, log: ctx.image(
            log, ["python", "-c", FAST_DJANGO], workdir="/repo/backend", env=env, services=True
        ),
    }


def image_is_current(ctx):
    """La imagen de desarrollo tiene las versiones del lockfile, y git. Lo comprobado se recuerda
    por la imagen y el lockfile, para no repetirlo."""
    inspect = subprocess.run(
        ["docker", "image", "inspect", "-f", "{{.Id}}", IMAGE], capture_output=True, text=True
    )
    if inspect.returncode != 0:
        raise CannotCheck(
            f"falta la imagen de desarrollo {IMAGE}: constrúyela con `docker compose build web`."
        )
    lockfile = (ROOT / "backend" / "requirements-dev.txt").read_text(encoding="utf-8")
    # El sello nombra lo comprobado (la imagen, el lockfile y git): uno escrito cuando se pedía
    # otra cosa no coincide, y la imagen se vuelve a mirar.
    stamp = f"{inspect.stdout.strip()} {hashlib.sha256(lockfile.encode()).hexdigest()} git"
    memory = CACHE / "imagen-al-dia.txt"
    if memory.exists() and memory.read_text(encoding="utf-8") == stamp:
        return
    listing = subprocess.run(
        [
            "docker",
            "run",
            "--rm",
            IMAGE,
            "sh",
            "-c",
            "python -m pip list --format=freeze; git --version",
        ],
        capture_output=True,
        text=True,
    )
    installed = {
        re.sub(r"[-_.]+", "-", name).lower(): version
        for name, version in re.findall(r"^([\w.-]+)==(\S+)$", listing.stdout, re.M)
    }
    pinned = re.findall(r"^([A-Za-z0-9][\w.-]*)==([^\s;\\]+)", lockfile, re.M)
    stale = [
        f"{name} {installed.get(re.sub(r'[-_.]+', '-', name).lower(), 'sin instalar')} "
        f"(el lockfile fija {version})"
        for name, version in pinned
        if installed.get(re.sub(r"[-_.]+", "-", name).lower()) != version
    ]
    if stale:
        raise CannotCheck(
            f"la imagen de desarrollo {IMAGE} no tiene las versiones de "
            f"backend/requirements-dev.txt: {', '.join(stale[:5])}"
            f"{' y otras' if len(stale) > 5 else ''}. Reconstrúyela con `docker compose build "
            "web`."
        )
    if not re.search(r"^git version ", listing.stdout, re.M):
        raise CannotCheck(
            f"la imagen de desarrollo {IMAGE} no trae git: sin él se saltan las pruebas que arman "
            "un repositorio temporal (los hooks de Claude Code y la guarda de identificadores), y "
            "checks.py daría por bueno lo que el CI rechaza en ellas. Reconstrúyela con `docker "
            "compose build web`."
        )
    memory.write_text(stamp, encoding="utf-8")


def services_healthy():
    """La base y Redis del proyecto ya están arriba y sanos."""
    names = [f"{PROJECT}-{service}-1" for service in ("db", "redis")]
    health = subprocess.run(
        ["docker", "inspect", "-f", "{{.State.Health.Status}}", *names],
        capture_output=True,
        text=True,
    )
    return health.returncode == 0 and health.stdout.split() == ["healthy", "healthy"]


def preflight(ctx, parts, fast=False):
    """Lo que hace falta antes de empezar: si falta algo, no se comprueba nada, y se dice qué.

    Con --fast, mientras otra corrida usa el navegador, no crea contenedores: las partes que los
    necesitan quedan sin comprobar, y lo dicen."""
    info = subprocess.run(["docker", "info", "--format", "{{.ServerVersion}}"], capture_output=True)
    if info.returncode != 0:
        detail = info.stderr.decode(errors="replace").strip().splitlines()[-1:]
        raise CannotCheck(
            f"Docker no contesta ({' '.join(detail)}). Levántalo (`sudo systemctl start docker`, "
            "o abre Docker Desktop) y vuelve a correr el comando."
        )
    busy = fast and browser_running()
    if any(part.image for part in parts) and not busy:
        image_is_current(ctx)
    if any(part.node for part in parts) and not shutil.which("node"):
        raise CannotCheck(
            "node no está en el PATH: lo necesitan ESLint, pre-commit y el navegador."
        )
    # Sin --fast, `up` también rehace la base si cambió su compose; con --fast, si ya está sana,
    # se ahorra ese tiempo.
    if any(part.services for part in parts) and not (busy or (fast and services_healthy())):
        with open(ctx.logs / "servicios.log", "w", encoding="utf-8") as log:
            code = ctx.compose(log, "up", "-d", "--wait", "db", "redis")
        if code != 0:
            raise CannotCheck(
                f"no arrancaron la base y Redis del proyecto {PROJECT} (el registro, en "
                f"{ctx.logs / 'servicios.log'})."
            )


# Los códigos de color de la terminal, que algunas herramientas escriben también en un archivo.
COLOR = re.compile(r"\x1b\[[0-9;]*m")


def excerpt(part, log):
    text = COLOR.sub("", log.read_text(encoding="utf-8", errors="replace"))
    lines = [line for line in text.splitlines() if line.strip() and not line.startswith("$ ")]
    if part.excerpt:
        pattern = re.compile(part.excerpt)
        chosen = [line for line in lines if pattern.search(line)]
        if chosen:
            return chosen[:12]
    return lines[-12:]


def execute(ctx, part, runner):
    log_path = ctx.logs / f"{part.name}.log"
    started = time.monotonic()
    note = ""
    with log_path.open("w", encoding="utf-8") as log:
        try:
            code = runner(ctx, log)
        except CannotCheck as problem:
            log.write(f"\n{problem}\n")
            code, note = 2, str(problem)
        except Exception:  # Lo inesperado se registra entero, y la parte queda sin comprobar.
            log.write(traceback.format_exc())
            code, note = 2, "falló el propio comando: la traza está en el registro"
    status = {0: "verde", 2: "sin comprobar"}.get(code, "rojo")
    repeat = ctx.repeats.get(part.name, "")
    return Result(part, status, time.monotonic() - started, log_path, note, repeat)


def run_parts(ctx, parts, runners):
    results = {}
    finished = {part.name: threading.Event() for part in parts}

    def work(part):
        try:
            for need in part.needs:
                finished[need].wait()
                if results[need].status != "verde":
                    log = ctx.logs / f"{part.name}.log"
                    log.write_text(f"No corrió: {need} no quedó en verde.\n", encoding="utf-8")
                    note = f"no corrió, porque {need} no quedó en verde"
                    results[part.name] = Result(part, "sin comprobar", 0, log, note)
                    break
            else:
                if part.calm:
                    for other in parts:
                        if not other.calm:
                            finished[other.name].wait()
                    ctx.browser_starts()
                results[part.name] = execute(ctx, part, runners[part.name])
            result = results[part.name]
            say(f"  {result.status:<14} {part.name:<16} {duration(result.seconds)}")
        finally:
            finished[part.name].set()

    with concurrent.futures.ThreadPoolExecutor(max_workers=len(parts)) as pool:
        list(pool.map(work, parts))
    return [results[part.name] for part in parts]


def wrapped(line, indent="    "):
    """Una línea del registro, en renglones de 100 columnas como mucho: cortarla perdería el final,
    que en los mensajes de las guardas dice cómo se arregla."""
    if len(indent + line) <= 100:
        return indent + line
    lead = indent + line[: len(line) - len(line.lstrip())]
    # Sin partir palabras: una dirección o una ruta partida ya no se puede copiar.
    pieces = textwrap.wrap(
        line.strip(),
        100,
        initial_indent=lead,
        subsequent_indent=lead + "  ",
        max_lines=12,
        break_long_words=False,
        break_on_hyphens=False,
    )
    return "\n".join(pieces)


def summarize(results, logs, elapsed, changed, fast=False, only=False):
    """El resumen final, y el código con que sale el comando."""
    say(f"\nResumen, en {duration(elapsed)}. El registro de cada parte está en {logs}/.")
    for status in ("verde", "rojo", "sin comprobar"):
        names = [result.part.name for result in results if result.status == status]
        if names:
            say(f"  {status}: {', '.join(names)}")
    for result in results:
        if result.status == "verde":
            continue
        part = result.part
        say(f"\n{part.name}, {result.status} (job {part.job} del CI). Protege {part.protects}.")
        if result.note:
            say(f"  {result.note}")
        if result.status == "rojo":
            say(f"  Lo que falló, de {result.log}:")
            for line in excerpt(part, result.log):
                say(wrapped(line))
            say(f"  Cómo se arregla: {part.fix}")
        elif not result.note:
            # La herramienta salió con 2, «no pude comprobar»: el porqué lo dijo ella.
            say(f"  Por qué, de {result.log}:")
            for line in excerpt(part, result.log):
                say(wrapped(line))
        flag = " --fast" if fast else ""
        if result.repeat:
            say(f"  Para repetir solo lo que falló: python3 tools/ci/checks.py {result.repeat}")
        else:
            say(f"  Para repetirla sola: python3 tools/ci/checks.py{flag} --only {part.name}")
    # Con --only se eligió qué correr, y con --fast se corre lo que se puede: lo que falta lo
    # dice la corrida entera.
    if not (fast or only):
        names = {result.part.name for result in results}
        missing = []
        if not set(BROWSER) & names:
            missing.append("la prueba de humo y la de contraste (job navegador): --browser")
        if not set(FULL) & names:
            missing.append("la imagen de producción y trivy (job build-prod): --full")
        say("")
        if missing:
            say(f"No corrieron: {'; '.join(missing)}.")
        say(
            "Fuera de este comando: el arranque de producción tras Caddy (job prod-runtime) y el "
            "respaldo (job backup-restore) se ensayan en local con python3 tools/ci/run_step.py "
            "prod-runtime y python3 tools/ci/run_step.py backup-restore, en su propio proyecto de "
            "Docker; el arranque de gunicorn y los estáticos de producción (job build-prod) solo "
            "los corre el CI."
        )
    reds = any(result.status == "rojo" for result in results)
    unchecked = any(result.status == "sin comprobar" for result in results)
    if changed:
        say(
            "\nEl árbol cambió mientras corría: el resultado puede ser de una mezcla de versiones "
            "y no vale. Vuelve a correr el comando."
        )
        return 1 if reds else 2
    if reds:
        return 1
    if unchecked:
        return 2
    say("\nTodo en verde.")
    return 0


# Lo que añade al candado una corrida cuando empiezan la prueba de humo y la de contraste.
BROWSER_PHASE = "corre el navegador"


def run_in_progress():
    """Lo que dice el candado de la corrida en marcha, o "" si no hay ninguna."""
    try:
        handle = (CACHE / "corriendo.lock").open("r", encoding="utf-8")
    except FileNotFoundError:
        return ""
    with handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except BlockingIOError:
            return handle.read().strip() or "otro proceso"
        fcntl.flock(handle, fcntl.LOCK_UN)
    return ""


def browser_running():
    """Si otra corrida está en la prueba de humo o en la de contraste, lo que dice su candado."""
    owner = run_in_progress()
    return owner if BROWSER_PHASE in owner else ""


def hold_lock():
    """Una corrida a la vez de las partes que usan la base o la imagen de producción: dos se
    borrarían la base una a la otra. El candado se suelta solo al terminar el proceso, también si
    muere."""
    CACHE.mkdir(parents=True, exist_ok=True)
    handle = (CACHE / "corriendo.lock").open("a+", encoding="utf-8")
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        handle.seek(0)
        owner = handle.read().strip() or "otro proceso"
        handle.close()
        raise CannotCheck(
            f"ya hay una corrida del comando en marcha ({owner}), y dos a la vez se borrarían la "
            "base una a la otra. Espera a que termine, o detenla, y vuelve a correrlo."
        ) from None
    handle.seek(0)
    handle.truncate()
    handle.write(f"proceso {os.getpid()}, en {ROOT}")
    handle.flush()
    return handle


def stop():
    """Baja el proyecto de los chequeos, con sus volúmenes. Solo el suyo: el nombre va fijo."""
    try:
        lock = hold_lock()
    except CannotCheck as problem:
        say(f"No se bajó el proyecto {PROJECT}: {problem}")
        return 2
    with lock, open(os.devnull, "w", encoding="utf-8") as log:
        code = subprocess.run([*COMPOSE, "down", "-v", "--remove-orphans"], stdout=log).returncode
    say(f"Proyecto {PROJECT} {'abajo' if code == 0 else 'sin bajar: mira docker compose ls'}.")
    return 0 if code == 0 else 2


def select(args):
    if args.fast:
        names = args.only or list(FAST_PARTS)
        unknown = sorted(set(names) - set(FAST_PARTS))
        catalog = FAST_PARTS
    else:
        names = args.only or [
            *BASE,
            *(BROWSER if args.browser else ()),
            *(FULL if args.full else ()),
        ]
        unknown = sorted(set(names) - set(PARTS))
        catalog = PARTS
    if unknown:
        raise CannotCheck(
            f"no hay partes llamadas {', '.join(unknown)}. Las de esta forma de correr son "
            f"{', '.join(catalog)}."
        )
    chosen = []
    for name in names:
        for need in catalog[name].needs:
            if need not in chosen:
                chosen.append(need)
        if name not in chosen:
            chosen.append(name)
    if args.solo and "humo" not in chosen:
        raise CannotCheck(
            "--solo elige comprobaciones de la prueba de humo, y esta corrida no la corre: súmala "
            "con --browser o con --only humo."
        )
    return [catalog[name] for name in chosen]


def prepare_logs():
    """La carpeta del registro de esta corrida, con su candado tomado, y la poda de las viejas:
    quedan las KEEP_RUNS últimas y las de las corridas que siguen en marcha. Devuelve la carpeta y
    el candado, que el sistema suelta al terminar el proceso, también si muere."""
    runs = CACHE / "registros"
    logs = runs / datetime.now().strftime("%Y-%m-%d-%H%M%S")
    logs.mkdir(parents=True, exist_ok=True)
    # Compartido: dos corridas que empiezan en el mismo segundo comparten carpeta.
    running = (logs / RUN_LOCK).open("a", encoding="utf-8")
    fcntl.flock(running, fcntl.LOCK_SH)
    for old in sorted(path for path in runs.iterdir() if path.is_dir())[:-KEEP_RUNS]:
        if not in_progress(old):
            shutil.rmtree(old, ignore_errors=True)
    return logs, running


def in_progress(folder):
    """Si la corrida de la carpeta `folder` sigue en marcha: tiene tomado su candado. Una carpeta
    sin candado es de una corrida anterior a él, que ya terminó."""
    try:
        with (folder / RUN_LOCK).open("rb") as handle:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except FileNotFoundError:
        return False
    except BlockingIOError:
        return True
    return False


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument(
        "--browser", action="store_true", help="suma la prueba de humo y la de contraste"
    )
    parser.add_argument("--full", action="store_true", help="suma la imagen de producción y trivy")
    parser.add_argument(
        "--fast", action="store_true", help="lo de los archivos cambiados, en segundos"
    )
    parser.add_argument(
        "--only", action="append", metavar="PARTE", help="solo esa parte (se repite)"
    )
    parser.add_argument(
        "--solo",
        action="append",
        metavar="TEXTO",
        help="de la prueba de humo, solo las comprobaciones con ese texto en el nombre (se repite)",
    )
    parser.add_argument("--stop", action="store_true", help="baja el proyecto de los chequeos")
    args = parser.parse_args(argv)
    if args.stop:
        return stop()

    started = time.monotonic()
    lock = running = None
    try:
        parts = select(args)
        # Lo que no crea ni borra bases ni rehace la imagen de producción corre también mientras
        # corre lo demás: --fast, y las partes sueltas como ruff o gitleaks.
        shared = any(part.services or part.name in FULL for part in parts)
        lock = hold_lock() if shared and not args.fast else None
        logs, running = prepare_logs()
        ctx = Context(logs)
        ctx.solo = tuple(args.solo or ())
        ctx.fast, ctx.lock = args.fast, lock
        runners = fast_runners(changed_files()) if args.fast else RUNNERS
        say(f"Corren: {', '.join(part.name for part in parts)}.")
        preflight(ctx, parts, fast=args.fast)
        before = fingerprint()
        results = run_parts(ctx, parts, runners)
        changed = fingerprint() != before
        elapsed = time.monotonic() - started
        return summarize(results, logs, elapsed, changed, fast=args.fast, only=bool(args.only))
    except CannotCheck as problem:
        say(f"No se comprobó nada: {problem}")
        return 2
    finally:
        # El resumen lee los registros: la carpeta sigue protegida hasta después de él.
        for handle in (lock, running):
            if handle:
                handle.close()


if __name__ == "__main__":
    sys.exit(main())
