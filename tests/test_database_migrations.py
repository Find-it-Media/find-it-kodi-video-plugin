"""Forward-only database migration coverage."""

import sqlite3
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from resources.lib.cache.database import Database


class DatabaseMigrationTests(unittest.TestCase):
    def test_fresh_database_can_be_opened_by_concurrent_widgets(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "findit.db"
            barrier = threading.Barrier(8)

            def open_database(_index):
                barrier.wait()
                database = Database(path)
                try:
                    return database.connection.execute(
                        "SELECT version FROM schema_version"
                    ).fetchone()[0]
                finally:
                    database.close()

            with ThreadPoolExecutor(max_workers=8) as executor:
                versions = list(executor.map(open_database, range(8)))

            self.assertEqual([4] * 8, versions)

    def test_version_two_database_migrates_to_current_schema(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "findit.db"
            connection = sqlite3.connect(path)
            connection.execute("CREATE TABLE schema_version (version INTEGER NOT NULL)")
            connection.execute("INSERT INTO schema_version(version) VALUES (2)")
            connection.commit()
            connection.close()

            database = Database(path)
            try:
                version = database.connection.execute(
                    "SELECT version FROM schema_version"
                ).fetchone()[0]
                table = database.connection.execute(
                    "SELECT name FROM sqlite_master "
                    "WHERE type = 'table' AND name = 'catalog_preferences'"
                ).fetchone()
                enrichment = database.connection.execute(
                    "SELECT name FROM sqlite_master "
                    "WHERE type = 'table' AND name = 'enrichment_state'"
                ).fetchone()
                self.assertEqual(4, version)
                self.assertIsNotNone(table)
                self.assertIsNotNone(enrichment)
            finally:
                database.close()


if __name__ == "__main__":
    unittest.main()
