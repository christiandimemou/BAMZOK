import os
import re
from datetime import datetime, timedelta
from io import BytesIO
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.files.storage import FileSystemStorage
from django.core.validators import FileExtensionValidator, MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import get_language
from PIL import Image, ImageOps

PDF = FileExtensionValidator(["pdf"])
EN_HELP = "Facultatif : le texte français s'affiche si ce champ est vide."


class PrivateStorage(FileSystemStorage):
    """Fichiers hors de /media/. Le dossier est lu à chaque accès, pour que les tests puissent le remplacer."""
    base_url = "/admin/documents/"

    @property
    def base_location(self):
        return settings.PRIVATE_ROOT

    @property
    def location(self):
        return os.path.abspath(self.base_location)


def private_storage():
    return PrivateStorage()


def en(field_class=models.CharField, **kw):
    """Variante anglaise, toujours facultative, d'un champ de texte."""
    return field_class("en anglais", blank=True, help_text=EN_HELP, **kw)


def fine(text):
    """Espaces insécables de la typographie française : « mot », question ?"""
    return re.sub(r" (?=[»:;?!])|(?<=«) ", "\u00a0", text)


class Bilingual:
    def tr(self, name):
        value = getattr(self, f"{name}_en", "") if get_language() == "en" else ""
        return value or fine(getattr(self, name))


class Published(models.QuerySet):
    def live(self):
        return self.filter(published=True)


def web_photo(upload, size=1400):
    """Photo de téléphone vers un JPEG léger, dans le bon sens et sans données de localisation."""
    with Image.open(upload) as source:
        image = ImageOps.exif_transpose(source).convert("RGB")
    image.thumbnail((size, size))
    out = BytesIO()
    image.save(out, "JPEG", quality=85, optimize=True)
    return ContentFile(out.getvalue(), name="portrait.jpg")


def web_logo(upload, size=600):
    """Logo allégé, proportions et transparence conservées."""
    with Image.open(upload) as source:
        image = ImageOps.exif_transpose(source).convert("RGBA")
    image.thumbnail((size, size))
    out = BytesIO()
    image.save(out, "PNG", optimize=True)
    return ContentFile(out.getvalue(), name=f"{Path(upload.name).stem}.png")


class SiteSettings(Bilingual, models.Model):
    full_name = models.CharField("nom affiché", max_length=120, default="BAMZOK NTOL Cyprien")
    headline = models.CharField("accroche", max_length=200)
    headline_en = en(max_length=200)
    intro = models.TextField("introduction")
    intro_en = en(models.TextField)
    bio = models.TextField("biographie (page À propos)", blank=True)
    bio_en = en(models.TextField)
    facts = models.TextField("en bref", blank=True, help_text="Une information par ligne, sous la forme « Libellé : valeur ».")
    facts_en = en(models.TextField)
    approach = models.TextField("façon de travailler", blank=True)
    approach_en = en(models.TextField)
    goals = models.TextField("objectifs", blank=True, help_text="Un objectif par ligne.")
    goals_en = en(models.TextField)
    portrait = models.ImageField("photo professionnelle", upload_to="site/", blank=True,
                                 help_text="Une photo en hauteur, visage bien visible. Elle est redressée et allégée automatiquement.")
    cv_file = models.FileField("CV (PDF)", upload_to="site/", blank=True, validators=[PDF],
                               help_text="Sans fichier, le site propose un CV imprimable créé à partir du parcours.")
    brochure = models.FileField("plaquette (PDF)", upload_to="site/", blank=True, validators=[PDF])
    email = models.EmailField("e-mail", blank=True, help_text="Reçoit aussi les messages, commandes et rendez-vous.")
    phone = models.CharField("téléphone", max_length=30, blank=True)
    whatsapp = models.CharField("WhatsApp", max_length=30, blank=True, help_text="Avec l'indicatif, ex. 237 6XX XX XX XX")
    address = models.CharField("adresse", max_length=200, blank=True)
    facebook = models.URLField(blank=True)
    linkedin = models.URLField("LinkedIn", blank=True)
    youtube = models.URLField("YouTube", blank=True)
    twitter = models.URLField("X (Twitter)", blank=True)
    payment_name = models.CharField("nom du compte Mobile Money", max_length=120, blank=True)
    orange_money = models.CharField("numéro Orange Money", max_length=30, blank=True)
    mtn_momo = models.CharField("numéro MTN MoMo", max_length=30, blank=True)

    class Meta:
        verbose_name = verbose_name_plural = "réglages du site"

    def __str__(self):
        return "Réglages du site"

    def save(self, *args, **kwargs):
        self.pk = 1
        if self.portrait and not self.portrait._committed:
            self.portrait = web_photo(self.portrait)
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        return cls.objects.filter(pk=1).first() or cls(pk=1)

    @property
    def whatsapp_url(self):
        digits = "".join(c for c in self.whatsapp if c.isdigit())
        return f"https://wa.me/{digits}" if digits else ""

    @property
    def fact_list(self):
        pairs = (line.split(":", 1) for line in self.tr("facts").splitlines() if ":" in line)
        return [(label.strip(), value.strip()) for label, value in pairs]

    @property
    def goal_list(self):
        return [line.strip() for line in self.tr("goals").splitlines() if line.strip()]

    @property
    def socials(self):
        pairs = (("LinkedIn", self.linkedin), ("Facebook", self.facebook),
                 ("YouTube", self.youtube), ("X", self.twitter))
        return [(name, url) for name, url in pairs if url]


class Ordered(Bilingual, models.Model):
    order = models.PositiveSmallIntegerField("ordre", default=0)
    published = models.BooleanField("publié", default=True)
    objects = Published.as_manager()

    class Meta:
        abstract = True
        ordering = ["order", "pk"]


class Milestone(Ordered):
    period = models.CharField("période", max_length=60, blank=True, help_text="Ex. 1998 à 2004, ou Depuis 2011")
    period_en = en(max_length=60)
    title = models.CharField("titre", max_length=160)
    title_en = en(max_length=160)
    organisation = models.CharField("organisation", max_length=200, blank=True)
    organisation_en = en(max_length=200)
    description = models.TextField(blank=True)
    description_en = en(models.TextField)
    current = models.BooleanField("fonction actuelle", default=False)

    class Meta(Ordered.Meta):
        verbose_name = "étape du parcours"
        verbose_name_plural = "parcours"

    def __str__(self):
        return self.title


class Skill(Ordered):
    name = models.CharField("compétence", max_length=120)
    name_en = en(max_length=120)
    description = models.CharField(max_length=300, blank=True)
    description_en = en(max_length=300)

    class Meta(Ordered.Meta):
        verbose_name = "compétence"

    def __str__(self):
        return self.name


CREDIT_HELP = "Auteur, lieu et licence, si la photo n'est pas la vôtre."


class Sector(Ordered):
    name = models.CharField("filière", max_length=80)
    name_en = en(max_length=80)
    description = models.CharField(max_length=250)
    description_en = en(max_length=250)
    image = models.ImageField("photo", upload_to="filieres/", blank=True)
    focus = models.PositiveSmallIntegerField("cadrage horizontal (%)", default=50, validators=[MaxValueValidator(100)],
                                             help_text="0 garde la gauche de la photo, 100 la droite.")
    credit = models.CharField("crédit photo", max_length=200, blank=True, help_text=CREDIT_HELP)
    credit_url = models.URLField("lien du crédit", max_length=400, blank=True)

    class Meta(Ordered.Meta):
        verbose_name = "filière"

    def __str__(self):
        return self.name


class Project(Ordered):
    CATEGORIES = [("programme", "Programme"), ("institution", "Institution"), ("terrain", "Terrain")]
    CATEGORIES_EN = {"programme": "Programme", "institution": "Institution", "terrain": "Field"}
    ART = [("kermesse", "Kermesse"), ("pepiniere", "Pépinière"), ("marche", "Approvisionnement"), ("foret", "Forêt de l'Est")]

    title = models.CharField("titre", max_length=200)
    title_en = en(max_length=200)
    slug = models.SlugField(unique=True)
    category = models.CharField("catégorie", max_length=20, choices=CATEGORIES)
    ongoing = models.BooleanField("en cours", default=False)
    summary = models.TextField("résumé")
    summary_en = en(models.TextField)
    context = models.TextField("contexte", blank=True)
    context_en = en(models.TextField)
    role = models.TextField("rôle", blank=True)
    role_en = en(models.TextField)
    method = models.TextField("méthode", blank=True)
    method_en = en(models.TextField)
    result = models.TextField("résultat", blank=True)
    result_en = en(models.TextField)
    art = models.CharField("illustration", max_length=20, choices=ART, default="pepiniere",
                           help_text="Affichée tant qu'aucune photo n'est ajoutée.")
    cover = models.ImageField("photo principale", upload_to="projets/", blank=True)
    credit = models.CharField("crédit photo", max_length=200, blank=True, help_text=CREDIT_HELP)
    credit_url = models.URLField("lien du crédit", max_length=400, blank=True)
    logo = models.ImageField(upload_to="projets/", blank=True)
    document = models.FileField("document (PDF)", upload_to="projets/", blank=True, validators=[PDF])

    class Meta(Ordered.Meta):
        verbose_name = "réalisation"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("project", args=[self.slug])

    @property
    def art_template(self):
        return f"portfolio/art/{self.art}.html"

    @property
    def category_label(self):
        return self.CATEGORIES_EN[self.category] if get_language() == "en" else self.get_category_display()

    @property
    def sections(self):
        labels = {"context": ("Contexte", "Context"), "role": ("Rôle", "Role"),
                  "method": ("Méthode", "Method"), "result": ("Résultat", "Outcome")}
        index = 1 if get_language() == "en" else 0
        return [(label[index], self.tr(key)) for key, label in labels.items() if self.tr(key)]


class MediaItem(Ordered):
    KINDS = [("photo", "Photo"), ("video", "Vidéo"), ("audio", "Audio")]
    kind = models.CharField("type", max_length=10, choices=KINDS)
    title = models.CharField("titre", max_length=200)
    title_en = en(max_length=200)
    description = models.TextField("description ou transcription", blank=True)
    description_en = en(models.TextField)
    image = models.ImageField("photo ou vignette", upload_to="medias/", blank=True)
    file = models.FileField("fichier vidéo ou audio", upload_to="medias/", blank=True,
                            validators=[FileExtensionValidator(["mp4", "webm", "mp3", "m4a", "ogg", "wav"])])
    captions = models.FileField("sous-titres (.vtt)", upload_to="medias/", blank=True,
                                validators=[FileExtensionValidator(["vtt"])])
    youtube_id = models.CharField("identifiant YouTube", max_length=20, blank=True,
                                  help_text="La partie après « v= » dans l'adresse de la vidéo.")
    project = models.ForeignKey(Project, models.SET_NULL, blank=True, null=True, related_name="media",
                                verbose_name="réalisation liée")

    class Meta(Ordered.Meta):
        verbose_name = "média"

    def __str__(self):
        return self.title

    def clean(self):
        if self.kind == "photo" and not self.image:
            raise ValidationError({"image": "Ajoutez une photo."})
        if self.kind == "audio" and not self.file:
            raise ValidationError({"file": "Ajoutez un fichier audio."})
        if self.kind == "video" and not (self.file or self.youtube_id):
            raise ValidationError({"file": "Ajoutez un fichier vidéo ou un identifiant YouTube."})


class Book(Ordered):
    title = models.CharField("titre", max_length=250)
    title_en = en(max_length=250)
    slug = models.SlugField(unique=True)
    genre = models.CharField(max_length=80, blank=True)
    genre_en = en(max_length=80)
    summary = models.TextField("présentation")
    summary_en = en(models.TextField)
    cover = models.ImageField("couverture", upload_to="ouvrages/", blank=True)
    excerpt = models.FileField("extrait (PDF)", upload_to="ouvrages/", blank=True, validators=[PDF])
    price = models.PositiveIntegerField("prix (FCFA)", blank=True, null=True, validators=[MinValueValidator(1)],
                                        help_text="Sans prix, le bouton d'achat devient une demande d'information.")
    available = models.BooleanField("disponible à la vente", default=True)

    class Meta(Ordered.Meta):
        verbose_name = "ouvrage"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("book", args=[self.slug])

    @property
    def buyable(self):
        return self.published and self.available and bool(self.price)


class Service(Ordered):
    ICONS = [("plan", "Plan de projet"), ("formation", "Formation"), ("filiere", "Filière"), ("management", "Management")]
    title = models.CharField("titre", max_length=160)
    title_en = en(max_length=160)
    summary = models.TextField("description")
    summary_en = en(models.TextField)
    details = models.TextField("points clés", blank=True, help_text="Un point par ligne.")
    details_en = en(models.TextField)
    price_label = models.CharField("tarif", max_length=80, default="Sur devis")
    price_label_en = models.CharField("tarif en anglais", max_length=80, default="On request")
    icon = models.CharField("icône", max_length=20, choices=ICONS, default="plan")

    class Meta(Ordered.Meta):
        verbose_name = "service"

    def __str__(self):
        return self.title

    @property
    def points(self):
        return [line.strip() for line in self.tr("details").splitlines() if line.strip()]


class ArticleQuerySet(models.QuerySet):
    def live(self):
        return self.filter(published=True, date__lte=timezone.localdate())


class Article(Bilingual, models.Model):
    title = models.CharField("titre", max_length=200)
    title_en = en(max_length=200)
    slug = models.SlugField(unique=True)
    excerpt = models.TextField("chapeau")
    excerpt_en = en(models.TextField)
    body = models.TextField("texte", help_text="Laissez une ligne vide entre les paragraphes. Commencez une ligne par ## pour un intertitre.")
    body_en = en(models.TextField)
    cover = models.ImageField("image", upload_to="articles/", blank=True)
    date = models.DateField("date de publication", default=timezone.localdate)
    published = models.BooleanField("publié", default=False)
    objects = ArticleQuerySet.as_manager()

    class Meta:
        verbose_name = "article"
        ordering = ["-date", "-pk"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("article", args=[self.slug])


class Testimonial(Ordered):
    author = models.CharField("auteur", max_length=120)
    role = models.CharField("fonction", max_length=160, blank=True)
    role_en = en(max_length=160)
    quote = models.TextField("témoignage")
    quote_en = en(models.TextField)

    class Meta(Ordered.Meta):
        verbose_name = "témoignage"

    def __str__(self):
        return self.author


class Reference(Ordered):
    name = models.CharField("sigle ou nom", max_length=120)
    full_name = models.CharField("nom complet", max_length=250, blank=True)
    full_name_en = en(max_length=250)
    logo = models.ImageField("image ou logo", upload_to="references/", blank=True,
                             help_text="Affichée entière, jamais déformée ni recadrée. Allégée automatiquement.")
    url = models.URLField("site web", blank=True)

    class Meta(Ordered.Meta):
        verbose_name = "institution ou structure"
        verbose_name_plural = "institutions et structures"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if self.logo and not self.logo._committed:
            self.logo = web_logo(self.logo)
        super().save(*args, **kwargs)


class ContactMessage(models.Model):
    name = models.CharField("nom", max_length=120)
    email = models.EmailField("e-mail")
    phone = models.CharField("téléphone", max_length=30, blank=True)
    subject = models.CharField("sujet", max_length=200)
    message = models.TextField(max_length=5000)
    created = models.DateTimeField("reçu le", auto_now_add=True)
    handled = models.BooleanField("traité", default=False)

    class Meta:
        verbose_name = "message reçu"
        verbose_name_plural = "messages reçus"
        ordering = ["-created"]

    def __str__(self):
        return f"{self.name} : {self.subject}"


class Availability(models.Model):
    DAYS = list(enumerate(["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]))
    weekday = models.PositiveSmallIntegerField("jour", choices=DAYS)
    start = models.TimeField("de")
    end = models.TimeField("à")
    minutes = models.PositiveSmallIntegerField("durée d'un rendez-vous (min)", default=30, validators=[MinValueValidator(10)])

    class Meta:
        verbose_name = "plage de rendez-vous"
        verbose_name_plural = "plages de rendez-vous"
        ordering = ["weekday", "start"]

    def __str__(self):
        return f"{self.get_weekday_display()} {self.start:%H:%M} à {self.end:%H:%M}"

    def clean(self):
        if self.start and self.end and self.start >= self.end:
            raise ValidationError("L'heure de fin doit suivre l'heure de début.")


class Appointment(models.Model):
    STATUS = [("pending", "À confirmer"), ("confirmed", "Confirmé"), ("cancelled", "Annulé")]
    start = models.DateTimeField("date et heure")
    name = models.CharField("nom", max_length=120)
    email = models.EmailField("e-mail")
    phone = models.CharField("téléphone", max_length=30)
    topic = models.CharField("objet", max_length=300)
    status = models.CharField("statut", max_length=10, choices=STATUS, default="pending")
    created = models.DateTimeField("demandé le", auto_now_add=True)

    class Meta:
        verbose_name = "rendez-vous"
        verbose_name_plural = "rendez-vous"
        ordering = ["-start"]
        constraints = [models.UniqueConstraint(fields=["start"], condition=~Q(status="cancelled"),
                                               name="un_seul_rendez_vous_par_creneau")]

    def __str__(self):
        return f"{self.name}, {timezone.localtime(self.start):%d/%m/%Y %H:%M}"


def open_slots(days=21):
    """Créneaux libres à partir de demain, regroupés par jour : [(date, [datetime, ...])]."""
    rules = list(Availability.objects.all())
    today = timezone.localdate()
    taken = set(Appointment.objects.exclude(status="cancelled")
                .filter(start__gte=timezone.now()).values_list("start", flat=True))
    tz = timezone.get_current_timezone()
    result = []
    for offset in range(1, days + 1):
        day = today + timedelta(days=offset)
        slots = set()
        for rule in (r for r in rules if r.weekday == day.weekday()):
            step = timedelta(minutes=rule.minutes)
            current = datetime.combine(day, rule.start, tzinfo=tz)
            end = datetime.combine(day, rule.end, tzinfo=tz)
            while current + step <= end:
                if current not in taken:
                    slots.add(current)
                current += step
        if slots:
            result.append((day, sorted(slots)))
    return result


class Order(models.Model):
    PAYMENTS = [("orange", "Orange Money"), ("mtn", "MTN MoMo"), ("cash", "Paiement à la remise")]
    STATUS = [("new", "Nouvelle"), ("paid", "Payée"), ("delivered", "Livrée"), ("cancelled", "Annulée")]
    reference = models.CharField("référence", max_length=20, unique=True, editable=False)
    token = models.UUIDField(unique=True, editable=False)
    name = models.CharField("nom", max_length=120)
    email = models.EmailField("e-mail", blank=True)
    phone = models.CharField("téléphone", max_length=30)
    address = models.CharField("lieu de livraison", max_length=250)
    payment = models.CharField("paiement", max_length=10, choices=PAYMENTS)
    transaction = models.CharField("n° de transaction déclaré", max_length=60, blank=True,
                                   help_text="Déclaré par le client : vérifiez-le sur votre compte avant de marquer « Payée ».")
    status = models.CharField("statut", max_length=10, choices=STATUS, default="new")
    created = models.DateTimeField("passée le", auto_now_add=True)

    class Meta:
        verbose_name = "commande"
        ordering = ["-created"]

    def __str__(self):
        return self.reference

    @property
    def total(self):
        return sum(item.subtotal for item in self.items.all())

    total.fget.short_description = "total (FCFA)"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, models.CASCADE, related_name="items")
    book = models.ForeignKey(Book, models.PROTECT, verbose_name="ouvrage")
    price = models.PositiveIntegerField("prix unitaire (FCFA)")
    quantity = models.PositiveSmallIntegerField("quantité")

    class Meta:
        verbose_name = "ligne"

    def __str__(self):
        return f"{self.quantity} × {self.book}"

    @property
    def subtotal(self):
        return self.price * self.quantity


class ClientDocument(models.Model):
    client = models.ForeignKey(settings.AUTH_USER_MODEL, models.CASCADE, related_name="documents")
    title = models.CharField("titre", max_length=200)
    note = models.TextField("message au client", blank=True)
    file = models.FileField("fichier", upload_to="clients/%Y/", storage=private_storage)
    created = models.DateTimeField("ajouté le", auto_now_add=True)

    class Meta:
        verbose_name = "document client"
        verbose_name_plural = "documents clients"
        ordering = ["-created"]

    def __str__(self):
        return self.title


class PageView(models.Model):
    """Visite anonyme : aucune adresse IP n'est conservée."""
    day = models.DateField(default=timezone.localdate, db_index=True)
    path = models.CharField(max_length=300)
    visitor = models.CharField(max_length=32)
    source = models.CharField(max_length=120, blank=True)
    mobile = models.BooleanField(default=False)
