"""
Schema Builder del FIDE Data Engine.

Permite inicializar una base de datos en una ruta explícita. Las
reconstrucciones se preparan en un archivo temporal y se sustituyen
solo cuando el nuevo esquema quedó creado correctamente.
"""

import os
import sqlite3
import tempfile
from pathlib import Path

from app.core.config import AppConfig


class SchemaBuilder:

    def __init__(self, db_path=None):
        self.database = Path(db_path or AppConfig.FIDE_DB)

    def initialize(self):
        """Crea la estructura de la base indicada."""
        self.database.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.database)
        try:
            self.create_players_table(connection)
            self.create_metadata_table(connection)
            self.create_indexes(connection)
            connection.commit()
        finally:
            connection.close()

    def rebuild_database(self):
        """
        Reconstruye la base mediante un archivo temporal.

        El archivo existente no se elimina hasta que el nuevo esquema
        se haya creado correctamente.
        """
        self.database.parent.mkdir(parents=True, exist_ok=True)
        fd, temporary_name = tempfile.mkstemp(
            prefix=f"{self.database.stem}-",
            suffix=".tmp",
            dir=self.database.parent,
        )
        os.close(fd)
        temporary = Path(temporary_name)
        try:
            builder = SchemaBuilder(temporary)
            builder.initialize()
            os.replace(temporary, self.database)
        finally:
            if temporary.exists():
                temporary.unlink()

    @staticmethod
    def create_players_table(connection):
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS players (
                fideid INTEGER PRIMARY KEY,
                name TEXT,
                name_normalized TEXT,
                country TEXT,
                sex TEXT,
                title TEXT,
                w_title TEXT,
                o_title TEXT,
                foa_title TEXT,
                rating INTEGER,
                games INTEGER,
                k INTEGER,
                rapid_rating INTEGER,
                rapid_games INTEGER,
                rapid_k INTEGER,
                blitz_rating INTEGER,
                blitz_games INTEGER,
                blitz_k INTEGER,
                birthday INTEGER,
                flag TEXT
            );
            """
        )

    @staticmethod
    def create_metadata_table(connection):
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS metadata (
                key TEXT PRIMARY KEY,
                value TEXT
            );
            """
        )

    @staticmethod
    def create_indexes(connection):
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_players_name ON players(name);"
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_players_name_normalized "
            "ON players(name_normalized);"
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_players_country ON players(country);"
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_players_rating ON players(rating);"
        )

    @staticmethod
    def get_schema_version():
        return 2
