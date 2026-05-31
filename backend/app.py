"""
app.py - API REST para ecommerce_dam1

Endpoints disponibles:
  GET  /api/stats                 -> Estadísticas generales del dashboard
  GET  /api/productos             -> Listado de productos (paginado)
  GET  /api/productos/<id>        -> Detalle de un producto
  GET  /api/clientes              -> Listado de clientes (paginado)
  GET  /api/clientes/<id>         -> Detalle de un cliente con sus pedidos
  GET  /api/pedidos               -> Listado de pedidos (paginado, filtrable)
  GET  /api/pedidos/<id>          -> Detalle de un pedido con sus líneas
  POST /api/pedidos               -> Crear pedido (usa crear_pedido_1linea)
  GET  /api/categorias            -> Listado de categorías
  GET  /api/valoraciones/<prod>   -> Valoraciones de un producto

Autor del archivo: Jorge Ferrando Alemañ
"""

import json
import decimal
import datetime
from flask import Flask, request, jsonify
from flask_cors import CORS
from db import query, execute, call_proc
from mysql.connector import Error as MySQLError

app = Flask(__name__)
CORS(app)  # Permite que el frontend se conecte desde otro puerto a esta app


# ------------------------------------------------------------------
# Serializador JSON personalizado
# Flask no sabe convertir Decimal ni datetime por defecto
# ------------------------------------------------------------------
class CustomEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, decimal.Decimal):
            return float(obj)
        if isinstance(obj, (datetime.datetime, datetime.date)):
            return obj.isoformat()
        return super().default(obj)

app.json_encoder = CustomEncoder
app.json.encoder = CustomEncoder


# Helper: paginación
def paginate_params():
    """Extrae page y per_page de los query params."""
    page = max(1, request.args.get("page", 1, type=int))
    per_page = min(100, max(1, request.args.get("per_page", 20, type=int)))
    offset = (page - 1) * per_page
    return page, per_page, offset


# Helper: respuesta JSON segura (convierte Decimal/datetime)
def safe_json(data, status=200):
    """Convierte la respuesta a JSON manejando Decimal y datetime."""
    return app.response_class(
        response=json.dumps(data, cls=CustomEncoder, ensure_ascii=False),
        status=status,
        mimetype="application/json"
    )


# ==============
#  ENDPOINTS
# ==============

# --- ESTADÍSTICAS GENERALES (Dashboard) ---

@app.route("/api/stats")
def stats():
    """Devuelve métricas generales para el dashboard."""
    data = {}

    row = query("SELECT COUNT(*) AS total FROM clientes WHERE activo = 1", one=True)
    data["total_clientes"] = row["total"]

    row = query("SELECT COUNT(*) AS total FROM productos WHERE activo = 1", one=True)
    data["total_productos"] = row["total"]

    row = query("SELECT COUNT(*) AS total FROM pedidos", one=True)
    data["total_pedidos"] = row["total"]

    row = query(
        "SELECT COALESCE(SUM(total_neto), 0) AS ingresos "
        "FROM pedidos WHERE estado NOT IN ('CANCELADO')",
        one=True
    )
    data["ingresos_totales"] = row["ingresos"]

    row = query(
        "SELECT COUNT(*) AS total FROM pedidos WHERE estado = 'PENDIENTE'",
        one=True
    )
    data["pedidos_pendientes"] = row["total"]

    # Ventas por mes (últimos 6 meses)
    data["ventas_mensuales"] = query(
        "SELECT DATE_FORMAT(fecha_pedido, '%%Y-%%m') AS mes, "
        "       COUNT(*) AS num_pedidos, "
        "       ROUND(SUM(total_neto), 2) AS ingresos "
        "FROM pedidos "
        "WHERE estado NOT IN ('CANCELADO') "
        "GROUP BY mes ORDER BY mes DESC LIMIT 6"
    )

    # Top 5 productos más vendidos
    data["top_productos"] = query(
        "SELECT pr.id_producto, pr.nombre, pr.precio, "
        "       SUM(lp.cantidad) AS total_vendido "
        "FROM productos pr "
        "INNER JOIN lineas_pedido lp ON pr.id_producto = lp.id_producto "
        "GROUP BY pr.id_producto, pr.nombre, pr.precio "
        "ORDER BY total_vendido DESC LIMIT 5"
    )

    return safe_json(data)


# --- PRODUCTOS ---

@app.route("/api/productos")
def productos_list():
    """Listado paginado de productos. ?search= para buscar por nombre."""
    page, per_page, offset = paginate_params()
    search = request.args.get("search", "").strip()

    if search:
        rows = query(
            "SELECT id_producto, nombre, precio, stock_actual, sku, activo "
            "FROM productos WHERE nombre LIKE %s ORDER BY nombre LIMIT %s OFFSET %s",
            (f"%{search}%", per_page, offset)
        )
        count = query(
            "SELECT COUNT(*) AS total FROM productos WHERE nombre LIKE %s",
            (f"%{search}%",), one=True
        )["total"]
    else:
        rows = query(
            "SELECT id_producto, nombre, precio, stock_actual, sku, activo "
            "FROM productos ORDER BY id_producto LIMIT %s OFFSET %s",
            (per_page, offset)
        )
        count = query("SELECT COUNT(*) AS total FROM productos", one=True)["total"]

    return safe_json({
        "data": rows,
        "page": page,
        "per_page": per_page,
        "total": count
    })


@app.route("/api/productos/<int:pid>")
def producto_detail(pid):
    """Detalle de un producto con sus categorías y rating medio."""
    prod = query(
        "SELECT * FROM productos WHERE id_producto = %s", (pid,), one=True
    )
    if not prod:
        return safe_json({"error": "Producto no encontrado"}, 404)

    # Categorías del producto
    prod["categorias"] = query(
        "SELECT c.id_categoria, c.nombre "
        "FROM categorias c "
        "INNER JOIN producto_categoria pc ON c.id_categoria = pc.id_categoria "
        "WHERE pc.id_producto = %s",
        (pid,)
    )

    # Rating medio
    rating = query(
        "SELECT ROUND(AVG(puntuacion), 1) AS media, COUNT(*) AS total "
        "FROM valoraciones WHERE id_producto = %s",
        (pid,), one=True
    )
    prod["rating_medio"] = rating["media"]
    prod["total_valoraciones"] = rating["total"]

    return safe_json(prod)


# --- CLIENTES ---

@app.route("/api/clientes")
def clientes_list():
    """Listado paginado de clientes. ?search= busca por nombre, apellidos o email."""
    page, per_page, offset = paginate_params()
    search = request.args.get("search", "").strip()

    if search:
        rows = query(
            "SELECT id_cliente, nombre, apellidos, email, telefono, activo "
            "FROM clientes "
            "WHERE nombre LIKE %s OR apellidos LIKE %s OR email LIKE %s "
            "ORDER BY id_cliente LIMIT %s OFFSET %s",
            (f"%{search}%", f"%{search}%", f"%{search}%", per_page, offset)
        )
        count = query(
            "SELECT COUNT(*) AS total FROM clientes "
            "WHERE nombre LIKE %s OR apellidos LIKE %s OR email LIKE %s",
            (f"%{search}%", f"%{search}%", f"%{search}%"), one=True
        )["total"]
    else:
        rows = query(
            "SELECT id_cliente, nombre, apellidos, email, telefono, activo "
            "FROM clientes ORDER BY id_cliente LIMIT %s OFFSET %s",
            (per_page, offset)
        )
        count = query("SELECT COUNT(*) AS total FROM clientes", one=True)["total"]

    return safe_json({
        "data": rows,
        "page": page,
        "per_page": per_page,
        "total": count
    })


@app.route("/api/clientes/<int:cid>")
def cliente_detail(cid):
    """Detalle de un cliente con sus direcciones y últimos pedidos."""
    cli = query(
        "SELECT id_cliente, nombre, apellidos, email, telefono, "
        "       fecha_registro, activo, fecha_nacimiento, genero "
        "FROM clientes WHERE id_cliente = %s",
        (cid,), one=True
    )
    if not cli:
        return safe_json({"error": "Cliente no encontrado"}, 404)

    cli["direcciones"] = query(
        "SELECT id_direccion, alias, direccion, ciudad, provincia, "
        "       codigo_postal, es_principal "
        "FROM direcciones_cliente WHERE id_cliente = %s",
        (cid,)
    )

    cli["pedidos"] = query(
        "SELECT id_pedido, fecha_pedido, estado, total_neto, metodo_pago "
        "FROM pedidos WHERE id_cliente = %s "
        "ORDER BY fecha_pedido DESC LIMIT 10",
        (cid,)
    )

    # Gasto total
    gasto = query(
        "SELECT COALESCE(SUM(total_neto), 0) AS gasto_total "
        "FROM pedidos WHERE id_cliente = %s AND estado NOT IN ('CANCELADO')",
        (cid,), one=True
    )
    cli["gasto_total"] = gasto["gasto_total"]

    return safe_json(cli)


# --- PEDIDOS ---

@app.route("/api/pedidos")
def pedidos_list():
    """Listado paginado de pedidos. ?estado= para filtrar."""
    page, per_page, offset = paginate_params()
    estado = request.args.get("estado", "").strip().upper()

    if estado:
        rows = query(
            "SELECT p.id_pedido, p.fecha_pedido, p.estado, p.total_neto, "
            "       p.metodo_pago, c.nombre, c.apellidos "
            "FROM pedidos p "
            "INNER JOIN clientes c ON p.id_cliente = c.id_cliente "
            "WHERE p.estado = %s "
            "ORDER BY p.fecha_pedido DESC LIMIT %s OFFSET %s",
            (estado, per_page, offset)
        )
        count = query(
            "SELECT COUNT(*) AS total FROM pedidos WHERE estado = %s",
            (estado,), one=True
        )["total"]
    else:
        rows = query(
            "SELECT p.id_pedido, p.fecha_pedido, p.estado, p.total_neto, "
            "       p.metodo_pago, c.nombre, c.apellidos "
            "FROM pedidos p "
            "INNER JOIN clientes c ON p.id_cliente = c.id_cliente "
            "ORDER BY p.fecha_pedido DESC LIMIT %s OFFSET %s",
            (per_page, offset)
        )
        count = query("SELECT COUNT(*) AS total FROM pedidos", one=True)["total"]

    return safe_json({
        "data": rows,
        "page": page,
        "per_page": per_page,
        "total": count
    })


@app.route("/api/pedidos/<int:oid>")
def pedido_detail(oid):
    """Detalle de un pedido con líneas, pago y envío."""
    ped = query(
        "SELECT p.*, c.nombre AS cliente_nombre, c.apellidos AS cliente_apellidos, "
        "       c.email AS cliente_email "
        "FROM pedidos p "
        "INNER JOIN clientes c ON p.id_cliente = c.id_cliente "
        "WHERE p.id_pedido = %s",
        (oid,), one=True
    )
    if not ped:
        return safe_json({"error": "Pedido no encontrado"}, 404)

    ped["lineas"] = query(
        "SELECT lp.*, pr.nombre AS producto_nombre, pr.sku "
        "FROM lineas_pedido lp "
        "INNER JOIN productos pr ON lp.id_producto = pr.id_producto "
        "WHERE lp.id_pedido = %s",
        (oid,)
    )

    ped["pago"] = query(
        "SELECT * FROM pagos WHERE id_pedido = %s ORDER BY fecha_pago DESC LIMIT 1",
        (oid,), one=True
    )

    ped["envio"] = query(
        "SELECT * FROM envios WHERE id_pedido = %s ORDER BY id_envio DESC LIMIT 1",
        (oid,), one=True
    )

    return safe_json(ped)


@app.route("/api/pedidos", methods=["POST"])
def crear_pedido():
    """
    Crea un pedido usando el procedimiento crear_pedido_1linea.

    Body JSON esperado:
    {
        "id_cliente": 1,
        "id_producto": 5,
        "cantidad": 2,
        "metodo_pago": "Tarjeta",
        "id_direccion": null
    }
    """
    body = request.get_json()
    if not body:
        return safe_json({"error": "Se requiere un body JSON"}, 400)

    required = ["id_cliente", "id_producto", "cantidad", "metodo_pago"]
    for field in required:
        if field not in body:
            return safe_json({"error": f"Campo requerido: {field}"}, 400)

    try:
        result = call_proc("crear_pedido_1linea", (
            body["id_cliente"],
            body["id_producto"],
            body["cantidad"],
            body["metodo_pago"],
            body.get("id_direccion")
        ))
        return safe_json({
            "mensaje": "Pedido creado correctamente",
            "resultado": result
        }, 201)
    except MySQLError as e:
        # Los SIGNAL del procedimiento llegan como MySQLError
        return safe_json({"error": str(e)}, 400)


# --- CATEGORÍAS ---

@app.route("/api/categorias")
def categorias_list():
    """Listado de categorías activas con número de productos."""
    rows = query(
        "SELECT c.id_categoria, c.nombre, c.descripcion, c.categoria_padre, "
        "       COUNT(pc.id_producto) AS num_productos "
        "FROM categorias c "
        "LEFT JOIN producto_categoria pc ON c.id_categoria = pc.id_categoria "
        "WHERE c.activa = 1 "
        "GROUP BY c.id_categoria, c.nombre, c.descripcion, c.categoria_padre "
        "ORDER BY c.nombre"
    )
    return safe_json(rows)


# --- VALORACIONES ---

@app.route("/api/valoraciones/<int:pid>")
def valoraciones_producto(pid):
    """Valoraciones de un producto."""
    rows = query(
        "SELECT v.id_valoracion, v.puntuacion, v.titulo, v.comentario, "
        "       v.fecha_valoracion, v.verificada, "
        "       c.nombre AS cliente_nombre "
        "FROM valoraciones v "
        "INNER JOIN clientes c ON v.id_cliente = c.id_cliente "
        "WHERE v.id_producto = %s "
        "ORDER BY v.fecha_valoracion DESC",
        (pid,)
    )
    return safe_json(rows)


#  HEALTH CHECK

@app.route("/api/health")
def health():
    """Comprueba que el servidor y la DB están vivos."""
    try:
        query("SELECT 1", one=True)
        return safe_json({"status": "ok", "database": "connected"})
    except Exception as e:
        return safe_json({"status": "error", "database": str(e)}, 500)


#  ARRANQUE

if __name__ == "__main__":
    print("=" * 50)
    print("  ecommerce_dam1 API - Flask")
    print("  http://localhost:5000/api/health")
    print("=" * 50)
    app.run(debug=True, port=5000)