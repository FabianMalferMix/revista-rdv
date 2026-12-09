"""La agenda, la trayectoria y la galería del colectivo.

La agenda enseña lo anunciado y publicado; sin fechas, lo dice, enseña las tres últimas
actividades y ofrece escribir al mismo correo del pie. La trayectoria reúne por año, el de la
hora local, las actividades hechas, los hitos y las publicaciones con su editorial. La galería
enseña cada álbum con fotos en una hoja de hasta tres, con el texto alternativo solo en la
primera, sin una consulta más por álbum ni traer las fotos que no enseña. `stats` cuenta lo que
nombra cada página (festivales y ferias, juntos o por separado).
"""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.agenda.models import Event, EventPhoto, Milestone
from apps.agenda.services import cronologia
from apps.reviews.models import Publisher
from apps.showcase.models import SiteProfile
from tests.factories import instances_built, make_event, make_photo, make_publication, soup

pytestmark = pytest.mark.django_db

SANTIAGO = ZoneInfo("America/Santiago")


def _items(page, selector):
    """Los textos de una lista de la página, con los espacios de la plantilla normalizados."""
    return {" ".join(item.get_text().split()) for item in page.select(selector)}


def test_agenda_lists_upcoming_published_only(client):
    upcoming = make_event(slug="proximo", title="Evento Próximo")
    make_event(slug="pasado", title="Evento Pasado", starts_at=timezone.now() - timedelta(days=3))
    make_event(slug="oculto", title="Evento Oculto", published=False)
    resp = client.get(reverse("agenda:agenda"))
    assert resp.status_code == 200
    assert b"Evento Pr\xc3\xb3ximo" in resp.content
    assert b"Evento Pasado" not in resp.content
    assert b"Evento Oculto" not in resp.content
    assert b"Sin fechas anunciadas" not in resp.content
    assert upcoming.get_absolute_url().encode() in resp.content


def test_trayectoria_groups_past_events_and_milestones(client):
    past = make_event(
        slug="realizado", title="Recital Realizado", starts_at=timezone.now() - timedelta(days=10)
    )
    make_event(slug="futuro", title="Evento Futuro")
    Milestone.objects.create(year=2019, title="Fundación del grupo")
    resp = client.get(reverse("agenda:trayectoria"))
    assert resp.status_code == 200
    assert b"Recital Realizado" in resp.content
    assert b"Evento Futuro" not in resp.content
    assert b"Fundaci\xc3\xb3n del grupo" in resp.content
    assert str(past.starts_at.year).encode() in resp.content


def test_trayectoria_includes_publications_by_year(client):
    make_publication(slug="hist", title="Plaquette Histórica", year=2021)
    page = soup(client, reverse("agenda:trayectoria"))
    assert "Plaquette Histórica" in page.select_one("#anio-2021").get_text()
    assert "1 publicación" in _items(page, ".stats-strip li")


def test_el_anio_de_un_evento_es_el_de_su_hora_local(client):
    """Un recital del 31 de diciembre a las 22:00 en Santiago ya es 1 de enero en UTC: va
    en el año que termina, el que enseña su fecha, y su ficha lleva a ese año."""
    noche = datetime(2025, 12, 31, 22, tzinfo=SANTIAGO)
    evento = make_event(slug="fin-de-anio", title="Fin de año", starts_at=noche)
    # Leído de la base, como en la página, viene en UTC: ahí ya es el año siguiente.
    evento = Event.objects.get(pk=evento.pk)
    assert evento.starts_at.year == 2026
    assert [bloque["year"] for bloque in cronologia([evento])] == [2025]
    assert "#anio-2025" in client.get(evento.get_absolute_url()).content.decode()


def test_gallery_lists_only_events_with_photos(client):
    with_photos = make_event(slug="con-fotos", title="Evento Con Fotos")
    make_photo(with_photos)
    make_event(slug="sin-fotos", title="Evento Sin Fotos")
    resp = client.get(reverse("agenda:gallery"))
    assert b"Evento Con Fotos" in resp.content
    assert b"Evento Sin Fotos" not in resp.content


def test_each_page_counts_festivals_and_fairs_as_it_names_them(client):
    """Con cinco actividades hechas, dos festivales y una feria entre ellas, la trayectoria
    cuenta juntos los festivales y las ferias, y el dossier, cada uno con su nombre: son cuentas
    distintas para que una no pase por la otra. Las dos páginas cuentan las cinco."""
    for days, kind in [(10, "recital"), (20, "taller"), (30, "festival"), (35, "festival")]:
        make_event(type=kind, starts_at=timezone.now() - timedelta(days=days))
    make_event(type="feria", starts_at=timezone.now() - timedelta(days=40))
    tira = _items(soup(client, reverse("agenda:trayectoria")), ".stats-strip li")
    assert {"5 eventos realizados", "3 festivales/ferias"} <= tira, tira
    cifras = _items(soup(client, reverse("showcase:dossier")), ".dossier-cifras li")
    assert {"5 actividades", "2 festivales", "1 feria"} <= cifras, cifras


# ── Agenda sin fechas ───────────────────────────────────────────────────────


def test_la_agenda_vacia_ensena_lo_ultimo_y_como_contactar(client):
    """Sin fechas anunciadas, la página lo dice, ofrece escribir al colectivo y ver su dossier,
    y enseña las tres últimas actividades: prueba de que el colectivo está activo. Adónde
    escribe «Escríbenos», en la prueba siguiente."""
    perfil = SiteProfile.load()
    perfil.general_email = "colectivo@example.com"
    perfil.save()
    for i in range(4):
        make_event(
            title=f"Lectura hecha {i}",
            starts_at=timezone.now() - timedelta(days=10 + i),
            registration_url="https://example.com/entradas",
        )
    page = soup(client, reverse("agenda:agenda"))

    vacio = page.select_one(".vacio")
    assert vacio.select_one(".vacio-titulo").get_text() == "Sin fechas anunciadas por ahora."
    assert [a.get_text() for a in vacio.select(".vacio-acciones a")] == [
        "Escríbenos",
        "Ver el dossier",
    ]
    cards = page.select(".event-card")
    assert [card.h2.get_text() for card in cards] == [f"Lectura hecha {i}" for i in range(3)]
    # Una actividad ya realizada no ofrece entradas; una por venir, sí (control).
    assert [card.select("a.btn") for card in cards] == [[], [], []]
    make_event(title="Lectura por venir", registration_url="https://example.com/entradas")
    (upcoming,) = soup(client, reverse("agenda:agenda")).select(".event-card")
    assert [a.get_text() for a in upcoming.select("a.btn")] == ["Inscripción / entradas ↗"]


@pytest.mark.parametrize(
    "booking, general, contact",
    [
        ("gestion@example.com", "colectivo@example.com", "gestion@example.com"),
        ("", "colectivo@example.com", "colectivo@example.com"),
        ("", "", None),
    ],
)
def test_the_empty_agenda_writes_to_the_same_address_as_the_footer(
    client, booking, general, contact
):
    """«Escríbenos», en la agenda sin fechas, lleva al correo de contacto del sitio, el del pie:
    el de gestión y, si no hay, el general. Sin ninguno, no hay botón, y sí el del dossier."""
    perfil = SiteProfile.load()
    perfil.booking_email, perfil.general_email = booking, general
    perfil.save()
    sopa = soup(client, reverse("agenda:agenda"))
    acciones = sopa.select_one(".vacio .vacio-acciones")
    assert acciones.find("a", string="Ver el dossier")["href"] == reverse("showcase:dossier")
    escribenos = acciones.find("a", string="Escríbenos")
    pie = sopa.select('footer.site-foot a[href^="mailto:"]')
    assert [a["href"] for a in pie] == ([f"mailto:{contact}"] if contact else [])
    assert (escribenos["href"] if escribenos else None) == (pie[0]["href"] if pie else None)


# ── Galería como hoja de contactos ──────────────────────────────────────────


def _hojas(client):
    """Cada álbum de la galería, por su título."""
    sopa = soup(client, reverse("agenda:gallery"))
    return {
        tarjeta.select_one(".album-title").get_text(): tarjeta
        for tarjeta in sopa.select("li.album-card")
    }


def test_cada_album_ensena_hasta_tres_fotos(client):
    """Cada álbum enseña hasta tres fotos: una sola miniatura no diría si detrás hay una foto
    o treinta."""
    grande = make_event(slug="grande", title="Álbum Grande")
    for i in range(5):
        make_photo(grande, position=i)
    chico = make_event(slug="chico", title="Álbum Chico")
    make_photo(chico)

    hojas = _hojas(client)
    fotos = hojas["Álbum Grande"].select(".hoja img")
    assert len(fotos) == 3, "la hoja enseña tres fotos, no las cinco"
    # Las tres primeras según su posición en el álbum.
    assert [f["src"].rsplit("/", 1)[-1] for f in fotos] == [
        f"foto-grande-{i}.jpg" for i in range(3)
    ]
    assert "5 fotos" in hojas["Álbum Grande"].get_text()

    assert len(hojas["Álbum Chico"].select(".hoja img")) == 1
    assert "1 foto" in hojas["Álbum Chico"].get_text()
    assert "1 fotos" not in hojas["Álbum Chico"].get_text()


def test_en_la_hoja_solo_la_primera_foto_lleva_texto_alternativo(client):
    """Las tres van dentro del enlace del álbum: con tres textos alternativos el enlace
    se llamaría «foto, foto, foto, Recital…». La primera describe; las otras acompañan."""
    evento = make_event(slug="alt", title="Álbum Alt")
    for i in range(3):
        make_photo(evento, position=i)
    fotos = _hojas(client)["Álbum Alt"].select(".hoja img")
    assert [f["alt"] for f in fotos] == ["foto-alt-0", "", ""]
    assert len(_hojas(client)["Álbum Alt"].select("a")) == 1


def test_the_gallery_costs_the_same_with_three_albums_or_thirty(client):
    """Cada página enseña doce álbumes, cada uno con su hoja y su cuenta de fotos: con treinta
    álbumes, las mismas consultas que con tres."""
    url = reverse("agenda:gallery")

    def album(n):
        event = make_event(slug=f"album-{n}", title=f"Álbum {n}")
        for position in range(2):
            make_photo(event, position=position)

    for n in range(3):
        album(n)
    client.get(url)  # en caliente: el perfil ya existe
    with CaptureQueriesContext(connection) as three:
        assert client.get(url).status_code == 200
    for n in range(3, 30):
        album(n)
    with CaptureQueriesContext(connection) as thirty:
        page = soup(client, url)
    # Control: la página está llena y la paginación cuenta los treinta.
    assert len(page.select("li.album-card")) == 12
    assert " ".join(page.select_one(".pagination-count").get_text().split()) == "1–12 de 30 álbumes"
    assert len(thirty) == len(three), "una consulta más por álbum"


def test_the_gallery_brings_only_the_photos_its_sheets_show(client):
    """Un álbum de ocho fotos enseña tres y dice que son ocho: las otras cinco no se traen."""
    big = make_event(slug="grande", title="Álbum Grande")
    for position in range(8):
        make_photo(big, position=position)
    make_photo(make_event(slug="chico", title="Álbum Chico"))
    with instances_built(EventPhoto) as photos:
        sheets = _hojas(client)
    assert len(sheets["Álbum Grande"].select(".hoja img")) == 3
    assert "8 fotos" in sheets["Álbum Grande"].get_text()  # control: la cuenta es la real
    assert "1 foto" in sheets["Álbum Chico"].get_text()
    assert len(photos) == 3 + 1


def test_la_trayectoria_nombra_cada_editorial_sin_una_consulta_por_libro(client):
    """La fila de una publicación nombra su editorial, que viene en la consulta de la lista:
    con cuatro libros, las mismas consultas que con uno."""
    url = reverse("agenda:trayectoria")

    def libro(n):
        editorial = Publisher.objects.create(slug=f"ed{n}", name=f"Editorial {n}")
        make_publication(slug=f"libro-{n}", title=f"Libro {n}", year=2020 + n, publisher=editorial)

    libro(0)
    client.get(url)  # en caliente: el perfil ya existe
    with CaptureQueriesContext(connection) as uno:
        client.get(url)
    for n in (1, 2, 3):
        libro(n)
    with CaptureQueriesContext(connection) as cuatro:
        assert "Editorial 3" in client.get(url).content.decode()
    assert len(cuatro) == len(uno), "una consulta más por libro"
