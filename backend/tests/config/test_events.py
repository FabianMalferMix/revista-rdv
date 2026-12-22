"""Los códigos de los avisos y los errores de operación (config/events.py).

Cada aviso o error del proyecto lleva un código estable en `extra={"event": …}`: así una búsqueda
en el registro o en Sentry lo encuentra aunque cambie el texto. Aquí se comprueba que ninguna
llamada se queda sin el suyo, que el registro de desarrollo, el JSON y Sentry lo enseñan, y que
el de /readyz/ dice qué comprobación falla.
"""

import ast
import json
import logging

import pytest
from django.conf import settings
from django.utils.module_loading import import_string

from config import health
from config.events import EVENTS
from config.logformat import JsonFormatter, PlainFormatter

LEVELS = {
    "warning": logging.WARNING,
    "error": logging.ERROR,
    "exception": logging.ERROR,
    "critical": logging.CRITICAL,
}
# Las funciones que arman su código al correr, cada una con la prueba que comprueba los suyos.
DYNAMIC = {("config/health.py", "readiness")}


def _get_logger(node):
    """Si el nodo es una llamada a `logging.getLogger(…)` o a `getLogger(…)`."""
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    return (isinstance(func, ast.Attribute) and func.attr == "getLogger") or (
        isinstance(func, ast.Name) and func.id == "getLogger"
    )


def _level(call):
    """El nivel de la llamada; con `.log(nivel, …)`, None si el nivel no es un nombre fijo."""
    if call.func.attr != "log":
        return LEVELS[call.func.attr]
    first = call.args[0] if call.args else None
    name = first.attr if isinstance(first, ast.Attribute) else getattr(first, "id", None)
    return logging.getLevelNamesMapping().get(name)


def problems(source, path, used=None):
    """Las llamadas de aviso o de error de un módulo sin un código del registro, cada una con su
    línea y qué hacer. En `used` deja los códigos del registro que encontró."""
    tree = ast.parse(source)
    loggers = {"logger"} | {
        target.id
        for node in ast.walk(tree)
        if isinstance(node, ast.Assign) and _get_logger(node.value)
        for target in node.targets
        if isinstance(target, ast.Name)
    }
    found = []

    def visit(node, function):
        for child in ast.iter_child_nodes(node):
            inside = child.name if isinstance(child, ast.FunctionDef) else function
            if isinstance(child, ast.Call):
                check(child, function)
            visit(child, inside)

    def check(call, function):
        func = call.func
        if not isinstance(func, ast.Attribute) or func.attr not in {*LEVELS, "log"}:
            return
        receiver = func.value
        if not (isinstance(receiver, ast.Name) and receiver.id in loggers) and not _get_logger(
            receiver
        ):
            return
        level = _level(call)
        if level is not None and level < logging.WARNING:
            return
        where = f"{path}:{call.lineno}: logger.{func.attr}(…)"
        extra = next((k.value for k in call.keywords if k.arg == "extra"), None)
        values = dict(zip(getattr(extra, "keys", []), getattr(extra, "values", []), strict=True))
        code = next(
            (value for key, value in values.items() if getattr(key, "value", None) == "event"),
            None,
        )
        if code is None:
            found.append(
                f'{where} sin código. Añade extra={{"event": "<área>.<qué pasó>"}} y regístralo '
                "en config/events.py, con su nivel y una línea que diga qué pasó."
            )
        elif not (isinstance(code, ast.Constant) and isinstance(code.value, str)):
            if (path, function) not in DYNAMIC:
                found.append(
                    f"{where} arma su código al correr, y esta prueba solo comprueba los que van "
                    "como texto fijo. Escríbelo fijo; si de verdad tiene que armarse, como los de "
                    "/readyz/, suma la función a DYNAMIC con una prueba que compruebe sus códigos."
                )
        elif code.value not in EVENTS:
            found.append(
                f"{where} lleva «{code.value}», que no está en config/events.py: regístralo, con "
                "su nivel y una línea que diga qué pasó, o usa uno de los que hay."
            )
        elif used is not None:
            used.add(code.value)
        if (
            isinstance(code, ast.Constant)
            and code.value in EVENTS
            and level is not None
            and level not in EVENTS[code.value].levels
        ):
            declared = ", ".join(logging.getLevelName(n) for n in EVENTS[code.value].levels)
            found.append(
                f"{where} registra «{code.value}» como {logging.getLevelName(level)}, y "
                f"config/events.py lo declara como {declared}: corrige el nivel de la llamada o "
                "el del registro."
            )

    visit(tree, None)
    return found


def project_modules():
    """Los módulos de backend/apps y backend/config, sin pruebas ni migraciones."""
    for folder in ("apps", "config"):
        for path in sorted((settings.BASE_DIR / folder).rglob("*.py")):
            name = path.relative_to(settings.BASE_DIR).as_posix()
            if "/migrations/" not in name and "/tests/" not in name:
                yield name, path.read_text(encoding="utf-8")


def test_each_warning_and_error_of_the_project_carries_a_registered_code():
    """Sin código, un aviso solo se encuentra por su texto, y una búsqueda en Sentry o en el
    registro deja de encontrarlo en cuanto cambia una palabra."""
    used = set()
    found = [line for name, src in project_modules() for line in problems(src, name, used)]
    assert not found, "\n".join(found)
    # Control, y que el registro no guarde códigos muertos: la comprobación vio cada uno en uso.
    unused = set(EVENTS) - used - {f"readyz.{name}" for name in health.CHECKS}
    assert not unused, (
        f"config/events.py registra códigos que ninguna llamada usa: {sorted(unused)}. Quítalos, "
        "o ponlos en la llamada que corresponde."
    )


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ('logger.warning("x")', "sin código"),
        ('log = logging.getLogger(__name__)\nlog.error("x")', "sin código"),
        ('logging.getLogger("a").exception("x")', "sin código"),
        ('logger.log(logging.ERROR, "x")', "sin código"),
        ('logger.error("x", extra={"event": "no.existe"})', "no está en config/events.py"),
        (
            'logger.exception("x", extra={"event": "media.image_unreadable"})',
            "como ERROR, y config/events.py lo declara como WARNING",
        ),
        (
            'def otra(name):\n    logger.warning("x", extra={"event": f"readyz.{name}"})',
            "arma su código al correr",
        ),
    ],
    ids=["sin-codigo", "otro-nombre", "getLogger", "log", "sin-registrar", "nivel", "armado"],
)
def test_the_check_rejects_a_call_without_a_registered_code(source, expected):
    """Cada forma de saltarse el código se rechaza, con el archivo, la línea y qué hacer."""
    [problem] = problems(source, "apps/ejemplo.py")
    assert problem.startswith("apps/ejemplo.py:") and expected in problem


def test_the_check_accepts_a_registered_code_and_leaves_the_rest_alone():
    """Control: un código del registro con su nivel pasa, y lo demás (`info`, los mensajes de
    Django, el código armado de /readyz/) no se mira."""
    source = (
        'logger.warning("x", extra={"event": "media.image_unreadable"})\n'
        'logger.info("y")\n'
        'messages.warning(request, "z")\n'
        "def readiness(name):\n"
        '    logger.warning("x", extra={"event": f"readyz.{name}"})\n'
    )
    assert problems(source, "config/health.py") == []


def test_readyz_has_one_code_per_check():
    """El aviso de /readyz/ dice qué comprobación falla: un código por cada una de
    config.health.CHECKS, y ninguno de más."""
    registered = {code for code in EVENTS if code.startswith("readyz.")} - {"readyz.check_crashed"}
    assert registered == {f"readyz.{name}" for name in health.CHECKS}


def test_each_failing_check_of_readyz_logs_its_code(monkeypatch, caplog):
    """Quien busca por el código de una comprobación encuentra sus avisos, y el fallo de la propia
    comprobación lleva el suyo, con su traza."""

    def crashes():
        raise RuntimeError("la comprobación se rompió")

    checks = {name: (lambda name=name: f"{name} no responde") for name in health.CHECKS}
    monkeypatch.setattr(health, "CHECKS", checks)
    with caplog.at_level(logging.WARNING, logger="config.health"):
        assert not any(health.readiness().values())
    assert [r.event for r in caplog.records] == [f"readyz.{name}" for name in checks]
    caplog.clear()
    monkeypatch.setattr(health, "CHECKS", {"database": crashes})
    with caplog.at_level(logging.WARNING, logger="config.health"):
        health.readiness()
    [record] = caplog.records
    assert record.event == "readyz.check_crashed" and record.exc_info


def _record(event=None):
    record = logging.LogRecord(
        "config.health", logging.WARNING, __file__, 1, "readyz: %s", ("la base no responde",), None
    )
    if event:
        record.event = event
    return record


def test_the_development_log_puts_the_code_in_brackets():
    """En la consola de desarrollo, el código se ve delante del mensaje, con el formato que
    configura settings.LOGGING."""
    config = settings.LOGGING["formatters"]["plain"]
    formatter = import_string(config["class"])(config["format"])
    assert isinstance(formatter, PlainFormatter)
    line = formatter.format(_record("readyz.database"))
    assert line.endswith(" WARNING config.health [readyz.database] readyz: la base no responde")
    # Control: sin código, el mensaje va tal cual.
    assert formatter.format(_record()).endswith(
        " WARNING config.health readyz: la base no responde"
    )


def test_the_json_log_carries_the_code_as_a_field():
    """En producción, el colector filtra por el campo `event`, y el mensaje no cambia."""
    data = json.loads(JsonFormatter().format(_record("readyz.database")))
    assert data["event"] == "readyz.database"
    assert data["message"] == "readyz: la base no responde"
    # Control: sin código, no hay campo.
    assert "event" not in json.loads(JsonFormatter().format(_record()))


def test_the_code_reaches_sentry_as_a_tag_and_the_event_stays_clean(sentry_events):
    """Sentry filtra por etiquetas, y no por los extras: el código llega como etiqueta, y el
    evento sigue sin la dirección que citaba el mensaje."""
    address = "ana.prueba@example.com"
    logging.getLogger("apps.site.views").error(
        "La búsqueda falló para %s", address, extra={"event": "site.search_failed"}
    )
    logging.getLogger("apps.site.views").error("Otro fallo", extra={"event": "no.registrado"})
    first, second = sentry_events()
    assert first["tags"]["event"] == "site.search_failed"
    assert address not in json.dumps([first, second])
    # Control: un código que no está en el registro no llega a las etiquetas.
    assert "event" not in second.get("tags", {})
