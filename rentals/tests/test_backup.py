"""Epic 5 story 3: daily backups of the database and photos, kept 14 days (AD-12)."""
import os
import shutil
import sqlite3
import tarfile
import tempfile
import time
from io import StringIO
from pathlib import Path

from django.core.management import call_command
from django.test import TransactionTestCase, override_settings


class BackupTests(TransactionTestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp(prefix="test-backups-"))
        self.media = Path(tempfile.mkdtemp(prefix="test-media-"))
        (self.media / "cars" / "1").mkdir(parents=True)
        (self.media / "cars" / "1" / "a.jpg").write_bytes(b"jpeg")
        self.addCleanup(shutil.rmtree, self.folder, True)
        self.addCleanup(shutil.rmtree, self.media, True)

    def backup(self, debug=True, **kwargs):
        # debug=True: a SQLite backup is only allowed on a PC (the test runner turns debug off).
        with override_settings(MEDIA_ROOT=self.media, DEBUG=debug):
            call_command("backup", dir=str(self.folder), stdout=StringIO(), **kwargs)

    def test_writes_a_database_copy_and_a_photo_archive(self):
        self.backup()
        names = sorted(p.name for p in self.folder.iterdir())
        self.assertEqual(len(names), 2)
        db_file = next(self.folder.glob("db-*.sqlite3"))
        with sqlite3.connect(db_file) as copy:  # a real database with our tables
            tables = {row[0] for row in copy.execute("select name from sqlite_master where type='table'")}
        self.assertIn("rentals_reservation", tables)
        with tarfile.open(next(self.folder.glob("media-*.tar.gz"))) as archive:
            self.assertIn("media/cars/1/a.jpg", archive.getnames())

    def test_removes_backups_older_than_14_days_only(self):
        old = self.folder / "db-2026-01-01.sqlite3"
        recent = self.folder / "media-2026-11-20.tar.gz"
        other = self.folder / "notes.txt"
        for path in (old, recent, other):
            path.write_text("x")
        month_ago = time.time() - 30 * 24 * 3600
        os.utime(old, (month_ago, month_ago))
        os.utime(other, (month_ago, month_ago))
        os.utime(recent, (time.time() - 5 * 24 * 3600,) * 2)
        self.backup()
        self.assertFalse(old.exists())
        self.assertTrue(recent.exists())
        self.assertTrue(other.exists())  # not ours: never deleted

    def test_the_live_site_refuses_to_back_up_a_local_file(self):
        from django.core.management import CommandError
        with self.assertRaises(CommandError):
            self.backup(debug=False)

    def test_mysql_dump_is_a_real_gzip_and_the_password_is_not_on_the_command_line(self):
        import gzip
        from io import BytesIO
        from unittest import mock

        class FakeDump:
            def __init__(self, command, **kwargs):
                FakeDump.command = command
                self.stdout, self.stderr = BytesIO(b"CREATE TABLE x;\n"), BytesIO(b"")
                self.returncode = 0

            def wait(self):
                return 0

        from rentals.management.commands.backup import Command
        db = {"USER": "saeed", "HOST": "db.example.org", "NAME": "saeed$cars", "PASSWORD": "secret-pw"}
        with mock.patch("subprocess.Popen", FakeDump):
            target = Command().dump_mysql(db, self.folder / "db-test.sql.gz")
        with gzip.open(target) as f:
            self.assertEqual(f.read(), b"CREATE TABLE x;\n")
        self.assertNotIn("secret-pw", " ".join(FakeDump.command))
        self.assertTrue(any(a.startswith("--defaults-extra-file=") for a in FakeDump.command))
