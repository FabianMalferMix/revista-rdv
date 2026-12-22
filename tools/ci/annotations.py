"""Las anotaciones de GitHub Actions: una línea `::error …::…` en la salida de un paso, que GitHub
enseña junto al archivo y la línea que nombra, y en la portada del run.

La sintaxis es la de la documentación de GitHub («Workflow commands»): en el mensaje se escapan
`%`, el retorno y el salto de línea; en las propiedades (`file`, `line`, `col` y `title`), también
`:` y `,`. La usan los guiones de tools/ci. backend/conftest.py, que corre donde tools/ no está, y
tools/ux/common.js, en JavaScript, llevan su copia: backend/tests/infra/test_annotations.py las
compara con esta.
"""

import os


def in_ci():
    """Si corre en GitHub Actions, que define GITHUB_ACTIONS=true."""
    return os.environ.get("GITHUB_ACTIONS") == "true"


def _message(text):
    return str(text).replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def _property(text):
    return _message(text).replace(":", "%3A").replace(",", "%2C")


def annotation(message, level="error", **properties):
    """La línea de una anotación. `properties` son `file`, `line`, `col` y `title`; las vacías no
    se escriben."""
    fields = ",".join(
        f"{name}={_property(value)}"
        for name, value in properties.items()
        if value is not None and value != ""
    )
    return f"::{level}{' ' + fields if fields else ''}::{_message(message)}"
