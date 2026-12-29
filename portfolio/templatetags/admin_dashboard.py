"""Tableau de bord de l'administration, limité aux droits de la personne connectée."""
from django import template
from django.contrib import admin
from django.urls import reverse
from django.utils import timezone

from portfolio.models import Appointment, Book, ContactMessage, MediaItem, Milestone, Order, PageView, Reference, SiteAuthor, SiteSettings

from portfolio.traduction import _

register = template.Library()

GROUPS = [
    (_("Présentation"), ["portfolio.sitesettings", "portfolio.milestone", "portfolio.skill", "portfolio.testimonial",
                      "portfolio.reference"]),
    (_("Contenus"), ["portfolio.book", "portfolio.project", "portfolio.sector", "portfolio.mediaitem", "portfolio.article",
                  "portfolio.service", "portfolio.question"]),
    (_("Demandes reçues"), ["portfolio.contactmessage", "portfolio.appointment", "portfolio.order",
                         "portfolio.availability"]),
    (_("Clients et accès"), ["portfolio.clientdocument", "auth.user", "auth.group", "portfolio.siteauthor"]),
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
        ("portfolio.contactmessage", _("Messages à traiter"), ContactMessage.objects.filter(handled=False), "handled__exact=0"),
        ("portfolio.appointment", _("Rendez-vous à confirmer"), Appointment.objects.filter(status="pending"), "status__exact=pending"),
        ("portfolio.order", _("Nouvelles commandes"), Order.objects.filter(status="new"), "status__exact=new"),
    ]
    cards = [{"label": label, "n": query.count(), "url": link(name.replace(".", "_") + "_changelist") + "?" + params}
             for name, label, query, params in counts if name in models]
    cards.append({"label": _("Pages vues aujourd'hui"), "url": reverse("stats"),
                  "n": PageView.objects.filter(day=timezone.localdate()).count()})

    todo = []
    if "portfolio.sitesettings" in models:
        site, url = SiteSettings.load(), link("portfolio_sitesettings_change", 1)
        for field, label in (("portrait", _("Ajouter la photo de M. BAMZOK")), ("cv_file", _("Déposer le CV en PDF")),
                             ("email", _("Indiquer l'e-mail de contact")), ("whatsapp", _("Indiquer le numéro WhatsApp")),
                             ("host", _("Indiquer l'hébergeur du site"))):
            if not getattr(site, field):
                todo.append((label, f"{url}#id_{field}"))
        if not site.socials:
            todo.append((_("Ajouter les réseaux sociaux"), url))
    if "portfolio.milestone" in models and Milestone.objects.live().filter(period="").exists():
        todo.append((_("Préciser les dates du parcours"), link("portfolio_milestone_changelist")))
    if "portfolio.reference" in models and Reference.objects.live().filter(logo="").exists():
        todo.append((_("Ajouter les images des institutions"), link("portfolio_reference_changelist")))
    if "portfolio.book" in models and Book.objects.live().filter(price=None).exists():
        todo.append((_("Fixer le prix des ouvrages"), link("portfolio_book_changelist")))
    if "portfolio.mediaitem" in models and not MediaItem.objects.exists():
        todo.append((_("Ajouter des photos et des vidéos"), link("portfolio_mediaitem_add")))
    if "portfolio.siteauthor" in models and SiteAuthor.objects.live().filter(url="").exists():
        todo.append((_("Ajouter les liens des concepteurs du site"), link("portfolio_siteauthor_changelist")))
    return {"groups": groups, "counts": cards, "todo": todo,
            "messages": ContactMessage.objects.all()[:5] if "portfolio.contactmessage" in models else []}
