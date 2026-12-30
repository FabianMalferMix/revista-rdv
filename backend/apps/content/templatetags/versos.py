import re

from django import template
from django.utils.html import format_html_join
from django.utils.text import Truncator

register = template.Library()


@register.filter
def primeros_versos(cuerpo, cuantos=3):
    """Los primeros versos de un poema: sus primeras líneas con texto.

    El cuerpo es texto plano y el corte de verso es del autor, así que un verso es una
    línea. Las líneas en blanco (saltos de estrofa, aire al comienzo) no cuentan, y la
    sangría se descarta: en un índice el verso se cita, no se compone.
    """
    versos = []
    for linea in (cuerpo or "").splitlines():
        linea = " ".join(linea.split())
        if linea:
            versos.append(linea)
            if len(versos) == int(cuantos):
                break
    return versos


def _cut_at_word(verso, letras):
    """El verso cortado en la última palabra que cabe en `letras`, con puntos suspensivos."""
    corte = verso[: letras + 1].rsplit(" ", 1)[0] if " " in verso[:letras] else verso[:letras]
    return corte.rstrip(" ,;:.—") + "…"


# Lo que la portada cita del poema destacado, como mucho.
FEATURED_VERSES = 6
FEATURED_LETTERS = 280


def _stanzas(cuerpo):
    """Las estrofas del poema: grupos de líneas, con su sangría, separados por líneas en
    blanco (varias seguidas cuentan como un solo salto)."""
    estrofas, actual = [], []
    for linea in (cuerpo or "").splitlines():
        if linea.strip():
            actual.append(linea.rstrip())
        elif actual:
            estrofas.append(actual)
            actual = []
    if actual:
        estrofas.append(actual)
    return estrofas


@register.filter
def opening_stanzas(cuerpo, cuantos=FEATURED_VERSES):
    """El comienzo del poema tal como está escrito, para componerlo con `versos`.

    Entran estrofas enteras mientras sumen hasta `cuantos` versos y FEATURED_LETTERS
    letras: el extracto no corta una estrofa si puede evitarlo. Si ya la primera no cabe,
    se corta en el verso, y el verso que no cabe, en una palabra con puntos suspensivos
    (un poema en prosa es un solo verso largo); si para él quedan menos de cuarenta letras,
    no se cita. Conserva la sangría y los saltos de estrofa.
    """
    citadas, versos_citados, letras = [], 0, 0
    for estrofa in _stanzas(cuerpo):
        largo = sum(len(linea.strip()) for linea in estrofa)
        if versos_citados + len(estrofa) <= cuantos and letras + largo <= FEATURED_LETTERS:
            citadas.append(estrofa)
            versos_citados += len(estrofa)
            letras += largo
            continue
        if not citadas:
            cortada = []
            for linea in estrofa:
                quedan = FEATURED_LETTERS - letras
                if len(cortada) < cuantos and len(linea.strip()) <= quedan:
                    cortada.append(linea)
                    letras += len(linea.strip())
                    continue
                if len(cortada) < cuantos and (not cortada or quedan >= 40):
                    sangria = linea[: len(linea) - len(linea.lstrip())]
                    cortada.append(sangria + _cut_at_word(linea.strip(), quedan))
                break
            citadas.append(cortada)
        break
    return "\n\n".join("\n".join(estrofa) for estrofa in citadas)


# Lo que cita de un poema su cuartilla (`partials/_cuartilla.html`), como mucho.
CUARTILLA_VERSES = 5
CUARTILLA_LETTERS = 150


@register.filter
def opening_verses(cuerpo):
    """El comienzo del poema para su cuartilla, tal como está escrito, para componerlo con
    `versos`: hasta CUARTILLA_VERSES versos y CUARTILLA_LETTERS letras entre todos.

    A diferencia de `opening_stanzas`, una estrofa puede quedar a medias: la cuartilla enseña
    los primeros versos, sean de una estrofa o de dos, y conserva la sangría y el salto entre
    ellas. Un poema de versos largos, o en prosa, no la llena: el verso que no cabe se corta en
    una palabra, con puntos suspensivos, y ahí termina la cita. Si para él quedan menos de
    cuarenta letras, no se cita.
    """
    citadas, versos_citados, letras = [], 0, 0
    sigue = True
    for estrofa in _stanzas(cuerpo):
        citada = []
        for linea in estrofa:
            quedan = CUARTILLA_LETTERS - letras
            if len(linea.strip()) > quedan:
                if not versos_citados or quedan >= 40:
                    sangria = linea[: len(linea) - len(linea.lstrip())]
                    citada.append(sangria + _cut_at_word(linea.strip(), quedan))
                sigue = False
                break
            citada.append(linea)
            versos_citados += 1
            letras += len(linea.strip())
            if versos_citados == CUARTILLA_VERSES:
                sigue = False
                break
        if citada:
            citadas.append(citada)
        if not sigue:
            break
    return "\n\n".join("\n".join(estrofa) for estrofa in citadas)


# El manifiesto en la portada: hasta su primera pausa, si llega antes de estas palabras (ver
# «La hoja, lámina a dos tintas» en docs/deferidos-y-decisiones.md).
PALABRAS_DEL_MANIFIESTO = 36
_PAUSA = re.compile(r"[.:;?!](?=\s|$)")


@register.filter
def primera_pausa(texto, tope=PALABRAS_DEL_MANIFIESTO):
    """El comienzo de un texto hasta su primera pausa: punto, dos puntos, punto y coma, o
    cierre de pregunta o de exclamación.

    Un corte por número de palabras deja el manifiesto a media frase, y en letra de cartel
    se nota más. Los dos puntos y el punto y coma se cierran con punto: lo que viene después
    (una enumeración, otra idea) no se cita. Si no hay pausa, o llega pasadas `tope`
    palabras, se corta en la palabra 28, con « …».
    """
    texto = " ".join((texto or "").split())
    pausa = _PAUSA.search(texto)
    if pausa and len(texto[: pausa.start()].split()) <= int(tope):
        signo = pausa.group()
        return texto[: pausa.start()] + ("." if signo in ":;" else signo)
    return Truncator(texto).words(28, truncate=" …")


@register.filter
def primer_verso(cuerpo):
    """El primer verso, o cadena vacía si el poema no tiene ninguna línea con texto."""
    versos = primeros_versos(cuerpo, 1)
    return versos[0] if versos else ""


@register.filter
def versos(cuerpo):
    """El poema marcado verso a verso, agrupado en estrofas.

    Cada línea es un `<span class="verso">` y cada grupo de líneas separado por una línea
    en blanco, un `<p class="estrofa">`. Con eso el CSS puede dar sangría francesa a un
    verso largo que no cabe —la continuación se lee como continuación, no como un verso
    nuevo— y un salto propio entre estrofas.

    El texto lo escribe una persona: `format_html_join` escapa cada verso al envolverlo,
    y nada se marca como seguro a mano (el SAST del CI bloquea `mark_safe`, con razón: es
    donde se cuela un XSS). La sangría inicial de cada verso se conserva
    tal cual (el CSS la respeta con `white-space:pre-wrap`); varias líneas en blanco
    seguidas cuentan como un solo salto de estrofa.
    """
    estrofas = _stanzas(cuerpo)
    return format_html_join(
        "",
        '<p class="estrofa">{}</p>',
        (
            (
                format_html_join(
                    "", '<span class="verso">{}</span>', ((verso,) for verso in estrofa)
                ),
            )
            for estrofa in estrofas
        ),
    )
