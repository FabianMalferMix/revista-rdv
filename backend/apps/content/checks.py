from django.core.checks import Error, register
from django.db import DatabaseError

from .models import LEGAL_PAGES, Page, PublishStatus

# Lo que se corre, en la terminal del contenedor `web`, para arreglar una página legal que falta o
# que no está publicada: el panel no deja cambiar el estado de una página legal. El aviso de
# `legal_pages_published` da estas órdenes, y su prueba las corre tal cual.
CREATE_LEGAL_PAGES = (
    "from apps.content import legal; from apps.content.models import Page; legal.create_pages(Page)"
)


def publish_legal_page(slug):
    """Lo que publica la página legal `slug`, que existe sin publicar."""
    return (
        "from apps.content.models import Page; "
        f"page = Page.objects.get(slug={slug!r}); "
        f"page.status = {PublishStatus.PUBLISHED.value!r}; page.save()"
    )


def _shell(command):
    return f'python manage.py shell -c "{command}"'


@register(deploy=True)
def legal_pages_published(app_configs, **kwargs):
    """`check --deploy` falla si falta alguna página legal o no está publicada.

    Si la base no responde o no está migrada, también falla: sin comprobarlo, no se sabe
    si el pie y los formularios enlazan a una política que existe.
    """
    try:
        publicadas = set(
            Page.objects.published().filter(slug__in=LEGAL_PAGES).values_list("slug", flat=True)
        )
    except DatabaseError as error:
        return [
            Error(
                f"No se pudieron comprobar las páginas legales: {error}",
                hint="Migra la base antes de `check --deploy`.",
                id="content.E002",
            )
        ]
    return [
        Error(
            f"La página legal «{slug}» falta o no está publicada.",
            hint=(
                "El pie de todas las páginas y los formularios enlazan a ella. Si falta, créala "
                f"con su texto vigente: {_shell(CREATE_LEGAL_PAGES)}. Si existe sin publicar, "
                f"publícala con {_shell(publish_legal_page(slug))}: el panel no deja cambiar el "
                "estado de una página legal."
            ),
            id="content.E001",
        )
        for slug in LEGAL_PAGES
        if slug not in publicadas
    ]
