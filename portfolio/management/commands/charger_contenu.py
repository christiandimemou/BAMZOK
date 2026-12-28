"""Contenu de départ, tiré des réponses de M. BAMZOK au guide d'entretien.

La commande peut être relancée : elle ne modifie jamais un contenu existant.
"""
from datetime import time
from pathlib import Path

from django.core.files import File
from django.core.management.base import BaseCommand
from django.db import transaction

from portfolio.models import (Article, Availability, Book, Milestone, Project, Reference, Sector, Service, SiteSettings, Skill)

SEED = Path(__file__).resolve().parents[2] / "seed"

MIRAP_FR = ("Mise sur pied de la structure dès sa création en 2011, puis conduite de son action : stocks de sécurité contre "
            "les pénuries, marchés périodiques et forains, promotion des produits du terroir.")
MIRAP_EN = ("Setting up the institution from its creation in 2011, then leading its work: safety stocks against shortages, "
            "periodic and travelling markets, promotion of local produce.")

ABOUT = dict(
    bio="Je suis agronome de formation. J'ai longtemps exercé au ministère de l'Agriculture, sur le terrain de la production puis du développement agricole, jusqu'au poste d'inspecteur général.\n\nJ'administre aujourd'hui la MIRAP, que j'ai contribué à mettre sur pied dès 2011. En parallèle, j'écris des ouvrages et je m'engage dans l'entrepreneuriat agricole : élaboration de projets, formation et accompagnement des producteurs.",
    bio_en="I am an agronomist by training. I worked for many years at the Ministry of Agriculture, first in production and then in agricultural development, rising to Inspector General.\n\nI now head MIRAP, which I helped set up from 2011. Alongside this, I write books and work in agricultural entrepreneurship: designing projects, training and supporting producers.",
    facts="Fonction actuelle : Administrateur de la MIRAP, depuis 2011\nFormation : Ingénieur agronome, 20e promotion de l'École Nationale Supérieure Agronomique de Yaoundé\nExpérience ministérielle : Délégué provincial de l'Est, puis inspecteur général\nSpécialités : Agriculture, pisciculture, porciculture, ananas\nZone de travail : Cameroun, ouvert aux projets en Afrique\nLangue de travail : Français",
    facts_en="Current position : Administrator of MIRAP, since 2011\nEducation : Agricultural engineer, 20th class of the National Advanced School of Agriculture, Yaoundé\nMinistry experience : Provincial Delegate for the East, then Inspector General\nSpecialities : Crops, fish farming, pig farming, pineapple\nWorking area : Cameroon, open to projects across Africa\nWorking language : French",
    approach="Une journée, ce sont des objectifs de travail, mis en œuvre avec enthousiasme et rigueur scientifique.\n\nMes ouvrages suivent la même exigence : ils s'appuient sur des sondages menés auprès des producteurs et des consommateurs.",
    approach_en="A day's work means clear objectives, carried out with enthusiasm and scientific rigour.\n\nMy books follow the same standard: they draw on surveys of producers and consumers.",
    goals="Faire mieux connaître mes ouvrages et les programmes d'entrepreneuriat agricole\nÉlaborer des projets agricoles avec les gouvernements et les organismes internationaux\nConsolider l'autosuffisance et la sécurité alimentaire au Cameroun",
    goals_en="Make my books and agricultural entrepreneurship programmes better known\nDesign agricultural projects with governments and international organisations\nStrengthen self-sufficiency and food security in Cameroon")

COMMONS = "https://commons.wikimedia.org/wiki/File:"
SECTORS = [
    (dict(name="Ananas", name_en="Pineapple", focus=62, description="La production d'ananas, l'une de mes spécialités.",
          description_en="Pineapple production, one of my specialities.",
          credit="Culture d'ananas à Awaé, Franco237, CC BY-SA 4.0", credit_url=COMMONS + "Culture_d%27Ananas_d%27Awae.jpg"), "ananas"),
    (dict(name="Pisciculture", name_en="Fish farming", description="Des projets d'élevage de poissons, du bassin à la vente.",
          description_en="Fish farming projects, from the pond to the sale.",
          credit="Bassin de tilapias, USDA NRCS CA, CC BY 2.0", credit_url=COMMONS + "Tilapia_farm_california.jpg"), "pisciculture"),
    (dict(name="Porciculture", name_en="Pig farming", focus=70, description="L'élevage porcin, pensé comme une entreprise.",
          description_en="Pig farming, run as a business.",
          credit="Porcelets, rawpixel, CC0", credit_url="https://www.rawpixel.com/image/6053350/free-public-domain-cc0-photo"), "porciculture"),
    (dict(name="Agriculture", name_en="Crop farming", description="Le cœur du métier d'agronome : les cultures et ceux qui les font.",
          description_en="The heart of an agronomist's work: crops and the people who grow them.",
          focus=60, credit="Champ de maïs, Peter Data life photo, CC0", credit_url=COMMONS + "Agronomics_practice.jpg"), "agriculture"),
]
COVERS = {
    "kermesse-des-producteurs": ("kermesse", "Marché de Foumban, Elin, CC BY 2.0", "Cameroon_-_Foumban_market.jpg"),
    "mise-en-place-de-la-mirap": ("mirap", "Marché du Mfoundi à Yaoundé, MBATAKA Jean-Louis Aimé, CC BY-SA 4.0", "Ambiance_du_march%C3%A9_du_Mfoundi.jpg"),
    "ciap-de-djoandjila": ("ciap", "Visite de champs au Cameroun, Tom Cat King, CC BY-SA 4.0", "Checking_the_fields.jpg"),
    "delegation-agriculture-est": ("est", "Village de la région de l'Est, BILE Rene Fabrice, CC BY-SA 4.0", "Est_Cameroun_Pygm%C3%A9es.jpg"),
}

MILESTONES = [
    dict(title="Ingénieur agronome", title_en="Agricultural engineer",
         organisation="École Nationale Supérieure Agronomique de Yaoundé, 20e promotion",
         organisation_en="National Advanced School of Agriculture, Yaoundé, 20th graduating class",
         description="La formation qui fonde tout le reste : comprendre la terre, les cultures et ceux qui en vivent.",
         description_en="The training behind everything else: understanding the land, the crops and the people who live from them."),
    dict(title="Production agricole de terrain", title_en="Agricultural production in the field", organisation="MIDEVIV",
         description="Plusieurs postes occupés au plus près de la production.",
         description_en="Several positions held close to production."),
    dict(title="Délégué provincial de l'Agriculture de l'Est", title_en="Provincial Delegate of Agriculture, East",
         organisation="Ministère de l'Agriculture (MINADER)", organisation_en="Ministry of Agriculture (MINADER)",
         description="Le développement agricole à l'échelle d'une province. Une expérience dont je suis particulièrement fier.",
         description_en="Agricultural development across a whole province, an experience I am particularly proud of."),
    dict(title="Inspecteur général", title_en="Inspector General",
         organisation="Ministère de l'Agriculture (MINADER)", organisation_en="Ministry of Agriculture (MINADER)",
         description="L'aboutissement d'une longue carrière au ministère.",
         description_en="The culmination of a long career at the ministry."),
    dict(title="Administrateur de la MIRAP", title_en="Administrator of MIRAP", current=True,
         period="Depuis 2011", period_en="Since 2011",
         organisation="Mission de Régulation des Approvisionnements des Produits de Grande Consommation",
         organisation_en="Mission for the Regulation of Supplies of Consumer Products",
         description=MIRAP_FR, description_en=MIRAP_EN),
]

SKILLS = [
    dict(name="Management", description="Des objectifs de travail clairs, mis en œuvre avec enthousiasme et rigueur scientifique.",
         description_en="Clear objectives, carried out with enthusiasm and scientific rigour."),
    dict(name="Élaboration de projets agricoles", name_en="Agricultural project design",
         description="De l'idée au dossier structuré, pour des projets en Afrique.",
         description_en="From the idea to a structured proposal, for projects in Africa."),
    dict(name="Formation en entrepreneuriat agricole", name_en="Training in agricultural entrepreneurship",
         description="Accompagner celles et ceux qui veulent entreprendre dans l'agriculture.",
         description_en="Supporting people who want to build a business in agriculture."),
    dict(name="Filières de production", name_en="Production sectors",
         description="Agriculture, pisciculture, porciculture et production d'ananas.",
         description_en="Crop farming, fish farming, pig farming and pineapple production."),
]

PROJECTS = [
    dict(slug="kermesse-des-producteurs", art="kermesse", category="programme",
         title="Kermesse des Producteurs (KCP)", title_en="Producers' Fair (KCP)",
         summary="Un projet pour consolider l'autosuffisance et la sécurité alimentaire au Cameroun.",
         summary_en="A project to strengthen self-sufficiency and food security in Cameroon.",
         context="KCP, la Kermesse des Producteurs, prolonge une conviction : les activités agropastorales communautaires sont un levier de la sécurité alimentaire. Le projet veut consolider l'autosuffisance du pays.",
         context_en="KCP, the Producers' Fair, extends a conviction: community agropastoral activities are a lever for food security. The project aims to strengthen the country's self-sufficiency."),
    dict(slug="mise-en-place-de-la-mirap", art="marche", category="institution",
         title="La mise sur pied de la MIRAP", title_en="Setting up MIRAP",
         summary="Porter la structure sur les fonts baptismaux, puis bâtir ses résultats, son bilan et ses perspectives.",
         summary_en="Bringing the institution to life, then building its results, its track record and its outlook.",
         context="La MIRAP est la Mission de Régulation des Approvisionnements des Produits de Grande Consommation.",
         context_en="MIRAP is the Mission for the Regulation of Supplies of Consumer Products.",
         role="Administrateur de la MIRAP.", role_en="Administrator of MIRAP.",
         result="L'une des réalisations dont M. BAMZOK est le plus fier.",
         result_en="One of the achievements Mr BAMZOK is most proud of."),
    dict(slug="ciap-de-djoandjila", art="pepiniere", category="institution", ongoing=True,
         title="CIAP de Djoandjila", title_en="CIAP of Djoandjila",
         summary="Près de Lomié, une structure en cours de mise en place, dédiée à la promotion du développement agropastoral.",
         summary_en="Near Lomié, an institution now being set up to promote agropastoral development."),
    dict(slug="delegation-agriculture-est", art="foret", category="terrain",
         title="L'agriculture de l'Est", title_en="Agriculture in the East",
         summary="Conduire le développement agricole d'une province entière, en qualité de délégué provincial.",
         summary_en="Leading agricultural development for an entire province as Provincial Delegate.",
         role="Délégué provincial de l'Agriculture de l'Est, au sein du ministère de l'Agriculture.",
         role_en="Provincial Delegate of Agriculture for the East, within the Ministry of Agriculture."),
]

SERVICES = [
    dict(icon="plan", title="Élaboration de projets agricoles", title_en="Agricultural project design",
         summary="Vous avez une terre, une idée ou un programme à structurer. Nous en faisons un projet clair, prêt à être défendu.",
         summary_en="You have land, an idea or a programme to structure. We turn it into a clear project, ready to be presented.",
         details="Analyse du besoin et du terrain\nChoix de la filière\nRédaction du dossier de projet",
         details_en="Needs and site analysis\nChoice of sector\nWriting the project proposal"),
    dict(icon="formation", title="Formation en entrepreneuriat agricole", title_en="Training in agricultural entrepreneurship",
         summary="Des formations accessibles pour passer du savoir-faire agricole à une activité bien gérée.",
         summary_en="Accessible training to turn farming know-how into a well-run business.",
         details="Porteurs de projets\nGroupements de producteurs\nInstitutions et organismes",
         details_en="Project owners\nProducer groups\nInstitutions and organisations"),
    dict(icon="filiere", title="Conseil par filière", title_en="Sector advice",
         summary="Un regard d'agronome sur votre production, qu'elle démarre ou qu'elle cherche un second souffle.",
         summary_en="An agronomist's eye on your production, whether it is starting out or needs fresh momentum.",
         details="Agriculture\nPisciculture\nPorciculture\nProduction d'ananas",
         details_en="Crop farming\nFish farming\nPig farming\nPineapple production"),
    dict(icon="management", title="Appui aux programmes publics", title_en="Support for public programmes",
         summary="Pour les gouvernements et organismes internationaux, l'expérience d'un ancien inspecteur général.",
         summary_en="For governments and international bodies, the experience of a former Inspector General.",
         details="Développement agropastoral\nSécurité alimentaire\nManagement",
         details_en="Agropastoral development\nFood security\nManagement"),
]

ARTICLES = [
    dict(slug="ouvrages-bientot-dedicaces", title="Une cérémonie de dédicace se prépare",
         title_en="A book signing ceremony is on its way",
         excerpt="M. BAMZOK prépare une cérémonie de dédicace pour présenter ses ouvrages au public.",
         excerpt_en="Mr BAMZOK is preparing a signing ceremony to present his books to the public.",
         body="Une cérémonie de dédicace est en préparation autour des ouvrages de M. BAMZOK NTOL Cyprien. L'objectif est simple : faire connaître ces textes et permettre à chacun de se les procurer.\n\n## Comment être informé\n\nLa date et le lieu seront annoncés sur cette page. Pour être prévenu ou réserver un ouvrage, écrivez-nous depuis la page Contact.",
         body_en="A signing ceremony is being prepared for the books of Mr BAMZOK NTOL Cyprien. The aim is simple: to make these texts better known and available to everyone.\n\n## How to stay informed\n\nThe date and venue will be announced on this page. To be notified or to reserve a book, write to us from the Contact page."),
    dict(slug="kermesse-des-producteurs-en-bref", title="La Kermesse des Producteurs en bref",
         title_en="The Producers' Fair in brief",
         excerpt="Ce que vise le projet KCP, et pourquoi il compte pour la sécurité alimentaire.",
         excerpt_en="What the KCP project aims for, and why it matters for food security.",
         body="Le projet KCP, ou Kermesse des Producteurs, poursuit un but : consolider l'autosuffisance et la sécurité alimentaire au Cameroun.\n\n## Les producteurs au centre\n\nIl prolonge une conviction présente dans les ouvrages de M. BAMZOK : les activités agropastorales communautaires sont un levier de la sécurité alimentaire.\n\n## Pour aller plus loin\n\nVous représentez une institution, un groupement ou un organisme et le projet vous intéresse ? Prenez rendez-vous pour en parler.",
         body_en="The KCP project, or Producers' Fair, has one goal: to strengthen self-sufficiency and food security in Cameroon.\n\n## Producers at the centre\n\nIt extends a conviction found in Mr BAMZOK's books: community agropastoral activities are a lever for food security.\n\n## Find out more\n\nDo you represent an institution, a producer group or an organisation interested in the project? Book an appointment to discuss it."),
]


class Command(BaseCommand):
    help = "Charge le contenu de départ du portfolio, sans écraser l'existant."

    @transaction.atomic
    def handle(self, *args, **options):
        def attach(field, name):
            with open(SEED / name, "rb") as handle:
                field.save(name, File(handle))

        SiteSettings.objects.get_or_create(pk=1, defaults=dict(
            headline="Agronome, auteur et administrateur de la MIRAP",
            headline_en="Agronomist, author and administrator of MIRAP",
            intro="Du champ à l'inspection générale du ministère, une vie de travail consacrée à l'agriculture camerounaise. Découvrez les ouvrages, les programmes et les moyens d'avancer ensemble.",
            intro_en="From the field to the ministry's general inspectorate, a working life devoted to Cameroonian agriculture. Explore the books, the programmes and the ways to work together."))
        site = SiteSettings.load()
        if not site.bio:
            for field, value in ABOUT.items():
                setattr(site, field, getattr(site, field) or value)
            site.save()
        for model, rows in ((Milestone, MILESTONES), (Skill, SKILLS), (Service, SERVICES)):
            if not model.objects.exists():
                model.objects.bulk_create(model(order=i, **row) for i, row in enumerate(rows, 1))
        for i, row in enumerate(PROJECTS, 1):
            Project.objects.get_or_create(slug=row["slug"], defaults={**row, "order": i})
        # Complète les étapes créées avant que cette date ne soit connue.
        Milestone.objects.filter(title="Administrateur de la MIRAP", period="").update(
            period="Depuis 2011", period_en="Since 2011", description=MIRAP_FR, description_en=MIRAP_EN)
        for slug, (photo, credit, page) in COVERS.items():
            project = Project.objects.filter(slug=slug, cover="").first()
            if project:
                project.credit, project.credit_url = credit, COMMONS + page
                attach(project.cover, f"{photo}.jpg")
        if not Sector.objects.exists():
            for i, (row, photo) in enumerate(SECTORS, 1):
                attach(Sector(order=i, **row).image, f"{photo}.jpg")
        for row in ARTICLES:
            Article.objects.get_or_create(slug=row["slug"], defaults={**row, "published": True})
        Book.objects.get_or_create(slug="liberalisme-communautaire-et-mirap", defaults=dict(
            order=1, genre="Ouvrage politique", genre_en="Political essay",
            title="« Pour le Libéralisme Communautaire » et l'action de la MIRAP",
            title_en="“Pour le Libéralisme Communautaire” and the work of MIRAP",
            summary="Une adaptation de l'ouvrage de Paul BIYA, « Pour le Libéralisme Communautaire », aux impacts des activités de la MIRAP sur la promotion des activités agropastorales communautaires et la sécurité alimentaire.\n\nL'ouvrage s'appuie sur des sondages menés auprès des producteurs et des consommateurs.",
            summary_en="An adaptation of Paul BIYA's “Pour le Libéralisme Communautaire” to the impact of MIRAP's activities on community agropastoral work and food security.\n\nThe book draws on surveys of producers and consumers."))
        _, created = Reference.objects.get_or_create(name="MIRAP", defaults=dict(
            order=1, full_name="Mission de Régulation des Approvisionnements des Produits de Grande Consommation",
            full_name_en="Mission for the Regulation of Supplies of Consumer Products"))
        if created:
            attach(Reference.objects.get(name="MIRAP").logo, "logo_mirap.png")
        for i, (name, full, full_en) in enumerate((
                ("MINADER", "Ministère de l'Agriculture et du Développement Rural", "Ministry of Agriculture and Rural Development"),
                ("MIDEVIV", "Mission de Développement des Cultures Vivrières", "Food Crops Development Mission"),
                ("CIAP de Djoandjila", "Promotion du développement agropastoral, Lomié", "Promotion of agropastoral development, Lomié")), 2):
            Reference.objects.get_or_create(name=name, defaults=dict(order=i, full_name=full, full_name_en=full_en))
        if not Availability.objects.exists():
            Availability.objects.bulk_create(
                Availability(weekday=day, start=time(15), end=time(17)) for day in range(5))
        self.stdout.write(self.style.SUCCESS("Contenu de départ en place."))
