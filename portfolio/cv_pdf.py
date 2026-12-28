"""CV en PDF, composé à partir du contenu publié sur le site."""
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import HRFlowable, KeepTogether, Paragraph, SimpleDocTemplate

from .forms import pick
from .models import Book, Milestone, Project, SiteSettings, Skill

DEEP, INK, MUTED, GOLD = (HexColor(c) for c in ("#0F3D26", "#14291C", "#47594C", "#F6B81A"))
BODY = ParagraphStyle("body", fontName="Helvetica", fontSize=9.8, leading=13.2, textColor=INK, spaceAfter=2)
NAME = ParagraphStyle("name", BODY, fontName="Helvetica-Bold", fontSize=25, leading=30, textColor=DEEP)
LEAD = ParagraphStyle("lead", BODY, fontSize=12.5, leading=17)
CONTACT = ParagraphStyle("contact", BODY, textColor=MUTED, spaceAfter=2)
HEAD = ParagraphStyle("head", BODY, fontName="Helvetica-Bold", fontSize=14, leading=18, textColor=DEEP, spaceBefore=9)
ROLE = ParagraphStyle("role", BODY, fontName="Helvetica-Bold", fontSize=11.5, spaceBefore=6, spaceAfter=0)


def build_cv():
    site = SiteSettings.load()
    story = [Paragraph(escape(site.full_name), NAME), Paragraph(escape(site.tr("headline")), LEAD)]
    details = [v for v in (site.phone, site.email, site.address) if v]
    if details:
        story.append(Paragraph(escape(", ".join(details)), CONTACT))
    story.append(HRFlowable(width="100%", thickness=3, color=GOLD, spaceAfter=8))

    def section(title, blocks):
        blocks = list(blocks)
        if blocks:
            story.append(KeepTogether([Paragraph(title, HEAD), *blocks[0]]))
            story.extend(KeepTogether(b) for b in blocks[1:])

    def entry(name, text):
        return [Paragraph(f"<b>{escape(name)}.</b> {escape(text)}", BODY)]

    if site.bio:
        section(pick("Profil", "Profile"), [[Paragraph(escape(p), BODY) for p in site.tr("bio").split("\n") if p.strip()]])
    section(pick("Parcours", "Career"), (
        [Paragraph(escape(m.tr("title") + (", " + m.tr("period")[:1].lower() + m.tr("period")[1:] if m.period else "")), ROLE),
         Paragraph(escape(m.tr("organisation")), CONTACT), Paragraph(escape(m.tr("description")), BODY)]
        for m in reversed(Milestone.objects.live())))
    section(pick("Compétences", "Skills"), (entry(s.tr("name"), s.tr("description")) for s in Skill.objects.live()))
    section(pick("Réalisations", "Projects"), (entry(p.tr("title"), p.tr("summary")) for p in Project.objects.live()))
    section(pick("Ouvrages", "Books"), ([Paragraph(escape(b.tr("title")), BODY)] for b in Book.objects.live()))

    out = BytesIO()
    SimpleDocTemplate(out, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=15 * mm, bottomMargin=13 * mm,
                      title=f"CV {site.full_name}", author=site.full_name).build(story)
    out.seek(0)
    return out
