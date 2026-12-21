"""Las publicaciones en la ficha de una persona, la misma de una integrante y de quien colabora sin
serlo: las del catálogo en que participa, con lo que firma en las que se leen en el sitio, y lo que
firma en los libros de otras personas.

El constructor reúne los datos y decide qué va abierto y qué va plegado, para que un libro largo no
aleje el resto de la ficha; lo pinta `partials/_publicaciones_de_persona.html`."""

from collections import defaultdict
from dataclasses import dataclass
from itertools import groupby
from operator import attrgetter

from django.db.models import F, prefetch_related_objects

from apps.content.models import Article, EditionPart, Poem, reading_place
from apps.showcase.models import Publication

from .services import participants_prefetch

# Una lista con más piezas que estas se pliega: las de una parte del libro, tras su nombre; las que
# van sin parte, tras las primeras, que quedan a la vista.
WHOLE_INDEX = 8
FIRST_PIECES = 5


@dataclass(frozen=True)
class Stretch:
    """Un tramo de un índice: piezas seguidas del libro bajo una misma parte o, con `part` vacía,
    sin ninguna. `folded` dice si espera tras un clic."""

    part: EditionPart | None
    pieces: list[Poem | Article]
    folded: bool = False


@dataclass(frozen=True)
class SignedIndex:
    """Lo que la persona firma en un libro, en el orden del libro, o en los de otras personas.

    Con `by_parts`, cada tramo plegado se abre con su propia línea, en su lugar entre los demás. Si
    no, lo que está a la vista va primero y todo lo plegado se abre con un solo botón."""

    stretches: list[Stretch]
    by_parts: bool = False

    @property
    def in_sight(self):
        return [stretch for stretch in self.stretches if not stretch.folded]

    @property
    def folded(self):
        return [stretch for stretch in self.stretches if stretch.folded]

    @property
    def pieces(self):
        return [piece for stretch in self.stretches for piece in stretch.pieces]


@dataclass(frozen=True)
class OpenPublication:
    """Una publicación abierta, con el índice de lo que la persona firma en ella si se lee en el
    sitio. `older` marca las que siguen a la primera: van más pequeñas y con el índice plegado."""

    publication: Publication
    index: SignedIndex | None = None
    older: bool = False


@dataclass(frozen=True)
class PersonPublications:
    """Lo que enseña la ficha: las publicaciones abiertas (las que se leen en el sitio o, si no hay
    ninguna, la más reciente), las demás en que participa, y las piezas que firma en libros de
    otras personas."""

    opened: list[OpenPublication]
    others: list[Publication]
    elsewhere: SignedIndex


def _loose_stretches(pieces):
    """Las piezas seguidas que van sin parte: a la vista o, si son demasiadas, solo las primeras."""
    if len(pieces) <= WHOLE_INDEX:
        return [Stretch(None, pieces)]
    return [
        Stretch(None, pieces[:FIRST_PIECES]),
        Stretch(None, pieces[FIRST_PIECES:], folded=True),
    ]


def _signed_index(pieces, older):
    by_parts = len(pieces) > WHOLE_INDEX and any(piece.part_id for piece in pieces)
    # De un libro anterior no queda ninguna pieza a la vista, salvo que sea una sola: su línea mide
    # lo mismo que el botón que la escondería.
    behind_a_button = older and not by_parts and len(pieces) > 1
    stretches = []
    for part, group in groupby(pieces, key=attrgetter("part")):
        group = list(group)
        if part or behind_a_button:
            stretches.append(Stretch(part, group, folded=by_parts or behind_a_button))
        else:
            stretches += _loose_stretches(group)
    return SignedIndex(stretches, by_parts)


def _signed_in_books(person):
    """Las piezas que la persona firma en los libros que se leen en el sitio, con sus firmas."""
    return [
        *person.poems.published().in_books().prefetch_related(Poem.bylines_prefetch()),
        *person.articles.published().in_books().prefetch_related(Article.bylines_prefetch()),
    ]


def _elsewhere_place(piece):
    """El orden de lo que firma en libros ajenos: del año más reciente al más antiguo y, en cada
    libro, el de lectura."""
    publication = piece.edition.publication
    return (-(publication.year or 0), publication.title, publication.pk, *reading_place(piece))


def build_person_publications(person):
    own = list(
        person.publications.published()
        .select_related("cover", "publisher")
        .prefetch_related(participants_prefetch())
        .order_by(F("year").desc(nulls_last=True), "title", "pk")
    )
    own_pks = {publication.pk for publication in own}
    signed, elsewhere = defaultdict(list), []
    for piece in _signed_in_books(person):
        publication = piece.edition.publication
        if publication.pk in own_pks:
            signed[publication.pk].append(piece)
        else:
            elsewhere.append(piece)

    readable = [publication for publication in own if publication.pk in signed]
    opened = [
        OpenPublication(
            publication,
            _signed_index(sorted(signed[publication.pk], key=reading_place), older=place > 0),
            older=place > 0,
        )
        for place, publication in enumerate(readable)
    ]
    if not opened:
        opened = [OpenPublication(publication) for publication in own[:1]]
    opened_pks = {item.publication.pk for item in opened}

    # De un libro ajeno se nombra a su gente y se enseña su cubierta: una consulta para cada cosa,
    # y ninguna si no hay.
    prefetch_related_objects(
        [piece.edition.publication for piece in elsewhere], "cover", participants_prefetch()
    )
    return PersonPublications(
        opened=opened,
        others=[publication for publication in own if publication.pk not in opened_pks],
        elsewhere=SignedIndex(_loose_stretches(sorted(elsewhere, key=_elsewhere_place))),
    )
