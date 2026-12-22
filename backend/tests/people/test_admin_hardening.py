"""Endurecimiento del panel editorial: sus permisos componen con los de Django.

Retirar un permiso de modelo surte efecto aunque la cuenta siga en su grupo, un rol bajo no
enumera cuentas ajenas, y el despliegue no restaura en silencio lo que se ajustó a mano.
"""

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.urls import reverse

from apps.content.models import Article
from apps.media.models import MediaAsset
from tests.factories import admin_form_fields, image_bytes, make_article, make_image, soup

pytestmark = pytest.mark.django_db
User = get_user_model()


def _permission(dotted):
    app_label, codename = dotted.split(".")
    return Permission.objects.get(content_type__app_label=app_label, codename=codename)


def _reloaded(user):
    return User.objects.get(pk=user.pk)  # vacía la caché de permisos


def _save_article(client, article, **changes):
    """Manda el formulario del texto en el panel con sus valores y los cambios: la respuesta."""
    url = reverse("admin:content_article_change", args=[article.pk])
    data = admin_form_fields(client.get(url).content, "article_form")
    return client.post(url, {**data, **changes})


def _delete_article(client, article):
    """Confirma el borrado del texto en el panel: la respuesta."""
    return client.post(reverse("admin:content_article_delete", args=[article.pk]), {"post": "yes"})


# ── uploaded_by no es editable ni enumera cuentas ─────────


def test_uploaded_by_no_se_elige_en_la_ficha(client, autor):
    """La ficha de un recurso no ofrece elegir quién lo subió: el campo sería un desplegable con
    todas las cuentas del sistema, que le enumeraría a una autora los nombres de usuario del equipo
    y le dejaría atribuir una subida a otra persona."""
    client.force_login(autor)
    form = soup(client, reverse("admin:media_mediaasset_add")).select_one("form#mediaasset_form")
    # Control: la ficha que se mira es la del recurso, con sus campos.
    assert form.select("[name='alt_text']")
    assert not form.select("[name='uploaded_by']")


def test_uploaded_by_se_asigna_solo_a_quien_sube(client, autor):
    """Lo que una autora sube desde el panel queda a su nombre sin que nadie lo elija: como la ficha
    no tiene ese campo, lo asigna el guardado, y si no lo hiciera no se sabría quién subió cada
    recurso."""
    client.force_login(autor)
    photo = SimpleUploadedFile("ensayo.jpg", image_bytes(), content_type="image/jpeg")
    response = client.post(
        reverse("admin:media_mediaasset_add"),
        {"file": photo, "alt_text": "Foto del ensayo", "caption": "", "credit": ""},
    )
    assert response.status_code == 302
    assert MediaAsset.objects.get(alt_text="Foto del ensayo").uploaded_by == autor


def test_no_se_reasigna_la_autoria_existente(client, autor, editor):
    """Cuando la editora corrige un recurso que subió una autora, la subida sigue a nombre de la
    autora: si el guardado la reasignara a quien edita, se perdería quién subió cada imagen."""
    asset = make_image("ensayo", alt="Foto del ensayo")
    MediaAsset.objects.filter(pk=asset.pk).update(uploaded_by=autor)
    client.force_login(editor)
    response = client.post(
        reverse("admin:media_mediaasset_change", args=[asset.pk]),
        {"alt_text": "Foto del ensayo, corregida", "caption": "", "credit": ""},
    )
    assert response.status_code == 302
    asset.refresh_from_db()
    assert asset.alt_text == "Foto del ensayo, corregida"  # control: la editora la guardó
    assert asset.uploaded_by == autor


# ── Los permisos del panel COMPONEN con los de Django ─────


def test_revocar_el_permiso_de_modelo_surte_efecto(client, groups, editor):
    """Cambiar y borrar un texto en el panel miran el permiso de modelo, no solo el grupo:
    retirarle al grupo editor `content.change_article` y `content.delete_article` basta, aunque
    el editor siga en él."""
    art = make_article(title="A", owner=editor)
    delete_page = reverse("admin:content_article_delete", args=[art.pk])
    client.force_login(editor)
    # Control: con los permisos del grupo, el editor cambia el texto y llega a borrarlo.
    assert _save_article(client, art, title="Cambiado").status_code == 302
    assert client.get(delete_page).status_code == 200
    groups["editor"].permissions.remove(
        _permission("content.change_article"), _permission("content.delete_article")
    )
    assert _save_article(client, art, title="Cambiado otra vez").status_code == 403
    assert _delete_article(client, art).status_code == 403
    art.refresh_from_db()
    assert art.title == "Cambiado"


def test_an_editor_changes_and_deletes_a_text_that_is_not_theirs(client, editor):
    """La composición no puede romper el caso normal."""
    art = make_article(title="B")
    client.force_login(editor)
    assert _save_article(client, art, title="B corregido").status_code == 302
    assert Article.objects.get(pk=art.pk).title == "B corregido"
    assert _delete_article(client, art).status_code == 302
    assert not Article.objects.filter(pk=art.pk).exists()


def test_un_autor_con_permiso_no_puede_borrar(client, autor):
    """El borrado sigue reservado a editores aunque tenga el permiso de modelo."""
    autor.user_permissions.add(_permission("content.delete_article"))
    # Control: el permiso de modelo lo tiene.
    assert _reloaded(autor).has_perm("content.delete_article")
    art = make_article(title="C", owner=autor)
    client.force_login(autor)
    assert _delete_article(client, art).status_code == 403
    assert Article.objects.filter(pk=art.pk).exists()


# ── setup_groups no revierte ajustes manuales ─────────────


def test_setup_groups_no_restaura_un_permiso_retirado_a_mano():
    """release.sh lo ejecuta en CADA despliegue: con `.set()`, un permiso retirado tras un
    incidente reaparecería en el siguiente, en silencio."""
    call_command("setup_groups", verbosity=0)
    editor = Group.objects.get(name="editor")
    perm = Permission.objects.get(
        content_type__app_label="submissions", codename="delete_submission"
    )
    editor.permissions.remove(perm)

    call_command("setup_groups", verbosity=0)  # simula el siguiente despliegue

    # Control: el resto de lo que da la matriz sigue en el grupo.
    assert editor.permissions.filter(codename="view_submission").exists()
    assert perm not in editor.permissions.all(), "el despliegue restauró el permiso retirado"


def test_setup_groups_seeds_the_permissions_of_every_role():
    """`setup_groups`, que corre en cada release, deja los tres grupos (admin, editor y autor)
    creados y con permisos: sin él, en un despliegue nuevo las cuentas de esos grupos no tendrían
    ningún permiso en el panel."""
    call_command("setup_groups", verbosity=0)
    for nombre in ["admin", "editor", "autor"]:
        assert Group.objects.get(name=nombre).permissions.exists()


def test_reset_explicito_si_reemplaza():
    """La vía destructiva sigue disponible, pero hay que pedirla."""
    call_command("setup_groups", verbosity=0)
    editor = Group.objects.get(name="editor")
    ajeno = Permission.objects.filter(content_type__app_label="auth").first()
    editor.permissions.add(ajeno)

    call_command("setup_groups", "--reset", verbosity=0)

    # Control: el reinicio deja en el grupo lo que da la matriz.
    assert editor.permissions.filter(codename="change_article").exists()
    assert ajeno not in editor.permissions.all()
