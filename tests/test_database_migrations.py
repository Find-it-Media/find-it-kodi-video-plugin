"""Forward-only database migration coverage."""

import sqlite3
import tempfile
import unittest
from pathlib import Path

from resources.lib.cache.database import Database


class DatabaseMigrationTests(unittest.TestCase):
    def test_version_two_database_migrates_to_catalog_preferences(self) -> None:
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
                self.assertEqual(3, version)
                self.assertIsNotNone(table)
            finally:
                database.close()


if __name__ == "__main__":
    unittest.main()
