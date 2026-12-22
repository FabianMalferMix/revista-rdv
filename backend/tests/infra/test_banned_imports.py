"""El sitio no usa ImageMath, el módulo de Pillow que evalúa expresiones sobre los píxeles: ruff
rechaza importarlo, en el código del sitio y en las herramientas de tools/, y acepta el resto de
Pillow."""

import subprocess
import sys

import pytest
from django.conf import settings

from tests.repo_root import locate

IMAGEMATH = {
    "import": "import PIL.ImageMath\n",
    "from": "from PIL import ImageMath\n",
    "from-module": "from PIL.ImageMath import lambda_eval\n",
    "attribute": (
        "import PIL\n\n\ndef brighter(image):\n"
        '    return PIL.ImageMath.lambda_eval(lambda args: args["a"] + 1, a=image)\n'
    ),
}
REST_OF_PILLOW = (
    "from PIL import Image, ImageOps\n\n\ndef upright(path):\n"
    "    return ImageOps.exif_transpose(Image.open(path))\n"
)


def place(name):
    """La carpeta desde la que corre ruff y un archivo de esa parte del repositorio: cada una tiene
    su configuración (tools/ruff.toml extiende la del sitio)."""
    if name == "tools":
        return locate("tools/ruff.toml").parent.parent, "tools/ejemplo.py"
    return settings.BASE_DIR, "apps/ejemplo.py"


def ruff(source, where):
    """Lo que dice ruff de un archivo con ese código."""
    folder, filename = place(where)
    command = [sys.executable, "-m", "ruff", "check", "--no-cache", "--output-format=concise"]
    return subprocess.run(
        [*command, "--stdin-filename", filename, "-"],
        input=source,
        capture_output=True,
        text=True,
        cwd=folder,
        check=False,
    )


@pytest.mark.parametrize("where", ["sitio", "tools"])
@pytest.mark.parametrize("source", IMAGEMATH.values(), ids=IMAGEMATH.keys())
def test_ruff_rejects_imagemath(source, where):
    """ruff rechaza ImageMath de cualquiera de las cuatro maneras de usarlo (`import`, `from`, desde
    el módulo o como atributo), en el sitio y en tools/: pip-audit deja pasar su aviso de Pillow
    porque nada lo usa, y un uso nuevo quedaría expuesto sin que nada lo dijera."""
    result = ruff(source, where)
    assert result.returncode == 1
    assert "TID251 `PIL.ImageMath` is banned" in result.stdout, result.stdout + result.stderr


@pytest.mark.parametrize("where", ["sitio", "tools"])
def test_ruff_accepts_the_rest_of_pillow(where):
    """Control de la anterior: el código que usa el resto de Pillow (`Image`, `ImageOps`) pasa ruff
    en el sitio y en tools/. Sin él, una prohibición que lo rechazara todo pasaría también la
    anterior, y frenaría el trabajo con imágenes del sitio."""
    result = ruff(REST_OF_PILLOW, where)
    assert result.returncode == 0, result.stdout + result.stderr
