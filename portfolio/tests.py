import json
import os
import re
import shutil
import tempfile
import zipfile
from datetime import timedelta
from io import BytesIO
from pathlib import Path

from django.contrib.auth.models import Permission, User
from django.core import mail
from django.core.cache import cache
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, TransactionTestCase, override_settings
from django.urls import reverse
from django.utils import timezone, translation
from PIL import Image

from .models import (Appointment, Article, Book, ClientDocument, ContactMessage, MediaItem, Order, PageView, Project, Question, Reference,
                     Sector, SiteAuthor, SiteSettings, Skill, Testimonial, open_slots)

TMP = Path(tempfile.mkdtemp())


@override_settings(MEDIA_ROOT=TMP / "media", PRIVATE_ROOT=TMP / "private",
                   PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class SiteTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("charger_contenu", verbosity=0, stdout=open(os.devnull, "w"))
        cls.site = SiteSettings.load()
        cls.site.email = "auteur@example.com"
        cls.site.save()
        cls.book = Book.objects.get()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TMP, ignore_errors=True)

    def setUp(self):
        cache.clear()
        translation.activate("fr")

    def sell(self, price=5000):
        self.book.price = price
        self.book.save()

    def test_every_page_in_both_languages(self):
        names = ["home", "about", "cv", "credits", "projects", "books", "services", "articles", "media", "contact",
                 "booking", "cart", "client_login", "privacy", "legal", "terms", "faq"]
        urls = [reverse(n) for n in names]
        urls += [o.get_absolute_url() for m in (Project, Book, Article) for o in m.objects.all()]
        for url in urls:
            for path, lang in ((url, "fr"), ("/en" + url, "en")):
                with self.subTest(path=path):
                    response = self.client.get(path)
                    self.assertContains(response, f'<html lang="{lang}">')

    def test_english_falls_back_to_french(self):
        Project.objects.filter(slug="ciap-de-djoandjila").update(title_en="", title="Titre français")
        self.assertContains(self.client.get("/en/realisations/"), "Titre français")

    def test_seed_does_not_overwrite(self):
        Book.objects.update(title="Modifié")
        call_command("charger_contenu", stdout=open(os.devnull, "w"))
        self.assertEqual(Book.objects.get().title, "Modifié")

    def test_drafts_and_future_articles_are_hidden(self):
        future = Article.objects.create(title="Futur", slug="futur", excerpt="x", body="x", published=True,
                                        date=timezone.localdate() + timedelta(days=2))
        self.assertEqual(self.client.get(future.get_absolute_url()).status_code, 404)

    def test_article_body_is_escaped(self):
        a = Article.objects.create(title="T", slug="t", excerpt="x", body="<script>x</script>", published=True)
        self.assertContains(self.client.get(a.get_absolute_url()), "&lt;script&gt;x")

    def test_contact_saves_and_notifies(self):
        data = {"name": "Awa", "email": "awa@example.com", "subject": "Bonjour", "message": "Un projet"}
        self.assertRedirects(self.client.post("/contact/", data), "/contact/")
        self.assertEqual(ContactMessage.objects.count(), 1)
        self.assertEqual(mail.outbox[0].reply_to, ["awa@example.com"])
        self.client.post("/contact/", {**data, "site_web": "spam"})
        self.assertEqual(ContactMessage.objects.count(), 1)
        self.assertContains(self.client.post("/contact/", {**data, "email": "non"}), 'class="err"')

    def test_contact_is_throttled(self):
        data = {"name": "A", "email": "a@example.com", "subject": "S", "message": "M"}
        for _ in range(12):
            self.client.post("/contact/", data)
        self.assertEqual(ContactMessage.objects.count(), 8)

    def test_booking_never_doubles(self):
        slot = open_slots()[0][1][0]
        data = {"slot": slot.isoformat(), "name": "A", "email": "a@example.com", "phone": "6", "topic": "Projet"}
        self.assertRedirects(self.client.post("/rendez-vous/", data), "/rendez-vous/")
        self.client.post("/rendez-vous/", data)
        self.client.post("/rendez-vous/", {**data, "slot": "2020-01-01T10:00:00+01:00"})
        self.assertEqual(Appointment.objects.count(), 1)
        self.assertNotIn(slot, open_slots()[0][1])
        Appointment.objects.update(status="cancelled")
        self.assertIn(slot, open_slots()[0][1])

    def test_book_without_price_cannot_be_bought(self):
        self.client.post(f"/panier/{self.book.pk}/", {"quantity": 1})
        self.assertContains(self.client.get("/panier/"), "Votre panier est vide")
        self.assertRedirects(self.client.get("/commande/"), "/panier/")

    def test_full_order(self):
        self.sell()
        self.site.orange_money = "690000000"
        self.site.save()
        for _ in range(2):
            self.client.post(f"/panier/{self.book.pk}/", {"quantity": 1, "add": 1})
        self.assertContains(self.client.get("/panier/"), "10\u202f000 FCFA")
        self.assertNotContains(self.client.get("/commande/"), "MTN MoMo")
        self.client.post("/commande/", {"name": "A", "phone": "6", "address": "Douala", "payment": "orange"})
        order = Order.objects.get()
        self.assertEqual(order.total, 10000)
        url = reverse("order", args=[order.token])
        self.assertContains(self.client.get(url), "690000000")
        self.client.post(url, {"transaction": "TX123"})
        order.refresh_from_db()
        self.assertEqual((order.transaction, order.status), ("TX123", "new"))
        self.sell(9000)
        self.assertEqual(order.total, 10000)

    def test_unconfigured_payment_is_refused(self):
        self.sell()
        self.client.post(f"/panier/{self.book.pk}/", {"quantity": 1})
        self.client.post("/commande/", {"name": "A", "phone": "6", "address": "D", "payment": "mtn"})
        self.assertFalse(Order.objects.exists())

    def test_client_documents_are_private(self):
        owner = User.objects.create_user("client", password="x")
        User.objects.create_user("autre", password="x")
        doc = ClientDocument(client=owner, title="Dossier")
        doc.file.save("d.txt", ContentFile(b"secret"))
        url = reverse("client_document", args=[doc.pk])
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.login(username="autre", password="x")
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.get(doc.file.url).status_code, 302)
        self.assertEqual(self.client.get(f"/media/{doc.file.name}").status_code, 404)
        self.client.login(username="client", password="x")
        self.assertEqual(b"".join(self.client.get(url).streaming_content), b"secret")

    def test_media_and_testimonials_render(self):
        MediaItem.objects.create(kind="video", title="Film", youtube_id="abc")
        audio = MediaItem(kind="audio", title="Son")
        audio.file.save("s.mp3", ContentFile(b"x"))
        self.assertContains(self.client.get("/mediatheque/"), 'data-youtube="abc"')
        self.assertContains(self.client.get("/mediatheque/"), "<audio")
        self.assertNotContains(self.client.get("/"), "Ils en parlent")
        Testimonial.objects.create(author="B", quote="Bien")
        self.assertContains(self.client.get("/"), "Ils en parlent")

    def test_stats(self):
        self.client.get("/", headers={"user-agent": "Mozilla/5.0 (iPhone) Mobile"})
        self.client.get("/", headers={"user-agent": "Googlebot"})
        self.assertEqual(PageView.objects.count(), 1)
        self.assertEqual(self.client.get("/admin/statistiques/").status_code, 302)
        self.client.force_login(User.objects.create_superuser("chef", password="x"))
        self.assertContains(self.client.get("/admin/statistiques/"), "100 %")

    def test_admin_pages_open(self):
        self.client.force_login(User.objects.create_superuser("chef", password="x"))
        self.assertContains(self.client.get("/admin/"), "statistiques")
        for name in ("sitesettings", "milestone", "skill", "project", "sector", "mediaitem", "book", "service", "article", "question",
                     "testimonial", "reference", "contactmessage", "availability", "appointment", "order", "clientdocument"):
            with self.subTest(model=name):
                self.assertEqual(self.client.get(f"/admin/portfolio/{name}/").status_code, 200)
                expected = 403 if name in ("sitesettings", "order") else 200
                self.assertEqual(self.client.get(f"/admin/portfolio/{name}/add/").status_code, expected)

    def test_admin_follows_site_language(self):
        self.client.force_login(User.objects.create_superuser("chef", password="x"))
        url = "/admin/portfolio/book/"
        self.assertContains(self.client.get(url), "Ajouter")
        self.client.get("/en/")
        page = self.client.get(url)
        self.assertContains(page, '<html lang="en')
        self.assertContains(page, "<h1>Books</h1>")
        self.assertContains(page, 'href="/en/"')
        self.assertNotContains(page, "Ajouter")
        self.assertContains(self.client.get("/admin/statistiques/"), "Page views on mobile")
        self.client.get("/robots.txt")
        self.assertContains(self.client.get("/admin/"), "Messages to handle")
        self.client.get("/")
        self.assertContains(self.client.get("/admin/"), "Messages à traiter")

    def test_admin_language_switch(self):
        self.client.force_login(User.objects.create_superuser("chef", password="x"))
        response = self.client.get("/admin/langue/en/?next=/admin/portfolio/skill/")
        self.assertRedirects(response, "/admin/portfolio/skill/")
        self.assertContains(self.client.get("/admin/portfolio/skill/"), "<h1>Skills</h1>")
        self.assertRedirects(self.client.get("/admin/langue/fr/?next=https://ailleurs.example/"), "/admin/")
        self.assertContains(self.client.get("/admin/portfolio/skill/"), "<h1>Compétences</h1>")

    def test_every_admin_text_is_translated(self):
        from .traduction import EN
        root = Path(__file__).parent
        files = [*root.glob("*.py"), *root.glob("templatetags/*.py"), root.parent / "config/urls.py"]
        for file in files:
            if file.name in ("tests.py", "traduction.py"):
                continue
            for text in re.findall(r'\b(?:_|traduire)\("([^"]+)"\)', file.read_text("utf-8")):
                self.assertIn(text, EN, file.name)

    def test_site_authors_are_for_superusers_only(self):
        page = self.client.get("/mentions-legales/")
        for name in ("NZOUENKE DIMEMOU Alain Christian", "KAMASSOM Ariane"):
            self.assertContains(page, name)
        self.assertNotContains(page, "Voir le portfolio")
        url = "/admin/portfolio/siteauthor/"
        author = SiteAuthor.objects.first()
        # Même avec toutes les permissions, un administrateur simple n'y accède pas.
        staff = User.objects.create_user("gestionnaire", password="x", is_staff=True)
        staff.user_permissions.set(Permission.objects.all())
        self.client.force_login(staff)
        for path in ("", "add/", f"{author.pk}/change/", f"{author.pk}/delete/"):
            self.assertEqual(self.client.get(url + path).status_code, 403)
        self.assertEqual(self.client.post(f"{url}{author.pk}/change/", {"name": "X"}).status_code, 403)
        self.assertNotContains(self.client.get("/admin/"), "siteauthor")
        self.client.force_login(User.objects.create_superuser("chef", password="x"))
        self.assertContains(self.client.get("/admin/"), "siteauthor")
        data = {"name": author.name, "url": "https://exemple.cm/", "order": 1, "published": "on"}
        self.assertRedirects(self.client.post(f"{url}{author.pk}/change/", data), url)
        self.assertContains(self.client.get("/mentions-legales/"), 'href="https://exemple.cm/"')

    def test_legal_pages_have_a_working_contents_list(self):
        for path in ("/mentions-legales/", "/confidentialite/", "/conditions-utilisation/"):
            for prefix in ("", "/en"):
                html = self.client.get(prefix + path).content.decode()
                links = re.findall(r'<li><a href="#([^"]+)"', html)
                self.assertGreater(len(links), 3)
                self.assertEqual(links, re.findall(r'<h2 id="([^"]+)"', html))
                self.assertEqual(len(links), len(set(links)))

    def test_host_is_shown_once_filled(self):
        self.assertNotContains(self.client.get("/mentions-legales/"), "Hébergement")
        self.site.host = "Hébergeur Exemple\nDouala"
        self.site.save()
        self.assertContains(self.client.get("/mentions-legales/"), "Hébergeur Exemple<br>Douala")

    @override_settings(CLIENT_IP_HEADER="HTTP_X_REAL_IP")
    def test_visitors_behind_a_proxy_are_told_apart(self):
        for ip in ("41.0.0.1", "41.0.0.2"):
            self.client.get("/", headers={"user-agent": "Mozilla/5.0", "x-real-ip": ip})
        self.assertEqual(PageView.objects.values("visitor").distinct().count(), 2)

    def test_faq(self):
        for path, word in (("/questions-frequentes/", "Comment commander un ouvrage"), ("/en/questions-frequentes/", "How do I order a book")):
            html = self.client.get(path).content.decode()
            self.assertIn(word, html)
            self.assertEqual(html.count('class="qa"'), Question.objects.count())
            self.assertEqual(html.count("<h2 id="), 4)
            schema = json.loads(re.search(r'ld\+json">(.*?)</script>', html, re.S)[1])
            self.assertEqual(len(schema["mainEntity"]), Question.objects.count())
        Question.objects.update(published=False)
        q = Question.objects.create(category="meet", question="Balise </script><b>x</b> ?", answer="<i>non</i>", page="contact")
        html = self.client.get("/questions-frequentes/").content.decode()
        self.assertNotIn("Comment commander", html)
        self.assertNotIn("<b>x</b>", html)
        self.assertNotIn("<i>non</i>", html)
        for page, _ in Question.PAGES:
            Question.objects.filter(pk=q.pk).update(page=page)
            self.assertEqual(self.client.get("/questions-frequentes/").status_code, 200)
        Question.objects.all().delete()
        self.assertContains(self.client.get("/questions-frequentes/"), "bientôt")

    def test_cv_is_a_pdf(self):
        for prefix in ("", "/en"):
            response = self.client.get(prefix + "/cv/telecharger/")
            self.assertTrue(b"".join(response.streaming_content).startswith(b"%PDF"))
        self.site.cv_file.save("cv.pdf", ContentFile(b"%PDF officiel"))
        self.assertEqual(b"".join(self.client.get("/cv/telecharger/").streaming_content), b"%PDF officiel")

    def test_navigation(self):
        home = self.client.get("/")
        self.assertContains(home, "Accueil")
        self.assertContains(home, "Télécharger mon CV")
        self.assertContains(self.client.get("/a-propos/"), "Depuis 2011")
        self.assertRedirects(self.client.get("/parcours/"), "/a-propos/", status_code=301)
        self.assertRedirects(self.client.get("/gestion/"), "/admin/", target_status_code=302)

    def test_photos_have_credits(self):
        for item in list(Project.objects.all()) + list(Sector.objects.all()):
            self.assertTrue(item.credit)
        self.assertContains(self.client.get("/credits-photos/"), "Awaé")

    def test_portrait_managed_from_admin(self):
        self.assertContains(self.client.get("/a-propos/"), "no-photo")
        self.client.force_login(User.objects.create_superuser("chef", password="x"))
        data = BytesIO()
        Image.new("RGB", (3000, 4000), "green").save(data, "PNG")
        form = self.client.get("/admin/portfolio/sitesettings/1/change/").context["adminform"].form
        fields = {k: v for k, v in form.initial.items() if isinstance(v, str)}
        fields["portrait"] = SimpleUploadedFile("p.png", data.getvalue(), "image/png")
        self.assertEqual(self.client.post("/admin/portfolio/sitesettings/1/change/", fields).status_code, 302)
        site = SiteSettings.load()
        self.assertEqual((site.portrait.width, site.portrait.height), (1050, 1400))
        for url in ("/a-propos/", "/"):
            self.assertContains(self.client.get(url), site.portrait.url)

    def test_institution_images_from_admin_list(self):
        self.client.force_login(User.objects.create_superuser("chef", password="x"))
        url = "/admin/portfolio/reference/"
        rows = list(Reference.objects.all())
        data = {"form-TOTAL_FORMS": len(rows), "form-INITIAL_FORMS": len(rows), "_save": "1"}
        image = BytesIO()
        Image.new("RGBA", (2400, 600), (0, 0, 0, 0)).save(image, "PNG")
        for i, row in enumerate(rows):
            data.update({f"form-{i}-id": row.pk, f"form-{i}-order": row.order, f"form-{i}-published": "on"})
            if row.name != "MIRAP":
                data[f"form-{i}-logo"] = SimpleUploadedFile(f"l{i}.png", image.getvalue(), "image/png")
        self.assertContains(self.client.get(url), "multipart/form-data")
        self.assertEqual(self.client.post(url, data).status_code, 302)
        page = self.client.get("/a-propos/")
        for row in Reference.objects.all():
            self.assertContains(page, row.logo.url)
        self.assertEqual((Reference.objects.get(name="MINADER").logo.width), 600)

    def test_seo(self):
        self.assertContains(self.client.get("/sitemap.xml"), "/en/ouvrages/")
        self.assertContains(self.client.get("/robots.txt"), "Sitemap:")
        self.assertContains(self.client.get("/"), 'hreflang="en"')
        self.assertEqual(self.client.get("/inconnu/").status_code, 404)


@override_settings(MEDIA_ROOT=TMP / "media", PRIVATE_ROOT=TMP / "private")
class BackupTests(TransactionTestCase):
    """Hors transaction : SQLite ne copie pas une base en cours d'écriture."""

    def test_backup_contains_database_and_files(self):
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        Skill.objects.create(name="Sauvegardée")
        (TMP / "media").mkdir(parents=True, exist_ok=True)
        (TMP / "media" / "photo.jpg").write_bytes(b"x")
        call_command("sauvegarder", str(folder), stdout=open(os.devnull, "w"))
        with zipfile.ZipFile(next(folder.glob("*.zip"))) as archive:
            names = archive.namelist()
        self.assertIn("db.sqlite3", names)
        self.assertTrue("media/photo.jpg" in names)
