from django import forms
from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from django.db.models import Count, IntegerField, OuterRef, Subquery
from django.db.models.functions import Coalesce

from apps.content.models import Poem
from config import publishing
from config.panel import AccountColumnsMixin, PanelWordingMixin, account_name
from config.publishing import FrozenSlugAdminMixin

from .models import ImageCleanupError, MediaAsset, Recording

# Lo que lee, en el campo de la imagen, quien sube una que no se pudo reescribir sin sus metadatos.
UPLOAD_NOT_CLEANED = (
    "No se guardó la imagen: no se le pudieron quitar los metadatos, y se publicaría con la "
    "ubicación, la fecha y la cámara de la foto. Vuelve a exportarla en JPEG, PNG o WebP, sin "
    "metadatos, y súbela otra vez. Si vuelve a pasar, avisa a quien administra el sitio."
)


class UploadNotCleanedField(forms.ImageField):
    """El campo de la imagen en la ficha que vuelve tras una subida que no se pudo limpiar. Nunca
    es válido, así que esa ficha no guarda nada, y da el motivo sin volver a leer lo subido, que
    puede no existir ya: una foto grande llega en un archivo temporal (FILE_UPLOAD_MAX_MEMORY_SIZE)
    que el guardado movió a la biblioteca, y la limpieza lo borró."""

    def clean(self, data, initial=None):
        raise ValidationError(UPLOAD_NOT_CLEANED, code="upload_not_cleaned")


@admin.register(MediaAsset)
class MediaAssetAdmin(PanelWordingMixin, AccountColumnsMixin, admin.ModelAdmin):
    list_display = ["__str__", "used_in", "width", "height", "uploaded_by", "created_at"]
    account_columns = ["uploaded_by"]
    search_fields = ["alt_text", "caption", "credit"]
    # `uploaded_by` no se edita: lo pone save_model, y la ficha lo lee por su nombre. Editable,
    # sería un <select> con TODAS las cuentas del sistema, que le enumeraría al rol más bajo
    # (autor) los nombres de usuario del equipo y le dejaría atribuir una subida a otra persona.
    exclude = ["uploaded_by"]
    readonly_fields = ["width", "height", "uploaded_by_name", "created_at"]
    uploaded_by_name = account_name(MediaAsset, "uploaded_by")

    def save_model(self, request, obj, form, change):
        if not obj.uploaded_by_id:
            obj.uploaded_by = request.user
        super().save_model(request, obj, form, change)

    def changeform_view(self, request, object_id=None, form_url="", extra_context=None):
        try:
            return super().changeform_view(request, object_id, form_url, extra_context)
        except ImageCleanupError:
            # La imagen no se pudo limpiar: MediaAsset.save() ya borró el archivo y registró el
            # ERROR con su código, y la transacción de la ficha deshizo la fila. La ficha se pinta
            # otra vez con lo que se mandó, y el motivo en el campo de la imagen
            # (UploadNotCleanedField): quien la sube sabe qué pasó y qué hacer.
            request.upload_not_cleaned = True
            return super().changeform_view(request, object_id, form_url, extra_context)

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name == "file" and getattr(request, "upload_not_cleaned", False):
            kwargs["form_class"] = UploadNotCleanedField
        return super().formfield_for_dbfield(db_field, request, **kwargs)

    def get_queryset(self, request):
        # Cuántas veces la usa cada relación, en la misma consulta del listado.
        queryset = super().get_queryset(request)
        for alias, model, field in _uses():
            count = (
                model._base_manager.filter(**{field: OuterRef("pk")})
                .order_by()
                .values(field)
                .annotate(n=Count("pk"))
                .values("n")
            )
            queryset = queryset.annotate(
                **{alias: Coalesce(Subquery(count, output_field=IntegerField()), 0)}
            )
        return queryset

    @admin.display(description="Usado en")
    def used_in(self, obj):
        uses = {}
        for alias, model, _ in _uses():
            if getattr(obj, alias, 0):
                name = model._meta.verbose_name
                uses[name] = uses.get(name, 0) + getattr(obj, alias)
        return ", ".join(f"{name} ({n})" if n > 1 else name for name, n in uses.items()) or "—"


def _uses():
    """Las relaciones que usan una imagen, como (alias, modelo, campo): retratos, tapas, afiches,
    fotos de un evento, la obra de la portada… Mientras alguna la use, no se puede borrar."""
    relations = [
        field
        for field in MediaAsset._meta.get_fields(include_hidden=True)
        if field.is_relation and field.auto_created and not field.concrete
    ]
    return [(f"uses_{i}", rel.related_model, rel.field.name) for i, rel in enumerate(relations)]


@admin.register(Recording)
class RecordingAdmin(FrozenSlugAdminMixin, PanelWordingMixin, admin.ModelAdmin):
    list_display = ["title", "kind", "featured", "published", "recorded_on"]
    list_filter = ["kind", "featured", "published"]
    search_fields = ["title", "description"]
    prepopulated_fields = {"slug": ("title",)}
    autocomplete_fields = ["poster"]
    filter_horizontal = ["participants"]
    readonly_fields = ["created_at"]

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        # Un aviso, no un bloqueo: el colectivo puede publicar y escribir la transcripción después.
        if publishing.is_published(obj) and obj.kind == Recording.Kind.AUDIO and not obj.transcript:
            if not Poem.objects.filter(recording=obj).exists():
                messages.warning(
                    request,
                    f"“{obj.title}” está publicado sin transcripción ni poema enlazado: quien no "
                    "puede escucharlo no tiene qué leer. Escribe la transcripción o enlaza el "
                    "registro desde la ficha del poema.",
                )
