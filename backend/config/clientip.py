"""Resolución de la IP real del cliente para los controles anti-abuso.

Punto único de verdad compartido por django-ratelimit (`RATELIMIT_IP_META_KEY`) y
django-axes (`AXES_CLIENT_IP_CALLABLE`, a través de `lockout_ip`), de modo que el rate-limit
por IP y el bloqueo antifuerza-bruta cuenten SIEMPRE por la misma IP, la del cliente: tras el
proxy, `REMOTE_ADDR` es la de Caddy, y contar por ella juntaría a todos los clientes en un solo
cubo. Los dos cuentan cada IPv6 por su bloque (`RATELIMIT_IPV6_MASK`).

En producción `web` solo es accesible a través de Caddy —el único proxy de
confianza, en el borde—, que escribe al final de `X-Forwarded-For` la IP de quien se
conecta. Lo que haya a su izquierda, y cualquier otra cabecera (`Client-IP`, `X-Real-IP`…),
lo puede escribir el cliente. Por eso la IP es siempre la última entrada, también si es
privada (otro proxy delante, la red de Docker): saltarla para buscar una pública daría
con una que inventa el cliente. Sin cabecera (desarrollo/local o conexión directa) cuenta
`REMOTE_ADDR`, y también si la última entrada no es una dirección: tras Caddy es la misma
para todos, así que el control se endurece en vez de abrirse.

Asume que Caddy es el borde. Si en el futuro se antepone un CDN o balanceador,
habrá que revisar cuántos proxies de confianza hay delante.
"""

import ipaddress
import logging

from django.conf import settings

logger = logging.getLogger(__name__)


def client_ip(request):
    remote = request.META.get("REMOTE_ADDR", "")
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "").strip()
    if not forwarded:
        return remote
    try:
        ip = ipaddress.ip_address(forwarded.rsplit(",", 1)[-1].strip())
    except ValueError:
        logger.warning(
            "X-Forwarded-For no termina en una IP: cuenta la de la conexión",
            extra={"event": "clientip.bad_forwarded_for"},
        )
        return remote
    # Una IPv4 escrita como IPv6 (::ffff:a.b.c.d) es la misma IP. Sin esto, el límite de
    # peticiones la agruparía con el prefijo /64 de IPv6, que es el mismo para todas ellas.
    if ip.version == 6 and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    return str(ip)


def lockout_ip(request):
    """La IP con la que cuenta el bloqueo del panel: la del cliente, y si es IPv6, la de su
    bloque, el mismo con el que la agrupa el límite de peticiones (`RATELIMIT_IPV6_MASK`).

    Quien conecta por IPv6 suele tener un /64 entero: contando cada dirección, cambiaría de
    dirección en cada intento y probaría contraseñas contra una cuenta sin que se bloquee. Los
    registros de acceso del panel guardan esta dirección, la del bloque.
    """
    ip = client_ip(request)
    try:
        address = ipaddress.ip_address(ip)
    except ValueError:
        return ip
    if address.version == 4:
        return ip
    block = ipaddress.ip_network((address, settings.RATELIMIT_IPV6_MASK), strict=False)
    return str(block.network_address)
