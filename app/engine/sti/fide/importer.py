"""
Importer del FIDE Data Engine.

Coordina XMLReader y SQLiteWriter sin depender de rutas implícitas.
"""

from app.engine.sti.fide.readers.xml_reader import XMLReader
from app.engine.sti.fide.writers.sqlite_writer import SQLiteWriter


class Importer:

    def __init__(self, limit=None, batch_size=10000, xml_file=None, db_path=None):
        self.limit = limit
        self.batch_size = batch_size
        self.xml_file = xml_file
        self.db_path = db_path

    def import_players(self):
        reader = XMLReader(xml_file=self.xml_file, limit=self.limit)
        writer = SQLiteWriter(
            batch_size=self.batch_size,
            db_path=self.db_path,
        )
        imported = 0
        try:
            for player in reader:
                writer.add(player)
                imported += 1
            writer.flush()
        finally:
            writer.close()
        return imported
