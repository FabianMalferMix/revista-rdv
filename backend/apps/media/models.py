import logging
import os
import re
import traceback
from io import BytesIO
from pathlib import PurePosixPath

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.db import models, transaction
from django.urls import reverse
from django.utils import timezone
from PIL import Image, ImageOps

from config import publishing, undeleted_files
from config.content_policy import embed_provider_names
from config.models import TimestampedModel
from config.protected_media import file_name, random_upload_path

from .validators import (
    MAX_AUDIO_MB,
    MAX_IMAGE_MB,
    validate_audio_extension,
    validate_audio_size,
    validate_image,
    validate_image_size,
)

logger = logging.getLogger(__name__)

# Dónde guarda Pillow los metadatos que delatan la ubicación, la fecha o la cámara: EXIF, XMP
# (en JPEG y WebP, y en PNG bajo su propia clave) e IPTC (el bloque «photoshop» de un JPEG).
METADATA_KEYS = {"exif", "xmp", "XML:com.adobe.xmp", "photoshop", "iptc"}
# Cómo se reescribe cada formato admitido (ver validators.IMAGE_FORMATS).
REWRITE_FORMATS = {
    "JPEG": ("JPEG", {"quality": 92, "optimize": True, "progressive": True}),
    "MPO": ("JPEG", {"quality": 92, "optimize": True, "progressive": True}),
    "WEBP": ("WEBP", {"quality": 92}),
    "PNG": ("PNG", {"optimize": True}),
}


# Lo que lanza Pillow ante un archivo que no puede leer: ilegible, truncado o demasiado grande.
IMAGE_ERRORS = (OSError, Image.DecompressionBombError)

# El nombre de una copia, como lo arman `_derivative_name` («foto__480w.jpg») y `_portada_name`
# («foto__portada-jpg-960w.avif», con la extensión del original).
_COPY_NAME = re.compile(
    r"(?P<stem>.+)__(?:\d+w(?P<suffix>\.[^./]+)|portada-(?P<ext>[^./]+)-\d+w\.[^./]+)"
)


class ImageCleanupError(Exception):
    """No se pudo reescribir sin metadatos una imagen recién subida: no se publica. Su texto es el
    motivo, sin el nombre del archivo."""


def _reason(exc):
    """Por qué no se pudo limpiar una imagen, sin su nombre: el formato que la limpieza no sabe
    reescribir, o la clase y el `errno` del error, cuyo texto repite la ruta."""
    if isinstance(exc, ImageCleanupError):
        return str(exc)
    return undeleted_files.cause(exc)


def _raised_at(exc):
    """Dónde saltó `exc`: el archivo del código, la línea y la función del último marco de su
    traza, sin el texto del error. Con eso se distingue el disco, Pillow o un fallo del código."""
    frames = traceback.extract_tb(exc.__traceback__)
    if not frames:
        return "un lugar que la traza no dice"
    last = frames[-1]
    return f"{PurePosixPath(last.filename).name}:{last.lineno} ({last.name})"


class MediaAsset(models.Model):
    """Biblioteca de imágenes. width/height son derivados del archivo (no editables)."""

    # Anchos de los derivados para `srcset` (solo se generan los menores al original). El
    # navegador descarga la primera copia que llega a lo que pide la imagen: la de 720 evita que
    # una que pide 481 px, en la ventana o a 2x en el teléfono, descargue la de 960.
    SRCSET_WIDTHS = (240, 480, 720, 960, 1440)
    # La obra de la portada va a sangre: pide copias más anchas y en formatos modernos. Se
    # hacen solo para la imagen elegida como portada (apps.showcase lo dice al servicio de
    # imágenes), no para cada imagen que se sube. Las calidades dejan la lámina del estreno
    # bajo 300 KB en escritorio y 150 KB en el teléfono.
    PORTADA_WIDTHS = (640, 960, 1080, 1440, 1920, 2560)
    PORTADA_FORMATS = (("avif", "AVIF", {"quality": 50}), ("webp", "WEBP", {"quality": 70}))

    file = models.ImageField(
        upload_to="assets/%Y/%m/",
        width_field="width",
        height_field="height",
        validators=[validate_image_size, validate_image],
        verbose_name="imagen",
        help_text=f"JPEG, PNG o WebP, hasta 40 megapíxeles y {MAX_IMAGE_MB} MB.",
    )
    alt_text = models.CharField(
        max_length=255,
        verbose_name="texto alternativo",
        help_text="Texto alternativo. Obligatorio por accesibilidad y SEO.",
    )
    caption = models.TextField(blank=True, verbose_name="pie de foto")
    credit = models.CharField(max_length=255, blank=True, verbose_name="crédito")
    # Derivados: los rellena Django desde el archivo. Fuente única, no editables a mano.
    width = models.PositiveIntegerField(null=True, blank=True, editable=False, verbose_name="ancho")
    height = models.PositiveIntegerField(null=True, blank=True, editable=False, verbose_name="alto")
    # Cuándo se comprobó que el original no lleva metadatos, o se reescribió sin ellos. Vacío: aún
    # no se comprobó (lo comprueba el comando de derivados).
    metadata_stripped_at = models.DateTimeField(
        null=True, blank=True, editable=False, verbose_name="sin metadatos desde"
    )
    # El color del borde de la imagen, en «#rrggbb», con el que el estante pinta el lomo de una
    # publicación. Lo mide el servicio de imágenes; vacío si aún no se midió o no se puede leer.
    border_color = models.CharField(
        max_length=7, blank=True, editable=False, verbose_name="color del borde"
    )
    # Las copias que generó el servicio de imágenes, por clase («srcset», o la extensión de las de
    # portada) y ancho: {"srcset": {"480": "assets/…/foto__480w.jpg"}, "avif": {…}}. De aquí salen
    # el `srcset`, sin preguntar al almacenamiento en cada página, y lo que se borra con la imagen.
    derivatives = models.JSONField(
        default=dict, blank=True, editable=False, verbose_name="copias generadas"
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="uploads",
        verbose_name="subido por",
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="subido el")

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "recurso"
        verbose_name_plural = "recursos"

    def __str__(self):
        return self.alt_text or self.file.name

    # ── Imágenes responsivas (srcset) ─────────────────────────
    def save(self, *args, **kwargs):
        file_changed = self._file_changed(kwargs.get("update_fields"))
        if file_changed:
            self.border_color = ""
            self.derivatives = {}
        # En una transacción: si la limpieza de una imagen recién subida falla, la fila tampoco
        # queda, aunque quien guarda no haya abierto una.
        with transaction.atomic():
            super().save(*args, **kwargs)
            if file_changed:
                # En la misma petición: una imagen que no se puede limpiar se rechaza, y ninguna
                # se sirve con su ubicación mientras espera su turno en la cola.
                self.strip_metadata(force=True)
        if file_changed:
            from .tasks import process_image

            # Las copias y el color, fuera de la petición y con el archivo ya confirmado. Guardar
            # sin cambiar el archivo no abre la imagen.
            process_image.delay_on_commit(self.pk)

    def _file_changed(self, update_fields):
        """Si este guardado escribe un archivo distinto del que guarda la base."""
        if not self.file or (update_fields is not None and "file" not in update_fields):
            return False
        if not self.file._committed or self._state.adding or not self.pk:
            return True
        stored = type(self).objects.filter(pk=self.pk).values_list("file", flat=True).first()
        return stored != self.file.name

    def _derivative_name(self, width):
        p = PurePosixPath(self.file.name)
        return str(p.with_name(f"{p.stem}__{width}w{p.suffix}"))

    @staticmethod
    def original_name(name):
        """El nombre del original del que salió una copia, o el mismo nombre si no es el de una."""
        match = _COPY_NAME.fullmatch(name)
        if not match:
            return name
        return match["stem"] + (match["suffix"] or f".{match['ext']}")

    def derivative_names(self):
        """Los nombres de las copias registradas. Lo consume apps.media.filecleanup: al borrar o
        reemplazar la imagen se borran estas, también las de un ancho que ya no se usa."""
        return [name for copies in (self.derivatives or {}).values() for name in copies.values()]

    def registered_copies(self, kind):
        """Las copias registradas de una clase, como (ancho, nombre), de la más angosta a la más
        ancha."""
        copies = (self.derivatives or {}).get(kind, {})
        return sorted((int(width), name) for width, name in copies.items())

    # ── La obra de la portada ─────────────────────────────────
    def _portada_name(self, width, ext):
        # Con la extensión del original en el nombre: «obra.jpg» y «obra.png» de la misma
        # carpeta no comparten copias (ni las borra una al borrar la otra).
        p = PurePosixPath(self.file.name)
        return str(p.with_name(f"{p.stem}__portada-{p.suffix.lstrip('.')}-{width}w.{ext}"))

    def _anchos_portada(self, ancho):
        anchos = [w for w in self.PORTADA_WIDTHS if w < ancho]
        if ancho <= self.PORTADA_WIDTHS[-1]:
            anchos.append(ancho)
        return anchos

    def portada_widths(self):
        """Los anchos de las copias de portada: los menores que el original y, si el original
        no pasa del mayor, una copia a su propio ancho. Así la portada nunca sirve el
        archivo subido, que puede pesar varios megas."""
        return self._anchos_portada(self.width) if self.width else []

    def portada_srcset(self, ext):
        """`srcset` de las copias de portada registradas en un formato."""
        if not self.file or not self.file.name:
            return ""
        url = self.file.storage.url
        return ", ".join(f"{url(name)} {w}w" for w, name in self.registered_copies(ext))

    def strip_metadata(self, force=False):
        """Reescribe el original sin metadatos (EXIF, XMP, IPTC). Las copias salen limpias
        porque Pillow no copia los metadatos al guardarlas, pero el original, que se sirve a
        tamaño completo, publicaría la ubicación, la fecha y la cámara de la foto.

        Al subir una imagen (`force`) se reescribe siempre; después, solo si trae metadatos,
        para no recomprimirla en cada guardado. Aplica antes `exif_transpose`, para que la
        orientación quede en los píxeles y la imagen no se vea girada al perder la etiqueta.

        Falla cerrado: si una imagen recién subida no se puede leer, codificar o reescribir (un
        disco lleno), se borra su archivo y se lanza ImageCleanupError, que deshace el guardado.
        Con una imagen ya publicada, un fallo al leerla se registra y devuelve False, y uno al
        escribirla sube: la tarea que la procesa reintenta los del disco. Devuelve True si el
        original queda limpio.
        """
        if not self.file:
            return True
        try:
            with self.file.open("rb") as fh:
                img = Image.open(fh)
                fmt = (img.format or "").upper()
                # Los metadatos están en la cabecera: se miran sin decodificar la imagen (un PNG
                # sí la decodifica, porque los suyos pueden ir después de los píxeles).
                metadatos = bool(img.getexif()) or bool(METADATA_KEYS & img.info.keys())
                if not force and not metadatos:
                    self._mark_stripped()
                    return True
                if fmt not in REWRITE_FORMATS:
                    raise ImageCleanupError(f"formato {fmt or 'desconocido'}")
                icc = img.info.get("icc_profile")
                img.load()
                limpia = ImageOps.exif_transpose(img)
        except Exception as exc:
            if force:
                self._reject_upload(exc)
            if not isinstance(exc, (*IMAGE_ERRORS, ImageCleanupError)):
                raise
            logger.warning(
                "La imagen del recurso %s, en la carpeta %s, no se pudo limpiar: %s",
                self.pk,
                undeleted_files.folder(self.file.name),
                _reason(exc),
                extra={"event": "media.image_not_cleaned"},
            )
            return False

        try:
            fmt_out, kwargs = REWRITE_FORMATS[fmt]
            if fmt_out == "JPEG" and limpia.mode not in ("RGB", "L"):
                limpia = limpia.convert("RGB")
            if icc:
                kwargs = {**kwargs, "icc_profile": icc}  # el perfil de color no delata nada
            buf = BytesIO()
            # Sin exif= ni xmp=: los metadatos se pierden.
            limpia.save(buf, format=fmt_out, **kwargs)
            self._replace_original(buf.getvalue())
        except Exception as exc:
            if not force:
                raise
            self._reject_upload(exc)
        self.width, self.height = limpia.width, limpia.height
        type(self).objects.filter(pk=self.pk).update(width=limpia.width, height=limpia.height)
        self._mark_stripped()
        return True

    def _reject_upload(self, exc):
        """Rechaza la imagen recién subida que no se pudo limpiar: registra el ERROR, borra su
        archivo y lanza ImageCleanupError, que deshace el guardado.

        El registro dice la carpeta, el motivo y dónde saltó `exc`. No dice el nombre, que puso
        quien la subió, ni lleva la traza, que lo repite con la ruta: lo que lleva sale al log
        JSON y a Sentry. Tampoco dice la fila, que la transacción deshace: quien opere no la
        encontraría en el panel."""
        reason = _reason(exc)
        logger.error(
            "Una imagen recién subida a la carpeta %s no se pudo limpiar: %s, en %s. No se guardó "
            "ni se publica",
            undeleted_files.folder(self.file.name),
            reason,
            _raised_at(exc),
            extra={"event": "media.upload_not_cleaned"},
        )
        self.file.storage.delete(self.file.name)
        # Sin `exc` encadenada: su texto repite la ruta, y una traza que llegara a ella la llevaría.
        raise ImageCleanupError(reason) from None

    def _mark_stripped(self):
        self.metadata_stripped_at = timezone.now()
        type(self).objects.filter(pk=self.pk).update(metadata_stripped_at=self.metadata_stripped_at)

    def _replace_original(self, content):
        """Pone `content` en lugar del original, con el mismo nombre (la columna no cambia).

        La copia se escribe al lado, con otro nombre, y ocupa el lugar del original con
        `os.replace`, que es atómico: si la escritura falla (un disco lleno), el original sigue
        entero en el disco.
        """
        storage, name = self.file.storage, self.file.name
        p = PurePosixPath(name)
        copy = storage.save(str(p.with_name(f"{p.stem}__limpia{p.suffix}")), ContentFile(content))
        try:
            os.replace(storage.path(copy), storage.path(name))
        except BaseException:
            storage.delete(copy)
            raise

    def srcset(self):
        """Cadena `srcset` con las copias registradas y el original, sin consultar el
        almacenamiento: el registro solo lista las que el servicio escribió o encontró. Devuelve
        "" si no hay ninguna copia (el partial usa solo `src` + `width/height`)."""
        if not self.file or not self.width:
            return ""
        copies = self.registered_copies("srcset")
        if not copies:
            return ""
        url = self.file.storage.url
        return ", ".join(
            [f"{url(name)} {w}w" for w, name in copies] + [f"{self.file.url} {self.width}w"]
        )


# Los registros que caben en la tirada de la portada. Las buenas prácticas de carruseles
# piden de 2 a 5, para llegar al último en pocos pasos; el panel no deja destacar más.
TIRADA_SIZE = 5


def recording_upload_to(instance, filename):
    return random_upload_path("recordings", filename)


def url_for_recording(slug):
    """La dirección de la ficha de un registro. La usan su modelo y las filas de la búsqueda, que
    solo traen el slug."""
    return reverse("media:recording_detail", args=[slug])


class Recording(publishing.WasPublishedModel, TimestampedModel):
    """Registro de audio o video de una lectura/recital.

    La fuente es un archivo subido (`file`) **o** un enlace de uno de los proveedores de
    `config/content_policy.py` (`embed_url`); se exige al menos uno. Si es de audio,
    alimenta el feed de podcast (`feed/registros/`).

    Destacado: los registros publicados con `featured` forman la tirada de la portada, en
    el orden de `position` y como mucho TIRADA_SIZE (`clean()` no deja marcar más). Sin
    ninguno marcado, hace de respaldo `SiteProfile.featured_recording`; sin registros,
    la portada enseña `SiteProfile.featured_poem`.
    """

    class Kind(models.TextChoices):
        AUDIO = "audio", "Audio"
        VIDEO = "video", "Video"

    # Los nombres van en castellano: son los rótulos del panel.
    slug = models.SlugField(
        max_length=255,
        unique=True,
        verbose_name="dirección",
        error_messages={"unique": "Ya hay un registro con esta dirección."},
        help_text="Lo que va tras /registro/ en la dirección pública. Al publicar el registro "
        "queda fija, porque los enlaces que ya circulan no se pueden cambiar.",
    )
    title = models.CharField(max_length=255, verbose_name="título")
    kind = models.CharField(
        max_length=10, choices=Kind.choices, default=Kind.VIDEO, verbose_name="tipo"
    )
    file = models.FileField(
        upload_to=recording_upload_to,
        blank=True,
        validators=[validate_audio_extension, validate_audio_size],
        verbose_name="archivo",
        help_text=(
            f"Audio de hasta {MAX_AUDIO_MB} MB. Un vídeo se publica con su enlace de "
            f"{embed_provider_names()}, en «Enlace para incrustar»."
        ),
    )
    embed_url = models.URLField(
        blank=True,
        verbose_name="enlace para incrustar",
        help_text=f"Un enlace de {embed_provider_names()} (alternativa al archivo).",
    )
    poster = models.ForeignKey(
        MediaAsset,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name="póster",
        help_text=(
            "Un fotograma de la lectura, sin texto encima: en la portada el título va aparte, "
            "en grande. Sin póster, la portada usa la primera foto del evento."
        ),
    )
    description = models.TextField(blank=True, verbose_name="descripción")
    # La alternativa en texto al audio o al video (WCAG 1.2.1): la ficha la enseña plegada justo
    # después del reproductor. El panel avisa, sin impedirlo, si se publica un audio sin ella ni
    # un poema enlazado.
    transcript = models.TextField(
        "transcripción",
        blank=True,
        help_text="Lo que se dice o se lee en el registro, para quien no puede escucharlo. Si "
        "es la lectura de un poema enlazado, basta con el poema.",
    )
    recorded_on = models.DateField(null=True, blank=True, verbose_name="grabado el")
    duration_minutes = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        verbose_name="duración (minutos)",
        help_text="Cuántos minutos dura. Sale en el sello del registro en la portada («Video · 42 min»).",
    )
    event = models.ForeignKey(
        "agenda.Event",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="recordings",
        verbose_name="evento",
        help_text="Evento del que proviene el registro (opcional).",
    )
    participants = models.ManyToManyField(
        "people.Contributor", blank=True, related_name="recordings", verbose_name="participantes"
    )
    featured = models.BooleanField(
        default=False,
        verbose_name="destacado",
        help_text="Sale en la tirada de la portada (hasta cinco), en el orden de «Posición».",
    )
    published = models.BooleanField(default=False, verbose_name="publicado")
    published_at = models.DateTimeField(null=True, blank=True, verbose_name="publicado el")
    position = models.PositiveSmallIntegerField(
        default=0,
        verbose_name="posición",
        help_text="Orden en la tirada de la portada y en el índice: primero el número más bajo.",
    )

    objects = publishing.PublishableWasPublishedQuerySet.as_manager()

    class Meta:
        ordering = ["position", "-recorded_on", "-created_at"]
        verbose_name = "registro"
        verbose_name_plural = "registros"
        constraints = [
            # Debe existir una fuente: archivo O embed. El formulario la valida con esta
            # restricción y su aviso, y la base la garantiza ante create()/update directos.
            models.CheckConstraint(
                name="recording_file_or_embed",
                condition=~(models.Q(file="") & models.Q(embed_url="")),
                violation_error_message="Un registro necesita un archivo o un enlace para incrustar.",
            ),
            # El archivo solo puede ser de audio, y el pódcast y el aviso de la transcripción
            # eligen por el tipo: un registro con archivo es de audio. Un video se publica con
            # su enlace para incrustar.
            models.CheckConstraint(
                name="recording_file_is_audio",
                condition=models.Q(file="") | models.Q(kind="audio"),
                violation_error_message=(
                    "Un archivo solo puede ser de audio: elige el tipo «Audio». Un video se "
                    "publica con su enlace para incrustar."
                ),
            ),
        ]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        # Lo publicado lleva fecha: la del momento en que se publica, si no se dio otra. La
        # leen el pódcast y «Actualizado el…».
        if publishing.is_published(self) and self.published_at is None:
            self.published_at = timezone.now()
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return url_for_recording(self.slug)

    def file_url(self):
        """La dirección del audio: la vista que lo entrega solo si el registro es público."""
        if not self.file:
            return ""
        return reverse("media:recording_file", args=[self.slug, file_name(self.file)])

    def social_image(self):
        """La imagen para compartir el registro: su póster (ver `{% social_meta %}`)."""
        return self.poster

    @property
    def public_event(self):
        """El evento del registro, solo si está publicado: un registro publicado no puede enseñar
        la sala, la ciudad, la fecha ni las fotos de un evento oculto (cancelado o privado)."""
        return self.event if publishing.is_published(self.event) else None

    @property
    def duracion(self):
        """La duración como se lee en el sello: «42 min» o «1 h 05 min». Vacía si no se sabe."""
        if not self.duration_minutes:
            return ""
        horas, minutos = divmod(self.duration_minutes, 60)
        return f"{horas} h {minutos:02d} min" if horas else f"{minutos} min"

    def clean(self):
        if self.featured:
            otros = Recording.objects.filter(featured=True).exclude(pk=self.pk).count()
            if otros >= TIRADA_SIZE:
                raise ValidationError(
                    f"La tirada de la portada ya tiene sus {TIRADA_SIZE} registros destacados: "
                    "quita uno antes de destacar este."
                )


class UndeletedFile(models.Model):
    """Un archivo que se tenía que borrar y no se pudo: el de una fila borrada o reemplazada
    (apps/media/filecleanup.py) o el que escribió un guardado que se deshizo
    (config/uncommitted_files.py). La purga semanal lo vuelve a intentar y quita la anotación
    cuando el archivo ya no está (config/undeleted_files.py).

    El nombre, que en un adjunto puso quien lo envió, se guarda aquí, en la base, como en la fila
    que lo nombraba; el registro del fallo dice el campo y la carpeta
    (tests/config/test_undeleted_files.py). No se gestiona en el panel."""

    field = models.CharField("campo de origen", max_length=255)
    name = models.TextField("nombre del archivo")
    created_at = models.DateTimeField("anotado el", auto_now_add=True)

    class Meta:
        verbose_name = "archivo sin borrar"
        verbose_name_plural = "archivos sin borrar"
        constraints = [
            models.UniqueConstraint(fields=["field", "name"], name="undeleted_file_once"),
        ]

    def __str__(self):
        return f"Archivo sin borrar de {self.field}"
