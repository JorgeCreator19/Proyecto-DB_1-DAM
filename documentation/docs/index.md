# Proyecto Final – Bases de Datos (1º DAM)

## E-Commerce DAM1 – Auditoría, Explotación y Rediseño

**Alumno:** Jorge Ferrando Alemañ  
**Módulo:** Bases de Datos  
**Ciclo:** Desarrollo de Aplicaciones Multiplataforma (DAM)  
**Centro:** IES El Pla  
**SGBD:** MariaDB  
**Seed del dataset:** *(55178970)*

---

## Índice

1. [Introducción y generación del dataset](#1-introducción-y-generación-del-dataset)
2. [Fase 1 – Auditoría técnica del modelo](#2-fase-1--auditoría-técnica-del-modelo)
3. [Fase 2 – Explotación avanzada orientada a negocio](#3-fase-2--explotación-avanzada-orientada-a-negocio)
4. [Fase 3 – Optimización y rendimiento](#4-fase-3--optimización-y-rendimiento)
5. [Fase 4 – Automatización transaccional](#5-fase-4--automatización-transaccional)
6. [Fase 5 – Rediseño estructural avanzado](#6-fase-5--rediseño-estructural-avanzado)
7. [Extra – Seguridad en la conexión y protección contra SQL Injection](#7-extra--seguridad-en-la-conexión-y-protección-contra-sql-injection)
8. [Conclusiones](#8-conclusiones)
9. [Estructura del proyecto](#9-estructura-del-proyecto)

---

## 1. Introducción y generación del dataset

### Objetivo

El objetivo de este proyecto es realizar una auditoría técnica completa de una base de datos de e-commerce, explotarla con SQL avanzado, optimizar su rendimiento, automatizar operaciones con procedimientos almacenados y diseñar una ampliación estructural coherente.

Aparte de todo lo anterior, también haré el proyecto de una manera más profesional a la hora de trabajo empresarial, con un control de versiones adecuado, documentación clara y código limpio. Añadiendo una seguridad contra el robado de credenciales y consultas a la propia base de datos, aparte, como la base de datos es tan extensa y dificil de manegar, es más seguro tener métodos como los que añado en este proyecto para el entorno de trabajo.

### Generación del dataset individual

El dataset se deberá generar ejecutando el script proporcionado escribiendo el DNI (me imagino que no es si o si necesario pero yo lo puse) como parámetro:

```bash
python generar_datos.py <DNI_SEED> datos_insert.sql
```

Esto genera el archivo `datos_insert.sql` con un seed único basado en la parte numérica del DNI.

### Volumen de datos generados

| Tabla              | Registros aprox.|
|--------------------|-----------------|
| clientes           | 20.000          |
| direcciones_cliente| 30.000          |
| categorias         | 200             |
| productos          | 10.000          |
| pedidos            | 50.000          |
| lineas_pedido      | 200.000         |
| pagos              | ~41.000         |
| envios             | ~12.500         |
| movimientos_stock  | ~190.000+       |

### Carga de la base de datos

```bash
# 1. Crear la estructura
mysql -u root -p < sql/ecommerce_dam1.sql

# 2. Cargar los datos generados
mysql -u root -p ecommerce_dam1 < datos_insert.sql
```

---

## 2. Fase 1 – Auditoría técnica del modelo

### 2.1 Identificación de entidades

El modelo contiene **9 tablas** que representan las entidades principales de un sistema e-commerce:

| Entidad             | Tabla                | Clave primaria   | Descripción                         |
|---------------------|----------------------|-------------------|------------------------------------|
| Clientes            | `clientes`           | `id_cliente`      | Usuarios registrados               |
| Direcciones         | `direcciones_cliente`| `id_direccion`    | Direcciones de envío               |
| Categorías          | `categorias`         | `id_categoria`    | Clasificación jerárquica           |
| Productos           | `productos`          | `id_producto`     | Catálogo de artículos              |
| Prod-Categoría      | `producto_categoria` | (`id_producto`, `id_categoria`) | Relación N:M         |
| Pedidos             | `pedidos`            | `id_pedido`       | Compras realizadas                 |
| Líneas de pedido    | `lineas_pedido`      | `id_linea`        | Detalle de cada pedido             |
| Pagos               | `pagos`              | `id_pago`         | Transacciones de pago              |
| Envíos              | `envios`             | `id_envio`        | Información de transporte          |
| Movimientos stock   | `movimientos_stock`  | `id_movimiento`   | Trazabilidad de inventario         |

### 2.2 Diagrama relacional

![alt text](img/ER-Diagram/ecommerce_dam1_ER-diagram.png)  
*(Diagrama ER generado con MySQL Workbench usando ingenería inversa)*  

**Relaciones principales:**

- `clientes` 1:N `direcciones_cliente`
- `clientes` 1:N `pedidos`
- `pedidos` 1:N `lineas_pedido`
- `productos` 1:N `lineas_pedido`
- `productos` N:M `categorias` (a través de `producto_categoria`)
- `categorias` autorreferencial (jerarquía padre-hijo)
- `pedidos` 1:N `pagos`
- `pedidos` 1:1 `envios`
- `productos` 1:N `movimientos_stock`

### 2.3 Grado de normalización

El modelo se encuentra en **Tercera Forma Normal (3FN)**:

- **1FN:** Todos los atributos son atómicos (no hay campos multivaluados ni repeticiones de grupos). Cada tabla tiene la clave primaria definida.
- **2FN:** No existen dependencias parciales. En las tablas con una clave compuesta (`producto_categoria`), todos los atributos dependen de la clave completa.
- **3FN:** No hay dependencias transitivas. Por ejemplo, en `pedidos`, los campos `total_bruto`, `total_iva` y `total_neto` son datos desnormalizados calculados a partir de `lineas_pedido`, pero esto es una decisión de diseño por rendimiento (se evita recalcular los totales en cada consulta).

**Excepción deliberada:** Los totales en `pedidos` son redundantes respecto a `lineas_pedido`. Esto rompe estrictamente 3FN pero esta es una práctica habitual en sistemas transaccionales para evitar JOINs costosos en las consultas frecuentes.

### 2.4 Problemas potenciales de integridad

**Problema 1: Falta de validación CHECK en cantidades y precios**  

Las columnas `cantidad` en `lineas_pedido` y `precio` en `productos` no tienen la restricción CHECK para poder asegurar que sean positivos. Esto permite insertar valores negativos o cero, lo cual es incoherente en un e-commerce.

```sql
-- Solución propuesta:
ALTER TABLE lineas_pedido ADD CONSTRAINT chk_cantidad CHECK (cantidad > 0);
ALTER TABLE productos ADD CONSTRAINT chk_precio CHECK (precio > 0);
```

**Problema 2: Inconsistencia entre totales de pedido y líneas**  

No hay un trigger ni mecanismo automático que garantice que `pedidos.total_neto` coincida con la suma de `lineas_pedido.total_linea`. Entonces, si se modifica una línea manualmente, el total del pedido queda desincronizado.

```sql
-- Solución propuesta: trigger AFTER INSERT/UPDATE/DELETE en lineas_pedido
-- que este recalcule automáticamente los totales del pedido padre.
```

### 2.5 Problemas potenciales de escalabilidad

**Problema 1: Tabla `movimientos_stock` sin particionado**

Con ~200.000+ registros y crecimiento constante (cada venta genera un movimiento), esta tabla puede crecer enormemente a gran escala. Sin particionado por fecha, las consultas históricas requerirán full scans cada vez más lentos.

```sql
-- Solución propuesta: particionado por rango de fecha
-- ALTER TABLE movimientos_stock PARTITION BY RANGE (YEAR(fecha_movimiento)) (
--    PARTITION p2024 VALUES LESS THAN (2025),
--    PARTITION p2025 VALUES LESS THAN (2026),
--    PARTITION pmax VALUES LESS THAN MAXVALUE
-- );
```

**Problema 2: Relación N:M `producto_categoria` sin límite**

Un producto puede pertenecer a un número ilimitado de categorías. Con más de 10.000 productos y hasta 5 categorías cada uno, la tabla ya tiene ~30.000 filas. En un catálogo real con cientos de miles de productos, esta tabla puede ralentizar los JOINs de búsqueda por categoría.

### 2.6 Propuesta de mejora estructural

**Mejora propuesta: Sistema de valoraciones y cupones**  

El modelo actual carece de dos funcionalidades esenciales en un e-commerce moderno actual:

1. **Valoraciones de productos** (reviews + puntuación): Esto lo que permite es a los clientes evaluar los productos, generando información valiosa para otros compradores y para el negocio.
2. **Sistema de cupones de descuento**: Herramienta de marketing para fidelización, campañas promocionales y captación.
3. **Historial de precios**: Trazabilidad de los cambios de precio para cumplimiento legal y el análisis de negocio.

Esta mejora se implementa completamente en la **Fase 5** del proyecto.

---

## 3. Fase 2 – Explotación avanzada orientada a negocio

Todas las consultas se encuentran en el archivo `database/phases-db/phase2_exploitation.sql`.

### 3.1 Consultas con JOIN múltiple

#### Consulta 1: Detalle completo de pedidos pagados

**Objetivo:** El objetivo es obtener el detalle de productos comprados en pedidos con estado PAGADO, incluyendo datos del cliente.

```sql
SELECT 
    c.nombre AS nombre_cliente,
    c.apellidos,
    p.id_pedido,
    p.fecha_pedido,
    p.estado,
    pr.nombre AS producto,
    lp.cantidad,
    lp.precio_unitario,
    lp.iva_porcentaje,
    lp.total_linea
FROM clientes c
INNER JOIN pedidos p ON c.id_cliente = p.id_cliente
INNER JOIN lineas_pedido lp ON p.id_pedido = lp.id_pedido
INNER JOIN productos pr ON lp.id_producto = pr.id_producto
WHERE p.estado = 'PAGADO'
ORDER BY p.fecha_pedido DESC
LIMIT 50;
```

**Justificación técnica:** Esta consulta encadena 4 tablas mediante INNER JOIN. El filtro por `estado = 'PAGADO'` aprovecha el índice `idx_pedidos_estado`. El ORDER BY sobre `fecha_pedido` utiliza `idx_pedidos_fecha`. El LIMIT 50 evita transferir demasiados datos al cliente y así no saturar.

![alt text](img/fase2/fase-2_consulta1.png)  
*(Consulta 1)*

#### Consulta 2: Envíos en tránsito con datos de destino

**Objetivo:** Ver los envíos actualmente en tránsito junto con la ciudad y provincia de destino.

```sql
SELECT 
    c.nombre, c.apellidos, c.email,
    e.empresa_transporte, e.codigo_seguimiento, e.estado_envio,
    e.fecha_envio, e.fecha_entrega_real,
    dc.ciudad, dc.provincia, dc.codigo_postal
FROM clientes c
INNER JOIN pedidos p ON c.id_cliente = p.id_cliente
INNER JOIN envios e ON p.id_pedido = e.id_pedido
LEFT JOIN direcciones_cliente dc ON p.id_direccion_envio = dc.id_direccion
WHERE e.estado_envio = 'EN_TRANSITO'
ORDER BY e.fecha_envio ASC
LIMIT 50;
```

**Justificación técnica:** Se usa LEFT JOIN en `direcciones_cliente` porque el campo `id_direccion_envio` puede ser NULL. El filtro por `estado_envio` aprovecha `idx_envios_estado`.

![alt text](img/fase2/fase-2_consulta2.png)  
*(Consulta 2)*

#### Consulta 3: Productos más vendidos por categoría

```sql
SELECT 
    cat.nombre AS categoria,
    pr.nombre AS producto,
    pr.sku,
    SUM(lp.cantidad) AS total_vendido,
    SUM(lp.total_linea) AS ingresos_totales
FROM categorias cat
INNER JOIN producto_categoria pc ON cat.id_categoria = pc.id_categoria
INNER JOIN productos pr ON pc.id_producto = pr.id_producto
INNER JOIN lineas_pedido lp ON pr.id_producto = lp.id_producto
GROUP BY cat.id_categoria, cat.nombre, pr.id_producto, pr.nombre, pr.sku
ORDER BY total_vendido DESC
LIMIT 30;
```

**Justificación técnica:** JOIN de 4 tablas con agregación. El GROUP BY agrupa por la combinación categoría-producto. SUM calcula tanto unidades como ingresos. Esto es útil para decidir qué productos potenciar en cada categoría.

![alt text](img/fase2/fase-2_consulta3.png)  
*(Consulta 3)*

### 3.2 Consultas con subconsultas

#### Consulta 4: Clientes que gastan más que la media

```sql
SELECT 
    c.id_cliente, c.nombre, c.apellidos, c.email,
    SUM(p.total_neto) AS gasto_total
FROM clientes c
INNER JOIN pedidos p ON c.id_cliente = p.id_cliente
WHERE p.estado NOT IN ('CANCELADO')
GROUP BY c.id_cliente, c.nombre, c.apellidos, c.email
HAVING gasto_total > (
    SELECT AVG(total_por_cliente)
    FROM (
        SELECT SUM(p2.total_neto) AS total_por_cliente
        FROM pedidos p2
        WHERE p2.estado NOT IN ('CANCELADO')
        GROUP BY p2.id_cliente
    ) AS medias
)
ORDER BY gasto_total DESC
LIMIT 20;
```

**Justificación técnica:** Subconsulta doble anidada: la más interna calcula el gasto total por cliente, la intermedia calcula la media de esos gastos, y la consulta externa filtra los clientes que superan esa media. Esto identifica clientes de alto valor para el negocio.

![alt text](img/fase2/fase-2_consulta4.png)  
*(Consulta 4)*

#### Consulta 5: Productos sin ventas

```sql
SELECT 
    pr.id_producto, pr.nombre, pr.sku,
    pr.precio, pr.stock_actual, pr.fecha_alta
FROM productos pr
WHERE pr.id_producto NOT IN (
    SELECT DISTINCT lp.id_producto FROM lineas_pedido lp
)
ORDER BY pr.fecha_alta DESC;
```

**Justificación técnica:** Subconsulta con NOT IN para encontrar productos del catálogo que nunca se han vendido. Útil para gestión de inventario (liquidar stock muerto) y análisis de catálogo.

### 3.3 Consultas con GROUP BY y HAVING

#### Consulta 6: Ciudades con más de 100 envíos

```sql
SELECT 
    dc.ciudad, dc.provincia,
    COUNT(e.id_envio) AS total_envios,
    ROUND(AVG(e.coste_envio), 2) AS coste_medio_envio,
    SUM(CASE WHEN e.estado_envio = 'ENTREGADO' THEN 1 ELSE 0 END) AS entregados,
    ROUND(
        SUM(CASE WHEN e.estado_envio = 'ENTREGADO' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2
    ) AS pct_entrega_exitosa
FROM direcciones_cliente dc
INNER JOIN pedidos p ON dc.id_direccion = p.id_direccion_envio
INNER JOIN envios e ON p.id_pedido = e.id_pedido
GROUP BY dc.ciudad, dc.provincia
HAVING total_envios > 100
ORDER BY total_envios DESC;
```

**Justificación técnica:** Combina GROUP BY con HAVING para filtrar solo ciudades con volumen significativo de envíos. El uso de CASE WHEN dentro de SUM permite calcular porcentajes de entrega exitosa sin subconsultas adicionales.

![alt text](img/fase2/fase-2_consulta6.png)  
*(Consulta 6)*

#### Consulta 7: Métodos de pago con ticket medio alto

```sql
SELECT 
    pa.metodo_pago,
    COUNT(pa.id_pago) AS total_pagos,
    ROUND(SUM(pa.importe), 2) AS importe_total,
    ROUND(AVG(pa.importe), 2) AS importe_medio,
    ROUND(MIN(pa.importe), 2) AS importe_minimo,
    ROUND(MAX(pa.importe), 2) AS importe_maximo
FROM pagos pa
WHERE pa.estado_pago = 'CONFIRMADO'
GROUP BY pa.metodo_pago
HAVING importe_medio > 500
ORDER BY importe_total DESC;
```

**Justificación técnica:** HAVING filtra los métodos de pago cuyo importe medio supera 500€. Las funciones de agregación (MIN, MAX, AVG, SUM) dan un perfil estadístico completo de cada método.

![alt text](img/fase2/fase-2_consulta7.png)  
*(Consulta 7)*

### 3.4 Consulta con CTE (WITH)

#### Consulta 8: Ranking de clientes VIP

```sql
WITH metricas_cliente AS (
    SELECT 
        c.id_cliente, c.nombre, c.apellidos, c.email, c.fecha_registro,
        COUNT(DISTINCT p.id_pedido) AS num_pedidos,
        ROUND(SUM(p.total_neto), 2) AS gasto_total,
        ROUND(AVG(p.total_neto), 2) AS ticket_medio,
        MAX(p.fecha_pedido) AS ultimo_pedido
    FROM clientes c
    INNER JOIN pedidos p ON c.id_cliente = p.id_cliente
    WHERE p.estado NOT IN ('CANCELADO')
    GROUP BY c.id_cliente, c.nombre, c.apellidos, c.email, c.fecha_registro
)
SELECT 
    id_cliente, nombre, apellidos, email,
    num_pedidos, gasto_total, ticket_medio, ultimo_pedido,
    CASE 
        WHEN gasto_total > 50000 AND num_pedidos > 20 THEN 'VIP GOLD'
        WHEN gasto_total > 20000 AND num_pedidos > 10 THEN 'VIP SILVER'
        WHEN gasto_total > 5000 THEN 'VIP BRONZE'
        ELSE 'STANDARD'
    END AS categoria_cliente
FROM metricas_cliente
ORDER BY gasto_total DESC
LIMIT 30;
```

**Justificación técnica:** La CTE (`WITH metricas_cliente AS`) permite calcular las métricas de cada cliente una sola vez y luego reutilizarlas para la clasificación. Es más legible que una subconsulta anidada y MariaDB puede optimizarla materializándola. El CASE WHEN clasifica clientes en niveles VIP según gasto y frecuencia de compra.

![alt text](img/fase2/fase-2_consulta8.png)  
*(Consulta 8)*

### 3.5 Consulta optimizada con índices

#### Consulta 9: Pedidos pagados en un rango de fechas

```sql
SELECT 
    p.id_pedido, p.fecha_pedido, p.estado, p.total_neto,
    c.nombre, c.apellidos
FROM pedidos p
INNER JOIN clientes c ON p.id_cliente = c.id_cliente
WHERE p.fecha_pedido BETWEEN '2024-06-01' AND '2024-12-31'
  AND p.estado = 'PAGADO'
ORDER BY p.fecha_pedido DESC;
```

**Justificación técnica:** Esta consulta se beneficia del índice `idx_pedidos_fecha` para el filtro por rango temporal y `idx_pedidos_estado` para el filtro por estado. El EXPLAIN demuestra el uso efectivo de estos índices.

![alt text](img/fase2/fase-2_consulta9.png)  
*(Consulta 9)*

---

## 4. Fase 3 – Optimización y rendimiento

Archivo: `database/phases-db/phase3_optimisation.sql`

### 4.1 Análisis de planes de ejecución (EXPLAIN)

#### EXPLAIN 1: Pedidos por rango de fechas

```sql
EXPLAIN
SELECT p.id_pedido, p.fecha_pedido, p.estado, p.total_neto,
       c.nombre, c.apellidos
FROM pedidos p
INNER JOIN clientes c ON p.id_cliente = c.id_cliente
WHERE p.fecha_pedido BETWEEN '2024-06-01' AND '2024-12-31'
  AND p.estado = 'PAGADO'
ORDER BY p.fecha_pedido DESC;
```

![alt text](img/fase3/fase-3_explain1.png)  
*(EXPLAIN 1)*

**Análisis:** El motor utiliza `idx_pedidos_fecha` para filtrar el rango temporal, reduciendo significativamente las filas escaneadas. La tabla `clientes` se accede mediante la PK (`eq_ref`), lo cual es óptimo.

#### EXPLAIN 2: Productos por categoría con ventas

```sql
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
```

![alt text](img/fase3/fase-3_explain2.png)  
*(EXPLAIN 2)*

**Análisis:** El JOIN de 4 tablas se resuelve empezando por `lineas_pedido` (tabla más grande), usando los índices de FK para acceder a las demás tablas.

#### EXPLAIN 3: Búsqueda por NIF (antes del índice)

```sql
EXPLAIN
SELECT id_cliente, nombre, apellidos, email, nif
FROM clientes
WHERE nif = '12345678A';
```

![alt text](img/fase3/fase-3_explain3.png)  
*(EXPLAIN 3 - mostrará type: ALL)*

**Análisis ANTES:** Sin índice en NIF, MariaDB recorre las 20.000 filas de clientes secuencialmente (type: ALL). Esto es O(n) y muy ineficiente.

### 4.2 Creación de índices

#### Índice 1: `idx_clientes_nif`

```sql
CREATE INDEX idx_clientes_nif ON clientes(nif);
```

**Justificación:** El NIF es un campo usado frecuentemente para búsquedas exactas (identificación de clientes, validaciones). Sin índice, cada búsqueda recorre 20.000 filas. Con índice, la búsqueda se resuelve en ~14 pasos (log₂(20.000) ≈ 14).

**EXPLAIN después:**

![alt text](img/fase3/fase-3_indice1.png)  
*(Índice 1 - mostrará type: ref, key: idx_clientes_nif)*

#### Índice 2: `idx_lp_producto_cantidad`

```sql
CREATE INDEX idx_lp_producto_cantidad ON lineas_pedido(id_producto, cantidad);
```

**Justificación:** Índice compuesto para consultas de ranking de ventas por producto. Al incluir tanto `id_producto` como `cantidad`, funciona como un "covering index" parcial: el motor puede resolver el GROUP BY y SUM(cantidad) directamente desde el índice sin acceder a la tabla base, reduciendo el I/O.

**EXPLAIN después:**

![alt text](img/fase3/fase-3_indice2.png)  
*(Índice 2)*

### 4.3 Comparación de rendimiento

| Consulta                    | Sin índice (type) | Con índice (type) | Filas escaneadas antes | Filas escaneadas después |
|-----------------------------|-------------------|-------------------|------------------------|--------------------------|
| Búsqueda por NIF            | ALL               | ref               | ~20.000                | 1                        |
| Ranking ventas por producto | ALL (en lp)       | index             | ~200.000               | Reducción significativa  |

### 4.4 Impacto en lecturas y escrituras

**Lecturas (SELECT):**

- La mejora es drástica: las búsquedas puntuales pasan de O(n) a O(log n).
- Las agregaciones pueden usar el índice sin acceder a la tabla completa.
- En un e-commerce, las lecturas representan el ~80% de las operaciones.

**Escrituras (INSERT/UPDATE/DELETE):**

- Cada escritura requiere actualizar los índices adicionales.
- El coste adicional es del ~5-10% por operación de escritura.
- Este coste es aceptable dado que las escrituras son la operación minoritaria y la mejora en lecturas es de varios órdenes de magnitud.

---

## 5. Fase 4 – Automatización transaccional

Archivo: `database/phases-db/phase4_procedure.sql`

### 5.1 Procedimiento `crear_pedido_1linea`

El procedimiento realiza las siguientes operaciones dentro de una transacción ACID:

1. **Validación de cantidad** (> 0)
2. **Validación de cliente** (existe y está activo)
3. **Validación de producto** (existe y está activo)
4. **Bloqueo de fila** (`SELECT ... FOR UPDATE` para evitar condiciones de carrera)
5. **Validación de stock** (suficiente para la cantidad solicitada)
6. **Validación de dirección** (pertenece al cliente, si se indica)
7. **Cálculo de totales** (bruto, IVA, neto)
8. **INSERT del pedido**
9. **INSERT de la línea de pedido**
10. **UPDATE del stock**
11. **INSERT del movimiento de stock** (trazabilidad)
12. **COMMIT** o **ROLLBACK** automático si hay error

#### Código del procedimiento

```sql
DELIMITER //
CREATE PROCEDURE crear_pedido_1linea(
    IN p_id_cliente     INT UNSIGNED,
    IN p_id_producto    INT UNSIGNED,
    IN p_cantidad       INT,
    IN p_metodo_pago    VARCHAR(50),
    IN p_id_direccion   INT UNSIGNED
)
BEGIN
    -- [Ver código completo en database/phases-db/phase4_procedure.sql]
    -- Validaciones -> Cálculos -> INSERTs -> UPDATE stock -> COMMIT
END //
DELIMITER ;
```

### 5.2 Demostración: Caso correcto

```sql
-- Verificar producto con stock disponible
SELECT id_producto, nombre, stock_actual, precio
FROM productos WHERE activo = 1 AND stock_actual > 5 LIMIT 1;

-- Ejecutar el procedimiento
CALL crear_pedido_1linea(1, <id_producto>, 2, 'Tarjeta', NULL);
```

![alt text](img/fase4/fase-4_procedimiento-call.png)  
*(Resultado exitoso mostrando los datos del pedido creado)*

**Resultado esperado:** El procedimiento devuelve un SELECT con `id_pedido_creado`, totales calculados y `stock_restante`.

### 5.3 Demostración: Caso con error (stock insuficiente)

```sql
-- Buscar producto con stock insuficiente
SELECT id_producto, nombre, stock_actual
FROM productos WHERE stock_actual <= 1 AND activo = 1 LIMIT 1;

-- Intentar comprar más de lo que hay
CALL crear_pedido_1linea(1, <id_producto>, 999, 'PayPal', NULL);
```

![alt text](img/fase4/fase-4_procedimiento-error.png)
*(Captura del error del procedimiento)*

**Resultado esperado:**

```sql
ERROR 1644 (45000): ERROR: Stock insuficiente para realizar el pedido.
```

El ROLLBACK automático deshace cualquier cambio parcial, manteniendo la consistencia de la base de datos.

---

## 6. Fase 5 – Rediseño estructural avanzado

Archivo: `database/phases-db/phase5_redesign.sql`

### 6.1 Tablas nuevas implementadas

Se añaden 4 tablas al modelo existente:

#### Tabla 1: `valoraciones`

| Campo            | Tipo              | Restricciones                    |
|------------------|-------------------|----------------------------------|
| id_valoracion    | INT UNSIGNED PK   | AUTO_INCREMENT                   |
| id_cliente       | INT UNSIGNED FK   |   clientes(id_cliente)           |
| id_producto      | INT UNSIGNED FK   |   productos(id_producto)         |
| puntuacion       | TINYINT UNSIGNED  | CHECK (BETWEEN 1 AND 5)          |
| titulo           | VARCHAR(120)      | Opcional                         |
| comentario       | TEXT              | Opcional                         |
| fecha_valoracion | DATETIME          | DEFAULT CURRENT_TIMESTAMP        |
| verificada       | TINYINT(1)        | 0 = no verificada                |

**UNIQUE:** `(id_cliente, id_producto)` - un cliente solo puede valorar un producto una vez.

#### Tabla 2: `cupones`

| Campo           | Tipo                     | Restricciones                       |
|-----------------|--------------------------|-------------------------------------|
| id_cupon        | INT UNSIGNED PK          | AUTO_INCREMENT                      |
| codigo          | VARCHAR(30) UNIQUE       | Código único del cupón              |
| tipo_descuento  | ENUM('PORCENTAJE','FIJO')| Tipo de descuento                   |
| valor_descuento | DECIMAL(10,2)            | CHECK (> 0)                         |
| compra_minima   | DECIMAL(10,2)            | Pedido mínimo para aplicar          |
| max_usos        | INT UNSIGNED             | 0 = ilimitado                       |
| fecha_inicio    | DATETIME                 | Inicio de vigencia                  |
| fecha_fin       | DATETIME                 | CHECK (fecha_fin > fecha_inicio)    |

#### Tabla 3: `cupones_uso`

| Campo              | Tipo            | Restricciones              |
|--------------------|-----------------|----------------------------|
| id_uso             | INT UNSIGNED PK | AUTO_INCREMENT             |
| id_cupon           | INT UNSIGNED FK | -> cupones(id_cupon)       |
| id_pedido          | INT UNSIGNED FK | -> pedidos(id_pedido)      |
| id_cliente         | INT UNSIGNED FK | -> clientes(id_cliente)    |
| descuento_aplicado | DECIMAL(10,2)   | Importe descontado         |

**UNIQUE:** `(id_cupon, id_pedido)` - un cupón solo se aplica una vez por pedido.

#### Tabla 4: `historial_precios`

| Campo           | Tipo            | Restricciones                  |
|-----------------|-----------------|--------------------------------|
| id_historial    | INT UNSIGNED PK | AUTO_INCREMENT                 |
| id_producto     | INT UNSIGNED FK | -> productos(id_producto)      |
| precio_anterior | DECIMAL(10,2)   | CHECK (>= 0)                   |
| precio_nuevo    | DECIMAL(10,2)   | CHECK (>= 0)                   |
| fecha_cambio    | DATETIME        | DEFAULT CURRENT_TIMESTAMP      |
| motivo          | VARCHAR(255)    | Descripción del cambio         |

### 6.2 Trigger automático: historial de precios

```sql
CREATE TRIGGER trg_historial_precio
BEFORE UPDATE ON productos
FOR EACH ROW
BEGIN
    IF OLD.precio <> NEW.precio THEN
        INSERT INTO historial_precios (id_producto, precio_anterior, precio_nuevo, motivo)
        VALUES (OLD.id_producto, OLD.precio, NEW.precio, 'Actualización de precio');
    END IF;
END;
```

Este trigger se ejecuta automáticamente cada vez que se modifica el precio de un producto, así este registrando el cambio sin necesidad de intervención manual.

### 6.3 Justificación técnica del diseño

1. **Normalización:** Todas las tablas nuevas están en 3FN. No hay dependencias transitivas ni atributos calculados.
2. **Integridad referencial:** Todas las FK están definidas con ON DELETE/UPDATE adecuados.
3. **Restricciones CHECK:** Se usan para validar rangos (puntuación 1-5, precios ≥ 0, descuentos > 0) y lógica de negocio (fecha_fin > fecha_inicio).
4. **Restricciones UNIQUE:** Previenen duplicados lógicos (un cliente no puede valorar el mismo producto dos veces, un cupón no se aplica dos veces al mismo pedido).

### 6.4 Impacto en el modelo y rendimiento

- **Valoraciones:** Añade un JOIN opcional al consultar productos (para mostrar rating medio). El índice en `id_producto` permite calcular `AVG(puntuacion)` eficientemente.
- **Cupones:** La validación de cupón durante la creación de pedido añade ~2-3 consultas extra (buscar cupón, verificar vigencia, registrar uso), pero es un coste asumible.
- **Historial de precios:** El trigger añade un INSERT por cada UPDATE de precio, pero los cambios de precio son infrecuentes (~semanal/mensual) comparados con las ventas (~miles diarias).

---

## 7. Extra - Seguridad en la conexión y protección contra SQL Injection

Archivo: `secure-db/secure_db.py`

### 7.1 Motivación

En aplicaciones reales, la seguridad de la base de datos es crítica y hay que tener solución ante esta. Los tres problemas más comunes son los siguientes:

1. **Credenciales expuestas** en el código fuente.
2. **SQL Injection** por concatenación de strings en consultas.
3. **Conexiones no gestionadas** que quedan abiertas.

### 7.2 Solución implementada

#### A) Credenciales seguras con `.env`

En lugar de escribir las credenciales directamente en el código:

```python
# ❌ INSEGURO - Nunca se debe hacer esto
conn = mysql.connector.connect(
    host='localhost',
    user='root',
    password='mi_contraseña',  # Expuesta en el código
    database='ecommerce_dam1'
)
```

Se usa un archivo `.env` que NO se sube al repositorio:

```python
# ✅ SEGURO - Credenciales en .env
from dotenv import load_dotenv
load_dotenv()

DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'user': os.getenv('DB_USER'),           # Leído de .env
    'password': os.getenv('DB_PASSWORD'),   # Leído de .env
    'database': os.getenv('DB_NAME'),
}
```

El archivo `.env` se añade a `.gitignore` para que nunca se suba al repositorio y así no tener las credenciales expuestas a cualquiera que pueda tener acceso a ellas sin seguridad.

#### B) Consultas parametrizadas (protección contra el SQL Injection)

```python
# ❌ VULNERABLE a SQL Injection
email = input("Email: ")  # Si el usuario escribe: ' OR 1=1 --
query = f"SELECT * FROM clientes WHERE email = '{email}'"
# Resultado: SELECT * FROM clientes WHERE email = '' OR 1=1 --'
# Devuelve TODOS los clientes

# ✅ SEGURO - Consulta parametrizada
query = "SELECT * FROM clientes WHERE email = %s"
cursor.execute(query, (email,))
# El conector escapa automáticamente caracteres peligrosos
```

#### C) Pool de conexiones y context managers

```python
# Gestión automática de las conexiones
with get_connection() as conn:
    with get_cursor(conn) as cursor:
        cursor.execute("SELECT ...", params)
        # La conexión se cierra automáticamente al salir del bloque
```

#### D) Logging seguro

Las operaciones se registran en `db_operations.log` pero sin exponer los datos sensibles:

```log
2025-05-01 10:30:15 [INFO] 📡 Conexión obtenida del pool.
2025-05-01 10:30:15 [INFO] 🔍 Ejecutando SELECT: SELECT id_cliente, nombre...
2025-05-01 10:30:15 [INFO] 🔒 Conexión devuelta al pool.
```

### 7.3 Cómo usar el módulo

```python
from secure_db import buscar_cliente_por_email, crear_pedido_seguro

# Buscar cliente (seguro contra la inyección)
cliente = buscar_cliente_por_email('juan.garcia.1@example.com')

# Crear pedido (usa el procedimiento almacenado)
resultado = crear_pedido_seguro(
    id_cliente=1,
    id_producto=5,
    cantidad=2,
    metodo_pago='Tarjeta'
)
```

---

## 8. Conclusiones

Este proyecto ha permitido cubrir de forma práctica las siguientes áreas:

- **Auditoría de modelos relacionales:** Identificación de entidades, relaciones, normalización y problemas de integridad/escalabilidad.
- **SQL avanzado:** JOINs múltiples, subconsultas, CTEs, funciones de agregación con HAVING.
- **Optimización:** Análisis con EXPLAIN, creación de índices justificados y medición de impacto en rendimiento.
- **Transacciones:** Procedimientos almacenados con START TRANSACTION, COMMIT, ROLLBACK y SIGNAL para control de errores.
- **Rediseño:** Ampliación coherente del modelo con CHECK, UNIQUE, triggers y nuevas relaciones.
- **Seguridad:** Credenciales protegidas, consultas parametrizadas contra SQL Injection, gestión segura de conexiones.

---

## 9. Estructura del proyecto

```md
proyectodb_1dam_jorgeferrando/
├── database/
│   ├── phases-db/
│   │   ├── phase2_exploitation.sql        # Consultas avanzadas (Fase 2)
│   │   ├── phase3_optimisation.sql        # EXPLAIN e índices (Fase 3)
│   │   ├── phase4_procedure.sql           # Procedimiento transaccional (Fase 4)
│   │   └── phase5_redesign.sql            # Nuevas tablas y trigger (Fase 5)
│   ├── secure-db/
│   │   ├── .env                           # Archivo con las credenciales
│   │   ├── .gitignore                     # Archivos excluidos de Git
│   │   └── secure_db.py                   # Módulo de seguridad 
│   └── ecommerce_dam1.sql                 # Estructura de la base de datos  
├── documentation/      
│   ├── docs/
│   │   ├── img/
│   │   │   └── (Todas las imágenes necesarias)
│   │   └── index.md                       # Documentación hecha en MarkDown
│   └── Proyecto_Final_BD_1DAM.pdf         # PDF de la documentación del proyecto
└── .gitignore                             # Archivos excluidos de Git
```

---

*Proyecto Final de la asignatura Bases de Datos – 1º DAM – IES El Pla*  

**Repositorio GitHub**: *https://github.com/JorgeCreator19/Proyecto-DB_1-DAM*
