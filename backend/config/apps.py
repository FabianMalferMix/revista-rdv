"""Las apps de config/: el panel de Django, con el sitio de config/panel.py, y config misma, que
avisa al arrancar de lo que los ajustes no pueden decir mientras se importan."""

import logging

from django.apps import AppConfig
from django.conf import settings
from django.contrib.admin.apps import AdminConfig


class PanelAdminConfig(AdminConfig):
    """La app del panel de Django, que registra cada modelo en `PanelSite` y no en el sitio de
    Django."""

    default_site = "config.panel.PanelSite"


class StartupConfig(AppConfig):
    """config, como app, sin modelos que creen tablas (los de config/models.py son abstractos).

    Su `ready()` corre una vez por proceso, cuando Django ya configuró el log: lo que avisa sale
    con su código y en el formato del proceso (JSON en producción), también en el worker, en beat,
    en el release y en cada `manage.py`. Mientras se importan los ajustes, el log todavía no está
    configurado, y un aviso saldría como texto suelto, sin su código."""

    name = "config"
    verbose_name = "Configuración del sitio"

    def ready(self):
        weakened = settings.WEAKENED_DEFENSES
        if weakened:
            logging.getLogger("config.envguard").warning(
                "Arranca con defensas apagadas (DJANGO_ALLOW_WEAKENED): %s",
                ", ".join(weakened),
                extra={"event": "envguard.weakened"},
            )
