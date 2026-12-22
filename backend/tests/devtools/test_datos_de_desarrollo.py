"""Los datos de desarrollo (`datos_de_desarrollo cargar|exportar|marcar`): la copia que viaja en
el repositorio y con la que se puebla cualquier base de desarrollo.

El repositorio es público: solo puede viajar lo que el sitio ya muestra. Ni cuentas, ni
sesiones, ni registros de acceso, ni suscriptores, ni envíos a convocatorias, ni el historial
editorial, ni lo no publicado, salvo las piezas de demostración del flujo editorial. Y cargar la
copia no toca lo que dejan las migraciones: las páginas legales conservan su texto vigente.
"""

import json
import re
from datetime import timedelta
from io import StringIO

import pytest
from django.apps import apps
from django.conf import settings
from django.core import serializers
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.core.management.base import CommandError
from django.core.serializers.json import DjangoJSONEncoder
from django.db import models, transaction
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime

from apps.agenda.models import Event
from apps.content import legal
from apps.content.models import LEGAL_PAGES, Article, EditorialStatus, Page, PublishStatus, Tag
from apps.content.services import body_image_names
from apps.devtools import identity
from apps.devtools.management.commands import datos_de_desarrollo as comando
from apps.devtools.models import DevelopmentMarker
from apps.media.models import MediaAsset
from apps.showcase.models import Publication, SiteProfile
from apps.submissions.models import Call
from tests.factories import (
    admin_form_fields,
    make_event,
    make_image,
    make_publication,
    make_published_article,
    make_published_poem,
)

TEXTO = (comando.CARPETA / "datos.json").read_text("utf-8")
EXPORTED_AT, DATOS = comando.read_copy(comando.CARPETA / "datos.json")
# El correo del colectivo, que es público, y uno inventado de los textos largos.
CORREOS_PUBLICOS = {
    identity.PROFILE["general_email"],
    "lecturas.y.relecturas.obstinadas.del.taller.de.los.jueves@correo-electronico-del-colectivo.cl",
}


def etiqueta(fila):
    return apps.get_model(fila["model"])._meta.label


def test_en_el_repositorio_solo_viaja_el_contenido_publico():
    """La copia del repositorio, que es público, solo trae los modelos que viajan: ni cuentas,
    sesiones, historial del panel o intentos de acceso, ni suscriptores, envíos a convocatorias,
    bitácora editorial o la marca de la base, que quedarían publicados con sus datos."""
    modelos = {fila["model"] for fila in DATOS}
    assert modelos <= {m.lower() for m in comando.MODELOS}
    privadas = {"auth", "sessions", "admin", "axes", "community", "devtools"}
    assert not [m for m in modelos if m.split(".")[0] in privadas]
    assert "submissions.submission" not in modelos
    assert "content.editorialtransition" not in modelos


def test_cada_modelo_y_cada_campo_tienen_su_regla():
    """Un modelo o un campo nuevo no viaja hasta que alguien decide si es público."""
    assert comando.unclassified() == []


def test_nothing_that_travels_points_to_what_travels_by_slug(monkeypatch):
    """Lo que viaja sin clave primaria no se puede nombrar por ella: una referencia así se
    cargaría rota, y `unclassified` la señala."""
    monkeypatch.setattr(comando, "BY_SLUG", {"media.MediaAsset"})
    assert "people.Contributor.photo: apunta a algo que viaja sin clave" in comando.unclassified()


def test_solo_viaja_lo_publicado_y_las_piezas_de_demostracion():
    """En la copia solo hay lo publicado, más las piezas de demostración del flujo editorial, y de
    los aliados, solo los activos. Un borrador o un texto en revisión que viajara quedaría publicado
    en el repositorio antes de que su autora decidiera publicarlo."""
    for fila in DATOS:
        campos = fila["fields"]
        if "status" in campos:
            demo = comando.DEMO_UNPUBLISHED.get(etiqueta(fila), set())
            assert campos["status"] == "published" or campos["slug"] in demo, fila
        if "published" in campos:
            assert campos["published"], fila
        if fila["model"] == "showcase.partner":
            assert campos["active"], fila


def test_sin_campos_privados():
    """Ninguna fila de la copia trae un campo que la exportación declara privado, como la cuenta del
    panel que subió una imagen o la que es dueña de un texto. Si viajaran, la copia pública ataría
    cada pieza a una cuenta del equipo."""
    # Control: viajan filas de modelos que tienen campos privados, así que hay algo que mirar.
    assert any(comando.PRIVATE_FIELDS.get(etiqueta(fila)) for fila in DATOS)
    for fila in DATOS:
        privados = comando.PRIVATE_FIELDS.get(etiqueta(fila), set())
        assert not privados & set(fila["fields"]), fila["model"]


def test_the_copy_is_dated_and_carries_neither_the_identity_nor_its_social_links():
    """La identidad del colectivo tiene una sola fuente, apps/devtools/identity.py: `cargar` la
    pone, y la copia no la repite."""
    assert EXPORTED_AT is not None and EXPORTED_AT <= timezone.now()
    (profile,) = [row for row in DATOS if row["model"] == "showcase.siteprofile"]
    assert "featured_poem" in profile["fields"], "control: el perfil viaja"
    assert not set(identity.PROFILE) & set(profile["fields"])
    assert "showcase.sitesociallink" not in {row["model"] for row in DATOS}


def test_nothing_the_database_computes_travels():
    """El vector de búsqueda es una columna que la base calcula al guardar cada texto: en la copia
    sería peso muerto."""
    generated = {
        (model._meta.label_lower, field.name)
        for model in apps.get_models()
        for field in model._meta.local_fields
        if field.generated
    }
    assert ("content.article", "search_vector") in generated, "control: los textos tienen vector"
    texts = [row for row in DATOS if row["model"] in ("content.article", "content.poem")]
    assert texts and all("body" in row["fields"] for row in texts)
    assert not [
        (row["model"], name)
        for row in DATOS
        for name in row["fields"]
        if (row["model"], name) in generated
    ]


def test_the_copy_leaves_the_legal_pages_to_migrate_and_names_the_others_by_slug():
    """La copia no trae las páginas legales, y las demás viajan sin clave primaria, por su slug: así
    cargarla no pisa la política de privacidad ni las otras páginas legales que `migrate` dejó con
    su texto vigente, aunque las bases numeren distinto sus páginas."""
    pages = [row for row in DATOS if row["model"] == "content.page"]
    assert pages, "control: las demás páginas viajan"
    assert not {row["fields"]["slug"] for row in pages} & set(LEGAL_PAGES)
    assert not [row for row in pages if "pk" in row]


def test_cada_imagen_que_viaja_la_usa_algo_que_viaja():
    """Por una referencia, o porque la muestra el cuerpo de un texto o de una página que viaja."""
    usadas = {
        fila["fields"][campo.name]
        for fila in DATOS
        for campo in apps.get_model(fila["model"])._meta.get_fields()
        if getattr(campo, "related_model", None) is MediaAsset and campo.name in fila["fields"]
    }
    archivos = {
        fila["fields"]["file"]: fila["pk"] for fila in DATOS if fila["model"] == "media.mediaasset"
    }
    en_cuerpos = {
        archivos[nombre]
        for fila in DATOS
        if fila["model"] in ("content.article", "content.page")
        for nombre in body_image_names(
            apps.get_model(fila["model"])(slug=fila["fields"]["slug"], body=fila["fields"]["body"])
        )
        if nombre in archivos
    }
    imagenes = set(archivos.values())
    assert imagenes and imagenes <= usadas | en_cuerpos


def test_sin_contrasenas_ni_cuentas_ni_correos_privados():
    """La copia no trae contraseñas ni más correos que el público del colectivo y uno inventado, y
    ninguna de sus filas apunta a una cuenta del panel. Si no, el repositorio público expondría los
    hashes de las contraseñas, las cuentas del equipo o los correos de otras personas."""
    assert "pbkdf2" not in TEXTO and '"password"' not in TEXTO
    assert set(re.findall(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", TEXTO)) <= CORREOS_PUBLICOS
    # Las referencias a cuentas, leídas de los modelos: `author` de una mención en prensa es el
    # nombre del periodista, no una cuenta.
    usuario = apps.get_model(settings.AUTH_USER_MODEL)
    checked = 0
    for fila in DATOS:
        for campo in apps.get_model(fila["model"])._meta.get_fields():
            if isinstance(campo, models.ForeignKey) and campo.related_model is usuario:
                checked += 1
                assert fila["fields"].get(campo.name) is None, (fila["model"], campo.name)
    assert checked, "control: viajan filas de modelos que apuntan a una cuenta"


def test_cada_archivo_que_nombra_viaja_con_el():
    """Cada archivo que nombra una fila de la copia (una imagen, un audio, un PDF) está en la
    carpeta de la copia. Si faltara, la base que se puebla con ella tendría imágenes rotas y enlaces
    a archivos que no existen. Los campos de archivo se leen de los modelos que viajan, así que uno
    nuevo también se revisa, y alguna fila tiene que nombrar un archivo: si no, la prueba pasaría
    sin mirar nada."""
    # ImageField hereda de FileField: las imágenes también cuentan.
    file_fields = {
        model._meta.label_lower: [
            field.name for field in model._meta.get_fields() if isinstance(field, models.FileField)
        ]
        for model in map(apps.get_model, comando.MODELOS)
    }
    # Las filas de un modelo que no viaja no se cargan: sus archivos no hacen falta.
    named = [
        (row["model"], field_name, row["fields"][field_name])
        for row in DATOS
        for field_name in file_fields.get(row["model"], ())
        if row["fields"].get(field_name)
    ]
    assert named, (
        "Ninguna fila de la copia nombra un archivo en un campo de archivo de los modelos que "
        "viajan (MODELOS), así que esta prueba no revisaría nada. Si la copia se exportó desde una "
        "base sin archivos, vuelve a exportarla desde una con imágenes (python manage.py "
        "datos_de_desarrollo exportar); si sus filas sí nombran archivos, es esta prueba la que ya "
        "no encuentra sus campos."
    )
    media = comando.CARPETA / "media"
    missing = [
        (label, field_name, name)
        for label, field_name, name in named
        if not (media / name).is_file()
    ]
    assert missing == [], (
        "Estas filas de la copia (modelo, campo, archivo) nombran un archivo que no está en "
        f"{media}: {missing}. La base que se puebla con ella tendría imágenes rotas y enlaces a "
        "archivos que no existen. Vuelve a exportarla (python manage.py datos_de_desarrollo "
        "exportar), que copia el archivo de cada campo de archivo de lo que viaja, y confirma "
        "datos.json junto con su carpeta media/."
    )


@pytest.mark.django_db
def test_the_repository_copy_fills_a_fresh_base_and_keeps_what_migrate_left(
    settings, legal_pages, monkeypatch
):
    """Una base recién migrada queda con cada fila de la copia, con sus valores y con todas sus
    fechas corridas los mismos días, la identidad del colectivo y las páginas legales con su
    texto vigente. Si un cambio de modelo rompe la copia (un campo nuevo obligatorio, uno que se
    va), esto falla y hay que volver a exportarla."""
    settings.DEBUG = True
    # Lo que se mira son las filas: las copias de setenta imágenes no cambian nada aquí y tardan.
    monkeypatch.setattr(
        "apps.media.management.commands.generate_image_derivatives.process_image", lambda pk: True
    )
    legal_texts = {page.slug: page.body for page in Page.objects.filter(slug__in=LEGAL_PAGES)}
    assert legal_texts == {slug: page.body for slug, page in legal.pages().items()}, (
        "control: migrate dejó las tres páginas legales con su texto"
    )

    call_command("datos_de_desarrollo", "cargar", verbosity=0)

    missing, different, shifts = [], [], set()
    for row in DATOS:
        model = apps.get_model(row["model"])
        if "pk" in row:
            loaded = model.objects.filter(pk=row["pk"]).first()
        else:
            loaded = model.objects.filter(slug=row["fields"]["slug"]).first()
        if loaded is None:
            missing.append((row["model"], row.get("pk"), row["fields"].get("slug")))
            continue
        (now_row,) = json.loads(serializers.serialize("json", [loaded], fields=list(row["fields"])))
        for name, value in row["fields"].items():
            field, got = model._meta.get_field(name), now_row["fields"][name]
            if value is not None and isinstance(field, models.DateTimeField):
                local = [
                    timezone.localtime(parse_datetime(v)).replace(tzinfo=None) for v in (got, value)
                ]
                shifts.add(local[0] - local[1])
            elif value is not None and isinstance(field, models.DateField):
                shifts.add(parse_date(got) - parse_date(value))
            elif (sorted(got) if isinstance(got, list) else got) != (
                sorted(value) if isinstance(value, list) else value
            ):
                different.append((row["model"], row.get("pk"), name))
    assert missing == [] and different == []
    (shift,) = shifts
    assert shift == timedelta(days=shift.days) and shift.days >= 0, "las fechas se corren por días"
    assert legal_texts == {p.slug: p.body for p in Page.objects.filter(slug__in=LEGAL_PAGES)}
    assert identity.differences(SiteProfile.load()) == []
    assert DevelopmentMarker.is_marked()


@pytest.fixture
def carpeta(settings, tmp_path, monkeypatch):
    # Los comandos de desarrollo solo corren con DEBUG.
    settings.DEBUG = True
    settings.MEDIA_ROOT = tmp_path / "media"
    monkeypatch.setattr(comando, "CARPETA", tmp_path / "datos")
    return tmp_path / "datos"


@pytest.fixture
def development_base(carpeta):
    """Una base marcada como de desarrollo y con la identidad del colectivo: la que `exportar`
    acepta."""
    DevelopmentMarker.mark()
    identity.apply(SiteProfile.load())
    return carpeta


@pytest.fixture
def exported(carpeta):
    """Exporta lo que crea `build` y deshace después todo lo que hizo en la base, que queda lista
    para cargar la copia. Con `exported_at`, la copia dice que se exportó entonces."""

    def export(build, exported_at=None):
        with transaction.atomic():
            DevelopmentMarker.mark()
            identity.apply(SiteProfile.load())
            build()
            call_command("datos_de_desarrollo", "exportar", verbosity=0)
            transaction.set_rollback(True)
        path = carpeta / "datos.json"
        if exported_at is not None:
            copy = json.loads(path.read_text("utf-8"))
            copy["exported_at"] = DjangoJSONEncoder().default(exported_at)
            path.write_text(json.dumps(copy, ensure_ascii=False), encoding="utf-8")
        return comando.read_copy(path)[1]

    return export


@pytest.mark.django_db
def test_de_ida_y_vuelta_sin_la_cuenta(development_base, django_user_model):
    """Una imagen subida por una cuenta del panel hace el viaje de ida y vuelta sin ella: la copia
    no nombra la cuenta, y al cargarla la imagen vuelve con su archivo y sin quién la subió. Si no,
    la copia pública ataría cada imagen a una cuenta del equipo."""
    carpeta = development_base
    tapa = make_image("tapa-ida-y-vuelta")
    tapa.uploaded_by = django_user_model.objects.create_user("alguien", "alguien@ejemplo.cl")
    tapa.save()
    make_publication(slug="ida-y-vuelta", title="Ida y vuelta", cover=tapa)
    call_command("datos_de_desarrollo", "exportar", verbosity=0)
    exportado = (carpeta / "datos.json").read_text("utf-8")
    assert "alguien" not in exportado
    assert (carpeta / "media" / tapa.file.name).is_file()
    nombre = tapa.file.name
    Publication.objects.all().delete()
    MediaAsset.objects.all().delete()
    call_command("datos_de_desarrollo", "cargar", verbosity=0)
    cargada = Publication.objects.get(slug="ida-y-vuelta")
    assert cargada.cover.file.name == nombre and cargada.cover.uploaded_by is None
    assert cargada.cover.file.storage.exists(nombre)


@pytest.mark.django_db
def test_an_image_only_a_body_shows_travels_with_it_and_loading_notes_it(development_base):
    """El cuerpo nombra la imagen solo por su dirección: viaja con el texto, y al cargar la copia
    queda anotada como suya, así Recursos no deja borrarla."""
    carpeta = development_base
    foto = make_image("foto-del-cuerpo", alt="Foto que muestra un cuerpo")
    make_image("suelta", alt="Imagen que nada usa")
    make_published_article(
        slug="con-foto", body=f'<p>Texto.</p><p><img src="{foto.file.url}" alt="Foto"></p>'
    )
    call_command("datos_de_desarrollo", "exportar", verbosity=0)
    exportado = (carpeta / "datos.json").read_text("utf-8")
    assert "Foto que muestra un cuerpo" in exportado
    assert (carpeta / "media" / foto.file.name).is_file()
    assert "Imagen que nada usa" not in exportado
    nombre = foto.file.name
    Article.objects.all().delete()
    MediaAsset.objects.all().delete()

    call_command("datos_de_desarrollo", "cargar", verbosity=0)

    cargado = Article.objects.get(slug="con-foto")
    assert [fila.image.file.name for fila in cargado.body_images.all()] == [nombre]


@pytest.mark.django_db
def test_lo_no_publicado_y_lo_que_nadie_usa_no_viajan(development_base):
    """La exportación deja fuera los borradores, lo no publicado y las imágenes que nada usa, con
    sus archivos; la tapa de lo publicado viaja. Si no, un borrador o una imagen que nunca se
    publicó acabarían en el repositorio público."""
    carpeta = development_base
    Article.objects.create(
        slug="a-la-vista",
        title="Publicado",
        status=EditorialStatus.PUBLISHED,
        published_at=timezone.now(),
    )
    Article.objects.create(slug="borrador-secreto", title="Borrador", status=EditorialStatus.DRAFT)
    make_publication(slug="sin-publicar", published=False)
    make_image("suelta", alt="Imagen que nada usa")
    make_publication(slug="con-tapa", cover=make_image("tapa-usada", alt="Tapa que se usa"))
    call_command("datos_de_desarrollo", "exportar", verbosity=0)
    exportado = (carpeta / "datos.json").read_text("utf-8")
    assert '"a-la-vista"' in exportado
    assert "borrador-secreto" not in exportado and "sin-publicar" not in exportado
    # Control: la tapa de lo publicado viaja, con su archivo.
    assert "Tapa que se usa" in exportado and list((carpeta / "media").rglob("tapa-usada*"))
    assert "Imagen que nada usa" not in exportado
    assert not list((carpeta / "media").rglob("suelta*"))


@pytest.mark.django_db
def test_the_file_of_a_field_that_does_not_travel_stays_out_of_the_copy(
    development_base, monkeypatch
):
    """El archivo de un campo de PRIVATE_FIELDS no va a la copia aunque esté en el almacén
    público: su fila no lo nombra, y su archivo tampoco viaja. Si viajara, un PDF que se decidió no
    publicar acabaría en el repositorio público sin que ninguna fila lo dijera. Control: con el
    campo en PUBLIC_FIELDS, el mismo PDF viaja."""
    carpeta = development_base
    publication = make_publication(
        slug="con-pdf", pdf=SimpleUploadedFile("obra-con-pdf.pdf", b"%PDF-1.4 fake")
    )
    name = publication.pdf.name
    call_command("datos_de_desarrollo", "exportar", verbosity=0)
    assert (carpeta / "media" / name).is_file()

    label = "showcase.Publication"
    monkeypatch.setitem(comando.PUBLIC_FIELDS, label, comando.PUBLIC_FIELDS[label] - {"pdf"})
    monkeypatch.setitem(comando.PRIVATE_FIELDS, label, comando.PRIVATE_FIELDS[label] | {"pdf"})
    call_command("datos_de_desarrollo", "exportar", verbosity=0)

    _, rows = comando.read_copy(carpeta / "datos.json")
    row = next(row for row in rows if row["fields"].get("slug") == "con-pdf")
    assert "pdf" not in row["fields"]
    assert not (carpeta / "media" / name).exists(), (
        f"La copia lleva el archivo {name} del campo pdf de {label}, que está en PRIVATE_FIELDS y "
        "que la fila no nombra: iría al repositorio público. El bucle que junta los archivos en "
        "apps/devtools/management/commands/datos_de_desarrollo.py tiene que recorrer solo los "
        "campos de PUBLIC_FIELDS de cada modelo, como la fila."
    )


@pytest.mark.django_db
def test_exporting_writes_the_texts_without_their_search_vector(exported):
    """La exportación escribe los textos y los poemas sin el vector de búsqueda, que la base calcula
    al guardar cada uno: en la copia del repositorio sería peso muerto."""
    rows = exported(
        lambda: (
            make_published_article(slug="texto-con-vector", title="Un texto que se busca"),
            make_published_poem(slug="poema-con-vector", title="Un poema que se busca"),
        )
    )
    texts = [row for row in rows if row["model"] in ("content.article", "content.poem")]
    assert {row["fields"]["slug"] for row in texts} == {"texto-con-vector", "poema-con-vector"}
    assert all(row["fields"]["title"].endswith("que se busca") for row in texts)
    assert not [row for row in texts if "search_vector" in row["fields"]]


@pytest.mark.django_db
def test_exporting_leaves_the_legal_pages_home(exported, legal_pages):
    """La exportación deja fuera las páginas legales y escribe las demás sin su clave primaria, para
    que cargar la copia no pise el texto legal que cada base recibe de sus migraciones con el de la
    base de la que salió."""
    rows = exported(
        lambda: Page.objects.create(
            slug="quienes-somos",
            title="Quiénes somos",
            body="<p>Somos un colectivo.</p>",
            status=PublishStatus.PUBLISHED,
        )
    )
    pages = [row for row in rows if row["model"] == "content.page"]
    assert [row["fields"]["slug"] for row in pages] == ["quienes-somos"]
    assert "pk" not in pages[0]


def _page_row(pk, slug, title, body):
    fields = {"slug": slug, "title": title, "body": body, "status": "published"}
    return {"model": "content.page", "pk": pk, "fields": fields}


@pytest.mark.django_db
def test_loading_an_old_copy_keeps_the_legal_text_that_migrate_left(carpeta, legal_pages, client):
    """Una copia sin fecha, con las páginas por su clave primaria, numera sus páginas como otra
    base: la de «quienes-somos» es la misma clave que aquí tiene una página legal. Cargarla no
    cambia el texto legal vigente, y las páginas que no estaban entran igual."""
    pks = sorted(Page.objects.filter(slug__in=LEGAL_PAGES).values_list("pk", flat=True))
    assert len(pks) == 3, "control: migrate dejó las tres páginas legales"
    old_privacy = "<p>Texto anterior de la política, que solo cita la Ley N.º 19.628.</p>"
    carpeta.mkdir()
    old_copy = [
        _page_row(pks[0], "quienes-somos", "Quiénes somos", "<p>Somos un colectivo.</p>"),
        _page_row(pks[1], "privacidad", "Política de privacidad", old_privacy),
        _page_row(pks[2], "cookies", "Política de cookies", "<p>Cookies de antes.</p>"),
        _page_row(pks[2] + 100, "terminos", "Términos", "<p>Términos de antes.</p>"),
    ]
    (carpeta / "datos.json").write_text(json.dumps(old_copy), encoding="utf-8")

    call_command("datos_de_desarrollo", "cargar", verbosity=0)

    for slug, page in legal.pages().items():
        assert Page.objects.get(slug=slug).body == page.body, slug
    privacy = client.get(reverse("content:page_detail", args=["privacidad"])).content.decode()
    assert "21.719" in privacy and "Texto anterior" not in privacy
    about = client.get(reverse("content:page_detail", args=["quienes-somos"]))
    assert about.status_code == 200 and "Somos un colectivo." in about.content.decode()


@pytest.mark.django_db
def test_loading_moves_the_dates_to_today(exported, client):
    """Lo que estaba a N días de la exportación queda a N días de hoy: una copia de hace cuarenta
    días sigue anunciando su próxima lectura y su convocatoria abierta, y su último texto sigue
    siendo de anteayer."""
    # Media jornada de más: el día entero que se corre no depende de un cambio de horario.
    exported_at = timezone.now() - timedelta(days=40, hours=12)

    def build():
        make_event(
            slug="recital-que-viene",
            title="Recital que viene",
            starts_at=exported_at + timedelta(days=3),
        )
        Call.objects.create(
            slug="convocatoria-abierta",
            title="Convocatoria abierta",
            opens_at=exported_at - timedelta(days=5),
            closes_at=exported_at + timedelta(days=20),
        )
        make_published_article(
            slug="texto-de-anteayer",
            title="Texto de anteayer",
            published_at=exported_at - timedelta(days=2),
        )

    exported(build, exported_at=exported_at)
    call_command("datos_de_desarrollo", "cargar", verbosity=0)

    agenda = client.get(reverse("agenda:agenda")).content.decode()
    assert "Recital que viene" in agenda and "Sin fechas anunciadas" not in agenda
    now = timezone.now()
    event = Event.objects.get(slug="recital-que-viene")
    assert timedelta(days=2) < event.starts_at - now <= timedelta(days=3)
    assert Call.objects.open_now().filter(slug="convocatoria-abierta").exists()
    text = Article.objects.published().get(slug="texto-de-anteayer")
    assert timedelta(days=2) <= now - text.published_at < timedelta(days=3)


@pytest.mark.django_db
def test_loading_puts_the_identity_of_the_collective(exported, client):
    """Cargar la copia pone la identidad del colectivo desde su única fuente,
    `apps/devtools/identity.py`: la portada lleva su nombre y sus redes. La copia no la trae, y sin
    este paso cada base de desarrollo se vería con otra identidad."""
    exported(lambda: make_publication(slug="una-publicacion", title="Una publicación"))
    assert identity.differences(SiteProfile.load()), "control: la base no tiene la identidad"

    call_command("datos_de_desarrollo", "cargar", verbosity=0)

    home = client.get(reverse("site:home")).content.decode()
    assert f"<title>{identity.PROFILE['name']}" in home
    assert all(f'"{url}"' in home for _, url in identity.SOCIAL_LINKS)
    assert identity.differences(SiteProfile.load()) == []


@pytest.mark.django_db
def test_what_loads_published_keeps_its_address_once_unpublished(exported, client, editor):
    """`loaddata` no pasa por el `save()` que marca lo que se publica, y `cargar` marca lo que
    carga publicado: despublicado después en el panel, su dirección sigue fija, como en la base
    donde se publicó."""
    exported(lambda: make_event(slug="lectura-cargada", title="Lectura cargada"))
    call_command("datos_de_desarrollo", "cargar", verbosity=0)
    url = reverse("admin:agenda_event_change", args=[Event.objects.get(slug="lectura-cargada").pk])
    client.force_login(editor)
    data = admin_form_fields(client.get(url).content, "event_form")
    del data["published"]
    assert client.post(url, data).status_code == 302
    assert not Event.objects.published().exists(), "control: el panel la despublicó"

    assert 'name="slug"' not in client.get(url).content.decode()
    # Control: lo que nunca se publicó sigue ofreciendo su dirección.
    never = make_event(published=False)
    never_url = reverse("admin:agenda_event_change", args=[never.pk])
    assert 'name="slug"' in client.get(never_url).content.decode()


@pytest.mark.django_db
def test_exporting_requires_the_identity_of_the_module(development_base):
    """`exportar` se niega si la identidad de la base no es la de `apps/devtools/identity.py`, dice
    en qué difiere y no escribe nada: la copia no lleva la identidad, y en otro equipo se vería una
    distinta de la de la base exportada."""
    SiteProfile.objects.filter(pk=1).update(name="Otro colectivo")
    with pytest.raises(CommandError, match="name: 'Otro colectivo' en la base"):
        call_command("datos_de_desarrollo", "exportar", verbosity=0)
    assert not development_base.exists()


@pytest.mark.django_db
def test_loading_never_overwrites_a_row_already_there(exported):
    """Si una fila de la copia tiene la clave de una que ya está en la base, `cargar` se niega,
    nombra el modelo y no carga nada: la que estaba sigue igual. Si no, la carga pisaría en silencio
    lo que ya había."""

    def build():
        text = make_published_article(slug="texto-con-etiqueta", title="Con etiqueta")
        text.tags.add(Tag.objects.create(slug="poesia", name="poesía"))

    rows = exported(build)
    (pk,) = [row["pk"] for row in rows if row["model"] == "content.tag"]
    Tag.objects.create(pk=pk, slug="ya-estaba", name="Ya estaba")
    with pytest.raises(CommandError, match=r"pisaría: content\.Tag"):
        call_command("datos_de_desarrollo", "cargar", verbosity=0)
    assert Tag.objects.get(pk=pk).slug == "ya-estaba"
    assert not Article.objects.filter(slug="texto-con-etiqueta").exists()


@pytest.mark.django_db
def test_exportar_exige_una_base_marcada_como_de_desarrollo(carpeta):
    """`exportar` se niega a correr en una base sin la marca de desarrollo y no escribe nada. Una
    copia de producción restaurada en local no la tiene: sin esta guarda, su contenido podría acabar
    en el repositorio público."""
    with pytest.raises(CommandError, match="no está marcada como de desarrollo"):
        call_command("datos_de_desarrollo", "exportar", verbosity=0)
    assert not carpeta.exists()


@pytest.mark.django_db
def test_un_fallo_a_mitad_deja_la_copia_anterior(development_base):
    """Si la exportación falla a mitad, como con un archivo que falta en el disco, la copia anterior
    queda intacta: la nueva se escribe aparte y solo la sustituye al terminar. Si no, el repositorio
    quedaría con una copia a medias."""
    carpeta = development_base
    carpeta.mkdir()
    (carpeta / "datos.json").write_text("la copia anterior", encoding="utf-8")
    tapa = make_image("tapa-perdida")
    make_publication(slug="con-tapa-perdida", cover=tapa)
    tapa.file.storage.delete(tapa.file.name)
    with pytest.raises(FileNotFoundError):
        call_command("datos_de_desarrollo", "exportar", verbosity=0)
    assert (carpeta / "datos.json").read_text("utf-8") == "la copia anterior"


@pytest.mark.django_db
def test_marcar_deja_la_base_lista_para_exportar(settings):
    """Una base que no se pobló con `cargar` empieza sin la marca de desarrollo, y `marcar` se la
    pone: es la manera explícita de declarar que su contenido puede ir al repositorio público."""
    settings.DEBUG = True
    assert not DevelopmentMarker.is_marked()
    call_command("datos_de_desarrollo", "marcar", verbosity=0)
    assert DevelopmentMarker.is_marked()


@pytest.mark.django_db
def test_cargar_no_pisa_una_base_con_contenido(settings):
    """En una base con contenido que no está marcada como de desarrollo, como una copia de
    producción restaurada en local, `cargar` se niega y deja lo que había. Si cargara, mezclaría los
    datos de desarrollo con el contenido real."""
    settings.DEBUG = True
    make_publication(slug="ya-estaba")
    with pytest.raises(CommandError, match="ya tiene contenido"):
        call_command("datos_de_desarrollo", "cargar")
    assert list(Publication.objects.values_list("slug", flat=True)) == ["ya-estaba"]


@pytest.mark.django_db
def test_on_a_development_base_with_content_loading_does_nothing(settings):
    """Así el guion de preparación se puede repetir: en una base de desarrollo ya poblada,
    `cargar` lo dice y sale sin error, sin tocar nada."""
    settings.DEBUG = True
    DevelopmentMarker.mark()
    make_publication(slug="ya-estaba", title="Ya estaba")
    output = StringIO()
    call_command("datos_de_desarrollo", "cargar", stdout=output)
    assert "ya tiene contenido" in output.getvalue() and "no se carga nada" in output.getvalue()
    assert list(Publication.objects.values_list("slug", flat=True)) == ["ya-estaba"]
