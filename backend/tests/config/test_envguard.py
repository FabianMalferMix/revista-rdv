"""Guard de arranque en producción.

Con DEBUG=0 el sitio no arranca con secretos de plantilla, hosts por defecto, orígenes
sin https, sin el dominio que sirve Caddy, con un correo sin remitente o de ejemplo, ni con
defensas apagadas sin autorización. Las pruebas de la función usan valores ya interpretados;
las del final cargan `config.settings` en un proceso aparte, para comprobar que el guard
recibe lo mismo que usa Django. Con esos mismos ajustes, la sonda del contenedor entra por el
loopback aunque DJANGO_ALLOWED_HOSTS nombre solo el dominio.
"""

import json
import os
import re
import shlex
import subprocess
import sys
import textwrap

import pytest
from django.conf import settings

from config.envguard import (
    WEAKENABLE_DEFENSES,
    check_production_env,
    check_storage_separation,
    is_placeholder,
)
from tests.repo_root import read

CLAVE_BUENA = "k7Qm2vLpZ4wR8nT3bY6cF1jH5dG0sA2eU7oI4aN9qWxYzBv"  # 47… se completa abajo
CLAVE_BUENA = CLAVE_BUENA + "123"  # 50 caracteres, variados
ORIGENES_BUENOS = ["https://revista.midominio.cl"]

# Configuración mínima aceptable, ya interpretada, base de las variantes de cada test.
BUENA = {
    "DJANGO_SECRET_KEY": CLAVE_BUENA,
    "POSTGRES_PASSWORD": "una-contrasena-de-verdad-larga",
    "CELERY_BROKER_URL": "redis://:otra-contrasena-de-verdad@redis:6379/0",
    "CACHE_URL": "redis://:otra-contrasena-de-verdad@cache:6379/0",
    "DJANGO_ALLOWED_HOSTS": ["revista.midominio.cl"],
    "DJANGO_CSRF_TRUSTED_ORIGINS": ORIGENES_BUENOS,
    "SITE_URL": "https://revista.midominio.cl",
    "SITE_ADDRESS": "revista.midominio.cl",
    "AXES_ENABLED": True,
    "RATELIMIT_ENABLE": True,
    "DJANGO_HSTS_SECONDS": 31536000,
    "SENTRY_DSN": "https://public@sentry.example.org/1",
    "DEFAULT_FROM_EMAIL": "Revista <no-reply@revista.midominio.cl>",
    "EMAIL_HOST": "smtp.proveedor-real.cl",
    "EMAIL_HOST_PASSWORD": "una-clave-de-correo-larga",
    "DJANGO_ALLOW_WEAKENED": [],
}


def _check(values_extra=None, secret=CLAVE_BUENA, origins=None):
    values = {**BUENA, **(values_extra or {}), "DJANGO_SECRET_KEY": secret}
    if origins is not None:
        values["DJANGO_CSRF_TRUSTED_ORIGINS"] = origins
    return check_production_env(values)


def test_configuracion_correcta_no_da_problemas():
    """La configuración de la que parten las demás pruebas pasa el guard sin ningún problema: es su
    control positivo. Si el guard la rechazara, ningún despliegue correcto arrancaría, y los
    rechazos de las otras pruebas no probarían nada."""
    assert _check() == []


def test_placeholder_de_la_plantilla_de_produccion_es_rechazado():
    """Un secreto con el marcador de una plantilla sin sustituir («CAMBIA-ESTO…») no pasa."""
    problemas = _check(
        {"POSTGRES_PASSWORD": "CAMBIA-ESTO-por-una-contrasena-fuerte"},
        secret="CAMBIA-ESTO-por-una-clave-larga-y-secreta",
    )
    assert any("DJANGO_SECRET_KEY" in p for p in problemas)
    assert any("POSTGRES_PASSWORD" in p for p in problemas)


def test_secretos_vacios_de_la_plantilla_son_rechazados():
    """La plantilla de producción deja vacíos la clave secreta, la contraseña de la base de datos y
    la de Redis, y el guard nombra las tres: una copia sin rellenar no arranca, en vez de dejar la
    base de datos y Redis sin contraseña, abiertos a quien llegue a ellos por la red."""
    # La plantilla deja los secretos vacíos: el guard los atrapa igual.
    sin_clave = {"CELERY_BROKER_URL": "redis://redis:6379/0", "CACHE_URL": "redis://cache:6379/0"}
    problemas = _check({"POSTGRES_PASSWORD": "", **sin_clave}, secret="")
    assert any("DJANGO_SECRET_KEY" in p for p in problemas)
    assert any("POSTGRES_PASSWORD" in p for p in problemas)
    assert any("REDIS_PASSWORD" in p for p in problemas)


def test_clave_secreta_corta_o_poco_variada_es_rechazada():
    """De la clave secreta depende todo lo que firma Django: una corta, o larga pero de un solo
    carácter, se puede adivinar, y con ella se falsificaría lo firmado. El guard la llama débil en
    los dos casos."""
    assert any("débil" in p for p in _check(secret="corta"))
    assert any("débil" in p for p in _check(secret="a" * 60))  # larga pero un solo carácter


def test_the_development_values_are_refused():
    """La clave, la contraseña de la base de datos y los hosts que desarrollo usa por defecto se
    rechazan en producción: están escritos en el código, a la vista de quien lo lea, y delatan una
    variable que falta en el entorno."""
    assert any("DJANGO_SECRET_KEY" in p for p in _check(secret="dev-insecure-change-me"))
    assert any("POSTGRES_PASSWORD" in p for p in _check({"POSTGRES_PASSWORD": "resenas"}))
    assert any(
        "DJANGO_ALLOWED_HOSTS" in p
        for p in _check({"DJANGO_ALLOWED_HOSTS": ["localhost", "127.0.0.1", "0.0.0.0"]})
    )


def test_comodin_en_allowed_hosts_es_rechazado():
    """El comodín «*» en DJANGO_ALLOWED_HOSTS se rechaza aunque lo acompañe el dominio: apagaría la
    validación de la cabecera Host, y Django aceptaría cualquier Host que escriba el cliente."""
    problemas = _check({"DJANGO_ALLOWED_HOSTS": ["midominio.cl", "*"]})
    assert any("comodín" in p for p in problemas)


def test_origen_csrf_sin_https_es_rechazado():
    """Un origen de confianza para CSRF con http:// se rechaza: daría por legítimo un POST llegado
    en texto plano, que cualquiera en el camino puede leer o alterar."""
    problemas = _check(origins=["http://revista.midominio.cl"])
    assert any("https" in p for p in problemas)


@pytest.mark.parametrize("name", ["CELERY_BROKER_URL", "CACHE_URL"])
def test_broker_and_cache_urls_need_a_password(name):
    """Se miran las URL efectivas: una fijada a mano sin contraseña también se rechaza."""
    for url in (
        "redis://redis:6379/0",
        "redis://user:@ext:6379/0",
        "redis://:cambia-esto@x:6379/0",
    ):
        assert any(p.startswith(name) for p in _check({name: url})), url
    # Control positivo: con contraseña, sea derivada o escrita a mano, pasa.
    assert _check({name: "redis://:una-clave-larga@ext:6379/0"}) == []


def test_example_com_no_se_considera_placeholder():
    """`example.com` es el dominio reservado por la RFC 2606 y es el uso CORRECTO en
    entornos de prueba — el propio CI usa `ci.example.com`: si el guard lo tomara por un
    marcador, dejaría el CI en rojo."""
    assert is_placeholder("https://cambia-esto.example.com")  # control: el marcador sí cuenta
    assert not is_placeholder("ci.example.com")
    assert (
        _check(
            {
                "DJANGO_ALLOWED_HOSTS": ["ci.example.com"],
                "SITE_URL": "https://ci.example.com",
                "SITE_ADDRESS": "ci.example.com",
            },
            origins=["https://ci.example.com"],
        )
        == []
    )


@pytest.mark.parametrize("name", sorted(WEAKENABLE_DEFENSES))
def test_each_weakened_defense_is_refused_unless_named(name):
    """Apagar el bloqueo del panel, el límite de peticiones, HSTS o Sentry se rechaza si la variable
    no está nombrada en DJANGO_ALLOW_WEAKENED, y nombrarla basta: un interruptor que quedó puesto
    tras una prueba no deja producción sin esa defensa en silencio."""
    off = {
        "AXES_ENABLED": False,
        "RATELIMIT_ENABLE": False,
        "DJANGO_HSTS_SECONDS": 0,
        "SENTRY_DSN": "",
    }[name]
    refused = _check({name: off})
    assert any(p.startswith(name) for p in refused), refused
    # Nombrarla en DJANGO_ALLOW_WEAKENED es la autorización explícita.
    assert _check({name: off, "DJANGO_ALLOW_WEAKENED": [name]}) == []


def test_allow_weakened_rejects_names_it_does_not_know():
    """Una errata en la autorización no puede pasar por buena."""
    problems = _check({"RATELIMIT_ENABLE": False, "DJANGO_ALLOW_WEAKENED": ["RATELIMIT"]})
    assert any(p.startswith("DJANGO_ALLOW_WEAKENED") and "RATELIMIT" in p for p in problems)
    # Y la defensa sigue sin autorizar.
    assert any(p.startswith("RATELIMIT_ENABLE") for p in problems)


def test_private_media_inside_public_media_is_refused(tmp_path):
    """La carpeta privada, la de los adjuntos de las propuestas, no puede quedar dentro de
    MEDIA_ROOT, ni en una subcarpeta ni en la misma: Caddy sirve MEDIA_ROOT en /media/ a cualquiera,
    y los adjuntos se descargarían por su ruta. Control: dos carpetas hermanas pasan."""
    media = tmp_path / "mediafiles"
    assert check_storage_separation(media, media / "submissions")
    assert check_storage_separation(media, media)
    # Control positivo: dos carpetas hermanas, como en el compose.
    assert check_storage_separation(media, tmp_path / "private_media") == []


@pytest.mark.parametrize(
    ("site_url", "reason"),
    [
        ("", "SITE_URL (el origen"),
        ("http://revista.midominio.cl", "exige https"),
        ("https://revista.midominio.cl/inicio", "sin ruta"),
        ("https://www.revista.midominio.cl", "sin www"),
        ("https://otra.midominio.cl", "no está en DJANGO_ALLOWED_HOSTS"),
    ],
)
def test_site_url_must_be_the_https_origin_of_an_allowed_host(site_url, reason):
    """SITE_URL es el origen de las URL absolutas, también las de los correos, que llevan un token:
    se rechaza vacía, sin https, con ruta, con www o con un dominio que Django no atiende. Con
    cualquiera de ellas, los enlaces saldrían sin origen, en texto plano o hacia otra dirección."""
    extra = {"SITE_URL": site_url}
    if "www." in site_url:
        extra["DJANGO_ALLOWED_HOSTS"] = ["www.revista.midominio.cl"]
    assert any(reason in p for p in _check(extra)), _check(extra)


def test_site_url_must_be_the_domain_caddy_serves():
    """SITE_URL tiene que nombrar el dominio que sirve Caddy (SITE_ADDRESS): si no, los enlaces de
    los correos y de los feeds llevarían a un dominio donde el sitio no está. Sin SITE_ADDRESS no
    hay con qué comparar, y se rechaza; el mismo dominio, o «:80» en las pruebas locales, pasan."""
    problems = _check({"SITE_ADDRESS": "otra.midominio.cl"})
    assert any("no es el dominio que sirve Caddy" in p for p in problems)
    # Sin el dominio no hay con qué comparar: el arranque se niega, como el compose.
    assert any(p.startswith("SITE_ADDRESS (") for p in _check({"SITE_ADDRESS": ""}))
    # Controles positivos: el mismo dominio, o «:80» en las pruebas locales.
    assert _check({"SITE_ADDRESS": "revista.midominio.cl"}) == []
    assert _check({"SITE_ADDRESS": ":80"}) == []


def test_the_guard_and_the_production_compose_agree_on_requiring_the_domain():
    """El compose de producción no se carga sin SITE_ADDRESS (`${SITE_ADDRESS:?…}`) y el
    arranque de la app tampoco: si una de las dos exigencias se relaja sin la otra, una capa
    rechaza lo que la otra deja pasar."""
    expansions = re.findall(r"\$\{SITE_ADDRESS(:?[?+-]|\})", read("docker-compose.prod.yml"))
    assert expansions, "control: el compose de producción usa SITE_ADDRESS"
    compose_requires_it = ":?" in expansions
    guard_requires_it = any(p.startswith("SITE_ADDRESS (") for p in _check({"SITE_ADDRESS": ""}))
    assert compose_requires_it == guard_requires_it, (compose_requires_it, guard_requires_it)


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("DEFAULT_FROM_EMAIL", ""),
        ("DEFAULT_FROM_EMAIL", "Revista <no-reply@tudominio.cl>"),
        ("EMAIL_HOST", "smtp.tuproveedor.cl"),
        ("EMAIL_HOST_PASSWORD", "secreto"),
    ],
)
def test_the_mail_settings_cannot_keep_the_template_values(name, value):
    """El remitente vacío, o el remitente, el servidor o la contraseña de ejemplo de la plantilla,
    se rechazan: con ellos el sitio arrancaría, y cada correo de confirmación fallaría después en
    el worker mientras el formulario responde que se envió."""
    assert any(p.startswith(name) for p in _check({name: value}))


def test_the_mail_values_of_the_production_template_do_not_start_the_site():
    """Los marcadores del guard copian los ejemplos de .env.prod.example: si la plantilla
    cambia de ejemplo, el guard tiene que seguir rechazándolo."""
    template = settings.BASE_DIR.parent / ".env.prod.example"
    if not template.exists():
        pytest.skip("la plantilla vive en la raíz del repositorio, fuera del contenedor")
    found = re.findall(
        r"^#?\s*(DEFAULT_FROM_EMAIL|EMAIL_HOST|EMAIL_HOST_PASSWORD)=(.*)$",
        template.read_text(encoding="utf-8"),
        re.MULTILINE,
    )
    assert [name for name, _ in found].count("DEFAULT_FROM_EMAIL") == 2  # vacío y ejemplo
    for name, value in found:
        if value.strip() or name == "DEFAULT_FROM_EMAIL":
            assert any(p.startswith(name) for p in _check({name: value.strip()})), value


# ── Los settings reales, en un proceso aparte ─────────────────
# Importar `config.settings` aplica el guard: así se comprueba que recibe los valores que
# usa Django, interpretados por config/env.py. Cada caso tarda alrededor de un segundo.
BACKEND_DIR = settings.BASE_DIR
CI_SECRET = "ci-prod-secret-Kx7mQ9vLpZ4wR8nT3bY6cF1jH5dG0sA2eU7oI4aN9qW"


def _python(env, code):
    """Corre `code` en un proceso aparte, con DJANGO_DEBUG=0 y `env` como único entorno."""
    return subprocess.run(
        [sys.executable, "-c", code],
        cwd=BACKEND_DIR,
        env={"PATH": os.environ["PATH"], "DJANGO_DEBUG": "0", **env},
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )


def _load_settings(env, expression="'ok'"):
    """Importa config.settings con `env` como único entorno e imprime `expression`."""
    return _python(env, f"import config.settings as s; print({expression})")


# Los arranques de Django con DJANGO_DEBUG=0 que escribe .github/workflows/ci.yml, con el
# entorno que les declara. Se copian aquí para que la prueba del guard corra también en el
# contenedor, donde ci.yml no está: así, endurecer el guard no deja el CI en rojo sin que la suite
# lo avise antes. La copia la ata a ci.yml `test_the_copy_is_what_the_ci_declares`. Los que leen
# ci/prod.env (prod-runtime) los prueba `test_the_ci_production_environment_passes_the_guard`.
ENTORNOS_CI = {
    "test / check": {
        "DJANGO_SECRET_KEY": CI_SECRET,
        "POSTGRES_HOST": "localhost",
        "POSTGRES_PORT": "5432",
        "POSTGRES_PASSWORD": "ci-strong-db-password",
        "CELERY_BROKER_URL": "redis://:ci-check-password@localhost:6379/0",
        "CELERY_RESULT_BACKEND": "redis://localhost:6379/1",
        "CACHE_URL": "redis://:ci-check-password@localhost:6379/2",
        "DJANGO_ALLOWED_HOSTS": "ci.example.com",
        "DJANGO_CSRF_TRUSTED_ORIGINS": "https://ci.example.com",
        "SITE_URL": "https://ci.example.com",
        "SITE_ADDRESS": "ci.example.com",
        "DJANGO_ALLOW_WEAKENED": "SENTRY_DSN",
        "DEFAULT_FROM_EMAIL": "no-reply@ci.example.com",
    },
    "build-prod / collectstatic": {
        "DJANGO_SECRET_KEY": CI_SECRET,
        "POSTGRES_PASSWORD": "ci-strong-db-password",
        "REDIS_PASSWORD": "ci-strong-redis-password",
        "DJANGO_ALLOWED_HOSTS": "ci.example.com",
        "DJANGO_CSRF_TRUSTED_ORIGINS": "https://ci.example.com",
        "SITE_URL": "https://ci.example.com",
        "SITE_ADDRESS": "ci.example.com",
        "DJANGO_ALLOW_WEAKENED": "SENTRY_DSN",
        "DEFAULT_FROM_EMAIL": "no-reply@ci.example.com",
    },
    "backup-restore / migrate": {
        "DJANGO_SECRET_KEY": CI_SECRET,
        "POSTGRES_HOST": "bk-db",
        "POSTGRES_DB": "resenas",
        "POSTGRES_USER": "resenas",
        "POSTGRES_PASSWORD": "ci-strong-db-password",
        "REDIS_PASSWORD": "ci-strong-redis-password",
        "DJANGO_ALLOWED_HOSTS": "localhost",
        "DJANGO_CSRF_TRUSTED_ORIGINS": "https://localhost",
        "SITE_URL": "https://localhost",
        "SITE_ADDRESS": "localhost",
        "DJANGO_ALLOW_WEAKENED": "SENTRY_DSN",
        "DEFAULT_FROM_EMAIL": "no-reply@ci.example.com",
    },
}


@pytest.mark.parametrize("nombre", sorted(ENTORNOS_CI))
def test_los_entornos_debug0_del_ci_pasan_el_guard(nombre):
    """Cada arranque con DJANGO_DEBUG=0 del CI carga los ajustes reales con el entorno que declara:
    es el control positivo de los rechazos de abajo, y si el guard se endurece sin tocar esos
    entornos, la suite lo dice en local, sin esperar a que el CI quede en rojo."""
    result = _load_settings(ENTORNOS_CI[nombre])
    assert result.returncode == 0, f"{nombre} quedaría en rojo: {result.stderr[-500:]}"


# Lo que hace la sonda del contenedor: pide /healthz/ por el loopback, sin TLS. Y un host ajeno.
PROBE = textwrap.dedent(
    """
    import django
    django.setup()
    from django.test import Client
    for host in ("127.0.0.1", "localhost", "otro.example"):
        print(host, Client().get("/healthz/", headers={"host": host}).status_code)
    """
)


def test_loopback_always_allowed_for_internal_healthcheck():
    """La sonda del contenedor pega a /healthz/ con Host=127.0.0.1, y el sitio la atiende aunque
    DJANGO_ALLOWED_HOSTS nombre solo el dominio: si no, respondería 400 (DisallowedHost) y el
    contenedor quedaría marcado como enfermo. Control: a un host ajeno le responde el 400."""
    result = _python(
        {**ENTORNOS_CI["test / check"], "DJANGO_SETTINGS_MODULE": "config.settings"}, PROBE
    )
    assert result.returncode == 0, result.stderr[-500:]
    assert result.stdout.splitlines() == ["127.0.0.1 200", "localhost 200", "otro.example 400"]


# Lo justo de YAML para leer ci.yml sin PyYAML, que no es dependencia de la suite: los jobs, el
# `env:` de un job y el de un paso, y el `run:` de un paso, cada uno por su sangría.
_JOBS = re.compile(r"^jobs:\n((?:(?: .*)?\n)+)", re.M)
_JOB = re.compile(r"^  ([\w-]+):\n((?:(?:    .*)?\n)*)", re.M)
_JOB_ENV = re.compile(r"^    env:\n((?:(?:      .*)?\n)*)", re.M)
_STEP_ENV = re.compile(r"^        env:\n((?:(?:          .*)?\n)*)", re.M)
_STEP_RUN = re.compile(r"^        run: (?:\|[-+]?\n((?:(?:          .*)?\n)*)|(.+)\n)", re.M)
_PAIR = re.compile(r"^ +(\w+): (.+)$", re.M)


def _mapping(block):
    """Las variables de un bloque `env:`, sin sus comentarios ni sus comillas."""
    env = {}
    for name, value in _PAIR.findall(block):
        value = re.sub(r"\s+#.*$", "", value).strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        env[name] = value
    return env


def _expand(word, env):
    """`$NOMBRE` o `${NOMBRE}` con el valor que el paso declara: una que no declare falla."""
    return re.sub(r"\$\{?(\w+)\}?", lambda found: env[found.group(1)], word)


def _debug0_launches(workflow):
    """Cada arranque de Django con DJANGO_DEBUG=0 que escribe el workflow, con el entorno que
    recibe, sin DJANGO_DEBUG: en el runner, el del job con el del paso encima; en un `docker run`
    con `-e DJANGO_DEBUG=0`, sus `-e`. Por «job / orden de manage.py» o, si no la hay, por la
    última palabra del `docker run`, la imagen que arranca su servidor."""
    launches = {}

    def add(job, words, env):
        order = words[words.index("manage.py") + 1] if "manage.py" in words else words[-1]
        name = f"{job} / {order}"
        assert name not in launches, f"dos arranques se llamarían igual: {name}"
        assert env.pop("DJANGO_DEBUG") == "0", name
        launches[name] = env

    for job, body in _JOB.findall(_JOBS.search(workflow).group(1)):
        job_env = _mapping(found.group(1)) if (found := _JOB_ENV.search(body)) else {}
        for step in re.split(r"^      - ", body, flags=re.M)[1:]:
            step_env = _mapping(found.group(1)) if (found := _STEP_ENV.search(step)) else {}
            env = {**job_env, **step_env}
            run = _STEP_RUN.search(step)
            script = textwrap.dedent(run.group(1) or run.group(2)) if run else ""
            if "docker run" not in script and env.get("DJANGO_DEBUG") == "0":
                add(job, shlex.split(script), dict(env))
            for line in re.sub(r"\\\n", " ", script).splitlines():
                if line.lstrip().startswith("#"):
                    continue
                if "docker run" in line and "DJANGO_DEBUG=0" in line:
                    words = shlex.split(line)
                    pairs = [words[i + 1] for i, word in enumerate(words) if word == "-e"]
                    add(job, words, dict(_expand(pair, env).split("=", 1) for pair in pairs))
    return launches


def test_the_copy_is_what_the_ci_declares():
    """Si un paso del CI cambia su entorno, o arranca otro con DJANGO_DEBUG=0, la copia tiene que
    cambiar con él: si no, la prueba del guard seguiría pasando con el entorno viejo."""
    assert _debug0_launches(read(".github/workflows/ci.yml")) == ENTORNOS_CI


def test_the_ci_production_environment_passes_the_guard():
    """prod-runtime levanta el compose de producción con ci/prod.env como .env: el compose
    fija DJANGO_DEBUG=0 y el resto sale del archivo."""
    path = BACKEND_DIR.parent / "ci" / "prod.env"
    if not path.exists():
        pytest.skip("ci/prod.env vive en la raíz del repositorio, fuera del contenedor")
    env = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.lstrip().startswith("#"):
            name, _, value = line.partition("=")
            env[name.strip()] = value
    assert "DJANGO_SECRET_KEY" in env  # control positivo: el archivo se leyó
    result = _load_settings(env)
    assert result.returncode == 0, f"prod-runtime quedaría en rojo: {result.stderr[-500:]}"


def test_settings_refuse_a_weakened_defense_unless_authorized():
    """Con los ajustes reales, apagar el límite de peticiones sin autorizarlo detiene el arranque y
    nombra la variable: nadie apaga una defensa sin decirlo. Nombrado en DJANGO_ALLOW_WEAKENED,
    arranca con la defensa apagada y la anota en WEAKENED_DEFENSES, sin escribir nada mientras se
    importan los ajustes: ahí el log todavía no está configurado, y el aviso saldría como texto
    suelto, sin su código. Lo dice al arrancar Django (la prueba que sigue)."""
    env = {**ENTORNOS_CI["build-prod / collectstatic"], "RATELIMIT_ENABLE": "off"}
    refused = _load_settings(env)
    assert refused.returncode != 0
    assert "RATELIMIT_ENABLE (apaga una defensa" in refused.stderr

    allowed = _load_settings(
        {
            **env,
            "DJANGO_ALLOW_WEAKENED": "RATELIMIT_ENABLE,SENTRY_DSN",
            "DJANGO_ALLOWED_HOSTS": "revista.cl, www.revista.cl",
            "SITE_URL": "https://revista.cl",
            "SITE_ADDRESS": "revista.cl",
        },
        "s.RATELIMIT_ENABLE, s.WEAKENED_DEFENSES, s.ALLOWED_HOSTS",
    )
    assert allowed.returncode == 0, allowed.stderr[-500:]
    # La defensa queda apagada, como se pidió, anotada, y los hosts sin los espacios de la lista.
    assert allowed.stdout.startswith(
        "False ['RATELIMIT_ENABLE', 'SENTRY_DSN'] ['revista.cl', 'www.revista.cl'"
    ), allowed.stdout
    assert allowed.stderr == "", (
        "importar config.settings escribió en la salida de errores. Ahí el log todavía no está "
        "configurado: lo que se registre sale como texto suelto, sin su código. El aviso de las "
        "defensas apagadas va en el ready() de config.apps.StartupConfig, no en los ajustes:\n"
        + allowed.stderr[-500:]
    )


DJANGO_STARTS = "import django; django.setup()"


def test_a_weakened_defense_is_told_with_its_code_when_django_starts():
    """Una alerta que busque envguard.weakened tiene que ver a producción arrancando con defensas
    apagadas en cualquier proceso, no solo en gunicorn: al arrancar Django, el aviso sale una vez,
    en JSON, con su código, y nombra lo que se apagó. Control: con todo encendido, no sale."""
    production = {
        **ENTORNOS_CI["build-prod / collectstatic"],
        "DJANGO_SETTINGS_MODULE": "config.settings",
    }
    weakened = _python(
        {
            **production,
            "RATELIMIT_ENABLE": "off",
            "DJANGO_ALLOW_WEAKENED": "RATELIMIT_ENABLE,SENTRY_DSN",
        },
        DJANGO_STARTS,
    )
    assert weakened.returncode == 0, weakened.stderr[-500:]
    notices = [line for line in weakened.stderr.splitlines() if "defensas apagadas" in line]
    assert len(notices) == 1, (
        "el aviso de las defensas apagadas debe salir una vez por proceso, y salió "
        f"{len(notices)}: {notices}. Si una de las líneas es texto suelto, alguien lo volvió a "
        "registrar mientras se importan los ajustes: va en config.apps.StartupConfig.ready()."
    )
    try:
        notice = json.loads(notices[0])
    except ValueError:
        pytest.fail(
            f"el aviso salió como texto, sin su código, y no como la línea JSON de producción: "
            f"{notices[0]!r}. Se registró antes de que Django configurara el log."
        )
    assert notice["event"] == "envguard.weakened", notice
    assert notice["level"] == "WARNING", notice
    assert "RATELIMIT_ENABLE, SENTRY_DSN" in notice["message"], notice

    calm = _python(
        {
            **production,
            "DJANGO_ALLOW_WEAKENED": "",
            "SENTRY_DSN": "https://public@sentry.example.org/1",
        },
        DJANGO_STARTS,
    )
    assert calm.returncode == 0, calm.stderr[-500:]
    assert "defensas apagadas" not in calm.stderr, calm.stderr[-500:]


def test_settings_name_the_variable_of_an_unknown_boolean():
    """Un sí o no que no se entiende («verdadero» en AXES_ENABLED) detiene el arranque, y el error
    cita la variable con lo escrito: una errata en el interruptor de una defensa no se toma en
    silencio por sí ni por no, y quien despliega sabe qué corregir."""
    env = {**ENTORNOS_CI["build-prod / collectstatic"], "AXES_ENABLED": "verdadero"}
    result = _load_settings(env)
    assert result.returncode != 0
    assert "AXES_ENABLED='verdadero'" in result.stderr


def test_settings_refuse_to_start_without_a_sender():
    """El remitente por defecto, el de desarrollo, no cuenta como explícito."""
    env = dict(ENTORNOS_CI["build-prod / collectstatic"])
    del env["DEFAULT_FROM_EMAIL"]
    result = _load_settings(env)
    assert result.returncode != 0
    assert "DEFAULT_FROM_EMAIL (el remitente" in result.stderr


def test_settings_refuse_to_start_without_site_url():
    """Sin SITE_URL, los ajustes reales no cargan y el error la nombra: las URL absolutas, también
    las de los correos, saldrían sin origen. El control positivo son los entornos del CI, que la
    traen y arrancan."""
    env = dict(ENTORNOS_CI["build-prod / collectstatic"])
    del env["SITE_URL"]
    result = _load_settings(env)
    assert result.returncode != 0
    assert "SITE_URL (el origen de las URL absolutas" in result.stderr


def test_settings_refuse_to_start_without_the_domain_caddy_serves():
    """El control positivo son los entornos del CI, que lo traen y arrancan."""
    env = dict(ENTORNOS_CI["build-prod / collectstatic"])
    del env["SITE_ADDRESS"]
    result = _load_settings(env)
    assert result.returncode != 0
    assert "SITE_ADDRESS (el dominio que sirve Caddy" in result.stderr
