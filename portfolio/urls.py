from django.contrib.auth.views import LogoutView
from django.urls import path
from django.views.generic import RedirectView

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("a-propos/", views.about, name="about"),
    path("parcours/", RedirectView.as_view(pattern_name="about", permanent=True)),
    path("cv/", views.cv, name="cv"),
    path("cv/telecharger/", views.cv_download, name="cv_download"),
    path("credits-photos/", views.credits, name="credits"),
    path("realisations/", views.projects, name="projects"),
    path("realisations/<slug:slug>/", views.project, name="project"),
    path("ouvrages/", views.books, name="books"),
    path("ouvrages/<slug:slug>/", views.book, name="book"),
    path("services/", views.services, name="services"),
    path("articles/", views.articles, name="articles"),
    path("articles/<slug:slug>/", views.article, name="article"),
    path("mediatheque/", views.media, name="media"),
    path("contact/", views.contact, name="contact"),
    path("rendez-vous/", views.booking, name="booking"),
    path("panier/", views.cart, name="cart"),
    path("panier/<int:pk>/", views.cart_update, name="cart_update"),
    path("commande/", views.checkout, name="checkout"),
    path("commande/<uuid:token>/", views.order, name="order"),
    path("espace-client/connexion/", views.ClientLogin.as_view(), name="client_login"),
    path("espace-client/deconnexion/", LogoutView.as_view(next_page="home"), name="client_logout"),
    path("espace-client/", views.client_space, name="client_space"),
    path("espace-client/document/<int:pk>/", views.client_document, name="client_document"),
    path("questions-frequentes/", views.faq, name="faq"),
    path("mentions-legales/", views.legal, name="legal"),
    path("conditions-utilisation/", views.terms, name="terms"),
    path("confidentialite/", views.privacy, name="privacy"),
]
