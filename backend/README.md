# Backend API - ecommerce_dam1

API REST con Flask para la base de datos del proyecto final.

## Instalación rápida

```bash
cd backend

# Instalar dependencias
pip install -r requirements.txt

# Configurar credenciales
cp env.example .env
# Editar .env con los datos de MariaDB

# Arrancar el servidor
python app.py
```

El servidor arranca en `http://localhost:5000`.

## Endpoints

| Método | Ruta                       | Descripción                          |
|--------|----------------------------|--------------------------------------|
| GET    | `/api/health`              | Health check (DB conectada)          |
| GET    | `/api/stats`               | Estadísticas para el dashboard       |
| GET    | `/api/productos`           | Listado paginado (?search=, ?page=)  |
| GET    | `/api/productos/<id>`      | Detalle + categorías + rating        |
| GET    | `/api/clientes`            | Listado paginado (?search=, ?page=)  |
| GET    | `/api/clientes/<id>`       | Detalle + direcciones + pedidos      |
| GET    | `/api/pedidos`             | Listado paginado (?estado=, ?page=)  |
| GET    | `/api/pedidos/<id>`        | Detalle + líneas + pago + envío      |
| POST   | `/api/pedidos`             | Crear pedido (procedimiento)         |
| GET    | `/api/categorias`          | Todas las categorías activas         |
| GET    | `/api/valoraciones/<prod>` | Valoraciones de un producto          |

## Ejemplo de uso

Esto hay que hacerlo desde una terminal, puede ser en el CMD o la termimal del VScode.

```bash
# Health check
curl http://localhost:5000/api/health

# Buscar productos
curl "http://localhost:5000/api/productos?search=raton&page=1"

# Detalle de cliente
curl http://localhost:5000/api/clientes/1

# Crear pedido
curl -X POST http://localhost:5000/api/pedidos \
  -H "Content-Type: application/json" \
  -d '{"id_cliente": 1, "id_producto": 5, "cantidad": 2, "metodo_pago": "Tarjeta"}'
```
