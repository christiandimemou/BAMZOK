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
| Hébergeur affiché dans les mentions légales | Réglages du site |
| Questions et réponses de la FAQ | Questions fréquentes (FAQ) |
| Liens des concepteurs du site (super admin uniquement) | Concepteurs du site |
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

Suivez [DEPLOIEMENT.md](DEPLOIEMENT.md). Pour sauvegarder tout le contenu : `python manage.py sauvegarder`.

## Photos

Les photos des filières et des programmes viennent de Wikimedia Commons et de rawpixel, sous licence libre.
Certaines exigent de citer l'auteur : la page « Crédits photos » le fait automatiquement. Si vous remplacez une
photo par la vôtre, videz les champs de crédit.
"# BAMZOK" 
