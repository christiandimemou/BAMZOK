import hashlib
from urllib.parse import urlparse

from django.conf import settings
from django.utils import timezone

from .models import PageView

BOTS = ("bot", "crawl", "spider", "slurp", "facebookexternalhit", "headlesschrome", "python-", "curl")


class PageViewMiddleware:
    """Compte les pages vues sans cookie ni adresse IP enregistrée."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if self.should_count(request, response):
            self.record(request)
        return response

    @staticmethod
    def should_count(request, response):
        agent = request.META.get("HTTP_USER_AGENT", "").lower()
        private = ("/admin", "/espace-client", "/en/espace-client", "/commande", "/en/commande")
        return (request.method == "GET" and response.status_code == 200
                and response.get("Content-Type", "").startswith("text/html")
                and not request.path.startswith(private)
                and request.META.get("HTTP_DNT") != "1"
                and agent and not any(b in agent for b in BOTS)
                and not request.user.is_staff)

    @staticmethod
    def record(request):
        day = timezone.localdate()
        agent = request.META.get("HTTP_USER_AGENT", "")
        # L'empreinte change chaque jour : impossible de suivre une personne dans le temps.
        raw = f"{settings.SECRET_KEY}|{day}|{request.META.get('REMOTE_ADDR')}|{agent}"
        source = urlparse(request.META.get("HTTP_REFERER", "")).hostname or ""
        if source == request.get_host().split(":")[0]:
            source = ""
        PageView.objects.create(day=day, path=request.path[:300], source=source[:120],
                                visitor=hashlib.sha256(raw.encode()).hexdigest()[:32],
                                mobile="mobi" in agent.lower())
