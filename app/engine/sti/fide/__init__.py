"""
API pública de consultas FIDE para el motor STI.

Este directorio es un paquete Python; por ello, las funciones que
consume STIEngine deben exportarse desde aquí. El archivo hermano
sti/fide.py queda como implementación histórica y no es el punto
de importación de este paquete.
"""

import sqlite3

from app.core.config import AppConfig
from app.engine.sti.normalizador import normalizar_nombre_fide


def conectar():
    """Abre una conexión con la base FIDE configurada."""
    return sqlite3.connect(AppConfig.FIDE_DB)


def buscar_por_nombre(nombre, limite=30):
    """Busca por nombre y devuelve (fideid, nombre, pais, elo)."""
    texto = normalizar_nombre_fide(nombre)
    if not texto:
        return []
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute(
            """
            SELECT fideid, name, country, rating
            FROM players
            WHERE name_normalized LIKE ?
            ORDER BY name
            LIMIT ?
            """,
            (f"%{texto}%", limite),
        )
        return cursor.fetchall()
    finally:
        conexion.close()


def buscar_por_apellidos(apellido_paterno, apellido_materno="", limite=30):
    """Busca candidatos por apellidos normalizados."""
    texto = normalizar_nombre_fide(
        f"{apellido_paterno} {apellido_materno}"
    ).strip()
    if not texto:
        return []
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute(
            """
            SELECT fideid, name, country, rating
            FROM players
            WHERE name_normalized LIKE ?
            ORDER BY name
            LIMIT ?
            """,
            (f"%{texto}%", limite),
        )
        return cursor.fetchall()
    finally:
        conexion.close()


def buscar_por_id(fideid):
    """Busca un jugador por ID FIDE."""
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        cursor.execute(
            """
            SELECT fideid, name, country, rating
            FROM players
            WHERE fideid = ?
            """,
            (fideid,),
        )
        return cursor.fetchone()
    finally:
        conexion.close()


def buscar_por_nombre_y_nacimiento(nombre, nacimiento=None, limite=20):
    """Busca por nombre y opcionalmente por fecha de nacimiento."""
    texto = normalizar_nombre_fide(nombre)
    if not texto:
        return []
    conexion = conectar()
    try:
        cursor = conexion.cursor()
        if nacimiento:
            cursor.execute(
                """
                SELECT fideid, name, country, rating, birthday
                FROM players
                WHERE name_normalized LIKE ? AND birthday = ?
                ORDER BY name
                LIMIT ?
                """,
                (f"%{texto}%", nacimiento, limite),
            )
        else:
            cursor.execute(
                """
                SELECT fideid, name, country, rating, birthday
                FROM players
                WHERE name_normalized LIKE ?
                ORDER BY name
                LIMIT ?
                """,
                (f"%{texto}%", limite),
            )
        return cursor.fetchall()
    finally:
        conexion.close()


__all__ = [
    "buscar_por_nombre",
    "buscar_por_apellidos",
    "buscar_por_id",
    "buscar_por_nombre_y_nacimiento",
]
