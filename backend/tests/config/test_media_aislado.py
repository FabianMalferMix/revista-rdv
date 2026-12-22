"""Los tests no escriben en las carpetas de medios reales, ni en la pública ni en la privada.

Cambiar `PRIVATE_MEDIA_ROOT` no basta para el almacén privado: `Submission.file` declara
`storage=private_storage`, un invocable que Django evalúa una vez al cargar el modelo, y el
`FileSystemStorage` resultante conserva la ruta de entonces. Por eso la fixture
`_isolated_media` reapunta esa instancia: si no, cada corrida de la suite dejaría los
adjuntos de prueba en el `private_media` del contenedor, y se acumularían.
"""

import os

import pytest
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile

from apps.submissions.models import Submission
from conftest import _campos_con_almacen_en

pytestmark = pytest.mark.django_db


def _almacen():
    return Submission._meta.get_field("file").storage


def test_el_almacen_privado_apunta_al_temporal_del_test(tmp_path):
    """Comparar el almacén con `settings.PRIVATE_MEDIA_ROOT` no serviría: si la fixture no
    tocara ninguno de los dos, la igualdad se cumpliría sola. Lo que hay que exigir es que la
    ruta caiga DENTRO del temporal de esta prueba."""
    ruta = os.path.abspath(_almacen().location)
    assert ruta.startswith(os.path.abspath(str(tmp_path))), f"el almacén sigue en {ruta}"


def test_un_adjunto_no_aterriza_en_la_carpeta_privada_real(tmp_path):
    """El adjunto de un envío creado en una prueba se guarda en el temporal de esa prueba, y fuera
    de los medios públicos, que se sirven por HTTP: sin la fixture que reapunta el almacén privado,
    cada corrida de la suite dejaría sus adjuntos en la carpeta privada real del contenedor."""
    envio = Submission.objects.create(
        author_name="Quien Sea",
        author_email="quien@example.com",
        type="otro",
        title="Con adjunto",
        body="cuerpo",
        file=SimpleUploadedFile("secreto.txt", b"contenido-que-no-debe-persistir"),
    )
    ruta = os.path.abspath(envio.file.path)
    assert ruta.startswith(os.path.abspath(str(tmp_path))), (
        f"el adjunto se guardó fuera del temporal del test: {ruta}"
    )
    assert os.path.exists(ruta)
    # Que sea temporal no basta si cae dentro de los medios públicos, que se sirven por HTTP.
    publico = os.path.abspath(settings.MEDIA_ROOT)
    assert not ruta.startswith(publico + os.sep), f"el adjunto cayó entre los públicos: {ruta}"


def test_el_descubrimiento_encuentra_los_campos_privados():
    """La fixture localiza los campos por la ruta de su almacén, no por una lista fija.

    Así, un modelo futuro que use `private_storage` queda aislado sin tocar el conftest.
    Si alguien cambia ese mecanismo por un `Submission.file` a mano, esto lo delata.
    """

    encontrados = list(_campos_con_almacen_en(settings.PRIVATE_MEDIA_ROOT))
    nombres = [(c.model.__name__, c.name) for c in encontrados]
    assert any(c.model is Submission and c.name == "file" for c in encontrados), (
        f"no localizó Submission.file; encontrados: {nombres}"
    )
