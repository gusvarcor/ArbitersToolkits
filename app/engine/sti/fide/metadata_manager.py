"""
Metadata Manager del FIDE Data Engine.
"""

import sqlite3
from pathlib import Path

from app.core.config import AppConfig


class MetadataManager:

    def __init__(self, db_path=None):
        self.database = Path(db_path or AppConfig.FIDE_DB)
        self.connection = sqlite3.connect(self.database)
        self.cursor = self.connection.cursor()

    def set(self, key, value):
        self.cursor.execute(
            """
            INSERT OR REPLACE INTO metadata (key, value)
            VALUES (?, ?)
            """,
            (key, str(value)),
        )
        self.connection.commit()

    def get(self, key):
        self.cursor.execute(
            "SELECT value FROM metadata WHERE key = ?",
            (key,),
        )
        row = self.cursor.fetchone()
        return None if row is None else row[0]

    def get_all(self):
        self.cursor.execute(
            "SELECT key, value FROM metadata ORDER BY key"
        )
        return dict(self.cursor.fetchall())

    def close(self):
        self.connection.close()
