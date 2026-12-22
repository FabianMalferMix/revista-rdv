"""Borrado de los archivos al borrar o reemplazar la fila.

Django NO borra el archivo del disco al borrar la fila ni al reemplazar el valor de un
`FileField`: sin este módulo, borrar un envío desde el panel dejaría su adjunto en
`private_media` (y en cada respaldo posterior), y una petición de supresión de datos no se
cumpliría de verdad.

Se usan señales en vez de sobrescribir `delete()` porque `QuerySet.delete()` (borrado
masivo desde el admin) no pasa por el método del modelo, pero sí emite `post_delete`
por cada instancia.

Nada se borra antes de que la transacción confirme el cambio (`transaction.on_commit`): si
el guardado o el borrado se deshacen —un disco lleno al escribir el archivo nuevo, una
excepción en el resto del `save()`—, la fila vuelve a apuntar a su archivo, y el archivo
sigue en el disco. Al reemplazar, el nombre viejo se anota en `pre_save` y se programa su
borrado en `post_save`, cuando el archivo nuevo ya está escrito y la fila, actualizada.

Un archivo que el almacenamiento no deja borrar se anota, y la purga semanal lo vuelve a intentar
(config/undeleted_files.py).
"""

import logging
from functools import partial

from django.db import transaction
from django.db.models.signals import post_delete, post_save, pre_delete, pre_save

from config import undeleted_files
from config.uncommitted_files import note_saving

logger = logging.getLogger(__name__)
# Donde `pre_save` deja, en la instancia, los archivos que reemplaza el guardado en curso, y
# `pre_delete`, los que se van con la fila.
_REPLACED = "_filecleanup_replaced"
_DELETED = "_filecleanup_deleted"


def _borrar(storage, names, label, field_name, pk):
    for name in names:
        try:
            storage.delete(name)
        except Exception as exc:  # noqa: BLE001 - nunca debe impedir el borrado de la fila
            next_step = undeleted_files.record(f"{label}.{field_name}", name)
            logger.error(
                "No se pudo borrar un archivo de %s pk=%s, en la carpeta %s: %s. %s",
                label,
                pk,
                undeleted_files.folder(name),
                undeleted_files.cause(exc),
                next_step,
                extra={"event": "media.file_not_deleted"},
            )


def _delete_on_commit(storage, names, instance, field_name, using):
    """Borra los archivos cuando confirme la transacción en curso; si se deshace, no."""
    names = [name for name in names if name]
    if names:
        transaction.on_commit(
            partial(_borrar, storage, names, instance._meta.label, field_name, instance.pk),
            using=using,
        )


def _nombres(instance, field_name):
    """El archivo del campo y, si el modelo los declara, sus derivados."""
    fieldfile = getattr(instance, field_name, None)
    if not fieldfile or not fieldfile.name:
        return []
    nombres = [fieldfile.name]
    derivados = getattr(instance, "derivative_names", None)
    if callable(derivados):
        nombres += list(derivados())
    return nombres


def _antes_de_borrar(field_name):
    def handler(sender, instance, **kwargs):
        # Los derivados registrados se leen de la base: la instancia que se borra puede ser
        # anterior a la tarea que los registró.
        if not callable(getattr(instance, "derivative_names", None)) or not instance.pk:
            return
        stored = sender._base_manager.filter(pk=instance.pk).first()
        if stored is not None:
            instance.__dict__.setdefault(_DELETED, {})[field_name] = _nombres(stored, field_name)

    return handler


def _al_borrar(field_name):
    def handler(sender, instance, using, **kwargs):
        fieldfile = getattr(instance, field_name, None)
        if not fieldfile:
            return
        names = instance.__dict__.get(_DELETED, {}).pop(field_name, None)
        if names is None:
            names = _nombres(instance, field_name)
        _delete_on_commit(fieldfile.storage, names, instance, field_name, using)

    return handler


def _al_reemplazar(field_name):
    def handler(sender, instance, update_fields=None, **kwargs):
        # Lo que anotó un guardado anterior que falló antes de su post_save ya no vale.
        instance.__dict__.setdefault(_REPLACED, {}).pop(field_name, None)
        # `_state.adding` y no solo `instance.pk`: hay modelos que fijan la clave antes de
        # existir en la base (`SiteProfile` fuerza pk=1 por ser un singleton), y con la
        # comprobación por pk cada alta haría un SELECT inútil.
        if instance._state.adding or not instance.pk:
            return  # alta: no hay archivo previo
        if update_fields is not None and field_name not in update_fields:
            return  # este guardado no escribe el campo
        try:
            anterior = sender.objects.get(pk=instance.pk)
        except sender.DoesNotExist:
            return
        viejo = getattr(anterior, field_name, None)
        nuevo = getattr(instance, field_name, None)
        if not viejo or not viejo.name:
            return
        if viejo.name == (nuevo.name if nuevo else None):
            return  # mismo archivo: no tocar
        instance.__dict__[_REPLACED][field_name] = (viejo.storage, _nombres(anterior, field_name))

    return handler


def _after_replace(field_name):
    def handler(sender, instance, using, **kwargs):
        replaced = instance.__dict__.get(_REPLACED, {}).pop(field_name, None)
        if replaced is not None:
            _delete_on_commit(*replaced, instance, field_name, using)

    return handler


# Los campos de archivo que no se limpian solos, con su motivo. Hoy ninguno: todo campo de
# archivo de las apps del proyecto se lleva su archivo con la fila.
EXEMPT = {}


def register_all():
    """Conecta el borrado para todos los campos de archivo de las apps del proyecto, salvo los
    de EXEMPT. Lo llama MediaConfig.ready(): un campo nuevo queda cubierto sin registrarlo a
    mano. Un adjunto privado que quedara en el disco incumpliría una petición de supresión."""
    from django.apps import apps
    from django.db.models import FileField

    for model in apps.get_models():
        if not model.__module__.startswith("apps."):
            continue
        names = [
            field.name
            for field in model._meta.fields
            if isinstance(field, FileField) and f"{model._meta.label}.{field.name}" not in EXEMPT
        ]
        if names:
            register(model, *names)


def register(model, *field_names):
    """Conecta el borrado de archivos para los campos indicados de `model`, y anota cada fila suya
    que una petición va a guardar: si el guardado se deshace, config/uncommitted_files.py sabe así
    de qué campo es cada archivo que escribió."""
    etiqueta = f"{model._meta.app_label}.{model._meta.model_name}"
    pre_save.connect(
        note_saving, sender=model, weak=False, dispatch_uid=f"filecleanup:saving:{etiqueta}"
    )
    for field_name in field_names:
        pre_delete.connect(
            _antes_de_borrar(field_name),
            sender=model,
            weak=False,
            dispatch_uid=f"filecleanup:before-delete:{etiqueta}:{field_name}",
        )
        post_delete.connect(
            _al_borrar(field_name),
            sender=model,
            weak=False,
            dispatch_uid=f"filecleanup:delete:{etiqueta}:{field_name}",
        )
        pre_save.connect(
            _al_reemplazar(field_name),
            sender=model,
            weak=False,
            dispatch_uid=f"filecleanup:replace:{etiqueta}:{field_name}",
        )
        post_save.connect(
            _after_replace(field_name),
            sender=model,
            weak=False,
            dispatch_uid=f"filecleanup:replaced:{etiqueta}:{field_name}",
        )
