from django.contrib import admin, messages

from config.panel import PanelWordingMixin

from . import services
from .models import NewsletterSubscriber
from .tasks import send_confirmation_email


@admin.register(NewsletterSubscriber)
class NewsletterSubscriberAdmin(PanelWordingMixin, admin.ModelAdmin):
    """El consentimiento no se edita a mano: el doble opt-in es su única prueba.

    El estado y sus fechas son de solo lectura y los tokens no se muestran. Dar de alta a
    alguien a mano le envía la confirmación, como el formulario del sitio, y la baja es una
    acción que deja constancia en el historial.
    """

    list_display = [
        "email",
        "status",
        "confirmation_sent_at",
        "confirmation_error",
        "confirmed_at",
        "created_at",
    ]
    list_filter = ["status"]
    search_fields = ["email"]
    actions = ["do_resend", "do_unsubscribe"]
    readonly_fields = [
        "status",
        "confirmed_at",
        "confirm_token_at",
        "status_changed_at",
        "confirmation_sent_at",
        "confirmation_error",
        "created_at",
    ]

    def get_fields(self, request, obj=None):
        if obj is None:
            return ["email"]  # el alta: el resto lo fija la confirmación
        return ["email", *self.readonly_fields]

    def get_readonly_fields(self, request, obj=None):
        # El correo de un suscriptor existente tampoco: con otro correo, su consentimiento
        # pasaría a una persona que no lo dio.
        return [*self.readonly_fields, "email"] if obj else self.readonly_fields

    def save_model(self, request, obj, form, change):
        if change:
            return super().save_model(request, obj, form, change)
        # El formulario ya rechazó un correo que existe: el alta es nueva y lleva su confirmación.
        sub = services.subscribe(obj.email)
        obj.pk = sub.pk
        send_confirmation_email.delay_on_commit(sub.pk)
        self.message_user(request, f"Se envió la confirmación a {sub.email}.")

    @admin.action(description="Reenviar la confirmación", permissions=["change"])
    def do_resend(self, request, queryset):
        # Solo a quien sigue pendiente: reenviar a quien se dio de baja lo volvería a apuntar.
        resent = 0
        for sub in queryset.filter(status=NewsletterSubscriber.Status.PENDING):
            sub.request_confirmation()
            send_confirmation_email.delay_on_commit(sub.pk)
            self.log_change(request, sub, "Se reenvió la confirmación.")
            resent += 1
        self.message_user(
            request, f"Se reenvió la confirmación a {resent} suscripción(es) pendiente(s)."
        )

    @admin.action(description="Dar de baja", permissions=["change"])
    def do_unsubscribe(self, request, queryset):
        for sub in queryset:
            if sub.status != NewsletterSubscriber.Status.UNSUBSCRIBED:
                previous = sub.get_status_display()
                sub.unsubscribe()
                self.log_change(request, sub, f"Dado de baja (antes: {previous}).")
        self.message_user(
            request, "Las suscripciones elegidas quedaron dadas de baja.", messages.SUCCESS
        )
