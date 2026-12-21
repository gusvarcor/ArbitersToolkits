"""Pruebas aisladas para la reparación del motor FIDE.

Estas pruebas solo utilizan archivos temporales y nunca abren data/sqlite/fide.db.
"""

import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.core.config import AppConfig
from app.engine.sti import fide as fide_queries
from app.engine.sti.fide.importer import Importer
from app.engine.sti.fide.integrity_checker import IntegrityChecker
from app.engine.sti.fide.metadata_manager import MetadataManager
from app.engine.sti.fide.schema_builder import SchemaBuilder


class FideRepairTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.database = self.root / "fide-test.db"

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_rebuild_preserves_existing_database_if_initialization_fails(self):
        connection = sqlite3.connect(self.database)
        connection.execute("CREATE TABLE sentinel (value TEXT)")
        connection.execute("INSERT INTO sentinel VALUES ('keep-me')")
        connection.commit()
        connection.close()

        with patch.object(
            SchemaBuilder,
            "create_players_table",
            side_effect=RuntimeError("simulated schema failure"),
        ):
            with self.assertRaises(RuntimeError):
                SchemaBuilder(self.database).rebuild_database()

        connection = sqlite3.connect(self.database)
        value = connection.execute(
            "SELECT value FROM sentinel"
        ).fetchone()[0]
        connection.close()
        self.assertEqual(value, "keep-me")

    def test_importer_uses_explicit_xml_and_database_paths(self):
        xml_file = self.root / "players.xml"
        xml_file.write_text(
            """<?xml version="1.0" encoding="UTF-8"?>
            <players>
              <player>
                <fideid>123456</fideid>
                <name>GARCIA LOPEZ, JUAN</name>
                <country>MEX</country>
                <rating>2100</rating>
                <birthday>19900101</birthday>
              </player>
            </players>
            """,
            encoding="utf-8",
        )

        SchemaBuilder(self.database).initialize()
        imported = Importer(
            xml_file=xml_file,
            db_path=self.database,
            batch_size=1,
        ).import_players()

        self.assertEqual(imported, 1)
        connection = sqlite3.connect(self.database)
        row = connection.execute(
            """
            SELECT fideid, name, name_normalized, country, rating
            FROM players WHERE fideid = 123456
            """
        ).fetchone()
        connection.close()

        self.assertEqual(row[0], 123456)
        self.assertEqual(row[1], "GARCIA LOPEZ, JUAN")
        self.assertEqual(row[2], "garcia lopez juan")
        self.assertEqual(row[3], "MEX")
        self.assertEqual(row[4], 2100)

    def test_sti_queries_use_the_new_players_schema(self):
        SchemaBuilder(self.database).initialize()
        connection = sqlite3.connect(self.database)
        connection.execute(
            """
            INSERT INTO players (fideid, name, name_normalized, country, rating)
            VALUES (123456, 'GARCIA LOPEZ, JUAN', 'garcia lopez juan', 'MEX', 2100)
            """
        )
        connection.commit()
        connection.close()

        with patch.object(AppConfig, "FIDE_DB", self.database):
            result = fide_queries.buscar_por_apellidos("GARCIA", "LOPEZ")
            self.assertEqual(
                result,
                [(123456, "GARCIA LOPEZ, JUAN", "MEX", 2100)],
            )
            by_id = fide_queries.buscar_por_id(123456)
            self.assertEqual(
                by_id,
                (123456, "GARCIA LOPEZ, JUAN", "MEX", 2100),
            )

    def test_integrity_checker_accepts_isolated_database(self):
        SchemaBuilder(self.database).initialize()
        metadata = MetadataManager(self.database)
        metadata.set("imported_players", 0)
        metadata.close()

        checker = IntegrityChecker(self.database)
        try:
            ok, message = checker.check()
        finally:
            checker.close()

        self.assertTrue(ok, message)


if __name__ == "__main__":
    unittest.main()
