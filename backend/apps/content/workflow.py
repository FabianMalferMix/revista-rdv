"""Máquina de estados editorial: los ocho estados de `EditorialStatus`.

Compartida por todas las piezas que heredan de EditorialItem (textos, poemas y libros).
Las transiciones se validan aquí en el servidor, nunca en la UI. Cada movimiento
deja un rastro inmutable en EditorialTransition (enlace genérico a la pieza).

Es la única forma de cambiar el estado de una pieza: el panel, la publicación programada
(`publish_due_items`, con el actor SYSTEM) y cualquier otro camino pasan por
`perform_transition`, con su bloqueo de fila, sus reglas de fecha y su bitácora. Un libro se mueve
con sus piezas por `perform_book_transition`, que pasa por `perform_transition` con cada una.
"""

from typing import NamedTuple

from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.utils import timezone
from django.utils.text import capfirst

from .models import Article, EditorialStatus, EditorialTransition, Poem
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


# Lo que un libro hace sin sus piezas: despublicarlo o archivarlo lo oculta entero, y restaurarlo
# lo vuelve a enseñar. Sus piezas conservan su estado, y con el libro se ocultan y vuelven.
BOOK_ONLY = frozenset({"unpublish", "archive", "restore"})

# La nota de la bitácora de cada pieza que se mueve con su libro, si el movimiento no trae otra.
WITH_THE_BOOK = "Con el libro."


class BookMove(NamedTuple):
    """Lo que movió `perform_book_transition`, con las piezas en el orden del libro."""

    # Si el libro cambió de estado: publicar un libro ya publicado publica solo sus piezas.
    book_moved: bool
    moved: list
    # Las piezas a su alcance que quedaron como estaban: no estaban en un estado de origen ni
    # ya en el de destino.
    kept: list


def _pieces_only(edition, name):
    """Si `name` mueve solo las piezas del libro: publicar un libro que ya está publicado publica
    las suyas."""
    return name == "publish" and edition.status == TRANSITIONS[name].target


def book_wrong_state(edition, name):
    """Por qué el libro no se puede mover por `name` desde su estado, o None si se puede: el
    aviso que daría `perform_book_transition`."""
    transition = TRANSITIONS[name]
    if edition.status in transition.sources or _pieces_only(edition, name):
        return None
    return _wrong_state(transition, edition.status)


def perform_book_transition(edition, name, user, note="", when=None, parts=None, due_by=None):
    """Mueve el libro por la transición `name` y, con él, sus piezas que estén en uno de los
    estados de origen. Todo en una transacción: si el libro o una pieza no se puede mover, no se
    mueve nada, y el error dice cuál y por qué. Cada pieza deja su línea en su bitácora, con
    `note` o, sin ella, con «Con el libro.»; al programar, lleva la fecha del libro.

    Despublicar, archivar y restaurar mueven solo el libro (`BOOK_ONLY`). Publicar un libro ya
    publicado publica solo sus piezas.

    `parts` deja solo las piezas de esas partes (sus pk, y None para las que van sin parte), y
    `due_by`, solo las programadas para esa fecha o antes: las de un libro que se publica a su
    hora. Devuelve un `BookMove`."""
    if name not in TRANSITIONS:
        raise ValueError(f"Transición desconocida: {name!r}")

    transition = TRANSITIONS[name]
    book_moves = not _pieces_only(edition, name)
    moved, kept = [], []
    try:
        with transaction.atomic():
            if book_moves:
                perform_transition(edition, name, user, note=note, when=when)
                if name == "schedule":
                    when = edition.published_at
            else:
                _hold_published_book(edition, user, transition)
            if name not in BOOK_ONLY:
                for piece in _book_pieces(edition, parts, due_by):
                    if piece.status in transition.sources:
                        _move_piece(piece, name, user, note or WITH_THE_BOOK, when)
                        moved.append(piece)
                    elif piece.status != transition.target:
                        kept.append(piece)
    except (PermissionDenied, ValueError):
        # No se movió nada: la instancia recibida vuelve a decir lo que dice la base.
        edition.refresh_from_db(fields=["status", "published_at", "updated_at"])
        raise
    return BookMove(book_moves, moved, kept)


def _hold_published_book(edition, user, transition):
    """Publicar las piezas de un libro publicado: con el permiso de publicarlo y con el libro
    bloqueado, para que no se despublique mientras tanto."""
    if not _allowed(user, edition, transition.who):
        raise PermissionDenied(f"Sin permiso para {transition.label}.")
    locked = type(edition).objects.select_for_update().get(pk=edition.pk)
    if locked.status != transition.target:
        raise ValueError(_wrong_state(transition, locked.status))


def _book_pieces(edition, parts, due_by):
    """Las piezas del libro a las que alcanza el movimiento, en el orden del libro y sin su
    cuerpo."""
    poems, articles = Poem.objects.for_index(), Article.objects.for_index()
    if due_by is not None:
        poems = poems.filter(status=S.SCHEDULED, published_at__lte=due_by)
        articles = articles.filter(status=S.SCHEDULED, published_at__lte=due_by)
    pieces = edition.reading_order(poems, articles)
    if parts is not None:
        parts = set(parts)
        pieces = [piece for piece in pieces if piece.part_id in parts]
    return pieces


def _move_piece(piece, name, user, note, when):
    try:
        perform_transition(piece, name, user, note=note, when=when)
    except (PermissionDenied, ValueError) as exc:
        reason = str(exc)
        kind = capfirst(piece.piece_names[0])
        raise type(exc)(
            f"No se movió nada. {kind} «{piece.title}»: {reason[:1].lower()}{reason[1:]}"
        ) from exc
