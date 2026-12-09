"""Los registros, en sus páginas y en el pódcast.

Todo enlace de un video de YouTube arma el mismo reproductor; el índice enseña miniaturas y la
ficha reproduce; el pódcast solo lleva audio; la base no guarda un registro sin archivo ni
enlace, ni uno «Video» con archivo, que el panel pide guardar como «Audio»; y un registro
publicado no enseña su evento oculto.
"""

import xml.dom.minidom as minidom
from datetime import timedelta

import pytest
from bs4 import BeautifulSoup
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.urls import reverse
from django.utils import timezone

from apps.agenda.models import Event
from apps.media.models import Recording
from tests.factories import admin_form_fields, make_event, make_image, make_recording, soup

pytestmark = pytest.mark.django_db


# ── Los enlaces de YouTube ───────────────────────────────────

YOUTUBE_ID = "dQw4w9WgXcQ"

# El mismo video, enlazado como lo dan la barra de direcciones, el botón de compartir, el código
# para insertar, un corto o un directo. El `si` de compartir y el `app` llevan valores que también
# pasarían por un identificador: si el patrón se quedara con uno, el reproductor sería otro.
YOUTUBE_VIDEO_LINKS = [
    f"https://www.youtube.com/watch?v={YOUTUBE_ID}",
    f"https://youtu.be/{YOUTUBE_ID}?si=Xk3pQ9aB2cLm7NvR",
    f"https://www.youtube.com/watch?si=Xk3pQ9aB2cLm7NvR&v={YOUTUBE_ID}",
    f"https://m.youtube.com/watch?app=desktop&feature=share&v={YOUTUBE_ID}&t=42s",
    f"https://www.youtube.com/shorts/{YOUTUBE_ID}?feature=share",
    f"https://www.youtube.com/live/{YOUTUBE_ID}?si=Xk3pQ9aB2cLm7NvR",
    f"https://www.youtube.com/embed/{YOUTUBE_ID}?start=10",
    f"https://www.youtube-nocookie.com/embed/{YOUTUBE_ID}",
]

# Enlaces de YouTube que no son de un video: un canal, su directo, una lista y los códigos para
# insertar una lista o el directo de un canal.
YOUTUBE_OTHER_LINKS = [
    "https://www.youtube.com/@canal-de-poesia",
    "https://www.youtube.com/@canal-de-poesia/live",
    "https://www.youtube.com/playlist?list=PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG",
    "https://www.youtube.com/watch?list=PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG&index=2",
    "https://www.youtube.com/embed/videoseries?list=PLx0sYbCqOb8TBPRdmBHs5Iftvv9TPboYG",
    "https://www.youtube.com/embed/live_stream?channel=UCx0sYbCqOb8TBPRdmBHs5If",
]


def _recording_page(client, link):
    response = client.get(make_recording(embed_url=link).get_absolute_url())
    return BeautifulSoup(response.content, "html.parser")


def _button(page):
    """El botón que abre el enlace en el sitio del proveedor."""
    return page.find("a", string="Ver / escuchar ↗")


@pytest.mark.parametrize("link", YOUTUBE_VIDEO_LINKS)
def test_every_youtube_video_link_gets_the_same_player(client, link):
    """Cualquier enlace de un video de YouTube arma en la ficha el reproductor de
    youtube-nocookie.com con el identificador del video, y no el botón que lleva a YouTube."""
    page = _recording_page(client, link)
    player = page.select_one("[data-embed-src]")
    assert player is not None, "la ficha no arma el reproductor"
    assert player["data-embed-src"] == f"https://www.youtube-nocookie.com/embed/{YOUTUBE_ID}"
    assert _button(page) is None


@pytest.mark.parametrize("link", YOUTUBE_OTHER_LINKS)
def test_a_youtube_link_that_is_not_a_video_gets_the_button(client, link):
    """Un enlace de YouTube que no es de un video no arma reproductor: la ficha lleva el botón
    que lo abre en YouTube."""
    page = _recording_page(client, link)
    assert page.select_one("[data-embed-src]") is None
    button = _button(page)
    assert button is not None, "la ficha no lleva el botón"
    assert button["href"] == link


# ── Vistas públicas ──────────────────────────────────────────


def test_el_indice_ensena_miniaturas_y_no_reproductores(client):
    """El índice enseña y la ficha reproduce: cada registro es una miniatura con su título que
    lleva a la ficha, y en el índice no hay nada que conecte con YouTube o Vimeo, ni siquiera a
    la espera de un clic."""
    video = make_recording(slug="video", title="Registro En Video")
    audio = make_recording(
        slug="audio",
        title="Registro En Audio",
        kind=Recording.Kind.AUDIO,
        embed_url="",
        file=SimpleUploadedFile("lectura.mp3", b"ID3-fake-bytes"),
    )
    resp = client.get(reverse("media:recording_index"))
    html = resp.content.decode()
    for resto in ("player-frame", "player-consent", "embed-play", "data-embed-src", "<iframe"):
        assert resto not in html, f"el índice emite «{resto}»"
    assert "<audio" not in html and "<video" not in html
    assert "abc123xyz" not in html, "el identificador del video no debe viajar en el índice"

    tarjetas = BeautifulSoup(html, "html.parser").select("li.recording-card")
    assert len(tarjetas) == 2
    assert all(t.select_one(".rec-miniatura") for t in tarjetas)
    enlaces = {t.select_one("h2 a")["href"] for t in tarjetas}
    assert enlaces == {video.get_absolute_url(), audio.get_absolute_url()}
    # Un solo enlace por tarjeta hacia la ficha: la tarjeta entera lo extiende por CSS.
    for tarjeta in tarjetas:
        assert len(tarjeta.select("a")) == 1


def test_la_miniatura_usa_el_cartel_y_sin_cartel_lleva_el_titulo(client):
    """La miniatura enseña el cartel y, sin cartel, lleva el título: una placa azul vacía no
    dice qué registro es."""
    cartel = make_image("cartel", alt="Cartel del recital", size=(64, 36))
    make_recording(slug="con-cartel", title="Con Cartel", poster=cartel, position=0)
    make_recording(slug="sin-cartel", title="Sin Cartel", position=1)

    sopa = BeautifulSoup(client.get(reverse("media:recording_index")).content, "html.parser")
    con, sin = sopa.select("li.recording-card")
    assert con.select_one(".rec-miniatura img")["alt"] == "Cartel del recital"
    assert con.select_one(".rec-caratula") is None
    placa = sin.select_one(".rec-miniatura .rec-caratula")
    assert placa.select_one(".rec-caratula-titulo").get_text() == "Sin Cartel"
    assert placa.select_one(".rotulo").get_text().startswith("Video"), "la carátula dice qué es"
    assert placa["aria-hidden"] == "true", "el título ya se lee en el encabezado de la tarjeta"
    assert sin.select_one("img") is None


def test_the_event_is_a_link_of_its_own_on_the_card(client):
    evento = Event.objects.create(
        slug="origen",
        title="Recital Origen",
        starts_at=timezone.now() - timedelta(days=1),
        published=True,
    )
    registro = make_recording(slug="con-evento", title="Con Evento", event=evento)
    tarjeta = BeautifulSoup(
        client.get(reverse("media:recording_index")).content, "html.parser"
    ).select_one("li.recording-card")
    assert [a["href"] for a in tarjeta.select("a")] == [
        registro.get_absolute_url(),
        evento.get_absolute_url(),
    ]


def test_recording_detail_renders_player_and_event(client):
    event = Event.objects.create(
        slug="evento-registro",
        title="Recital Origen",
        starts_at=timezone.now() - timedelta(days=1),
        published=True,
    )
    rec = make_recording(slug="con-evento", title="Con Evento", event=event)
    resp = client.get(reverse("media:recording_detail", args=[rec.slug]))
    assert b"player-frame" in resp.content
    assert b"player-consent" in resp.content, "la ficha es donde se reproduce"
    assert b"Recital Origen" in resp.content


# ── Feed podcast ─────────────────────────────────────────────


def test_podcast_feed_only_audio_with_enclosure(client):
    audio = make_recording(
        slug="audio-pod",
        title="Lectura En Audio",
        kind=Recording.Kind.AUDIO,
        embed_url="",
        file=SimpleUploadedFile("lectura.mp3", b"ID3-fake-bytes"),
    )
    make_recording(slug="video-pod", title="Video No Podcast", kind=Recording.Kind.VIDEO)
    resp = client.get(reverse("recordings_feed"))
    assert resp.status_code == 200
    content = resp.content.decode()
    assert "Lectura En Audio" in content
    assert "Video No Podcast" not in content
    assert "<enclosure" in content
    assert "audio/mpeg" in content
    assert audio.get_absolute_url() in content


# ── Integridad: fuente obligatoria (archivo O embed) a nivel de BD ──────────


def test_recording_db_requires_file_or_embed():
    # Sin file ni embed viola el CheckConstraint aunque no se invoque clean()
    # (p. ej. Recording.objects.create directo).
    with pytest.raises(IntegrityError), transaction.atomic():
        Recording.objects.create(slug="sin-fuente", title="Sin fuente")


def test_recording_with_file_only_is_valid(client):
    """Con el archivo y sin enlace, la base lo guarda (el control de la anterior) y su ficha lo
    reproduce."""
    r = make_recording(
        slug="solo-archivo",
        kind=Recording.Kind.AUDIO,
        embed_url="",
        file=SimpleUploadedFile("registro.mp3", b"audio-bytes"),
    )
    player = soup(client, r.get_absolute_url()).select_one(".player-audio audio")
    assert player["src"] == r.file_url()


def _audio_file():
    return SimpleUploadedFile("lectura.mp3", b"ID3\x04\x00\x00\x00")


@pytest.mark.parametrize(
    "embed_url", ["", "https://vimeo.com/76979871"], ids=["sin-enlace", "con-enlace"]
)
def test_the_database_keeps_no_video_with_a_file(embed_url):
    """El archivo solo puede ser de audio: la base no guarda un registro «Video» con archivo,
    tampoco si además tiene un enlace, y el mismo registro como «Audio» lo guarda (el
    control)."""
    with pytest.raises(IntegrityError, match="recording_file_is_audio"), transaction.atomic():
        make_recording(
            slug="con-archivo", kind=Recording.Kind.VIDEO, embed_url=embed_url, file=_audio_file()
        )
    make_recording(
        slug="con-archivo", kind=Recording.Kind.AUDIO, embed_url=embed_url, file=_audio_file()
    )
    assert Recording.objects.get(slug="con-archivo").kind == Recording.Kind.AUDIO


def test_the_panel_says_a_file_is_audio_and_saves_it_as_audio(client, editor):
    """El panel no guarda un registro «Video» con archivo y dice por qué, una sola vez; el mismo
    registro como «Audio» se guarda."""
    url = reverse("admin:media_recording_add")
    client.force_login(editor)
    data = {
        **admin_form_fields(client.get(url).content, "recording_form"),
        "title": "Lectura en el patio",
        "slug": "lectura-en-el-patio",
        "kind": Recording.Kind.VIDEO,
    }
    page = BeautifulSoup(client.post(url, {**data, "file": _audio_file()}).content, "html.parser")
    assert [" ".join(li.get_text().split()) for li in page.select(".errorlist li")] == [
        "Un archivo solo puede ser de audio: elige el tipo «Audio». Un video se publica con su "
        "enlace para incrustar."
    ]
    assert not Recording.objects.exists()
    data["kind"] = Recording.Kind.AUDIO
    response = client.post(url, {**data, "file": _audio_file()})
    assert response.status_code == 302
    saved = Recording.objects.get(slug="lectura-en-el-patio")
    assert (saved.kind, saved.file.name.endswith(".mp3")) == (Recording.Kind.AUDIO, True)


def test_podcast_feed_emits_itunes_namespace(client):
    make_recording(slug="audio-1", kind=Recording.Kind.AUDIO)
    resp = client.get(reverse("recordings_feed"))
    assert resp.status_code == 200
    body = resp.content
    minidom.parseString(body)  # XML válido
    assert b'xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd"' in body
    assert b"<itunes:author>" in body
    assert b"<itunes:category" in body
    assert b"<itunes:explicit>false</itunes:explicit>" in body


@pytest.mark.parametrize("publicado", [False, True])
def test_un_registro_publicado_no_ensena_su_evento_oculto(client, publicado):
    """Un recital cancelado o privado se despublica, pero su registro destacado sigue público:
    ni la portada, ni el índice, ni la ficha, ni los feeds, ni el sitemap pueden enseñar el
    título, la sala o la ciudad del evento. Con el evento publicado, sí (el control positivo)."""
    evento = make_event(
        title="Recital-marcador",
        venue_name="Sala-marcador",
        city="Ciudad-marcador",
        starts_at=timezone.now() - timezone.timedelta(days=3),
        published=publicado,
    )
    make_recording(slug="con-evento", title="Registro con evento", featured=True, event=evento)
    paginas = [
        reverse("site:home"),
        reverse("media:recording_index"),
        reverse("media:recording_detail", args=["con-evento"]),
        reverse("recordings_feed"),
        reverse("feed"),
        "/sitemap.xml",
    ]
    textos = [client.get(url).content.decode() for url in paginas]
    marcadores = ("Recital-marcador", "Sala-marcador", "Ciudad-marcador")
    vistos = {m for m in marcadores for texto in textos if m in texto}
    assert vistos == (set(marcadores) if publicado else set())
