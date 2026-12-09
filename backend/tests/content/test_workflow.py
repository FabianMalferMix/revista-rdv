"""El flujo editorial: las transiciones y la publicación programada.

Una transición comprueba quién la pide y desde qué estado, y deja su entrada en la bitácora; la
autora envía lo suyo a revisión, pero no publica. Programar exige una fecha futura. La tarea que
publica lo vencido lo publica una sola vez: en una segunda corrida, con una copia vieja de la
pieza en memoria o al reintentar tras un corte de la base. Si la base no vuelve, la tarea termina
en error tras tres reintentos, y la pieza sigue programada.
"""

from datetime import timedelta

import pytest
from django.core.exceptions import PermissionDenied
from django.db import OperationalError
from django.utils import timezone

from apps.content import workflow
from apps.content.models import EditorialStatus, EditorialTransition
from apps.content.tasks import publish_due_items
from tests.factories import make_article, make_poem

pytestmark = pytest.mark.django_db
S = EditorialStatus


def test_author_can_submit_own(autor):
    article = make_article(owner=autor, status=S.DRAFT)
    workflow.perform_transition(article, "submit", autor)
    assert article.status == S.IN_REVIEW


def test_author_cannot_publish(autor):
    article = make_article(owner=autor, status=S.APPROVED)
    with pytest.raises(PermissionDenied):
        workflow.perform_transition(article, "publish", autor)


def test_invalid_transition_from_state(editor):
    article = make_article(status=S.DRAFT)
    with pytest.raises(ValueError):
        workflow.perform_transition(article, "publish", editor)  # no se publica desde borrador


def test_unknown_transition(editor):
    article = make_article(status=S.DRAFT)
    with pytest.raises(ValueError):
        workflow.perform_transition(article, "teleport", editor)


def test_transition_writes_audit_trail(editor, autor):
    article = make_article(owner=autor, status=S.IN_REVIEW)
    workflow.perform_transition(article, "accept", editor, note="ok")
    entry = EditorialTransition.objects.for_item(article).latest("created_at")
    assert (entry.from_status, entry.to_status) == (S.IN_REVIEW, S.APPROVED)
    assert entry.actor == editor
    assert entry.note == "ok"


def test_publish_due_items_is_idempotent():
    # Una pieza vencida se publica una vez; una segunda corrida no la re-publica
    # ni duplica la bitácora (idempotencia contra un doble beat, un reintento o una reentrega).
    article = make_article(status=S.SCHEDULED)
    article.published_at = timezone.now() - timedelta(minutes=1)
    article.save(update_fields=["published_at"])

    assert publish_due_items() == 1
    assert publish_due_items() == 0
    assert EditorialTransition.objects.for_item(article).filter(to_status=S.PUBLISHED).count() == 1


def test_schedule_requires_future_published_at(editor):
    # Sin fecha: rechazado (si no, quedaría SCHEDULED para siempre sin publicarse).
    article = make_article(status=S.APPROVED)
    assert article.published_at is None
    with pytest.raises(ValueError):
        workflow.perform_transition(article, "schedule", editor)
    article.refresh_from_db()
    assert article.status == S.APPROVED  # no transicionó

    # Con fecha pasada: también rechazado.
    article.published_at = timezone.now() - timedelta(minutes=5)
    article.save(update_fields=["published_at"])
    with pytest.raises(ValueError):
        workflow.perform_transition(article, "schedule", editor)

    # Con fecha futura: programa correctamente.
    article.published_at = timezone.now() + timedelta(days=1)
    article.save(update_fields=["published_at"])
    workflow.perform_transition(article, "schedule", editor)
    assert article.status == S.SCHEDULED


def test_perform_transition_rechecks_state_under_lock(editor):
    # Dos instancias de la misma pieza; una queda obsoleta en memoria. Tras publicar
    # por una vía, el re-chequeo autoritativo bajo lock frena la segunda transición
    # y no duplica la bitácora (cierre del TOCTOU de perform_transition).
    article = make_article(status=S.SCHEDULED)
    stale = type(article).objects.get(pk=article.pk)

    workflow.perform_transition(article, "publish", editor)
    with pytest.raises(ValueError):
        workflow.perform_transition(stale, "publish", editor)

    assert EditorialTransition.objects.for_item(article).filter(to_status=S.PUBLISHED).count() == 1


def test_a_run_cut_short_by_the_database_is_retried_without_repeating_anything(
    monkeypatch, task_failures_stay_in_the_task
):
    """Si la base deja de responder a mitad de la corrida, Celery la reintenta: se publica lo que
    faltaba, y lo ya publicado no se repite en la bitácora."""
    due = timezone.now() - timedelta(minutes=1)
    article = make_article(status=S.SCHEDULED, published_at=due)
    poem = make_poem(status=S.SCHEDULED, published_at=due)
    transition = workflow.perform_transition
    reached = []

    def cut_short(item, *args, **kwargs):
        reached.append(item)
        if len(reached) == 2:
            raise OperationalError("la base no responde")
        return transition(item, *args, **kwargs)

    monkeypatch.setattr(workflow, "perform_transition", cut_short)
    assert publish_due_items.apply().state == "SUCCESS"
    first, failed, retried = reached
    assert retried == failed != first  # se reintenta la que falló; la publicada, no
    for item in (article, poem):
        item.refresh_from_db()
        assert item.status == S.PUBLISHED
        assert [entry.note for entry in item.transitions] == ["Publicación programada."]


def test_a_database_that_never_answers_ends_the_run_after_three_retries(
    monkeypatch, task_failures_stay_in_the_task
):
    """Una base que no vuelve no deja la tarea reintentando sin fin: tras tres reintentos, la
    corrida termina en error y la pieza sigue programada para la siguiente."""
    article = make_article(status=S.SCHEDULED, published_at=timezone.now() - timedelta(minutes=1))
    reached = []

    def down(item, *args, **kwargs):
        reached.append(item)
        raise OperationalError("la base no responde")

    monkeypatch.setattr(workflow, "perform_transition", down)
    result = publish_due_items.apply()
    assert (result.state, type(result.result)) == ("FAILURE", OperationalError)
    assert reached == [article] * 4  # el intento y tres reintentos
    article.refresh_from_db()
    assert article.status == S.SCHEDULED
