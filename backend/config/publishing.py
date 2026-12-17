"""«Publicado», definido en un solo lugar: lo que el sitio puede enseñar.

Hay dos familias. Lo que tiene un `status` se ve solo en «publicado»: los artículos y los poemas,
con su flujo editorial, y las colecciones y las páginas, con dos estados. Lo que tiene una casilla
se ve cuando está marcada: los registros, las actividades, las publicaciones y las menciones de
prensa, en `published`, y los aliados, en `active`.

Cada modelo monta su QuerySet como manager (`objects = ….as_manager()`), así que el filtro vale
también desde las relaciones (`member.events.published()`). Dentro de una consulta sobre otro
modelo se usa como subconsulta: `article__in=Article.objects.published()`. De una pieza ya
cargada, `is_published(pieza)` responde lo mismo sin otra consulta: lo usan las relaciones hacia
algo publicable (el registro de un poema, el evento de un registro) y lo que se hace al publicar.
Fuera de estos QuerySets no se escribe a mano ni el filtro ni esa pregunta, y
tests/config/test_published_querysets.py lo vigila.

Las fichas piden su pieza con `piece_for`: a quien puede verla en el panel le sirven también lo
que no está publicado, como vista previa. La página de una publicación con libro la ve también
quien ve el libro.

Lo que se publicó alguna vez, aunque hoy no se vea, lo da `ever_published()`: en el panel, su
dirección no cambia (FrozenSlugAdminMixin). Los textos y los poemas lo leen en su bitácora
editorial; lo demás que tiene dirección guarda una marca al publicarse (`WasPublishedModel`).
"""

from django.contrib import admin
from django.contrib.admin.exceptions import NotRegistered
from django.db import models
from django.http import Http404

# El valor de «publicado» de los dos enumerados de estado (EditorialStatus y PublishStatus).
PUBLISHED = "published"


class EditorialQuerySet(models.QuerySet):
    """Lo que se publica por su estado."""

    def published(self):
        return self.filter(status=PUBLISHED)

    def is_published(self, piece):
        return piece.status == PUBLISHED


class PublishableQuerySet(models.QuerySet):
    """Lo que se publica con una casilla."""

    # El campo de la casilla: `published`, salvo en los aliados.
    published_field = "published"

    def published(self):
        return self.filter(**{self.published_field: True})

    def is_published(self, piece):
        return bool(getattr(piece, self.published_field))


class WasPublishedQuerySet(models.QuerySet):
    """El QuerySet de lo que guarda la marca de `WasPublishedModel`: va delante del de su
    familia, que da `published()`."""

    def ever_published(self):
        """Lo publicado y lo que se publicó alguna vez. Lo publicado entra aunque no tenga la
        marca: una fila escrita sin `save()` (`update()`, `loaddata`) no la lleva."""
        return self.published() | self.filter(was_published=True)


class EditorialWasPublishedQuerySet(WasPublishedQuerySet, EditorialQuerySet):
    """Lo que se publica por su estado y guarda si se publicó alguna vez."""


class PublishableWasPublishedQuerySet(WasPublishedQuerySet, PublishableQuerySet):
    """Lo que se publica con una casilla y guarda si se publicó alguna vez."""


class WasPublishedModel(models.Model):
    """La marca de lo que se publicó alguna vez: se pone al guardarlo publicado y no se quita al
    despublicarlo. La llevan las piezas con dirección propia que no tienen bitácora editorial;
    su QuerySet es uno de los dos de arriba. Como las fechas de TimestampedModel, un `update()`
    no la pone, y un `save(update_fields=…)` solo si la nombra."""

    was_published = models.BooleanField("se publicó alguna vez", default=False, editable=False)

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if is_published(self):
            self.was_published = True
        super().save(*args, **kwargs)


def is_published(piece):
    """Si una pieza ya cargada está publicada, con la regla del QuerySet de su modelo: lo mismo
    que buscarla en `published()`, sin otra consulta. Lo que no existe (None) no lo está."""
    return piece is not None and type(piece)._default_manager.is_published(piece)


def piece_for(request, queryset, *, preview_through=None, **lookup):
    """La pieza de una ficha pública: la publicada o, para quien puede verla en el panel, también
    la que no lo está (la vista previa del equipo). Devuelve (pieza, es_vista_previa), y 404 si
    no hay ninguna que esta persona pueda ver.

    `preview_through`, si se da, saca de la pieza otra que también abre su vista previa: la página
    de una publicación es la de su libro, y quien ve el libro en el panel ve también la página,
    aunque no vea el catálogo."""
    piece = queryset.published().filter(**lookup).first()
    if piece is not None:
        return piece, False
    piece = queryset.filter(**lookup).first()
    if piece is None:
        raise Http404
    if not can_preview(request, piece) and not (
        preview_through is not None and can_preview(request, preview_through(piece))
    ):
        raise Http404
    return piece, True


def can_preview(request, piece):
    """Quien es del equipo y ve esta pieza en el panel: con el permiso de verla y dentro de lo que
    el panel le enseña (una autora, solo lo suyo). Lo que no existe (None) no se ve."""
    user = request.user
    if piece is None or not (user.is_active and user.is_staff):
        return False
    try:
        model_admin = admin.site.get_model_admin(type(piece))
    except NotRegistered:
        return False
    return (
        model_admin.has_view_permission(request, piece)
        and model_admin.get_queryset(request).filter(pk=piece.pk).exists()
    )


def marked_as_preview(response, preview):
    """La vista previa no se indexa ni se guarda en ninguna caché compartida."""
    if preview:
        response["Cache-Control"] = "private, no-store"
        response["X-Robots-Tag"] = "noindex"
    return response


class ViewOnSiteIfVisibleMixin:
    """«Ver en el sitio» solo cuando la ficha existe, para lo que no tiene vista previa: una obra,
    una editorial o una autora de obra tienen ficha mientras algo publicado las respalda, y una
    persona si es integrante o firma algo publicado. El criterio es el de sus vistas públicas,
    `visible()`; sin ficha, el botón llevaría a un 404."""

    def view_on_site(self, obj):
        if type(obj).objects.visible().filter(pk=obj.pk).exists():
            return obj.get_absolute_url()
        return None


class FrozenSlugAdminMixin:
    """En el panel, la dirección (slug) de lo que ya se publicó es de solo lectura.

    Cambiarla dejaría en 404 los enlaces difundidos (prensa, dossiers, redes), porque las
    fichas no guardan direcciones anteriores. Lo que se publica con un estado o una casilla
    la congela al publicarse la primera vez, y sigue congelada si después se despublica o se
    archiva: al volver a publicarse, los enlaces de entonces vuelven a servir. Lo demás
    (secciones, etiquetas, personas, obras), en cuanto existe, porque su ficha puede estar
    enlazada desde cualquier pieza publicada.

    Con la dirección se congelan los demás campos de `frozen_fields`, los que cada ficha declara
    porque también deciden dónde se lee lo publicado: el libro de un poema o de un texto, y la
    publicación de un libro.
    """

    frozen_fields = ("slug",)

    def slug_is_frozen(self, obj):
        if obj is None or obj.pk is None:
            return False
        queryset = type(obj)._default_manager.all()
        if isinstance(queryset, (EditorialQuerySet, PublishableQuerySet)):
            return queryset.ever_published().filter(pk=obj.pk).exists()
        return True

    def get_readonly_fields(self, request, obj=None):
        fields = list(super().get_readonly_fields(request, obj))
        if self.slug_is_frozen(obj):
            fields += [name for name in self.frozen_fields if name not in fields]
        return fields

    def get_prepopulated_fields(self, request, obj=None):
        # Un campo de solo lectura no está en el formulario: dejarlo en prepopulated_fields
        # rompería la ficha de cambio.
        if self.slug_is_frozen(obj):
            return {}
        return super().get_prepopulated_fields(request, obj)

    def get_fields(self, request, obj=None):
        # Sin `fields` ni `fieldsets`, Django pone los campos de solo lectura al final del
        # formulario. Un campo congelado conserva el sitio que tiene mientras se edita.
        fields = list(super().get_fields(request, obj))
        if not self.slug_is_frozen(obj):
            return fields
        editable_order = list(super().get_fields(request, None))
        for name in self.frozen_fields:
            if name not in fields or name not in editable_order:
                continue
            fields.remove(name)
            position = editable_order.index(name)
            previous = editable_order[position - 1] if position else None
            fields.insert(fields.index(previous) + 1 if previous in fields else 0, name)
        return fields
