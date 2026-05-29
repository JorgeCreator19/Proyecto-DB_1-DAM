-- FASE 3 – OPTIMIZACIÓN Y RENDIMIENTO
-- Base de datos: ecommerce_dam1

USE ecommerce_dam1;

-----------------------------------------------------------------------
-- ANÁLISIS 1: Plan de ejecución - Consulta de pedidos por fecha
-----------------------------------------------------------------------

-- EXPLAIN ANTES (ya existe idx_pedidos_fecha, pero lo verificamos)
EXPLAIN
SELECT 
    p.id_pedido, p.fecha_pedido, p.estado, p.total_neto,
    c.nombre, c.apellidos
FROM pedidos p
INNER JOIN clientes c ON p.id_cliente = c.id_cliente
WHERE p.fecha_pedido BETWEEN '2024-06-01' AND '2024-12-31'
  AND p.estado = 'PAGADO'
ORDER BY p.fecha_pedido DESC;

-----------------------------------------------------------------------
-- ANÁLISIS 2: Plan de ejecución - Productos por categoría con ventas
-----------------------------------------------------------------------

EXPLAIN
SELECT 
    cat.nombre AS categoria,
    pr.nombre AS producto,
    SUM(lp.cantidad) AS total_vendido
FROM categorias cat
INNER JOIN producto_categoria pc ON cat.id_categoria = pc.id_categoria
INNER JOIN productos pr ON pc.id_producto = pr.id_producto
INNER JOIN lineas_pedido lp ON pr.id_producto = lp.id_producto
GROUP BY cat.id_categoria, cat.nombre, pr.id_producto, pr.nombre
ORDER BY total_vendido DESC
LIMIT 30;

-----------------------------------------------------------------------
-- ANÁLISIS 3: Plan de ejecución - Búsqueda de cliente por NIF
-----------------------------------------------------------------------

-- EXPLAIN ANTES (sin índice en NIF)
EXPLAIN
SELECT id_cliente, nombre, apellidos, email, nif
FROM clientes
WHERE nif = '12345678A';

-----------------------------------------------------------------------
-- CREACIÓN DE LOS ÍNDICES JUSTIFICADOS
-----------------------------------------------------------------------

-- ÍNDICE 1: idx_clientes_nif
-- Justificación: El campo NIF se usa frecuentemente para poder buscar clientes específicos (validaciones, consultas de identidad).
-- Sin el índice, MariaDB hace un full table scan sobre 20.000 registros.
-- Con índice, la búsqueda es O(log n) en lugar de O(n).
CREATE INDEX idx_clientes_nif ON clientes(nif);

-- EXPLAIN DESPUÉS
EXPLAIN
SELECT id_cliente, nombre, apellidos, email, nif
FROM clientes
WHERE nif = '12345678A';

-- ÍNDICE 2: idx_lineas_pedido_producto_cantidad
-- Justificación: Muchas de las consultas de negocio agrupan ventas por producto. Un índice compuesto (id_producto, cantidad)
-- permite al motor poder resolver tanto el fltro como la agregación SUM(cantidad) sin necesidad de acceder a la tabla.
-- Es un "covering index" parcial para las consultas de ranking de ventas.
CREATE INDEX idx_lp_producto_cantidad ON lineas_pedido(id_producto, cantidad);

-- EXPLAIN DESPUÉS - Verificar uso del índice compuesto
EXPLAIN
SELECT 
    id_producto, 
    SUM(cantidad) AS total_vendido
FROM lineas_pedido
GROUP BY id_producto
ORDER BY total_vendido DESC
LIMIT 20;

-----------------------------------------------------------------------
-- COMPARACIÓN DE RENDIMIENTO: Resumen
-----------------------------------------------------------------------
-- 
-- | Consulta                  | Sin índice (type) | Con índice (type) | Mejora              |
-- |---------------------------|-------------------|-------------------|---------------------|
-- | Búsqueda por NIF          | ALL (full scan)   | ref               | De O(n) a O(log n)  |
-- | Ranking ventas x producto | ALL               | index/range       | Covering index      |
--
-- IMPACTO EN LECTURA:
-- - Las búsquedas puntuales (WHERE nif = ...) pasan de escanear 20.000 filas
--   a localizar la fila en ~14 pasos (log2(20000) ~ 14).
-- - Las agregaciones por producto reducen I/O al no necesitar acceder a
--   todas las columnas de la tabla.
--
-- IMPACTO EN ESCRITURA:
-- - Cada INSERT/UPDATE en clientes requiere actualizar el índice idx_clientes_nif.
-- - Cada INSERT en lineas_pedido requiere actualizar idx_lp_producto_cantidad.
-- - El coste adicional de escritura es mínimo (~5-10% más lento) comparado con la
--   mejora masiva en lectura, que es la operación predominante en un sistema 
--   e-commerce (ratio lectura/escritura típico: 80/20).