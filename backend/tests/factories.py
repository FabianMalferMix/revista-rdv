"""Fábricas de datos y ayudantes compartidos por las pruebas.

Son funciones: cada prueba importa las que usa. Las que crean filas escriben en la base, así que
la prueba que las llama lleva su marca `django_db`.
"""

import itertools
import json
import secrets
from contextlib import contextmanager
from datetime import timedelta
from io import BytesIO

from bs4 import BeautifulSoup
from django.core.files.base import ContentFile
from django.db.models.signals import post_init
from django.test import TestCase
from django.utils import timezone
from PIL import Image
from PIL.TiffImagePlugin import IFDRational

from apps.agenda.models import Event, EventPhoto
from apps.community.models import NewsletterSubscriber
from apps.content.models import Article, Edition, EditorialStatus, Poem
from apps.media.models import MediaAsset, Recording
from apps.showcase.models import Publication
from apps.site.views import SEARCH_PANEL
from apps.submissions.models import Submission

# El número de cada slug: no se repite en todo el proceso, aunque una prueba borre filas (el
# recuento de la tabla sí se repetiría).
_sequence = itertools.count()

# Las cabeceras con que htmx pide el panel de la lupa: HX-Target lleva el id de su destino.
# tests/site/test_search.py comprueba que es el `hx-target` que pinta base.html.
SEARCH_PANEL_HEADERS = {"HX-Request": "true", "HX-Target": SEARCH_PANEL}

# El token de las direcciones que llevan uno, en las pruebas de lo que se redacta en los registros.
# Anodino a propósito (minúsculas y guiones, sin entropía): uno con pinta de credencial haría
# saltar la regla generic-api-key de gitleaks, y cada excepción en su lista blanca es una rendija.
INVENTED_TOKEN = "no-es-una-credencial"


def make_event(**kwargs):
    n = next(_sequence)
    defaults = {
        "slug": f"evento-{n}",
        "title": f"Evento {n}",
        "starts_at": timezone.now() + timedelta(days=7),
        "published": True,
    }
    defaults.update(kwargs)
    return Event.objects.create(**defaults)


def make_photo(event, position=0):
    name = f"foto-{event.slug}-{position}"
    asset = make_image(name, alt=name, size=(40, 25))
    return EventPhoto.objects.create(event=event, asset=asset, position=position)


def image_bytes(fmt="JPEG", size=(30, 40), *, color=(10, 20, 30), gps=False):
    """Los bytes de una imagen real de un solo color, en `fmt` (JPEG, PNG, WEBP, GIF…). Con `gps`,
    lleva en su EXIF la cámara, la fecha y las coordenadas de Santiago, como la foto de un
    teléfono."""
    image = Image.new("RGB", size, color)
    options = {}
    if gps:
        exif = Image.Exif()
        exif[0x010F] = "ACME"  # Make
        exif[0x0110] = "CamaraX"  # Model
        exif[0x0132] = "2026:07:29 12:00:00"  # DateTime
        exif[0x8825] = {  # GPSInfo
            1: "S",
            2: (IFDRational(33), IFDRational(27), IFDRational(0)),
            3: "W",
            4: (IFDRational(70), IFDRational(39), IFDRational(0)),
        }
        options["exif"] = exif
    buffer = BytesIO()
    image.save(buffer, format=fmt, **options)
    return buffer.getvalue()


def make_image(
    name, alt="Imagen", *, size=(30, 40), color=(10, 20, 30), fmt="JPEG", credit="", processed=False
):
    """Un recurso de imagen real, `name` con la extensión de su formato, para retratos, cubiertas y
    logos. Con `processed`, como una subida ya confirmada: la tarea que encola el guardado hace sus
    copias y su color."""
    asset = MediaAsset(alt_text=alt, credit=credit)
    extension = "jpg" if fmt == "JPEG" else fmt.lower()
    content = ContentFile(image_bytes(fmt, size, color=color))
    if not processed:
        asset.file.save(f"{name}.{extension}", content)
        return asset
    with TestCase.captureOnCommitCallbacks(execute=True):
        asset.file.save(f"{name}.{extension}", content)
    asset.refresh_from_db()
    return asset


def make_recording(**kwargs):
    n = next(_sequence)
    defaults = {
        "slug": f"registro-{n}",
        "title": f"Registro {n}",
        "embed_url": "https://www.youtube.com/watch?v=abc123xyz",
        "published": True,
        "published_at": timezone.now(),
    }
    defaults.update(kwargs)
    return Recording.objects.create(**defaults)


def make_publication(**kwargs):
    n = next(_sequence)
    defaults = {"slug": f"pub-{n}", "title": f"Publicación {n}", "published": True, "year": 2023}
    defaults.update(kwargs)
    return Publication.objects.create(**defaults)


def make_pending_subscriber(**fields):
    """Una suscripción al boletín pendiente de confirmar, con el enlace recién enviado. Los tokens
    son al azar, como los reales: la prueba que los necesita los lee de la fila. Escritos en la
    prueba, aparecerían en las líneas de código vecinas que Sentry adjunta a cada marco."""
    defaults = {
        "email": f"alguien-{next(_sequence)}@example.com",
        "token": secrets.token_urlsafe(),
        "confirm_token": secrets.token_urlsafe(),
        "confirm_token_at": timezone.now(),
    }
    defaults.update(fields)
    return NewsletterSubscriber.objects.create(**defaults)


def make_submission(**fields):
    """Una propuesta enviada por el formulario, sin adjunto si la prueba no le da uno."""
    defaults = {
        "author_name": "Ana",
        "author_email": "ana@example.com",
        "type": "resena",
        "title": "Mi propuesta",
        "body": "cuerpo",
    }
    defaults.update(fields)
    return Submission.objects.create(**defaults)


def _dated(fields):
    """Lo publicado, programado o archivado lleva fecha (la restricción de EditorialItem): si la
    prueba no da una, la pieza se publicó ahora o sale mañana."""
    S = EditorialStatus
    if "published_at" not in fields and fields.get("status") in {
        S.PUBLISHED,
        S.ARCHIVED,
        S.SCHEDULED,
    }:
        tomorrow = fields["status"] == S.SCHEDULED
        fields["published_at"] = timezone.now() + timedelta(days=1 if tomorrow else 0)


def make_article(**kwargs):
    """Un artículo, en borrador si la prueba no dice otra cosa: make_article(owner=autor, …)."""
    defaults = {
        "slug": f"articulo-{next(_sequence)}",
        "title": "Título de prueba",
        "body": "palabra " * 250,
        "status": EditorialStatus.DRAFT,
    }
    defaults.update(kwargs)
    _dated(defaults)
    return Article.objects.create(**defaults)


def make_poem(**kwargs):
    """Un poema, en borrador si la prueba no dice otra cosa: make_poem(owner=autor, …)."""
    defaults = {
        "slug": f"poema-{next(_sequence)}",
        "title": "Poema de prueba",
        "body": "Verso uno\n    verso con sangría\n\nVerso final",
        "status": EditorialStatus.DRAFT,
    }
    defaults.update(kwargs)
    _dated(defaults)
    return Poem.objects.create(**defaults)


def make_edition(**kwargs):
    """Un libro, en borrador si la prueba no dice otra cosa, con su publicación del catálogo: una
    nueva y publicada, si la prueba no le da una."""
    defaults = {"status": EditorialStatus.DRAFT}
    defaults.update(kwargs)
    if "publication" not in defaults:
        defaults["publication"] = make_publication()
    _dated(defaults)
    return Edition.objects.create(**defaults)


def make_published_article(**kwargs):
    """Un artículo publicado, con su fecha de publicación: ahora, si la prueba no da otra."""
    kwargs.setdefault("published_at", timezone.now())
    return make_article(status=EditorialStatus.PUBLISHED, **kwargs)


def make_published_poem(**kwargs):
    """Un poema publicado, con su fecha de publicación: ahora, si la prueba no da otra."""
    kwargs.setdefault("published_at", timezone.now())
    return make_poem(status=EditorialStatus.PUBLISHED, **kwargs)


def publish(article):
    """Marca un artículo o poema como publicado (status + published_at)."""
    article.status = EditorialStatus.PUBLISHED
    article.published_at = timezone.now()
    article.save()
    return article


@contextmanager
def instances_built(model):
    """Los objetos de `model` que se construyen dentro del bloque, en una lista que se va llenando:
    en una petición, las filas que traen sus consultas."""
    built = []

    def collect(sender, instance, **kwargs):
        built.append(instance)

    post_init.connect(collect, sender=model, weak=False)
    try:
        yield built
    finally:
        post_init.disconnect(collect, sender=model)


def soup(client, url, **kwargs):
    """La página analizada, como la recibe el navegador. Exige el 200: una página de error no
    es la página que la prueba mira. Los demás argumentos van a `client.get`."""
    response = client.get(url, **kwargs)
    assert response.status_code == 200, f"GET {url}: {response.status_code}"
    return BeautifulSoup(response.content, "html.parser")


def admin_js_catalog(client, page):
    """El catálogo que carga una página del panel para sus guiones, como lo recibe el navegador."""
    script = client.get(page.select_one('script[src$="/jsi18n/"]')["src"]).content.decode()
    start = script.index("const newcatalog = ") + len("const newcatalog = ")
    return json.JSONDecoder().raw_decode(script, start)[0]


def streamed(response):
    """Lo que trae una respuesta servida por partes (un archivo). Leerla entera cierra el archivo, y
    el cliente de pruebas lo cierra sin cortar la base."""
    return b"".join(response.streaming_content)


def admin_form_errors(response):
    """Los errores del formulario del panel y de sus inlines: el mensaje de una prueba que esperaba
    guardar y no pudo."""
    context = response.context
    inlines = [inline.formset for inline in context["inline_admin_formsets"]]
    return (
        f"{context['adminform'].form.errors} "
        f"{[(f.prefix, f.errors, f.non_form_errors()) for f in inlines]}"
    )


def admin_form_fields(html, form_id):
    """Los campos del formulario con sus valores iniciales, como los enviaría el navegador."""
    form = BeautifulSoup(html, "html.parser").select_one(f"form#{form_id}")
    fields = {}
    for field in form.select("input[name], textarea[name], select[name]"):
        name = field["name"]
        if "__prefix__" in name or field.get("type") in ("submit", "file"):
            continue
        if field.name == "select" and field.has_attr("multiple"):
            chosen = [option["value"] for option in field.select("option[selected]")]
            if chosen:  # sin nada elegido, el navegador no manda el campo
                fields[name] = chosen
        elif field.name == "select":
            chosen = field.select_one("option[selected]")
            fields[name] = chosen["value"] if chosen else ""
        elif field.get("type") == "checkbox":
            if field.has_attr("checked"):
                fields[name] = "on"
        else:
            fields[name] = field.get("value", field.text if field.name == "textarea" else "")
    return fields
