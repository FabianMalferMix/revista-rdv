"""La portada completa.

Después de la hoja, la portada ordena sus bloques: el destacado (la tirada de registros o el
poema destacado), la próxima actividad, la obra (los últimos poemas en cuartillas, con sus
primeros versos, y debajo los últimos textos en una plana de tarjetas), «Las voces», las
publicaciones y un cierre para programadores y jurados. Cada sección lleva encima su parte del
sitio y, bajo el título, el filete de su territorio.
"""

from datetime import timedelta

import pytest
from bs4 import BeautifulSoup
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.content.models import (
    Article,
    ArticleContributor,
    EditorialStatus,
    PoemContributor,
    ReviewedWork,
)
from apps.content.templatetags.versos import CUARTILLA_LETTERS
from apps.media.models import Recording
from apps.people.models import Contributor
from apps.reviews.models import Work
from apps.showcase.models import SiteProfile
from apps.site.services import ultima_publicacion
from tests import css
from tests.factories import (
    make_article,
    make_edition,
    make_event,
    make_image,
    make_poem,
    make_publication,
    make_published_article,
    make_published_poem,
    make_recording,
    soup,
)

pytestmark = pytest.mark.django_db

PUBLICADO = EditorialStatus.PUBLISHED


def _featured_excerpt(client, body):
    profile = SiteProfile.load()
    profile.featured_poem = make_poem(
        slug="p-dest",
        title="Poema Destacado",
        body=body,
        status=EditorialStatus.PUBLISHED,
        published_at=timezone.now(),
    )
    profile.save()
    sopa = BeautifulSoup(client.get(reverse("site:home")).content, "html.parser")
    assert sopa.select_one(".tirada") is None
    return sopa.select_one(".featured .poem-excerpt")


def test_a_featured_poem_from_a_book_costs_what_a_loose_one_costs(client):
    """Si se ve el poema destacado lo deciden también su libro y la publicación de su libro, que
    llegan con el perfil, en la misma consulta."""
    now = timezone.now()
    loose = make_poem(slug="suelto", title="Poema suelto", status=PUBLICADO, published_at=now)
    book = make_edition(status=PUBLICADO)
    in_book = make_poem(
        slug="del-libro", title="Poema del libro", status=PUBLICADO, published_at=now, edition=book
    )
    profile = SiteProfile.load()
    counts = []
    for poem in (loose, in_book):
        profile.featured_poem = poem
        profile.save()
        with CaptureQueriesContext(connection) as queries:
            page = soup(client, reverse("site:home"))
        assert poem.title in page.select_one(".featured").text
        counts.append(len(queries))
    assert counts[1] == counts[0], "consultas de más por el libro del poema destacado"


def test_featured_poem_excerpt_keeps_its_verses_and_stanzas(client):
    """Sin registros destacados, la portada cita el poema verso a verso, con su sangría y
    sus estrofas enteras: la tercera no cabe en los seis versos y no se parte."""
    extracto = _featured_excerpt(
        client, "Uno\ndos\n\n    tres\n    cuatro\n    cinco\n\nseis\nsiete"
    )
    versos = [v.get_text() for v in extracto.select(".estrofa > .verso")]
    assert versos == ["Uno", "dos", "    tres", "    cuatro", "    cinco"]
    assert len(extracto.select(".estrofa")) == 2
    assert "seis" not in extracto.get_text()


def test_featured_prose_poem_is_cut_at_a_word(client):
    extracto = _featured_excerpt(client, "palabra " * 100)
    (verso,) = extracto.select(".verso")
    assert verso.get_text().endswith("palabra…")
    assert len(verso.get_text()) <= 281


def test_featured_poem_long_first_stanza_stops_at_six_verses(client):
    cuerpo = "\n".join(f"verso {n}" for n in range(1, 10))
    extracto = _featured_excerpt(client, cuerpo)
    assert [v.get_text() for v in extracto.select(".verso")] == [f"verso {n}" for n in range(1, 7)]


def test_los_poemas_van_en_cuartillas_con_sus_primeros_versos(client):
    """Los tres últimos poemas, cada uno en una cuartilla con sus primeros versos tal como están
    escritos: hasta cinco, con la sangría y el salto entre estrofas. Es lo que permite leer un
    poema sin abrirlo."""
    ahora = timezone.now()
    for dias, titulo in ((4, "El más viejo"), (3, "Tercero"), (2, "Segundo"), (1, "Primero")):
        make_poem(
            title=titulo,
            status=PUBLICADO,
            published_at=ahora - timedelta(days=dias),
            body="\nUno\n    dos, con sangría\n\ntres\ncuatro\ncinco\nseis",
        )
    cuartillas = soup(client, reverse("site:home")).select(".home-obra .cuartillas > .cuartilla")
    assert [c.h3.get_text(strip=True) for c in cuartillas] == ["Primero", "Segundo", "Tercero"]
    estrofas = cuartillas[0].select(".cuartilla-hoja .estrofa")
    assert [[v.get_text() for v in e.select(".verso")] for e in estrofas] == [
        ["Uno", "    dos, con sangría"],
        ["tres", "cuatro", "cinco"],
    ]


def test_un_poema_en_prosa_no_llena_su_cuartilla(client):
    """Un poema en prosa es un solo verso largo: su cuartilla cita el arranque, cortado en una
    palabra, y no tres párrafos."""
    make_published_poem(body=("Un párrafo de prosa muy largo. " * 30 + "\n") * 3)
    (verso,) = soup(client, reverse("site:home")).select(".home-obra .cuartilla-hoja .verso")
    assert len(verso.get_text()) <= CUARTILLA_LETTERS + 1 and verso.get_text().endswith("…")


def test_la_plana_abre_con_el_ultimo_texto_que_tiene_imagen(client):
    """La tarjeta que abre la plana va a lo ancho y se luce con una foto: es la del último texto
    con imagen, y los demás siguen por fecha. Sin ninguno con imagen, abre el último."""
    ahora = timezone.now()
    make_published_article(title="Sin imagen, el último", published_at=ahora)
    make_published_article(
        slug="con-imagen",
        title="Con imagen",
        published_at=ahora - timedelta(days=1),
        cover_image=make_image("foto"),
    )
    make_published_article(title="Sin imagen, el primero", published_at=ahora - timedelta(days=2))

    def plana():
        tarjetas = soup(client, reverse("site:home")).select(".home-obra .plana > .tarjeta")
        abre = [t.h3.get_text(strip=True) for t in tarjetas if "tarjeta--abre" in t["class"]]
        return abre, [t.h3.get_text(strip=True) for t in tarjetas]

    assert plana() == (
        ["Con imagen"],
        ["Con imagen", "Sin imagen, el último", "Sin imagen, el primero"],
    )
    Article.objects.filter(slug="con-imagen").update(cover_image=None)
    assert plana() == (
        ["Sin imagen, el último"],
        ["Sin imagen, el último", "Con imagen", "Sin imagen, el primero"],
    )


def test_sin_imagen_la_tarjeta_lleva_la_tapa_de_la_obra_y_sin_ella_una_frase(client):
    """El hueco de arriba de una tarjeta nunca queda vacío: la imagen del texto, a una tinta;
    sin ella, la tapa de la obra que reseña, tal cual, como las cubiertas (la primera por título
    que la tiene, en el orden en que la página del texto enseña sus obras); sin ninguna, una
    frase del texto. Las tres son decorativas: el título ya nombra la tarjeta."""
    ahora = timezone.now()
    foto = make_published_article(
        title="Con foto", cover_image=make_image("foto"), published_at=ahora
    )
    resena = make_published_article(title="Reseña", published_at=ahora - timedelta(days=1))
    tapa = make_image("tapa-b")
    for slug, titulo, cubierta in (
        ("c", "C, con tapa", make_image("tapa-c")),
        ("a", "A, sin tapa", None),
        ("b", "B, con tapa", tapa),
    ):
        obra = Work.objects.create(slug=slug, title=titulo, cover_image=cubierta)
        ReviewedWork.objects.create(article=resena, work=obra)
    make_published_article(
        title="Con frase", excerpt="Lo que se lee primero.", published_at=ahora - timedelta(days=2)
    )
    tarjetas = {
        t.h3.get_text(strip=True): t.select_one(".tarjeta-imagen")
        for t in soup(client, reverse("site:home")).select(".home-obra .tarjeta")
    }
    assert set(tarjetas) == {"Con foto", "Reseña", "Con frase"}
    assert "riso-duo" in tarjetas["Con foto"]["class"]
    assert tarjetas["Con foto"].img["src"] == foto.cover_image.file.url
    assert "tarjeta-imagen--tapa" in tarjetas["Reseña"]["class"]
    assert "riso-duo" not in tarjetas["Reseña"]["class"]
    assert tarjetas["Reseña"].img["src"] == tapa.file.url
    assert tarjetas["Con frase"].select_one(".tarjeta-cita").get_text() == "Lo que se lee primero."
    assert tarjetas["Con frase"].img is None
    for hueco in tarjetas.values():
        assert hueco["aria-hidden"] == "true"
        assert hueco.img is None or hueco.img["alt"] == ""


def test_las_firmas_de_la_obra_van_en_el_orden_de_la_coautoria(client):
    """En la tarjeta de un texto y en la cuartilla de un poema firma primero quien la coautoría
    pone primero, no quien va antes en el alfabeto, y cada firma lleva a su ficha. Es el orden
    que eligió quien publica, el mismo de la página de la pieza."""
    zulema = Contributor.objects.create(slug="zulema", display_name="Zulema Paz", is_member=True)
    ana = Contributor.objects.create(slug="ana", display_name="Ana Rojas", is_member=True)
    article = make_published_article(title="A dos manos")
    poem = make_published_poem(title="A dos voces")
    # Ana se suma antes a la pieza y va antes en el alfabeto, pero la coautoría pone primero a
    # Zulema.
    for position, person in ((1, ana), (0, zulema)):
        ArticleContributor.objects.create(article=article, contributor=person, position=position)
        PoemContributor.objects.create(poem=poem, contributor=person, position=position)
    firmas = soup(client, reverse("site:home")).select(
        ".home-obra :is(.tarjeta-firma, .cuartilla-firma)"
    )
    # Control: firman la tarjeta y la cuartilla.
    assert [firma["class"] for firma in firmas] == [["cuartilla-firma"], ["tarjeta-firma"]]
    for firma in firmas:
        assert [(a.get_text(), a["href"]) for a in firma.select("a")] == [
            ("Zulema Paz", zulema.get_absolute_url()),
            ("Ana Rojas", ana.get_absolute_url()),
        ], firma["class"]


def test_la_obra_no_hace_una_consulta_por_pieza(client):
    """Las tarjetas y las cuartillas traen con su lista lo que pintan: la imagen o la tapa de la
    obra reseñada, la cejilla, las firmas con su ficha, el libro y el registro. La portada cuesta
    lo mismo con una pieza de cada una que con tres."""
    member = Contributor.objects.create(slug="firma", display_name="Firma", is_member=True)
    ahora = timezone.now()

    def seed(start, stop):
        for i in range(start, stop):
            article = make_published_article(
                slug=f"t{i}", title=f"Texto {i}", published_at=ahora - timedelta(hours=i)
            )
            work = Work.objects.create(
                slug=f"o{i}", title=f"Obra {i}", cover_image=make_image(f"o{i}")
            )
            ReviewedWork.objects.create(article=article, work=work)
            ArticleContributor.objects.create(article=article, contributor=member)
            poem = make_published_poem(
                slug=f"p{i}", published_at=ahora - timedelta(hours=i), recording=make_recording()
            )
            PoemContributor.objects.create(poem=poem, contributor=member)

    def queries():
        with CaptureQueriesContext(connection) as captured:
            page = soup(client, reverse("site:home"))
        return len(captured), page

    seed(0, 1)
    # La primera petición crea el perfil del sitio (SiteProfile.load): se descuenta.
    client.get(reverse("site:home"))
    with_one, _ = queries()
    seed(1, 3)
    with_three, page = queries()
    # Control: se ven las tres tarjetas con su tapa y su firma enlazada, y las tres cuartillas
    # con su firma y su registro.
    tarjetas = page.select(".home-obra .tarjeta")
    assert len(tarjetas) == 3
    for tarjeta in tarjetas:
        assert tarjeta.select_one(".tarjeta-imagen--tapa img") is not None
        assert tarjeta.select_one(".tarjeta-firma a")["href"] == member.get_absolute_url()
    cuartillas = page.select(".home-obra .cuartilla")
    assert len(cuartillas) == 3
    assert all("♫ con registro" in c.get_text() for c in cuartillas)
    assert all(c.select_one(".cuartilla-firma a") is not None for c in cuartillas)
    assert with_three == with_one, "cada pieza de la obra añade consultas"


def test_home_shows_next_event(client):
    make_event(slug="siguiente", title="Actividad Siguiente")
    make_event(slug="hecho", title="Hecho", starts_at=timezone.now() - timedelta(days=5))
    resp = client.get(reverse("site:home"))
    assert b"Actividad Siguiente" in resp.content


def test_home_caps_articles_and_links_to_archive(client):
    for i in range(8):
        make_published_article(slug=f"t{i}", title=f"Texto {i}")
    resp = client.get(reverse("site:home"))
    assert resp.status_code == 200
    # Portada curada: los tres últimos textos. El resto vive en el archivo, a un enlace.
    sopa = BeautifulSoup(resp.content, "html.parser")
    assert len(sopa.select(".home-obra .plana > li.tarjeta")) == 3
    assert sopa.select_one(f'.home-obra a[href="{reverse("content:text_archive")}"]') is not None


@pytest.mark.parametrize("con_registros", [True, False])
def test_el_orden_de_los_bloques(client, con_registros):
    """Lo primero que se lee después de la hoja es la obra, los poemas y los textos: es lo que
    el colectivo hace. Siguen los registros (sin registros destacados, el poema destacado), la
    próxima actividad, las integrantes, las publicaciones y, al final, el cierre. La obra va
    antes que las integrantes."""
    Contributor.objects.create(slug="m1", display_name="Integrante Uno", is_member=True)
    make_poem(status=PUBLICADO, published_at=timezone.now())
    make_article(status=PUBLICADO, published_at=timezone.now())
    make_publication(slug="uno", title="Uno")
    make_publication(slug="dos", title="Dos")
    make_event(slug="siguiente", title="Actividad Siguiente")
    if con_registros:
        make_recording(featured=True)
    else:
        profile = SiteProfile.load()
        profile.featured_poem = make_published_poem(slug="destacado", title="Destacado")
        profile.save()
    bloques = [
        next(clase for clase in seccion["class"] if clase not in {"home-block", "band", "sangre"})
        for seccion in soup(client, reverse("site:home")).select(".portada-telon > section")
    ]
    assert bloques == [
        "hero",
        "home-obra",
        "tirada" if con_registros else "featured",
        "next-event",
        "home-integrantes",
        "home-publicaciones",
        "home-cierre",
    ]


def test_cada_seccion_lleva_su_cejilla_y_su_territorio(client):
    for i in range(3):
        Contributor.objects.create(slug=f"m{i}", display_name=f"Integrante {i}", is_member=True)
    make_poem(status=PUBLICADO, published_at=timezone.now())
    make_article(status=PUBLICADO, published_at=timezone.now())
    sopa = soup(client, reverse("site:home"))
    cabezas = {
        cabeza.h2.get_text(): (
            cabeza.get("data-territorio"),
            cabeza.p.get_text() if cabeza.p else None,
        )
        for cabeza in sopa.select(".seccion-cabeza")
    }
    assert cabezas == {
        # El título va sin cifra: cuántas son lo dice la cejilla de la hoja.
        "Las voces": ("colectivo", "El colectivo"),
        "Poemas": ("obra", None),
        "Textos": ("obra", None),
        "Para programadores y jurados": ("prensa", "Prensa y gestión"),
    }
    # La obra lleva su cejilla una vez, sobre sus dos secciones.
    assert sopa.select_one(".home-obra-cejilla").get_text() == "La obra"


def test_a_section_title_leads_to_the_page_the_section_shows_in_part(client):
    """Quien ve en la portada unos pocos registros, poemas, textos, integrantes o publicaciones y
    quiere verlos todos pulsa el título de su sección, como pulsa el de cada pieza: lleva a esa
    página, que responde. El cierre abre varias puertas y no una página, así que su título no es
    enlace. El enlace del final de una sección se queda, y lleva adonde lleva su título; la tirada
    de registros no lo tiene: su título es su salida."""
    for i in range(3):
        Contributor.objects.create(slug=f"m{i}", display_name=f"Integrante {i}", is_member=True)
    make_recording(featured=True)
    make_poem(status=PUBLICADO, published_at=timezone.now())
    make_article(status=PUBLICADO, published_at=timezone.now())
    make_publication()
    page = soup(client, reverse("site:home"))
    targets = {}
    for head in page.select(".seccion-cabeza"):
        link = head.select_one("h2 > a")
        targets[head.h2.get_text()] = link["href"] if link else None
    expected = {
        "Registros": reverse("media:recording_index"),
        "Poemas": reverse("content:poem_index"),
        "Textos": reverse("content:text_archive"),
        "Las voces": reverse("people:member_index"),
        "Publicaciones": reverse("showcase:publication_index"),
        "Para programadores y jurados": None,
    }
    assert targets == expected, (
        f"en la portada, los títulos de sección llevan a {targets}, y deben llevar a {expected}:"
        " en site/home.html, pásale a su cabeza de sección la dirección en url, y ninguna al cierre"
    )
    pages = [target for target in targets.values() if target]
    for target in pages:
        status = client.get(target).status_code
        assert status == 200, (
            f"el título de sección que lleva a {target} da {status}: quien lo pulsa no llega a la"
            " página de la sección. Revisa la dirección que le pasa site/home.html y su vista"
        )
    ends = [a["href"] for a in page.select(".home-mas a, .integrantes-cta a, .estante-catalogo a")]
    with_end = [target for title, target in targets.items() if target and title != "Registros"]
    assert ends == with_end, (
        f"en la portada, los enlaces del final de las secciones llevan a {ends}, y sus títulos a"
        f" {with_end}: en site/home.html, el enlace del final se queda y usa la dirección del"
        " título. La tirada de registros no lleva enlace al final: su título es su salida"
    )


def test_las_publicaciones_las_ensena_todas(client):
    """Arriba no va ningún libro: el bloque de publicaciones los enseña todos, también los que
    tienen cubierta."""
    make_publication(
        slug="primera", title="Primera", position=0, cover=make_image("c1", alt="c1", size=(50, 70))
    )
    make_publication(
        slug="segunda", title="Segunda", position=1, cover=make_image("c2", alt="c2", size=(50, 70))
    )
    make_publication(slug="tercera", title="Tercera", position=2)
    titulos = [
        t.get_text()
        for t in soup(client, reverse("site:home")).select(".home-publicaciones .estante-titulo")
    ]
    assert titulos == ["Primera", "Segunda", "Tercera"]


def test_con_un_solo_libro_hay_bloque_de_publicaciones(client):
    make_publication(slug="unica", title="Única", cover=make_image("c1", alt="c1", size=(50, 70)))
    assert soup(client, reverse("site:home")).select_one(".home-publicaciones") is not None


def test_el_cierre_lleva_sus_puertas_la_ultima_actividad_y_la_fecha(client):
    perfil = SiteProfile.load()
    perfil.general_email = "hola@example.com"
    perfil.save()
    ahora = timezone.now()
    make_event(slug="vieja", title="Lectura vieja", starts_at=ahora - timedelta(days=60))
    make_event(slug="reciente", title="Recital reciente", starts_at=ahora - timedelta(days=5))
    make_event(slug="futura", title="Recital futuro", starts_at=ahora + timedelta(days=5))
    make_article(status=PUBLICADO, published_at=ahora - timedelta(days=30))
    Recording.objects.create(
        slug="r",
        title="Registro",
        embed_url="https://youtu.be/xyz123ab",
        published=True,
        published_at=ahora - timedelta(days=2),
    )
    cierre = soup(client, reverse("site:home")).select_one(".home-cierre")
    puertas = {a.get_text(): a["href"] for a in cierre.select(".pie-entidad a")}
    assert puertas == {
        "Dossier": reverse("showcase:dossier"),
        "Prensa": reverse("showcase:press_index"),
        "Aliados": reverse("showcase:partner_index"),
        "Escríbenos": "mailto:hola@example.com",
    }
    datos = cierre.select_one(".home-cierre-datos")
    assert datos.a["href"] == reverse("agenda:event_detail", args=["reciente"])
    hace_dos_dias = timezone.localtime(ahora - timedelta(days=2))
    assert f"Actualizado el {hace_dos_dias.day} de " in datos.get_text()


def test_sin_correo_el_cierre_lleva_tres_puertas(client):
    puertas = [
        a.get_text()
        for a in soup(client, reverse("site:home")).select(".home-cierre .pie-entidad a")
    ]
    assert puertas == ["Dossier", "Prensa", "Aliados"]


def test_la_ultima_publicacion_solo_cuenta_lo_publicado():
    """Un borrador o un registro sin publicar no hacen más reciente la portada."""
    assert ultima_publicacion() is None
    ahora = timezone.now()
    make_poem(status=PUBLICADO, published_at=ahora - timedelta(days=10))
    make_article(status=EditorialStatus.DRAFT, published_at=ahora - timedelta(days=1))
    Recording.objects.create(
        slug="borrador",
        title="Sin publicar",
        embed_url="https://youtu.be/xyz123ab",
        published=False,
        published_at=ahora,
    )
    assert ultima_publicacion() == ahora - timedelta(days=10)


def test_las_puertas_del_cierre_son_sellos_en_risografia():
    """Cada puerta de «Prensa y gestión» es un sello con grano y una segunda tinta corrida que
    no calza; las palabras pequeñas, sin ella, para que se lean. Se endereza al señalarlo solo
    si no se pidió menos movimiento (ver «“Prensa y gestión”, sellos en risografía» en
    docs/deferidos-y-decisiones.md)."""
    assert "feTurbulence" in css.tokens()["--grano"]
    assert css.rule((), ".home-cierre .pie-entidad li")["mask-image"] == "var(--grano)"
    pasada = css.rule((), ".home-cierre .pie-entidad li::before")
    for propiedad, valor in (
        ("content", '""'),
        ("position", "absolute"),
        ("translate", "4px 3px"),
        ("mix-blend-mode", "multiply"),
    ):
        assert pasada.get(propiedad) == valor, propiedad
    palabra = css.rule((), ".home-cierre .pie-entidad a")
    assert palabra["text-shadow"] == "3px 2px 0 color-mix(in srgb, var(--otra) 85%, transparent)"
    movimiento = ("@media (prefers-reduced-motion:no-preference)",)
    enderezado = ".home-cierre .pie-entidad li:is(:hover, :focus-within)"
    assert css.rule(movimiento, enderezado)["rotate"] == "0deg"
    assert {r.context for r in css.rules() if r.selector == enderezado} == {movimiento}
