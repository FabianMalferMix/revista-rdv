"""Las salidas al pie de cada ficha y del cierre de la portada, con sus rótulos.

Cada ficha tiene su etiqueta, que arma la lista de puertas (un rótulo que dice qué es, «Más
de» o «Índice», y el destino) y la dibuja con `partials/_pie_de_entidad.html`. Las vecinas, que
son consultas, las busca la vista con `apps/site/pie.py` y llegan como `neighbors`, el par
(anterior, siguiente).
"""

from django import template
from django.urls import reverse
from django.utils import timezone
from django.utils.text import capfirst

from apps.agenda.models import url_for_year

register = template.Library()

PIE = "partials/_pie_de_entidad.html"


def puerta(rotulo, texto, url, rel=None):
    """Una salida: un rótulo que dice qué es («Más de», «Índice») y el destino. Sin destino
    (`url` None), la puerta nombra su texto sin enlace. `rel` es la relación del enlace con la
    página, si la tiene."""
    return {"rotulo": rotulo, "texto": texto, "url": url, "rel": rel}


def firmas(personas):
    """Una puerta por cada persona que firma, hacia su página si la tiene (`has_page`, de la
    precarga de la vista). Si no, en la vista previa de una pieza sin publicar, la nombra sin
    enlace: llevaría a un 404."""
    return [
        puerta("Más de", p.display_name, p.get_absolute_url() if p.has_page else None)
        for p in personas
    ]


def puertas_vecinas(neighbors, nombre, titulo):
    """Las puertas «{nombre} anterior» y «{nombre} siguiente», las que haya."""
    anterior, siguiente = neighbors
    puertas = []
    if anterior:
        puertas.append(puerta(f"{nombre} anterior", titulo(anterior), anterior.get_absolute_url()))
    if siguiente:
        puertas.append(
            puerta(f"{nombre} siguiente", titulo(siguiente), siguiente.get_absolute_url())
        )
    return puertas


def piece_name(piece):
    """Cómo se nombra la clase de una pieza en las puertas a sus vecinas: «Texto», «Poema»."""
    return capfirst(piece.piece_names[0])


def book_index_door(piece):
    """La puerta al índice del libro de una pieza. Con el libro sin publicar, en la vista previa,
    lo nombra sin enlace: su página no tiene índice todavía."""
    url = piece.public_book.get_index_url() if piece.public_book else None
    return puerta("Índice", piece.edition.title, url)


def piece_neighbor_doors(piece, neighbors):
    """Las puertas a las vecinas de un texto o de un poema, cada una con su clase: en un libro, la
    vecina de un poema puede ser un texto. La vecina de otra parte del libro dice cuál: si cada
    parte numera sus poemas desde I, un «I» solo no diría que empieza otra. Una vecina que va en
    otro libro, la de una pieza suelta en su lista por fecha, lleva su libro al lado.

    Sus enlaces dicen que son la lectura anterior y la siguiente (rel="prev" y rel="next"): con
    eso, al pulsarlos, la hoja pasa en ese sentido (static/js/transitions.js)."""
    puertas = []
    lados = (("anterior", "prev"), ("siguiente", "next"))
    for vecina, (lado, rel) in zip(neighbors, lados, strict=True):
        if not vecina:
            continue
        rotulo = f"{piece_name(vecina)} {lado}"
        if vecina.edition_id != piece.edition_id:
            titulo = vecina.title_with_book
        else:
            titulo = vecina.title
            if vecina.part_id and vecina.part_id != piece.part_id:
                rotulo = f"{rotulo} · {vecina.part.title}"
        puertas.append(puerta(rotulo, titulo, vecina.get_absolute_url(), rel))
    return puertas


@register.inclusion_tag(PIE)
def article_pie(article, neighbors):
    """Un texto de un libro lleva a su índice y a sus vecinas en el libro; uno suelto, al archivo
    de textos y a sus vecinas por fecha."""
    if article.edition:
        pie = [book_index_door(article)]
    else:
        pie = [puerta("Índice", "Todos los textos", reverse("content:text_archive"))]
    if article.section:
        pie.append(puerta("Sección", article.section.name, article.section.get_absolute_url()))
    pie += firmas(article.bylines)
    pie += piece_neighbor_doors(article, neighbors)
    return {"pie": pie}


@register.inclusion_tag(PIE)
def poem_pie(poem, colecciones, neighbors):
    """Un poema de un libro lleva a su índice y a sus vecinas en el libro; uno suelto, a todos los
    poemas y a sus vecinas por fecha."""
    if poem.edition:
        pie = [book_index_door(poem)]
    else:
        pie = [puerta("Índice", "Todos los poemas", reverse("content:poem_index"))]
    pie += firmas(poem.bylines)
    pie += [puerta("En la colección", c.title, c.get_absolute_url()) for c in colecciones]
    pie += piece_neighbor_doors(poem, neighbors)
    return {"pie": pie}


@register.inclusion_tag(PIE)
def recording_pie(recording, poems, neighbors):
    """El poema que se lee en el registro va con su libro al lado, si va en uno."""
    pie = [puerta("Índice", "Todos los registros", reverse("media:recording_index"))]
    pie += [puerta("Poema registrado", p.title_with_book, p.get_absolute_url()) for p in poems]
    if evento := recording.public_event:
        pie.append(puerta("Evento", evento.title, evento.get_absolute_url()))
    pie += puertas_vecinas(neighbors, "Registro", lambda r: r.title)
    return {"pie": pie}


@register.inclusion_tag(PIE)
def event_pie(event, neighbors):
    """Una actividad pasada lleva a su año en la trayectoria; una por venir, a la agenda. Las
    vecinas van por fecha: «anterior» es la de antes en el tiempo."""
    if event.is_past:
        anio = timezone.localtime(event.starts_at).year
        pie = [puerta("Trayectoria", str(anio), url_for_year(anio))]
    else:
        pie = [puerta("Índice", "Agenda", reverse("agenda:agenda"))]
    if event.photos.all():
        pie.append(puerta("Fotos", "Galería", reverse("agenda:gallery")))
    pie.append(puerta("Para programar", "Dossier", reverse("showcase:dossier")))
    pie += puertas_vecinas(neighbors, "Actividad", lambda e: e.title)
    return {"pie": pie}


@register.inclusion_tag(PIE)
def publication_pie(publication, neighbors):
    pie = [puerta("Índice", "Todas las publicaciones", reverse("showcase:publication_index"))]
    if publisher := publication.publisher:
        # La editorial sin ficha (`publisher_has_page`, de la consulta de la vista) se nombra
        # sin enlace.
        url = publisher.get_absolute_url() if publication.publisher_has_page else None
        pie.append(puerta("Editorial", publisher.name, url))
    if publication.year:
        pie.append(puerta("Trayectoria", str(publication.year), url_for_year(publication.year)))
    # Quien participa sin ficha (`has_page`, de la precarga de la vista) no tiene puerta: no
    # hay adónde ir.
    pie += firmas(p for p in publication.participants.all() if p.has_page)
    pie += puertas_vecinas(neighbors, "Publicación", lambda p: p.title)
    return {"pie": pie}


@register.inclusion_tag(PIE)
def member_pie(neighbors):
    return {
        "pie": [
            puerta("Índice", "Todo el colectivo", reverse("people:member_index")),
            *puertas_vecinas(neighbors, "Integrante", lambda c: c.display_name),
            puerta("El colectivo", "Trayectoria", reverse("agenda:trayectoria")),
            puerta("Para programar", "Dossier", reverse("showcase:dossier")),
        ]
    }


@register.inclusion_tag(PIE)
def cierre_pie(correo, etiqueta):
    """Las puertas del cierre de la portada, para programadores y jurados: lo que piden, y el
    correo de contacto si el colectivo tiene uno."""
    pie = [
        puerta("Kit de prensa", "Dossier", reverse("showcase:dossier")),
        puerta("Notas y entrevistas", "Prensa", reverse("showcase:press_index")),
        puerta("Quiénes nos apoyan", "Aliados", reverse("showcase:partner_index")),
    ]
    if correo:
        pie.append(puerta("Contacto", "Escríbenos", f"mailto:{correo}"))
    return {"pie": pie, "etiqueta": etiqueta}
