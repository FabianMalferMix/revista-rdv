"""Lo que llega a Sentry no lleva datos de una persona ni los tokens del boletín.

Aun sin pedir datos personales, el SDK adjunta por defecto el cuerpo de las peticiones, las
variables locales de cada marco y las cabeceras, y el texto de un error SMTP cita la
dirección a la que no se pudo escribir. Estas pruebas arrancan Sentry como en producción
(`init_sentry`), con un transporte que guarda los eventos en vez de enviarlos, provocan
errores reales en el alta y en el envío del correo, y buscan en lo que se habría enviado.
Otras dos pasan un evento hecho a mano por `sentry_before_send`: el token de una ruta del
boletín sale tapado en la transacción y en la URL, y un evento con una forma inesperada se envía.
Las últimas activan las trazas, que salen aparte de los eventos, tramo a tramo.
"""

import json
import logging
import secrets

import pytest
import sentry_sdk
from django.core.cache import cache
from django.core.handlers.wsgi import WSGIHandler
from django.core.signals import request_finished, request_started
from django.db import close_old_connections
from django.test.client import RequestFactory
from django.urls import reverse
from django_ratelimit import core as ratelimit_core
from kombu.exceptions import OperationalError as BrokerError

from apps.community import views
from apps.community.models import NewsletterSubscriber
from apps.community.tasks import send_confirmation_email
from config import listing_cache, redaction
from config.redaction import sentry_before_send
from tests.factories import make_pending_subscriber

pytestmark = pytest.mark.django_db
EMAIL = "ana.prueba@example.com"
NAME = "Ana Prueba"


def _secrets(sub):
    return [EMAIL, sub.token, sub.confirm_token]


def test_an_error_while_subscribing_reaches_sentry_without_personal_data(
    sentry_events, client, monkeypatch
):
    """El error del alta con el broker caído llega a Sentry sin el correo de quien se suscribe, que
    va en el cuerpo de la petición, sin sus tokens y sin el de la página de origen, que repiten
    `Referer` y `HX-Current-URL`: con un token, quien lea Sentry podría dar de baja a alguien."""

    def broker_down(*args, **kwargs):
        raise BrokerError("broker inaccesible")

    monkeypatch.setattr(views.send_confirmation_email, "delay_on_commit", broker_down)
    other_token = secrets.token_urlsafe()
    page = f"https://revista.example.org{reverse('community:unsubscribe', args=[other_token])}"
    client.post(
        reverse("community:subscribe"),
        {"email": EMAIL, "apodo": "", "next": "/"},
        HTTP_REFERER=page,
        HTTP_HX_CURRENT_URL=page,
    )
    sub = NewsletterSubscriber.objects.get(email=EMAIL)

    events = sentry_events()
    assert events, "el error del alta tiene que llegar a Sentry"
    sent = json.dumps(events)
    for secret in [*_secrets(sub), other_token]:
        assert secret not in sent


# Las respuestas de un servidor SMTP que rechaza al destinatario, para siempre o por un rato (una
# lista gris), citan su dirección; y las sesiones que abre la tarea hasta rendirse.
@pytest.mark.parametrize(
    ("reply", "sessions"),
    [
        (f"550 5.1.1 <{EMAIL}>: Recipient address rejected: User unknown", 1),
        (f"450 4.2.0 <{EMAIL}>: Recipient address rejected: Greylisted", 1 + 8),
    ],
    ids=["definitivo", "temporal"],
)
def test_a_failed_confirmation_email_reaches_sentry_without_personal_data(
    sentry_events, smtp_server, task_failures_stay_in_the_task, reply, sessions
):
    """El servidor de correo rechaza al destinatario, y smtplib copia su respuesta, que cita
    la dirección, en el error que llega a Sentry: al primer intento si el rechazo es definitivo,
    y tras el último reintento si es temporal y no se levanta."""
    smtp_server.script["RCPT"] = reply  # en todas las sesiones
    sub = make_pending_subscriber(email=EMAIL)
    send_confirmation_email.apply(args=[sub.pk])
    assert smtp_server.sessions == sessions  # control: el caso tomó su camino

    events = sentry_events()
    assert events, "el fallo del envío tiene que llegar a Sentry"
    sent = json.dumps(events)
    # Control: lo que llegó es el rechazo, con la dirección tapada.
    assert "SMTPRecipientsRefused" in sent and "<correo>" in sent
    for secret in _secrets(sub):
        assert secret not in sent


def test_an_error_while_submitting_a_text_reaches_sentry_without_personal_data(
    sentry_events, monkeypatch, client
):
    """Un 500 en el formulario de propuestas: el cuerpo de la petición lleva el nombre, el
    correo, el título y el texto de quien envía."""

    def save_fails(self, *args, **kwargs):
        raise RuntimeError("no se pudo guardar el envío")

    monkeypatch.setattr("apps.submissions.models.Submission.save", save_fails)
    client.raise_request_exception = False
    text = {
        "author_name": NAME,
        "author_email": EMAIL,
        "type": "poesia",
        "title": "Título del inédito",
        "body": "Versos del inédito que nadie más ha leído",
    }
    assert client.post(reverse("submissions:submit"), text).status_code == 500

    events = sentry_events()
    assert events, "el 500 tiene que llegar a Sentry"
    sent = json.dumps(events, ensure_ascii=False)
    for secret in (NAME, EMAIL, "Título del inédito", "Versos del inédito"):
        assert secret not in sent


def test_an_event_that_cannot_be_cleaned_is_not_sent(sentry_events, monkeypatch):
    """Si la limpieza falla, el evento no sale (se falla cerrado): uno sin limpiar le llevaría a
    Sentry, un tercero, el correo que cita el mensaje. El control positivo es
    `test_a_clean_event_is_sent`."""

    def broken(value):
        raise RuntimeError("redacción rota")

    monkeypatch.setattr(redaction, "_scrub", broken)
    sentry_sdk.capture_message(f"Alta de {EMAIL}")
    assert sentry_events() == []


def test_a_clean_event_is_sent(sentry_events):
    """Control positivo de la anterior: con la redacción en pie, el mensaje sale, sin el
    correo."""
    sentry_sdk.capture_message(f"Alta de {EMAIL}")
    (event,) = sentry_events()
    assert event["message"] == "Alta de <correo>"


def test_sentry_no_recibe_el_token():
    """Es el punto más serio: sin esto, el token viajaría a un TERCERO."""
    evento = {
        "transaction": "/novedades/baja/SECRETO-123/",
        "request": {"url": "https://sitio.cl/novedades/baja/SECRETO-123/"},
    }
    limpio = sentry_before_send(evento, {})
    # Control: el evento conserva la ruta, con el token tapado.
    assert limpio["transaction"] == "/novedades/baja/<redactado>/"
    assert limpio["request"]["url"] == "https://sitio.cl/novedades/baja/<redactado>/"
    assert "SECRETO-123" not in limpio["transaction"]
    assert "SECRETO-123" not in limpio["request"]["url"]


def test_la_redaccion_nunca_rompe_el_reporte():
    """Un evento con una forma inesperada se envía igual: la limpieza solo descarta lo que
    no pudo limpiar (`test_an_event_that_cannot_be_cleaned_is_not_sent`)."""
    assert sentry_before_send({"transaction": None, "request": "no-es-dict"}, {}) is not None
    assert sentry_before_send({}, {}) == {}


@pytest.mark.parametrize("name", ["community:confirm", "community:unsubscribe"])
def test_token_pages_send_no_referrer(client, name):
    """La URL de las páginas de confirmar y de darse de baja lleva el token, y esas páginas piden al
    navegador que no la mande como `Referer` en ninguna petición: con ella, quien la recibiera
    podría confirmar o dar de baja esa suscripción. El resto del sitio conserva su política."""
    sub = make_pending_subscriber(email=EMAIL)
    token = sub.confirm_token if name == "community:confirm" else sub.token
    assert client.get(reverse(name, args=[token]))["Referrer-Policy"] == "no-referrer"
    # Control positivo: el resto del sitio mantiene su política.
    assert client.get(reverse("site:home"))["Referrer-Policy"] == "same-origin"


@pytest.mark.parametrize(
    "key",
    ["password", "Authorization", "sessionid", "csrftoken", "x_forwarded_for", "email", "body"],
)
def test_what_a_record_attaches_under_a_sensitive_name_does_not_reach_sentry(sentry_events, key):
    """Lo que un registro adjunta con el nombre de una contraseña, una cookie, una IP o un dato
    de una persona se tapa a cualquier profundidad, se escriba como se escriba."""
    logging.getLogger("apps.community.views").error(
        "Fallo con datos adjuntos",
        extra={key: "VALOR-SECRETO", "intento": 2, "detalle": {key: "VALOR-SECRETO"}},
    )
    (event,) = sentry_events()
    assert "VALOR-SECRETO" not in json.dumps(event)
    # Control: lo demás de lo adjunto llega.
    assert event["extra"]["intento"] == 2


def _through_wsgi(path, **query):
    """La petición por el manejador WSGI, que es donde la integración de Django abre la traza:
    el cliente de pruebas no pasa por él. Como el cliente, deja abierta la conexión a la base,
    que es la de la transacción de la prueba."""
    environ = RequestFactory().get(path, query).environ
    status = []
    request_started.disconnect(close_old_connections)
    request_finished.disconnect(close_old_connections)
    try:
        response = WSGIHandler()(environ, lambda line, headers, exc_info=None: status.append(line))
        try:
            b"".join(response)
        finally:
            response.close()
    finally:
        request_started.connect(close_old_connections)
        request_finished.connect(close_old_connections)
    return status[0]


def _rate_limit_keys(monkeypatch):
    """Las claves de los contadores del límite de tasa que se usen desde ahora."""
    keys = []
    make_key = ratelimit_core._make_cache_key

    def spy(*args, **kwargs):
        keys.append(make_key(*args, **kwargs))
        return keys[-1]

    monkeypatch.setattr(ratelimit_core, "_make_cache_key", spy)
    return keys


def test_traces_carry_no_token_nor_cache_key_and_records_are_no_sentry_logs(
    sentry_traced, monkeypatch
):
    """Con las trazas activadas, cada petición sale en tramos con su URL: la de la baja lleva el
    token, que en una dirección que no existe también da nombre al tramo. Ninguna lleva una clave
    de la caché: ni la del contador del límite de tasa, que es un hash de la IP, ni las del
    sitemap. Los registros llegan como migas de un error, y no como «logs» de Sentry, que no
    pasan por la redacción de los eventos."""
    keys = _rate_limit_keys(monkeypatch)
    sub = make_pending_subscriber(email=EMAIL)
    unsubscribe = reverse("community:unsubscribe", args=[sub.token])
    assert _through_wsgi(reverse("site:search"), q="verso") == "200 OK"
    assert _through_wsgi(reverse("sitemap")) == "200 OK"
    assert _through_wsgi(unsubscribe) == "200 OK"
    assert _through_wsgi(f"{unsubscribe}sobra/") == "404 Not Found"
    log = logging.getLogger("apps.community.views")
    log.info("Registro INFO con las trazas activadas")
    log.error("Registro ERROR con las trazas activadas")

    sent = sentry_traced()
    kinds = [kind for kind, _ in sent]
    text = "".join(body for _, body in sent)
    # Control: las peticiones salieron en tramos, con su URL; el buscador usó su contador, y el
    # sitemap, su caché.
    assert "span" in kinds and keys and cache.get(listing_cache.GENERATION_KEY)
    assert "/buscar/" in text and "/sitemap.xml" in text
    assert "/novedades/baja/<redactado>/sobra/" in text
    for secret in [*keys, listing_cache.GENERATION_KEY, sub.token]:
        assert secret not in text
    # Control: el registro INFO llegó, como miga del error.
    (event,) = [json.loads(body) for kind, body in sent if kind == "event"]
    crumbs = [crumb.get("message") for crumb in event["breadcrumbs"]["values"]]
    assert "Registro INFO con las trazas activadas" in crumbs
    assert "log" not in kinds


def test_a_span_that_cannot_be_cleaned_leaves_without_its_data(sentry_traced, monkeypatch):
    """El SDK no deja descartar un tramo, y lo envía tal cual si la limpieza falla: la limpieza
    lo vacía."""

    def broken(value):
        raise RuntimeError("redacción rota")

    sub = make_pending_subscriber(email=EMAIL)
    monkeypatch.setattr(redaction, "_scrub", broken)
    assert _through_wsgi(reverse("community:unsubscribe", args=[sub.token])) == "200 OK"

    sent = sentry_traced()
    spans = [span for kind, body in sent if kind == "span" for span in json.loads(body)["items"]]
    # Control: la petición salió en tramos, con la limpieza rota.
    assert any(span["name"] == redaction.SPAN_MARK for span in spans)
    assert sub.token not in json.dumps(spans)
