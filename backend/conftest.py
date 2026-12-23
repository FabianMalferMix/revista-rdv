import contextlib
import logging
import os

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group

# En el CI, una anotación de GitHub por prueba fallida, junto a su archivo y su línea.
pytest_plugins = ["tests.github_annotations"]


@pytest.fixture(autouse=True)
def _clear_cache():
    """Caché limpia por test: evita que los contadores de django-ratelimit (LocMem,
    persistente en el proceso) se filtren entre tests."""
    from django.core.cache import cache

    cache.clear()
    yield
    cache.clear()


def _campos_con_almacen_en(raiz):
    """Campos de archivo cuyo almacén apunta a `raiz` (comparando la ruta ya resuelta)."""
    from django.apps import apps
    from django.db.models import FileField

    objetivo = os.path.abspath(raiz)
    for modelo in apps.get_models():
        for campo in modelo._meta.get_fields():
            if isinstance(campo, FileField) and getattr(campo, "storage", None) is not None:
                if os.path.abspath(getattr(campo.storage, "location", "")) == objetivo:
                    yield campo


def _reapuntar(almacen, destino):
    """Mueve un FileSystemStorage ya construido a otra ruta.

    `location` y `base_location` son `cached_property`: si no se vacían, el almacén sigue
    devolviendo la ruta que resolvió la primera vez.
    """
    almacen._location = destino
    almacen.__dict__.pop("base_location", None)
    almacen.__dict__.pop("location", None)


@pytest.fixture(autouse=True)
def _isolated_media(settings, tmp_path):
    """MEDIA_ROOT y almacén PRIVADO temporales por test: los archivos subidos en los tests
    no contaminan las carpetas reales ni se acumulan como huérfanos entre corridas, y los
    nombres son predecibles (sin sufijo por colisión). Autouse global.

    El privado no se puede redirigir solo con `settings`: `Submission.file` declara
    `storage=private_storage`, un invocable que Django evalúa UNA vez al cargar el modelo,
    y el FileSystemStorage resultante se queda con la ruta de ese momento. Cambiar el ajuste
    después no lo mueve —cada corrida de la suite dejaría los archivos de los envíos de
    prueba (un `m_*.txt` con «contenido-secreto») en el `private_media` de verdad—, así que
    hay que reapuntar la instancia y devolverla a su sitio al terminar.
    """
    settings.MEDIA_ROOT = str(tmp_path / "publico")
    privado_real = settings.PRIVATE_MEDIA_ROOT
    campos = list(_campos_con_almacen_en(privado_real))
    settings.PRIVATE_MEDIA_ROOT = str(tmp_path / "privado")
    for campo in campos:
        _reapuntar(campo.storage, settings.PRIVATE_MEDIA_ROOT)
    yield
    for campo in campos:
        _reapuntar(campo.storage, privado_real)


@pytest.fixture(autouse=True)
def _no_network():
    """Ninguna prueba sale a la red por el descargador de imágenes de otro sitio
    (config/remote_fetch.py): la que lo usa pide `remote_sites`, un internet de mentira.

    Lleva su propio MonkeyPatch, y no el `monkeypatch` de la prueba: un `monkeypatch.undo()` a
    media prueba deshace todo lo de ese, y apagaría la guarda durante el resto de la prueba."""
    from config import remote_fetch

    def offline(*args, **kwargs):
        pytest.fail("Una prueba intentó salir a la red por config/remote_fetch.py")

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(remote_fetch, "_getaddrinfo", offline)
        patch.setattr(remote_fetch, "_create_connection", offline)
        yield


@pytest.fixture
def remote_sites(monkeypatch):
    """Un internet de mentira para el descargador (tests/remote_sites.py):
    `remote_sites.serve(url, respuesta)` hace que esa dirección conteste."""
    from tests.remote_sites import FakeInternet

    with FakeInternet(monkeypatch) as internet:
        yield internet


@pytest.fixture
def frozen_rate_limit_window(monkeypatch):
    """Una sola ventana de django-ratelimit durante toda la prueba. La biblioteca cuenta por
    ventanas fijas, del periodo de cada límite, y el fin de la ventana entra en la clave del
    contador: si las peticiones de una prueba cruzan un corte, la cuenta vuelve a cero y el
    límite no llega. Lo piden las pruebas que agotan un límite."""
    import time

    from django_ratelimit import core

    window = int(time.time()) + 3600
    monkeypatch.setattr(core, "_get_window", lambda value, period: window)
    return window


@pytest.fixture
def task_failures_stay_in_the_task():
    """Para las pruebas que hacen fallar una tarea a propósito: su excepción no llega a la
    prueba (la suite la propaga, config/settings_test.py), y el reintento corre como en el
    worker. Celery lee los ajustes una vez, con su prefijo: override_settings no le llega."""
    from config.celery import app

    app.conf.update(CELERY_TASK_EAGER_PROPAGATES=False)
    yield
    app.conf.update(CELERY_TASK_EAGER_PROPAGATES=True)


@pytest.fixture
def broker(monkeypatch):
    """El broker de las tareas, que la prueba puede tirar: con `broker.down = True`, encolar una
    tarea falla como con Redis caído, con el error que da Celery tras sus reintentos; en pie, la
    tarea corre en el acto, como en el resto de la suite. `broker.attempts` cuenta los intentos
    de encolar.

    Celery encola al confirmarse la transacción (`delay_on_commit`): las pruebas que lo tiran van
    con `django_db(transaction=True)`, para que el error salte donde salta en producción, y no al
    final de la transacción de la prueba."""
    from types import SimpleNamespace

    from celery.app.task import Task
    from kombu.exceptions import OperationalError

    state = SimpleNamespace(down=False, attempts=0)
    enqueue = Task.apply_async

    def apply_async(task, *args, **kwargs):
        state.attempts += 1
        if state.down:
            raise OperationalError("Error 111 connecting to redis:6379. Connection refused.")
        return enqueue(task, *args, **kwargs)

    monkeypatch.setattr(Task, "apply_async", apply_async)
    return state


@pytest.fixture
def restore_logging():
    """Devuelve cada logger a como estaba, para las pruebas que vuelven a configurar el log."""
    loggers = [logging.getLogger()] + [
        logger
        for logger in logging.root.manager.loggerDict.values()
        if isinstance(logger, logging.Logger)
    ]
    saved = [(lg, lg.handlers[:], lg.level, lg.propagate, lg.disabled) for lg in loggers]
    yield
    for logger, handlers, level, propagate, disabled in saved:
        logger.handlers[:] = handlers
        logger.setLevel(level)
        logger.propagate = propagate
        logger.disabled = disabled


@pytest.fixture
def smtp_server(settings):
    """Un servidor SMTP de mentira (tests/smtp_server.py), con el backend SMTP de Django
    apuntando a él e iniciando sesión, como en producción: `smtp_server.script` fija lo que
    contesta cada paso."""
    from tests.smtp_server import SMTPServer

    server = SMTPServer()
    settings.EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    settings.EMAIL_HOST, settings.EMAIL_PORT = server.server_address
    settings.EMAIL_HOST_USER, settings.EMAIL_HOST_PASSWORD = "boletin", "clave-de-prueba"
    settings.EMAIL_USE_TLS = settings.EMAIL_USE_SSL = False
    yield server
    server.stop()


@pytest.fixture
def groups(db):
    """Los tres grupos CON sus permisos, como en producción.

    Son los de la matriz de roles (apps/people/roles.py), que el release reparte con
    `setup_groups`: las comprobaciones por rol del panel componen con los permisos de modelo
    de Django, así que un grupo vacío no se parece a ningún despliegue. Las pruebas que
    necesitan quitar un permiso lo quitan de forma explícita.
    """
    from django.core.management import call_command

    call_command("setup_groups", verbosity=0)
    return {name: Group.objects.get(name=name) for name in ["admin", "editor", "autor"]}


@pytest.fixture
def editor(db, groups):
    user = get_user_model().objects.create_user("editor_test", password="pw", is_staff=True)
    user.groups.add(groups["editor"])
    return user


@pytest.fixture
def autor(db, groups):
    user = get_user_model().objects.create_user("autor_test", password="pw", is_staff=True)
    user.groups.add(groups["autor"])
    return user


@pytest.fixture
def other_author(db, groups):
    """Otra cuenta del grupo de autores, `otra_autora`: la de quien no es dueña de lo que se
    prueba."""
    user = get_user_model().objects.create_user("otra_autora", password="pw", is_staff=True)
    user.groups.add(groups["autor"])
    return user


@pytest.fixture
def legal_pages(db):
    """Las páginas legales, publicadas y con el texto que les dan las migraciones: las crea, si
    faltan, la misma función de `apps/content/legal.py` que usa la migración. Lo necesitan las
    pruebas que consultan esas páginas, porque una prueba transaccional previa (transaction=True)
    vacía la tabla, y con ella lo que sembraron las migraciones."""
    from apps.content import legal
    from apps.content.models import Page

    legal.create_pages(Page)


@pytest.fixture
def migrate(transactional_db):
    """Lleva una app a una de sus migraciones y devuelve los modelos históricos de ese momento:
    `old = migrate("content", "0013_permisos_de_revisar_y_publicar")` y después
    `old.get_model("content", "Article")`. Al terminar, la base vuelve a las últimas migraciones.

    Una migración de datos se prueba así: se va a la migración anterior, se crean con sus modelos
    las filas que la migración transforma, se migra y se comprueba qué quedó; si tiene vuelta, se
    vuelve a la anterior y se comprueba otra vez. La base es transaccional: cada migración se
    confirma por separado, como en un despliegue, y PostgreSQL no deja alterar una tabla que
    tiene comprobaciones de clave foránea pendientes en la misma transacción.
    """
    from django.db import connection
    from django.db.migrations.executor import MigrationExecutor

    def migrate_to(app, name):
        executor = MigrationExecutor(connection)
        executor.migrate([(app, name)])
        return executor.loader.project_state([(app, name)]).apps

    yield migrate_to
    executor = MigrationExecutor(connection)
    executor.migrate(executor.loader.graph.leaf_nodes())


class _KeepSentryEvents:
    """Un transporte de Sentry que guarda los sobres en vez de mandarlos."""

    def __new__(cls):
        import sentry_sdk
        from sentry_sdk.transport import Transport

        class KeepEvents(Transport):
            def __init__(self):
                super().__init__()
                self.envelopes = []

            def capture_envelope(self, envelope):
                self.envelopes.append(envelope)

            def events(self):
                return [e for env in self.envelopes if (e := env.get_event()) is not None]

            def sent(self):
                """Todo lo que se habría enviado, también lo que el SDK junta antes de mandarlo
                (los tramos de las trazas, los «logs»): cada pieza, con su tipo y su texto."""
                sentry_sdk.flush()
                return [
                    (item.type, item.get_bytes().decode()) for env in self.envelopes for item in env
                ]

        return KeepEvents()


def _start_sentry(**options):
    from config.sentry import init_sentry

    transport = _KeepSentryEvents()
    init_sentry(
        "https://public@sentry.invalid/1", environment="test", transport=transport, **options
    )
    return transport


@pytest.fixture
def sentry_events():
    """Sentry arrancado como en producción (`init_sentry`), con un transporte que guarda los
    eventos: devuelve la función que los lista."""
    import sentry_sdk

    yield _start_sentry().events
    sentry_sdk.get_client().close()


@pytest.fixture
def sentry_traced():
    """Como `sentry_events`, con las trazas activadas para toda petición: devuelve la función
    que lista todo lo que se habría enviado.

    Las conexiones a la caché se abren de nuevo después de arrancar Sentry, como en producción,
    donde Sentry arranca antes que ninguna: la integración de Django solo anota las que se abren
    después."""
    import sentry_sdk
    from django.core.cache import caches

    sent = _start_sentry(traces_sample_rate=1.0).sent
    for alias in caches.settings:
        with contextlib.suppress(AttributeError):  # aún no se abrió en este hilo
            del caches[alias]
    yield sent
    sentry_sdk.get_client().close()
