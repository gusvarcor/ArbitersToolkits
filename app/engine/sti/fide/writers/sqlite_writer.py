"""
SQLite Writer del FIDE Data Engine.
"""

import sqlite3
from pathlib import Path

from app.core.config import AppConfig
from app.engine.sti.normalizador import normalizar_nombre_fide


class SQLiteWriter:

    def __init__(self, batch_size=1000, db_path=None):
        self.batch_size = batch_size
        self.database = Path(db_path or AppConfig.FIDE_DB)
        self.database.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(self.database)
        self.cursor = self.connection.cursor()
        self.buffer = []

    def add(self, player):
        self.buffer.append(self._player_to_tuple(player))
        if len(self.buffer) >= self.batch_size:
            self.flush()

    def flush(self):
        if not self.buffer:
            return
        self.cursor.executemany(
            """
            INSERT OR REPLACE INTO players
            (
                fideid, name, name_normalized, country, sex, title,
                w_title, o_title, foa_title, rating, games, k,
                rapid_rating, rapid_games, rapid_k, blitz_rating,
                blitz_games, blitz_k, birthday, flag
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            self.buffer,
        )
        self.connection.commit()
        self.buffer.clear()

    def close(self):
        try:
            self.flush()
        finally:
            self.connection.close()

    def _player_to_tuple(self, player):
        name = player.get("name") or ""
        return (
            self._to_int(player.get("fideid")),
            name,
            normalizar_nombre_fide(name),
            player.get("country"),
            player.get("sex"),
            player.get("title"),
            player.get("w_title"),
            player.get("o_title"),
            player.get("foa_title"),
            self._to_int(player.get("rating")),
            self._to_int(player.get("games")),
            self._to_int(player.get("k")),
            self._to_int(player.get("rapid_rating")),
            self._to_int(player.get("rapid_games")),
            self._to_int(player.get("rapid_k")),
            self._to_int(player.get("blitz_rating")),
            self._to_int(player.get("blitz_games")),
            self._to_int(player.get("blitz_k")),
            self._to_int(player.get("birthday")),
            player.get("flag"),
        )

    @staticmethod
    def _to_int(value):
        if value is None:
            return None
        value = str(value).strip()
        if not value:
            return None
        try:
            return int(value)
        except (TypeError, ValueError):
            return None
