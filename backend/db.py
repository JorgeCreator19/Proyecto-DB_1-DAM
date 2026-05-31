"""
db.py - Módulo de conexión segura a MariaDB para el backend Flask.

Reutiliza el patrón de seguridad usado de secure_db.py:
  - Credenciales en .env
  - Consultas parametrizadas (anti SQL Injection)
  - Pool de conexiones
  - Context managers para gestión automática
"""

import os
import re
import logging
from contextlib import contextmanager
from dotenv import load_dotenv
import mysql.connector
from mysql.connector import pooling, Error as MySQLError

load_dotenv()

logger = logging.getLogger(__name__)

DB_CONFIG = {
    "host":      os.getenv("DB_HOST", "localhost"),
    "port":      int(os.getenv("DB_PORT", "3306")),
    "user":      os.getenv("DB_USER"),
    "password":  os.getenv("DB_PASSWORD"),
    "database":  os.getenv("DB_NAME", "ecommerce_dam1"),
    "charset":   "utf8mb4",
    "collation": "utf8mb4_unicode_ci",
    "autocommit": False,
}

if not DB_CONFIG["user"] or not DB_CONFIG["password"]:
    raise EnvironmentError(
        "Crea un archivo backend/.env con DB_USER y DB_PASSWORD"
    )

pool = pooling.MySQLConnectionPool(
    pool_name="flask_pool",
    pool_size=5,
    pool_reset_session=True,
    **DB_CONFIG
)

# Helpers

@contextmanager
def get_conn():
    """Obtiene conexión del pool y la devuelve al terminar."""
    conn = pool.get_connection()
    try:
        yield conn
    finally:
        if conn.is_connected():
            conn.close()


def query(sql: str, params: tuple = None, one: bool = False):
    """SELECT seguro. Esta devuelve lista de dicts o un solo dict."""
    with get_conn() as conn:
        cur = conn.cursor(dictionary=True)
        cur.execute(sql, params)
        result = cur.fetchone() if one else cur.fetchall()
        cur.close()
        return result


def execute(sql: str, params: tuple = None) -> int:
    """INSERT/UPDATE/DELETE seguro con COMMIT."""
    with get_conn() as conn:
        cur = conn.cursor()
        try:
            cur.execute(sql, params)
            conn.commit()
            rows = cur.rowcount
            return rows
        except MySQLError:
            conn.rollback()
            raise
        finally:
            cur.close()


def call_proc(name: str, params: tuple = None) -> list:
    """Ejecuta un procedimiento almacenado de forma segura."""
    if not re.match(r"^[a-zA-Z_]\w*$", name):
        raise ValueError(f"Nombre de procedimiento inválido: {name}")
    with get_conn() as conn:
        cur = conn.cursor(dictionary=True)
        try:
            cur.callproc(name, params or ())
            conn.commit()
            results = []
            for rs in cur.stored_results():
                results.extend(rs.fetchall())
            return results
        except MySQLError:
            conn.rollback()
            raise
        finally:
            cur.close()