"""La bitácora editorial sobrevive y no se toca.

Borrar una pieza deja sus movimientos con el título de la pieza y el nombre de quien los hizo, y
borrar la cuenta, también. Ni el modelo ni una consulta directa pueden cambiar o borrar una
entrada. En el panel, una nota lleva como autora a quien la escribe, y las notas ajenas no se
editan ni se borran; en una ficha que quien entra no puede editar, no hay cuadro para escribir
otra, y el «Histórico» nombra cada nota con su fecha en castellano. Y una nota no sale del panel:
ninguna página pública la enseña.
"""

import pytest
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.db import DatabaseError, transaction
from django.urls import reverse
from django.utils import timezone

from apps.content import workflow
from apps.content.models import (
    Article,
    EditorialNote,
    EditorialTransition,
    ImmutableLogError,
)
from apps.content.models import (
    EditorialStatus as S,
)
from apps.content.tasks import publish_due_items
from tests.factories import (
    admin_form_fields,
    make_poem,
    make_published_article,
    make_published_poem,
    soup,
)

pytestmark = pytest.mark.django_db


def _article(owner, title="Correspondencias"):
    return Article.objects.create(
        slug="correspondencias", title=title, body="<p>x</p>", owner=owner
    )


def _log(content_type, pk):
    entries = EditorialTransition.objects.filter(content_type=content_type, object_id=pk)
    return list(entries.order_by("pk").values_list("item_title", "actor_name", "to_status"))


def test_deleting_a_published_text_keeps_its_log(client, editor):
    article = _article(editor)
    for step in ("submit", "accept", "publish"):
        workflow.perform_transition(article, step, editor)
    pk, content_type = article.pk, ContentType.objects.get_for_model(Article)
    client.force_login(editor)
    client.post(reverse("admin:content_article_delete", args=[pk]), {"post": "yes"})
    assert not Article.objects.filter(pk=pk).exists()
    assert _log(content_type, pk) == [
        ("Correspondencias", "editor_test", S.IN_REVIEW),
        ("Correspondencias", "editor_test", S.APPROVED),
        ("Correspondencias", "editor_test", S.PUBLISHED),
    ]


def test_a_deleted_account_leaves_its_name_in_the_log(editor):
    article = _article(editor)
    workflow.perform_transition(article, "submit", editor)
    editor.delete()
    entry = article.transitions.get()
    assert entry.actor is None and entry.actor_name == "editor_test"


def test_the_scheduled_publication_is_signed_by_the_system(editor):
    article = _article(editor)
    for step in ("submit", "accept"):
        workflow.perform_transition(article, step, editor)
    workflow.perform_transition(
        article, "schedule", editor, when=timezone.now() + timezone.timedelta(minutes=1)
    )
    Article.objects.filter(pk=article.pk).update(published_at=timezone.now())
    publish_due_items()
    assert article.transitions.latest("created_at").actor_name == "Sistema"


def test_an_entry_cannot_be_changed_or_deleted(editor):
    article = _article(editor)
    workflow.perform_transition(article, "submit", editor)
    entry = article.transitions.get()
    entry.note = "otra cosa"
    with pytest.raises(ImmutableLogError):
        entry.save()
    with pytest.raises(ImmutableLogError):
        entry.delete()
    for change in (lambda q: q.update(note="otra cosa"), lambda q: q._raw_delete(q.db)):
        with pytest.raises(DatabaseError), transaction.atomic():
            change(EditorialTransition.objects.filter(pk=entry.pk))
    assert EditorialTransition.objects.get(pk=entry.pk).note == ""


def test_a_note_is_signed_by_whoever_writes_it_and_others_cannot_touch_it(client, editor, groups):
    other = get_user_model().objects.create_user("editora_dos", password="pw", is_staff=True)
    other.groups.add(groups["editor"])
    article = _article(editor)
    url = reverse("admin:content_article_change", args=[article.pk])

    client.force_login(editor)
    data = admin_form_fields(client.get(url).content, "article_form")
    prefix = next(k for k in data if k.endswith("-TOTAL_FORMS") and "editorialnote" in k)[
        : -len("-TOTAL_FORMS")
    ]
    data[f"{prefix}-0-body"] = "Falta la fecha del recital."
    client.post(url, data)
    note = EditorialNote.objects.get()
    assert (note.author, note.body) == (editor, "Falta la fecha del recital.")

    client.force_login(other)
    data = admin_form_fields(client.get(url).content, "article_form")
    data[f"{prefix}-0-body"] = "Reescrita por otra persona."
    data[f"{prefix}-0-DELETE"] = "on"
    data[f"{prefix}-1-body"] = "La fecha está en el afiche."
    client.post(url, data)
    assert list(EditorialNote.objects.order_by("pk").values_list("author__username", "body")) == [
        ("editor_test", "Falta la fecha del recital."),
        ("editora_dos", "La fecha está en el afiche."),
    ]

    client.force_login(editor)
    data = admin_form_fields(client.get(url).content, "article_form")
    data[f"{prefix}-0-body"] = "Falta la fecha y el lugar del recital."
    client.post(url, data)
    assert EditorialNote.objects.get(pk=note.pk).body == "Falta la fecha y el lugar del recital."


def test_another_persons_note_looks_locked_and_says_who_can_change_it(client, editor, groups):
    other = get_user_model().objects.create_user("editora_dos", password="pw", is_staff=True)
    other.groups.add(groups["editor"])
    article = _article(editor)
    item = {"content_type": ContentType.objects.get_for_model(Article), "object_id": article.pk}
    EditorialNote.objects.create(**item, author=other, body="Falta la fecha del recital.")
    EditorialNote.objects.create(**item, author=editor, body="La fecha está en el afiche.")

    client.force_login(editor)
    page = soup(client, reverse("admin:content_article_change", args=[article.pk]))
    boxes = {box.get_text(strip=True): box for box in page.select("textarea[name$='-body']")}
    theirs, mine = boxes["Falta la fecha del recital."], boxes["La fecha está en el afiche."]
    assert theirs.has_attr("disabled")
    notice = page.find(id=theirs["aria-describedby"])
    assert notice.get_text(strip=True) == "Solo la puede cambiar quien la escribió"
    assert not mine.has_attr("disabled") and not mine.has_attr("aria-describedby")
    assert page.get_text().count("Solo la puede cambiar quien la escribió") == 1


# El prefijo de las notas en el formulario de una pieza.
NOTES = "content-editorialnote-content_type-object_id"


def test_a_read_only_piece_offers_no_empty_note(client, autor, editor):
    """En «Vista poema», la autora lee las notas, pero no hay un cuadro vacío para escribir otra:
    no tendría botón para guardarla. En Cambios pedidos sí lo hay, y lo que escribe se guarda."""
    poem = make_poem(owner=autor, title="Umbral")
    workflow.perform_transition(poem, "submit", autor)
    EditorialNote.objects.create(item=poem, author=editor, body="Revisa la tercera estrofa.")
    url = reverse("admin:content_poem_change", args=[poem.pk])
    client.force_login(autor)

    page = soup(client, url)
    assert "Vista poema" in page.select_one("h1").get_text()
    notes = page.select_one(f"#{NOTES}-group")
    assert "Revisa la tercera estrofa." in notes.get_text(), "control: se leen las notas"
    assert notes.select("textarea") == []
    assert page.select_one(f"[name={NOTES}-TOTAL_FORMS]")["value"] == "1"

    workflow.perform_transition(poem, "request_changes", editor)
    # Control: en Cambios pedidos hay un cuadro vacío, además de la plantilla oculta con la que
    # «Agregar nota editorial adicional» suma otros.
    boxes = soup(client, url).select(f"#{NOTES}-group textarea:not([name*='__prefix__'])")
    assert [(box["name"], box.get_text(strip=True)) for box in boxes] == [(f"{NOTES}-1-body", "")]
    data = admin_form_fields(client.get(url).content, "poem_form")
    data[f"{NOTES}-1-body"] = "Ya la corregí."
    assert client.post(url, data).status_code == 302
    assert list(poem.editorial_notes.order_by("pk").values_list("author", "body")) == [
        (editor.pk, "Revisa la tercera estrofa."),
        (autor.pk, "Ya la corregí."),
    ]


MONTHS = (
    "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre"
).split()


def test_the_history_names_a_note_with_its_date_in_spanish(client, editor):
    """El «Histórico» guarda el nombre de la nota sin idioma activo: dice el mismo que la ficha,
    con la fecha en castellano."""
    poem = make_poem(owner=editor)
    url = reverse("admin:content_poem_change", args=[poem.pk])
    client.force_login(editor)
    data = admin_form_fields(client.get(url).content, "poem_form")
    data[f"{NOTES}-0-body"] = "Revisa la tercera estrofa."
    assert client.post(url, data).status_code == 302

    day = timezone.localtime(EditorialNote.objects.get().created_at)
    name = f"Nota de editor_test, {day.day} de {MONTHS[day.month - 1]} de {day.year}"
    assert name in soup(client, url).select_one(f"#{NOTES}-group").get_text()
    history = soup(client, reverse("admin:content_poem_history", args=[poem.pk]))
    assert f"“{name}”" in history.select_one("#change-history").get_text()


def test_the_migration_copies_title_and_actor_into_existing_entries(migrate):
    old = migrate("content", "0016_search_config_and_generated_vector")
    user = old.get_model("auth", "User").objects.create(username="editora")
    article = old.get_model("content", "Article").objects.create(
        slug="pieza", title="Pieza vieja", body="Texto", reading_time=1
    )
    content_type, _ = old.get_model("contenttypes", "ContentType").objects.get_or_create(
        app_label="content", model="article"
    )
    Transition = old.get_model("content", "EditorialTransition")
    for actor in (user, None):
        Transition.objects.create(
            content_type=content_type,
            object_id=article.pk,
            from_status="draft",
            to_status="in_review",
            actor=actor,
        )

    new = migrate("content", "0017_editorial_log_survives")
    entries = new.get_model("content", "EditorialTransition").objects.order_by("pk")
    assert list(entries.values_list("item_title", "actor_name")) == [
        ("Pieza vieja", "editora"),
        ("Pieza vieja", ""),
    ]
    with pytest.raises(DatabaseError), transaction.atomic():
        entries.update(note="otra cosa")


def test_a_note_never_leaves_the_panel(client, editor):
    """La nota de una pieza publicada se lee en su ficha del panel, y en ninguna página pública:
    ni en la pieza, ni en los listados, la portada, la búsqueda, el feed o el sitemap."""
    note = "Ojo: la tercera estrofa cojea"
    poem = make_published_poem(title="Umbral de ceniza", owner=editor)
    article = make_published_article(title="Correspondencias del puerto", owner=editor)
    for piece in (poem, article):
        EditorialNote.objects.create(item=piece, author=editor, body=note)
    search = reverse("site:search")
    # Cada página, con lo que la prueba espera ver en ella: así se sabe que es la que enseña
    # la pieza.
    pages = {
        poem.get_absolute_url(): poem.title,
        article.get_absolute_url(): article.title,
        reverse("site:home"): article.title,
        reverse("content:poem_index"): poem.title,
        reverse("content:text_archive"): article.title,
        f"{search}?q=Umbral": poem.title,
        reverse("feed"): article.title,
        reverse("sitemap"): article.get_absolute_url(),
    }
    for url, expected in pages.items():
        response = client.get(url)
        assert response.status_code == 200, url
        assert expected in response.content.decode(), url
        assert "estrofa cojea" not in response.content.decode(), url
    found = soup(client, f"{search}?q=cojea")
    assert poem.title not in found.text and article.title not in found.text

    client.force_login(editor)
    for piece in (poem, article):
        panel = reverse(f"admin:content_{piece._meta.model_name}_change", args=[piece.pk])
        assert note in soup(client, panel).text
