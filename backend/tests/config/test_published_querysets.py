"""«Publicado» vive en los QuerySets de config/publishing.py, y en ningún otro sitio.

El canario: cada modelo publicable usa uno de esos QuerySets, y su `published()` deja fuera lo
oculto, en cada uno de sus estados y en lo que lo esconde desde otra pieza (el libro de un poema o
de un texto, la publicación de un libro), y dentro lo publicado, también desde una relación; de una
pieza ya cargada, `is_published` responde lo mismo. Lo que tiene dirección propia sabe, además, si se
publicó alguna vez (`ever_published()`): los textos y los poemas, por su bitácora, y lo demás, por
la marca que guarda al publicarse. Y los vigilantes: fuera de una clase QuerySet, ningún
filtro de lo publicado escrito a mano (`published=True`, `active=True` o `status=…PUBLISHED`,
también a través de una relación) y ninguna pregunta a mano por una pieza (`r.published`,
`p.active` o `x.status == …PUBLISHED`).
"""

import ast
from datetime import timedelta
from itertools import count

import pytest
from django.apps import apps
from django.conf import settings
from django.db.models import BooleanField
from django.utils import timezone

from apps.agenda.models import Event
from apps.content import workflow
from apps.content.models import (
    Article,
    ArticleContributor,
    Collection,
    EditorialStatus,
    Page,
    Poem,
)
from apps.people.models import Contributor
from apps.showcase.models import Partner, PressMention
from config import publishing
from config.publishing import PUBLISHED, EditorialQuerySet, PublishableQuerySet
from tests.factories import (
    make_article,
    make_edition,
    make_event,
    make_poem,
    make_publication,
    make_published_article,
    make_published_poem,
    make_recording,
)

SERIAL = count()


def _slug():
    return f"canario-{next(SERIAL)}"


def _editorial(model, **fields):
    return model.objects.create(
        slug=_slug(), title="Canario", body="Un verso", published_at=timezone.now(), **fields
    )


def _edition(status, catalog=True):
    """Un libro en `status`, con su publicación del catálogo: publicada, si `catalog`."""
    return make_edition(
        publication=make_publication(slug=_slug(), published=catalog),
        status=status,
        published_at=timezone.now(),
    )


def _in_a_book(model, book_status, catalog=True):
    """Un texto o un poema publicado, en un libro en `book_status`."""
    return _editorial(model, status=PUBLISHED, edition=_edition(book_status, catalog))


# Cómo crear un objeto de cada modelo publicable en un estado dado (`True` es «publicado»).
BUILDERS = {
    "content.Article": lambda status: _editorial(Article, status=status),
    "content.Poem": lambda status: _editorial(Poem, status=status),
    "content.Collection": lambda status: Collection.objects.create(
        slug=_slug(), title="Canario", status=status
    ),
    "content.Page": lambda status: Page.objects.create(
        slug=_slug(), title="Canario", body="Texto", status=status
    ),
    "content.Edition": _edition,
    "media.Recording": lambda shown: make_recording(slug=_slug(), published=shown),
    "agenda.Event": lambda shown: make_event(slug=_slug(), published=shown),
    "showcase.Publication": lambda shown: make_publication(slug=_slug(), published=shown),
    "showcase.PressMention": lambda shown: PressMention.objects.create(
        title="Canario", outlet="Gaceta de Prueba", published=shown
    ),
    "showcase.Partner": lambda shown: Partner.objects.create(name="Canario", active=shown),
}


# Lo publicado que esconde otra pieza: el libro cuya publicación no está publicada, y el texto o el
# poema de un libro sin publicar o de uno cuya publicación no lo está.
HIDDEN_BY_ANOTHER = {
    "content.Edition": lambda: [_edition(PUBLISHED, catalog=False)],
    "content.Article": lambda: [
        _in_a_book(Article, EditorialStatus.DRAFT),
        _in_a_book(Article, PUBLISHED, catalog=False),
    ],
    "content.Poem": lambda: [
        _in_a_book(Poem, EditorialStatus.DRAFT),
        _in_a_book(Poem, PUBLISHED, catalog=False),
    ],
}


def _uses_publishing_queryset(model):
    return isinstance(model._default_manager.all(), (EditorialQuerySet, PublishableQuerySet))


def _looks_publishable(model):
    """Una casilla `published`, o «publicado» entre los estados de `status`."""
    fields = {field.name: field for field in model._meta.concrete_fields}
    if isinstance(fields.get("published"), BooleanField):
        return True
    return PUBLISHED in dict(getattr(fields.get("status"), "choices", None) or ())


def test_every_publishable_model_has_its_queryset_and_its_canary():
    """Todo modelo que parece publicable (casilla `published` o «publicado» entre sus estados) usa
    un QuerySet de config/publishing.py, y cada uno tiene aquí su canario: si no, un modelo nuevo
    filtraría lo publicado a su manera, o sus estados ocultos quedarían sin probar."""
    publishable = {model._meta.label for model in apps.get_models() if _looks_publishable(model)}
    with_queryset = {m._meta.label for m in apps.get_models() if _uses_publishing_queryset(m)}
    assert publishable <= with_queryset, (
        f"sin QuerySet de lo publicado: {publishable - with_queryset}"
    )
    # Los aliados se publican con `active`: tienen el QuerySet aunque no lo parezcan.
    assert with_queryset == set(BUILDERS), "cada modelo publicable necesita su canario aquí"


def _canaries(label):
    """Un objeto del modelo publicado, uno en cada estado oculto y los que esconde otra pieza."""
    model = apps.get_model(label)
    if "status" in {field.name for field in model._meta.concrete_fields}:
        states = [value for value, _ in model._meta.get_field("status").choices]
        shown = BUILDERS[label](PUBLISHED)
        hidden = [BUILDERS[label](state) for state in states if state != PUBLISHED]
    else:
        shown = BUILDERS[label](True)
        hidden = [BUILDERS[label](False)]
    hidden += HIDDEN_BY_ANOTHER.get(label, list)()
    assert hidden, "el canario no tiene nada oculto que dejar fuera"
    return shown, hidden


@pytest.mark.django_db
@pytest.mark.parametrize("label", BUILDERS)
def test_published_leaves_out_every_hidden_state(label):
    """De los objetos del canario, `published()` devuelve solo el publicado: deja fuera cada estado
    oculto y lo que esconde otra pieza (un libro sin publicar o cuya publicación no lo está). Si
    dejara pasar uno, lo enseñaría al público cada superficie que lo usa."""
    shown, hidden = _canaries(label)
    # Solo los objetos del canario: las migraciones siembran páginas legales publicadas.
    mine = apps.get_model(label).objects.filter(pk__in=[shown.pk, *(item.pk for item in hidden)])
    assert list(mine.published()) == [shown]


@pytest.mark.django_db
@pytest.mark.parametrize("label", BUILDERS)
def test_is_published_answers_like_published(label):
    """De una pieza ya cargada, `is_published` dice lo mismo que `published()`, en cada estado: así
    leen las relaciones lo publicado sin otra consulta."""
    shown, hidden = _canaries(label)
    assert publishing.is_published(shown) is True
    assert [publishing.is_published(item) for item in hidden] == [False] * len(hidden)


@pytest.mark.django_db
@pytest.mark.parametrize("model", [Article, Poem], ids=["article", "poem"])
def test_a_piece_of_a_published_book_is_published(model, django_assert_num_queries):
    """Control de los canarios del libro: lo publicado de un libro publicado se ve. De la pieza
    cargada con su libro y la publicación de su libro, `is_published` lo sabe sin otra consulta."""
    piece = _in_a_book(model, PUBLISHED)
    assert list(model.objects.filter(pk=piece.pk).published()) == [piece]
    loaded = model.objects.select_related("edition__publication").get(pk=piece.pk)
    with django_assert_num_queries(0):
        assert publishing.is_published(loaded) is True


def test_nothing_is_not_published():
    """Una relación vacía (un poema sin registro) no tiene nada publicado que enseñar."""
    assert publishing.is_published(None) is False


@pytest.mark.django_db
def test_published_works_from_the_relations():
    """Desde una relación (los textos y las actividades de una integrante), `published()` y `past()`
    dejan fuera el borrador y la actividad sin publicar: si el filtro no viajara por las relaciones,
    lo que se lista desde otra pieza enseñaría lo no publicado."""
    member = Contributor.objects.create(
        slug="integrante", display_name="Integrante", is_member=True
    )
    shown = {}
    for status in (EditorialStatus.DRAFT, EditorialStatus.PUBLISHED):
        article = _editorial(Article, status=status)
        ArticleContributor.objects.create(article=article, contributor=member)
        event = make_event(
            slug=_slug(),
            published=status == PUBLISHED,
            starts_at=timezone.now() - timedelta(days=1),
        )
        event.participants.add(member)
        if status == PUBLISHED:
            shown = {"article": article, "event": event}
    assert list(member.articles.published()) == [shown["article"]]
    assert list(member.events.published()) == [shown["event"]]
    assert list(member.events.past()) == [shown["event"]]
    assert isinstance(Event.objects.all(), PublishableQuerySet)


@pytest.mark.django_db
def test_a_text_or_a_poem_was_published_if_its_log_says_so():
    """Un texto o un poema se publicó alguna vez si está publicado o si su bitácora tiene una
    entrada que llega a «publicado» o que sale de ahí: la suya, no la de otra pieza con su mismo
    número."""
    shown = make_published_article()
    left = make_published_article(pk=987654)
    workflow.perform_transition(left, "unpublish", workflow.SYSTEM)
    reached = make_article()
    for step in ("submit", "accept", "publish"):
        workflow.perform_transition(reached, step, workflow.SYSTEM)
    # Un estado cambiado sin pasar por el flujo: la bitácora recuerda que llegó a publicarse.
    Article.objects.filter(pk=reached.pk).update(status=EditorialStatus.DRAFT)
    in_review = make_article()
    workflow.perform_transition(in_review, "submit", workflow.SYSTEM)
    assert set(Article.objects.ever_published()) == {shown, left, reached}

    poem_left = make_published_poem()
    workflow.perform_transition(poem_left, "unpublish", workflow.SYSTEM)
    # Un poema con el número del texto despublicado: esa entrada de la bitácora no es suya.
    make_poem(pk=left.pk)
    assert set(Poem.objects.ever_published()) == {poem_left}


# Lo que tiene dirección propia y no tiene bitácora: guarda la marca al publicarse.
WITH_THE_MARK = [
    "content.Collection",
    "content.Page",
    "media.Recording",
    "agenda.Event",
    "showcase.Publication",
]


@pytest.mark.django_db
@pytest.mark.parametrize("label", WITH_THE_MARK)
def test_what_was_published_once_keeps_its_mark(label):
    """Lo publicado guarda la marca al guardarse y la conserva despublicado. Lo publicado sin
    marca, escrito sin `save()`, también se publicó; lo que nunca se publicó, no."""
    model = apps.get_model(label)
    status = "status" in {field.name for field in model._meta.concrete_fields}
    left, unmarked = (BUILDERS[label](PUBLISHED if status else True) for _ in range(2))
    if status:
        left.status = "draft"
    else:
        left.published = False
    left.save()
    model.objects.filter(pk=unmarked.pk).update(was_published=False)
    never = BUILDERS[label]("draft" if status else False)
    mine = model.objects.filter(pk__in=[left.pk, unmarked.pk, never.pk])
    assert set(mine.published()) == {unmarked}, "control: la marcada ya no está publicada"
    assert set(mine.ever_published()) == {left, unmarked}


# ── Los vigilantes ───────────────────────────────────────────────────────────────────────────

FILTER_CALLS = {"filter", "exclude", "get", "Q", "get_object_or_404", "get_list_or_404"}
# Los campos de la casilla: `published` y, en los aliados, `active`.
PUBLISHING_FIELDS = {"published", "active"}


def _is_publishing_rule(keyword):
    """`published=True` o `active=True` (también `event__published=True`) y `status=…PUBLISHED`
    o `status="published"` (también `article__status=…`)."""
    parts = keyword.arg.split("__")
    value = keyword.value
    if PUBLISHING_FIELDS & set(parts):
        return isinstance(value, ast.Constant) and value.value is True
    if "status" in parts:
        return _names_published(value)
    return False


def _names_published(node):
    """`…PUBLISHED` o `"published"`, también dentro de una tupla, una lista o un conjunto."""
    if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
        return any(_names_published(item) for item in node.elts)
    return (isinstance(node, ast.Attribute) and node.attr == "PUBLISHED") or (
        isinstance(node, ast.Constant) and node.value == PUBLISHED
    )


class _Watcher(ast.NodeVisitor):
    """Recorre un módulo y apunta lo que encuentra fuera de las clases QuerySet, que es donde la
    regla sí se escribe."""

    def __init__(self, name):
        self.name, self.found, self.inside_queryset = name, [], 0

    def visit_ClassDef(self, node):
        is_queryset = any(ast.unparse(base).endswith("QuerySet") for base in node.bases)
        self.inside_queryset += is_queryset
        self.generic_visit(node)
        self.inside_queryset -= is_queryset

    def report(self, node, what):
        if not self.inside_queryset:
            self.found.append(f"{self.name}:{node.lineno}: {what}")


class _FilterWatcher(_Watcher):
    def visit_Call(self, node):
        func = node.func
        called = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
        if called in FILTER_CALLS:
            for keyword in node.keywords:
                if keyword.arg and _is_publishing_rule(keyword):
                    self.report(node, f"{keyword.arg}=…")
        self.generic_visit(node)


class _ReadWatcher(_Watcher):
    def visit_Call(self, node):
        # `….published()` es el QuerySet: se mira lo demás, no el nombre del método.
        if isinstance(node.func, ast.Attribute) and node.func.attr in PUBLISHING_FIELDS:
            for child in (node.func.value, *node.args, *node.keywords):
                self.visit(child)
            return
        self.generic_visit(node)

    def visit_Attribute(self, node):
        if node.attr in PUBLISHING_FIELDS and isinstance(node.ctx, ast.Load):
            self.report(node, f".{node.attr}")
        self.generic_visit(node)

    def visit_Compare(self, node):
        sides = [node.left, *node.comparators]
        statuses = [s for s in sides if isinstance(s, ast.Attribute) and s.attr == "status"]
        if statuses and any(_names_published(side) for side in sides):
            self.report(node, "status == …")
        self.generic_visit(node)


def hand_written_filters(source, name="<código>"):
    """Los filtros de lo publicado escritos fuera de una clase QuerySet, como `archivo:línea`."""
    watcher = _FilterWatcher(name)
    watcher.visit(ast.parse(source))
    return watcher.found


def hand_written_reads(source, name="<código>"):
    """Las preguntas a mano por una pieza ya cargada fuera de una clase QuerySet, como
    `archivo:línea`: su casilla, o su estado comparado con «publicado»."""
    watcher = _ReadWatcher(name)
    watcher.visit(ast.parse(source))
    return watcher.found


def _project_sources():
    root = settings.BASE_DIR
    sources = [
        path
        for folder in ("apps", "config")
        for path in sorted((root / folder).rglob("*.py"))
        if "migrations" not in path.parts
    ]
    assert len(sources) > 50, "no se encontró el código de las apps"
    return [(path.read_text(encoding="utf-8"), path.relative_to(root)) for path in sources]


def test_the_watcher_catches_a_filter_written_by_hand():
    """Control: el vigilante ve lo que tiene que ver y deja pasar los QuerySets."""
    source = """
def vista():
    Article.objects.filter(status=EditorialStatus.PUBLISHED)
    EventPhoto.objects.filter(event__published=True)
    Q(status="published")
    Partner.objects.filter(active=True)
    Submission.objects.filter(status=Submission.Status.RECEIVED)

class EventQuerySet(publishing.PublishableQuerySet):
    def upcoming(self):
        return self.filter(published=True)
"""
    assert [line.split(": ", 1)[1] for line in hand_written_filters(source)] == [
        "status=…",
        "event__published=…",
        "status=…",
        "active=…",
    ]


def test_no_publishing_filter_is_written_by_hand():
    """En apps/ y config/, fuera de una clase QuerySet, ningún filtro escribe a mano la regla de lo
    publicado (`published=True`, `active=True`, `status=…PUBLISHED`): uno así olvidaría lo que
    esconde un libro y enseñaría lo que `published()` deja fuera."""
    found = [
        hit for source, name in _project_sources() for hit in hand_written_filters(source, name)
    ]
    assert found == [], "filtros de lo publicado escritos a mano (usa .published()):\n" + "\n".join(
        found
    )


def test_the_watcher_catches_a_read_written_by_hand():
    """Control: el vigilante ve la casilla y el estado leídos a mano, y deja pasar los QuerySets,
    lo que se escribe y las llamadas a `published()`."""
    source = """
def vista(evento, poema, aliado, envio):
    registros = [r for r in evento.recordings.all() if r.published]
    if poema.status == EditorialStatus.PUBLISHED or poema.status in (S.PUBLISHED, S.ARCHIVED):
        return aliado.active
    if envio.status != Submission.Status.RECEIVED:
        evento.published = True
    return Event.objects.published(), transition.target == S.PUBLISHED

class EventQuerySet(publishing.PublishableQuerySet):
    def is_published(self, piece):
        return piece.published
"""
    assert [line.split(": ", 1)[1] for line in hand_written_reads(source)] == [
        ".published",
        "status == …",
        "status == …",
        ".active",
    ]


def test_no_publishing_read_is_written_by_hand():
    """En apps/ y config/, fuera de una clase QuerySet, nada pregunta a mano si una pieza está
    publicada (`.published`, `.active`, `status == …PUBLISHED`): sin `is_published`, esa pregunta
    olvidaría lo que esconde un libro y enlazaría lo que no se ve."""
    found = [hit for source, name in _project_sources() for hit in hand_written_reads(source, name)]
    assert found == [], (
        "lecturas de lo publicado escritas a mano (usa publishing.is_published()):\n"
        + "\n".join(found)
    )
