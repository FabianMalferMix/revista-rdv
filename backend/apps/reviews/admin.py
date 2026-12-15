from django.contrib import admin

from config.panel import PanelWordingMixin
from config.publishing import FrozenSlugAdminMixin, ViewOnSiteIfVisibleMixin

from .models import BookAuthor, Publisher, Work


@admin.register(Publisher)
class PublisherAdmin(
    ViewOnSiteIfVisibleMixin, FrozenSlugAdminMixin, PanelWordingMixin, admin.ModelAdmin
):
    list_display = ["name", "country"]
    search_fields = ["name"]
    prepopulated_fields = {"slug": ("name",)}


@admin.register(BookAuthor)
class BookAuthorAdmin(
    ViewOnSiteIfVisibleMixin, FrozenSlugAdminMixin, PanelWordingMixin, admin.ModelAdmin
):
    list_display = ["name"]
    search_fields = ["name"]
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Work)
class WorkAdmin(
    ViewOnSiteIfVisibleMixin, FrozenSlugAdminMixin, PanelWordingMixin, admin.ModelAdmin
):
    list_display = ["title", "kind", "publisher", "publication_year", "publicacion"]
    list_filter = ["kind"]
    search_fields = ["title", "isbn"]
    prepopulated_fields = {"slug": ("title",)}
    autocomplete_fields = ["publisher", "cover_image", "publicacion"]
    filter_horizontal = ["authors"]
