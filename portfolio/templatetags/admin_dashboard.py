"""Tableau de bord de l'administration, limité aux droits de la personne connectée."""
from django import template
from django.contrib import admin
from django.urls import reverse
from django.utils import timezone

from portfolio.models import Appointment, Book, ContactMessage, MediaItem, Milestone, Order, PageView, Reference, SiteSettings

register = template.Library()

GROUPS = [
    ("Présentation", ["portfolio.sitesettings", "portfolio.milestone", "portfolio.skill", "portfolio.testimonial",
                      "portfolio.reference"]),
    ("Contenus", ["portfolio.book", "portfolio.project", "portfolio.sector", "portfolio.mediaitem", "portfolio.article",
                  "portfolio.service"]),
    ("Demandes reçues", ["portfolio.contactmessage", "portfolio.appointment", "portfolio.order",
                         "portfolio.availability"]),
    ("Clients et accès", ["portfolio.clientdocument", "auth.user", "auth.group"]),
]


def link(name, *args):
    return reverse(f"admin:{name}", args=args)


@register.simple_tag(takes_context=True)
def dashboard(context):
    request = context["request"]
    models = {f"{m._meta.app_label}.{m._meta.model_name}": a for m, a in admin.site._registry.items()
              if a.has_view_permission(request)}
    groups = []
    for title, names in GROUPS:
        items = []
        for name in names:
            if name in models:
                meta, slug = models[name].model._meta, name.replace(".", "_")
                items.append({"label": str(meta.verbose_name_plural).capitalize(), "url": link(f"{slug}_changelist"),
                              "add": link(f"{slug}_add") if models[name].has_add_permission(request) else ""})
        if items:
            groups.append({"title": title, "items": items})

    counts = [
        ("portfolio.contactmessage", "Messages à traiter", ContactMessage.objects.filter(handled=False), "handled__exact=0"),
        ("portfolio.appointment", "Rendez-vous à confirmer", Appointment.objects.filter(status="pending"), "status__exact=pending"),
        ("portfolio.order", "Nouvelles commandes", Order.objects.filter(status="new"), "status__exact=new"),
    ]
    cards = [{"label": label, "n": query.count(), "url": link(name.replace(".", "_") + "_changelist") + "?" + params}
             for name, label, query, params in counts if name in models]
    cards.append({"label": "Pages vues aujourd'hui", "url": reverse("stats"),
                  "n": PageView.objects.filter(day=timezone.localdate()).count()})

    todo = []
    if "portfolio.sitesettings" in models:
        site, url = SiteSettings.load(), link("portfolio_sitesettings_change", 1)
        for field, label in (("portrait", "Ajouter la photo de M. BAMZOK"), ("cv_file", "Déposer le CV en PDF"),
                             ("email", "Indiquer l'e-mail de contact"), ("whatsapp", "Indiquer le numéro WhatsApp")):
            if not getattr(site, field):
                todo.append((label, url))
        if not site.socials:
            todo.append(("Ajouter les réseaux sociaux", url))
    if "portfolio.milestone" in models and Milestone.objects.live().filter(period="").exists():
        todo.append(("Préciser les dates du parcours", link("portfolio_milestone_changelist")))
    if "portfolio.reference" in models and Reference.objects.live().filter(logo="").exists():
        todo.append(("Ajouter les images des institutions", link("portfolio_reference_changelist")))
    if "portfolio.book" in models and Book.objects.live().filter(price=None).exists():
        todo.append(("Fixer le prix des ouvrages", link("portfolio_book_changelist")))
    if "portfolio.mediaitem" in models and not MediaItem.objects.exists():
        todo.append(("Ajouter des photos et des vidéos", link("portfolio_mediaitem_add")))
    return {"groups": groups, "counts": cards, "todo": todo,
            "messages": ContactMessage.objects.all()[:5] if "portfolio.contactmessage" in models else []}
