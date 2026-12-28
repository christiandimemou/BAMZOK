from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.utils.translation import get_language

from .models import Appointment, ContactMessage, Order


def pick(fr, en):
    return en if get_language() == "en" else fr


class SiteForm(forms.ModelForm):
    """Libellés bilingues, accessibilité et piège à robots communs."""
    site_web = forms.CharField(required=False, widget=forms.TextInput(attrs={"tabindex": "-1", "autocomplete": "off"}))
    LABELS = {}
    AUTOCOMPLETE = {"name": "name", "email": "email", "phone": "tel", "address": "street-address"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, labels in self.LABELS.items():
            self.fields[name].label = pick(*labels)
        for name, value in self.AUTOCOMPLETE.items():
            if name in self.fields:
                self.fields[name].widget.attrs["autocomplete"] = value
        if "phone" in self.fields:
            self.fields["phone"].widget.input_type = "tel"

    @property
    def is_spam(self):
        return bool(self.data.get("site_web"))


class ContactForm(SiteForm):
    LABELS = {"name": ("Votre nom", "Your name"), "email": ("Votre e-mail", "Your email"),
              "phone": ("Téléphone (facultatif)", "Phone (optional)"),
              "subject": ("Sujet", "Subject"), "message": ("Votre message", "Your message")}

    class Meta:
        model = ContactMessage
        fields = ["name", "email", "phone", "subject", "message"]
        widgets = {"message": forms.Textarea(attrs={"rows": 6})}


class AppointmentForm(SiteForm):
    LABELS = {"name": ("Votre nom", "Your name"), "email": ("Votre e-mail", "Your email"),
              "phone": ("Téléphone", "Phone"),
              "topic": ("Objet du rendez-vous", "What would you like to discuss?")}

    class Meta:
        model = Appointment
        fields = ["name", "email", "phone", "topic"]


class OrderForm(SiteForm):
    LABELS = {"name": ("Votre nom", "Your name"), "phone": ("Téléphone", "Phone"),
              "email": ("E-mail (facultatif)", "Email (optional)"),
              "address": ("Ville et lieu de livraison", "City and delivery location"),
              "payment": ("Mode de paiement", "Payment method")}

    class Meta:
        model = Order
        fields = ["name", "phone", "email", "address", "payment"]
        widgets = {"payment": forms.RadioSelect}

    def __init__(self, *args, site, **kwargs):
        super().__init__(*args, **kwargs)
        # Seuls les moyens de paiement réellement configurés sont proposés.
        choices = [("cash", pick("Paiement à la remise", "Pay on delivery"))]
        if site.mtn_momo:
            choices.insert(0, ("mtn", "MTN MoMo"))
        if site.orange_money:
            choices.insert(0, ("orange", "Orange Money"))
        self.fields["payment"].choices = choices
        if not self.is_bound:
            self.initial["payment"] = choices[0][0]


class ClientLoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = pick("Identifiant", "Username")
        self.fields["password"].label = pick("Mot de passe", "Password")
