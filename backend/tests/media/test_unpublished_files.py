"""Lo despublicado deja de servirse: el audio de un registro solo sale mientras el registro es
público.

Los entrega una vista que comprueba primero si la pieza es pública, y no /media/, que Caddy
sirve sin preguntar: así, despublicar retira el archivo también para quien ya tiene su
dirección, que reparte el feed de pódcast.
"""

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from apps.media.models import Recording
from tests.factories import streamed

pytestmark = pytest.mark.django_db
AUDIO = b"ID3 una lectura en el puerto"


def _recording(published=True):
    return Recording.objects.create(
        slug="lectura",
        title="Lectura",
        kind=Recording.Kind.AUDIO,
        file=SimpleUploadedFile("lectura-en-el-puerto.mp3", AUDIO, content_type="audio/mpeg"),
        published=published,
        published_at=timezone.now(),
    )


def _status(client, url):
    response = client.get(url)
    if response.streaming:
        streamed(response)
    return response.status_code


def test_a_published_recording_serves_its_audio(client):
    """Control de las demás: el audio de un registro publicado se sirve entero, a cualquiera, por la
    dirección que da el registro. Si no se sirviera, los 404 de las otras no probarían que es
    despublicar lo que lo retira."""
    recording = _recording()
    response = client.get(recording.file_url())
    assert response.status_code == 200
    assert streamed(response) == AUDIO


def test_unpublishing_a_recording_stops_serving_its_audio(client):
    """Despublicar un registro retira su audio también de la dirección que ya se repartió, la que
    publica el feed de pódcast: si la siguiera sirviendo, despublicar no lo retiraría de quien ya
    la tiene. Control: publicado, la misma dirección lo sirve."""
    recording = _recording()
    url = recording.file_url()
    assert _status(client, url) == 200
    Recording.objects.filter(pk=recording.pk).update(published=False)
    assert _status(client, url) == 404


def test_the_team_still_hears_an_unpublished_recording(client, editor):
    """El equipo sigue oyendo el audio de un registro sin publicar, como vista previa, con
    `private, no-store`: ninguna caché compartida guarda esa respuesta para servírsela después a
    quien no es del equipo."""
    recording = _recording(published=False)
    client.force_login(editor)
    response = client.get(recording.file_url())
    assert streamed(response) == AUDIO
    assert response["Cache-Control"] == "private, no-store"


def test_a_replaced_file_is_not_served_by_its_old_name(client):
    """Al reemplazar el audio de un registro, la dirección del archivo viejo da 404 y la nueva sirve
    el nuevo: la toma sustituida no sigue al alcance de quien guardó su dirección, que el feed ya
    pudo repartir."""
    recording = _recording()
    old_url = recording.file_url()
    recording.file = SimpleUploadedFile(
        "otra-toma.mp3", b"ID3 otra toma", content_type="audio/mpeg"
    )
    recording.save()
    assert _status(client, old_url) == 404
    assert _status(client, recording.file_url()) == 200


def test_behind_caddy_django_only_names_the_file(client, settings):
    """Tras Caddy, la vista no envía el audio: responde vacía y nombra el archivo en
    X-Accel-Redirect, para que Caddy lo lea del volumen sin ocupar un hilo de gunicorn. La
    comprobación de publicado sigue en Django: despublicado el registro, la dirección da 404 y ya
    no nombra el archivo."""
    settings.PROTECTED_MEDIA_ACCEL = True
    recording = _recording()
    response = client.get(recording.file_url())
    assert response.status_code == 200
    assert response["X-Accel-Redirect"] == f"/{recording.file.name}"
    assert response.content == b""
    Recording.objects.filter(pk=recording.pk).update(published=False)
    hidden = client.get(recording.file_url())
    assert hidden.status_code == 404
    # Caddy sirve el archivo de toda respuesta con X-Accel-Redirect, sea cual sea su código: lo
    # que protege el audio despublicado es que esa cabecera falte.
    assert "X-Accel-Redirect" not in hidden


def test_uploads_get_random_names():
    """El nombre original suele ser el slug: con él, se adivinaría la dirección del archivo."""
    name = _recording().file.name
    assert "lectura" not in name
    assert name.startswith("recordings/") and name.endswith(".mp3")


def test_the_player_and_the_podcast_point_to_the_checked_url(client):
    """El reproductor de la ficha y el feed de pódcast enlazan el audio por la vista que comprueba
    si el registro es público, no por /media/: lo que el feed reparte deja de servirse cuando el
    registro se despublica."""
    recording = _recording()
    assert (
        f'src="{recording.file_url()}"' in client.get(recording.get_absolute_url()).content.decode()
    )
    assert recording.file_url() in client.get("/feed/registros/").content.decode()
