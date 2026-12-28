# Mettre le site en ligne

Il faut un hébergeur qui accepte Python 3.11 ou plus et qui **conserve les fichiers** : la base de données et les
photos sont enregistrées sur le disque. Les offres qui effacent le disque à chaque redémarrage ne conviennent pas.

- **PythonAnywhere** : le plus simple, tout se fait dans le navigateur. Étapes détaillées ci-dessous.
- **Serveur VPS (Ubuntu ou Debian)** : plus de liberté, mais la maintenance est à votre charge.

## 1. Avant de commencer

1. Dans l'admin, complétez **Réglages du site** : adresse, téléphone, e-mail et **hébergeur**.
2. Remplacez le mot de passe provisoire du compte `admin`.
3. Lancez les tests : `python manage.py test`
4. Créez l'archive du contenu : `python manage.py sauvegarder`

   Le fichier `sauvegardes/bamzok-….zip` contient la base, les photos et les documents des clients. Le code passe par
   Git ; **le contenu passe par cette archive**, qui ne doit jamais aller sur Git.

## 2. Option A : PythonAnywhere

Un nom de domaine personnel demande un compte payant. Le compte gratuit donne une adresse
`votrecompte.pythonanywhere.com`. Remplacez `votrecompte` partout ci-dessous.

**Installer le code**, dans une console Bash :

```bash
git clone https://github.com/COMPTE/BAMZOK.git
cd BAMZOK
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(50))"    # à copier dans SECRET_KEY
nano .env
```

Dans `.env` :

```
DEBUG=0
SECRET_KEY=la clé affichée
ALLOWED_HOSTS=votrecompte.pythonanywhere.com
CSRF_TRUSTED_ORIGINS=https://votrecompte.pythonanywhere.com
CLIENT_IP_HEADER=HTTP_X_REAL_IP
```

**Installer le contenu** : envoyez l'archive par l'onglet *Files*, dans `/home/votrecompte/`, puis :

```bash
unzip ~/bamzok-*.zip -d ~/BAMZOK
rm ~/bamzok-*.zip
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py check --deploy
```

**Créer le site**, onglet *Web* : *Add a new web app*, puis *Manual configuration* et Python 3.11.

| Réglage | Valeur |
|---|---|
| Source code et Working directory | `/home/votrecompte/BAMZOK` |
| Virtualenv | `/home/votrecompte/BAMZOK/venv` |
| Static files : `/static/` | `/home/votrecompte/BAMZOK/staticfiles` |
| Static files : `/media/` | `/home/votrecompte/BAMZOK/media` |
| Force HTTPS | Enabled |

Ne créez **aucune** ligne pour `private/`. Remplacez ensuite tout le contenu du *WSGI configuration file* par :

```python
import os
import sys

sys.path.insert(0, "/home/votrecompte/BAMZOK")
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```

Cliquez sur **Reload**.

## 3. Option B : serveur VPS

Faites d'abord pointer le nom de domaine vers l'adresse du serveur, puis :

```bash
sudo apt install python3-venv git nginx certbot python3-certbot-nginx unzip
sudo adduser --system --group --home /srv/bamzok bamzok
sudo -u bamzok git clone https://github.com/COMPTE/BAMZOK.git /srv/bamzok
cd /srv/bamzok
sudo -u bamzok python3 -m venv venv
sudo -u bamzok venv/bin/pip install -r requirements.txt gunicorn
sudo -u bamzok cp .env.example .env
sudo chmod 600 .env
sudo -u bamzok nano .env      # comme pour l'option A, avec votre domaine
sudo -u bamzok unzip /chemin/bamzok-….zip -d /srv/bamzok
sudo -u bamzok venv/bin/python manage.py migrate
sudo -u bamzok venv/bin/python manage.py collectstatic --noinput
sudo cp deploiement/bamzok.service /etc/systemd/system/
sudo cp deploiement/nginx.conf /etc/nginx/sites-available/bamzok      # y mettre votre domaine
sudo ln -s /etc/nginx/sites-available/bamzok /etc/nginx/sites-enabled/
sudo systemctl enable --now bamzok
sudo nginx -t && sudo systemctl reload nginx
sudo certbot --nginx -d domaine.com -d www.domaine.com
```

## 4. Vérifier

- L'accueil s'ouvre en `https://`, avec les couleurs et les photos.
- FR | EN, l'admin et le téléchargement du CV fonctionnent.
- Un message envoyé par le formulaire arrive dans l'admin et par e-mail.
- `https://domaine.com/private/` affiche « Page introuvable ».
- `https://domaine.com/sitemap.xml` s'ouvre : déclarez cette adresse dans Google Search Console.

## 5. Mettre à jour le site

Sur le serveur, dans le dossier du projet, environnement `venv` activé :

```bash
python manage.py sauvegarder
git pull
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
```

Puis cliquez sur *Reload* (PythonAnywhere) ou lancez `sudo systemctl restart bamzok` (VPS).

Une fois le site en ligne, modifiez le contenu **dans l'admin en ligne**. Ne renvoyez plus l'archive de votre
ordinateur : elle effacerait les messages, commandes et rendez-vous reçus entre-temps.

## 6. Sauvegarder

Lancez `python manage.py sauvegarder` chaque semaine et téléchargez l'archive : une sauvegarde laissée sur le serveur ne
protège pas d'une panne du serveur. Pour restaurer, arrêtez le site et décompressez l'archive dans le dossier du projet.

## En cas de problème

| Problème | Solution |
|---|---|
| « Bad Request (400) » | Le domaine manque dans `ALLOWED_HOSTS` |
| « Trop de redirections » | Mettez `SSL_REDIRECT=0` dans `.env` et laissez l'hébergeur forcer le HTTPS |
| Formulaires refusés (403) | Le domaine, avec `https://`, manque dans `CSRF_TRUSTED_ORIGINS` |
| Site sans couleurs, ou erreur « Missing staticfiles manifest » | Relancez `collectstatic`, puis rechargez le site |
| « Incident technique » | Lisez le journal : *Error log* (PythonAnywhere) ou `sudo journalctl -u bamzok` |
