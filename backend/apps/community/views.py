import logging
from functools import wraps

from django.contrib import messages
from django.http import Http404, HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods, require_POST
from kombu.exceptions import OperationalError as BrokerError

from config.ratelimit import rate_limited

from . import services
from .forms import SubscribeForm
from .models import NewsletterSubscriber
from .tasks import send_confirmation_email

logger = logging.getLogger(__name__)

# Respuesta única para TODAS las ramas del alta: un mensaje distinto para quien ya está en
# la lista convertiría el formulario público en un oráculo de pertenencia, con el que
# cualquiera podría comprobar si una dirección concreta está suscrita.
ALTA_NEUTRA = "Si la dirección es válida, te enviamos un correo para confirmar la suscripción."
TOO_MANY_ATTEMPTS = "Demasiados intentos. Espera un momento e inténtalo de nuevo."


def _por_token(campo, token):
    if not token:
        raise Http404("Enlace no válido o expirado.")
    sub = NewsletterSubscriber.objects.filter(**{campo: token}).first()
    if sub is None:
        raise Http404("Enlace no válido o expirado.")
    return sub


def _safe_next(request):
    """La ruta del propio sitio adonde volver tras el alta; si no hay una válida, la portada.

    Devuelve siempre una URL, nunca un nombre de vista. Solo vale una ruta que empieza por
    «/»: `url_has_allowed_host_and_scheme` acepta también una palabra suelta («agenda»), que
    `redirect()` intentaría resolver como nombre de vista (un 500), y rechaza `//evil.com`
    (redirección abierta, CWE-601).
    """
    nxt = request.POST.get("next", "")
    if nxt.startswith("/") and url_has_allowed_host_and_scheme(
        nxt, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return nxt
    return reverse("site:home")


def _subscribe_limited(request, aviso):
    """Pasado el límite de intentos, la página del boletín con lo escrito y el aviso."""
    form = SubscribeForm(request.POST)
    form.is_valid()
    form.add_error(None, aviso)
    return _newsletter_page(request, form, _safe_next(request))


@require_POST
@rate_limited("5/m", notice=TOO_MANY_ATTEMPTS, limited=_subscribe_limited)
def subscribe(request):
    """Alta con **doble opt-in**: crea (o reusa) el suscriptor en 'pending' y envía un
    correo con enlace de confirmación. Solo tras confirmar se le puede escribir. El
    honeypot descarta bots en silencio.

    Todas las ramas que aceptan el correo responden lo mismo y hacen el mismo trabajo
    observable, para no filtrar si una dirección ya está en la lista. Si el correo no sirve,
    o se superó el límite de intentos, responde la página del boletín."""
    nxt = _safe_next(request)
    form = SubscribeForm(request.POST)
    if not form.is_valid():
        return _newsletter_page(request, form, nxt)
    if form.is_spam:
        messages.success(request, ALTA_NEUTRA)
        return HttpResponseRedirect(nxt)

    # A quien ya confirmó, o recibió la confirmación hace poco, no se le reenvía nada, pero
    # la respuesta es idéntica.
    sub = services.subscribe(form.cleaned_data["email"])
    if sub is not None:
        _send_confirmation(sub)
    messages.success(request, ALTA_NEUTRA)
    return HttpResponseRedirect(nxt)


def _newsletter_page(request, form, nxt):
    """La página del boletín, con el formulario tal como llegó: lo escrito, el error junto al
    campo y el foco en él. Un aviso arriba de la página de vuelta quedaría lejos del campo, y
    «Saltar al contenido» se lo saltaría. Tras corregirlo, el alta vuelve a `nxt`."""
    form.fields["email"].widget.attrs["autofocus"] = True
    return render(request, "community/newsletter.html", {"form": form, "next": nxt})


def _send_confirmation(sub):
    # El envío va a Celery cuando la transacción se confirma, y con el id: ni el correo ni
    # los tokens viajan por el broker.
    try:
        send_confirmation_email.delay_on_commit(sub.pk)
    except BrokerError:
        # Broker inaccesible al encolar: el suscriptor ya quedó guardado, así que no
        # rompemos la suscripción con un 500. Se registra (sube a Sentry) para que la
        # operación lo atienda; el usuario puede reintentar el alta si no llega el correo.
        # Sin la dirección en el mensaje: el log no es sitio para datos personales.
        logger.exception(
            "No se pudo encolar el correo de confirmación (suscriptor id=%s)",
            sub.pk,
            extra={"event": "community.confirmation_not_queued"},
        )


def _no_referrer(view):
    """Las páginas con token en la URL no la mandan como Referer a nada de lo que cargan
    (estilos, guiones, el buscador): la URL es el secreto."""

    @wraps(view)
    def wrapper(request, *args, **kwargs):
        response = view(request, *args, **kwargs)
        response["Referrer-Policy"] = "no-referrer"
        return response

    return wrapper


@require_http_methods(["GET", "HEAD", "POST"])
@_no_referrer
def confirm(request, token):
    """Confirmación del doble opt-in.

    Muta solo por POST: los escáneres de enlaces de los clientes de correo y las pasarelas
    antivirus visitan por GET todo lo que llega en un mensaje, y un GET que confirmara les
    dejaría confirmar la suscripción por su cuenta: el consentimiento registrado no probaría
    nada. El GET solo muestra el botón.
    """
    sub = _por_token("confirm_token", token)
    if request.method != "POST":
        return render(
            request,
            "community/newsletter_confirm.html",
            {"token": token, "caducado": not sub.confirm_token_is_valid()},
        )

    if not sub.confirm_token_is_valid():
        raise Http404("Enlace no válido o expirado.")
    sub.confirm()
    return render(
        request,
        "community/newsletter_message.html",
        {
            "title": "Suscripción confirmada",
            "body": "¡Listo! Recibirás nuestras novedades. Puedes darte de baja cuando quieras.",
            "unsubscribe_token": sub.token,
        },
    )


@csrf_exempt
@require_http_methods(["GET", "HEAD", "POST"])
@_no_referrer
def unsubscribe(request, token):
    """Baja.

    Muta solo por POST, con dos caminos: el formulario de la página y el un-clic de los
    clientes de correo (RFC 8058), que envían `List-Unsubscribe=One-Click` en el cuerpo.
    Ese POST viene de un agente externo sin sesión ni token CSRF, así que la vista entera
    queda exenta, también para el formulario: no hay nada que un atacante pueda lograr
    salvo dar de baja a quien ya posee el enlace secreto, y el perjuicio de no poder
    darse de baja es mayor. La exención la fija `test_one_click_unsubscribe_skips_csrf`.
    """
    sub = _por_token("token", token)
    if request.method != "POST":
        return render(request, "community/newsletter_unsubscribe.html", {"token": token})

    sub.unsubscribe()
    return render(
        request,
        "community/newsletter_message.html",
        {
            "title": "Te diste de baja",
            "body": "No recibirás más correos. Si fue un error, puedes volver a suscribirte.",
        },
    )
