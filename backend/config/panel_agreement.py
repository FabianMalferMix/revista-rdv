"""Los textos del panel que Django arma con el nombre de un modelo, concordados con su género y su
número.

Django los traduce con el artículo y el participio en masculino y sin plural propio: «El
convocatoria “…” fue agregado correctamente.», «Eliminado/s 2 poemas satisfactoriamente.». El
género de cada modelo se declara una vez, en `GENDERS`, y de ahí lo leen todos esos textos:

- los avisos al guardar, al borrar y al pedir una ficha que no existe (`panel_message`);
- las dos confirmaciones de borrar, la de la ficha y la de la lista, también cuando no se puede
  (`delete_wording` y `delete_selected_wording`), y la acción de borrar de la lista
  (`delete_selected_action`);
- lo que dice una lista de lo que está marcado, salvo el contador, que va sin género
  (`selection_wording`);
- el «Histórico» de lo que se agrega, se cambia o se borra dentro de una ficha
  (`history_message`).

`PanelWordingMixin` (config/panel.py) los pone en cada ficha del panel.
tests/config/test_panel_agreement.py lo vigila.
"""

import json
import re

from django.contrib.admin.models import LogEntry
from django.utils.html import escape, format_html
from django.utils.safestring import SafeString, mark_safe
from django.utils.text import get_text_list
from django.utils.translation import gettext

MASCULINE, FEMININE = "masculino", "femenino"

# El género de cada modelo del panel, por su nombre en singular: el de las fichas y el de los
# inlines. Va por el nombre porque el «Histórico» solo guarda el nombre. Los modelos de axes se
# llaman en inglés y, como préstamos, van en masculino.
GENDERS = {
    "access attempt": MASCULINE,
    "access failure": MASCULINE,
    "access log": MASCULINE,
    "aliado": MASCULINE,
    "artículo": MASCULINE,
    "artículo de la colección": MASCULINE,
    "autor de obra": MASCULINE,
    "autoría de artículo": FEMININE,
    "autoría de poema": FEMININE,
    "colaborador": MASCULINE,
    "colección": FEMININE,
    "convocatoria": FEMININE,
    "editorial": FEMININE,
    "envío": MASCULINE,
    "epígrafe": MASCULINE,
    "etiqueta": FEMININE,
    "evento": MASCULINE,
    "foto de evento": FEMININE,
    "grupo": MASCULINE,
    "hito": MASCULINE,
    "libro": MASCULINE,
    "mención en prensa": FEMININE,
    "nota editorial": FEMININE,
    "obra": FEMININE,
    "obra reseñada": FEMININE,
    "parte": FEMININE,
    "perfil del sitio": MASCULINE,
    "poema": MASCULINE,
    "poema de la colección": MASCULINE,
    "publicación": FEMININE,
    "punto de venta": MASCULINE,
    "página": FEMININE,
    "recurso": MASCULINE,
    "red social": FEMININE,
    "red social del sitio": FEMININE,
    "registro": MASCULINE,
    "sección": FEMININE,
    "suscriptor": MASCULINE,
    "transición editorial": FEMININE,
    "usuario": MASCULINE,
}


def agreement(name, count=1):
    """Las palabras que concuerdan con `name`, el nombre en singular de un modelo, para `count`
    filas: el artículo (`the`; `The`, con mayúscula; `of_the`, tras «de»), la terminación de un
    participio (`ending`), «otra» u «otro» (`another`) y el pronombre (`it`). Un nombre sin
    género declarado va en masculino, como lo dice Django."""
    feminine = GENDERS.get(str(name)) == FEMININE
    if count == 1:
        the = "la" if feminine else "el"
        words = {
            "of_the": "de la" if feminine else "del",
            "ending": "a" if feminine else "o",
            "another": "otra" if feminine else "otro",
            "it": "la" if feminine else "lo",
        }
    else:
        the = "las" if feminine else "los"
        words = {
            "of_the": f"de {the}",
            "ending": "as" if feminine else "os",
            "another": "otras" if feminine else "otros",
            "it": the,
        }
    return {"the": the, "The": the.capitalize(), **words}


# Los avisos de Django que nombran el modelo, por sus textos en inglés (los que Django traduce),
# y cómo los dice el panel. Cuando son dos, Django los junta con un espacio.
_ADDED = "The {name} “{obj}” was added successfully."
MESSAGES = (
    ((_ADDED,), "{The} {name} “{obj}” fue agregad{ending} correctamente."),
    (
        (_ADDED, "You may edit it again below."),
        "{The} {name} “{obj}” fue agregad{ending} correctamente. "
        "Puede volver a editar{it} a continuación.",
    ),
    (
        ("The {name} “{obj}” was added successfully. You may add another {name} below.",),
        "{The} {name} “{obj}” fue agregad{ending} correctamente. "
        "Puede agregar {another} {name} a continuación.",
    ),
    (
        ("The {name} “{obj}” was changed successfully.",),
        "{The} {name} “{obj}” se cambió correctamente.",
    ),
    (
        ("The {name} “{obj}” was changed successfully. You may edit it again below.",),
        "{The} {name} “{obj}” se cambió correctamente. Puede volver a editar{it} a continuación.",
    ),
    (
        ("The {name} “{obj}” was changed successfully. You may add another {name} below.",),
        "{The} {name} “{obj}” se cambió correctamente. "
        "Puede agregar {another} {name} a continuación.",
    ),
    (
        ("The %(name)s “%(obj)s” was deleted successfully.",),
        "{The} {name} “{obj}” fue eliminad{ending} correctamente.",
    ),
    (
        ("%(name)s with ID “%(key)s” doesn’t exist. Perhaps it was deleted?",),
        "{The} {name} con el ID “{key}” no existe. ¿Quizás fue eliminad{ending}?",
    ),
    (
        ("Successfully deleted %(count)d %(items)s.",),
        "Eliminad{ending} {count} {name} correctamente.",
    ),
)

# Qué va en cada hueco de los textos de Django: el nombre del modelo, que el panel conoce, y lo
# demás, que se lee del aviso.
_SLOTS = {
    "{name}": None,
    "%(name)s": None,
    "{obj}": "(?P<obj>.+)",
    "%(obj)s": "(?P<obj>.+)",
    "%(key)s": "(?P<key>.+)",
    "%(count)d": r"(?P<count>\d+)",
    "%(items)s": "(?P<items>.+)",
}


def panel_message(opts, message):
    """`message`, un aviso de Django sobre filas del modelo de `opts`, dicho por el panel; otro
    aviso, tal cual. El que Django arma en HTML, con el enlace a la ficha, sigue en HTML: lo que
    se lee de él ya viene escapado."""
    html = isinstance(message, SafeString)
    name = escape(opts.verbose_name) if html else str(opts.verbose_name)
    for msgids, text in MESSAGES:
        pattern = re.escape(" ".join(gettext(msgid) for msgid in msgids))
        for slot, group in _SLOTS.items():
            pattern = pattern.replace(re.escape(slot), group or re.escape(name))
        if not (match := re.fullmatch(pattern, str(message))):
            continue
        found = match.groupdict()
        found.pop("items", None)
        count = int(found.pop("count", 1))
        words = {
            **agreement(opts.verbose_name, count),
            "count": count,
            "name": opts.verbose_name if count == 1 else opts.verbose_name_plural,
        }
        if html:
            read = {}
            for key, value in found.items():
                # Se marca como seguro lo que se leyó del aviso de Django: lo armó
                # `format_html`, y ya viene escapado.
                read[key] = mark_safe(value)  # nosec B308, B703
            return format_html(text, **words, **read)
        return text.format(**words, **found)
    return message


# Las frases de las dos confirmaciones de borrar: el título, la pregunta y lo que dice cuando no
# se puede. Las de la ficha nombran además la fila; las de la lista concuerdan también con cuántas
# filas se marcaron. Ni la pregunta ni los botones dan por hecho quién responde. En una ficha, que
# la cuenta no pueda borrar lo que caería en cascada no pasa en el panel (ningún modelo con ficha
# borra en cascada otro con ficha), y esa frase queda la de Django.
_DELETE_BUTTONS = {"confirm": "Sí, eliminar", "cancel": "No, volver"}
DELETE_WORDING = {
    "title": "Eliminar {the} {name}",
    "cannot_title": "No se puede eliminar {the} {name}",
    "question": "¿Eliminar {the} {name} “{obj}”? Se borrarán los siguientes objetos relacionados:",
    "protected": (
        "La eliminación {of_the} {name} “{obj}” requeriría eliminar los siguientes objetos "
        "relacionados protegidos:"
    ),
    **_DELETE_BUTTONS,
}
DELETE_SELECTED_ACTION = "Eliminar {the} {name} seleccionad{ending}"
DELETE_SELECTED_WORDING = {
    "title": DELETE_SELECTED_ACTION,
    "cannot_title": "No se {can} eliminar {the} {name} seleccionad{ending}",
    "question": (
        "¿Eliminar {the} {name} seleccionad{ending}? Todos los siguientes objetos y sus elementos "
        "relacionados serán borrados:"
    ),
    "forbidden": (
        "La eliminación {of_the} {name} seleccionad{ending} resultaría en el borrado de objetos "
        "relacionados, pero su cuenta no tiene permisos para borrar los siguientes tipos de "
        "objetos:"
    ),
    "protected": (
        "La eliminación {of_the} {name} seleccionad{ending} requeriría el borrado de los "
        "siguientes objetos protegidos relacionados:"
    ),
    **_DELETE_BUTTONS,
}


def _words(opts, count=1):
    return {
        **agreement(opts.verbose_name, count),
        "name": opts.verbose_name if count == 1 else opts.verbose_name_plural,
        "can": "puede" if count == 1 else "pueden",
    }


def delete_wording(opts, obj):
    """Las frases de la confirmación de borrar `obj` desde su ficha."""
    words = _words(opts)
    return {key: format_html(text, obj=obj, **words) for key, text in DELETE_WORDING.items()}


def delete_selected_wording(opts, count):
    """Las frases de la confirmación de borrar `count` filas marcadas en la lista."""
    words = _words(opts, count)
    return {key: text.format(**words) for key, text in DELETE_SELECTED_WORDING.items()}


def delete_selected_action(opts):
    """El nombre de la acción de borrar de la lista, que sirve para una fila o para varias."""
    return DELETE_SELECTED_ACTION.format(**_words(opts, count=2))


# Lo que dice una lista de lo que está marcado. El contador lo escribe admin/js/actions.js al
# cargar la página y con cada fila que se marca, con el texto de
# config/locale/es/LC_MESSAGES/djangojs.po: el guion no sabe de qué modelo es la lista, y el
# contador va sin género. Lo que pinta el servidor antes de que corra el guion dice lo mismo.
# Cuando las filas no caben en una página, el enlace que las marca todas y lo que se dice después
# nombran el modelo, concordado.
SELECTION = {
    "counter": "Selección: {sel} de {cnt}",
    "all": "Selección: {the} {total} {name}",
    "select_all": "Seleccionar {the} {total} {name}",
    "select_all_title": "Seleccionar {the} {name} de todas las páginas",
}


def selection_wording(opts, shown, total):
    """Lo que dice la lista del modelo de `opts` de lo que está marcado, con `shown` filas en la
    página y `total` en todas: el contador sin nada marcado, lo que dice con todas marcadas y el
    enlace que las marca."""
    words = _words(opts, total)
    return {
        "selection_note": SELECTION["counter"].format(sel=0, cnt=shown),
        "selection_note_all": SELECTION["all"].format(total=total, **words),
        "selection_all": {
            "label": SELECTION["select_all"].format(total=total, **words),
            "title": SELECTION["select_all_title"].format(**words),
        },
    }


HISTORY = {
    "added": "Agregad{ending} {the} {name} “{object}”.",
    "changed": "Cambios en {fields} {of_the} {name} “{object}”.",
    "deleted": "Eliminad{ending} {the} {name} “{object}”.",
}


def _named(part):
    """(qué pasó, con qué fila) de una parte del «Histórico» que nombra un modelo: una fila de
    un inline. None si no nombra ninguno."""
    if isinstance(part, dict) and len(part) == 1:
        [(action, detail)] = part.items()
        if action in HISTORY and isinstance(detail, dict) and "name" in detail:
            return action, detail
    return None


def history_message(change_message):
    """Lo que dice el «Histórico» de un cambio. Django lo guarda como una lista en JSON y lo dice
    al pintarlo: lo que nombra un modelo se dice aquí, concordado con él, y lo demás, como lo
    dice Django. Si nada nombra un modelo, o no es una lista, queda tal cual."""
    try:
        parts = json.loads(change_message) if change_message.startswith("[") else None
    except json.JSONDecodeError:
        parts = None
    if not isinstance(parts, list) or not any(map(_named, parts)):
        return change_message
    texts = []
    for part in parts:
        if (named := _named(part)) is None:
            texts.append(LogEntry(change_message=json.dumps([part])).get_change_message())
            continue
        action, detail = named
        name = gettext(detail["name"])
        fields = [gettext(field) for field in detail.get("fields", [])]
        texts.append(
            HISTORY[action].format(
                **agreement(name),
                name=name,
                object=detail.get("object", ""),
                fields=get_text_list(fields, gettext("and")),
            )
        )
    return " ".join(texts)
