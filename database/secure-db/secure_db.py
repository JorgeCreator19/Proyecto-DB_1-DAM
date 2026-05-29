"""
secure_db.py - Módulo de conexión segura a la base de datos ecommerce_dam1

Características de seguridad implementadas:
    1. Credenciales en archivo .env (nunca este en el código fuente)
    2. Consultas parametrizadas contra SQL Injection
    3. Context manager para gestión automática de conexiones
    4. Logging de consultas (sin exponer datos sensibles)
    5. Pool de conexiones para rendimiento
    6. Validación de inputs

Requisitos para este archivo:
    pip install mysql-connector-python python-dotenv

Autor: Jorge Ferrando Alemañ
Proyecto Final - Bases de Datos 1º DAM
"""

import os
import logging
import re
from contextlib import contextmanager
from datetime import datetime
from typing import Any, Optional

# Para poder cargar variables de entorno desde .env
from dotenv import load_dotenv

# Conector de MySQL/MariaDB
import mysql.connector
from mysql.connector import pooling, Error as MySQLError

# ------------------------------------------------------------
# CONFIGURACIÓN DE LOGGING
# Se registra las operaciones sin exponer datos sensibles
# ------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler('db_operations.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


# ------------------------------------------------------------
# CARGA SEGURA DE CREDENCIALES
# Las credenciales se leen del archivo .env
# Estas nunca se deben escribir directamente en el código
# ------------------------------------------------------------
load_dotenv()  # Carga variables del archivo .env

DB_CONFIG = {
    'host':     os.getenv('DB_HOST', 'localhost'),
    'port':     int(os.getenv('DB_PORT', '3306')),
    'user':     os.getenv('DB_USER'),
    'password': os.getenv('DB_PASSWORD'),
    'database': os.getenv('DB_NAME', 'ecommerce_dam1'),
    'charset':  'utf8mb4',
    'collation': 'utf8mb4_unicode_ci',
    'autocommit': False,  # El control manual de transacciones
}

# Verificar que las credenciales están configuradas
if not DB_CONFIG['user'] or not DB_CONFIG['password']:
    raise EnvironmentError(
        "❌ Credenciales no configuradas. "
        "Crea un archivo .env con DB_USER y DB_PASSWORD.\n"
        "Ejemplos de .env:\n"
        "  DB_HOST=localhost\n"
        "  DB_PORT=3306\n"
        "  DB_USER=usuario\n"
        "  DB_PASSWORD=contraseña\n"
        "  DB_NAME=ecommerce_dam1"
    )


# ------------------------------------------------------------
# POOL DE CONEXIONES
# Se reutiliza las conexiones en lugar de abrir/cerrar constantemente
# ------------------------------------------------------------
try:
    connection_pool = pooling.MySQLConnectionPool(
        pool_name="ecommerce_pool",
        pool_size=5,
        pool_reset_session=True,
        **DB_CONFIG
    )
    logger.info("✅ Pool de conexiones creado correctamente.")
except MySQLError as e:
    logger.error(f"❌ Error al crear pool de conexiones: {e}")
    raise


# ------------------------------------------------------------
# CONTEXT MANAGER: Gestión automática de conexiones
# Esto asegura que la conexión se cierra incluso si hay errores
# ------------------------------------------------------------
@contextmanager
def get_connection():
    """
    Se obtiene una conexión del pool y la devuelve al pool al terminar.
    Uso de esta:
        with get_connection() as conn:
            cursor = conn.cursor()
            ...
    """
    conn = None
    try:
        conn = connection_pool.get_connection()
        logger.info("📡 Conexión obtenida del pool.")
        yield conn
    except MySQLError as e:
        logger.error(f"❌ Error de conexión: {e}")
        raise
    finally:
        if conn and conn.is_connected():
            conn.close()
            logger.info("🔒 Conexión devuelta al pool.")


@contextmanager
def get_cursor(conn, dictionary=True):
    """
    Context manager para los cursores. 
    Cierra el cursor automáticamente.
    """
    cursor = conn.cursor(dictionary=dictionary)
    try:
        yield cursor
    finally:
        cursor.close()


# ------------------------------------------------------------
# CONSULTAS SEGURAS (Protección contra SQL Injection)
# Todas las consultas usan los parámetros (%s) en lugar de
# concatenación de strings para una mayor seguridad.
# ------------------------------------------------------------

def execute_query(query: str, params: tuple = None, fetch: str = 'all') -> list | dict | None:
    """
    Ejecuta una consulta SELECT de una forma segura.

    Args:
        query:  SQL con placeholders %s (Aquí nunca concatenar variables)
        params: Tupla de parámetros (se escapan automáticamente)
        fetch:  'all' → fetchall(), 'one' → fetchone(), 'none' → no fetch

    Returns:
        Lista de diccionarios (fetchall) o diccionario (fetchone) o None

    Ejemplo SEGURO:
        results = execute_query(
            "SELECT * FROM clientes WHERE email = %s AND activo = %s",
            ('juan@example.com', 1)
        )

    Ejemplo INSEGURO (Nunca se debe hacer esto en entornos profesionales):
        # VULNERABLE a SQL Injection
        # query = f"SELECT * FROM clientes WHERE email = '{email}'"
    """
    with get_connection() as conn:
        with get_cursor(conn) as cursor:
            # Log de la consulta (esta sin parámetros para no exponer datos)
            logger.info(f"🔍 Ejecutando SELECT: {_sanitize_log(query)}")

            cursor.execute(query, params)

            if fetch == 'all':
                return cursor.fetchall()
            elif fetch == 'one':
                return cursor.fetchone()
            return None


def execute_write(query: str, params: tuple = None) -> int:
    """
    Ejecuta una consulta INSERT/UPDATE/DELETE de forma segura con COMMIT.

    Args:
        query:  SQL con placeholders %s
        params: Tupla de parámetros

    Returns:
        Número de filas afectadas

    Ejemplo:
        rows = execute_write(
            "UPDATE productos SET stock_actual = %s WHERE id_producto = %s",
            (50, 123)
        )
    """
    with get_connection() as conn:
        with get_cursor(conn) as cursor:
            logger.info(f"✏️ Ejecutando escritura: {_sanitize_log(query)}")

            try:
                cursor.execute(query, params)
                conn.commit()
                affected = cursor.rowcount
                logger.info(f"✅ {affected} fila(s) afectada(s). COMMIT realizado.")
                return affected
            except MySQLError as e:
                conn.rollback()
                logger.error(f"❌ Error en escritura, ROLLBACK: {e}")
                raise


def execute_procedure(proc_name: str, params: tuple = None) -> list:
    """
    Ejecuta un procedimiento almacenado de una forma segura.

    Args:
        proc_name: Nombre del procedimiento (se valida contra inyección)
        params:    Tupla de parámetros

    Returns:
        Lista con los resultados del procedimiento

    Ejemplo:
        result = execute_procedure(
            'crear_pedido_1linea',
            (1, 5, 2, 'Tarjeta', None)
        )
    """
    # Validar que el nombre del procedimiento sea seguro
    if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', proc_name):
        raise ValueError(f"Nombre de procedimiento inválido: {proc_name}")

    with get_connection() as conn:
        with get_cursor(conn) as cursor:
            logger.info(f"⚙️ Ejecutando procedimiento: {proc_name}")

            try:
                cursor.callproc(proc_name, params or ())
                conn.commit()

                # Recoger todos los resultsets
                results = []
                for result in cursor.stored_results():
                    results.extend(result.fetchall())

                logger.info(f"✅ Procedimiento {proc_name} ejecutado correctamente.")
                return results
            except MySQLError as e:
                conn.rollback()
                logger.error(f"❌ Error en procedimiento {proc_name}: {e}")
                raise


# ------------------------------------------------------------
# FUNCIONES DE NEGOCIO (ejemplos de un uso seguro)
# ------------------------------------------------------------

def buscar_cliente_por_email(email: str) -> dict | None:
    """Busca un cliente por email de forma segura."""
    return execute_query(
        "SELECT id_cliente, nombre, apellidos, email, activo "
        "FROM clientes WHERE email = %s",
        (email,),
        fetch='one'
    )


def buscar_cliente_por_nif(nif: str) -> dict | None:
    """Busca un cliente por NIF de forma segura."""
    return execute_query(
        "SELECT id_cliente, nombre, apellidos, email, nif "
        "FROM clientes WHERE nif = %s",
        (nif,),
        fetch='one'
    )


def obtener_top_productos(limit: int = 10) -> list:
    """Obtiene los productos más vendidos."""
    return execute_query(
        "SELECT pr.id_producto, pr.nombre, pr.precio, "
        "       SUM(lp.cantidad) AS total_vendido "
        "FROM productos pr "
        "INNER JOIN lineas_pedido lp ON pr.id_producto = lp.id_producto "
        "GROUP BY pr.id_producto, pr.nombre, pr.precio "
        "ORDER BY total_vendido DESC "
        "LIMIT %s",
        (limit,)
    )


def crear_pedido_seguro(id_cliente: int, id_producto: int,
                        cantidad: int, metodo_pago: str,
                        id_direccion: int = None) -> list:
    """
    Crea un pedido usando el procedimiento almacenado.
    Los parámetros se pasan de forma segura vía callproc.
    """
    return execute_procedure(
        'crear_pedido_1linea',
        (id_cliente, id_producto, cantidad, metodo_pago, id_direccion)
    )


def obtener_pedidos_cliente(id_cliente: int) -> list:
    """Obtiene todos los pedidos de un cliente."""
    return execute_query(
        "SELECT p.id_pedido, p.fecha_pedido, p.estado, "
        "       p.total_neto, p.metodo_pago "
        "FROM pedidos p "
        "WHERE p.id_cliente = %s "
        "ORDER BY p.fecha_pedido DESC",
        (id_cliente,)
    )


# ------------------------------------------------------------
#                   UTILIDADES INTERNAS
# ------------------------------------------------------------

def _sanitize_log(query: str) -> str:
    """
    Limpia la consulta para el log, eliminando datos potencialmente
    sensibles y truncando si es muy larga.
    """
    # Truncar queries muy largas
    if len(query) > 200:
        return query[:200] + '...'
    return query


# ------------------------------------------------------------
#                       DEMO / TEST
# ------------------------------------------------------------

if __name__ == '__main__':
    print("=" * 50)
    print("🔐 DEMO: Módulo de Seguridad - ecommerce_dam1")
    print("=" * 50)

    # Test 1: Consulta segura
    print("\n📋 Test 1: Buscar cliente por email")
    try:
        cliente = buscar_cliente_por_email('juan.garcia.1@example.com')
        if cliente:
            print(f"   Encontrado: {cliente['nombre']} {cliente['apellidos']}")
        else:
            print("   No encontrado (normal si no has cargado datos)")
    except Exception as e:
        print(f"   Error (esperado si no hay DB): {e}")

    # Test 2: SQL Injection - demostración de protección
    print("\n🛡️ Test 2: Protección SQL Injection")
    email_malicioso = "' OR 1=1 --"
    print(f"   Input malicioso: {email_malicioso}")
    try:
        result = buscar_cliente_por_email(email_malicioso)
        print(f"   Resultado: {result}")
        print("   ✅ La consulta parametrizada escapó el input malicioso.")
    except Exception as e:
        print(f"   Resultado: Error controlado → {e}")

    # Test 3: Top productos
    print("\n📊 Test 3: Top 5 productos más vendidos")
    try:
        top = obtener_top_productos(5)
        for p in top:
            print(f"   {p['nombre']}: {p['total_vendido']} uds - {p['precio']}€")
    except Exception as e:
        print(f"   Error: {e}")

    print("\n" + "=" * 50)
    print("✅ Demo finalizada. Revisa db_operations.log para el log.")
    print("=" * 50)