from django.contrib import admin

from config.panel import PanelWordingMixin
from config.publishing import FrozenSlugAdminMixin

from .models import Event, EventPhoto, Milestone


class EventPhotoInline(admin.TabularInline):
    model = EventPhoto
    extra = 1
    autocomplete_fields = ["asset"]


@admin.register(Event)
class EventAdmin(FrozenSlugAdminMixin, PanelWordingMixin, admin.ModelAdmin):
    list_display = ["title", "type", "starts_at", "city", "published"]
    list_filter = ["published", "type", "is_external"]
    search_fields = ["title", "venue_name", "city", "description"]
    prepopulated_fields = {"slug": ("title",)}
    autocomplete_fields = ["poster"]
    filter_horizontal = ["participants"]
    date_hierarchy = "starts_at"
    inlines = [EventPhotoInline]


@admin.register(Milestone)
class MilestoneAdmin(PanelWordingMixin, admin.ModelAdmin):
    list_display = ["year", "title"]
    search_fields = ["title"]
