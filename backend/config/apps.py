"""El panel de Django, con el sitio de config/panel.py."""

from django.contrib.admin.apps import AdminConfig


class PanelAdminConfig(AdminConfig):
    """La app del panel de Django, que registra cada modelo en `PanelSite` y no en el sitio de
    Django."""

    default_site = "config.panel.PanelSite"
