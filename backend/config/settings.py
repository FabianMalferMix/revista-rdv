"""Configuración de Django para el proyecto Reseñas."""

import logging
from importlib.util import find_spec
from pathlib import Path

from celery.schedules import crontab
from django.core.exceptions import ImproperlyConfigured

from config import envguard
from config.env import env_bool, env_choice, env_float, env_int, env_list, env_str

BASE_DIR = Path(__file__).resolve().parent.parent

# ── Seguridad ─────────────────────────────────────────────
# Fail-safe: DEBUG apagado por defecto; en producción exige credenciales propias (el guard
# de producción, al final de este archivo).
DEBUG = env_bool("DJANGO_DEBUG", False)
# docker-compose.prod.yml declara la producción (DJANGO_ENVIRONMENT=production): ahí las
# herramientas de desarrollo no corren, aunque alguien encienda DEBUG.
ENVIRONMENT = env_choice("DJANGO_ENVIRONMENT", ("development", "production"), "development")

SECRET_KEY = env_str("DJANGO_SECRET_KEY", envguard.INSECURE_SECRET)
# Rotación de clave con solapamiento (las sesiones firmadas con claves previas siguen válidas).
SECRET_KEY_FALLBACKS = env_list("DJANGO_SECRET_KEY_FALLBACKS")
_ALLOWED_HOSTS_FROM_ENV = env_list("DJANGO_ALLOWED_HOSTS", envguard.DEFAULT_HOSTS)
# El healthcheck del contenedor pega a http://127.0.0.1:8000/healthz/ con Host=127.0.0.1;
# el loopback siempre se permite (web no se publica al host y va tras Caddy, que envía el
# Host real), para que la sonda no dé DisallowedHost→400 sin depender de DJANGO_ALLOWED_HOSTS.
ALLOWED_HOSTS = _ALLOWED_HOSTS_FROM_ENV + [
    h for h in ("127.0.0.1", "localhost") if h not in _ALLOWED_HOSTS_FROM_ENV
]
CSRF_TRUSTED_ORIGINS = env_list("DJANGO_CSRF_TRUSTED_ORIGINS")
# El origen de las URL absolutas (canonical, Open Graph, JSON-LD, sitemap, robots y feeds):
# sale de aquí y no del Host de cada petición (config/origin.py). Con DEBUG=0 es
# obligatorio, en https y sin www; en desarrollo, el servidor local.
SITE_URL = env_str("SITE_URL", "http://localhost:8000" if DEBUG else "").rstrip("/")
# El nombre fijo del sitio: el de la página del error 500, que se pinta sin la base, el de la
# cabecera del panel y el nombre por defecto del perfil del sitio. Las páginas firman con el del
# perfil, que se cambia en el panel, y con este si el perfil lo deja en blanco.
SITE_NAME = "Repitentes del Verso"

# ── Aplicaciones ──────────────────────────────────────────
INSTALLED_APPS = [
    # El panel de Django, con su sitio propio (config/panel.py).
    "config.apps.PanelAdminConfig",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.sitemaps",
    "django.contrib.postgres",
    # Apps del proyecto. El orden no expresa dependencias: las apps se importan entre sí.
    "apps.media",
    "apps.people",
    "apps.reviews",
    "apps.content",
    "apps.showcase",
    "apps.agenda",
    "apps.community",
    "apps.submissions",
    "apps.site",
    # Anti-fuerza-bruta en el login del admin.
    "axes",
]
# Las herramientas de desarrollo (apps/devtools): los comandos que siembran contenido ficticio,
# copian la base o rehacen la lámina de la portada, y la marca de una base de desarrollo. Se
# instalan con DEBUG o con DJANGO_DEV_TOOLS=1, y solo donde está su código: la imagen de
# producción no lo trae (backend/.dockerignore), así que ahí no se instalan aunque se pidan.
_DEV_TOOLS_REQUESTED = env_bool("DJANGO_DEV_TOOLS", False)
if (DEBUG or _DEV_TOOLS_REQUESTED) and find_spec("apps.devtools") is not None:
    INSTALLED_APPS.append("apps.devtools")

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    # 304 cuando el cuerpo no cambió: la ETag es su hash, así que una página HTML, con su nonce,
    # no lo da nunca; el sitemap y los feeds, sí. Tras WhiteNoise, que responde por su cuenta.
    "django.middleware.http.ConditionalGetMiddleware",
    # CSP restrictiva con nonce por petición (tras WhiteNoise: no aplica a estáticos).
    "config.csp.ContentSecurityPolicyMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    # Borra lo que escribió un guardado que se deshizo (config/uncommitted_files.py).
    "config.uncommitted_files.DiscardUncommittedFilesMiddleware",
    # django-axes: debe ir al final, tras AuthenticationMiddleware.
    "axes.middleware.AxesMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.site.context_processors.nav",
                "apps.site.context_processors.canonical",
                "apps.showcase.context_processors.site_profile",
                "config.context_processors.version_estaticos",
                "config.context_processors.origin",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# ── Base de datos ─────────────────────────────────────────
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env_str("POSTGRES_DB", "resenas"),
        "USER": env_str("POSTGRES_USER", "resenas"),
        "PASSWORD": env_str("POSTGRES_PASSWORD", envguard.INSECURE_DB_PASSWORD),
        "HOST": env_str("POSTGRES_HOST", "db"),
        "PORT": env_str("POSTGRES_PORT", "5432"),
        "CONN_MAX_AGE": env_int("DJANGO_CONN_MAX_AGE", 60),
        # Una conexión reutilizada se comprueba antes de usarla: si la base se reinició, la
        # petición abre otra en vez de responder 500.
        "CONN_HEALTH_CHECKS": True,
        "OPTIONS": {
            # Sin plazo, psycopg espera hasta 130 s a una base que no contesta.
            "connect_timeout": env_int("DB_CONNECT_TIMEOUT", 5),
            # Una consulta que pasa de este plazo se cancela con un error, en vez de retener un
            # hilo de gunicorn mientras dure: con gthread, --timeout no corta una petición
            # colgada. libpq usa estas `options` en lugar de PGOPTIONS, así que lo que el
            # entorno ponga ahí se suma detrás y manda: el release lo usa para migrar con
            # lock_timeout y sin este plazo (release.sh).
            "options": (
                f"-c statement_timeout={env_int('DB_STATEMENT_TIMEOUT_MS', 15000)} "
                f"{env_str('PGOPTIONS')}"
            ).strip(),
        },
    }
}

# ── Validación de contraseñas ─────────────────────────────
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# ── Anti-abuso ────────────────────────────────────────────
# django-axes (fuerza bruta en /admin/): el backend de axes debe ir primero.
AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesStandaloneBackend",
    "django.contrib.auth.backends.ModelBackend",
]
AXES_FAILURE_LIMIT = env_int("AXES_FAILURE_LIMIT", 5)
AXES_COOLOFF_TIME = 1  # horas de bloqueo tras superar el límite
# Bloquea la combinación de cuenta e IP: quien prueba contraseñas contra una cuenta queda
# fuera desde su conexión, sin dejar fuera a la dueña de la cuenta desde otra ni a las demás
# cuentas de la misma IP. Y un acierto reinicia solo su propia combinación: con el bloqueo
# por IP, cualquier login correcto desde esa IP borraría los fallos contra todas las cuentas.
AXES_LOCKOUT_PARAMETERS = [["username", "ip_address"]]
AXES_RESET_ON_SUCCESS = True
# Sin esto, axes responde «Account locked: too many login attempts» en inglés, y en
# una pantalla PÚBLICA: la ve cualquiera que llegue a /admin/login/.
AXES_LOCKOUT_TEMPLATE = "axes_lockout.html"
# La IP real del cliente la resuelve config.clientip.client_ip (mismo resolver que
# django-ratelimit): tras Caddy, la entrada derecha de X-Forwarded-For. axes la toma de
# lockout_ip, que cuenta cada IPv6 por su bloque, como el límite de peticiones, y la usa antes
# que cualquiera de sus otros métodos.
AXES_CLIENT_IP_CALLABLE = "config.clientip.lockout_ip"
# La suite lo apaga en config/settings_test.py (usa force_login).
AXES_ENABLED = env_bool("AXES_ENABLED", True)

# django-ratelimit: contadores en la caché por defecto (LocMem en dev, Redis en prod).
# La IP se resuelve con el MISMO callable que axes para que ambos cuenten por la misma
# IP, la del cliente: tras Caddy, REMOTE_ADDR es la de Caddy, y contar por ella haría del
# límite por IP un solo cubo para todos.
RATELIMIT_ENABLE = env_bool("RATELIMIT_ENABLE", True)
RATELIMIT_IP_META_KEY = "config.clientip.client_ip"
# Cada IPv6 cuenta por su bloque /64, el que suele tener una sola conexión: lo usan el límite
# de peticiones y el bloqueo del panel (config.clientip.lockout_ip).
RATELIMIT_IPV6_MASK = 64

# Límites de las peticiones. El tamaño de cada archivo lo validan sus campos
# (apps/media/validators.py y el formulario de envíos), y Caddy corta algo por encima del tope
# de cada ruta. Este límite solo cuenta los campos que no son archivos.
DATA_UPLOAD_MAX_MEMORY_SIZE = env_int("DJANGO_DATA_UPLOAD_MAX", 3 * 1024 * 1024)
# El valor por defecto de Django. Cada foto de un evento suma cinco campos al formulario del
# panel: con un tope de 200, un evento con 35 fotos no se podría guardar.
DATA_UPLOAD_MAX_NUMBER_FIELDS = 1000

# ── Internacionalización ──────────────────────────────────
# Django 6.0 cambiará el esquema que `forms.URLField` asume para una URL sin protocolo:
# de http a https. Optar ya por el nuevo comportamiento silencia el RemovedInDjango60Warning
# —que `filterwarnings = error` de pytest.ini convierte en fallo— y de paso es la opción
# segura: quien teclee «vimeo.com/123» en el panel obtiene https, no texto plano.
FORMS_URLFIELD_ASSUME_HTTPS = True

LANGUAGE_CODE = "es"
TIME_ZONE = "America/Santiago"
USE_I18N = True
USE_TZ = True
# Los textos de Django que el proyecto escribe a su manera (los del selector doble del panel):
# Django lee estos catálogos después de los suyos, y lo de aquí manda.
LOCALE_PATHS = [BASE_DIR / "config" / "locale"]

# ── Estáticos y medios ────────────────────────────────────
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "mediafiles"
# Almacenamiento privado (envíos): fuera de MEDIA_ROOT, nunca servido públicamente. Si
# cayera dentro, Caddy serviría los manuscritos en /media/: el arranque se niega, también
# en desarrollo.
PRIVATE_MEDIA_ROOT = env_str("DJANGO_PRIVATE_MEDIA_ROOT", str(BASE_DIR / "private_media"))
# El audio y los PDF que solo se sirven publicados (config/protected_media.py): en producción
# los entrega Caddy con X-Accel-Redirect; en desarrollo, sin Caddy delante, Django.
PROTECTED_MEDIA_ACCEL = not DEBUG
_storage_problems = envguard.check_storage_separation(MEDIA_ROOT, PRIVATE_MEDIA_ROOT)
if _storage_problems:
    raise ImproperlyConfigured("; ".join(_storage_problems) + ".")

# En producción collectstatic deja los estáticos con hash y comprimidos (manifiesto de
# WhiteNoise) y los sirve Caddy desde su volumen; en desarrollo se usa el almacenamiento
# simple (el manifiesto exigiría collectstatic).
STORAGES = {
    # Lo que escribe un guardado que se deshace se borra al terminar la petición
    # (config/uncommitted_files.py).
    "default": {"BACKEND": "config.uncommitted_files.TransactionalFileSystemStorage"},
    "staticfiles": {
        "BACKEND": (
            "django.contrib.staticfiles.storage.StaticFilesStorage"
            if DEBUG
            # Manifiesto + compresión WhiteNoise, exceptuando el subárbol de TinyMCE
            # (se sirve sin hash para no romper su carga perezosa relativa).
            else "config.staticfiles.VendoredStaticFilesStorage"
        )
    },
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ── Celery / Redis ────────────────────────────────────────
# Dos Redis, cada uno con su política de memoria: el broker (servicio redis, noeviction) y,
# en producción, la caché (servicio cache, allkeys-lru). Las tres URL siguen la misma regla:
# se derivan de REDIS_PASSWORD y del host de cada servicio, y cada una se puede fijar entera
# por entorno. El guard de producción comprueba las URL efectivas.
_REDIS_PORT = env_str("REDIS_PORT", "6379")
_REDIS_PASSWORD = env_str("REDIS_PASSWORD")
_REDIS_AUTH = f":{_REDIS_PASSWORD}@" if _REDIS_PASSWORD else ""
_BROKER_BASE = f"redis://{_REDIS_AUTH}{env_str('REDIS_HOST', 'redis')}:{_REDIS_PORT}"
_CACHE_BASE = f"redis://{_REDIS_AUTH}{env_str('CACHE_REDIS_HOST', 'cache')}:{_REDIS_PORT}"
CELERY_BROKER_URL = env_str("CELERY_BROKER_URL", f"{_BROKER_BASE}/0")
CELERY_RESULT_BACKEND = env_str("CELERY_RESULT_BACKEND", f"{_BROKER_BASE}/1")
CACHE_URL = env_str("CACHE_URL", f"{_CACHE_BASE}/0")
# Nadie lee el resultado de una tarea: no se guarda.
CELERY_TASK_IGNORE_RESULT = True
# kombu no pone plazos al socket del broker: con Redis colgado, encolar retendría el proceso.
CELERY_BROKER_TRANSPORT_OPTIONS = {"socket_timeout": 5, "socket_connect_timeout": 3}
CELERY_TIMEZONE = TIME_ZONE
CELERY_BEAT_SCHEDULE = {
    "publicar-piezas-programadas": {
        "task": "apps.content.tasks.publish_due_items",
        "schedule": 60.0,  # cada minuto (textos, poemas y libros)
    },
    "purgar-pii-caducada": {
        "task": "apps.submissions.tasks.purge_stale_pii",
        "schedule": crontab(hour=4, minute=30, day_of_week=1),  # lunes 04:30 (minimización)
    },
}

# Los límites de tiempo de las tareas que no declaran los suyos, que son las de Celery mismo:
# cada tarea de las apps declara los suyos (tests/config/test_bounded_waits.py). Sin límite,
# una tarea que espera a un servicio que no contesta ocupa un proceso del worker
# indefinidamente. El blando lanza SoftTimeLimitExceeded dentro de la tarea, que termina como
# fallo salvo que ella misma lo capture o lo reintente; el duro mata el proceso.
CELERY_TASK_SOFT_TIME_LIMIT = env_int("CELERY_TASK_SOFT_TIME_LIMIT", 30)
CELERY_TASK_TIME_LIMIT = env_int("CELERY_TASK_TIME_LIMIT", 60)
# acks_late confirma el mensaje cuando la tarea termina, no cuando llega: si cae el
# worker entero, Redis reentrega lo que quedó sin confirmar pasado su visibility_timeout
# (1 h). Una tarea que falla, que agota su límite de tiempo o cuyo proceso muere se
# confirma igual y no vuelve a la cola (task_acks_on_failure_or_timeout y
# task_reject_on_worker_lost, en sus valores por defecto).
# prefetch 1 evita que un worker acapare tareas que no va a poder atender.
CELERY_TASK_ACKS_LATE = True
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
# Sin esto, el worker abre un proceso por CPU del servidor, sin relación con su carga (una
# tarea por minuto y algún correo) ni con su límite de memoria (WORKER_MEM_LIMIT): con
# muchas CPU, superaría el límite en reposo. Cada proceso se renueva tras 200 tareas.
CELERY_WORKER_CONCURRENCY = env_int("CELERY_CONCURRENCY", 2)
CELERY_WORKER_MAX_TASKS_PER_CHILD = 200

# ── Caché ─────────────────────────────────────────────────
# Redis en producción, en su propio servicio: los contadores de django-ratelimit se
# comparten entre los workers de gunicorn y persisten entre recargas. En dev/tests, LocMem
# (hermético, sin dependencia externa; conftest limpia por test).
if DEBUG:
    CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
else:
    CACHES = {
        "default": {
            # Backend tolerante: sin él, con Redis caído, django-ratelimit propagaría
            # ConnectionError y los formularios públicos y el buscador responderían con un 500.
            "BACKEND": "config.cache.ResilientRedisCache",
            "LOCATION": CACHE_URL,
            # La caché es prescindible: mejor fallar en un segundo que retener un hilo.
            "OPTIONS": {"socket_timeout": 1, "socket_connect_timeout": 1},
        }
    }

# Política explícita cuando el contador de rate limit no está disponible: limitar
# (fail-closed). Quedarse sin control anti-abuso es peor que rechazar temporalmente un
# envío. Las vistas dicen entonces que el servicio no está disponible, no que hubo
# demasiados intentos (config/cache.py).
RATELIMIT_FAIL_OPEN = False

# ── Cabeceras de seguridad ────────────────────────────────
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
# Las sondas internas pegan por HTTP a /healthz/ y /readyz/: que no se redirijan a HTTPS.
SECURE_REDIRECT_EXEMPT = [r"^healthz/?$", r"^readyz/?$"]

if not DEBUG:
    # Detrás de Caddy, que termina TLS y avisa del esquema con X-Forwarded-Proto.
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    # HTTPS forzado y HSTS activos por defecto en producción. Apagar HSTS exige nombrarlo
    # en DJANGO_ALLOW_WEAKENED (guard de producción, al final).
    SECURE_SSL_REDIRECT = env_bool("DJANGO_SECURE_SSL_REDIRECT", True)
    SECURE_HSTS_SECONDS = env_int("DJANGO_HSTS_SECONDS", 31536000)
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True

# ── Correo ────────────────────────────────────────────────
if DEBUG:
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
else:
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = env_str("EMAIL_HOST", "localhost")
EMAIL_PORT = env_int("EMAIL_PORT", 587)
EMAIL_HOST_USER = env_str("EMAIL_HOST_USER")
EMAIL_HOST_PASSWORD = env_str("EMAIL_HOST_PASSWORD")
EMAIL_USE_TLS = env_bool("EMAIL_USE_TLS", True)
# Sin timeout, smtplib espera indefinidamente a un servidor que acepta la conexión y
# luego calla. Se aplica a cada operación del socket: un servidor que calla falla a los
# 10 s, y uno que contesta despacio a cada paso agota el límite blando de la tarea; los
# dos casos se reintentan. Tiene que ser menor que ese límite, o no llegaría a actuar.
EMAIL_TIMEOUT = env_int("EMAIL_TIMEOUT", 10)
# Con DEBUG=0 el guard exige uno explícito; el de por defecto no se hace pasar por nadie.
DEFAULT_FROM_EMAIL = env_str("DEFAULT_FROM_EMAIL", "webmaster@localhost")

# ── Logging a stdout (JSON en producción, texto plano legible en desarrollo) ──
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "plain": {
            "class": "config.logformat.PlainFormatter",
            "format": "%(asctime)s %(levelname)s %(name)s %(message)s",
        },
        "json": {"()": "config.logformat.JsonFormatter"},
    },
    # Los enlaces del boletín llevan el token en la ruta: se redacta antes de escribir
    # nada al log.
    "filters": {"redact_tokens": {"()": "config.redaction.RedactTokensFilter"}},
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "plain" if DEBUG else "json",
            "filters": ["redact_tokens"],
        }
    },
    "root": {
        "handlers": ["console"],
        "level": env_str("DJANGO_LOG_LEVEL", "INFO"),
    },
    # Django cuelga sus propios handlers (DEFAULT_LOGGING) del logger `django` y de su hijo
    # `django.server`, y escriben sin el filtro: la consola de desarrollo, el correo de cada
    # error a ADMINS, con la petición entera, y la línea de runserver. Al nombrar aquí `django`,
    # dictConfig les quita los handlers a él y a sus hijos, que propagan: todo sale por la raíz.
    "loggers": {"django": {"handlers": []}},
}

SENTRY_DSN = env_str("SENTRY_DSN")

# ── Guard de producción ───────────────────────────────────
# Con DEBUG=0 rechaza arrancar con valores de ejemplo, secretos débiles o defensas
# apagadas sin autorización. La lógica vive en config.envguard (función pura, probada en
# tests/config/test_envguard.py) y recibe los mismos valores que usa Django.
if not DEBUG:
    _effective = {
        "DJANGO_SECRET_KEY": SECRET_KEY,
        "POSTGRES_PASSWORD": DATABASES["default"]["PASSWORD"],
        "CELERY_BROKER_URL": CELERY_BROKER_URL,
        "CACHE_URL": CACHE_URL,
        "DJANGO_ALLOWED_HOSTS": _ALLOWED_HOSTS_FROM_ENV,
        "DJANGO_CSRF_TRUSTED_ORIGINS": CSRF_TRUSTED_ORIGINS,
        "SITE_URL": SITE_URL,
        # El dominio que sirve Caddy (docker-compose.prod.yml): se exige, como en el compose, y
        # se compara con SITE_URL.
        "SITE_ADDRESS": env_str("SITE_ADDRESS"),
        "AXES_ENABLED": AXES_ENABLED,
        "RATELIMIT_ENABLE": RATELIMIT_ENABLE,
        "DJANGO_HSTS_SECONDS": SECURE_HSTS_SECONDS,
        "SENTRY_DSN": SENTRY_DSN,
        "DEFAULT_FROM_EMAIL": env_str("DEFAULT_FROM_EMAIL"),
        "EMAIL_HOST": EMAIL_HOST,
        "EMAIL_HOST_PASSWORD": EMAIL_HOST_PASSWORD,
        "DJANGO_ALLOW_WEAKENED": env_list("DJANGO_ALLOW_WEAKENED"),
    }
    _problems = envguard.check_production_env(_effective)
    if _problems:
        raise ImproperlyConfigured(
            "Configuración insegura con DEBUG=0 — corrige en el entorno: "
            + ", ".join(_problems)
            + "."
        )
    _weakened = envguard.weakened_defenses(_effective)
    if _weakened:
        # El log aún no está configurado: sale por el manejador de último recurso, a stderr.
        logging.getLogger("config.envguard").warning(
            "Arranca con defensas apagadas (DJANGO_ALLOW_WEAKENED): %s",
            ", ".join(_weakened),
            extra={"event": "envguard.weakened"},
        )

# ── Observabilidad: Sentry ────────────────────────────────
# Obligatorio con DEBUG=0 (guard de producción). sentry-sdk habilita por su cuenta las
# integraciones de las librerías instaladas, Celery entre ellas; las de Django y de logging
# se ajustan, y la de Redis se apaga, en config/sentry.py. Basta con arrancarlo aquí, que
# importan los dos procesos. Sin DSN (desarrollo, pruebas) no hace nada.
if SENTRY_DSN:
    from config.sentry import init_sentry

    init_sentry(
        SENTRY_DSN,
        environment=env_str("SENTRY_ENVIRONMENT", "production" if not DEBUG else "dev"),
        release=env_str("SENTRY_RELEASE") or None,
        traces_sample_rate=env_float("SENTRY_TRACES_SAMPLE_RATE", 0.0),
    )
