import json
import secrets
import uuid
from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.core.cache import cache
from django.core.mail import EmailMessage
from django.db import IntegrityError, transaction
from django.db.models import Count
from django.http import FileResponse, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone, translation
from django.utils.html import strip_tags
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.safestring import mark_safe
from django.views.decorators.http import require_POST
from django.views.static import serve

from .cart import cart_lines, set_quantity
from .cv_pdf import build_cv
from .forms import AppointmentForm, ClientLoginForm, ContactForm, OrderForm, pick
from .middleware import client_ip, remember_language
from .models import (Article, Book, ClientDocument, MediaItem, Milestone, Order, OrderItem, PageView, Project,
                     Question, Reference, Sector, Service, SiteAuthor, SiteSettings, Skill, Testimonial, open_slots)


def throttled(request, scope, limit=8, seconds=600):
    """Limite simple par adresse, pour freiner les envois automatiques."""
    key = f"throttle:{scope}:{client_ip(request)}"
    cache.add(key, 0, seconds)
    try:
        return cache.incr(key) > limit
    except ValueError:
        return False


def too_many():
    return pick("Trop d'envois en peu de temps. Réessayez dans quelques minutes.",
                "Too many submissions. Please try again in a few minutes.")


def notify(subject, body, reply_to=""):
    """Prévient par e-mail. Un échec d'envoi ne fait jamais perdre la demande, déjà en base."""
    recipient = SiteSettings.load().email
    if recipient:
        EmailMessage(" ".join(subject.split()), body, to=[recipient],
                     reply_to=[reply_to] if reply_to else None).send(fail_silently=True)


def home(request):
    return render(request, "portfolio/home.html", {
        "projects": Project.objects.live()[:4], "books": Book.objects.live()[:3],
        "services": Service.objects.live()[:4], "sectors": Sector.objects.live(), "articles": Article.objects.live()[:3],
        "testimonials": Testimonial.objects.live(), "references": Reference.objects.live(),
    })


def about(request):
    return render(request, "portfolio/about.html", {
        "milestones": Milestone.objects.live(), "skills": Skill.objects.live(),
        "sectors": Sector.objects.live(), "references": Reference.objects.live()})


def cv(request):
    return render(request, "portfolio/cv.html", {
        "milestones": Milestone.objects.live(), "skills": Skill.objects.live(),
        "projects": Project.objects.live(), "books": Book.objects.live()})


def cv_download(request):
    """Le CV déposé dans les réglages, sinon un PDF composé depuis le contenu du site."""
    site = SiteSettings.load()
    if site.cv_file and site.cv_file.storage.exists(site.cv_file.name):
        content = site.cv_file.open("rb")
    else:
        content = build_cv()
    return FileResponse(content, as_attachment=True, filename=f"CV {site.full_name}.pdf", content_type="application/pdf")


def credits(request):
    return render(request, "portfolio/credits.html", {
        "photos": [(p.tr("title"), p) for p in Project.objects.live().exclude(cover="").exclude(credit="")]
        + [(s.tr("name"), s) for s in Sector.objects.live().exclude(image="").exclude(credit="")]})


def projects(request):
    items = Project.objects.live()
    used = set(items.values_list("category", flat=True))
    index = 1 if pick(0, 1) else 0
    categories = [(k, (label, Project.CATEGORIES_EN[k])[index]) for k, label in Project.CATEGORIES if k in used]
    return render(request, "portfolio/projects.html", {"projects": items, "categories": categories})


def project(request, slug):
    item = get_object_or_404(Project.objects.live(), slug=slug)
    return render(request, "portfolio/project.html", {
        "project": item, "media": item.media.live(), "others": Project.objects.live().exclude(pk=item.pk)[:2]})


def books(request):
    return render(request, "portfolio/books.html", {"books": Book.objects.live()})


def book(request, slug):
    return render(request, "portfolio/book.html", {"book": get_object_or_404(Book.objects.live(), slug=slug)})


def services(request):
    return render(request, "portfolio/services.html", {"services": Service.objects.live()})


def articles(request):
    return render(request, "portfolio/articles.html", {"articles": Article.objects.live()})


def article(request, slug):
    item = get_object_or_404(Article.objects.live(), slug=slug)
    return render(request, "portfolio/article.html", {
        "article": item, "others": Article.objects.live().exclude(pk=item.pk)[:2]})


def media(request):
    return render(request, "portfolio/media.html", {"media": MediaItem.objects.live()})


def faq(request):
    rank = {key: i for i, (key, _) in enumerate(Question.CATEGORIES)}
    questions = sorted(Question.objects.live(), key=lambda q: rank.get(q.category, len(rank)))
    schema = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q.tr("question"),
         "acceptedAnswer": {"@type": "Answer", "text": strip_tags(q.tr("answer"))}} for q in questions]}
    return render(request, "portfolio/faq.html", {
        "questions": questions,
        # « < » échappé : un texte saisi ne peut pas refermer la balise script.
        "schema": mark_safe(json.dumps(schema, ensure_ascii=False).replace("<", "\\u003c"))})


def legal(request):
    return render(request, "portfolio/legal.html", {"authors": SiteAuthor.objects.live()})


def terms(request):
    return render(request, "portfolio/terms.html")


def privacy(request):
    return render(request, "portfolio/privacy.html")


def contact(request):
    form = ContactForm(request.POST or None, initial={"subject": request.GET.get("sujet", "")[:200]})
    if request.method == "POST":
        done = pick("Merci, votre message est bien arrivé.", "Thank you, your message has been received.")
        if form.is_spam:
            messages.success(request, done)
            return redirect("contact")
        if form.is_valid():
            if throttled(request, "contact"):
                messages.error(request, too_many())
            else:
                item = form.save()
                notify(f"Portfolio : {item.subject}",
                       f"De : {item.name} <{item.email}>\nTéléphone : {item.phone or 'non indiqué'}\n\n{item.message}",
                       item.email)
                messages.success(request, done)
                return redirect("contact")
    return render(request, "portfolio/contact.html", {"form": form})


def booking(request):
    days = open_slots()
    form = AppointmentForm(request.POST or None)
    chosen = request.POST.get("slot", "")
    slot_error = ""
    if request.method == "POST":
        done = pick("Votre demande est enregistrée. M. BAMZOK vous confirmera le rendez-vous.",
                    "Your request has been recorded. Mr BAMZOK will confirm the appointment.")
        if form.is_spam:
            messages.success(request, done)
            return redirect("booking")
        slot = next((s for _, slots in days for s in slots if s.isoformat() == chosen), None)
        if not slot:
            slot_error = pick("Choisissez un créneau disponible.", "Please choose an available slot.")
        if form.is_valid() and slot:
            if throttled(request, "booking"):
                messages.error(request, too_many())
            else:
                item = form.save(commit=False)
                item.start = slot
                try:
                    with transaction.atomic():
                        item.save()
                except IntegrityError:
                    slot_error = pick("Ce créneau vient d'être pris. Choisissez-en un autre.",
                                      "This slot has just been taken. Please choose another.")
                    days = open_slots()
                else:
                    notify("Portfolio : demande de rendez-vous",
                           f"{item}\n{item.email} / {item.phone}\nObjet : {item.topic}", item.email)
                    messages.success(request, done)
                    return redirect("booking")
    return render(request, "portfolio/booking.html",
                  {"form": form, "days": days, "chosen": chosen, "slot_error": slot_error})


def cart(request):
    lines, total = cart_lines(request)
    return render(request, "portfolio/cart.html", {"lines": lines, "total": total})


@require_POST
def cart_update(request, pk):
    item = get_object_or_404(Book.objects.live(), pk=pk)
    try:
        quantity = int(request.POST.get("quantity", 1))
    except ValueError:
        quantity = 1
    if quantity > 0 and not item.buyable:
        messages.error(request, pick("Cet ouvrage n'est pas en vente pour le moment.", "This book is not on sale yet."))
        return redirect(item)
    if request.POST.get("add"):
        quantity += request.session.get("cart", {}).get(str(pk), 0)
    set_quantity(request, item, quantity)
    return redirect("cart")


def checkout(request):
    lines, total = cart_lines(request)
    if not lines:
        return redirect("cart")
    form = OrderForm(request.POST or None, site=SiteSettings.load())
    if request.method == "POST" and not form.is_spam and form.is_valid():
        if throttled(request, "order"):
            messages.error(request, too_many())
        else:
            with transaction.atomic():
                item = form.save(commit=False)
                item.token = uuid.uuid4()
                item.reference = f"BNC-{timezone.localdate():%y%m}-{secrets.token_hex(3).upper()}"
                item.save()
                OrderItem.objects.bulk_create([
                    OrderItem(order=item, book=line["book"], price=line["book"].price, quantity=line["quantity"])
                    for line in lines])
            request.session["cart"] = {}
            detail = "\n".join(f"{line['quantity']} x {line['book']}" for line in lines)
            with translation.override("fr"):
                payment = str(item.get_payment_display())
            notify(f"Portfolio : commande {item.reference}",
                   f"{item.name} / {item.phone} / {item.email}\nLivraison : {item.address}\n"
                   f"Paiement : {payment}\n\n{detail}\nTotal : {total} FCFA", item.email)
            return redirect("order", token=item.token)
    return render(request, "portfolio/checkout.html", {"form": form, "lines": lines, "total": total})


def order(request, token):
    item = get_object_or_404(Order, token=token)
    if request.method == "POST" and item.status == "new" and item.payment != "cash":
        number = request.POST.get("transaction", "").strip()[:60]
        if number:
            item.transaction = number
            item.save(update_fields=["transaction"])
            notify(f"Portfolio : paiement déclaré pour {item.reference}",
                   f"Transaction : {number}\nÀ vérifier sur le compte Mobile Money.")
            messages.success(request, pick("Merci. Le paiement sera vérifié avant l'envoi.",
                                           "Thank you. The payment will be checked before dispatch."))
        return redirect("order", token=token)
    return render(request, "portfolio/order.html", {"order": item})


class ClientLogin(LoginView):
    template_name = "portfolio/client_login.html"
    authentication_form = ClientLoginForm
    redirect_authenticated_user = True

    def get_context_data(self, **kwargs):
        # LoginView définit son propre « site », qui masquerait les réglages du portfolio.
        return {**super().get_context_data(**kwargs), "site": SiteSettings.load()}

    def post(self, request, *args, **kwargs):
        if throttled(request, "login", limit=10):
            messages.error(request, too_many())
            return redirect("client_login")
        return super().post(request, *args, **kwargs)


@login_required
def client_space(request):
    return render(request, "portfolio/client_space.html", {"documents": request.user.documents.all()})


@login_required
def client_document(request, pk):
    item = get_object_or_404(ClientDocument, pk=pk, client=request.user)
    return FileResponse(item.file.open("rb"), as_attachment=True)


@staff_member_required
def staff_document(request, path):
    return serve(request, path, document_root=settings.PRIVATE_ROOT)


def admin_language(request, code):
    """Boutons FR | EN de l'administration : retour sur la même page, dans l'autre langue."""
    target = request.GET.get("next", "")
    if not url_has_allowed_host_and_scheme(target, {request.get_host()}, require_https=request.is_secure()):
        target = reverse("admin:index")
    response = redirect(target)
    remember_language(response, code)
    return response


@staff_member_required
def stats(request):
    today = timezone.localdate()
    start = today - timedelta(days=29)
    views = PageView.objects.filter(day__gte=start)
    per_day = {r["day"]: r for r in views.values("day").annotate(n=Count("id"), v=Count("visitor", distinct=True))}
    days = [{"day": d, "n": per_day.get(d, {}).get("n", 0), "v": per_day.get(d, {}).get("v", 0)}
            for d in (start + timedelta(days=i) for i in range(30))]
    peak = max(d["n"] for d in days) or 1
    for d in days:
        d["height"] = round(d["n"] * 100 / peak, 1)
    total = sum(d["n"] for d in days)
    return render(request, "portfolio/stats.html", {
        "days": days, "peak": peak, "total": total, "visitors": sum(d["v"] for d in days),
        "mobile": round(views.filter(mobile=True).count() * 100 / total) if total else 0,
        "pages": views.values("path").annotate(n=Count("id")).order_by("-n")[:10],
        "sources": views.exclude(source="").values("source").annotate(n=Count("id")).order_by("-n")[:10],
    })


def robots(request):
    return HttpResponse("User-agent: *\nDisallow: /admin/\nDisallow: /espace-client/\nDisallow: /commande/\n"
                        f"Disallow: /panier/\nSitemap: {request.build_absolute_uri(reverse('sitemap'))}\n",
                        content_type="text/plain")


def not_found(request, exception):
    return render(request, "portfolio/404.html", status=404)
