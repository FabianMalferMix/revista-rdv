"""Las páginas legales se sirven al público y no se rompen desde el panel.

El pie de todas las páginas y el consentimiento del boletín y de los envíos enlazan a
`privacidad`, `cookies` y `terminos`, que cualquiera puede leer; la de privacidad cita las leyes
19.628 y 21.719, y ella y la de cookies nombran cada plataforma de la que el sitio carga un
reproductor de video. Desde el panel, la editora puede corregir su título y su texto (los
revisará un abogado), pero no cambiarles el slug, despublicarlas ni borrarlas, tampoco con la
acción en bloque. Cada caso lleva su control: una página corriente sí se despublica y se borra.
"""

import pytest
from bs4 import BeautifulSoup
from django.contrib.admin.helpers import ACTION_CHECKBOX_NAME
from django.core.checks import run_checks
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import Client
from django.urls import reverse

from apps.content.checks import CREATE_LEGAL_PAGES, publish_legal_page
from apps.content.models import LEGAL_PAGES, Page, PublishStatus
from config.content_policy import EMBED_PROVIDERS

pytestmark = pytest.mark.django_db


@pytest.fixture
def panel(client, editor, legal_pages):
    client.force_login(editor)
    return client


@pytest.fixture
def corriente():
    return Page.objects.create(
        slug="quienes-somos", title="Quiénes somos", body="<p>Somos</p>", status="published"
    )


def _formulario(panel, pagina):
    respuesta = panel.get(reverse("admin:content_page_change", args=[pagina.pk]))
    assert respuesta.status_code == 200
    return BeautifulSoup(respuesta.content, "html.parser").select_one("form#page_form")


def _guardar(panel, pagina, **cambios):
    datos = {
        "slug": pagina.slug,
        "title": pagina.title,
        "body": pagina.body,
        "status": pagina.status,
        "seo_title": "",
        "seo_description": "",
        **cambios,
    }
    return panel.post(reverse("admin:content_page_change", args=[pagina.pk]), datos)


@pytest.mark.parametrize("slug", LEGAL_PAGES)
def test_legal_page_form_keeps_text_editable_and_locks_slug_and_status(panel, slug):
    """En la ficha de cada página legal, la editora corrige el título y el texto, pero no encuentra
    campos para la dirección ni el estado, y el aviso «Página legal» le dice por qué: con ellos
    podría dejar en 404 la política a la que enlazan el pie y los consentimientos."""
    formulario = _formulario(panel, Page.objects.get(slug=slug))
    assert formulario.select_one('[name="title"]') is not None
    assert formulario.select_one('[name="body"]') is not None
    assert formulario.select_one('[name="slug"]') is None
    assert formulario.select_one('[name="status"]') is None
    assert "Página legal" in formulario.get_text()


def test_ordinary_page_form_offers_slug_and_status(panel, corriente):
    """Control de la anterior: una página corriente ofrece su estado y no lleva el aviso «Página
    legal», y la que nunca se publicó ofrece también su dirección. Sin él, la anterior pasaría igual
    con un formulario que no ofreciera esos campos a nadie."""
    # El candado de las legales no alcanza a una página corriente: su estado se edita. Su
    # dirección queda fija desde que se publica, como la de toda pieza que se publicó.
    formulario = _formulario(panel, corriente)
    assert formulario.select_one('[name="slug"]') is None
    assert formulario.select_one('[name="status"]') is not None
    assert "Página legal" not in formulario.get_text()
    # Una que nunca se publicó ofrece también la dirección.
    borrador = Page.objects.create(slug="bases", title="Bases", body="<p>Bases</p>")
    assert _formulario(panel, borrador).select_one('[name="slug"]') is not None


@pytest.mark.parametrize("slug", LEGAL_PAGES)
def test_editor_cannot_unpublish_or_rename_a_legal_page(panel, slug):
    """Aunque el POST traiga otra dirección y el estado «borrador», la página legal se guarda con el
    título nuevo y sigue publicada en su dirección: un formulario manipulado no deja sin política
    los enlaces del pie y de los consentimientos."""
    pagina = Page.objects.get(slug=slug)
    respuesta = _guardar(panel, pagina, title="Título revisado", status="draft", slug="otra")
    assert respuesta.status_code == 302
    pagina.refresh_from_db()
    assert pagina.title == "Título revisado"
    assert (pagina.slug, pagina.status) == (slug, PublishStatus.PUBLISHED)
    assert panel.get(reverse("content:page_detail", args=[slug])).status_code == 200


def test_editor_can_unpublish_an_ordinary_page(panel, corriente):
    """Control: una página corriente sí se despublica desde su ficha. Sin él, la prueba de las
    legales pasaría también si el panel no dejara despublicar ninguna página."""
    assert _guardar(panel, corriente, status="draft").status_code == 302
    corriente.refresh_from_db()
    assert corriente.status == PublishStatus.DRAFT


@pytest.mark.parametrize("slug", LEGAL_PAGES)
def test_editor_cannot_delete_a_legal_page(panel, slug):
    """Ninguna página legal se borra desde el panel: su confirmación y el POST responden 403 y su
    ficha no ofrece el enlace para borrarla. Si se pudiera, el pie y los consentimientos del boletín
    y de los envíos enlazarían a un 404."""
    pagina = Page.objects.get(slug=slug)
    url = reverse("admin:content_page_delete", args=[pagina.pk])
    assert panel.get(url).status_code == 403
    assert panel.post(url, {"post": "yes"}).status_code == 403
    assert Page.objects.filter(slug=slug).exists()
    formulario = _formulario(panel, pagina)
    assert formulario.select_one('[name="_save"]') is not None  # control: los botones están
    assert formulario.select_one("a.deletelink") is None


def test_editor_can_delete_an_ordinary_page(panel, corriente):
    """Control: una página corriente ofrece el enlace para borrarla y se borra. Sin él, la prueba de
    las legales pasaría también si el panel no dejara borrar ninguna página."""
    assert _formulario(panel, corriente).select_one("a.deletelink") is not None
    url = reverse("admin:content_page_delete", args=[corriente.pk])
    assert panel.post(url, {"post": "yes"}).status_code == 302
    assert not Page.objects.filter(pk=corriente.pk).exists()


def test_bulk_delete_spares_the_legal_pages(panel, corriente):
    """La acción en bloque de eliminar no se salta el candado: con una página legal en la selección
    responde 403 y no borra ninguna legal, y con solo una corriente la borra. Si no, marcar todas
    las páginas y eliminarlas dejaría el pie sin políticas."""
    legales = list(Page.objects.filter(slug__in=LEGAL_PAGES).values_list("pk", flat=True))
    respuesta = panel.post(
        reverse("admin:content_page_changelist"),
        {
            "action": "delete_selected",
            ACTION_CHECKBOX_NAME: [*legales, corriente.pk],
            "post": "yes",
        },
    )
    assert respuesta.status_code == 403
    assert Page.objects.filter(slug__in=LEGAL_PAGES).count() == len(LEGAL_PAGES)
    respuesta = panel.post(
        reverse("admin:content_page_changelist"),
        {"action": "delete_selected", ACTION_CHECKBOX_NAME: [corriente.pk], "post": "yes"},
    )
    assert respuesta.status_code == 302
    assert not Page.objects.filter(pk=corriente.pk).exists()


def test_model_validation_refuses_unpublishing_a_legal_page(legal_pages, corriente):
    """La validación del modelo rechaza despublicar una página legal, y no una corriente: la regla
    no vive solo en la ficha del panel, y otro formulario que valide el modelo tampoco podría dejar
    sin publicar la política."""
    pagina = Page.objects.get(slug="privacidad")
    pagina.status = PublishStatus.DRAFT
    with pytest.raises(ValidationError):
        pagina.full_clean()
    corriente.status = PublishStatus.DRAFT
    corriente.full_clean()


def _legal_page_errors():
    return [e for e in run_checks(include_deployment_checks=True) if e.id == "content.E001"]


def test_deploy_check_passes_with_the_legal_pages_published(legal_pages):
    """Con las páginas legales publicadas, `check --deploy` no da el error de página legal: si lo
    diera, ningún despliegue pasaría el chequeo."""
    assert _legal_page_errors() == []


@pytest.mark.parametrize("slug", LEGAL_PAGES)
def test_deploy_check_fails_if_a_legal_page_is_missing_or_unpublished(legal_pages, slug):
    """`check --deploy` falla, con un error que nombra la página, si una página legal está sin
    publicar o no existe: sin él, pasaría el chequeo un sitio cuyo pie y cuyos consentimientos
    enlazan a una política que da 404."""
    Page.objects.filter(slug=slug).update(status="draft")
    assert [slug in e.msg for e in _legal_page_errors()] == [True]
    Page.objects.filter(slug=slug).delete()
    assert [slug in e.msg for e in _legal_page_errors()] == [True]


@pytest.mark.parametrize("slug", LEGAL_PAGES)
def test_the_commands_in_the_hint_repair_the_legal_page(legal_pages, slug):
    """El aviso de una página legal que falta o no está publicada da las órdenes que la arreglan,
    y esas órdenes funcionan: sin ellas, quien despliega tendría que leer el código para saber qué
    correr, porque el panel no deja cambiar el estado de una página legal."""
    Page.objects.filter(slug=slug).update(status=PublishStatus.DRAFT)
    [error] = _legal_page_errors()
    assert publish_legal_page(slug) in error.hint
    call_command("shell", command=publish_legal_page(slug))
    assert _legal_page_errors() == []

    Page.objects.filter(slug=slug).delete()
    [error] = _legal_page_errors()
    assert CREATE_LEGAL_PAGES in error.hint
    call_command("shell", command=CREATE_LEGAL_PAGES)
    assert _legal_page_errors() == []
    assert Page.objects.get(slug=slug).body.strip()


@pytest.mark.parametrize("slug", LEGAL_PAGES)
def test_legal_pages_published(legal_pages, slug):
    """Cualquiera, sin sesión, lee cada página legal: quien se suscribe al boletín o manda un envío
    consiente con lo que dicen, y si no respondieran con la página, consentiría sin poder leerlas.
    Las páginas salen de `LEGAL_PAGES`, así que una legal que se sume también se prueba."""
    response = Client().get(reverse("content:page_detail", args=[slug]))
    assert response.status_code == 200, (
        f"La página legal «{slug}» responde {response.status_code} a quien no tiene sesión: quien "
        "se suscribe al boletín o manda un envío consentiría sin poder leerla. Las páginas de "
        "LEGAL_PAGES salen de apps/content/legal.py, cuyo create_pages las crea publicadas (lo usan "
        "las migraciones y el fixture legal_pages): que esté ahí, con su texto, y que "
        "content:page_detail la sirva sin sesión."
    )


def test_privacy_page_cites_ley_21719(client, legal_pages):
    """La política de privacidad que se sirve cita la Ley 19.628 y la 21.719, que la moderniza: le
    dice a quien entrega sus datos bajo qué leyes se tratan, y sin la segunda citaría solo una ley
    ya reformada."""
    # La política de privacidad cita la Ley 21.719, además de la 19.628.
    resp = client.get(reverse("content:page_detail", args=["privacidad"]))
    assert resp.status_code == 200
    assert b"21.719" in resp.content
    assert b"19.628" in resp.content


@pytest.mark.parametrize("slug", ["cookies", "privacidad"])
def test_the_cookie_and_privacy_policies_name_each_video_platform(client, legal_pages, slug):
    """Las políticas de cookies y de privacidad nombran cada plataforma de `EMBED_PROVIDERS`, cuyo
    reproductor recibe la IP y los datos del navegador de quien lo usa: si se suma una sin
    nombrarla, las políticas callarían adónde van esos datos."""
    # Las plataformas de las que el sitio carga un reproductor salen de EMBED_PROVIDERS: si se
    # suma una, esta prueba pide nombrarla también en las dos políticas.
    resp = client.get(reverse("content:page_detail", args=[slug]))
    assert resp.status_code == 200
    body = BeautifulSoup(resp.content, "html.parser").select_one("article .body").get_text(" ")
    assert [provider.name for provider in EMBED_PROVIDERS if provider.name not in body] == []
