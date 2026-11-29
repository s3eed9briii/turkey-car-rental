"""manage.py backup: a dated copy of the database and the car photos (architecture AD-12).

On PythonAnywhere a daily scheduled task runs:
    cd ~/turkey-car-rental && .venv/bin/python manage.py backup
It writes  db-YYYY-MM-DD.sql.gz  (MySQL, via mysqldump) or  db-YYYY-MM-DD.sqlite3  (your PC)
and  media-YYYY-MM-DD.tar.gz  into ~/backups/, then deletes backups older than 14 days.
"""
import gzip
import os
import subprocess
import tarfile
import time
from datetime import date
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection

PREFIXES = ("db-", "media-")


class Command(BaseCommand):
    help = "Back up the database and car photos into a folder, keeping the last N days."

    def add_arguments(self, parser):
        parser.add_argument("--dir", default=str(Path.home() / "backups"), help="where to put the backups")
        parser.add_argument("--keep", type=int, default=14, help="days of backups to keep")

    def handle(self, *args, dir, keep, **options):
        folder = Path(dir)
        folder.mkdir(parents=True, exist_ok=True)
        today = date.today().isoformat()
        db_file = self.back_up_database(folder, today)
        media_file = self.back_up_media(folder, today)
        removed = self.remove_old(folder, keep)
        self.stdout.write(self.style.SUCCESS(
            f"Saved {db_file.name} and {media_file.name}; removed {removed} old file(s)."))

    def back_up_database(self, folder, today):
        db = settings.DATABASES["default"]
        if connection.vendor == "mysql":
            target = folder / f"db-{today}.sql.gz"
            command = ["mysqldump", "--single-transaction", "--no-tablespaces",
                       "--user", db["USER"], "--host", db["HOST"], db["NAME"]]
            # The password goes in the environment, never on the command line (other users can see that).
            env = {**os.environ, "MYSQL_PWD": db["PASSWORD"]}
            with gzip.open(target, "wb") as out:
                result = subprocess.run(command, stdout=out, stderr=subprocess.PIPE, env=env)
            if result.returncode != 0:
                target.unlink(missing_ok=True)
                raise CommandError(f"mysqldump failed: {result.stderr.decode(errors='replace').strip()}")
            return target
        if connection.vendor == "sqlite":
            target = folder / f"db-{today}.sqlite3"
            connection.ensure_connection()
            # SQLite's own backup copies a consistent snapshot even while the site runs.
            import sqlite3
            source = sqlite3.connect(db["NAME"])
            with sqlite3.connect(target) as copy:
                source.backup(copy)
            source.close()
            return target
        raise CommandError(f"Don't know how to back up a {connection.vendor} database.")

    def back_up_media(self, folder, today):
        target = folder / f"media-{today}.tar.gz"
        media = Path(settings.MEDIA_ROOT)
        with tarfile.open(target, "w:gz") as archive:
            if media.exists():
                archive.add(media, arcname="media")
        return target

    def remove_old(self, folder, keep):
        cutoff = time.time() - keep * 24 * 60 * 60
        removed = 0
        for path in folder.iterdir():
            if path.is_file() and path.name.startswith(PREFIXES) and path.stat().st_mtime < cutoff:
                path.unlink()
                removed += 1
        return removed

