import re

from django.apps import apps
from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey, GenericRelation
from django.contrib.contenttypes.models import ContentType
from django.contrib.postgres.indexes import GinIndex
from django.contrib.postgres.search import SearchVector, SearchVectorField
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from django.utils import timezone, translation
from django.utils.formats import date_format
from django.utils.text import Truncator

from apps.showcase.models import Publication
from config import publishing
from config.content_policy import AUTHORED_HTML_HELP
from config.models import TimestampedModel

from . import legal
from .sanitize import clean_html


class Section(models.Model):
    slug = models.SlugField(
        max_length=255,
        unique=True,
        verbose_name="dirección",
        error_messages={"unique": "Ya hay una sección con esta dirección."},
    )
    name = models.CharField(max_length=255, verbose_name="nombre")
    description = models.TextField(blank=True, verbose_name="descripción")
    position = models.PositiveSmallIntegerField(default=0, verbose_name="posición")

    class Meta:
        ordering = ["position", "name"]
        verbose_name = "sección"
        verbose_name_plural = "secciones"

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("content:section_detail", args=[self.slug])


class Tag(models.Model):
    slug = models.SlugField(
        max_length=255,
        unique=True,
        verbose_name="dirección",
        error_messages={"unique": "Ya hay una etiqueta con esta dirección."},
    )
    name = models.CharField(max_length=255, verbose_name="nombre")

    class Meta:
        ordering = ["name"]
        verbose_name = "etiqueta"
        verbose_name_plural = "etiquetas"

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("content:tag_detail", args=[self.slug])


class ArticleType(models.TextChoices):
    RESENA = "resena", "Reseña"
    ENSAYO = "ensayo", "Ensayo"
    ENTREVISTA = "entrevista", "Entrevista"
    POESIA = "poesia", "Poesía"
    NARRATIVA = "narrativa", "Narrativa"
    CRITICA = "critica", "Crítica"
    NOTA = "nota", "Nota"


# La configuración de búsqueda de texto completo: la española, con los acentos plegados por
# `unaccent` (migración content 0016). La misma al indexar y al buscar, así que «Wisława» y
# «Wislawa», o «canción» y «cancion», son la misma palabra.
SEARCH_CONFIG = "spanish_unaccent"


def search_vector(*weighted_fields):
    """El vector de búsqueda de los campos, cada uno con su peso: el título (A) cuenta más que
    el cuerpo (D) al ordenar. Es una columna generada: la base lo rehace en cada escritura,
    también con `update()` o loaddata, y Django ve sus columnas al renombrarlas o borrarlas."""
    parts = [
        SearchVector(field, weight=weight, config=SEARCH_CONFIG)
        for field, weight in weighted_fields
    ]
    vector = parts[0]
    for part in parts[1:]:
        vector = vector + part
    return vector


class EditorialStatus(models.TextChoices):
    DRAFT = "draft", "Borrador"
    IN_REVIEW = "in_review", "En revisión"
    CHANGES_REQUESTED = "changes_requested", "Cambios pedidos"
    APPROVED = "approved", "Aprobado"
    SCHEDULED = "scheduled", "Programado"
    PUBLISHED = publishing.PUBLISHED, "Publicado"
    ARCHIVED = "archived", "Archivado"
    REJECTED = "rejected", "Rechazado"


# Lo publicado, lo programado y lo archivado tienen fecha: la de publicación, la de la cola o la
# que tenía al archivarse. Sin ella, una programada no saldría nunca.
DATED_STATUSES = (EditorialStatus.PUBLISHED, EditorialStatus.SCHEDULED, EditorialStatus.ARCHIVED)
DATED_MESSAGE = "Lo publicado, programado o archivado necesita fecha de publicación."


class EditorialItemQuerySet(publishing.EditorialQuerySet):
    def ever_published(self):
        """Lo publicado y lo que se publicó alguna vez, según la bitácora: una entrada que llega
        a «publicado» o que sale de ahí. Lo publicado entra aunque no tenga entrada: una pieza
        que llegó publicada sin pasar por el flujo (los datos de desarrollo) no la tiene."""
        touches_published = EditorialTransition.objects.filter(
            content_type=ContentType.objects.get_for_model(self.model),
            object_id=models.OuterRef("pk"),
        ).filter(
            models.Q(from_status=EditorialStatus.PUBLISHED)
            | models.Q(to_status=EditorialStatus.PUBLISHED)
        )
        return self.published() | self.filter(models.Exists(touches_published))


class EditorialItem(TimestampedModel):
    """Base abstracta del flujo editorial: estado + dueño + fecha de publicación.

    La comparten los textos, los poemas y los libros. Las transiciones y notas viven en tablas
    genéricas (EditorialTransition / EditorialNote) enlazadas por content_type + object_id.
    """

    status = models.CharField(
        max_length=20,
        choices=EditorialStatus.choices,
        default=EditorialStatus.DRAFT,
        db_index=True,
        verbose_name="estado",
    )
    # Dueño de la pieza en el sistema (para permisos "mis borradores").
    # Distinto de los autores del byline (Contributor).
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="owned_%(class)ss",
        verbose_name="dueño",
    )
    published_at = models.DateTimeField(
        "fecha de publicación", null=True, blank=True, db_index=True
    )

    # Acceso inverso a las notas (poem.editorial_notes); related_query_name habilita
    # EditorialNote.objects.filter(article=…) y (poem=…).
    editorial_notes = GenericRelation("content.EditorialNote", related_query_name="%(class)s")

    @property
    def transitions(self):
        """La bitácora de la pieza. Es una consulta y no una relación inversa: borrar la pieza
        no la arrastra."""
        return EditorialTransition.objects.for_item(self)

    objects = EditorialItemQuerySet.as_manager()

    class Meta:
        abstract = True
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(status__in=DATED_STATUSES)
                | models.Q(published_at__isnull=False),
                name="%(app_label)s_%(class)s_dated_if_public",
                violation_error_message=DATED_MESSAGE,
            )
        ]

    def clean(self):
        super().clean()
        # La misma regla que la restricción, para que el panel la diga en el formulario: Django
        # no valida en un ModelForm las restricciones con campos que el formulario no edita, y
        # `status` nunca se edita a mano. Va sin campo, porque `published_at` no siempre está.
        if self.status in DATED_STATUSES and self.published_at is None:
            raise ValidationError(DATED_MESSAGE, code="dated_if_public")


def editorial_models():
    """Las piezas del flujo editorial: cada modelo que hereda de EditorialItem."""
    return [model for model in apps.get_models() if issubclass(model, EditorialItem)]


# Lo que dice una pieza con parte y sin libro (la restricción de SignedItem).
PART_WITHOUT_BOOK_MESSAGE = "Una pieza con parte va en un libro: elige también el libro."

# Entre el título de una pieza y el de su libro, fuera del libro: «IV · Nombre del libro».
BOOK_SEPARATOR = " · "


class SignedItemQuerySet(EditorialItemQuerySet):
    def published(self):
        """Lo publicado que se puede leer: lo suelto y, de un libro, lo que va en uno que se ve."""
        return (
            super()
            .published()
            .filter(
                models.Q(edition__isnull=True) | models.Q(edition__in=Edition.objects.published())
            )
        )

    def is_published(self, piece):
        # Sin otra consulta si la pieza llega con su libro y la publicación de su libro
        # (`select_related("edition__publication")`).
        return super().is_published(piece) and (
            piece.edition_id is None or publishing.is_published(piece.edition)
        )

    def for_listings(self):
        """Lo que sale en las listas por fecha (`/poemas/`, `/textos/`, las secciones, las
        etiquetas, el RSS y la portada) y en las vecinas por fecha: lo suelto y, de un libro, lo
        que lleva la casilla `in_listings`. Va tras `published()`, que decide qué se ve. Donde se
        busca una pieza (la búsqueda, las fichas, el sitemap, las colecciones) basta
        `published()`: una pieza de un libro publicado se encuentra aunque no salga en las
        listas."""
        return self.filter(models.Q(edition__isnull=True) | models.Q(in_listings=True))

    def with_book(self):
        """Cada pieza con su libro y la publicación de su libro, en la misma consulta: con ellos se
        nombra en el panel y en el sitio («IV · Nombre del libro») y se decide si se ve
        (`is_published`)."""
        return self.select_related("edition__publication")

    def loose(self):
        """Lo que no va en ningún libro."""
        return self.filter(edition__isnull=True)

    def in_books(self):
        """Lo que va en un libro, con su parte, su libro y la publicación de su libro, en la misma
        consulta: es lo que la ficha de una persona enseña dentro de cada libro."""
        return self.filter(edition__isnull=False).with_book().select_related("part")

    def for_index(self):
        """Lo que pintan el índice de un libro, en el sitio y en el panel, y las puertas a las
        vecinas de sus piezas: el título, la dirección, el estado y el lugar de cada una, sin su
        cuerpo. Un libro tiene decenas."""
        return self.only("title", "slug", "status", "position", "created_at", "part")


class SignedItem(EditorialItem):
    """Lo que se firma: los textos y los poemas. Tienen autoría (`authors`, con su puente y su
    orden) y pueden ir en un libro, en su posición y, si la tiene, bajo una de sus partes."""

    edition = models.ForeignKey(
        "content.Edition",
        null=True,
        blank=True,
        # Un libro con piezas no se borra: si quedaran sueltas, saldrían de golpe en las listas.
        on_delete=models.PROTECT,
        related_name="%(class)ss",
        verbose_name="libro",
    )
    part = models.ForeignKey(
        "content.EditionPart",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="%(class)ss",
        verbose_name="parte",
        help_text="El título bajo el que va en el libro (opcional).",
    )
    position = models.PositiveIntegerField(
        default=0,
        verbose_name="posición en el libro",
        help_text="El orden de lectura, que comparten los poemas y los textos del libro: va antes "
        "el número menor.",
    )
    in_listings = models.BooleanField(
        default=False,
        verbose_name="sale también en las listas y en la portada",
        help_text="Solo cuenta en las piezas de un libro: lo que no va en un libro sale siempre.",
    )

    objects = SignedItemQuerySet.as_manager()

    class Meta(EditorialItem.Meta):
        abstract = True
        constraints = [
            *EditorialItem.Meta.constraints,
            models.CheckConstraint(
                condition=models.Q(part__isnull=True) | models.Q(edition__isnull=False),
                name="%(app_label)s_%(class)s_part_needs_edition",
                violation_error_message=PART_WITHOUT_BOOK_MESSAGE,
            ),
        ]

    @classmethod
    def bylines_prefetch(cls, prefix="", with_page=False):
        """La precarga de `bylines`. Con `prefix` va sobre una relación: «article__».

        Con `with_page`, cada persona llega con `has_page`, si tiene ficha, con el criterio de
        su ficha (`Contributor.objects.with_page()`), en una consulta más para todas. La pide
        la ficha de la pieza: en la vista previa de una sin publicar, quien firma puede no
        tener ficha todavía, y su enlace llevaría a un 404. Las listas no la piden: enseñan
        solo lo publicado, y quien firma algo publicado tiene ficha.
        """
        through = cls.authors.through
        rows = through.objects.order_by("position", "pk")
        if with_page:
            people = through._meta.get_field("contributor").related_model.objects.with_page()
            rows = rows.prefetch_related(
                models.Prefetch("contributor", queryset=people.select_related("photo"))
            )
        else:
            rows = rows.select_related("contributor__photo")
        return models.Prefetch(f"{prefix}{through._meta.model_name}_set", queryset=rows)

    @property
    def bylines(self):
        """Quienes firman, en el orden de la coautoría: `position` y, a igualdad, el alta.

        Django no aplica el orden del puente al M2M `authors`, que sale por nombre: las
        firmas se leen siempre de aquí. El desempate por `pk` cuenta, porque el inline del
        panel propone la posición 0 en cada fila. Sin precarga, la hace en el momento, sin
        `has_page`.
        """
        models.prefetch_related_objects([self], self.bylines_prefetch())
        through = type(self).authors.through
        return [row.contributor for row in getattr(self, f"{through._meta.model_name}_set").all()]

    @property
    def title_with_book(self):
        """El título con el del libro detrás, «IV · Nombre del libro»: fuera de su libro, un «IV»
        solo no dice de dónde es. El de una pieza suelta es su título. Sin otra consulta si la
        pieza llega con su libro (`with_book()`). Con marcado, lo pinta `{% piece_title %}`."""
        if self.edition_id is None:
            return self.title
        return f"{self.title}{BOOK_SEPARATOR}{self.edition.title}"

    def __str__(self):
        # En el panel, como en el sitio, una pieza de libro se nombra con su libro.
        return self.title_with_book

    @property
    def public_book(self):
        """El libro de la pieza, solo si está publicado: el que tiene su índice a la vista. Sin
        otra consulta si la pieza llega con su libro (`with_book()`)."""
        return self.edition if publishing.is_published(self.edition) else None

    def clean(self):
        super().clean()
        # Que la parte sea del libro de la pieza: la restricción solo puede pedir que haya libro.
        if self.part_id and self.edition_id and self.part.edition_id != self.edition_id:
            raise ValidationError(
                {"part": "Esa parte es de otro libro."}, code="part_of_another_book"
            )


class ArticleQuerySet(SignedItemQuerySet):
    def for_row(self):
        """Lo que pinta la fila de cada texto (`partials/_article_card.html`), traído con la
        lista: la sección de la cejilla, la imagen en miniatura, el libro que nombra al lado del
        título y las firmas. Sin ello, cada fila haría sus propias consultas."""
        return (
            self.with_book()
            .select_related("section", "cover_image")
            .prefetch_related(self.model.bylines_prefetch())
        )

    def for_card(self):
        """Lo que pinta la tarjeta de cada texto (`partials/_tarjeta.html`), traído con la lista:
        lo de la fila y, para el texto sin imagen, sus obras reseñadas con su cubierta, que hacen
        de imagen. Las firmas llegan con `has_page`: la tarjeta las nombra con `{% people_names
        %}`, que enlaza a quien tiene ficha. Cada precarga es una consulta para toda la lista."""
        works = self.model._meta.get_field("reviewed_works").related_model.objects
        return (
            self.with_book()
            .select_related("section", "cover_image")
            .prefetch_related(
                self.model.bylines_prefetch(with_page=True),
                models.Prefetch("reviewed_works", queryset=works.select_related("cover_image")),
            )
        )


class Article(SignedItem):
    # Cómo lo nombran quien lee y un libro, en singular y en plural: el panel lo llama
    # «artículo», pero el sitio y los libros hablan de textos («Texto anterior», «Textos del
    # libro»).
    piece_names = ("texto", "textos")

    slug = models.SlugField(
        max_length=255,
        unique=True,
        verbose_name="dirección",
        error_messages={"unique": "Ya hay un artículo con esta dirección."},
    )
    title = models.CharField(max_length=255, verbose_name="título")
    subtitle = models.CharField(
        max_length=255, blank=True, verbose_name="subtítulo", help_text="Bajada"
    )
    body = models.TextField(verbose_name="cuerpo", help_text=AUTHORED_HTML_HELP)
    excerpt = models.TextField(
        blank=True, verbose_name="extracto", help_text="Extracto autoral (opcional)"
    )
    type = models.CharField(
        max_length=20,
        choices=ArticleType.choices,
        default=ArticleType.RESENA,
        verbose_name="tipo",
    )
    section = models.ForeignKey(
        Section,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="articles",
        verbose_name="sección",
    )
    tags = models.ManyToManyField(
        Tag, blank=True, related_name="articles", verbose_name="etiquetas"
    )
    authors = models.ManyToManyField(
        "people.Contributor",
        through="content.ArticleContributor",
        related_name="articles",
        verbose_name="autoría",
    )
    reviewed_works = models.ManyToManyField(
        "reviews.Work",
        through="content.ReviewedWork",
        blank=True,
        related_name="reviews",
        verbose_name="obras reseñadas",
    )
    cover_image = models.ForeignKey(
        "media.MediaAsset",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name="cubierta",
    )
    og_image = models.ForeignKey(
        "media.MediaAsset",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name="imagen para compartir",
    )
    reading_time = models.PositiveIntegerField(
        default=0,
        editable=False,
        verbose_name="tiempo de lectura",
        help_text="Minutos estimados (derivado del cuerpo)",
    )
    seo_title = models.CharField(max_length=255, blank=True, verbose_name="título para buscadores")
    seo_description = models.CharField(
        max_length=320, blank=True, verbose_name="descripción para buscadores"
    )
    search_vector = models.GeneratedField(
        expression=search_vector(("title", "A"), ("subtitle", "B"), ("body", "D")),
        output_field=SearchVectorField(),
        db_persist=True,
        verbose_name="índice de búsqueda",
    )

    objects = ArticleQuerySet.as_manager()

    class Meta(SignedItem.Meta):
        ordering = ["-published_at", "-created_at"]
        indexes = [
            GinIndex(fields=["search_vector"], name="article_search_gin"),
            models.Index(fields=["status", "-published_at"], name="article_status_pub_idx"),
        ]
        verbose_name = "artículo"
        verbose_name_plural = "artículos"
        # Los dos pasos del flujo que no son de la autora (workflow.TRANSITIONS).
        permissions = [
            ("review_article", "Puede revisar textos"),
            ("publish_article", "Puede publicar textos"),
        ]

    def get_absolute_url(self):
        return reverse("content:article_detail", args=[self.slug])

    def social_image(self):
        """La imagen para compartir el texto: la elegida para eso o, si falta, la portada.
        Sin ninguna, `{% social_meta %}` recurre a la del perfil del sitio."""
        return self.og_image or self.cover_image

    def _calc_reading_time(self):
        text = re.sub(r"<[^>]+>", " ", self.body or "")
        words = len(text.split())
        return max(1, round(words / 200)) if words else 0

    def save(self, *args, **kwargs):
        self.body = clean_html(self.body)
        self.reading_time = self._calc_reading_time()
        super().save(*args, **kwargs)


class ArticleContributor(models.Model):
    """Puente Artículo ↔ Colaborador. `position` = orden de firma (coautoría)."""

    article = models.ForeignKey(Article, on_delete=models.CASCADE, verbose_name="artículo")
    # Una persona que firma algo no se borra: antes hay que reasignar sus textos.
    contributor = models.ForeignKey(
        "people.Contributor", on_delete=models.PROTECT, verbose_name="colaborador"
    )
    position = models.PositiveSmallIntegerField(default=0, verbose_name="posición")

    class Meta:
        verbose_name = "autoría de artículo"
        verbose_name_plural = "autorías de artículo"
        ordering = ["position"]
        constraints = [
            models.UniqueConstraint(
                fields=["article", "contributor"], name="uniq_article_contributor"
            )
        ]

    def __str__(self):
        return f"{self.contributor} firma «{self.article}»"


class ReviewedWork(models.Model):
    """Puente Reseña ↔ Obra."""

    article = models.ForeignKey(
        Article,
        on_delete=models.CASCADE,
        related_name="reviewed_work_links",
        verbose_name="reseña",
    )
    # Una obra reseñada no se borra: sus reseñas quedarían sin la obra de la que hablan.
    work = models.ForeignKey(
        "reviews.Work",
        on_delete=models.PROTECT,
        related_name="review_links",
        verbose_name="obra",
    )

    class Meta:
        verbose_name = "obra reseñada"
        verbose_name_plural = "obras reseñadas"
        constraints = [
            models.UniqueConstraint(fields=["article", "work"], name="uniq_article_work")
        ]

    def __str__(self):
        return f"«{self.work}», reseñada en «{self.article}»"


class PoemQuerySet(SignedItemQuerySet):
    def for_row(self):
        """Lo que pinta la fila de cada poema (`partials/_poem_card.html`), traído con la lista:
        las firmas, el libro que nombra al lado del título y el registro, del que la fila avisa
        «con registro» (`published_recording`)."""
        return (
            self.with_book()
            .select_related("recording")
            .prefetch_related(self.model.bylines_prefetch())
        )

    def for_card(self):
        """Lo que pinta la cuartilla de cada poema (`partials/_cuartilla.html`), traído con la
        lista: lo de la fila, con las firmas con `has_page`, como en la tarjeta de un texto."""
        return (
            self.with_book()
            .select_related("recording")
            .prefetch_related(self.model.bylines_prefetch(with_page=True))
        )


class Poem(SignedItem):
    """Poema de un integrante (obra propia del colectivo).

    A diferencia de Article.body (HTML saneado), el cuerpo se guarda como texto plano y
    la plantilla lo compone verso a verso con el filtro `versos`, que lo escapa: se
    preservan versos, sangrías y estrofas tal como se escribieron.

    Destacado: no tiene casilla propia. La portada enseña `SiteProfile.featured_poem`
    cuando no hay registros destacados.
    """

    # Cómo lo nombran quien lee y un libro, en singular y en plural, como a un texto
    # (`Article.piece_names`).
    piece_names = ("poema", "poemas")

    slug = models.SlugField(
        max_length=255,
        unique=True,
        verbose_name="dirección",
        error_messages={"unique": "Ya hay un poema con esta dirección."},
    )
    title = models.CharField(max_length=255, verbose_name="título")
    epigraph = models.TextField(
        blank=True, verbose_name="epígrafe", help_text="Epígrafe o dedicatoria (opcional)."
    )
    body = models.TextField(
        verbose_name="cuerpo",
        help_text="Texto plano: se preservan saltos de línea y sangrías.",
    )
    authors = models.ManyToManyField(
        "people.Contributor",
        through="content.PoemContributor",
        related_name="poems",
        verbose_name="autoría",
    )
    recording = models.ForeignKey(
        "media.Recording",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="poems",
        verbose_name="registro",
        help_text="Registro del poema leído por su autor/a (opcional).",
    )
    og_image = models.ForeignKey(
        "media.MediaAsset",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name="imagen para compartir",
    )
    seo_title = models.CharField(max_length=255, blank=True, verbose_name="título para buscadores")
    seo_description = models.CharField(
        max_length=320, blank=True, verbose_name="descripción para buscadores"
    )
    # El epígrafe lleva también la dedicatoria: un poema se encuentra por el nombre de a quien
    # está dedicado, con el peso del cuerpo.
    search_vector = models.GeneratedField(
        expression=search_vector(("title", "A"), ("epigraph", "D"), ("body", "D")),
        output_field=SearchVectorField(),
        db_persist=True,
        verbose_name="índice de búsqueda",
    )

    objects = PoemQuerySet.as_manager()

    class Meta(SignedItem.Meta):
        ordering = ["-published_at", "-created_at"]
        indexes = [
            GinIndex(fields=["search_vector"], name="poem_search_gin"),
            models.Index(fields=["status", "-published_at"], name="poem_status_pub_idx"),
        ]
        verbose_name = "poema"
        verbose_name_plural = "poemas"
        # Los dos pasos del flujo que no son de la autora (workflow.TRANSITIONS).
        permissions = [
            ("review_poem", "Puede revisar poemas"),
            ("publish_poem", "Puede publicar poemas"),
        ]

    def get_absolute_url(self):
        return reverse("content:poem_detail", args=[self.slug])

    def social_image(self):
        """La imagen para compartir el poema, si tiene una (ver `{% social_meta %}`)."""
        return self.og_image

    @property
    def published_recording(self):
        """El registro asociado, solo si está publicado.

        Uno sin publicar no llega a la ficha del poema, ni su audio ni su enlace, ni a la fila
        de los listados, y despublicarlo lo retira de los poemas que lo enlazan. Se filtra
        aquí, en la capa de datos, para que ninguna plantilla tenga que acordarse.
        """
        return self.recording if publishing.is_published(self.recording) else None


class PoemContributor(models.Model):
    """Puente Poema ↔ Colaborador. `position` = orden de firma (coautoría)."""

    poem = models.ForeignKey(Poem, on_delete=models.CASCADE, verbose_name="poema")
    # Una persona que firma algo no se borra: antes hay que reasignar sus poemas.
    contributor = models.ForeignKey(
        "people.Contributor", on_delete=models.PROTECT, verbose_name="colaborador"
    )
    position = models.PositiveSmallIntegerField(default=0, verbose_name="posición")

    class Meta:
        verbose_name = "autoría de poema"
        verbose_name_plural = "autorías de poema"
        ordering = ["position"]
        constraints = [
            models.UniqueConstraint(fields=["poem", "contributor"], name="uniq_poem_contributor")
        ]

    def __str__(self):
        return f"{self.contributor} firma «{self.poem}»"


# Las posiciones de un libro van de 10 en 10: entre dos piezas seguidas cabe otra sin mover las
# demás.
POSITION_STEP = 10


def reading_place(piece):
    """El lugar de una pieza en el orden de lectura de su libro: su posición y, a igual posición,
    su fecha de alta."""
    return (piece.position, piece.created_at)


class EditionQuerySet(EditorialItemQuerySet):
    def published(self):
        """El libro publicado, con su publicación del catálogo también publicada: la página del
        libro es la de su publicación."""
        return super().published().filter(publication__in=Publication.objects.published())

    def is_published(self, edition):
        # Sin otra consulta si el libro llega con su publicación (`select_related`).
        return super().is_published(edition) and publishing.is_published(edition.publication)


class Edition(EditorialItem):
    """Un libro del colectivo, para leerlo entero en el sitio: una publicación del catálogo con
    sus poemas y sus textos en orden.

    Es una pieza del flujo editorial, con estado, dueña, fecha, bitácora y notas. No repite lo que
    dice su publicación (el título, la cubierta, el año, la autoría): lo lee de ella, y su página
    es la de la publicación. Cada pieza nombra su libro (`edition`), su posición y, si la tiene,
    su parte; `reading_order()` las pone en orden.
    """

    publication = models.OneToOneField(
        Publication,
        # Una publicación con libro no se borra: el libro se quedaría sin título ni página.
        on_delete=models.PROTECT,
        related_name="edition",
        verbose_name="publicación",
        help_text="La publicación del catálogo que es este libro: de ella salen su título, su "
        "cubierta y su página.",
        error_messages={"unique": "Esa publicación ya tiene su libro."},
    )
    dedication = models.TextField(blank=True, verbose_name="dedicatoria")
    colophon = models.TextField(blank=True, verbose_name="colofón")

    objects = EditionQuerySet.as_manager()

    class Meta(EditorialItem.Meta):
        ordering = ["publication__title", "pk"]
        verbose_name = "libro"
        verbose_name_plural = "libros"
        # Los dos pasos del flujo que no son de la autora (workflow.TRANSITIONS).
        permissions = [
            ("review_edition", "Puede revisar libros"),
            ("publish_edition", "Puede publicar libros"),
        ]

    def __str__(self):
        return self.title

    @property
    def title(self):
        """El título del libro, que es el de su publicación: lo leen la bitácora y el panel."""
        return self.publication.title

    def get_absolute_url(self):
        return self.publication.get_absolute_url()

    # El ancla del índice en la página del libro: la pone su plantilla, y llevan a ella las
    # piezas del libro (`get_index_url`).
    INDEX_ANCHOR = "indice"

    def get_index_url(self):
        return f"{self.get_absolute_url()}#{self.INDEX_ANCHOR}"

    def reading_order(self, poems=None, articles=None):
        """Los poemas y los textos del libro juntos, en el orden en que se leen: por posición y, a
        igual posición, por fecha de alta. Cada pieza llega con su parte.

        Son dos consultas, una por tipo, sobre los QuerySets que reciba: el panel le pasa todas
        las piezas, y el sitio, las publicadas. Sin ellos, solo lo publicado."""
        if poems is None:
            poems = Poem.objects.published()
        if articles is None:
            articles = Article.objects.published()
        pieces = [
            *poems.filter(edition=self).select_related("part"),
            *articles.filter(edition=self).select_related("part"),
        ]
        return sorted(pieces, key=reading_place)

    def is_sample(self):
        """Si lo que se lee del libro es una muestra: alguna de sus piezas está sin publicar."""
        return any(
            model.objects.filter(edition=self).exclude(pk__in=model.objects.published()).exists()
            for model in (Poem, Article)
        )

    def next_place(self):
        """Dónde va una pieza que se añade al final del libro: la parte de la última pieza, esté
        como esté, y la posición que sigue a la suya. Una consulta por tipo, sin traer las piezas.
        """
        last = max(
            (
                row
                for model in (Poem, Article)
                if (
                    row := model.objects.filter(edition=self)
                    .order_by("-position", "-created_at")
                    .values_list("position", "created_at", "part")
                    .first()
                )
            ),
            key=lambda row: row[:2],
            default=None,
        )
        if last is None:
            return None, POSITION_STEP
        position, _, part = last
        return part, position + POSITION_STEP

    def proposed_byline(self):
        """La persona que firma, de entrada, una pieza nueva del libro: la de la cuenta de su
        dueña, si participa en la publicación. En una antología, se cambia en cada pieza."""
        if self.owner_id is None:
            return None
        return self.publication.participants.filter(user=self.owner_id).first()


class EditionEpigraph(models.Model):
    """Un epígrafe del libro: los que van antes de su primera pieza, en su orden."""

    edition = models.ForeignKey(
        Edition, on_delete=models.CASCADE, related_name="epigraphs", verbose_name="libro"
    )
    text = models.TextField(verbose_name="texto")
    source = models.CharField(
        max_length=255,
        blank=True,
        verbose_name="fuente",
        help_text="Quién lo escribió o de dónde sale (opcional).",
    )
    position = models.PositiveSmallIntegerField(default=0, verbose_name="posición")

    class Meta:
        ordering = ["position", "pk"]
        verbose_name = "epígrafe"
        verbose_name_plural = "epígrafes"

    def __str__(self):
        return Truncator(self.text).chars(60)


class EditionPart(models.Model):
    """Una parte del libro: el título bajo el que va cada tramo. No tiene posición propia: el orden
    lo dan sus piezas, así que un prólogo antes de la primera parte o unas notas tras la última
    van sin parte."""

    edition = models.ForeignKey(
        Edition, on_delete=models.CASCADE, related_name="parts", verbose_name="libro"
    )
    title = models.CharField(
        max_length=255,
        verbose_name="título",
        help_text="Como se lee en el índice del libro: «II», «Los bordes» o «II. Los bordes».",
    )
    epigraph = models.TextField(blank=True, verbose_name="epígrafe")
    epigraph_source = models.CharField(
        max_length=255, blank=True, verbose_name="fuente del epígrafe"
    )

    class Meta:
        ordering = ["pk"]
        verbose_name = "parte"
        verbose_name_plural = "partes"

    def __str__(self):
        """Con su libro delante, como se elige en la ficha de una pieza: «Nombre del libro — II»."""
        return f"{self.edition} — {self.title}"


class PublishStatus(models.TextChoices):
    DRAFT = "draft", "Borrador"
    PUBLISHED = publishing.PUBLISHED, "Publicado"


class Collection(publishing.WasPublishedModel):
    """Colección o antología: una agrupación curada de artículos y poemas.

    No es el dosier: así se llama el kit de prensa del colectivo.
    """

    slug = models.SlugField(
        max_length=255,
        unique=True,
        verbose_name="dirección",
        error_messages={"unique": "Ya hay una colección con esta dirección."},
    )
    title = models.CharField(max_length=255, verbose_name="título")
    description = models.TextField(blank=True, verbose_name="descripción")
    intro = models.TextField(blank=True, verbose_name="introducción")
    cover_image = models.ForeignKey(
        "media.MediaAsset",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name="cubierta",
    )
    status = models.CharField(
        max_length=20,
        choices=PublishStatus.choices,
        default=PublishStatus.DRAFT,
        verbose_name="estado",
    )
    published_at = models.DateTimeField(null=True, blank=True, verbose_name="fecha de publicación")
    articles = models.ManyToManyField(
        Article,
        through="content.CollectionArticle",
        related_name="collections",
        verbose_name="artículos",
    )
    poems = models.ManyToManyField(
        Poem,
        through="content.CollectionPoem",
        blank=True,
        related_name="collections",
        verbose_name="poemas",
    )

    objects = publishing.EditorialWasPublishedQuerySet.as_manager()

    class Meta:
        # Las que aún no tienen fecha, al final.
        ordering = [models.F("published_at").desc(nulls_last=True)]
        verbose_name = "colección"
        verbose_name_plural = "colecciones"

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        # Lo publicado lleva fecha: la del momento en que se publica, si no se dio otra.
        if publishing.is_published(self) and self.published_at is None:
            self.published_at = timezone.now()
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("content:collection_detail", args=[self.slug])


class CollectionArticle(models.Model):
    """Puente Colección ↔ Artículo. `position` = secuencia curada."""

    collection = models.ForeignKey(Collection, on_delete=models.CASCADE, verbose_name="colección")
    article = models.ForeignKey(Article, on_delete=models.CASCADE, verbose_name="artículo")
    position = models.PositiveSmallIntegerField(default=0, verbose_name="posición")

    class Meta:
        verbose_name = "artículo de la colección"
        verbose_name_plural = "artículos de la colección"
        ordering = ["position"]
        constraints = [
            models.UniqueConstraint(
                fields=["collection", "article"], name="uniq_collection_article"
            )
        ]

    def __str__(self):
        # En el panel, como en el sitio, una pieza de libro se nombra con su libro.
        return f"{self.position}. {self.article.title_with_book}"


class CollectionPoem(models.Model):
    """Puente Colección ↔ Poema. `position` comparte la secuencia curada con artículos."""

    collection = models.ForeignKey(Collection, on_delete=models.CASCADE, verbose_name="colección")
    poem = models.ForeignKey(Poem, on_delete=models.CASCADE, verbose_name="poema")
    position = models.PositiveSmallIntegerField(default=0, verbose_name="posición")

    class Meta:
        verbose_name = "poema de la colección"
        verbose_name_plural = "poemas de la colección"
        ordering = ["position"]
        constraints = [
            models.UniqueConstraint(fields=["collection", "poem"], name="uniq_collection_poem")
        ]

    def __str__(self):
        # En el panel, como en el sitio, una pieza de libro se nombra con su libro.
        return f"{self.position}. {self.poem.title_with_book}"


# Las páginas de sistema: el pie de todas las páginas y el consentimiento del boletín y de
# los envíos enlazan a ellas por su slug. Su texto se edita en el panel; su dirección y su
# estado, no. Son las que siembran las migraciones desde legal.py.
LEGAL_PAGES = tuple(legal.pages())


class Page(publishing.WasPublishedModel):
    """Página estática, como Quiénes somos o Bases, o una de las legales (LEGAL_PAGES)."""

    slug = models.SlugField(
        max_length=255,
        unique=True,
        verbose_name="dirección",
        error_messages={"unique": "Ya hay una página con esta dirección."},
    )
    title = models.CharField(max_length=255, verbose_name="título")
    body = models.TextField(verbose_name="cuerpo", help_text=AUTHORED_HTML_HELP)
    status = models.CharField(
        max_length=20,
        choices=PublishStatus.choices,
        default=PublishStatus.DRAFT,
        verbose_name="estado",
    )
    seo_title = models.CharField(max_length=255, blank=True, verbose_name="título para buscadores")
    seo_description = models.CharField(
        max_length=320, blank=True, verbose_name="descripción para buscadores"
    )

    objects = publishing.EditorialWasPublishedQuerySet.as_manager()

    class Meta:
        ordering = ["title"]
        verbose_name = "página"
        verbose_name_plural = "páginas"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("content:page_detail", args=[self.slug])

    def clean(self):
        """Una página legal no cambia de slug ni deja de estar publicada.

        Compara con lo guardado, no con lo que trae el formulario. El error no va a un
        campo: el panel enseña esos dos como solo lectura, y un error de campo que el
        formulario no tiene lo rompe.
        """
        super().clean()
        guardada = Page.objects.filter(pk=self.pk).values("slug").first() if self.pk else None
        if guardada and guardada["slug"] in LEGAL_PAGES:
            if self.slug != guardada["slug"] or not publishing.is_published(self):
                raise ValidationError(
                    "Es una página legal: el pie y los formularios enlazan a ella. Se puede "
                    "editar su texto, pero no cambiar su dirección ni despublicarla."
                )

    def save(self, *args, **kwargs):
        self.body = clean_html(self.body)
        super().save(*args, **kwargs)


class BodyImage(models.Model):
    """Una imagen de la biblioteca que muestra el cuerpo de una pieza. Cada guardado rehace las de
    su pieza desde el cuerpo (signals.py): así Recursos dice dónde se usa cada imagen y no deja
    borrar la que un cuerpo muestra, que quedaría rota."""

    image = models.ForeignKey(
        "media.MediaAsset", on_delete=models.PROTECT, related_name="+", verbose_name="imagen"
    )

    class Meta:
        abstract = True

    def __str__(self):
        return str(self.item)


class ArticleBodyImage(BodyImage):
    item = models.ForeignKey(
        Article, on_delete=models.CASCADE, related_name="body_images", verbose_name="artículo"
    )

    class Meta:
        verbose_name = "cuerpo de artículo"
        verbose_name_plural = "cuerpos de artículo"
        constraints = [
            models.UniqueConstraint(fields=["item", "image"], name="uniq_article_body_image")
        ]


class PageBodyImage(BodyImage):
    item = models.ForeignKey(
        Page, on_delete=models.CASCADE, related_name="body_images", verbose_name="página"
    )

    class Meta:
        verbose_name = "cuerpo de página"
        verbose_name_plural = "cuerpos de página"
        constraints = [
            models.UniqueConstraint(fields=["item", "image"], name="uniq_page_body_image")
        ]


class ImmutableLogError(Exception):
    """Un intento de cambiar o borrar una entrada de la bitácora editorial."""


class EditorialTransitionQuerySet(models.QuerySet):
    def for_item(self, item):
        """Las entradas de una pieza, también después de borrarla (con su pk de entonces)."""
        return self.filter(content_type=ContentType.objects.get_for_model(item), object_id=item.pk)


class EditorialTransition(models.Model):
    """Rastro inmutable de cada movimiento del flujo editorial (textos, poemas y libros).

    Enlace genérico (content_type + object_id) a cualquier pieza que herede de
    EditorialItem; `item` es el acceso directo al objeto. Guarda una copia del título de la
    pieza y del nombre de quien hizo el movimiento: la entrada sobrevive al borrado de la pieza
    (no hay relación inversa que la arrastre) y al de la cuenta, que solo deja vacío `actor`.
    Ni el modelo ni la base dejan modificarla o borrarla: un trigger de PostgreSQL lo impide
    también para `update()` y `delete()` sobre consultas (migración content 0017).
    """

    content_type = models.ForeignKey(
        ContentType, on_delete=models.CASCADE, related_name="+", verbose_name="tipo de pieza"
    )
    object_id = models.PositiveBigIntegerField(verbose_name="identificador de la pieza")
    item = GenericForeignKey("content_type", "object_id")
    # Con los estados de las piezas, el panel nombra cada uno como en el resto de sus fichas.
    from_status = models.CharField(
        "estado de origen", max_length=20, choices=EditorialStatus.choices
    )
    to_status = models.CharField(
        "estado de destino", max_length=20, choices=EditorialStatus.choices
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="editorial_transitions",
        verbose_name="actor",
    )
    actor_name = models.CharField("quién", max_length=150, blank=True)
    item_title = models.CharField("pieza", max_length=255, blank=True)
    note = models.TextField("nota", blank=True)
    created_at = models.DateTimeField("fecha", auto_now_add=True)

    objects = EditorialTransitionQuerySet.as_manager()

    class Meta:
        verbose_name = "transición editorial"
        verbose_name_plural = "transiciones editoriales"
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["content_type", "object_id"], name="edtransition_item_idx")]

    def __str__(self):
        return (
            f"{self.item_title}: {self.get_from_status_display()} → {self.get_to_status_display()}"
        )

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ImmutableLogError("La bitácora editorial no se modifica.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ImmutableLogError("La bitácora editorial no se borra.")


class EditorialNote(models.Model):
    """Discusión interna editor ↔ autor sobre una pieza, en el panel."""

    content_type = models.ForeignKey(
        ContentType, on_delete=models.CASCADE, related_name="+", verbose_name="tipo de pieza"
    )
    object_id = models.PositiveBigIntegerField(verbose_name="identificador de la pieza")
    item = GenericForeignKey("content_type", "object_id")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="autor",
    )
    body = models.TextField(verbose_name="nota")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="fecha")

    class Meta:
        verbose_name = "nota editorial"
        verbose_name_plural = "notas editoriales"
        ordering = ["created_at"]
        indexes = [models.Index(fields=["content_type", "object_id"], name="ednote_item_idx")]

    def __str__(self):
        # Las notas solo se escriben desde el panel, con la cuenta que entró: si no hay
        # autor, es que su cuenta se borró.
        author = self.author.get_username() if self.author else "una cuenta borrada"
        if self.created_at is None:
            return f"Nota de {author}"
        # El «Histórico» guarda este nombre sin idioma activo (`construct_change_message`), y la
        # fecha saldría en inglés: se escribe en el idioma del sitio.
        with translation.override(settings.LANGUAGE_CODE):
            day = date_format(timezone.localtime(self.created_at))
        return f"Nota de {author}, {day}"
