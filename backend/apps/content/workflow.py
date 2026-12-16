"""Máquina de estados editorial: los ocho estados de `EditorialStatus`.

Compartida por todas las piezas que heredan de EditorialItem (textos, poemas y libros).
Las transiciones se validan aquí en el servidor, nunca en la UI. Cada movimiento
deja un rastro inmutable en EditorialTransition (enlace genérico a la pieza).

Es la única forma de cambiar el estado de una pieza: el panel, la publicación programada
(`publish_due_items`, con el actor SYSTEM) y cualquier otro camino pasan por
`perform_transition`, con su bloqueo de fila, sus reglas de fecha y su bitácora.
"""

from typing import NamedTuple

from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.utils import timezone

from .models import EditorialStatus, EditorialTransition
from .permissions import is_owner

S = EditorialStatus

# Quién puede cada transición: la dueña de la pieza, o quien tenga el permiso de Django de
# revisar o de publicar ese tipo de pieza (`review_article`, `publish_poem`…). Los reparte
# la matriz de roles (apps/people/roles.py); el panel los pide en cada acción.
OWNER = "owner"
REVIEW = "review"
PUBLISH = "publish"

# El actor de lo que hace el propio sistema (la publicación programada): pasa todas las
# guardas de rol y queda en la bitácora sin persona.
SYSTEM = object()
SYSTEM_NAME = "Sistema"


class Transition(NamedTuple):
    sources: frozenset
    target: S
    who: tuple
    # Cómo la nombran los avisos, tras «No se puede…» o «Sin permiso para…».
    label: str


TRANSITIONS = {
    "submit": Transition(
        frozenset({S.DRAFT, S.CHANGES_REQUESTED}), S.IN_REVIEW, (OWNER, REVIEW), "enviar a revisión"
    ),
    "request_changes": Transition(
        frozenset({S.IN_REVIEW}), S.CHANGES_REQUESTED, (REVIEW,), "pedir cambios"
    ),
    "accept": Transition(frozenset({S.IN_REVIEW}), S.APPROVED, (REVIEW,), "aceptar"),
    "reject": Transition(frozenset({S.IN_REVIEW}), S.REJECTED, (REVIEW,), "rechazar"),
    # Una rechazada vuelve a borrador para rehacerla.
    "reopen": Transition(frozenset({S.REJECTED}), S.DRAFT, (REVIEW,), "reabrir"),
    "schedule": Transition(frozenset({S.APPROVED}), S.SCHEDULED, (PUBLISH,), "programar"),
    # Una programada se retira de la cola y vuelve a aprobada, con su fecha.
    "unschedule": Transition(frozenset({S.SCHEDULED}), S.APPROVED, (PUBLISH,), "desprogramar"),
    "publish": Transition(
        frozenset({S.APPROVED, S.SCHEDULED}), S.PUBLISHED, (PUBLISH,), "publicar"
    ),
    "unpublish": Transition(frozenset({S.PUBLISHED}), S.DRAFT, (PUBLISH,), "despublicar"),
    "archive": Transition(frozenset({S.PUBLISHED}), S.ARCHIVED, (PUBLISH,), "archivar"),
    "restore": Transition(frozenset({S.ARCHIVED}), S.PUBLISHED, (PUBLISH,), "restaurar"),
}


def permission_for(piece, action):
    """El permiso de Django de una acción del flujo sobre un tipo de pieza (modelo o instancia)."""
    return f"{piece._meta.app_label}.{action}_{piece._meta.model_name}"


def _allowed(user, item, who):
    if user is SYSTEM:
        return True
    if OWNER in who and is_owner(user, item):
        return True
    return any(user.has_perm(permission_for(item, action)) for action in who if action != OWNER)


def _wrong_state(transition, status):
    return f"No se puede {transition.label} desde el estado «{S(status).label}»."


def perform_transition(item, name, user, note="", when=None):
    """Mueve la pieza por la transición `name`. Programar recibe su fecha en `when`, que se fija
    bajo el mismo bloqueo; sin ella se usa la que ya tenía la pieza."""
    if name not in TRANSITIONS:
        raise ValueError(f"Transición desconocida: {name!r}")

    transition = TRANSITIONS[name]
    # Chequeos rápidos (mensajes claros para el caso común, con el estado en memoria).
    if item.status not in transition.sources:
        raise ValueError(_wrong_state(transition, item.status))
    if not _allowed(user, item, transition.who):
        raise PermissionDenied(f"Sin permiso para {transition.label}.")

    with transaction.atomic():
        # Re-lee la pieza bajo lock de fila y revalida el estado de forma autoritativa:
        # cierra la ventana de carrera entre editores o con la publicación programada.
        locked = type(item).objects.select_for_update().get(pk=item.pk)
        if locked.status not in transition.sources:
            raise ValueError(_wrong_state(transition, locked.status))

        now = timezone.now()
        if name == "schedule" and when is not None:
            locked.published_at = when
        # Programar exige fecha futura: sin ella la pieza quedaría SCHEDULED para
        # siempre (publish_due_items filtra published_at__lte=now, y NULL nunca lo cumple).
        if name == "schedule" and (locked.published_at is None or locked.published_at <= now):
            raise ValueError("Programar requiere una fecha de publicación futura.")

        from_status = locked.status
        locked.status = transition.target
        # Lo publicado lleva la fecha en que se publicó: la que tenía si ya pasó (la de la
        # publicación programada) y ahora si faltaba o era futura (publicar antes de tiempo).
        if transition.target == S.PUBLISHED and (
            locked.published_at is None or locked.published_at > now
        ):
            locked.published_at = now
        locked.save(update_fields=["status", "published_at", "updated_at"])

        person = user if getattr(user, "is_authenticated", False) else None
        EditorialTransition.objects.create(
            item=locked,
            item_title=locked.title,
            from_status=from_status,
            to_status=transition.target,
            actor=person,
            actor_name=SYSTEM_NAME if user is SYSTEM else (person.get_username() if person else ""),
            note=note,
        )

    # Refleja el nuevo estado en la instancia recibida (varios callers la reutilizan).
    item.refresh_from_db(fields=["status", "published_at", "updated_at"])
    return item
