"""Los archivos de la raíz del repositorio, y los compose partidos en servicios, para las pruebas.

Los compose, la plantilla del entorno de producción y las herramientas del CI viven en la raíz,
fuera de la imagen: en el contenedor de desarrollo, que monta solo backend/, las pruebas que los
leen se saltan, y corren en el CI y con el repositorio entero montado. PyYAML solo llega a la
imagen de rebote, porque la pide bandit, y no se cuenta con ella. Los servicios se separan por la
sangría: cada uno empieza con dos espacios y su nombre, y su bloque son las líneas que lo siguen
con cuatro espacios o más, o en blanco. Las anclas de YAML no se resuelven: una prueba que las
mire busca el `*ancla` en el bloque.
"""

import importlib.util
import re
import sys

import pytest
from django.conf import settings

ROOT = settings.BASE_DIR.parent
_SERVICES = re.compile(r"^services:\n((?:(?:  .*)?\n)+)", re.M)
_SERVICE = re.compile(r"^  ([\w-]+):\n((?:(?:    .*)?\n)*)", re.M)


def locate(name):
    """La ruta de un archivo de la raíz; si no está en este árbol, la prueba se salta."""
    path = ROOT / name
    if not path.exists():
        pytest.skip(f"{name} vive en la raíz del repositorio, fuera del contenedor")
    return path


def read(name):
    """El texto de un archivo de la raíz; si no está en este árbol, la prueba se salta."""
    return locate(name).read_text(encoding="utf-8")


def load(name):
    """Un guion de la raíz, cargado como módulo; si no está en este árbol, la prueba se salta.
    Importa a sus vecinos de carpeta como cuando corre, porque Python pone esa carpeta en la ruta."""
    path = locate(name)
    spec = importlib.util.spec_from_file_location(f"repo_{path.stem}", path)
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(path.parent))
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.remove(str(path.parent))
    return module


def services(name):
    """Los servicios de un compose: {nombre: su bloque, con la sangría tal cual}."""
    return dict(_SERVICE.findall(_SERVICES.search(read(name)).group(1)))
