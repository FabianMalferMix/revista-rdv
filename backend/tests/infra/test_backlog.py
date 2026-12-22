"""El backlog de código cuadra: cada fila del plan (§2) tiene su ficha (§3), con el mismo título,
el mismo tamaño y el mismo lanzamiento; los números van seguidos, y la línea de avance dice cuántos
tickets hay, cuántos están hechos y cuántos hay de cada tamaño.

Antes se cuadraba a mano. Lee docs/backlog-codigo.md: en el contenedor de desarrollo, que solo
monta backend/, se salta; la corren el CI y tools/ci/checks.py.
"""

import re
from collections import Counter

from tests.repo_root import read

BACKLOG = "docs/backlog-codigo.md"
ROW = re.compile(r"^\| (B\d{2,3}) \| (.+?) \| (.+?) \| (\S+) \| (\S+) \| (.+?) \|$", re.M)
CARD = re.compile(r"^#### (B\d{2,3}) · (.+)\n\n(.+)$", re.M)
FIELDS = re.compile(r"\*\*Tamaño:\*\* (\S+) · \*\*Lanzamiento:\*\* (\S+)")
PROGRESS = re.compile(
    r"^> \*\*Avance:\*\* (\d+ de \d+ tickets cerrados \(de los \d+: \d+ S, \d+ M y \d+ L\))", re.M
)


def _line(text, match):
    return text.count("\n", 0, match.start()) + 1


def problems(text):
    """Lo que no cuadra en el backlog, cada cosa con la línea que hay que cambiar y a qué."""
    found = []
    rows, cards = {}, {}
    for match in ROW.finditer(text):
        ticket = match.group(1)
        if ticket in rows:
            found.append(
                f"{BACKLOG}:{_line(text, match)}: {ticket} ya tiene fila en §2, en la línea "
                f"{rows[ticket]['line']}. Cada ticket tiene una sola: borra la que sobra."
            )
            continue
        rows[ticket] = {
            "line": _line(text, match),
            "title": match.group(2),
            "size": match.group(4),
            "launch": match.group(5),
            "done": match.group(6).startswith("hecho"),
        }
    for match in CARD.finditer(text):
        ticket, line = match.group(1), _line(text, match)
        fields = FIELDS.search(match.group(3))
        if not fields:
            found.append(
                f"{BACKLOG}:{line + 2}: la ficha de {ticket} no dice su tamaño y su lanzamiento. "
                "Su primera línea lleva «**Tamaño:** S · **Lanzamiento:** no», como las demás."
            )
            continue
        cards[ticket] = {
            "line": line,
            "title": match.group(2),
            "size": fields.group(1),
            "launch": fields.group(2),
        }

    for ticket, row in rows.items():
        card = cards.get(ticket)
        if card is None:
            found.append(
                f"{BACKLOG}:{row['line']}: {ticket} tiene fila en §2 y no tiene ficha en §3. "
                f"Escríbela en su tanda, con el título «#### {ticket} · {row['title']}»."
            )
            continue
        for field, name in (("title", "el título"), ("size", "el tamaño")):
            if row[field] != card[field]:
                found.append(
                    f"{BACKLOG}:{row['line']}: {name} de {ticket} es «{row[field]}» en su fila de "
                    f"§2 y «{card[field]}» en su ficha (línea {card['line']}). Deja el mismo en las "
                    "dos."
                )
        if row["launch"] != card["launch"]:
            found.append(
                f"{BACKLOG}:{row['line']}: el lanzamiento de {ticket} es «{row['launch']}» en su "
                f"fila de §2 y «{card['launch']}» en su ficha (línea {card['line']}). Deja el mismo "
                "en las dos."
            )
    for ticket, card in cards.items():
        if ticket not in rows:
            found.append(
                f"{BACKLOG}:{card['line']}: {ticket} tiene ficha en §3 y no tiene fila en §2. "
                "Añádela a la tabla de su tanda, con su tamaño, su lanzamiento y su estado."
            )

    numbers = sorted(int(ticket[1:]) for ticket in rows)
    for number in sorted(set(range(1, max(numbers, default=0) + 1)) - set(numbers)):
        found.append(
            f"{BACKLOG}: falta B{number:02d}. Los números van seguidos, del B{1:02d} al "
            f"B{max(numbers):02d}: si un ticket se descartó, su fila y su ficha se quedan y lo dicen."
        )

    sizes = Counter(row["size"] for row in rows.values())
    done = sum(row["done"] for row in rows.values())
    total = len(rows)
    expected = (
        f"{done} de {total} tickets cerrados (de los {total}: {sizes['S']} S, {sizes['M']} M y "
        f"{sizes['L']} L)"
    )
    progress = PROGRESS.search(text)
    if progress is None:
        found.append(
            f"{BACKLOG}: no encuentro la línea de avance. Va al principio, como "
            f"«> **Avance:** {expected}.»."
        )
    elif progress.group(1) != expected:
        found.append(
            f"{BACKLOG}:{_line(text, progress)}: la línea de avance dice «{progress.group(1)}», y "
            f"el plan de §2 da «{expected}». Cámbiala a eso."
        )
    return found


def _report(found):
    return "El backlog no cuadra:\n" + "\n".join(found)


def test_the_backlog_adds_up():
    """La fila de §2, la ficha y la línea de avance dicen lo mismo de cada ticket: si no, quien
    elige el siguiente trabajo lee un estado que no es."""
    found = problems(read(BACKLOG))
    assert not found, _report(found)


def test_a_row_and_its_card_with_different_sizes_do_not_add_up():
    """El tamaño de la fila y el de la ficha se cambian a mano por separado: si uno queda atrás, la
    comprobación dice cuál."""
    text = read(BACKLOG)
    last = list(ROW.finditer(text))[-1]
    ticket, size = last.group(1), last.group(4)
    other = "S" if size != "S" else "M"
    row = last.group(0)
    changed = text.replace(row, row.replace(f" | {size} | ", f" | {other} | ", 1))
    found = problems(changed)
    assert any(
        f"el tamaño de {ticket} es «{other}» en su fila de §2 y «{size}» en su ficha" in problem
        for problem in found
    ), _report(found)


def test_a_missing_number_does_not_add_up():
    """El último ticket, renumerado dos más allá: el de en medio falta."""
    text = read(BACKLOG)
    last = list(ROW.finditer(text))[-1]
    ticket, row = last.group(1), last.group(0)
    number = int(ticket[1:])
    gap, moved = f"B{number + 1:02d}", f"B{number + 2:02d}"
    changed = text.replace(row, row.replace(f"| {ticket} |", f"| {moved} |", 1))
    changed = changed.replace(f"#### {ticket} ·", f"#### {moved} ·")
    found = problems(changed)
    assert any(f"falta {gap}." in problem for problem in found), _report(found)


def test_a_progress_line_that_does_not_add_up_is_corrected():
    """La línea de avance se escribe a mano al cerrar cada ticket: si no la suma la fila de §2, el
    informe al dueño diría un avance que no es."""
    text = read(BACKLOG)
    progress = PROGRESS.search(text)
    done = int(progress.group(1).split(" de ")[0])
    changed = text.replace(f"**Avance:** {done} de", f"**Avance:** {done + 1} de", 1)
    found = problems(changed)
    assert any(
        f"la línea de avance dice «{done + 1} de" in problem
        and f"y el plan de §2 da «{done} de" in problem
        for problem in found
    ), _report(found)
