"""El desplegable de acciones ofrece solo lo que el rol puede ejecutar.

A una autora le queda «Enviar a revisión»: las demás transiciones no las puede disparar
contra ninguna pieza ni en ningún estado, y sin el filtro, seleccionar veinte artículos y
pulsar «Publicar» devolvería veinte avisos de rechazo. El filtro es de comodidad; el control
es la guarda de `workflow.perform_transition`, y estas pruebas fijan ese orden para que
quitar el filtro no se lea como abrir un permiso.
"""

import pytest
from django.contrib.admin.sites import AdminSite
from django.core.exceptions import PermissionDenied
from django.test import RequestFactory
from django.urls import reverse

from apps.content import workflow
from apps.content.admin import ArticleAdmin
from apps.content.models import Article, EditorialStatus
from tests.factories import make_article, make_poem, soup

pytestmark = pytest.mark.django_db

# Las que un autor no podrá disparar jamás, sea cual sea la pieza o su estado.
SOLO_EDITOR = {
    f"do_{name}"
    for name, transition in workflow.TRANSITIONS.items()
    if workflow.OWNER not in transition.who
}


def _ofrecidas(client, modelo):
    """Las acciones del desplegable de la lista del panel. Con la lista vacía no hay desplegable:
    la autora tiene que tener una pieza."""
    sopa = soup(client, reverse(f"admin:content_{modelo}_changelist"))
    return {opcion["value"] for opcion in sopa.select('select[name="action"] option[value]')} - {""}


def test_al_autor_solo_le_queda_enviar_a_revision(client, autor):
    """En la lista de textos del panel, el desplegable de acciones de una autora ofrece «Enviar a
    revisión» y ninguna transición reservada a la editora: si las ofreciera, elegir varias piezas y
    «Publicar» le devolvería un aviso de rechazo por cada una."""
    make_article(owner=autor)
    client.force_login(autor)
    acciones = _ofrecidas(client, "article")
    assert "do_submit" in acciones
    assert acciones & SOLO_EDITOR == set()


def test_el_filtro_alcanza_tambien_a_los_poemas(client, autor):
    """Vive en la base compartida: si se declarara por subclase, se olvidaría en una."""
    make_poem(owner=autor)
    client.force_login(autor)
    acciones = _ofrecidas(client, "poem")
    assert "do_submit" in acciones
    assert acciones & SOLO_EDITOR == set()


def test_no_se_lleva_por_delante_las_acciones_que_no_son_transiciones(autor):
    """El filtro retira las transiciones que el rol no puede ejecutar, no las demás acciones:
    una propia, que no pide permiso, se queda.

    Se prueba con una acción propia y no con `delete_selected`, que a una autora se le retira
    por su propio permiso: pide el de borrar, y `has_delete_permission` se lo niega por rol. Y
    sin HTTP, porque el panel registrado no tiene ninguna acción así: se pregunta a una copia
    suya que la añade.
    """

    class ArticleAdminConExtra(ArticleAdmin):
        actions = [*ArticleAdmin.actions, "exportar"]

        def exportar(self, request, queryset):  # pragma: no cover - no se ejecuta
            pass

    peticion = RequestFactory().get(reverse("admin:content_article_changelist"))
    peticion.user = autor
    acciones = set(ArticleAdminConExtra(Article, AdminSite()).get_actions(peticion))
    assert "exportar" in acciones
    assert acciones & SOLO_EDITOR == set()


def test_esconder_la_accion_no_es_lo_que_protege(autor):
    """El control real: aunque se invoque la transición a mano, el servidor la rechaza.

    Si esta prueba se cae, el filtro del desplegable habrá pasado a ser la única defensa
    —que es justo lo que no debe ocurrir—.
    """
    articulo = Article.objects.create(
        title="En revisión", slug="en-revision", owner=autor, status=EditorialStatus.IN_REVIEW
    )
    with pytest.raises(PermissionDenied):
        workflow.perform_transition(articulo, "accept", autor)
    articulo.refresh_from_db()
    assert articulo.status == EditorialStatus.IN_REVIEW
