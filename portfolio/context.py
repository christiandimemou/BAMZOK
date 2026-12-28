from django.urls import reverse, translate_url
from django.utils.http import urlencode
from django.utils.translation import get_language

from .cart import cart_count
from .models import SiteSettings


def site(request):
    path = request.get_full_path()
    if request.path.startswith("/admin/"):  # adresses communes aux deux langues
        urls = {code: f"{reverse('admin_language', args=[code])}?{urlencode({'next': path})}" for code in ("fr", "en")}
    else:
        urls = {code: translate_url(path, code) for code in ("fr", "en")}
    return {
        "site": SiteSettings.load(),
        "lang": get_language() or "fr",
        "url_fr": urls["fr"],
        "url_en": urls["en"],
        "canonical": request.build_absolute_uri(request.path),
        "origin": f"{request.scheme}://{request.get_host()}",
        "cart_count": cart_count(request),
    }
