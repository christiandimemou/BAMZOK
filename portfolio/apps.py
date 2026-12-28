from django.apps import AppConfig

from .traduction import _


class PortfolioConfig(AppConfig):
    name = "portfolio"
    verbose_name = _("Contenu du portfolio")
