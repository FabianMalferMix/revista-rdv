from functools import partial

from django.contrib import admin, messages
from django.db import transaction

from config.panel import PanelWordingMixin

from . import services
from .models import NewsletterSubscriber


@admin.register(NewsletterSubscriber)
class NewsletterSubscriberAdmin(PanelWordingMixin, admin.ModelAdmin):
    """El consentimiento no se edita a mano: el doble opt-in es su única prueba.

    El estado y sus fechas son de solo lectura y los tokens no se muestran. Dar de alta a
    alguien a mano le envía la confirmación, como el formulario del sitio, y la baja es una
    acción que deja constancia en el historial. Si el broker no toma un correo de confirmación,
    el panel dice a cuántas suscripciones no se les envió y cuándo repetirlo.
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
        # El panel guarda dentro de una transacción: el correo se encola cuando se confirma, y solo
        # entonces se sabe si el broker lo tomó (services.send_confirmation).
        transaction.on_commit(partial(self._send_confirmation, request, sub))

    def _send_confirmation(self, request, sub):
        if services.send_confirmation(sub):
            self.message_user(request, f"Se envió la confirmación a {sub.email}.")
            return
        self.message_user(
            request,
            f"No se pudo enviar la confirmación a {sub.email}: el broker (Redis) no respondió. "
            'Cuando /readyz/ dé "broker": true, márcala en la lista y elige «Reenviar la '
            "confirmación».",
            messages.ERROR,
        )

    @admin.action(description="Reenviar la confirmación", permissions=["change"])
    def do_resend(self, request, queryset):
        # Solo a quien sigue pendiente: reenviar a quien se dio de baja lo volvería a apuntar.
        pending = list(queryset.filter(status=NewsletterSubscriber.Status.PENDING))
        resent = 0
        for sub in pending:
            sub.request_confirmation()
            if not services.send_confirmation(sub):
                # Con el broker caído, las demás no se intentan y quedan como estaban: cada intento
                # espera los reintentos de Celery, y con muchas la respuesta pasaría del plazo con
                # que Caddy la espera (`write`, en infra/caddy/Caddyfile).
                break
            self.log_change(request, sub, "Se reenvió la confirmación.")
            resent += 1
        missed = len(pending) - resent
        if resent or not missed:
            whom = (
                "1 suscripción pendiente" if resent == 1 else f"{resent} suscripciones pendientes"
            )
            self.message_user(request, f"Se reenvió la confirmación a {whom}.")
        if missed:
            whom = "1 suscripción" if missed == 1 else f"{missed} suscripciones"
            self.message_user(
                request,
                f"No se pudo reenviar la confirmación a {whom}: el broker (Redis) no respondió. "
                'Cuando /readyz/ dé "broker": true, repite la acción.',
                messages.ERROR,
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
