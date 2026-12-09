"""Un registro tiene su alternativa en texto junto al reproductor.

La transcripción sale plegada justo después del reproductor, y el poema enlazado, como «Leer el
poema →»; el reproductor se nombra con el título del registro. El panel avisa, sin impedirlo,
al guardar un audio publicado sin transcripción ni poema. La ficha del registro y la del poema
que lo enlaza reproducen su archivo en un audio.
"""

import pytest
from bs4 import BeautifulSoup
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone

from apps.content.models import EditorialStatus, Poem
from apps.media.models import Recording
from tests.factories import admin_form_fields, publish

pytestmark = pytest.mark.django_db
TRANSCRIPT = "Primero se presenta el colectivo.\n\nDespués, el poema completo."


def _recording(**fields):
    return Recording.objects.create(
        slug="lectura",
        title="Lectura en la plaza",
        kind=Recording.Kind.AUDIO,
        file=SimpleUploadedFile("lectura.mp3", b"ID3\x04\x00\x00\x00"),
        published=True,
        published_at=timezone.now(),
        **fields,
    )


def _page(client, recording):
    return BeautifulSoup(client.get(recording.get_absolute_url()).content, "html.parser")


def _after(soup, first, then):
    """Si `then` viene después de `first` en el documento."""
    return then in first.find_all_next()


def test_the_transcript_comes_folded_right_after_the_player(client):
    recording = _recording(transcript=TRANSCRIPT, description="Una tarde de agosto.")
    soup = _page(client, recording)
    player, transcript = soup.select_one("audio"), soup.select_one("details.registro-transcripcion")
    assert player["aria-labelledby"] == soup.select_one("h1")["id"] == "registro-titulo"
    assert not transcript.has_attr("open")
    assert transcript.select_one("summary").get_text(strip=True) == "Transcripción"
    assert "Después, el poema completo." in transcript.get_text()
    assert _after(soup, player, transcript)
    assert _after(soup, transcript, soup.find(string="Una tarde de agosto.").parent)


def test_the_linked_poem_is_offered_next_to_the_player(client):
    recording = _recording()
    published = publish(
        Poem.objects.create(slug="umbral", title="Umbral", body="v", recording=recording)
    )
    Poem.objects.create(
        slug="borrador",
        title="Borrador",
        body="v",
        recording=recording,
        status=EditorialStatus.DRAFT,
    )
    soup = _page(client, recording)
    links = [a["href"] for a in soup.select(".registro-poema a")]
    assert links == [published.get_absolute_url()]
    assert soup.select_one(".registro-poema a").get_text(strip=True) == "Leer el poema →"
    assert soup.select_one("details.registro-transcripcion") is None


@pytest.mark.parametrize(("transcript", "warned"), [("", True), (TRANSCRIPT, False)])
def test_the_panel_warns_about_a_published_audio_with_nothing_to_read(
    client, editor, transcript, warned
):
    recording = _recording()
    url = reverse("admin:media_recording_change", args=[recording.pk])
    client.force_login(editor)
    data = {
        **admin_form_fields(client.get(url).content, "recording_form"),
        "published": "on",
        "transcript": transcript,
    }
    page = BeautifulSoup(client.post(url, data, follow=True).content, "html.parser")
    notices = page.select("ul.messagelist li")
    assert ["success"] in [notice["class"] for notice in notices]  # control: se guardó
    warnings = [
        " ".join(notice.get_text().split()) for notice in notices if "warning" in notice["class"]
    ]
    expected = ["“Lectura en la plaza” está publicado sin transcripción ni poema enlazado"]
    assert [warning.split(":")[0] for warning in warnings] == (expected if warned else [])
    assert Recording.objects.get(pk=recording.pk).transcript == transcript


@pytest.mark.parametrize("page", ["registro", "poema"])
def test_the_file_plays_in_an_audio_from_the_checked_view(client, page):
    """El archivo es siempre de audio: las dos fichas lo reproducen en un solo audio, desde la
    vista que mira si el registro es público, no desde su dirección en /media/."""
    recording = _recording()
    poem = publish(
        Poem.objects.create(slug="umbral", title="Umbral", body="v", recording=recording)
    )
    url = {"registro": recording.get_absolute_url(), "poema": poem.get_absolute_url()}[page]
    main = BeautifulSoup(client.get(url).content, "html.parser").select_one("main")
    assert [(tag.name, tag["src"]) for tag in main.select("audio, video")] == [
        ("audio", recording.file_url())
    ]
    assert recording.file_url() != recording.file.url
