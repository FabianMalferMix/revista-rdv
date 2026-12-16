from django import forms
from django.contrib import admin, messages
from django.contrib.admin import helpers
from django.contrib.admin.widgets import AdminTextareaWidget
from django.contrib.contenttypes.admin import GenericTabularInline
from django.contrib.contenttypes.forms import BaseGenericInlineFormSet
from django.core.exceptions import PermissionDenied
from django.db import models
from django.db.models import Q
from django.template.response import TemplateResponse
from django.utils import timezone
from django.utils.formats import date_format
from django.utils.html import format_html

from apps.people.roles import is_editor
from config.content_policy import ALLOWED_ATTRIBUTES, ALLOWED_TAGS
from config.panel import PanelWordingMixin, account_name, moved_message
from config.publishing import FrozenSlugAdminMixin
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
    EditorialTransition,
    Page,
    Poem,
    PoemContributor,
    ReviewedWork,
    Section,
    Tag,
)
from .permissions import can_edit_item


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


class ArticleAdminForm(forms.ModelForm):
    class Meta:
        model = Article
        fields = "__all__"
        widgets = {"body": RichTextWidget()}


class PoemAdminForm(forms.ModelForm):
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
            # El autor tampoco toca la fecha de publicación ni el dueño, que lee por su nombre.
            ro += ["published_at", "owner_name"]
        return ro

    def get_exclude(self, request, obj=None):
        exclude = list(super().get_exclude(request, obj) or [])
        if not is_editor(request.user):
            exclude.append("owner")
        return exclude

    owner_name = account_name(EditorialItem, "owner")

    def _run(self, request, queryset, name, **kwargs):
        ok = 0
        for item in queryset:
            try:
                workflow.perform_transition(item, name, request.user, **kwargs)
                ok += 1
            except (PermissionDenied, ValueError) as exc:
                reason = str(exc)
                # Tras el título de la pieza, el motivo sigue la frase.
                self.message_user(
                    request, f"{item}: {reason[:1].lower()}{reason[1:]}", level=messages.WARNING
                )
        if ok:
            target = workflow.TRANSITIONS[name].target.label
            self.message_user(
                request, moved_message(self.model, ok, target), level=messages.SUCCESS
            )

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


class SignedItemAdmin(EditorialItemAdmin):
    """Base de las fichas de lo que se firma (Article, Poem): suman su libro, su parte, su posición
    y la casilla de las listas."""

    # El libro de una pieza no cambia desde que se publicó: la pieza pasaría a leerse en otro
    # libro, o suelta.
    frozen_fields = ("slug", "edition")

    def get_readonly_fields(self, request, obj=None):
        ro = super().get_readonly_fields(request, obj)
        if not is_editor(request.user):
            # Dónde va una pieza en un libro lo decide la editora.
            ro += [name for name in BOOK_FIELDS if name not in ro]
        return ro

    def get_fields(self, request, obj=None):
        fields = super().get_fields(request, obj)
        book = [name for name in BOOK_FIELDS if name in fields]
        fields = [name for name in fields if name not in book]
        after = fields.index("seo_description") + 1
        return [*fields[:after], *book, *fields[after:]]

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        # Cada libro se nombra por su publicación, y cada parte por su libro: llegan con la lista
        # de opciones, no en una consulta por opción.
        if db_field.name == "edition":
            kwargs["queryset"] = Edition.objects.select_related("publication")
        elif db_field.name == "part":
            kwargs["queryset"] = EditionPart.objects.select_related(
                "edition__publication"
            ).order_by("edition__publication__title", "edition", "pk")
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


@admin.register(Article)
class ArticleAdmin(CopiesRemoteImagesMixin, SignedItemAdmin):
    form = ArticleAdminForm
    list_display = ["title", "type", "status", "published_at"]
    list_filter = ["status", "type", "section"]
    search_fields = ["title", "subtitle", "body"]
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
    list_display = ["title", "status", "published_at"]
    list_filter = ["status"]
    search_fields = ["title", "body"]
    prepopulated_fields = {"slug": ("title",)}
    autocomplete_fields = ["owner", "recording", "og_image"]
    readonly_fields = ["created_at", "updated_at"]
    inlines = [
        PoemContributorInline,
        EditorialNoteInline,
        EditorialTransitionInline,
    ]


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


@admin.register(Edition)
class EditionAdmin(EditorialItemAdmin):
    """El libro: su publicación del catálogo, lo que va antes y después de sus piezas, y sus
    partes. Sus acciones mueven el libro, no sus piezas."""

    list_display = ["book_title", "status", "published_at"]
    list_filter = ["status"]
    list_select_related = ["publication"]
    search_fields = ["publication__title"]
    readonly_fields = ["created_at", "updated_at"]
    # La publicación no cambia desde que el libro se publicó: el libro pasaría a otra página.
    frozen_fields = ("publication",)
    inlines = [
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
            # Una publicación es a lo más un libro: se ofrecen las que no lo son, y la suya.
            free = Q(edition__isnull=True)
            if obj is not None:
                free |= Q(edition=obj)
            publication.queryset = publication.queryset.filter(free)
        return form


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
        # Cada fila se nombra con el título de su artículo: llega en la misma consulta, no
        # en una por fila.
        return super().get_queryset(request).select_related("article")


class CollectionPoemInline(admin.TabularInline):
    model = CollectionPoem
    extra = 1
    autocomplete_fields = ["poem"]

    def get_queryset(self, request):
        # Cada fila se nombra con el título de su poema: llega en la misma consulta, no en
        # una por fila.
        return super().get_queryset(request).select_related("poem")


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
