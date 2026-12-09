"""El perfil del sitio (`SiteProfile`): una sola fila, que se carga sin duplicarse y no se borra.
Si la tabla está vacía, la primera página que lo pide la crea, y firma con el nombre fijo."""

import pytest
from django.conf import settings
from django.urls import reverse

from apps.showcase.models import SiteProfile
from tests.factories import soup

pytestmark = pytest.mark.django_db


def test_load_is_idempotent_singleton():
    a = SiteProfile.load()
    b = SiteProfile.load()
    assert a.pk == b.pk == 1
    assert SiteProfile.objects.count() == 1


def test_save_forces_single_row():
    SiteProfile.load()
    other = SiteProfile(name="Otro")
    other.save()
    assert other.pk == 1
    assert SiteProfile.objects.count() == 1
    assert SiteProfile.objects.get().name == "Otro"


def test_delete_is_noop():
    profile = SiteProfile.load()
    profile.delete()
    assert SiteProfile.objects.filter(pk=1).exists()


def test_context_processor_never_none_even_on_empty_db(client):
    """Aunque no exista la fila (el `delete` de un QuerySet no pasa por el del modelo), la portada
    se pinta: el perfil que pide la crea, con el nombre fijo."""
    SiteProfile.objects.all().delete()
    assert SiteProfile.objects.count() == 0  # control: la tabla quedó vacía
    portada = soup(client, reverse("site:home"))
    assert portada.select_one("h1 .sr-only").get_text() == settings.SITE_NAME
    assert SiteProfile.objects.count() == 1
