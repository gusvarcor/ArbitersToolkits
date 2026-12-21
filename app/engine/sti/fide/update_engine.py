"""
Update Engine del FIDE Data Engine.

Descarga e importa en una base temporal. La base vigente solo se
reemplaza después de importar y validar correctamente los datos.
"""

import os
import tempfile
from datetime import datetime
from pathlib import Path

from app.core.config import AppConfig
from app.core.result import EngineResult
from app.engine.sti.fide.downloader import Downloader
from app.engine.sti.fide.schema_builder import SchemaBuilder
from app.engine.sti.fide.snapshot_manager import SnapshotManager
from app.engine.sti.fide.importer import Importer
from app.engine.sti.fide.metadata_manager import MetadataManager
from app.engine.sti.fide.integrity_checker import IntegrityChecker


class UpdateEngine:

    def __init__(self):
        self.downloader = Downloader()
        self.snapshot = SnapshotManager()
        self.schema = SchemaBuilder()
        self.importer = Importer()

    def update(self):
        temporary_db = None
        try:
            # 1. Descargar y conservar la ruta exacta del XML obtenido.
            result = self.downloader.download_latest()
            if not result.success:
                return result
            if not result.file_path:
                return EngineResult.fail(
                    "La descarga terminó sin devolver la ruta del XML."
                )

            xml_path = Path(result.file_path)
            if not xml_path.is_file():
                return EngineResult.fail(
                    f"No existe el XML descargado: {xml_path}"
                )

            # 2. Preparar una base nueva, sin tocar la base vigente.
            AppConfig.SQLITE_DIR.mkdir(parents=True, exist_ok=True)
            fd, temporary_name = tempfile.mkstemp(
                prefix="fide-update-",
                suffix=".db",
                dir=AppConfig.SQLITE_DIR,
            )
            os.close(fd)
            temporary_db = Path(temporary_name)

            SchemaBuilder(temporary_db).initialize()

            # 3. Importar explícitamente el XML descargado a la base temporal.
            importer = Importer(
                xml_file=xml_path,
                db_path=temporary_db,
            )
            imported = importer.import_players()
            if imported <= 0:
                return EngineResult.fail(
                    "La importación no produjo jugadores; se conservó la base anterior."
                )

            # 4. Escribir metadata en la base temporal.
            metadata = MetadataManager(temporary_db)
            try:
                metadata.set("imported_players", imported)
                metadata.set("fide_list", xml_path.parent.name)
                metadata.set("source_xml", xml_path.name)
                metadata.set("schema_version", SchemaBuilder.get_schema_version())
            finally:
                metadata.close()

            # 5. Validar completamente antes de reemplazar la base vigente.
            checker = IntegrityChecker(temporary_db)
            try:
                ok, message = checker.check()
            finally:
                checker.close()
            if not ok:
                return EngineResult.fail(
                    f"Falló la validación de la nueva base: {message}. "
                    "Se conservó la base anterior."
                )

            # 6. Respaldar la base actual. Si falla el respaldo, no se sustituye.
            current_db = Path(AppConfig.FIDE_DB)
            if current_db.exists():
                label = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
                self.snapshot.create_snapshot(label)

            # 7. Reemplazo atómico en el mismo directorio/volumen.
            os.replace(temporary_db, current_db)
            temporary_db = None

            return EngineResult.ok(
                message="Actualización FIDE completada y validada.",
                data=imported,
                file_path=current_db,
            )

        except Exception as ex:
            return EngineResult.fail(
                message=(
                    f"No se pudo completar la actualización FIDE: {ex}. "
                    "La base anterior no se reemplazó."
                ),
                error=ex,
            )
        finally:
            if temporary_db is not None and temporary_db.exists():
                try:
                    temporary_db.unlink()
                except OSError:
                    pass
