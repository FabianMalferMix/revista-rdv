"""Nada espera sin plazo, y el worker no crece con las CPU del servidor ni reserva más mensajes de
los que puede atender.

Con gthread, el --timeout de gunicorn no corta una petición colgada: sin un plazo, una
consulta lenta retendría un hilo mientras durara. La base cancela la consulta que pasa del
plazo, y una conexión que se cortó se comprueba antes de reutilizarla.
"""

import os
import subprocess
import sys
from unittest import mock

import pytest
from django.conf import settings
from django.db import connection

from config.celery import app

SLEEP = (
    "import django; django.setup(); from django.db import connection; "
    "connection.cursor().execute('SELECT pg_sleep(1)'); print('terminó')"
)


@pytest.fixture
def sleep_one_second(db):
    """Una consulta de un segundo, en un proceso aparte con los ajustes del sitio y la base de
    pruebas, que existe siempre: la que nombra POSTGRES_DB puede no existir."""

    def run(**env):
        return subprocess.run(
            [sys.executable, "-c", SLEEP],
            cwd=settings.BASE_DIR,
            env={
                **os.environ,
                "DJANGO_SETTINGS_MODULE": "config.settings",
                "POSTGRES_DB": connection.settings_dict["NAME"],
                **env,
            },
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )

    return run


def test_a_query_over_the_statement_timeout_fails(sleep_one_second):
    result = sleep_one_second(DB_STATEMENT_TIMEOUT_MS="200")
    assert result.returncode != 0
    assert "canceling statement due to statement timeout" in result.stderr


def test_the_release_can_lift_the_statement_timeout_to_migrate(sleep_one_second):
    """Control positivo: con el PGOPTIONS del release, la misma consulta termina."""
    result = sleep_one_second(DB_STATEMENT_TIMEOUT_MS="200", PGOPTIONS="-c statement_timeout=0")
    assert result.returncode == 0, result.stderr[-300:]
    assert "terminó" in result.stdout


def test_the_worker_starts_two_processes_on_an_eight_core_server():
    with mock.patch("celery.worker.worker.cpu_count", return_value=8):
        worker = app.WorkController(hostname="prueba@local", pool_cls="prefork")
    assert worker.concurrency == 2
    assert worker.max_tasks_per_child == 200


def test_the_worker_reserves_one_message_per_process_and_bounds_celerys_own_tasks():
    """Cada proceso reserva solo el mensaje que va a atender: lo demás queda en la cola para el
    que se libere. Las tareas sin límites propios, las de Celery mismo, llevan los del worker, y el
    blando llega antes que el duro."""
    worker = app.WorkController(hostname="prueba@local", pool_cls="prefork")
    assert worker.consumer.initial_prefetch_count == worker.concurrency
    assert 0 < worker.soft_time_limit < worker.time_limit


def test_every_task_declares_its_time_limits():
    """Cada tarea de las apps declara sus dos límites, con su porqué junto a ella: los globales de
    settings son para las tareas de Celery mismo, no un valor que se hereda sin decidirlo."""
    app.loader.import_default_modules()
    own = {name: task for name, task in app.tasks.items() if name.startswith("apps.")}
    # Control: se leen las tareas de las apps, también la que ya los declaraba.
    assert "apps.media.tasks.process_image" in own and len(own) >= 4, sorted(own)
    undeclared = [
        name
        for name, task in own.items()
        if task.soft_time_limit is None or task.time_limit is None
    ]
    assert sorted(undeclared) == []
    for name, task in own.items():
        assert 0 < task.soft_time_limit < task.time_limit, name
