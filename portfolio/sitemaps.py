from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from .models import Article, Book, Project


class Base(Sitemap):
    i18n = True
    alternates = True
    x_default = True


class Pages(Base):
    def items(self):
        return ["home", "about", "projects", "books", "services", "articles", "media", "contact", "booking", "faq",
                "legal", "privacy", "terms"]

    def location(self, item):
        return reverse(item)


class Projects(Base):
    def items(self):
        return Project.objects.live()


class Books(Base):
    def items(self):
        return Book.objects.live()


class Articles(Base):
    def items(self):
        return Article.objects.live()

    def lastmod(self, item):
        # Avec i18n, Django transmet l'article seul ou accompagné de sa langue selon l'appel.
        return (item[0] if isinstance(item, tuple) else item).date


SITEMAPS = {"pages": Pages, "realisations": Projects, "ouvrages": Books, "articles": Articles}
