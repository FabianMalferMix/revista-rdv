from django.contrib import admin, messages
from django.contrib.admin import actions as admin_actions
from django.template.response import TemplateResponse
from django.urls import reverse
from django.utils.html import format_html

from config.panel import PanelWordingMixin, account_name, moved_message

from .models import Call, Submission


@admin.register(Call)
class CallAdmin(PanelWordingMixin, admin.ModelAdmin):
    """Borrar una convocatoria no borra sus envíos: se quedan sin ella. Las dos confirmaciones, la
    de la ficha y la de la acción de la lista, dicen cuántos."""

    list_display = ["title", "opens_at", "closes_at", "open_now"]
    search_fields = ["title"]
    prepopulated_fields = {"slug": ("title",)}
    actions = ["delete_selected"]

    @admin.display(boolean=True, description="Abierta")
    def open_now(self, obj):
        return obj.is_open

    def render_delete_form(self, request, context):
        context.update(_left_without_call([context["object"]]))
        return super().render_delete_form(request, context)

    @admin.action(
        permissions=["delete"], description=admin_actions.delete_selected.short_description
    )
    def delete_selected(self, request, queryset):
        response = admin_actions.delete_selected(self, request, queryset)
        # Solo la confirmación es una página: después de borrar, la acción no devuelve nada.
        if isinstance(response, TemplateResponse):
            response.context_data.update(_left_without_call(queryset))
        return response


def _left_without_call(calls):
    """Para la confirmación de borrar `calls`: cuántos envíos se quedarían sin convocatoria."""
    return {"submissions_left_without_call": Submission.objects.filter(call__in=calls).count()}


def _move_to(status):
    """Una acción que lleva los envíos elegidos a `status`: deja el valor anterior en el
    historial y asigna como revisor a quien la usa. La fecha de resolución la fija el modelo."""
    label = Submission.Status(status).label

    @admin.action(description=f"Pasar a «{label}»", permissions=["change"])
    def move(modeladmin, request, queryset):
        moved = 0
        for submission in queryset.exclude(status=status):
            previous = submission.get_status_display()
            submission.status = status
            submission.reviewer = request.user
            submission.save()
            modeladmin.log_change(request, submission, f"Estado: {previous} → {label}.")
            moved += 1
        if moved:
            modeladmin.message_user(
                request, moved_message(Submission, moved, label), messages.SUCCESS
            )
        else:
            modeladmin.message_user(
                request,
                f"Ningún envío cambió de estado: ya estaban en «{label}».",
                messages.WARNING,
            )

    move.__name__ = f"move_to_{status}"
    return move


@admin.register(Submission)
class SubmissionAdmin(PanelWordingMixin, admin.ModelAdmin):
    """Lo que mandó la autora no se reescribe en el panel, y el estado cambia solo con las
    acciones, que fechan la resolución (la purga cuenta desde ella) y dejan constancia."""

    list_display = ["title", "author_name", "status", "call", "created_at"]
    list_filter = ["status", "call"]
    search_fields = ["title", "author_name", "author_email"]
    autocomplete_fields = ["call"]
    # El adjunto se descarga por la vista protegida (`archivo`), no se sirve, y quien revisó el
    # envío se lee por su nombre.
    exclude = ["file", "reviewer"]
    readonly_fields = [
        "author_name",
        "author_email",
        "type",
        "title",
        "body",
        "archivo",
        "status",
        "reviewer_name",
        "resolved_at",
        "created_at",
    ]
    reviewer_name = account_name(Submission, "reviewer")
    actions = [
        _move_to(status) for status in Submission.Status if status != Submission.Status.RECEIVED
    ]

    @admin.display(description="Archivo adjunto")
    def archivo(self, obj):
        if obj.pk and obj.file:
            url = reverse("submissions:file", args=[obj.pk])
            return format_html(
                '<a href="{}" target="_blank" rel="noopener">Descargar adjunto</a>', url
            )
        return "—"
