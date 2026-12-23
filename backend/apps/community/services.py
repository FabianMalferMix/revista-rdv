"""El alta en el boletín: lo que decide si se envía una confirmación, y su envío.

Las transiciones (pedir confirmación, confirmar, darse de baja) son métodos del suscriptor;
aquí vive lo que las combina: la normalización del correo, el tope de reenvío y el encolado del
correo de confirmación, que comparten el formulario del sitio y el panel.
"""

import logging
from datetime import timedelta

from django.utils import timezone
from kombu.exceptions import OperationalError as BrokerError

from .models import NewsletterSubscriber
from .tasks import send_confirmation_email

logger = logging.getLogger(__name__)

S = NewsletterSubscriber.Status
# Un alta repetida dentro de este plazo no reenvía la confirmación: el formulario no sirve
# para llenar de correos el buzón de otra persona. La respuesta es la misma. Solo cuenta un
# correo que se encoló: si el broker no lo tomó, `send_confirmation` deja pasar el reintento.
RESEND_AFTER = timedelta(minutes=10)


def subscribe(email):
    """Da de alta (o vuelve a dar de alta) un correo. Devuelve el suscriptor si hay que
    enviarle la confirmación, o None si no: ya confirmó, o se le envió hace poco."""
    sub, _ = NewsletterSubscriber.objects.get_or_create(
        email=NewsletterSubscriber.normalize_email(email)
    )
    if sub.status == S.CONFIRMED:
        return None
    sent_recently = (
        sub.status == S.PENDING
        and sub.confirm_token_is_valid()
        and timezone.now() - sub.confirm_token_at < RESEND_AFTER
    )
    if sent_recently:
        return None
    sub.request_confirmation()
    return sub


def send_confirmation(sub):
    """Encola el correo de confirmación de `sub`, ya guardado con su enlace, y devuelve si se
    encoló. La tarea recibe el id: ni el correo ni los tokens viajan por el broker.

    Se llama sin una transacción abierta: así `delay_on_commit` encola en el acto, y un broker
    que no responde salta en este `try`. Dentro de una transacción encolaría al confirmarla, ya
    fuera de él: el panel, que guarda dentro de una, llama desde `transaction.on_commit`.

    Si el broker no responde, el error sube a Sentry, y el enlace que no salió deja de valer y de
    contar para el tope de reenvío: el alta repetida pide otro en el acto. Si sustituía a un
    enlace que aún valía (`sub.previous_confirm`), ese vuelve, con su hora: la persona confirma
    con el correo que ya recibió, y el tope cuenta ese correo, que sí se encoló.
    """
    try:
        send_confirmation_email.delay_on_commit(sub.pk)
    except BrokerError:
        # Con el número del suscriptor y sin su correo: el log no es sitio para datos personales.
        logger.exception(
            "No se pudo encolar el correo de confirmación (suscriptor id=%s)",
            sub.pk,
            extra={"event": "community.confirmation_not_queued"},
        )
        # Solo si sigue esperando ese enlace: otra alta pudo pedir uno nuevo, que sí salió.
        waiting = NewsletterSubscriber.objects.filter(pk=sub.pk, confirm_token=sub.confirm_token)
        if sub.previous_confirm:
            token, issued_at = sub.previous_confirm
            waiting.update(confirm_token=token, confirm_token_at=issued_at)
        else:
            waiting.update(confirm_token_at=None)
        return False
    return True
