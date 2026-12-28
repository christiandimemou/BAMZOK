import re

from django import template
from django.utils.html import escape, format_html_join, strip_tags
from django.utils.safestring import mark_safe
from django.utils.text import slugify
from django.utils.translation import get_language

from portfolio.models import fine

register = template.Library()


@register.simple_tag
def t(fr, en):
    """Texte d'interface bilingue : {% t "Bonjour" "Hello" %}"""
    return en if get_language() == "en" else fine(fr)


@register.filter
def tr(obj, field):
    """Champ dans la langue active, avec repli sur le français : {{ projet|tr:"title" }}"""
    return obj.tr(field)


@register.filter
def fcfa(value):
    return f"{value:,}".replace(",", "\u202f") + " FCFA"


@register.filter
def prose(text):
    """Texte simple vers HTML sûr : paragraphes et intertitres « ## »."""
    blocks = []
    for block in text.replace("\r\n", "\n").split("\n\n"):
        block = block.strip()
        if block.startswith("## "):
            blocks.append(f"<h2>{escape(block[3:])}</h2>")
        elif block:
            blocks.append("<p>%s</p>" % escape(block).replace("\n", "<br>"))
    return mark_safe("\n".join(blocks))


@register.filter
def words(text):
    """Découpe un titre en mots animables, sans changer sa lecture."""
    return format_html_join(" ", '<span class="w"><span style="--i:{}">{}</span></span>',
                            enumerate(str(text).split()))


@register.tag
def sommaire(parser, token):
    """{% sommaire %}…{% endsommaire %} : sommaire cliquable, construit à partir des <h2> du contenu."""
    nodes = parser.parse(("endsommaire",))
    parser.delete_first_token()
    return SommaireNode(nodes)


class SommaireNode(template.Node):
    def __init__(self, nodes):
        self.nodes = nodes

    def render(self, context):
        entries = []

        def anchor(match):
            title = match[1]
            name = slugify(strip_tags(title).replace("'", " "))
            entries.append((name, title))
            return f'<h2 id="{name}" tabindex="-1">{title}</h2>'

        body = re.sub(r"<h2>(.*?)</h2>", anchor, self.nodes.render(context), flags=re.S)
        links = "".join(f'<li><a href="#{name}">{title}</a></li>' for name, title in entries)
        label = t("Sommaire", "Contents")
        return (f'<nav class="toc" aria-labelledby="sommaire"><p id="sommaire">{label}</p><ol>{links}</ol></nav>'
                f'<div class="prose">{body}</div>')
