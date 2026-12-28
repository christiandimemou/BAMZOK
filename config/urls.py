from django.conf import settings
from django.conf.urls.i18n import i18n_patterns
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path, re_path, reverse_lazy
from django.views.generic import RedirectView
from django.views.static import serve

from portfolio.sitemaps import SITEMAPS
from portfolio.traduction import _
from portfolio.views import admin_language, robots, staff_document, stats

admin.site.site_header = _("Portfolio BAMZOK NTOL Cyprien")
admin.site.site_title = _("Gestion du portfolio")
admin.site.index_title = _("Que souhaitez-vous mettre à jour ?")
admin.site.site_url = reverse_lazy("home")  # « Voir le site » garde la langue

urlpatterns = [
    re_path(r"^admin/langue/(?P<code>fr|en)/$", admin_language, name="admin_language"),
    path("admin/statistiques/", stats, name="stats"),
    path("admin/documents/<path:path>", staff_document),
    path("admin/", admin.site.urls),
    # Ancienne adresse, conservée pour les favoris.
    path("gestion/", RedirectView.as_view(url="/admin/")),
    path("sitemap.xml", sitemap, {"sitemaps": SITEMAPS}, name="sitemap"),
    path("robots.txt", robots),
    # Trafic modeste : Django sert les médias publics lui-même. Un serveur web
    # placé devant (Nginx, PythonAnywhere) peut prendre /media/ en charge.
    re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT}),
]
urlpatterns += i18n_patterns(path("", include("portfolio.urls")), prefix_default_language=False)

handler404 = "portfolio.views.not_found"
