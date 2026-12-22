"""Las anotaciones de GitHub Actions: la línea `::error …::…` que GitHub enseña junto al archivo y
la línea que nombra, y en la portada del run.

Las escribe tools/ci/annotations.py, y dos copias: backend/tests/github_annotations.py, el plugin
de pytest, que corre donde tools/ no está, y tools/ux/common.js, en JavaScript. Aquí las tres se
comparan con lo que GitHub lee, y el plugin y el formateador de ESLint, con lo que escriben al
fallar algo. Lo de JavaScript necesita node, que la imagen de desarrollo no trae y el CI sí.
"""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from django.conf import settings

from tests import github_annotations
from tests.repo_root import ROOT, load, locate

# La sintaxis de la documentación de GitHub («Workflow commands»): en el mensaje se escapan `%`,
# el retorno y el salto de línea; en las propiedades, también `:` y `,`. Las vacías no se escriben.
CASES = [
    (
        (
            "50 %: dos\r\ntres, cuatro",
            "error",
            {"file": "a, b:c.py", "line": 3, "col": 7, "title": "x: y, z"},
        ),
        "::error file=a%2C b%3Ac.py,line=3,col=7,title=x%3A y%2C z::50 %25: dos%0D%0Atres, cuatro",
    ),
    (("sin propiedades", "warning", {}), "::warning::sin propiedades"),
    (
        ("las vacías no se escriben", "error", {"file": "", "line": None, "title": "t"}),
        "::error title=t::las vacías no se escriben",
    ),
]


def node():
    path = shutil.which("node")
    if path is None:
        pytest.skip("node no está en esta máquina: la imagen de desarrollo no lo trae, y el CI sí")
    return path


def javascript(source, *args):
    """Lo que escribe en su salida un guion de node, con esos argumentos."""
    result = subprocess.run(
        [node(), "-e", source, *map(str, args)], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stderr
    return result.stdout


@pytest.mark.parametrize("copy", ["tools/ci/annotations.py", "backend/tests/github_annotations.py"])
def test_each_python_copy_writes_what_github_reads(copy):
    """Un `%`, un salto de línea, o una `:` o una `,` en el archivo o el título, sin escapar,
    cortan la anotación o la ponen en otro sitio: GitHub enseñaría otra cosa, o nada."""
    if copy.startswith("tools/"):
        annotation = load(copy).annotation
    else:
        annotation = github_annotations.annotation
    for (message, level, properties), expected in CASES:
        assert annotation(message, level, **properties) == expected, (
            f"{copy} escribe la anotación de otra manera que la que GitHub lee. Las tres copias "
            "(tools/ci/annotations.py, backend/tests/github_annotations.py y tools/ux/common.js) "
            "cambian juntas, con la documentación de GitHub delante."
        )


def test_the_javascript_copy_writes_what_github_reads():
    """La prueba de humo, la de contraste y ESLint escriben con esta copia: si escapara de otra
    manera, sus anotaciones se cortarían donde las de Python no."""
    common = locate("tools/ux/common.js")
    written = javascript(
        "const { annotation } = require(process.argv[1]);"
        "const cases = JSON.parse(process.argv[2]);"
        "process.stdout.write(JSON.stringify(cases.map(([m, l, p]) => annotation(m, l, p))));",
        common,
        json.dumps([arguments for arguments, _ in CASES]),
    )
    assert json.loads(written) == [expected for _, expected in CASES], (
        "tools/ux/common.js escribe la anotación de otra manera que tools/ci/annotations.py. "
        "Las tres copias cambian juntas, con la documentación de GitHub delante."
    )


SAMPLE = """\
import pytest


def test_passes():
    assert True


def test_fails_on_its_line():
    value = 1
    assert value == 2, "el valor, 50 %: dos, no tres"


@pytest.fixture
def broken():
    raise RuntimeError("la preparación se rompió")


def test_breaks_while_preparing(broken):
    pass


def test_lists_what_is_missing():
    missing = [f"f{number:02d}.py" for number in range(1, 16)]
    assert not missing, "faltan:\\n" + "\\n".join(missing)
"""


def line_of(text):
    return next(n for n, line in enumerate(SAMPLE.splitlines(), 1) if text in line)


def session(tmp_path, *options, ci):
    """Una sesión de pytest con el plugin sobre SAMPLE, en un árbol con backend/ como el del
    repositorio, y sin Django. Devuelve lo que escribió."""
    tests = tmp_path / "backend" / "tests"
    tests.mkdir(parents=True, exist_ok=True)
    (tests / "test_muestra.py").write_text(SAMPLE, encoding="utf-8")
    env = {
        name: value
        for name, value in os.environ.items()
        if not name.startswith(("PYTEST_", "DJANGO_", "COV_CORE_")) and name != "GITHUB_ACTIONS"
    }
    env.update(PYTHONPATH=str(settings.BASE_DIR), PYTHONDONTWRITEBYTECODE="1")
    if ci:
        env["GITHUB_ACTIONS"] = "true"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-p",
            "tests.github_annotations",
            "-p",
            "no:django",
            "-p",
            "no:randomly",
            "-p",
            "no:cacheprovider",
            "--rootdir",
            str(tmp_path / "backend"),
            *options,
            str(tests / "test_muestra.py"),
        ],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 1, result.stdout + result.stderr
    return result.stdout


def test_in_the_ci_each_failed_test_is_an_annotation_on_its_line(tmp_path):
    """GitHub la enseña junto a la línea donde falló, con la prueba de título y la orden que la
    repite. Con pytest-xdist, como en el CI, también: el plugin corre donde se reúnen los
    resultados."""
    out = session(tmp_path, "-n", "2", ci=True)
    annotations = {line for line in out.splitlines() if line.startswith("::")}
    file = "backend/tests/test_muestra.py"
    listed = next(line for line in annotations if "title=test_lists_what_is_missing" in line)
    annotations.remove(listed)
    assert annotations == {
        f"::error file={file},line={line_of('assert value == 2')},title=test_fails_on_its_line::"
        "AssertionError: el valor, 50 %25: dos, no tres%0Aassert 1 == 2%0APara repetirla: pytest "
        "tests/test_muestra.py::test_fails_on_its_line, desde backend/.",
        f"::error file={file},line={line_of('raise RuntimeError')},"
        "title=test_breaks_while_preparing (al prepararla)::RuntimeError: la preparación se "
        "rompió%0APara repetirla: pytest tests/test_muestra.py::test_breaks_while_preparing, "
        "desde backend/.",
    }
    # Una lista de lo que falta va en las líneas de abajo del error: la anotación lleva las doce
    # primeras, y dice cuántas quedan en el registro.
    message = listed.split("::", 2)[2].split("%0A")
    assert listed.startswith(f"::error file={file},line={line_of('assert not missing')},")
    assert message[:12] == ["AssertionError: faltan:", *(f"  f{n:02d}.py" for n in range(1, 12))]
    assert re.fullmatch(r"… y \d+ líneas más, en el registro del job\.", message[12])
    assert message[13:] == [
        "Para repetirla: pytest tests/test_muestra.py::test_lists_what_is_missing, desde backend/."
    ]


def test_outside_the_ci_the_output_does_not_change(tmp_path):
    """En local, las anotaciones solo serían ruido entre los fallos que pytest ya enseña."""
    out = session(tmp_path, ci=False)
    assert "::error" not in out
    # Control: las dos pruebas fallaron igual, y pytest lo dice con su formato de siempre.
    assert "2 failed, 1 passed, 1 error" in out


ESLINT_RESULTS = [
    {
        "filePath": "{root}/backend/static/js/tirada.js",
        "messages": [
            {
                "severity": 2,
                "ruleId": "no-unused-vars",
                "message": "'x' is assigned a value but never used.",
                "line": 3,
                "column": 7,
            },
            {
                "severity": 2,
                "ruleId": None,
                "message": "Parsing error: Unexpected token )",
                "line": 9,
                "column": 1,
            },
            {
                "severity": 1,
                "ruleId": "no-console",
                "message": "Unexpected console statement.",
                "line": 12,
                "column": 3,
            },
        ],
    },
    {"filePath": "{root}/tools/ux/ver.js", "messages": []},
]
REPEAT = (
    "%0AEn local lo repite python3 tools/ci/checks.py --only eslint; tools/ux/README.md explica "
    "las dos configuraciones."
)


def eslint_output(tmp_path, results):
    """Lo que escribe tools/ux/eslint-github.js con esos resultados de ESLint, desde `tmp_path`."""
    results = json.loads(json.dumps(results).replace("{root}", tmp_path.as_posix()))
    return javascript(
        "const format = require(process.argv[1]);"
        "process.stdout.write(format(JSON.parse(process.argv[2]), { cwd: process.argv[3] }));",
        locate("tools/ux/eslint-github.js"),
        json.dumps(results),
        tmp_path,
    )


def test_eslint_writes_each_problem_on_its_line_and_as_an_annotation(tmp_path):
    """En el CI, ESLint escribe con este formateador: cada problema en una línea que se lee en el
    registro, y una anotación que GitHub enseña junto al código."""
    file = "backend/static/js/tirada.js"
    assert eslint_output(tmp_path, ESLINT_RESULTS).splitlines() == [
        f"{file}:3:7  error  'x' is assigned a value but never used.  no-unused-vars",
        f"::error file={file},line=3,col=7,title=ESLint no-unused-vars::'x' is assigned a value "
        f"but never used. (regla no-unused-vars){REPEAT}",
        f"{file}:9:1  error  Parsing error: Unexpected token )",
        f"::error file={file},line=9,col=1,title=ESLint::Parsing error: Unexpected token ){REPEAT}",
        f"{file}:12:3  warning  Unexpected console statement.  no-console",
        f"::warning file={file},line=12,col=3,title=ESLint no-console::Unexpected console "
        f"statement. (regla no-console){REPEAT}",
        "",
        "2 errores y 1 aviso de ESLint.",
    ]
    # Control: sin problemas, no escribe nada.
    assert eslint_output(tmp_path, [ESLINT_RESULTS[1]]) == ""


def test_a_bash_script_writes_its_annotation_with_the_python_source():
    """Los guiones de bash del CI no llevan su copia del escape: piden la línea a
    tools/ci/annotations.py. Si su orden escribiera otra cosa que la función, se cortaría ahí."""
    for (message, level, properties), expected in CASES:
        options = [f"--{name}={value}" for name, value in properties.items() if value is not None]
        written = subprocess.run(
            [
                sys.executable,
                locate("tools/ci/annotations.py"),
                f"--level={level}",
                *options,
                message,
            ],
            capture_output=True,
            text=True,
            timeout=30,
            check=True,
        ).stdout
        assert written == expected + "\n"


# El escape del `%` de una anotación, en Python, en JavaScript, con sed o en bash.
OWN_ESCAPE = re.compile(
    r"""replace(?:All)?\(\s*(?:["']%["']|/%/g)\s*,\s*["']%25["']|s/%/%25/|//%/%25\}"""
)
COPIES = {"tools/ci/annotations.py", "backend/tests/github_annotations.py", "tools/ux/common.js"}


def test_only_the_source_and_its_two_copies_escape_an_annotation():
    """Un guion que escapa por su cuenta escribe otra cosa el día que la sintaxis cambie en una
    fuente y no en él. Los del CI piden la línea a tools/ci/annotations.py, o a la copia que les
    llega."""
    locate("tools/ci/annotations.py")
    scripts = [
        path
        for pattern in ("tools/ci/*.py", "tools/ci/*.sh", "tools/ux/*.js", "tools/ux/*.mjs")
        for path in ROOT.glob(pattern)
    ]
    scripts += [*(ROOT / "backend").rglob("*.py"), *(ROOT / ".github").rglob("*.yml")]
    # Este archivo lleva los patrones de muestra.
    escaping = {
        path.relative_to(ROOT).as_posix()
        for path in scripts
        if path.resolve() != Path(__file__).resolve()
        and OWN_ESCAPE.search(path.read_text(encoding="utf-8"))
    }
    assert escaping == COPIES, (
        f"Escapan una anotación por su cuenta: {sorted(escaping - COPIES) or 'ninguno'}. "
        f"Copias que ya no escapan: {sorted(COPIES - escaping) or 'ninguna'}. La sintaxis de "
        "GitHub tiene una fuente, tools/ci/annotations.py: un guion de Python la importa, uno de "
        "bash llama a su orden y uno de tools/ux usa la de common.js. Si una copia se fue, sácala "
        "de COPIES."
    )


HEADERS = (
    "HTTP/1.1 200 OK\r\n"
    "X-Content-Type-Options: nosniff\r\n"
    "Content-Security-Policy: default-src 'none'; sandbox\r\n"
    "Referrer-Policy: no-referrer\r\n"
    "X-Frame-Options: DENY\r\n"
)


def defensive_headers(headers, *, ci):
    """Lo que dice tools/ci/defensive_headers.sh de esas cabeceras, dentro del CI o fuera."""
    env = {key: value for key, value in os.environ.items() if key != "GITHUB_ACTIONS"}
    if ci:
        env["GITHUB_ACTIONS"] = "true"
    return subprocess.run(
        ["bash", locate("tools/ci/defensive_headers.sh"), "/media/evil.html"],
        input=headers,
        capture_output=True,
        text=True,
        timeout=30,
        env=env,
    )


def test_the_defensive_headers_check_leaves_an_annotation_in_the_ci():
    """Un archivo de /media/ sin nosniff se abriría como una página del sitio: en el CI, el paso
    que lo ve deja una anotación que dice cuál falta y de dónde sale. Fuera del CI, la salida no
    cambia."""
    without = HEADERS.replace("X-Content-Type-Options: nosniff\r\n", "")
    in_ci = defensive_headers(without, ci=True)
    assert in_ci.returncode == 1
    notes = [line for line in in_ci.stdout.splitlines() if line.startswith("::")]
    assert len(notes) == 1, in_ci.stdout
    assert notes[0].startswith(
        "::error title=Cabeceras defensivas::/media/evil.html se sirve sin «X-Content-Type-Options"
        ": nosniff».%0A"
    ), notes[0]
    assert "infra/caddy/Caddyfile" in notes[0]

    local = defensive_headers(without, ci=False)
    assert local.returncode == 1
    assert "FALLO: /media/evil.html se sirve sin «X-Content-Type-Options: nosniff»" in local.stdout
    assert "::" not in local.stdout
    # Control: con las cuatro cabeceras, pasa y no anota nada.
    whole = defensive_headers(HEADERS, ci=True)
    assert whole.returncode == 0, whole.stdout
    assert "::" not in whole.stdout
