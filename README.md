# Portfolio de M. BAMZOK NTOL Cyprien

Site bilingue (français, anglais) construit avec Django 5.2.

## Lancer le site en local

```powershell
venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py charger_contenu     # contenu de départ, n'écrase jamais l'existant
python manage.py createsuperuser     # votre accès à la gestion
python manage.py runserver
```

- Site : http://127.0.0.1:8000/
- Gestion : http://127.0.0.1:8000/admin/
- Tests : `python manage.py test`

Sur une nouvelle machine, copiez d'abord `.env.example` vers `.env` et renseignez `SECRET_KEY`.

## Mettre à jour le contenu

Tout se modifie dans la gestion. Un champ anglais laissé vide affiche le texte français.

| Pour | Aller dans |
|---|---|
| Photo, CV, plaquette, e-mail, WhatsApp, réseaux, Mobile Money | Réglages du site |
| Biographie, « En bref », objectifs de la page À propos | Réglages du site |
| Dates du parcours | Parcours |
| Photos des filières et des programmes | Filières, Réalisations |
| Images des institutions du parcours | Institutions et structures |
| Prix et couverture d'un livre | Ouvrages |
| Photos, vidéos, audio | Médias |
| Horaires des rendez-vous | Plages de rendez-vous |
| Donner un document à un client | Créer un utilisateur (sans statut équipe), puis Documents clients |

## Boutique

Un ouvrage sans prix ne peut pas être acheté : le bouton propose de demander l'ouvrage.
Orange Money et MTN MoMo n'apparaissent que si leur numéro est renseigné. Le client envoie
l'argent puis déclare son numéro de transaction. **Vérifiez la réception sur votre compte
avant de passer la commande à « Payée ».** Un paiement automatique demande un compte marchand.

## Mise en ligne

Dans `.env` sur le serveur : `DEBUG=0`, une nouvelle `SECRET_KEY`, `ALLOWED_HOSTS=domaine.com,www.domaine.com`,
`CSRF_TRUSTED_ORIGINS=https://domaine.com,https://www.domaine.com` et les paramètres `EMAIL_*`.

```
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py check --deploy
```

- Le serveur doit fournir le HTTPS et transmettre l'en-tête `X-Forwarded-Proto`.
- Faites servir `/media/` par le serveur web : l'iPhone en a besoin pour lire les vidéos hébergées sur le site. Les vidéos YouTube marchent sans cela.
- Ne rendez jamais le dossier `private/` accessible : il contient les documents des clients.
- Sauvegardez `db.sqlite3`, `media/` et `private/`.

## Photos

Les photos des filières et des programmes viennent de Wikimedia Commons et de rawpixel, sous licence libre.
Certaines exigent de citer l'auteur : la page « Crédits photos » le fait automatiquement. Si vous remplacez une
photo par la vôtre, videz les champs de crédit.
"# BAMZOK" 
