"""La migración que deja de audio los registros con archivo, antes de la restricción que lo pide.

Un registro «Video» con archivo pasa a «Audio», tenga o no un enlace, y uno «Video» con solo su
enlace se queda como está (0020). La prueba crea con los modelos de entonces las filas que la
restricción prohibiría, migra y comprueba qué quedó, con el fixture `migrate` de `conftest.py`;
la vuelta atrás quita la restricción y deja los tipos como están.
"""

LINK = "https://www.youtube.com/watch?v=abc123xyz"

# Cada registro: su tipo, su archivo y su enlace antes de migrar, y el tipo que debe quedarle.
ROWS = [
    ("archivo", "video", "recordings/2026/08/archivo.mp3", "", "audio"),
    ("archivo-y-enlace", "video", "recordings/2026/08/otro.mp3", LINK, "audio"),
    ("enlace", "video", "", LINK, "video"),
    ("audio", "audio", "recordings/2026/08/audio.mp3", "", "audio"),
]


def _kinds(apps):
    return dict(apps.get_model("media", "Recording").objects.values_list("slug", "kind"))


def test_a_video_with_a_file_becomes_audio_and_a_linked_video_stays(migrate):
    Recording = migrate("media", "0019_constraint_messages").get_model("media", "Recording")
    for slug, kind, file, embed_url, _ in ROWS:
        Recording.objects.create(slug=slug, title=slug, kind=kind, file=file, embed_url=embed_url)
    expected = {slug: after for slug, *_, after in ROWS}

    assert _kinds(migrate("media", "0020_recording_file_is_audio")) == expected
    assert _kinds(migrate("media", "0019_constraint_messages")) == expected
