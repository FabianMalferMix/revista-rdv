"""La purga de datos personales caducados (comando purge_stale_data): lo viejo se borra; lo
confirmado, lo aceptado y lo reciente se conservan. Entran también los intentos de acceso que
guarda django-axes, con la IP y el usuario tecleado: por su cuenta, axes solo borra los caducados
cuando alguien vuelve a entrar, salir o fallar.

Un envío se va con su manuscrito. Si un adjunto o un grupo fallan, la purga borra lo demás, nombra
lo que quedó (en el mensaje o con un ERROR en el log) y sale con error; si lo que falla es la base,
que no responde, sale con ese mismo error, y la tarea la reintenta, hasta tres veces."""

import logging
from datetime import timedelta
from io import StringIO
from unittest import mock

import pytest
from axes.models import AccessAttempt, AccessFailureLog, AccessLog
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import OperationalError
from django.db.models.query import QuerySet
from django.utils import timezone

from apps.community.models import NewsletterSubscriber
from apps.submissions.management.commands.purge_stale_data import AXES_RETENTION_DAYS
from apps.submissions.models import Submission
from apps.submissions.tasks import purge_stale_pii
from config import undeleted_files
from tests.factories import make_submission

pytestmark = pytest.mark.django_db
NS = NewsletterSubscriber.Status
SS = Submission.Status


def _age(obj, days):
    """Envejece la fila: su alta y, que es desde donde mide la purga, su último cambio de
    estado (suscriptores) o su resolución (envíos resueltos)."""
    moment = timezone.now() - timedelta(days=days)
    fields = {"created_at": moment}
    names = {field.name for field in type(obj)._meta.fields}
    if "status_changed_at" in names:
        fields["status_changed_at"] = moment
    if "resolved_at" in names and obj.resolved_at:
        fields["resolved_at"] = moment
    type(obj).objects.filter(pk=obj.pk).update(**fields)


def test_purge_removes_stale_and_keeps_active():
    """La purga borra las suscripciones nunca confirmadas y los envíos rechazados que pasaron el
    plazo de `--days`, con los correos y los textos de esas personas, que si no se guardarían sin
    fin. Conserva lo confirmado, lo aceptado y lo reciente, que siguen en uso."""
    old_pending = NewsletterSubscriber.objects.create(email="viejo@x.cl", status=NS.PENDING)
    _age(old_pending, 200)
    confirmed = NewsletterSubscriber.objects.create(email="ok@x.cl", status=NS.CONFIRMED)
    _age(confirmed, 200)  # confirmado: se conserva
    recent = NewsletterSubscriber.objects.create(email="nuevo@x.cl", status=NS.PENDING)  # reciente

    old_rejected = make_submission(status=SS.REJECTED)
    _age(old_rejected, 200)
    accepted = make_submission(author_email="b@x.cl", status=SS.ACCEPTED)
    _age(accepted, 200)  # aceptado: se conserva

    call_command("purge_stale_data", days=180)

    assert not NewsletterSubscriber.objects.filter(pk=old_pending.pk).exists()
    assert NewsletterSubscriber.objects.filter(pk=confirmed.pk).exists()
    assert NewsletterSubscriber.objects.filter(pk=recent.pk).exists()
    assert not Submission.objects.filter(pk=old_rejected.pk).exists()
    assert Submission.objects.filter(pk=accepted.pk).exists()


def test_la_purga_respeta_lo_reciente():
    """Contra-prueba de la purga: una baja de hoy sigue en la base, porque solo se borra lo que
    lleva más de `--days` días en su estado. Si borrara por el estado y no por el plazo, se llevaría
    también lo que aún no venció."""
    NewsletterSubscriber.objects.create(email="reciente@example.com", status=NS.UNSUBSCRIBED)
    call_command("purge_stale_data", days=180, verbosity=0)
    assert NewsletterSubscriber.objects.filter(email="reciente@example.com").exists()


@pytest.mark.parametrize(
    ("model", "fields"),
    [
        pytest.param(AccessAttempt, {"failures_since_start": 1}, id="AccessAttempt"),
        pytest.param(AccessLog, {}, id="AccessLog"),
        pytest.param(AccessFailureLog, {"locked_out": False}, id="AccessFailureLog"),
    ],
)
def test_la_purga_borra_los_intentos_de_acceso_caducados(model, fields):
    """django-axes guarda IP y usuario tecleado, que son datos personales, en tres tablas: los
    intentos que cuentan para el bloqueo, las entradas y los fallos. La purga los borra de las
    tres pasados `AXES_RETENTION_DAYS`."""
    viejo = model.objects.create(username="alguien", ip_address="203.0.113.5", **fields)
    model.objects.filter(pk=viejo.pk).update(
        attempt_time=timezone.now() - timedelta(days=AXES_RETENTION_DAYS + 1)
    )
    reciente = model.objects.create(username="otro", ip_address="203.0.113.6", **fields)

    call_command("purge_stale_data", verbosity=0)

    assert not model.objects.filter(pk=viejo.pk).exists()
    assert model.objects.filter(pk=reciente.pk).exists()


def test_purge_dry_run_deletes_nothing():
    """Con `--dry-run`, la purga no borra: un suscriptor pendiente de hace 300 días sigue en la
    base, y la salida dice que se lo llevaría. Es el modo de revisar qué se llevaría una corrida
    sin perder ningún dato."""
    old = NewsletterSubscriber.objects.create(email="dry@x.cl", status=NS.PENDING)
    _age(old, 300)
    salida = StringIO()
    call_command("purge_stale_data", days=180, dry_run=True, stdout=salida)
    assert NewsletterSubscriber.objects.filter(pk=old.pk).exists()
    # Control: la corrida en seco lo cuenta, y la real, después, lo borra. Una purga que no
    # seleccionara nada también lo dejaría en la base.
    assert "se borrarían 1 suscriptor pendiente" in salida.getvalue()
    call_command("purge_stale_data", days=180, stdout=StringIO())
    assert not NewsletterSubscriber.objects.filter(pk=old.pk).exists()


def _stale_of_each(number):
    """`number` de cada cosa que cuenta la purga, todas caducadas: suscripciones pendientes y dadas
    de baja, envíos rechazados con su manuscrito, intentos de acceso y archivos que una purga
    anterior no pudo borrar, anotados y todavía en el disco."""
    storage = Submission._meta.get_field("file").storage
    for i in range(number):
        for status in (NS.PENDING, NS.UNSUBSCRIBED):
            _age(NewsletterSubscriber.objects.create(email=f"{status}{i}@x.cl", status=status), 200)
        manuscript = SimpleUploadedFile(f"manuscrito{i}.pdf", b"%PDF-1.4 contenido")
        _age(make_submission(author_email=f"a{i}@x.cl", status=SS.REJECTED, file=manuscript), 200)
        attempt = AccessAttempt.objects.create(
            username=f"alguien{i}", ip_address="203.0.113.5", failures_since_start=1
        )
        AccessAttempt.objects.filter(pk=attempt.pk).update(
            attempt_time=timezone.now() - timedelta(days=AXES_RETENTION_DAYS + 1)
        )
        left_behind = storage.save(f"submissions/quedo{i}.pdf", ContentFile(b"%PDF-1.4 quedo"))
        undeleted_files.record("submissions.Submission.file", left_behind)


@pytest.mark.parametrize("number", [0, 1, 2])
def test_each_count_of_the_purge_agrees_with_its_number(number):
    """Cada cuenta de los mensajes de la purga concuerda con su número, con --dry-run y sin él:
    «1 envío (1 adjunto)», «2 envíos (2 adjuntos)» y «0 envíos (0 adjuntos)». Los lee quien opera,
    en la terminal y en el log del worker, y «1 envíos» lo haría dudar de si leyó bien la cuenta.
    Tampoco dicen «PENDING», el nombre interno del estado, sino «pendiente», como el panel."""
    _stale_of_each(number)

    def counted(one, many):
        return f"{number} {one if number == 1 else many}"

    pending = counted("suscriptor pendiente", "suscriptores pendientes")
    unsubscribed = counted("dado de baja", "dados de baja")
    resolved = counted("envío", "envíos")
    attempts = counted("intento de acceso", "intentos de acceso")

    dry_run = StringIO()
    call_command("purge_stale_data", days=180, dry_run=True, stdout=dry_run)
    assert dry_run.getvalue().strip() == (
        f"[dry-run] se borrarían {pending}, {unsubscribed}, {resolved} y {attempts}, y se volvería "
        f"a intentar borrar {counted('archivo anotado', 'archivos anotados')}."
    ), "La corrida en seco dice una cuenta que no concuerda con su número (purge_stale_data)."

    done = StringIO()
    call_command("purge_stale_data", days=180, stdout=done)
    retried = counted(
        "archivo que no se había podido borrar", "archivos que no se habían podido borrar"
    )
    assert done.getvalue().strip() == (
        f"Purgados: {pending}, {unsubscribed}, {resolved} "
        f"({counted('adjunto', 'adjuntos')}), {attempts} y {retried}."
    ), "La purga dice una cuenta que no concuerda con su número (purge_stale_data)."


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize("number", [1, 2])
def test_the_error_of_the_purge_agrees_with_its_number(number):
    """El error con que sale la purga cuando algo quedó en el disco concuerda con su número: «1
    archivo sin borrar» y «2 archivos sin borrar», «1 adjunto (envío 12)» y «2 adjuntos (envíos 12,
    15)». Lo lee quien opera, en la terminal o en Sentry, para saber cuánto quedó y de qué envíos."""
    _stale_of_each(number)
    # El orden en que la purga recorre los envíos, el del modelo.
    rows = ", ".join(str(pk) for pk in Submission.objects.values_list("pk", flat=True))
    storage = Submission._meta.get_field("file").storage

    def refuse(name):
        raise PermissionError("sin permiso para borrar")

    with mock.patch.object(storage, "delete", refuse), pytest.raises(CommandError) as failed:
        call_command("purge_stale_data", days=180, verbosity=0)

    if number == 1:
        left = f"1 archivo sin borrar; 1 adjunto (envío {rows})"
    else:
        left = f"{number} archivos sin borrar; {number} adjuntos (envíos {rows})"
    assert str(failed.value) == f"La purga no terminó: {left}. El log dice por qué.", (
        "El error de la purga dice una cuenta que no concuerda con su número (purge_stale_data)."
    )


def test_purge_task_wraps_command():
    """La tarea `purge_stale_pii`, la que corre programada, borra lo caducado con el plazo por
    omisión del comando: un suscriptor pendiente de hace 300 días ya no está. Si no lo hiciera, los
    datos solo se borrarían cuando alguien corriera la purga a mano."""
    # La tarea Celery (programada en beat, semanal) ejecuta la purga.
    old = NewsletterSubscriber.objects.create(email="task@x.cl", status=NS.PENDING)
    _age(old, 300)
    purge_stale_pii()
    assert not NewsletterSubscriber.objects.filter(pk=old.pk).exists()


def _stale():
    """Lo que la purga tiene que borrar: un envío rechazado con su manuscrito, una suscripción
    nunca confirmada y un intento de acceso, todos caducados."""
    long_ago = timezone.now() - timedelta(days=200)
    sub = Submission.objects.create(
        author_name="A",
        author_email="a@x.cl",
        type="poesia",
        title="t",
        body="b",
        status=Submission.Status.REJECTED,
        file=SimpleUploadedFile("manuscrito.pdf", b"%PDF-1.4 contenido"),
    )
    Submission.objects.filter(pk=sub.pk).update(resolved_at=long_ago)
    pending = NewsletterSubscriber.objects.create(email="viejo@x.cl")
    NewsletterSubscriber.objects.filter(pk=pending.pk).update(status_changed_at=long_ago)
    attempt = AccessAttempt.objects.create(
        username="alguien", ip_address="203.0.113.5", failures_since_start=1
    )
    AccessAttempt.objects.filter(pk=attempt.pk).update(
        attempt_time=timezone.now() - timedelta(days=AXES_RETENTION_DAYS + 1)
    )
    return sub, pending, attempt


def _gone(*rows):
    return not any(type(row).objects.filter(pk=row.pk).exists() for row in rows)


@pytest.mark.django_db(transaction=True)
def test_the_purge_deletes_the_manuscript_with_its_submission():
    """Un envío rechazado se va con su manuscrito: la purga borra la fila y el archivo del almacén
    privado, además de la suscripción y el intento de acceso caducados. Si el archivo quedara, el
    texto inédito de su autora seguiría en el disco sin fila que lleve a él."""
    sub, pending, attempt = _stale()
    storage, name = sub.file.storage, sub.file.name
    assert storage.exists(name)  # control: el manuscrito estaba guardado
    call_command("purge_stale_data", days=180, verbosity=0)
    assert _gone(sub, pending, attempt)
    assert not storage.exists(name)


@pytest.mark.django_db(transaction=True)
def test_a_manuscript_that_cannot_be_deleted_does_not_stop_the_purge(monkeypatch):
    """Un manuscrito que no se puede borrar no frena la purga: las filas caducadas se borran igual,
    y el comando termina con un error que nombra el envío cuyo adjunto quedó en el disco. Sin ese
    error, el texto se quedaría ahí y la purga se daría por buena."""
    sub, pending, attempt = _stale()
    storage, name = sub.file.storage, sub.file.name

    def refuse(name):
        raise PermissionError("sin permiso para borrar")

    monkeypatch.setattr(storage, "delete", refuse)
    with pytest.raises(CommandError, match=rf"1 adjunto \(envío {sub.pk}\)"):
        call_command("purge_stale_data", days=180, verbosity=0)
    assert _gone(sub, pending, attempt)
    assert storage.exists(name)


@pytest.mark.parametrize("error", [RuntimeError, OperationalError])
def test_a_group_that_fails_does_not_stop_the_others(monkeypatch, caplog, error):
    """Una tabla que no se deja borrar no frena a las demás: el envío y el intento de acceso
    caducados se borran igual, cada grupo que falla deja un ERROR con su traza, y la purga sale con
    error (el de la base, si no responde, para que la tarea la reintente)."""
    sub, pending, attempt = _stale()
    original = QuerySet.delete

    def failing(self):
        if self.model is NewsletterSubscriber:
            raise error("tabla bloqueada")
        return original(self)

    monkeypatch.setattr(QuerySet, "delete", failing)
    expected = OperationalError if error is OperationalError else CommandError
    with pytest.raises(expected):
        call_command("purge_stale_data", days=180, verbosity=0)
    assert _gone(sub, attempt)
    assert NewsletterSubscriber.objects.filter(pk=pending.pk).exists()
    failures = [r for r in caplog.records if r.levelno == logging.ERROR and r.exc_info]
    assert [r.getMessage() for r in failures] == [
        "La purga de suscriptores pendientes falló",
        "La purga de suscriptores dados de baja falló",
    ]


def test_a_purge_cut_short_by_the_database_is_retried_and_finishes(
    monkeypatch, task_failures_stay_in_the_task
):
    """Si la base deja de responder a mitad de la purga, la tarea la reintenta, y la segunda vuelta
    borra lo que quedó."""
    sub, pending, attempt = _stale()
    delete = QuerySet.delete
    failures = []

    def once(self):
        if self.model is NewsletterSubscriber and not failures:
            failures.append(self.model)
            raise OperationalError("la base no responde")
        return delete(self)

    monkeypatch.setattr(QuerySet, "delete", once)
    assert purge_stale_pii.apply().state == "SUCCESS"
    assert failures == [NewsletterSubscriber]  # control: la primera vuelta se cortó
    assert _gone(sub, pending, attempt)


def test_a_database_that_never_answers_ends_the_purge_after_three_retries(
    monkeypatch, caplog, task_failures_stay_in_the_task
):
    """Una base que no vuelve no deja la purga reintentando sin fin: tras tres reintentos termina en
    error, y lo caducado espera a la corrida de la semana siguiente."""
    sub, pending, attempt = _stale()
    delete = QuerySet.delete

    def down(self):
        if self.model is NewsletterSubscriber:
            raise OperationalError("la base no responde")
        return delete(self)

    monkeypatch.setattr(QuerySet, "delete", down)
    result = purge_stale_pii.apply()
    assert (result.state, type(result.result)) == ("FAILURE", OperationalError)
    runs = [
        r for r in caplog.records if r.getMessage() == "La purga de suscriptores pendientes falló"
    ]
    assert len(runs) == 4  # el intento y tres reintentos
    assert NewsletterSubscriber.objects.filter(pk=pending.pk).exists()
