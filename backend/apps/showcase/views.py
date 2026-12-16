from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_safe
from django.views.generic import RedirectView

from apps.agenda.models import Event, Milestone
from apps.agenda.services import cronologia, stats
from apps.content.models import Article, Poem
from apps.people.models import Contributor
from apps.site.pie import vecinos_en_lista
from apps.site.services import participants_prefetch, ultima_publicacion, with_publisher_page
from config import protected_media, publishing

from .models import Partner, PressMention, Publication, SiteProfile
from .profile import request_profile


def _published():
    return Publication.objects.published().select_related("publisher", "cover")


@require_safe
def publication_index(request):
    return render(
        request,
        "showcase/publication_index.html",
        {"publications": _published()},
    )


def _book_of(publication):
    return getattr(publication, "edition", None)


def _book_to_read(request, publication):
    """El libro que se lee en la página de una publicación, con sus piezas en orden: (libro,
    piezas, es_vista_previa).

    El libro publicado enseña lo publicado. El que no lo está lo ve solo quien lo ve en el panel,
    entero y como vista previa: ninguna de sus piezas tiene página todavía. Sin libro, o sin
    poder verlo, (None, [], False)."""
    book = _book_of(publication)
    if book is None:
        return None, [], False
    if publishing.is_published(book):
        poems, articles = Poem.objects.published(), Article.objects.published()
        preview = False
    elif publishing.can_preview(request, book):
        poems, articles = Poem.objects.all(), Article.objects.all()
        preview = True
    else:
        return None, [], False
    return book, book.reading_order(poems.for_index(), articles.for_index()), preview


@require_safe
def publication_detail(request, slug):
    publication, preview = publishing.piece_for(
        request,
        with_publisher_page(
            Publication.objects.select_related("publisher", "cover", "edition").prefetch_related(
                participants_prefetch(), "where_to_buy"
            )
        ),
        slug=slug,
        preview_through=_book_of,
    )
    book, book_pieces, book_preview = _book_to_read(request, publication)
    # Las reseñas de la publicación: los textos publicados que reseñan la obra que la
    # representa (`Work.publicacion`).
    resenas = list(
        Article.objects.published()
        .for_row()
        .filter(reviewed_works__publicacion=publication)
        .order_by("-published_at")
        .distinct()
    )
    response = render(
        request,
        "showcase/publication_detail.html",
        {
            "publication": publication,
            "book": book,
            "book_pieces": book_pieces,
            # Sin la vista previa, todo lo del índice está publicado y tiene su página.
            "book_is_public": book is not None and not book_preview,
            "book_is_sample": book is not None and not book_preview and book.is_sample(),
            "neighbors": vecinos_en_lista(_published(), publication),
            "resenas": resenas,
            "preview": preview or book_preview,
        },
    )
    return publishing.marked_as_preview(response, preview or book_preview)


@require_safe
def press_index(request):
    mentions = PressMention.objects.published()
    return render(request, "showcase/press_index.html", {"mentions": mentions})


@require_safe
def partner_index(request):
    """Aliados agrupados por tipo, en el orden de los tipos: un fondo y una sala no son lo
    mismo para quien programa. Se agrupan en Python: una sola consulta."""
    partners = list(Partner.objects.published().select_related("logo"))
    by_kind = {kind: [] for kind in Partner.Kind}
    for partner in partners:
        kind = partner.kind if partner.kind in Partner.Kind.values else Partner.Kind.OTRO
        by_kind[kind].append(partner)
    grupos = [(kind, grupo) for kind, grupo in by_kind.items() if grupo]
    return render(request, "showcase/partner_index.html", {"partners": partners, "grupos": grupos})


@require_safe
def dossier(request):
    """Kit de prensa: página imprimible que agrega el contenido vivo del sitio.

    Un gestor cultural obtiene aquí —o en el PDF maquetado, si se subió— el
    resumen reenviable: quiénes son, qué han hecho, qué han publicado, qué ha
    dicho la prensa y cómo contactarlos. Fuente única: la base de datos.

    La trayectoria es una sola, por años y del más reciente al más antiguo: los hitos, las
    publicaciones y los ocho últimos eventos. Retratos, cubiertas y logos vienen en la consulta
    de su lista.
    """
    publicaciones = list(_published())
    return render(
        request,
        "showcase/dossier.html",
        {
            "stats": stats(request_profile(request)),
            "members": list(Contributor.objects.members()),
            "cronologia": cronologia(
                Event.objects.past()[:8], Milestone.objects.all(), publicaciones
            ),
            "publications": publicaciones,
            "mentions": PressMention.objects.published().exclude(quote=""),
            "partners": Partner.objects.published().select_related("logo"),
            "ultima_publicacion": ultima_publicacion(),
        },
    )


@require_safe
def dossier_pdf(request):
    """El dossier maquetado, en una dirección que no cambia al reemplazarlo: es lo que un gestor
    reenvía."""
    return protected_media.serve_current(request, SiteProfile.load().dossier_pdf, preview=False)


@require_safe
def publication_pdf(request, slug):
    publication, preview = publishing.piece_for(request, Publication.objects, slug=slug)
    return protected_media.serve_current(request, publication.pdf, preview)


class OldPublicationPdf(RedirectView):
    """La dirección anterior, con el nombre del archivo: lleva a la fija, sea cual sea el
    nombre, porque ya se repartió."""

    permanent = True
    http_method_names = ["get", "head"]

    def get_redirect_url(self, slug, filename):
        return reverse("showcase:publication_pdf", args=[slug])
