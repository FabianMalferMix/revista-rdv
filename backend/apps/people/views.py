from django.http import Http404
from django.shortcuts import redirect, render
from django.views.decorators.http import require_safe

from apps.content.models import by_book
from apps.site.pie import vecinos_en_lista
from config.pagination import paginate

from .models import Contributor, url_for_person


@require_safe
def member_index(request):
    return render(request, "people/member_index.html", {"members": Contributor.objects.members()})


@require_safe
def member_detail(request, slug):
    # Los integrantes históricos (active=False) conservan su perfil accesible.
    member = Contributor.objects.select_related("photo").filter(slug=slug, is_member=True).first()
    if member is None:
        # Quien deja de figurar como integrante sigue en /colaborador/ si tiene ficha pública,
        # y la dirección que ya circula lleva hasta ella. Con un 302 y no un 301: la membresía
        # puede volver a cambiar, y dos 301 guardados en el navegador acabarían en un bucle.
        if Contributor.objects.visible().filter(slug=slug).exists():
            return redirect(url_for_person(slug, is_member=False))
        raise Http404
    # Lo que firma en un libro va en el bloque de su libro; lo suelto, en sus listas por fecha.
    articles = member.articles.published().loose().for_row().order_by("-published_at")
    poems = member.poems.published().loose().for_row().order_by("-published_at")
    books = by_book(
        member.poems.published().in_books().for_row(),
        member.articles.published().in_books().for_row(),
    )
    recordings = member.recordings.published()
    # Dónde participa: sus doce actividades de fecha más tardía, con las anunciadas delante;
    # las anteriores, en la trayectoria.
    actividades = member.events.published().order_by("-starts_at")[:12]
    return render(
        request,
        "people/member_detail.html",
        {
            "member": member,
            "articles": paginate(request, articles),
            "poems": poems,
            "books": books,
            "recordings": recordings,
            "actividades": actividades,
            "neighbors": vecinos_en_lista(Contributor.objects.members(), member),
        },
    )
