"""El abuso de lo público: el límite de peticiones por IP de la búsqueda, el alta al boletín y
el envío de propuestas (config/ratelimit.py), y el bloqueo del acceso al panel tras los intentos
fallidos (django-axes).

Pasado el límite, el alta no se guarda y responde la página de siempre, con su aviso (en la del
boletín, junto al campo y con el correo escrito), y un 429 que dice en Retry-After cuánto falta
para que se renueve la ventana. La IP de cada cliente es la última de X-Forwarded-For, la que
añade el proxy, también si es privada, o la de la conexión si no hay proxy o si esa última no es
una dirección: nada de lo que escribe el cliente la decide. Los dos controles la resuelven igual,
y cada cliente tiene su propio cupo. Los intentos fallidos bloquean la cuenta solo desde esa IP,
o desde todo su bloque si es IPv6, aunque llegue la contraseña correcta, y el acierto de otra
cuenta desde esa IP no pone el contador a cero.
"""

import time

import pytest
from bs4 import BeautifulSoup
from django.contrib.auth import get_user_model
from django.test import Client, override_settings
from django.urls import reverse

from apps.community.models import NewsletterSubscriber

pytestmark = pytest.mark.django_db


def test_subscribe_is_rate_limited_by_ip(client, frozen_rate_limit_window):
    """Un alta nueva manda un correo de confirmación a la dirección escrita: sin el límite, desde
    una sola IP se podría mandar ese correo a direcciones ajenas sin fin. La sexta alta de la
    ventana no se guarda y la página avisa; las cinco primeras, dentro del cupo, sí quedan."""
    url = reverse("community:subscribe")
    for i in range(5):  # rate 5/m: cinco pasan
        client.post(url, {"email": f"ok{i}@example.com", "next": "/"})
    # El sexto queda limitado: sin alta y con aviso.
    resp = client.post(url, {"email": "extra@example.com", "next": "/"}, follow=True)
    assert b"Demasiados intentos" in resp.content
    # Control: las cinco altas dentro del cupo sí quedaron.
    assert NewsletterSubscriber.objects.filter(email__startswith="ok").count() == 5
    assert not NewsletterSubscriber.objects.filter(email="extra@example.com").exists()


def test_the_rate_limit_notice_waits_by_the_field_with_what_was_typed(
    client, frozen_rate_limit_window
):
    """El aviso del límite va en la página del boletín, junto al campo y con el correo escrito,
    para volver a intentarlo sin reescribirlo."""
    url = reverse("community:subscribe")
    for i in range(5):
        client.post(url, {"email": f"ok{i}@example.com", "next": "/"})
    resp = client.post(url, {"email": "extra@example.com", "next": "/"})
    sopa = BeautifulSoup(resp.content, "html.parser")
    correo = sopa.select_one("main #news-email")
    assert correo["value"] == "extra@example.com"
    aviso = sopa.select_one(f"#{correo['aria-describedby'].split()[0]}")
    assert "Demasiados intentos" in aviso.get_text()


# ── Pasado el límite: la página de siempre, con un 429 ─────────────────────


def _search(client):
    return client.get(reverse("site:search"), {"q": "umbral"})


def _subscribe(client):
    return client.post(reverse("community:subscribe"), {"email": "ana@example.org", "next": "/"})


def _submit(client):
    return client.post(reverse("submissions:submit"), {"title": "Un título"})


# Cada vista con límite: la petición, cuántas pasan en una ventana y con qué respuesta, el
# título de su página y dónde va el aviso, con su comienzo.
LIMITED = {
    "search": (_search, 60, 200, "Búsqueda", "main .empty", "Demasiadas búsquedas"),
    "subscribe": (
        _subscribe,
        5,
        302,
        "Suscripción a las novedades",
        "main .news-error",
        "Demasiados intentos",
    ),
    "submit": (_submit, 10, 200, "Enviar una propuesta", ".flash-error", "Has enviado demasiadas"),
}


@pytest.mark.parametrize("view", sorted(LIMITED))
def test_past_the_limit_the_usual_page_answers_429(client, frozen_rate_limit_window, view):
    """Pasado el límite responde la página de siempre, con su aviso, y un 429 que dice en
    Retry-After cuántos segundos faltan para que la ventana del contador se renueve. Control:
    la última petición dentro del cupo pasa como siempre."""
    send, allowed, status, title, where, notice = LIMITED[view]
    for _ in range(allowed):
        response = send(client)
    assert response.status_code == status
    response = send(client)
    left = frozen_rate_limit_window - int(time.time())
    assert response.status_code == 429
    assert left <= int(response["Retry-After"]) <= left + 1
    page = BeautifulSoup(response.content, "html.parser")
    assert page.select_one("main h1").get_text(strip=True) == title
    assert page.select_one(where).get_text(strip=True).startswith(notice)


# ── Resolución de IP tras el proxy: un cupo por cliente, no uno global ──────


# Caddy añade a la derecha de X-Forwarded-For la IP de quien se conecta; lo de su izquierda lo
# escribe el cliente. La de la derecha es de documentación (203.0.113.0/24), que no es pública,
# y las de la izquierda, públicas: un resolutor que saltara las direcciones que no son públicas
# contaría la que inventa el cliente.
CLIENT = "203.0.113.7"


def _subscribe_from(client, email, **meta):
    return client.post(reverse("community:subscribe"), {"email": email, "next": "/"}, **meta)


def test_client_ip_uses_rightmost_forwarded_for_and_is_spoof_safe(client, frozen_rate_limit_window):
    """La IP es la entrada MÁS A LA DERECHA de X-Forwarded-For, la que añade Caddy: lo que el
    cliente inventa a su izquierda no le da otro cupo."""
    for i in range(5):  # rate 5/m: cinco pasan
        forwarded = f"1.2.3.{i}, {CLIENT}"
        response = _subscribe_from(client, f"ok{i}@example.com", HTTP_X_FORWARDED_FOR=forwarded)
        assert response.status_code == 302
    forwarded = f"1.2.3.4, 9.9.9.9, {CLIENT}"
    response = _subscribe_from(client, "extra@example.com", HTTP_X_FORWARDED_FOR=forwarded)
    assert response.status_code == 429


def test_client_ip_falls_back_to_remote_addr_without_proxy(client, frozen_rate_limit_window):
    """Sin X-Forwarded-For, sin proxy delante, cuenta la IP de la conexión: cada una tiene su
    cupo."""
    for i in range(5):
        _subscribe_from(client, f"ok{i}@example.com", REMOTE_ADDR="198.51.100.4")
    extra = _subscribe_from(client, "extra@example.com", REMOTE_ADDR="198.51.100.4")
    other = _subscribe_from(client, "otra@example.com", REMOTE_ADDR="198.51.100.5")
    assert (extra.status_code, other.status_code) == (429, 302)


def test_rate_limit_buckets_are_isolated_per_client_ip(client, frozen_rate_limit_window):
    """Dos clientes reales distintos (distinta IP a la derecha de X-Forwarded-For) NO
    comparten el cupo: agotar el de uno no limita al otro (evita el DoS del cubo global)."""
    url = reverse("community:subscribe")
    ip_a = "203.0.113.10"
    for i in range(5):  # A agota su rate 5/m
        client.post(url, {"email": f"a{i}@example.com", "next": "/"}, HTTP_X_FORWARDED_FOR=ip_a)
    resp_a = client.post(
        url, {"email": "a-extra@example.com", "next": "/"}, HTTP_X_FORWARDED_FOR=ip_a, follow=True
    )
    assert b"Demasiados intentos" in resp_a.content  # A queda limitado
    # Cliente B, otra IP: su primer intento pasa (cupo independiente).
    resp_b = client.post(
        url,
        {"email": "b@example.com", "next": "/"},
        HTTP_X_FORWARDED_FOR="203.0.113.20",
        follow=True,
    )
    assert NewsletterSubscriber.objects.filter(email="b@example.com").exists()
    assert b"Demasiados intentos" not in resp_b.content


# Detrás de otro proxy o de la red de Docker, Caddy ve una dirección privada y la escribe al
# final. El cliente puede inventar, cada vez distinta, la entrada de su izquierda o una cabecera
# que algunos proxies escriben y Caddy no: si contara alguna de ellas, cada intento tendría un
# cupo nuevo.
@pytest.mark.parametrize(
    "written_by_the_client",
    [
        {"HTTP_X_FORWARDED_FOR": "{spoof}, 10.0.0.5"},
        {"HTTP_X_FORWARDED_FOR": "10.0.0.5", "HTTP_CLIENT_IP": "{spoof}"},
        {"HTTP_X_FORWARDED_FOR": "10.0.0.5", "HTTP_X_REAL_IP": "{spoof}"},
    ],
    ids=["a-su-izquierda", "client-ip", "x-real-ip"],
)
def test_a_private_last_entry_is_the_ip_whatever_the_client_writes(
    client, frozen_rate_limit_window, written_by_the_client
):
    """Tras otro proxy o la red de Docker, la última entrada de X-Forwarded-For es privada, y es la
    que cuenta: lo que el cliente inventa a su izquierda, o en Client-IP o X-Real-IP, no le da un
    cupo nuevo en cada intento. Otra dirección privada tiene el suyo: no cuentan todas como una."""

    def meta(spoof):
        return {key: value.format(spoof=spoof) for key, value in written_by_the_client.items()}

    for i in range(5):
        response = _subscribe_from(client, f"ok{i}@example.com", **meta(f"6.6.6.{i}"))
        assert response.status_code == 302
    assert _subscribe_from(client, "extra@example.com", **meta("9.9.9.9")).status_code == 429
    # Otra dirección privada tiene su propio cupo: no cuentan todas como una.
    other = _subscribe_from(client, "otra@example.com", HTTP_X_FORWARDED_FOR="10.0.0.6")
    assert other.status_code == 302


def test_a_last_entry_that_is_not_an_address_counts_the_connection(
    client, frozen_rate_limit_window, caplog
):
    """Si la última entrada de X-Forwarded-For no es una dirección, cuenta la de la conexión, ni
    otra entrada ni otra cabecera. Queda en el registro, sin nada de lo que escribió el
    cliente."""

    def meta(spoof, connection="198.51.100.4"):
        forwarded = f"{spoof}, no-es-una-ip"
        return {
            "HTTP_X_FORWARDED_FOR": forwarded,
            "HTTP_CLIENT_IP": spoof,
            "REMOTE_ADDR": connection,
        }

    for i in range(5):
        response = _subscribe_from(client, f"ok{i}@example.com", **meta(f"6.6.6.{i}"))
        assert response.status_code == 302
    assert _subscribe_from(client, "extra@example.com", **meta("9.9.9.9")).status_code == 429
    other = _subscribe_from(client, "otra@example.com", **meta("9.9.9.9", "198.51.100.5"))
    assert other.status_code == 302

    logged = [r for r in caplog.records if r.name == "config.clientip"]
    assert logged
    assert {r.levelname for r in logged} == {"WARNING"}
    text = "\n".join(r.getMessage() for r in logged)
    for written in ["no-es-una-ip", "6.6.6.", "9.9.9.9", "198.51.100."]:
        assert written not in text


def test_an_ipv4_written_as_ipv6_counts_as_itself(client, frozen_rate_limit_window):
    """Una IPv4 escrita como IPv6 (::ffff:a.b.c.d) comparte el cupo de esa IPv4, y no el de
    las demás escritas igual."""
    for i in range(5):
        forwarded = f"::ffff:{CLIENT}" if i % 2 else CLIENT
        response = _subscribe_from(client, f"ok{i}@example.com", HTTP_X_FORWARDED_FOR=forwarded)
        assert response.status_code == 302
    extra = _subscribe_from(client, "extra@example.com", HTTP_X_FORWARDED_FOR=f"::ffff:{CLIENT}")
    other = _subscribe_from(client, "otra@example.com", HTTP_X_FORWARDED_FOR="::ffff:203.0.113.8")
    assert (extra.status_code, other.status_code) == (429, 302)


# ── Bloqueo por cuenta e IP ────────────────────────────────────

ATTACKER = "203.0.113.50"
NEIGHBOUR = "203.0.113.51"
OTHER_IP = "198.51.100.60"
# Dos bloques /64 de IPv6, de las direcciones de documentación, que solo difieren en el último
# bit del prefijo.
BLOCK = "2001:db8:1:2"
OTHER_BLOCK = "2001:db8:1:3"


def _login(client, username, password, ip):
    return client.post(
        reverse("admin:login"),
        {"username": username, "password": password, "next": "/admin/"},
        HTTP_X_FORWARDED_FOR=ip,
    )


@pytest.fixture
def two_staff_accounts(db):
    model = get_user_model()
    model.objects.create_user("duena", password="clave-correcta-de-la-duena", is_staff=True)
    model.objects.create_user("autora", password="clave-correcta-de-la-autora", is_staff=True)


@override_settings(AXES_ENABLED=True, AXES_FAILURE_LIMIT=3)
def test_failed_attempts_lock_the_account_only_from_that_ip(client, two_staff_accounts):
    """Los intentos fallidos contra una cuenta del panel la bloquean desde esa IP, aunque llegue la
    contraseña correcta. Desde otra conexión, aunque sea la IPv4 contigua, se sigue entrando en
    ella, y desde esa IP, en otra cuenta: quien prueba contraseñas no deja a nadie fuera."""
    for _ in range(3):
        _login(client, "duena", "no-es-su-clave", ATTACKER)
    # Desde esa IP, la cuenta queda bloqueada, aunque llegue la contraseña correcta.
    assert _login(client, "duena", "clave-correcta-de-la-duena", ATTACKER).status_code == 429
    # La dueña entra desde su conexión, y otra cuenta entra desde la misma IP.
    assert _login(Client(), "duena", "clave-correcta-de-la-duena", OTHER_IP).status_code == 302
    assert _login(Client(), "autora", "clave-correcta-de-la-autora", ATTACKER).status_code == 302
    # Las IPv4 cuentan una por una: desde la contigua también se entra.
    assert _login(Client(), "duena", "clave-correcta-de-la-duena", NEIGHBOUR).status_code == 302


@override_settings(AXES_ENABLED=True, AXES_FAILURE_LIMIT=3)
def test_failed_attempts_from_an_ipv6_block_lock_the_account_in_the_whole_block(
    client, two_staff_accounts
):
    """Quien conecta por IPv6 suele tener un /64 entero: cambiar de dirección en cada intento no
    le da más intentos. La cuenta queda bloqueada en todo el bloque, aunque llegue la contraseña
    correcta, y desde otro bloque se sigue entrando."""
    for i in range(1, 4):
        _login(client, "duena", "no-es-su-clave", f"{BLOCK}::{i}")
    response = _login(Client(), "duena", "clave-correcta-de-la-duena", f"{BLOCK}:ffff::9")
    assert response.status_code == 429
    response = _login(Client(), "duena", "clave-correcta-de-la-duena", f"{OTHER_BLOCK}::1")
    assert response.status_code == 302


@override_settings(AXES_ENABLED=True, AXES_FAILURE_LIMIT=3, RATELIMIT_IPV6_MASK=48)
def test_the_lockout_groups_ipv6_by_the_rate_limit_block(client, two_staff_accounts):
    """El bloque lo da el ajuste del límite de peticiones: si este agrupa por /48, el bloqueo
    también, y los dos /64 caen en el mismo."""
    for i in range(1, 4):
        _login(client, "duena", "no-es-su-clave", f"{BLOCK}::{i}")
    response = _login(Client(), "duena", "clave-correcta-de-la-duena", f"{OTHER_BLOCK}::1")
    assert response.status_code == 429
    # Control: desde otro /48 se entra.
    response = _login(Client(), "duena", "clave-correcta-de-la-duena", "2001:db8:2::1")
    assert response.status_code == 302


@override_settings(AXES_ENABLED=True, AXES_FAILURE_LIMIT=3)
def test_axes_and_ratelimit_share_the_same_ip_resolver(client, two_staff_accounts):
    """El bloqueo cuenta por la misma IP que el límite de peticiones, la de más a la derecha:
    cambiar lo que el cliente inventa a su izquierda no le da más intentos, y otra conexión
    sigue entrando aunque invente a su izquierda la IP del atacante. Contar por la de más a la
    izquierda le daría intentos sin fin; contar por la de la conexión, que tras Caddy es la
    misma para todos, dejaría la cuenta bloqueada para todo el mundo."""
    for i in range(3):
        _login(client, "duena", "no-es-su-clave", f"1.2.3.{i}, {ATTACKER}")
    response = _login(client, "duena", "clave-correcta-de-la-duena", f"9.9.9.9, {ATTACKER}")
    assert response.status_code == 429
    response = _login(Client(), "duena", "clave-correcta-de-la-duena", f"{ATTACKER}, {OTHER_IP}")
    assert response.status_code == 302


@override_settings(AXES_ENABLED=True, AXES_FAILURE_LIMIT=3)
def test_another_account_logging_in_does_not_reset_the_count(client, two_staff_accounts):
    """Un acierto reinicia solo el contador de su cuenta desde su IP: si reiniciara el de la
    IP, una cuenta propia que acertara cada pocos intentos lo pondría a cero, y se podrían
    probar contraseñas contra otra cuenta sin fin."""
    _login(client, "duena", "no-es-su-clave", ATTACKER)
    _login(client, "duena", "tampoco", ATTACKER)
    assert _login(Client(), "autora", "clave-correcta-de-la-autora", ATTACKER).status_code == 302
    _login(client, "duena", "ni-esta", ATTACKER)
    assert _login(client, "duena", "clave-correcta-de-la-duena", ATTACKER).status_code == 429
