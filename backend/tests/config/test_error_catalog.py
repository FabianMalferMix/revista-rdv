"""El catálogo de los errores de operación (docs/errores.md) cuadra con el registro de los códigos
(config/events.py): cada código tiene su entrada, con el código como título, cada título «## »
del catálogo es un código del registro, y las entradas van en el orden del registro. Cada entrada
dice qué significa, la causa probable y qué hacer, y su urgencia es una de tres, con su porqué.

Lee docs/errores.md, en la raíz del repositorio: en el contenedor de desarrollo, que solo monta
backend/, se salta; la corren el CI y tools/ci/checks.py.
"""

import re
from bisect import bisect_left

import pytest

from config.events import EVENTS
from tests.repo_root import read

CATALOG = "docs/errores.md"
REGISTRY = "backend/config/events.py"
LABELS = ("**Qué significa.**", "**Causa probable.**", "**Qué hacer.**", "**Urgencia:**")
URGENCY = LABELS[-1]
URGENCIES = ("ahora", "en el día", "cuando se pueda")
TITLE = re.compile(r"`([^`\s]+)`")


def _listed(items):
    """«a», «b» y «c»."""
    quoted = [f"«{item}»" for item in items]
    return ", ".join(quoted[:-1]) + " y " + quoted[-1]


def entries(text):
    """Las entradas del catálogo, en orden, como (línea del título, título, cuerpo). Un título es
    una línea que empieza con «## » fuera de un bloque de código, y su cuerpo llega hasta el
    siguiente; lo que va antes del primero es la introducción."""
    found, fenced = [], False
    for number, line in enumerate(text.splitlines(), start=1):
        if line.lstrip().startswith("```"):
            fenced = not fenced
        elif not fenced and line.startswith("## "):
            found.append((number, line[3:].strip(), []))
            continue
        if found:
            found[-1][2].append(line)
    return [(number, title, "\n".join(body)) for number, title, body in found]


def _paragraph(body, start):
    """El párrafo del cuerpo que empieza en `start`, en una sola línea."""
    end = re.search(r"\n[ \t]*\n", body[start:])
    stop = start + end.start() if end else len(body)
    return " ".join(body[start:stop].split())


def _urgency_problems(code, line, paragraph):
    """La urgencia es la palabra hasta el primer punto, y el porqué, lo que sigue."""
    value, _, reason = paragraph.removeprefix(URGENCY).partition(".")
    value, reason = value.strip(), reason.strip()
    if value not in URGENCIES:
        return [
            f"{CATALOG}:{line}: la urgencia de «{code}» es «{value}», y solo valen "
            f"{_listed(URGENCIES)}. Con otra palabra, quien recibe varios avisos a la vez no sabe "
            f"cuál atender primero. Empieza el párrafo con «{URGENCY} ahora.», «{URGENCY} en el "
            f"día.» o «{URGENCY} cuando se pueda.», y sigue con el porqué."
        ]
    if not reason:
        return [
            f"{CATALOG}:{line}: la urgencia de «{code}» no dice por qué. Con el porqué, quien la "
            "lee puede juzgar un caso que no sea el típico. Sigue el valor con una frase: "
            f"«{URGENCY} {value}. <por qué>»."
        ]
    return []


def _entry_problems(code, line, body):
    """Lo que le falta a la entrada de un código del registro: sus cuatro párrafos, y una
    urgencia que sea una de tres, con su porqué."""
    found = []
    for label in LABELS:
        starts = [match.start() for match in re.finditer(rf"^{re.escape(label)}", body, re.M)]
        if not starts:
            found.append(
                f"{CATALOG}:{line}: a la entrada de «{code}» le falta «{label}». Cada entrada dice "
                "qué significa el código, su causa probable, qué hacer y su urgencia, para que "
                "quien lo reciba no tenga que leer el código del sitio. Añádele un párrafo que "
                f"empiece con «{label}»."
            )
        elif len(starts) > 1:
            found.append(
                f"{CATALOG}:{line}: la entrada de «{code}» tiene «{label}» {len(starts)} veces. "
                "Con dos párrafos iguales no se sabe cuál vale: deja uno solo, con lo que digan "
                "los dos."
            )
        elif label == URGENCY:
            at = line + 1 + body.count("\n", 0, starts[0])
            found += _urgency_problems(code, at, _paragraph(body, starts[0]))
    return found


def problems(text, codes=EVENTS):
    """Lo que no cuadra entre el catálogo y el registro de los códigos, cada cosa con dónde está
    y qué hacer."""
    found, seen = [], {}
    example = next(iter(codes))
    for line, title, body in entries(text):
        match = TITLE.fullmatch(title)
        if match is None:
            found.append(
                f"{CATALOG}:{line}: el título «## {title}» no es el de una entrada. Cada título "
                f"«## » del catálogo es un código de {REGISTRY} entre comillas invertidas, como "
                f"«## `{example}`», y así esta prueba sabe que no falta ninguno. Si es una "
                "entrada, escribe así su código; si es parte de la introducción, quítale el "
                "«## »: los apartados de la introducción van en negrita."
            )
            continue
        code = match.group(1)
        if code not in codes:
            found.append(
                f"{CATALOG}:{line}: «## `{code}`» no es un código de {REGISTRY}. Una entrada sin "
                "código explica un aviso que el sitio ya no da, y el código que lo sustituyó se "
                f"queda sin la suya. Si el código cambió de nombre, pon en el título el de "
                f"{REGISTRY}; si ya no existe, borra la entrada."
            )
            continue
        if code in seen:
            found.append(
                f"{CATALOG}:{line}: «{code}» ya tiene entrada en la línea {seen[code]}. Con dos, "
                "quien busque el código puede quedarse con la que no vale: junta lo que digan en "
                "una y borra la otra."
            )
            continue
        seen[code] = line
        found += _entry_problems(code, line, body)
    found += _order_problems(seen, list(codes))
    for code in codes:
        if code not in seen:
            found.append(
                f"{CATALOG}: falta la entrada de «{code}», que está en {REGISTRY}. Quien "
                "reciba ese código en Sentry o en el log no encontraría qué significa ni qué "
                f"hacer. Añade a {CATALOG}, en el orden de {REGISTRY}, el título «## `{code}`» "
                f"con cuatro párrafos: {_listed(LABELS)}."
            )
    return found


def _out_of_order(ranks):
    """Las posiciones de `ranks` que sobran para que las demás vayan de menor a mayor: las que
    quedan fuera de la subsecuencia creciente más larga. Así se nombra solo la entrada que se
    movió, y no todas las que dejó atrás."""
    tails, tail_at, previous = [], [], []
    for at, rank in enumerate(ranks):
        k = bisect_left(tails, rank)
        if k == len(tails):
            tails.append(rank)
            tail_at.append(at)
        else:
            tails[k], tail_at[k] = rank, at
        previous.append(tail_at[k - 1] if k else None)
    kept, at = set(), (tail_at[-1] if tail_at else None)
    while at is not None:
        kept.add(at)
        at = previous[at]
    return [at for at in range(len(ranks)) if at not in kept]


def _order_problems(seen, order):
    """Las entradas que no van en el orden del registro, cada una con su línea y con la entrada
    tras la que va. `seen` son las entradas del catálogo, en su orden, con su línea."""
    listed = list(seen)
    found = []
    for at in _out_of_order([order.index(code) for code in listed]):
        code = listed[at]
        before = [other for other in order[: order.index(code)] if other in seen]
        where = f"tras la de «{before[-1]}»" if before else "al principio, antes de las demás"
        found.append(
            f"{CATALOG}:{seen[code]}: la entrada de «{code}» no va en el orden de {REGISTRY}, "
            "que promete la introducción del catálogo y que deja juntas las entradas de cada "
            f"área. Muévela {where}."
        )
    return found


def _report(found):
    return "El catálogo de los errores no cuadra con su registro:\n" + "\n".join(found)


def test_each_registered_code_has_one_complete_entry_in_the_catalog():
    """Cada código de config/events.py tiene en docs/errores.md una entrada completa, y cada
    entrada es de un código del registro: si no, quien recibe un aviso no encuentra qué hacer, o
    lee lo de un código que el sitio ya no da."""
    found = problems(read(CATALOG))
    assert not found, _report(found)


# Un registro y un catálogo de pruebas, para los controles: el real cambia con cada código.
CODES = ("demo.first_failed", "demo.second_warning")


def _entry(code, urgency="en el día. Alguien espera."):
    """Una entrada completa, con un bloque de órdenes que lleva una línea «## » dentro."""
    return (
        f"## `{code}`\n\n"
        "**Qué significa.** Algo falló.\n\n"
        "**Causa probable.** Un servicio caído.\n\n"
        "**Qué hacer.** Busca el código en el log:\n\n"
        "```bash\n"
        "## un comentario dentro del bloque no es un título\n"
        f"docker compose $COMPOSE logs web | grep -F {code}\n"
        "```\n\n"
        f"**Urgencia:** {urgency}\n"
    )


def _catalog(*parts):
    """Un catálogo: una introducción, sin títulos «## », y las entradas."""
    return "# Catálogo\n\n**Dónde se ve el código.** En el log.\n\n" + "\n".join(parts)


def test_a_complete_catalog_passes():
    """El control positivo: un catálogo con todo en su sitio, también con una línea «## » dentro
    de un bloque de código, no da ningún problema. Sin él, los controles de abajo pasarían
    también con una comprobación que lo rechazara todo."""
    found = problems(_catalog(*map(_entry, CODES)), CODES)
    assert not found, _report(found)


def test_a_code_without_an_entry_fails_naming_it():
    """Un código del registro sin entrada: el mensaje lo nombra y dice qué título añadir."""
    found = problems(_catalog(_entry(CODES[0])), CODES)
    assert len(found) == 1, _report(found)
    assert f"falta la entrada de «{CODES[1]}»" in found[0], _report(found)
    assert f"«## `{CODES[1]}`»" in found[0], _report(found)


@pytest.mark.parametrize("title", ["`demo.renamed`", "Notas"])
def test_an_entry_without_a_registered_code_fails_naming_its_line(title):
    """Un título que no es un código del registro, sea un código que cambió de nombre o un título
    de otra clase: el mensaje dice en qué línea está."""
    text = _catalog(*map(_entry, CODES), f"## {title}\n\nTexto.\n")
    line = text.splitlines().index(f"## {title}") + 1
    found = problems(text, CODES)
    assert len(found) == 1, _report(found)
    assert found[0].startswith(f"{CATALOG}:{line}: "), _report(found)
    assert f"«## {title}»" in found[0], _report(found)


@pytest.mark.parametrize("label", LABELS)
def test_an_entry_missing_a_part_fails_naming_it(label):
    """Una entrada sin uno de sus cuatro párrafos: el mensaje dice cuál y de qué código."""
    text = _catalog(_entry(CODES[0]).replace(label, "**Notas.**"), _entry(CODES[1]))
    found = problems(text, CODES)
    assert len(found) == 1, _report(found)
    assert f"a la entrada de «{CODES[0]}» le falta «{label}»" in found[0], _report(found)


@pytest.mark.parametrize(
    ("urgency", "expected"),
    [("pronto. Alguien espera.", "es «pronto», y solo valen"), ("ahora.", "no dice por qué")],
)
def test_an_urgency_outside_the_three_or_without_its_reason_fails(urgency, expected):
    """La urgencia es una de tres y lleva su porqué: otra palabra no ordena nada, y sin el porqué
    no se puede juzgar un caso que no sea el típico."""
    found = problems(_catalog(_entry(CODES[0], urgency), _entry(CODES[1])), CODES)
    assert len(found) == 1, _report(found)
    assert f"la urgencia de «{CODES[0]}»" in found[0], _report(found)
    assert expected in found[0], _report(found)


def test_a_code_with_two_entries_fails():
    """Dos entradas del mismo código: la segunda dice en qué línea está la primera."""
    found = problems(_catalog(*map(_entry, CODES), _entry(CODES[0])), CODES)
    assert len(found) == 1, _report(found)
    assert f"«{CODES[0]}» ya tiene entrada en la línea 5" in found[0], _report(found)


# Un registro de tres códigos, para los controles del orden.
ORDERED = (*CODES, "demo.third_error")


@pytest.mark.parametrize(
    ("catalog", "moved", "where"),
    [
        ((0, 2, 1), ORDERED[2], f"Muévela tras la de «{ORDERED[1]}»."),
        ((2, 0, 1), ORDERED[2], f"Muévela tras la de «{ORDERED[1]}»."),
        ((1, 2, 0), ORDERED[0], "Muévela al principio, antes de las demás."),
    ],
    ids=["dos-cambiadas-de-sitio", "una-adelantada", "una-atrasada"],
)
def test_an_entry_out_of_order_fails_naming_its_line_and_where_it_goes(catalog, moved, where):
    """Una entrada fuera del orden del registro: el mensaje dice su línea y tras cuál va, y nombra
    solo la que se movió, no todas las que dejó atrás. Con dos cambiadas de sitio, nombra la
    primera que aparece. La introducción del catálogo promete ese orden, que deja juntas las
    entradas de cada área."""
    text = _catalog(*(_entry(ORDERED[rank]) for rank in catalog))
    line = text.splitlines().index(f"## `{moved}`") + 1
    found = problems(text, ORDERED)
    assert len(found) == 1, _report(found)
    assert found[0].startswith(f"{CATALOG}:{line}: la entrada de «{moved}» no va en el orden"), (
        _report(found)
    )
    assert found[0].endswith(where), _report(found)


def test_the_catalog_in_the_order_of_the_registry_passes():
    """El control del orden: las mismas tres entradas, en el orden del registro, no dan ningún
    problema. Sin él, las pruebas del orden pasarían también con una comprobación que rechazara
    cualquier orden."""
    found = problems(_catalog(*map(_entry, ORDERED)), ORDERED)
    assert not found, _report(found)
