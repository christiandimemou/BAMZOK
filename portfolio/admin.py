from django.contrib import admin
from django.utils.html import format_html

from . import models as m
from .traduction import _


@admin.register(m.SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    fieldsets = [
        (_("Photo de M. BAMZOK"), {"fields": ["portrait_preview", "portrait"],
                                "description": _("Affichée sur la page À propos et sur l'accueil.")}),
        (_("Présentation"), {"fields": ["full_name", "headline", "headline_en", "intro", "intro_en"]}),
        (_("Page À propos"), {"fields": ["bio", "bio_en", "facts", "facts_en", "approach", "approach_en", "goals", "goals_en"]}),
        (_("Documents à télécharger"), {"fields": ["cv_file", "brochure"]}),
        (_("Coordonnées"), {"fields": ["email", "phone", "whatsapp", "address"]}),
        (_("Réseaux sociaux"), {"fields": ["linkedin", "facebook", "youtube", "twitter"]}),
        (_("Paiement Mobile Money"), {"fields": ["payment_name", "orange_money", "mtn_momo"]}),
        (_("Mentions légales"), {"fields": ["host"]}),
    ]

    readonly_fields = ["portrait_preview"]

    @admin.display(description=_("photo actuelle"))
    def portrait_preview(self, obj):
        if not (obj and obj.portrait):
            return _("Aucune photo pour le moment.")
        return format_html('<img src="{}" alt="" class="apercu portrait">', obj.portrait.url)

    def has_add_permission(self, request):
        return not m.SiteSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


def thumbnail(field):
    @admin.display(description=_("aperçu"))
    def show(self, obj):
        image = getattr(obj, field)
        return format_html('<img src="{}" alt="" class="apercu">', image.url) if image else _("Aucune photo")
    return show


class OrderedAdmin(admin.ModelAdmin):
    list_display = ["__str__", "order", "published"]
    list_editable = ["order", "published"]


admin.site.register([m.Milestone, m.Skill, m.Service, m.Testimonial], OrderedAdmin)


@admin.register(m.Reference)
class ReferenceAdmin(OrderedAdmin):
    # L'image se change directement dans la liste, pour toutes les institutions à la fois.
    list_display = ["name", "preview", "logo", "order", "published"]
    list_editable = ["logo", "order", "published"]
    fields = ["name", "full_name", "full_name_en", "preview", "logo", "url", "order", "published"]
    readonly_fields = ["preview"]

    @admin.display(description=_("aperçu"))
    def preview(self, obj):
        return format_html('<img src="{}" alt="" class="apercu logo">', obj.logo.url) if obj and obj.logo else _("Aucune image")


@admin.register(m.Question)
class QuestionAdmin(OrderedAdmin):
    list_display = ["question", "category", "order", "published"]
    list_filter = ["category"]
    search_fields = ["question", "answer"]


@admin.register(m.SiteAuthor)
class SiteAuthorAdmin(OrderedAdmin):
    """Visible et modifiable uniquement par un super administrateur, quels que soient les droits accordés aux autres."""
    list_display = ["name", "url", "order", "published"]
    list_editable = ["url", "order", "published"]
    fields = ["name", "url", "order", "published"]

    def _superuser(self, request, obj=None):
        return request.user.is_active and request.user.is_superuser

    has_module_permission = has_view_permission = has_add_permission = _superuser
    has_change_permission = has_delete_permission = _superuser


class MediaInline(admin.TabularInline):
    model = m.MediaItem
    fields = ["kind", "title", "image", "file", "youtube_id", "order"]
    extra = 0


@admin.register(m.Project)
class ProjectAdmin(OrderedAdmin):
    list_display = ["title", "preview", "category", "ongoing", "order", "published"]
    preview = thumbnail("cover")
    list_filter = ["category", "ongoing"]
    prepopulated_fields = {"slug": ["title"]}
    inlines = [MediaInline]


@admin.register(m.Book)
class BookAdmin(OrderedAdmin):
    preview = thumbnail("cover")
    list_display = ["title", "preview", "price", "available", "order", "published"]
    list_editable = ["price", "available", "order", "published"]
    prepopulated_fields = {"slug": ["title"]}


@admin.register(m.Sector)
class SectorAdmin(OrderedAdmin):
    list_display = ["name", "preview", "order", "published"]
    preview = thumbnail("image")


@admin.register(m.MediaItem)
class MediaAdmin(OrderedAdmin):
    list_display = ["title", "kind", "project", "order", "published"]
    list_filter = ["kind"]


@admin.register(m.Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ["title", "date", "published"]
    list_editable = ["published"]
    search_fields = ["title", "body"]
    prepopulated_fields = {"slug": ["title"]}


@admin.register(m.ContactMessage)
class MessageAdmin(admin.ModelAdmin):
    list_display = ["name", "subject", "email", "created", "handled"]
    list_editable = ["handled"]
    list_filter = ["handled"]
    readonly_fields = ["created"]


@admin.register(m.Availability)
class AvailabilityAdmin(admin.ModelAdmin):
    list_display = ["weekday", "start", "end", "minutes"]


@admin.register(m.Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ["start", "name", "phone", "topic", "status"]
    list_editable = ["status"]
    list_filter = ["status"]


class ItemInline(admin.TabularInline):
    model = m.OrderItem
    extra = 0


@admin.register(m.Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ["reference", "name", "phone", "total", "payment", "transaction", "status", "created"]
    list_editable = ["status"]
    list_filter = ["status", "payment"]
    readonly_fields = ["reference", "total", "created"]
    inlines = [ItemInline]

    def has_add_permission(self, request):
        return False  # Les commandes naissent dans la boutique, avec leur référence.


@admin.register(m.ClientDocument)
class ClientDocumentAdmin(admin.ModelAdmin):
    list_display = ["title", "client", "created"]
    list_filter = ["client"]
    autocomplete_fields = ["client"]
