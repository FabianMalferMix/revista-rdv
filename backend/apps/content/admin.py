from collections import Counter

from django import forms
from django.contrib import admin, messages
from django.contrib.admin import helpers
from django.contrib.admin.widgets import AdminTextareaWidget
from django.contrib.contenttypes.admin import GenericTabularInline
from django.contrib.contenttypes.forms import BaseGenericInlineFormSet
from django.core.exceptions import PermissionDenied
from django.db import models, transaction
from django.db.models import Q
from django.template.response import TemplateResponse
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format
from django.utils.html import format_html, format_html_join
from django.utils.http import urlencode
from django.utils.text import get_text_list

from apps.people.roles import is_editor
from config.content_policy import ALLOWED_ATTRIBUTES, ALLOWED_TAGS
from config.panel import PanelWordingMixin, account_name, moved_message
from config.panel_agreement import agreement
from config.publishing import FrozenSlugAdminMixin, is_published
from config.staticfiles import TINYMCE_DIR

from . import services, workflow
from .models import (
    LEGAL_PAGES,
    Article,
    ArticleContributor,
    Collection,
    CollectionArticle,
    CollectionPoem,
    Edition,
    EditionEpigraph,
    EditionPart,
    EditorialItem,
    EditorialNote,
    EditorialStatus,
    EditorialTransition,
    Page,
    Poem,
    PoemContributor,
    ReviewedWork,
    Section,
    Tag,
    reading_place,
)
from .permissions import EDITABLE_BY_OWNER, can_edit_item


def tinymce_valid_elements():
    """La lista blanca del HTML de autor en la sintaxis de `valid_elements` de TinyMCE:
    «a[href|title],b,blockquote,…»."""
    return ",".join(
        f"{tag}[{'|'.join(sorted(ALLOWED_ATTRIBUTES[tag]))}]" if tag in ALLOWED_ATTRIBUTES else tag
        for tag in sorted(ALLOWED_TAGS)
    )


class RichTextWidget(forms.Textarea):
    """Textarea con editor TinyMCE (ver static/admin/richtext_init.js).

    TinyMCE va auto-hospedado en `static/vendor/tinymce-<versión>/` (sin CDN): su cargador
    perezoso resuelve tema/modelo/iconos/skin/plugins relativos a este archivo,
    por eso ese subárbol se sirve sin hash (ver config.staticfiles).

    Las etiquetas y atributos que admite el editor viajan en `data-valid-elements`, desde la
    misma lista que aplica nh3 al guardar: lo que el editor deja escribir es lo que se publica.
    """

    class Media:
        js = (
            f"{TINYMCE_DIR}tinymce.min.js",
            "admin/richtext_init.js",
        )

    def __init__(self, *args, **kwargs):
        attrs = kwargs.setdefault("attrs", {})
        attrs.setdefault("class", "richtext")
        attrs["data-valid-elements"] = tinymce_valid_elements()
        super().__init__(*args, **kwargs)


class CopiesRemoteImagesMixin:
    """Al guardar, copia a la biblioteca las imágenes de otro sitio del cuerpo, y lo dice: cuántas
    copió y, de cada una que no, por qué. Una imagen que no se copia no impide guardar."""

    def save_model(self, request, obj, form, change):
        obj.body, copies, failures = services.copy_remote_images(obj.body, request.user)
        super().save_model(request, obj, form, change)
        if len(copies) == 1:
            self.message_user(
                request,
                "Se copió una imagen de otro sitio a Recursos: el cuerpo ya muestra la copia.",
                level=messages.SUCCESS,
            )
        elif copies:
            self.message_user(
                request,
                f"Se copiaron {len(copies)} imágenes de otros sitios a Recursos: el cuerpo ya "
                "muestra las copias.",
                level=messages.SUCCESS,
            )
        for host, reason in failures:
            self.message_user(
                request,
                f"No se copió la imagen de {host} ({reason}): se quitó del cuerpo.",
                level=messages.WARNING,
            )


class SignedItemAdminForm(forms.ModelForm):
    """La ficha de un texto o de un poema. La dirección de una pieza de libro empieza por la de su
    publicación (`services.book_address`)."""

    def clean(self):
        cleaned = super().clean()
        # Sin la dirección en la ficha, la pieza ya se publicó y su dirección quedó fija.
        slug = cleaned.get("slug")
        book = cleaned.get("edition") if "edition" in self.fields else self.instance.edition
        if slug and book is not None:
            cleaned["slug"] = services.book_address(self.instance, slug, book)
        return cleaned


class ArticleAdminForm(SignedItemAdminForm):
    class Meta:
        model = Article
        fields = "__all__"
        widgets = {"body": RichTextWidget()}


class PoemAdminForm(SignedItemAdminForm):
    """El cuerpo del poema es texto plano (sin editor rico): lo que se escribe, queda."""

    class Meta:
        model = Poem
        fields = "__all__"
        widgets = {"body": forms.Textarea(attrs={"rows": 24, "class": "poem-source"})}


LEGAL_PAGE_NOTICE = (
    "Página legal: el pie de todas las páginas y los formularios enlazan a ella. Se puede "
    "editar su título y su texto, pero no cambiar su dirección, despublicarla ni borrarla."
)


class PageAdminForm(forms.ModelForm):
    class Meta:
        model = Page
        fields = "__all__"
        widgets = {"body": RichTextWidget()}


class ArticleContributorInline(admin.TabularInline):
    model = ArticleContributor
    extra = 1
    autocomplete_fields = ["contributor"]


class PoemContributorInline(admin.TabularInline):
    model = PoemContributor
    extra = 1
    autocomplete_fields = ["contributor"]


class ReviewedWorkInline(admin.TabularInline):
    model = ReviewedWork
    extra = 1
    autocomplete_fields = ["work"]


LOCKED_NOTE = "Solo la puede cambiar quien la escribió"


class LockedNoteWidget(AdminTextareaWidget):
    """El cuadro de una nota ajena: en gris (admin/editorial_notes.css) y con el motivo debajo,
    que el lector de pantalla anuncia con el cuadro."""

    def __init__(self, attrs=None):
        super().__init__({"class": "vLargeTextField nota-ajena", **(attrs or {})})

    def render(self, name, value, attrs=None, renderer=None):
        notice = f"{attrs['id']}-aviso"
        textarea = super().render(name, value, {**attrs, "aria-describedby": notice}, renderer)
        return format_html(
            '{}<p class="nota-ajena-aviso" id="{}">{}</p>', textarea, notice, LOCKED_NOTE
        )


class EditorialNoteFormSet(BaseGenericInlineFormSet):
    """Las notas de otra persona se leen, pero no se editan ni se borran."""

    request = None

    def add_fields(self, form, index):
        super().add_fields(form, index)
        if form.instance.pk and form.instance.author_id != self.request.user.pk:
            form.fields["body"].widget = LockedNoteWidget()
            for field in form.fields.values():
                field.disabled = True


class EditorialNoteInline(GenericTabularInline):
    model = EditorialNote
    formset = EditorialNoteFormSet
    extra = 1
    # El autor es quien la escribe (EditorialItemAdmin.save_formset), no un desplegable, y se lee
    # por su nombre.
    exclude = ["author"]
    readonly_fields = ["author_name", "created_at"]
    author_name = account_name(EditorialNote, "author")
    # La clase con la que admin/editorial_notes.css ajusta la tabla al ancho de la ficha.
    classes = ["notas-editoriales"]

    class Media:
        css = {"all": ["admin/editorial_notes.css"]}

    def get_queryset(self, request):
        # Cada nota se nombra y se firma con su autor: llega en la misma consulta, no en una
        # por nota.
        return super().get_queryset(request).select_related("author")

    def get_formset(self, request, obj=None, **kwargs):
        formset = super().get_formset(request, obj, **kwargs)
        return type(formset.__name__, (formset,), {"request": request})

    def get_extra(self, request, obj=None, **kwargs):
        # En una ficha que quien entra no puede editar no hay fila para escribir una nota. Django
        # le quita la fila nueva a un inline así después de armar sus formularios, y quien no
        # puede cambiar las notas la vería vacía y sin botón para guardarla.
        piece_admin = self.admin_site.get_model_admin(self.parent_model)
        if obj is not None and not piece_admin.has_change_permission(request, obj):
            return 0
        return super().get_extra(request, obj, **kwargs)


class EditorialTransitionInline(GenericTabularInline):
    model = EditorialTransition
    extra = 0
    can_delete = False
    fields = ["from_status", "to_status", "actor_name", "note", "created_at"]
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False


def _action_permission(transition):
    """El permiso del panel que pide una acción: el de cambiar la pieza si la transición es de la
    dueña (enviar a revisión) y, si no, el de revisar o publicar."""
    who = workflow.TRANSITIONS[transition].who
    return "change" if workflow.OWNER in who else who[0]


def failure_notice(item, exc):
    """El aviso de lo que una acción no movió: su nombre y, tras él, el motivo, que sigue la
    frase."""
    reason = str(exc)
    return f"{item}: {reason[:1].lower()}{reason[1:]}"


# Los estados en que lo que se mueve se ve, o se verá a su hora: tras moverse ahí, el panel avisa
# de lo que no se verá (`EditorialItemAdmin.unseen_notices`).
SHOWN_STATUSES = frozenset({EditorialStatus.PUBLISHED, EditorialStatus.SCHEDULED})


class ScheduleForm(forms.Form):
    """La fecha que pide «Programar»: sin ella una pieza programada no saldría nunca."""

    published_at = forms.DateTimeField(
        label="Fecha de publicación",
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
    )

    def clean_published_at(self):
        when = self.cleaned_data["published_at"]
        if when <= timezone.now():
            raise forms.ValidationError("La fecha tiene que ser futura.")
        return when


class DuplicateForm(forms.Form):
    """Dónde va la copia que hace «Duplicar en un libro…»: el libro, entre `books`, y, si se quiere,
    una de sus partes."""

    edition = forms.ModelChoiceField(queryset=Edition.objects.none(), label="Libro")
    part = forms.ModelChoiceField(
        queryset=EditionPart.objects.none(),
        required=False,
        label="Parte",
        empty_label="Sin parte",
    )

    def __init__(self, *args, books, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["edition"].queryset = books
        # Cada parte se nombra con su libro delante, como en la ficha de una pieza.
        self.fields["part"].queryset = (
            EditionPart.objects.filter(edition__in=books)
            .select_related("edition__publication")
            .order_by("edition__publication__title", "edition", "pk")
        )

    def clean(self):
        cleaned = super().clean()
        book, part = cleaned.get("edition"), cleaned.get("part")
        if book is not None and part is not None and part.edition_id != book.pk:
            self.add_error("part", "Esa parte es de otro libro.")
        return cleaned


def duplicated_message(model, copies, book):
    """El aviso de «Duplicar en un libro…»: cuántas piezas se duplicaron y dónde, con un enlace a
    la ficha de cada copia: «Se duplicó 1 poema en “Nombre del libro”: I.»."""
    opts = model._meta
    count = len(copies)
    if count == 1:
        lead = f"Se duplicó 1 {opts.verbose_name}"
    else:
        lead = f"Se duplicaron {count} {opts.verbose_name_plural}"
    links = format_html_join(
        ", ",
        '<a href="{}">{}</a>',
        (
            (
                reverse(f"admin:{opts.app_label}_{opts.model_name}_change", args=[copy.pk]),
                copy.title,
            )
            for copy in copies
        ),
    )
    return format_html("{} en “{}”: {}.", lead, book, links)


class EditorialItemAdmin(FrozenSlugAdminMixin, PanelWordingMixin, admin.ModelAdmin):
    """Base para piezas del flujo editorial (Article, Poem, Edition).

    Concentra los permisos por objeto y estado, el dueño automático y las
    acciones de transición; las subclases solo declaran campos e inlines.
    """

    def save_formset(self, request, form, formset, change):
        if formset.model is not EditorialNote:
            return super().save_formset(request, form, formset, change)
        for note in formset.save(commit=False):
            if note.pk is None:
                note.author = request.user
            note.save()
        for note in formset.deleted_objects:
            note.delete()

    # Todo cambio de estado pasa por estas acciones (perform_transition, con guardas
    # de permiso y de estado, y bitácora). El desplegable `status` es readonly (ver get_readonly_fields).
    actions = [
        "do_submit",
        "do_request_changes",
        "do_accept",
        "do_reject",
        "do_reopen",
        "do_schedule",
        "do_unschedule",
        "do_publish",
        "do_unpublish",
        "do_archive",
        "do_restore",
    ]

    # Las acciones de revisar y publicar piden su permiso de Django (`allowed_permissions`):
    # quien no lo tiene no las ve en el desplegable, y perform_transition vuelve a mirarlo.
    def has_review_permission(self, request):
        return request.user.has_perm(workflow.permission_for(self.model, workflow.REVIEW))

    def has_publish_permission(self, request):
        return request.user.has_perm(workflow.permission_for(self.model, workflow.PUBLISH))

    # ── Permisos por objeto y estado ─────────────────────────
    def save_model(self, request, obj, form, change):
        # Al crear, el dueño es quien lo crea (habilita "mis borradores").
        if not change and not obj.owner_id:
            obj.owner = request.user
        super().save_model(request, obj, form, change)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if is_editor(request.user):
            return qs
        return qs.filter(owner=request.user)  # el autor solo ve lo suyo

    # Las comprobaciones por rol y estado se suman al permiso de modelo de Django, que se mira
    # primero (`super()`): a quien se le retira `content.change_article` deja de poder cambiar
    # textos aunque siga en el grupo editor.
    def has_change_permission(self, request, obj=None):
        if not super().has_change_permission(request, obj):
            return False
        if obj is None:
            return True
        return is_editor(request.user) or can_edit_item(request.user, obj)

    def has_delete_permission(self, request, obj=None):
        return super().has_delete_permission(request, obj) and is_editor(request.user)

    def get_readonly_fields(self, request, obj=None):
        # `status` es readonly SIEMPRE (también para editores): solo cambia por las
        # acciones de transición, que aplican guardas y dejan rastro en la bitácora.
        ro = [*super().get_readonly_fields(request, obj), "status"]
        if not is_editor(request.user):
            # El autor tampoco toca la fecha de publicación.
            ro.append("published_at")
        if self.owner_is_fixed(request, obj):
            # El dueño que no se cambia en la ficha se lee por su nombre.
            ro.append("owner_name")
        return ro

    def get_exclude(self, request, obj=None):
        exclude = list(super().get_exclude(request, obj) or [])
        if self.owner_is_fixed(request, obj):
            exclude.append("owner")
        return exclude

    def owner_is_fixed(self, request, obj):
        """Si el dueño de la pieza no se cambia en su ficha: el autor no lo cambia nunca."""
        return not is_editor(request.user)

    owner_name = account_name(EditorialItem, "owner")

    def _run(self, request, queryset, name, **kwargs):
        moved = []
        for item in queryset:
            try:
                workflow.perform_transition(item, name, request.user, **kwargs)
            except (PermissionDenied, ValueError) as exc:
                self.message_user(request, failure_notice(item, exc), level=messages.WARNING)
                continue
            moved.append(item)
        if moved:
            target = workflow.TRANSITIONS[name].target
            self.message_user(
                request, moved_message(self.model, len(moved), target.label), level=messages.SUCCESS
            )
            self.warn_unseen(request, moved, target)

    def warn_unseen(self, request, items, target):
        """Tras publicar o programar, un aviso por lo que no se verá."""
        if target in SHOWN_STATUSES:
            for notice in self.unseen_notices(items):
                self.message_user(request, notice, level=messages.WARNING)

    def unseen_notices(self, items):
        """Los avisos de lo que se publicó o se programó y no se verá: lo saben las fichas que
        dependen de otra pieza para verse."""
        return []

    # Lo que dice la página de «Programar…» de lo que se programa.
    schedule_help = "Solo se programan las aprobadas; las demás se quedan como están."

    @admin.action(description="Enviar a revisión", permissions=[_action_permission("submit")])
    def do_submit(self, request, queryset):
        self._run(request, queryset, "submit")

    @admin.action(description="Pedir cambios", permissions=[_action_permission("request_changes")])
    def do_request_changes(self, request, queryset):
        self._run(request, queryset, "request_changes")

    @admin.action(description="Aceptar", permissions=[_action_permission("accept")])
    def do_accept(self, request, queryset):
        self._run(request, queryset, "accept")

    @admin.action(description="Rechazar", permissions=[_action_permission("reject")])
    def do_reject(self, request, queryset):
        self._run(request, queryset, "reject")

    @admin.action(
        description="Rechazada: reabrir (vuelve a borrador)",
        permissions=[_action_permission("reopen")],
    )
    def do_reopen(self, request, queryset):
        self._run(request, queryset, "reopen")

    @admin.action(description="Programar…", permissions=[_action_permission("schedule")])
    def do_schedule(self, request, queryset):
        """Una página intermedia pide la fecha; al confirmarla, programa con ella."""
        form = ScheduleForm(request.POST if "apply" in request.POST else None)
        if form.is_valid():
            when = form.cleaned_data["published_at"]
            self._run(request, queryset, "schedule", when=when)
            self.message_user(
                request,
                f"Fecha de publicación: {date_format(timezone.localtime(when), 'j F Y, H:i')}.",
            )
            return None
        return TemplateResponse(
            request,
            "admin/content/schedule.html",
            {
                **self.admin_site.each_context(request),
                "title": "Programar la publicación",
                "opts": self.model._meta,
                "queryset": queryset,
                "form": form,
                "schedule_help": self.schedule_help,
                "action_checkbox_name": helpers.ACTION_CHECKBOX_NAME,
            },
        )

    @admin.action(
        description="Programada: desprogramar (vuelve a aprobada)",
        permissions=[_action_permission("unschedule")],
    )
    def do_unschedule(self, request, queryset):
        self._run(request, queryset, "unschedule")

    @admin.action(description="Publicar", permissions=[_action_permission("publish")])
    def do_publish(self, request, queryset):
        self._run(request, queryset, "publish")

    @admin.action(
        description="Despublicar (volver a borrador)", permissions=[_action_permission("unpublish")]
    )
    def do_unpublish(self, request, queryset):
        self._run(request, queryset, "unpublish")

    @admin.action(description="Archivar", permissions=[_action_permission("archive")])
    def do_archive(self, request, queryset):
        self._run(request, queryset, "archive")

    @admin.action(
        description="Restaurar (archivado → publicado)", permissions=[_action_permission("restore")]
    )
    def do_restore(self, request, queryset):
        self._run(request, queryset, "restore")


# Lo que dice dónde va una pieza en su libro. Va tras los campos de la pieza, no delante del
# título: la mayoría de los poemas y de los textos van sueltos.
BOOK_FIELDS = ["edition", "part", "position", "in_listings"]


class BookListFilter(admin.RelatedOnlyFieldListFilter):
    """El filtro por libro de las listas de textos y de poemas: los libros de las piezas que la
    lista le enseña a quien entra, nombrados por su publicación en la misma consulta, y las piezas
    sueltas."""

    def __init__(self, field, request, params, model, model_admin, field_path):
        super().__init__(field, request, params, model, model_admin, field_path)
        self.empty_value_display = "Sin libro"

    def field_choices(self, field, request, model_admin):
        books = model_admin.get_queryset(request).values("edition")
        return [
            (book.pk, str(book))
            for book in Edition.objects.filter(pk__in=books).select_related("publication")
        ]


class SignedItemAdmin(EditorialItemAdmin):
    """Base de las fichas de lo que se firma (Article, Poem): suman su libro, su parte, su posición
    y la casilla de las listas, y una pieza de libro se nombra con su libro."""

    # El libro de una pieza no cambia desde que se publicó: la pieza pasaría a leerse en otro
    # libro, o suelta. Para llevarla a otro libro se duplica.
    frozen_fields = ("slug", "edition")

    actions = [*EditorialItemAdmin.actions, "do_duplicate"]

    # Lo que dice la página de «Duplicar en un libro…» de lo que lleva cada copia.
    duplicate_help = (
        "Cada copia nace en borrador y es de la dueña del libro. Lleva lo que se escribe en la "
        "ficha y las firmas en su orden, pero no la dirección, la bitácora, las notas, la fecha "
        "ni las colecciones del original, que no cambia."
    )

    @admin.action(description="Duplicar en un libro…", permissions=["add"])
    def do_duplicate(self, request, queryset):
        """Una página intermedia pide el libro y, si se quiere, la parte; al confirmarla, duplica
        allí cada pieza (`services.duplicate_into_book`) en el orden en que se leen, todas o
        ninguna, y el aviso enlaza la ficha de cada copia."""
        pieces = sorted(queryset, key=reading_place)
        books = self.book_choices(request)
        form = DuplicateForm(request.POST if "apply" in request.POST else None, books=books)
        if form.is_valid():
            book, part = form.cleaned_data["edition"], form.cleaned_data["part"]
            with transaction.atomic():
                copies = [services.duplicate_into_book(piece, book, part) for piece in pieces]
            self.message_user(
                request, duplicated_message(self.model, copies, book), level=messages.SUCCESS
            )
            return None
        return TemplateResponse(
            request,
            "admin/content/duplicate.html",
            {
                **self.admin_site.each_context(request),
                "title": "Duplicar en un libro",
                "opts": self.model._meta,
                "queryset": pieces,
                "form": form,
                "duplicate_help": self.duplicate_help,
                "action_checkbox_name": helpers.ACTION_CHECKBOX_NAME,
            },
        )

    @admin.display(description="libro", ordering="edition__publication__title")
    def book(self, obj):
        return obj.edition

    def get_queryset(self, request):
        # La lista, sus acciones y el autocompletado nombran cada pieza con su libro: llega con
        # ella, no en una consulta por fila.
        return super().get_queryset(request).with_book()

    def unseen_notices(self, pieces):
        # Una pieza de un libro sin publicar no se ve hasta que se publique el libro: un aviso por
        # libro, con el libro y su publicación ya cargados (`with_book`).
        hidden = {}
        for piece in pieces:
            if piece.edition_id is not None and not is_published(piece.edition):
                hidden.setdefault(piece.edition, []).append(piece)
        for book, in_book in hidden.items():
            if len(in_book) == 1:
                yield f"{in_book[0]}: no se verá hasta que su libro esté publicado."
            else:
                yield (
                    f"{len(in_book)} {self.model._meta.verbose_name_plural} de “{book}” no se "
                    "verán hasta que el libro esté publicado."
                )

    def book_choices(self, request):
        """Los libros en que quien entra pone piezas: la editora, en todos; la autora, en los suyos
        que puede editar."""
        books = Edition.objects.select_related("publication")
        if is_editor(request.user):
            return books
        return books.filter(owner=request.user, status__in=EDITABLE_BY_OWNER)

    def owner_is_fixed(self, request, obj):
        # La dueña de una pieza de libro es la del libro: se cambia en la ficha del libro.
        return super().owner_is_fixed(request, obj) or (
            obj is not None and obj.edition_id is not None
        )

    def get_readonly_fields(self, request, obj=None):
        ro = super().get_readonly_fields(request, obj)
        if not is_editor(request.user):
            # Si la pieza sale también en las listas lo decide la editora. Y dónde va en su libro
            # lo cambia quien puede editar el libro: con el libro en revisión, la autora no lo
            # reordena desde la ficha de una pieza.
            fixed = ["in_listings"]
            if obj is not None and obj.edition_id is not None:
                if not can_edit_item(request.user, obj.edition):
                    fixed += ["edition", "part", "position"]
            ro += [name for name in fixed if name not in ro]
        return ro

    def get_fields(self, request, obj=None):
        fields = super().get_fields(request, obj)
        book = [name for name in BOOK_FIELDS if name in fields]
        fields = [name for name in fields if name not in book]
        after = fields.index("seo_description") + 1
        return [*fields[:after], *book, *fields[after:]]

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        # Cada libro se nombra por su publicación, y cada parte por su libro: llegan con la lista
        # de opciones, no en una consulta por opción. Se ofrecen los libros de `book_choices` y
        # sus partes.
        if db_field.name == "edition":
            kwargs["queryset"] = self.book_choices(request)
        elif db_field.name == "part":
            parts = EditionPart.objects.select_related("edition__publication").order_by(
                "edition__publication__title", "edition", "pk"
            )
            if not is_editor(request.user):
                parts = parts.filter(edition__in=self.book_choices(request))
            kwargs["queryset"] = parts
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def get_formset_kwargs(self, request, obj, inline, prefix):
        kwargs = super().get_formset_kwargs(request, obj, inline, prefix)
        # La ficha nueva que abre «Añadir poema a este libro» llega con su firma propuesta. Solo
        # al pedirla: al guardar, una fila igual a la propuesta contaría como sin cambios, y no
        # se guardaría.
        if (
            request.method == "GET"
            and obj.pk is None
            and inline.model is self.model.authors.through
        ):
            byline = self.proposed_byline(request)
            if byline is not None:
                kwargs["initial"] = [{"contributor": byline.pk}]
        return kwargs

    def proposed_byline(self, request):
        """La firma que se propone a la pieza nueva del libro que trae la dirección (`?edition=`),
        si quien entra pone piezas en ese libro."""
        pk = request.GET.get("edition", "")
        book = self.book_choices(request).filter(pk=pk).first() if pk.isdigit() else None
        return book.proposed_byline() if book is not None else None

    def save_model(self, request, obj, form, change):
        services.take_book_owner(obj)
        super().save_model(request, obj, form, change)


@admin.register(Article)
class ArticleAdmin(CopiesRemoteImagesMixin, SignedItemAdmin):
    form = ArticleAdminForm
    list_display = ["title", "book", "type", "status", "published_at"]
    list_filter = ["status", "type", "section", ("edition", BookListFilter)]
    search_fields = ["title", "subtitle", "body", "edition__publication__title"]
    prepopulated_fields = {"slug": ("title",)}
    autocomplete_fields = ["section", "owner", "cover_image", "og_image"]
    filter_horizontal = ["tags"]
    readonly_fields = ["reading_time", "created_at", "updated_at"]
    inlines = [
        ArticleContributorInline,
        ReviewedWorkInline,
        EditorialNoteInline,
        EditorialTransitionInline,
    ]


@admin.register(Poem)
class PoemAdmin(SignedItemAdmin):
    form = PoemAdminForm
    list_display = ["title", "book", "status", "published_at"]
    list_filter = ["status", ("edition", BookListFilter)]
    search_fields = ["title", "body", "edition__publication__title"]
    prepopulated_fields = {"slug": ("title",)}
    autocomplete_fields = ["owner", "recording", "og_image"]
    readonly_fields = ["created_at", "updated_at"]
    inlines = [
        PoemContributorInline,
        EditorialNoteInline,
        EditorialTransitionInline,
    ]

    # Un poema suma su registro a lo que la copia no lleva: graba una versión, y la copia es otra.
    duplicate_help = (
        "Cada copia nace en borrador y es de la dueña del libro. Lleva lo que se escribe en la "
        "ficha y las firmas en su orden, pero no la dirección, la bitácora, las notas, la fecha, "
        "las colecciones ni el registro del original, que no cambia."
    )


# Los epígrafes y las partes van apilados, cada fila con sus campos uno bajo otro: en una tabla,
# el cuadro del texto empujaría la fuente fuera de la ficha, a 951 px y en el teléfono.
class EditionEpigraphInline(admin.StackedInline):
    model = EditionEpigraph
    extra = 1
    formfield_overrides = {models.TextField: {"widget": AdminTextareaWidget(attrs={"rows": 3})}}


class EditionPartInline(admin.StackedInline):
    model = EditionPart
    extra = 1
    formfield_overrides = {models.TextField: {"widget": AdminTextareaWidget(attrs={"rows": 3})}}


class BookPieceInline(admin.TabularInline):
    """Las piezas del libro en su ficha, para ordenarlo: la parte y la posición de cada una. Aquí no
    se añaden ni se borran: se añaden con los enlaces de la ficha y se borran desde la suya. Se
    cambian mientras se pueda cambiar el libro; con el libro en revisión, la autora las lee."""

    fk_name = "edition"
    fields = ["piece_title", "status", "part", "position"]
    readonly_fields = ["piece_title", "status", "part_title"]
    ordering = ["position", "created_at"]
    extra = 0
    can_delete = False
    # La clase con la que admin/book_index.css quita de cada fila el nombre que Django escribe
    # encima: repetiría su título.
    classes = ["tabla-del-libro"]

    def has_add_permission(self, request, obj=None):
        return False

    def get_queryset(self, request):
        # Django escribe sobre cada fila el nombre de su pieza, que lleva el de su libro, y quien
        # solo lee el libro lee también su parte: llegan en la misma consulta, no en otras por
        # pieza.
        return super().get_queryset(request).with_book().select_related("part")

    def get_fields(self, request, obj=None):
        # Quien no puede cambiar el libro lee la parte de cada pieza como la elige quien lo ordena:
        # por su título, sin el del libro, que es el de la ficha.
        book_admin = self.admin_site.get_model_admin(self.parent_model)
        if obj is not None and not book_admin.has_change_permission(request, obj):
            return ["piece_title", "status", "part_title", "position"]
        return super().get_fields(request, obj)

    @admin.display(description="título")
    def piece_title(self, piece):
        opts = piece._meta
        url = reverse(
            f"{self.admin_site.name}:{opts.app_label}_{opts.model_name}_change", args=[piece.pk]
        )
        return format_html('<a href="{}">{}</a>', url, piece.title)

    @admin.display(description="parte")
    def part_title(self, piece):
        return piece.part.title if piece.part else self.get_empty_value_display()

    def get_formset(self, request, obj=None, **kwargs):
        formset = super().get_formset(request, obj, **kwargs)
        # Cada fila elige entre las partes de este libro, que se leen una vez para todas: sin las
        # opciones fijas, cada desplegable haría su consulta. Se nombran sin el libro, que es el
        # de la ficha. Quien solo lee el libro no tiene desplegable.
        part = formset.form.base_fields.get("part")
        if part is not None:
            part.queryset = EditionPart.objects.filter(edition=obj)
            part.choices = [("", part.empty_label), *((p.pk, p.title) for p in part.queryset)]
        return formset


class EditionPoemInline(BookPieceInline):
    model = Poem
    verbose_name = "poema del libro"
    verbose_name_plural = "poemas del libro"


class EditionArticleInline(BookPieceInline):
    model = Article
    verbose_name = "texto del libro"
    verbose_name_plural = "textos del libro"


# El orden en que los avisos cuentan las piezas de un libro: los poemas y los textos, como el
# índice del libro.
PIECE_MODELS = (Poem, Article)


def pieces_in_words(pieces):
    """Cuántas piezas hay de cada clase, en palabras: «38 poemas y 1 texto»."""
    counts = Counter(type(piece) for piece in pieces)
    words = []
    for model in PIECE_MODELS:
        if count := counts[model]:
            singular, plural = model.piece_names
            words.append(f"{count} {singular if count == 1 else plural}")
    return get_text_list(words, "y")


def kept_in_words(pieces):
    """Las piezas que quedaron como estaban, por estado: «Quedaron como estaban: en «Borrador», 2
    poemas; en «En revisión», 1 texto.»."""
    by_status = {}
    for piece in pieces:
        by_status.setdefault(piece.status, []).append(piece)
    stretches = [
        f"en «{status.label}», {pieces_in_words(by_status[status])}"
        for status in EditorialStatus
        if status in by_status
    ]
    lead = "Quedó como estaba" if len(pieces) == 1 else "Quedaron como estaban"
    return f"{lead}: {'; '.join(stretches)}."


def book_move_message(book, name, move):
    """Lo que dice el panel de un libro que se movió con sus piezas (un `BookMove`): adónde pasó,
    con cuántas de cada clase, y cuáles quedaron como estaban."""
    target = workflow.TRANSITIONS[name].target.label
    if move.book_moved:
        text = f"“{book}” pasó a «{target}»"
        if move.moved:
            text += f" con {pieces_in_words(move.moved)}"
        text += "."
        if name in workflow.BOOK_ONLY:
            text += " Sus piezas conservan su estado."
    else:
        # Publicar un libro ya publicado publica solo sus piezas.
        ending = agreement(book._meta.verbose_name)["ending"]
        text = f"“{book}” ya estaba publicad{ending}: "
        if move.moved:
            verb = "se publicó" if len(move.moved) == 1 else "se publicaron"
            text += f"{verb} {pieces_in_words(move.moved)}."
        else:
            text += "no se publicó ninguna pieza."
    if move.kept:
        text += f" {kept_in_words(move.kept)}"
    return text


class BookPartsForm(forms.Form):
    """Lo que se publica de un libro con «Publicar…»: las piezas aprobadas o programadas de las
    partes marcadas, que llegan todas marcadas. Las piezas sin parte se marcan con «Sin parte».
    La página marca además cada libro que ofrece (`offered`): un libro sin casillas marcadas y sin
    la marca no estaba en ella."""

    NO_PART = "sin-parte"

    parts = forms.MultipleChoiceField(
        label="Partes que se publican", required=False, widget=forms.CheckboxSelectMultiple
    )
    offered = forms.BooleanField(required=False, initial=True, widget=forms.HiddenInput)

    def __init__(self, *args, choices, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["parts"].choices = choices
        self.fields["parts"].initial = [value for value, _ in choices]

    def was_offered(self):
        """Si la página que se envió ofrecía este libro con sus partes."""
        return bool(self["offered"].data)

    def chosen_parts(self):
        """Las partes marcadas, como las pide `perform_book_transition`: sus pk, y None por las
        piezas sin parte."""
        return [
            None if value == self.NO_PART else int(value) for value in self.cleaned_data["parts"]
        ]


# Lo que dice el campo de la publicación a la autora, que no ve el catálogo.
AUTHOR_PUBLICATION_HELP = (
    "Las publicaciones del catálogo en que participas y que aún no son un libro. Si la tuya no "
    "está, pide al equipo que abra su ficha en el catálogo."
)


@admin.register(Edition)
class EditionAdmin(EditorialItemAdmin):
    """El libro: su publicación del catálogo, lo que va antes y después de sus piezas, y sus
    partes. Lo arma su dueña, que lo crea sobre una publicación en que participa, y desde su ficha
    le añade poemas y textos y los ordena: la ficha enseña su índice. Sus acciones mueven el libro
    con sus piezas (`workflow.perform_book_transition`), y «Publicar…» pregunta antes qué partes
    se publican."""

    class Media:
        css = {"all": ["admin/book_index.css"]}

    list_display = ["book_title", "status", "published_at"]
    list_filter = ["status"]
    list_select_related = ["publication"]
    search_fields = ["publication__title"]
    autocomplete_fields = ["owner"]
    readonly_fields = ["created_at", "updated_at"]
    # La publicación no cambia desde que el libro se publicó: el libro pasaría a otra página.
    frozen_fields = ("publication",)
    inlines = [
        EditionPoemInline,
        EditionArticleInline,
        EditionEpigraphInline,
        EditionPartInline,
        EditorialNoteInline,
        EditorialTransitionInline,
    ]

    @admin.display(description="título", ordering="publication__title")
    def book_title(self, obj):
        return obj.title

    def get_form(self, request, obj=None, change=False, **kwargs):
        form = super().get_form(request, obj, change=change, **kwargs)
        publication = form.base_fields.get("publication")
        if publication is not None:
            # Una publicación es a lo más un libro: se ofrecen las que no lo son, y la suya. A la
            # autora, las que no lo son entre las que participa la persona de su cuenta.
            free = Q(edition__isnull=True)
            if not is_editor(request.user):
                free &= Q(participants__user=request.user)
                publication.help_text = AUTHOR_PUBLICATION_HELP
            if obj is not None:
                free |= Q(edition=obj)
            publication.queryset = publication.queryset.filter(free).distinct()
        return form

    def get_inlines(self, request, obj):
        inlines = super().get_inlines(request, obj)
        if obj is None:
            # Un libro que todavía no se guarda no tiene piezas que ordenar.
            return [inline for inline in inlines if not issubclass(inline, BookPieceInline)]
        return inlines

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if change and "owner" in form.changed_data:
            services.pieces_follow_book_owner(obj)

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        # Con las piezas ya en su sitio, sus posiciones vuelven a ir de 10 en 10.
        services.renumber_book(form.instance)

    def render_change_form(self, request, context, add=False, change=False, form_url="", obj=None):
        if obj is not None:
            # El índice de la ficha: todas las piezas, también las que no están publicadas, sin
            # su cuerpo.
            context["book_pieces"] = obj.reading_order(
                Poem.objects.for_index(), Article.objects.for_index()
            )
        if obj is not None and self.has_change_permission(request, obj):
            context["add_piece_links"] = self.add_piece_links(request, obj)
        return super().render_change_form(request, context, add, change, form_url, obj)

    schedule_help = (
        "Solo se programan los libros aprobados, y con cada uno, sus piezas aprobadas, en la misma "
        "fecha. Lo demás se queda como está."
    )

    def _run(self, request, queryset, name, **kwargs):
        for book in queryset:
            self._move_book(request, book, name, **kwargs)

    def _move_book(self, request, book, name, **kwargs):
        """Mueve un libro con sus piezas y lo dice en un aviso, con cuántas se movieron y cuántas
        quedaron como estaban; si no se movió nada, el aviso dice por qué."""
        try:
            move = workflow.perform_book_transition(book, name, request.user, **kwargs)
        except (PermissionDenied, ValueError) as exc:
            self.message_user(request, failure_notice(book, exc), level=messages.WARNING)
            return
        level = messages.SUCCESS if move.book_moved or move.moved else messages.WARNING
        self.message_user(request, book_move_message(book, name, move), level=level)
        self.warn_unseen(request, [book], workflow.TRANSITIONS[name].target)

    def unseen_notices(self, books):
        # Un libro se lee en la página de su publicación del catálogo, que llega con él
        # (`list_select_related`): sin ella publicada, no se ve.
        for book in books:
            if not is_published(book.publication):
                yield f"{book}: no se verá hasta que su publicación del catálogo esté publicada."

    @admin.action(description="Publicar…", permissions=[_action_permission("publish")])
    def do_publish(self, request, queryset):
        """Una página intermedia pide, de cada libro, las partes cuyas piezas se publican; al
        confirmarla, publica cada libro, si no lo estaba, con las de las suyas."""
        data = request.POST if "apply" in request.POST else None
        books = [self.publish_choices(book, data) for book in queryset]
        if data is not None and all(b["form"] is None or b["form"].is_valid() for b in books):
            for b in books:
                parts = b["form"].chosen_parts() if b["form"] is not None else None
                self._move_book(request, b["book"], "publish", parts=parts)
            return None
        return TemplateResponse(
            request,
            "admin/content/publish_book.html",
            {
                **self.admin_site.each_context(request),
                "title": "Publicar el libro" if len(books) == 1 else "Publicar los libros",
                "opts": self.model._meta,
                "books": books,
                "action_checkbox_name": helpers.ACTION_CHECKBOX_NAME,
            },
        )

    def publish_choices(self, book, data=None):
        """Lo que la página de «Publicar…» dice de un libro: por qué no se puede publicar o, si se
        puede, sus partes, cada una con cuántas de sus piezas están aprobadas o programadas y
        cuántas tiene. Las partes van en el orden del libro, y al final, sus piezas sin parte. Un
        libro que la página enviada no ofrecía se ofrece otra vez (`offered_late`)."""
        wrong_state = workflow.book_wrong_state(book, "publish")
        if wrong_state is not None:
            return {
                "book": book,
                "wrong_state": wrong_state,
                "form": None,
                "rows": [],
                "offered_late": False,
            }
        ready = workflow.TRANSITIONS["publish"].sources
        counts = {}
        for piece in book.reading_order(Poem.objects.for_index(), Article.objects.for_index()):
            in_part = counts.setdefault(piece.part, {"ready": 0, "total": 0})
            in_part["total"] += 1
            if piece.status in ready:
                in_part["ready"] += 1
        if None in counts:
            counts[None] = counts.pop(None)
        choices = [
            (str(part.pk), part.title) if part else (BookPartsForm.NO_PART, "Sin parte")
            for part in counts
        ]
        form = BookPartsForm(data, prefix=f"libro-{book.pk}", choices=choices)
        offered_late = form.is_bound and not form.was_offered()
        if offered_late:
            # Al abrir la página el libro no se podía publicar y no tenía casillas: no se publica
            # sin ninguna pieza, sino que se ofrece ahora, con todas sus partes marcadas.
            form = BookPartsForm(prefix=f"libro-{book.pk}", choices=choices)
        rows = [(option, counts[part]) for option, part in zip(form["parts"], counts, strict=True)]
        return {
            "book": book,
            "wrong_state": None,
            "form": form,
            "rows": rows,
            "offered_late": offered_late,
        }

    def add_piece_links(self, request, book):
        """«Añadir poema a este libro» y «Añadir texto a este libro», a quien puede añadirlos: la
        ficha nueva llega con el libro, la parte de la última pieza y la posición siguiente."""
        part, position = book.next_place()
        place = {"edition": book.pk, "position": position}
        if part is not None:
            place["part"] = part
        links = []
        for model, label in (
            (Poem, "Añadir poema a este libro"),
            (Article, "Añadir texto a este libro"),
        ):
            if self.admin_site.get_model_admin(model).has_add_permission(request):
                opts = model._meta
                url = reverse(f"{self.admin_site.name}:{opts.app_label}_{opts.model_name}_add")
                links.append((f"{url}?{urlencode(place)}", label))
        return links


@admin.register(Section)
class SectionAdmin(FrozenSlugAdminMixin, PanelWordingMixin, admin.ModelAdmin):
    list_display = ["name", "position"]
    search_fields = ["name"]
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Tag)
class TagAdmin(FrozenSlugAdminMixin, PanelWordingMixin, admin.ModelAdmin):
    search_fields = ["name"]
    prepopulated_fields = {"slug": ("name",)}


class CollectionArticleInline(admin.TabularInline):
    model = CollectionArticle
    extra = 1
    autocomplete_fields = ["article"]

    def get_queryset(self, request):
        # Cada fila se nombra con el título de su texto y el de su libro: llegan en la misma
        # consulta, no en una por fila.
        return super().get_queryset(request).select_related("article__edition__publication")

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        # El autocompletado nombra cada texto con su libro, que llega con él.
        if db_field.name == "article":
            kwargs["queryset"] = Article.objects.with_book()
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


class CollectionPoemInline(admin.TabularInline):
    model = CollectionPoem
    extra = 1
    autocomplete_fields = ["poem"]

    def get_queryset(self, request):
        # Cada fila se nombra con el título de su poema y el de su libro: llegan en la misma
        # consulta, no en una por fila.
        return super().get_queryset(request).select_related("poem__edition__publication")

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        # El autocompletado nombra cada poema con su libro, que llega con él.
        if db_field.name == "poem":
            kwargs["queryset"] = Poem.objects.with_book()
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


@admin.register(Collection)
class CollectionAdmin(FrozenSlugAdminMixin, PanelWordingMixin, admin.ModelAdmin):
    list_display = ["title", "status", "published_at"]
    list_filter = ["status"]
    search_fields = ["title"]
    prepopulated_fields = {"slug": ("title",)}
    inlines = [CollectionArticleInline, CollectionPoemInline]


@admin.register(Page)
class PageAdmin(CopiesRemoteImagesMixin, FrozenSlugAdminMixin, PanelWordingMixin, admin.ModelAdmin):
    form = PageAdminForm
    list_display = ["title", "status"]
    list_filter = ["status"]
    search_fields = ["title"]
    prepopulated_fields = {"slug": ("title",)}
    # El orden del modelo también en las legales, donde el slug y el estado son de solo
    # lectura: sin él, Django los manda al final del formulario.
    fields = ["slug", "title", "body", "status", "seo_title", "seo_description"]

    # Las legales: el texto sigue editable (lo revisa un abogado desde aquí); el slug, el
    # estado y el borrado, no. `has_delete_permission` con la página también frena la
    # acción «Eliminar seleccionados», que la consulta objeto por objeto.
    def get_readonly_fields(self, request, obj=None):
        campos = list(super().get_readonly_fields(request, obj))
        if obj is not None and obj.slug in LEGAL_PAGES:
            campos += [campo for campo in ("slug", "status") if campo not in campos]
        return campos

    def get_prepopulated_fields(self, request, obj=None):
        if obj is not None and obj.slug in LEGAL_PAGES:
            return {}
        return super().get_prepopulated_fields(request, obj)

    def get_fieldsets(self, request, obj=None):
        fieldsets = super().get_fieldsets(request, obj)
        if obj is not None and obj.slug in LEGAL_PAGES:
            nombre, opciones = fieldsets[0]
            fieldsets = [(nombre, {**opciones, "description": LEGAL_PAGE_NOTICE}), *fieldsets[1:]]
        return fieldsets

    def has_delete_permission(self, request, obj=None):
        if obj is not None and obj.slug in LEGAL_PAGES:
            return False
        return super().has_delete_permission(request, obj)
