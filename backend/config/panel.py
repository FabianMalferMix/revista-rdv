"""El panel de Django, como el resto del panel: lo que dice y lo que deja ver de las cuentas.

Django arma algunos textos del panel con el nombre interno de un campo, con una mayúscula a
media frase o en masculino. `PanelWordingMixin`, en cada ModelAdmin del panel, los dice con los
rótulos de cada modelo:

- un dato repetido entre las filas de un inline se nombra por el rótulo de su campo, y no se
  nombra la pieza a la que pertenecen todas las filas;
- «Agregar … adicional» lleva el nombre del modelo en minúscula, como va a media frase;
- bajo un selector doble (`filter_horizontal`) no sale la ayuda de mantener presionado
  «Control», que es de la lista de selección múltiple;
- los avisos, las confirmaciones de borrar, la acción de borrar de la lista, lo que dice una
  lista al marcar todas sus filas y el «Histórico» concuerdan con el género y el número del
  modelo que nombran, y el contador de lo marcado va sin género (config/panel_agreement.py).

`account_name` nombra una cuenta de solo lectura sin enlazarla, y `moved_message` dice cuántas
piezas cambiaron de estado.

Las cuentas solo las ve quien las administra. Aun así, `PanelSite` deja que quien llena en una
ficha el campo de una cuenta la busque por su nombre de usuario. `AccountColumnsMixin` le quita a
quien solo lee un modelo las columnas de la lista que nombran una cuenta.

tests/config/test_panel.py y tests/config/test_panel_agreement.py lo vigilan.
"""

import json

from django.contrib import admin
from django.contrib.admin import helpers
from django.contrib.admin.exceptions import NotRegistered
from django.contrib.admin.views.autocomplete import AutocompleteJsonView
from django.contrib.admin.widgets import FilteredSelectMultiple
from django.contrib.auth import get_user_model
from django.template.response import TemplateResponse
from django.utils.text import get_text_list
from django.utils.translation import gettext

from config.panel_agreement import (
    delete_selected_action,
    delete_selected_wording,
    delete_wording,
    history_message,
    panel_message,
    selection_wording,
)


class PanelAutocompleteView(AutocompleteJsonView):
    """La búsqueda de los campos con autocompletado.

    Django solo deja buscar a quien puede ver el modelo que se busca, y las cuentas solo las ve
    quien las administra. Pero una ficha puede pedir una cuenta: el dueño de un texto o de un
    poema, la cuenta de una persona del colectivo. Quien llena ese campo en la ficha busca la
    cuenta por su nombre de usuario, y solo por él: ni por su nombre ni por su correo.
    """

    def has_perm(self, request, obj=None):
        return super().has_perm(request, obj) or self.fills_an_account_field(request)

    def fills_an_account_field(self, request):
        """Si el campo es una cuenta con autocompletado y la ficha se lo deja llenar a quien
        busca: la ficha que arma el panel para esa persona trae el campo."""
        if self.source_field.remote_field.model is not get_user_model():
            return False
        try:
            source_admin = self.admin_site.get_model_admin(self.source_field.model)
        except NotRegistered:
            return False
        if not (
            source_admin.has_add_permission(request) or source_admin.has_change_permission(request)
        ):
            return False
        name = self.source_field.name
        return (
            name in source_admin.get_autocomplete_fields(request)
            and name in source_admin.get_form(request).base_fields
        )

    def get_queryset(self):
        if super().has_perm(self.request):
            return super().get_queryset()
        accounts = self.model_admin.get_queryset(self.request).complex_filter(
            self.source_field.get_limit_choices_to()
        )
        username = get_user_model().USERNAME_FIELD
        return accounts.filter(**{f"{username}__icontains": self.term.strip()})


class PanelSite(admin.AdminSite):
    """El sitio del panel: el de Django, con la búsqueda de `PanelAutocompleteView`."""

    def autocomplete_view(self, request):
        return PanelAutocompleteView.as_view(admin_site=self)(request)


class AccountColumnsMixin:
    """Las columnas de la lista que nombran una cuenta (`account_columns`), solo para quien
    gestiona el modelo. A quien solo lo lee, la lista le enumeraría los nombres de usuario del
    equipo."""

    account_columns = ()

    def get_list_display(self, request):
        list_display = super().get_list_display(request)
        if self.has_change_permission(request):
            return list_display
        return [column for column in list_display if column not in self.account_columns]


class LabeledDuplicatesFormSetMixin:
    """El aviso de un dato repetido entre las filas de un inline, con el rótulo de cada campo.
    La relación con la pieza no se nombra: es la misma en todas las filas."""

    def get_unique_error_message(self, unique_check):
        own_key = getattr(getattr(self, "fk", None), "name", None)
        labels = [
            str(self.model._meta.get_field(name).verbose_name)
            for name in unique_check
            if name != own_key
        ]
        return gettext("Please correct the duplicate data for %(field)s.") % {
            "field": get_text_list(labels, gettext("and"))
        }


class InlineAdminFormSet(helpers.InlineAdminFormSet):
    """El inline que arma Django, con el nombre del modelo en «Agregar … adicional» tal como se
    escribe: Django le pone mayúscula inicial aunque vaya a media frase."""

    def inline_formset_data(self):
        data = json.loads(super().inline_formset_data())
        data["options"]["addText"] = gettext("Add another %(verbose_name)s") % {
            "verbose_name": self.opts.verbose_name
        }
        return json.dumps(data)


class PanelWordingMixin:
    """Los textos del panel que arma Django, con los rótulos de cada modelo y concordados con su
    género y su número."""

    def get_formsets_with_inlines(self, request, obj=None):
        for formset, inline in super().get_formsets_with_inlines(request, obj):
            yield type(formset.__name__, (LabeledDuplicatesFormSetMixin, formset), {}), inline

    def get_inline_formsets(self, request, formsets, inline_instances, obj=None):
        inline_admin_formsets = super().get_inline_formsets(
            request, formsets, inline_instances, obj
        )
        # Django no deja elegir la clase con la que arma cada inline: se cambia la de cada uno.
        for inline_admin_formset in inline_admin_formsets:
            inline_admin_formset.__class__ = InlineAdminFormSet
        return inline_admin_formsets

    def formfield_for_manytomany(self, db_field, request, **kwargs):
        formfield = super().formfield_for_manytomany(db_field, request, **kwargs)
        if formfield is not None and isinstance(formfield.widget, FilteredSelectMultiple):
            formfield.help_text = kwargs.get("help_text", db_field.help_text)
        return formfield

    def message_user(self, request, message, *args, **kwargs):
        super().message_user(request, panel_message(self.opts, message), *args, **kwargs)

    def render_delete_form(self, request, context):
        wording = delete_wording(self.opts, context["object"])
        cannot = context["perms_lacking"] or context["protected"]
        context["title"] = wording["cannot_title" if cannot else "title"]
        context["wording"] = wording
        return super().render_delete_form(request, context)

    def changelist_view(self, request, extra_context=None):
        response = super().changelist_view(request, extra_context)
        # Solo la lista lleva contador: no la página que abre una acción, como la confirmación
        # de borrar.
        if isinstance(response, TemplateResponse) and "selection_note" in response.context_data:
            changelist = response.context_data["cl"]
            response.context_data.update(
                selection_wording(self.opts, len(changelist.result_list), changelist.result_count)
            )
        return response

    def get_actions(self, request):
        actions = super().get_actions(request)
        if "delete_selected" in actions:
            delete_selected, name, _description = actions["delete_selected"]
            actions[name] = (_worded(delete_selected), name, delete_selected_action(self.opts))
        return actions

    def history_view(self, request, object_id, extra_context=None):
        response = super().history_view(request, object_id, extra_context)
        if isinstance(response, TemplateResponse):
            # La plantilla pinta `get_change_message()` de cada entrada, que devuelve tal cual un
            # texto que no es una lista en JSON: se le da ya dicho. No se guarda.
            page = response.context_data["action_list"]
            page.object_list = list(page.object_list)
            for entry in page.object_list:
                entry.change_message = history_message(entry.change_message)
        return response


def _worded(delete_selected):
    """La acción de borrar de la lista, con las frases de su confirmación concordadas con el
    modelo y con cuántas filas se marcaron."""

    def delete_selected_worded(model_admin, request, queryset):
        response = delete_selected(model_admin, request, queryset)
        # Solo la confirmación es una página: después de borrar, la acción no devuelve nada.
        if isinstance(response, TemplateResponse):
            context = response.context_data
            wording = delete_selected_wording(model_admin.opts, len(context["queryset"]))
            cannot = context["perms_lacking"] or context["protected"]
            context["title"] = wording["cannot_title" if cannot else "title"]
            context["wording"] = wording
        return response

    return delete_selected_worded


def account_name(model, field_name):
    """Para `readonly_fields`: la cuenta de `field_name`, por su nombre de usuario y sin enlace.
    Django enlaza un campo de solo lectura a la ficha de la cuenta, que solo abre quien
    administra las cuentas."""

    @admin.display(description=model._meta.get_field(field_name).verbose_name)
    def name(model_admin, obj):
        account = getattr(obj, field_name)
        return account.get_username() if account else model_admin.get_empty_value_display()

    return name


def moved_message(model, count, label):
    """Cuántas piezas pasaron al estado `label`, con el nombre del modelo en su número:
    «1 artículo pasó a «Publicado».», «3 envíos pasaron a «Aceptado».»."""
    if count == 1:
        return f"1 {model._meta.verbose_name} pasó a «{label}»."
    return f"{count} {model._meta.verbose_name_plural} pasaron a «{label}»."
