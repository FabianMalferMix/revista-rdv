"""Las imágenes del cuerpo de un artículo o de una página, y las piezas de un libro.

Al guardar desde el panel, las imágenes de otro sitio se copian a la biblioteca y el cuerpo pasa a
mostrar la copia (`copy_remote_images`): la CSP no deja que una página pida imágenes a otro origen,
y pedirlas le contaría a ese sitio cada visita. Y cada guardado anota qué imágenes de la biblioteca
muestra el cuerpo (`sync_body_images`, desde signals.py), para que Recursos diga dónde se usa cada
una y no deje borrar la que se ve.

Una pieza de libro es de la dueña del libro (`take_book_owner`, `pieces_follow_book_owner`), y su
dirección empieza por la de la publicación del libro (`book_address`). Al guardar el libro, sus
piezas se numeran de nuevo en su orden de lectura (`renumber_book`). Una pieza va en otro libro
como copia (`duplicate_into_book`).
"""

import logging
import time
from urllib.parse import unquote, urljoin, urlsplit

from django.conf import settings
from django.db import transaction

from apps.media.models import MediaAsset
from apps.media.services import ImageNotCopied, copy_remote_image
from config.content_policy import browser_url, is_own_url

from .models import POSITION_STEP, Article, EditorialStatus, Page, Poem, ReviewedWork
from .sanitize import clean_html, images_in, own_images_only

logger = logging.getLogger(__name__)

# Lo que se espera a otro sitio: por imagen, y por guardado, que así termina antes de que Caddy deje
# de esperar la respuesta (`write 60s`, infra/caddy/Caddyfile).
IMAGE_SECONDS = 10
SAVE_SECONDS = 30


def copy_remote_images(body, user):
    """Copia a la biblioteca las imágenes de otro sitio que muestra `body`.

    Devuelve el cuerpo, con cada imagen copiada apuntando a su copia y sin las que no se pudieron
    copiar; las copias, como {src: recurso}, y las que no, como (sitio, motivo). Quien no puede
    subir imágenes a la biblioteca no copia ninguna.
    """
    remote = {src: alt for src, alt in images_in(body).items() if not is_own_url(src)}
    if not remote:
        return body, {}, []
    allowed = user.has_perm("media.add_mediaasset")
    budget = time.monotonic() + SAVE_SECONDS
    copies, failures = {}, []
    for src, alt in remote.items():
        url = _as_requested(src)
        host = _host(url)
        if not allowed:
            failures.append((host, "no tienes permiso para subir imágenes"))
        elif time.monotonic() >= budget:
            failures.append((host, "no quedó tiempo para copiarla"))
        else:
            try:
                with transaction.atomic():
                    copies[src] = copy_remote_image(
                        url,
                        alt_text=(alt.strip() or f"Imagen copiada de {host}")[:255],
                        uploaded_by=user,
                        deadline=min(time.monotonic() + IMAGE_SECONDS, budget),
                    )
            except ImageNotCopied as exc:
                logger.warning(
                    "No se copió una imagen de %s: %s",
                    host,
                    exc,
                    extra={"event": "content.image_not_copied"},
                )
                failures.append((host, str(exc)))
            except Exception:
                logger.exception(
                    "Falló la copia de una imagen de %s",
                    host,
                    extra={"event": "content.image_copy_failed"},
                )
                failures.append((host, "un error inesperado, que quedó en el registro"))

    def shown(src):
        return copies[src].file.url if src in copies else own_images_only(src)

    return clean_html(body, image_source=shown), copies, failures


def _as_requested(src):
    """La dirección que pide el navegador: «//sitio/…» va con el esquema de la página, https."""
    url = browser_url(src)
    return f"https://{url.lstrip('/')}" if url.startswith("//") else url


def _host(url):
    """El nombre del sitio, para los mensajes y el registro: la dirección entera puede llevar algo
    que solo debía conocer quien la tenía."""
    try:
        return urlsplit(url).hostname or "otro sitio"
    except ValueError:  # un IPv6 mal cerrado
        return "otro sitio"


def body_image_names(item):
    """Los nombres de los archivos de la biblioteca que muestra el cuerpo de `item`, un artículo o
    una página, sin consultar la base.

    Las direcciones relativas se resuelven desde la ficha, como en el navegador, y desde su
    dirección absoluta: con una ruta sola, urljoin no resuelve los «../» igual. Una copia del
    `srcset` o de la portada cuenta como su original. La dirección de la ficha solo se pide si
    el cuerpo muestra alguna imagen del sitio: guardar un cuerpo sin ellas no depende de ella.
    """
    own = [src for src in images_in(item.body) if is_own_url(src)]
    if not own:
        return set()
    page = f"{settings.SITE_URL}{item.get_absolute_url()}"
    media = urlsplit(urljoin(page, settings.MEDIA_URL)).path
    names = set()
    for src in own:
        path = unquote(urlsplit(urljoin(page, browser_url(src))).path)
        if path.startswith(media):
            name = path.removeprefix(media)
            names |= {name, MediaAsset.original_name(name)}
    return names


def body_image_ids(item):
    """Los recursos de la biblioteca que muestra el cuerpo de `item` (`body_image_names`)."""
    names = body_image_names(item)
    if not names:
        return set()
    return set(MediaAsset.objects.filter(file__in=names).values_list("pk", flat=True))


def sync_body_images(item):
    """Rehace la lista de imágenes de la biblioteca que muestra el cuerpo de `item`, un artículo o
    una página."""
    wanted = body_image_ids(item)
    item.body_images.exclude(image_id__in=wanted).delete()
    present = set(item.body_images.values_list("image_id", flat=True))
    model = item.body_images.model
    model.objects.bulk_create(
        [model(item=item, image_id=pk) for pk in wanted - present], ignore_conflicts=True
    )


def sync_all_body_images():
    """Rehace la lista de todas las piezas, tras cargar datos sin pasar por `save()`."""
    for model in (Article, Page):
        for item in model._base_manager.iterator():
            sync_body_images(item)


# ── Las piezas de un libro ───────────────────────────────────────────────────────────────────


def take_book_owner(piece):
    """Una pieza de libro es de la dueña del libro: así la autora ve en su panel también lo que
    cargue la editora en su libro, como un prólogo. No guarda la pieza."""
    if piece.edition_id is not None:
        piece.owner_id = piece.edition.owner_id


def pieces_follow_book_owner(edition):
    """Cuando cambia la dueña de un libro, sus piezas pasan a ella."""
    for model in (Poem, Article):
        model.objects.filter(edition=edition).update(owner_id=edition.owner_id)


def renumber_book(edition):
    """Numera las piezas de `edition` de 10 en 10 en su orden de lectura, para que entre dos
    seguidas quepa otra sin mover las demás. El orden no cambia. Lee una vez cada clase, sin el
    cuerpo de las piezas, y guarda solo las que cambian de número."""
    order = edition.reading_order(Poem.objects.for_index(), Article.objects.for_index())
    moved = {Poem: [], Article: []}
    for place, piece in enumerate(order, start=1):
        if piece.position != place * POSITION_STEP:
            piece.position = place * POSITION_STEP
            moved[type(piece)].append(piece)
    for model, pieces in moved.items():
        model.objects.bulk_update(pieces, ["position"])


def book_address(piece, slug, edition):
    """La dirección con que se guarda una pieza de `edition` que nunca se publicó: empieza por la
    de la publicación del libro, para que el «IV» de un libro no choque con el de otro.

    Lo que se escribió se respeta: si no empieza así, se le antepone (`iv` pasa a
    `nombre-del-libro-iv`). Si la pieza viene de otro libro, antes se le quita el comienzo de ese
    libro. Si la dirección ya es de otra pieza, se le añade `-2`, `-3`…
    """
    if piece.edition_id is not None and piece.edition_id != edition.pk:
        slug = slug.removeprefix(f"{piece.edition.publication.slug}-") or slug
    prefix = f"{edition.publication.slug}-"
    if not slug.startswith(prefix):
        slug = f"{prefix}{slug}"
    return free_address(type(piece), slug, piece.pk)


def free_address(model, slug, pk=None):
    """`slug` o, si ya es de otra fila de `model`, `slug-2`, `slug-3`…: la primera libre, dentro
    del largo del campo."""
    limit = model._meta.get_field("slug").max_length
    base = slug[:limit]
    candidate, n = base, 1
    while model.objects.filter(slug=candidate).exclude(pk=pk).exists():
        n += 1
        suffix = f"-{n}"
        candidate = f"{base[: limit - len(suffix)]}{suffix}"
    return candidate


# Lo que una copia lleva de su original, además de sus firmas y, en un texto, sus etiquetas y sus
# obras reseñadas: lo que se escribe en su ficha.
COPIED_FIELDS = {
    Poem: ("title", "epigraph", "body", "og_image", "seo_title", "seo_description"),
    Article: (
        "title",
        "subtitle",
        "body",
        "excerpt",
        "type",
        "section",
        "cover_image",
        "og_image",
        "seo_title",
        "seo_description",
    ),
}


def duplicate_into_book(piece, edition, part=None):
    """Una copia de `piece` en `edition`, en borrador y de la dueña del libro, con lo que se
    escribe en su ficha (`COPIED_FIELDS`), sus firmas en su orden y, en un texto, sus etiquetas y
    sus obras reseñadas. Va tras la última pieza de `part` o, sin ella o si la parte no tiene
    piezas, al final del libro, que se numera de nuevo. Devuelve la copia, ya guardada.

    Su dirección la arma `book_address`, como la de una pieza que llega de otro libro: le quita el
    comienzo del libro del original y le pone el de `edition`. No lleva la bitácora, las notas, la
    fecha, las colecciones ni el registro del original, que no cambia. Las imágenes del cuerpo de
    un texto las anota su señal al guardarlo."""
    model = type(piece)
    fields = [model._meta.get_field(name) for name in COPIED_FIELDS[model]]
    copy = model(
        **{field.attname: getattr(piece, field.attname) for field in fields},
        edition=piece.edition,
        status=EditorialStatus.DRAFT,
    )
    with transaction.atomic():
        copy.slug = book_address(copy, piece.slug, edition)
        copy.edition, copy.part = edition, part
        copy.position = _place_after(edition, part)
        take_book_owner(copy)
        copy.save()
        _copy_bridges(piece, copy)
        renumber_book(edition)
    return copy


def _place_after(edition, part):
    """La posición de una pieza nueva tras la última de `part` o, sin ella o sin piezas suyas,
    tras la última del libro: una más, que `renumber_book` lleva después a su decena."""
    order = edition.reading_order(Poem.objects.for_index(), Article.objects.for_index())
    in_part = [piece for piece in order if part is not None and piece.part_id == part.pk]
    last = (in_part or order or [None])[-1]
    return POSITION_STEP if last is None else last.position + 1


def _copy_bridges(piece, copy):
    """Las firmas del original, en su orden, y, en un texto, sus etiquetas y sus obras reseñadas."""
    through = type(piece).authors.through
    key = type(piece)._meta.model_name
    rows = through.objects.filter(**{key: piece}).order_by("position", "pk")
    through.objects.bulk_create(
        [
            through(**{key: copy}, contributor_id=row.contributor_id, position=row.position)
            for row in rows
        ]
    )
    if isinstance(piece, Article):
        copy.tags.set(piece.tags.all())
        ReviewedWork.objects.bulk_create(
            [
                ReviewedWork(article=copy, work_id=link.work_id)
                for link in piece.reviewed_work_links.all()
            ]
        )
