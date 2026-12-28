from django.urls import translate_url
from django.utils.translation import get_language

from .cart import cart_count
from .models import SiteSettings


def site(request):
    path = request.get_full_path()
    return {
        "site": SiteSettings.load(),
        "lang": get_language() or "fr",
        "url_fr": translate_url(path, "fr"),
        "url_en": translate_url(path, "en"),
        "canonical": request.build_absolute_uri(request.path),
        "origin": f"{request.scheme}://{request.get_host()}",
        "cart_count": cart_count(request),
    }
