"""
Consultas de jugadores FIDE utilizadas por el motor STI.

El Data Engine almacena los datos en la tabla players. Las consultas
mantienen la forma de tupla que consume actualmente STIEngine.
"""

import sqlite3

from app.core.config import AppConfig
from app.engine.sti.normalizador import normalizar_nombre_fide


RUTA_DB = AppConfig.FIDE_DB


def conectar():
    """Abre una conexión con la base FIDE."""
    return sqlite3.connect(RUTA_DB)


def buscar_por_nombre(nombre, limite=30):
    """Busca por nombre y devuelve (fideid, nombre, pais, elo)."""
    texto = normalizar_nombre_fide(nombre)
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
    """Busca un jugador por ID FIDE y conserva la tupla STI."""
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
    """
    Busca por nombre y opcionalmente por año de nacimiento.
    Devuelve (fideid, nombre, pais, elo, nacimiento).
    """
    texto = normalizar_nombre_fide(nombre)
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
