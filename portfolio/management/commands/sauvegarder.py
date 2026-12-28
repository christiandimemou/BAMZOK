"""Sauvegarde complète : base de données, images et documents clients dans une seule archive."""
import sqlite3
import tempfile
import zipfile
from contextlib import closing
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import connection
from django.utils import timezone


class Command(BaseCommand):
    help = "Crée une archive ZIP de tout le contenu, à garder en lieu sûr ou à transférer sur le serveur."

    def add_arguments(self, parser):
        parser.add_argument("dossier", nargs="?", default=str(settings.BASE_DIR / "sauvegardes"))

    def handle(self, dossier, **options):
        folder = Path(dossier)
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / f"bamzok-{timezone.localtime():%Y%m%d-%H%M%S}.zip"
        connection.ensure_connection()
        with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
            # L'API de sauvegarde de SQLite donne une copie cohérente, même si le site est en service.
            copy = Path(tmp) / "db.sqlite3"
            with closing(sqlite3.connect(copy)) as out:
                connection.connection.backup(out)
            archive.write(copy, "db.sqlite3")
            for name, root in (("media", settings.MEDIA_ROOT), ("private", settings.PRIVATE_ROOT)):
                for file in sorted(Path(root).rglob("*")):
                    if file.is_file():
                        archive.write(file, f"{name}/{file.relative_to(root).as_posix()}")
        self.stdout.write(self.style.SUCCESS(f"Sauvegarde créée : {target}"))
        self.stdout.write("Elle contient des données personnelles : ne la publiez pas et ne l'ajoutez pas à Git.")
