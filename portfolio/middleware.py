import hashlib
from urllib.parse import urlparse

from django.conf import settings
from django.utils import timezone, translation

from .models import PageView

BOTS = ("bot", "crawl", "spider", "slurp", "facebookexternalhit", "headless", "python-", "curl")


LANGUAGE_COOKIE = "langue"


def client_ip(request):
    return request.META.get(settings.CLIENT_IP_HEADER) or request.META.get("REMOTE_ADDR", "")


def remember_language(response, code):
    response.set_cookie(LANGUAGE_COOKIE, code, max_age=365 * 86400, httponly=True, samesite="Lax",
                        secure=settings.SESSION_COOKIE_SECURE)


class AdminLanguageMiddleware:
    """L'administration suit la langue du site : la dernière version consultée, française ou anglaise."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        chosen = request.COOKIES.get(LANGUAGE_COOKIE)
        if request.path.startswith("/admin/"):
            translation.activate("en" if chosen == "en" else "fr")
            request.LANGUAGE_CODE = translation.get_language()
            response = self.get_response(request)
            response["Content-Language"] = request.LANGUAGE_CODE
            return response
        response = self.get_response(request)
        page = (request.method == "GET" and response.status_code == 200
                and response.get("Content-Type", "").startswith("text/html"))
        # Pas de cookie pour qui ne consulte que la version française.
        if page and request.LANGUAGE_CODE != (chosen or "fr"):
            remember_language(response, request.LANGUAGE_CODE)
        return response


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
        raw = f"{settings.SECRET_KEY}|{day}|{client_ip(request)}|{agent}"
        source = urlparse(request.META.get("HTTP_REFERER", "")).hostname or ""
        if source == request.get_host().split(":")[0]:
            source = ""
        PageView.objects.create(day=day, path=request.path[:300], source=source[:120],
                                visitor=hashlib.sha256(raw.encode()).hexdigest()[:32],
                                mobile="mobi" in agent.lower())
