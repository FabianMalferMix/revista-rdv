from celery import shared_task
from django.db import OperationalError
from django.utils import timezone


# Corre cada minuto: con el límite duro por debajo del minuto, una corrida que se alarga termina
# antes de que llegue la siguiente.
@shared_task(
    soft_time_limit=40,
    time_limit=50,
    acks_late=True,  # confirma al terminar: si cae el worker entero, Redis la reentrega
    autoretry_for=(OperationalError,),  # reintenta errores transitorios de BD
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
)
def publish_due_items():
    """Publica las piezas programadas cuya fecha ya venció. Corre cada minuto.

    Pasa por `perform_transition`, como la publicación manual, con el actor de sistema: misma
    bitácora, mismas reglas de fecha y mismo bloqueo de fila. Es idempotente: la transición
    vuelve a leer cada pieza bajo bloqueo y no hace nada si ya dejó de estar programada, así
    que un doble beat, un reintento, una reentrega tras caer el worker o una acción manual
    concurrente no duplican la publicación ni la bitácora.

    Los libros van primero, cada uno con sus piezas programadas que ya vencieron
    (`perform_book_transition`, todo o nada); después, sueltas, las piezas que quedan. Devuelve
    cuántas filas publicó, libros y piezas.
    """
    from .models import Edition, EditorialStatus, editorial_models
    from .workflow import SYSTEM, perform_book_transition, perform_transition

    note = "Publicación programada."
    now = timezone.now()
    published = 0
    for book in Edition.objects.filter(status=EditorialStatus.SCHEDULED, published_at__lte=now):
        try:
            move = perform_book_transition(book, "publish", SYSTEM, note=note, due_by=now)
        except ValueError:
            continue  # ya lo movió otra corrida o una acción manual
        published += 1 + len(move.moved)
    for model in editorial_models():
        if model is Edition:
            continue
        due = model.objects.filter(status=EditorialStatus.SCHEDULED, published_at__lte=now)
        # Las piezas de un libro que también venció salen con él: si el libro no pudo salir, lo
        # esperan.
        due = due.exclude(edition__status=EditorialStatus.SCHEDULED, edition__published_at__lte=now)
        for item in due:
            try:
                perform_transition(item, "publish", SYSTEM, note=note)
            except ValueError:
                continue  # ya la movió otra corrida o una acción manual
            published += 1
    from config.health import record_heartbeat

    record_heartbeat()
    return published
