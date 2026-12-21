"""
Integrity Checker del FIDE Data Engine.
"""

import sqlite3
from pathlib import Path

from app.core.config import AppConfig


class IntegrityChecker:

    def __init__(self, db_path=None):
        self.database = Path(db_path or AppConfig.FIDE_DB)
        self.connection = sqlite3.connect(self.database)
        self.cursor = self.connection.cursor()

    def check(self):
        tables = {
            row[0]
            for row in self.cursor.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
        if "players" not in tables:
            return False, "No existe la tabla 'players'."
        if "metadata" not in tables:
            return False, "No existe la tabla 'metadata'."

        columns = {
            row[1]
            for row in self.cursor.execute("PRAGMA table_info(players)")
        }
        required = {"fideid", "name", "name_normalized", "country", "rating"}
        missing = required - columns
        if missing:
            return False, (
                "Faltan columnas requeridas en 'players': "
                + ", ".join(sorted(missing))
            )

        real_players = self.cursor.execute(
            "SELECT COUNT(*) FROM players"
        ).fetchone()[0]
        row = self.cursor.execute(
            "SELECT value FROM metadata WHERE key = ?",
            ("imported_players",),
        ).fetchone()
        if row is None:
            return False, "No existe 'imported_players' en metadata."

        try:
            imported = int(row[0])
        except (TypeError, ValueError):
            return False, "El valor 'imported_players' no es un entero."

        if imported != real_players:
            return False, (
                f"Cantidad distinta. Metadata={imported} SQLite={real_players}"
            )
        return True, "Integridad correcta."

    def close(self):
        self.connection.close()
