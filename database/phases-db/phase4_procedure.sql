-- FASE 4 – AUTOMATIZACIÓN TRANSACCIONAL
-- Base de datos: ecommerce_dam1
-- Procedimiento: crear_pedido_1linea

USE ecommerce_dam1;

DELIMITER //

---------------------------------------------------------------------
-- PROCEDIMIENTO: crear_pedido_1linea
-- 
-- Descripción: Crea un pedido con una sola línea de producto donde realiza validaciones completas, donde hay
-- control de stock transaccional, cálculo automático de IVA y totales, y el registro de movimiento de stock.
--
-- Parámetros:
--   p_id_cliente     -> ID del cliente que realiza el pedido
--   p_id_producto    -> ID del producto a comprar
--   p_cantidad       -> Cantidad deseada (>= 1)
--   p_metodo_pago    -> Método de pago (texto libre)
--   p_id_direccion   -> ID de la dirección de envío (puede ser NULL)
--
-- Errores controlados (SIGNAL SQLSTATE '45000'):
--   - Cliente no existe o está inactivo
--   - Producto no existe o está inactivo
--   - Cantidad inválida (<= 0)
--   - Stock insuficiente
--   - Dirección no pertenece al cliente
---------------------------------------------------------------------

DROP PROCEDURE IF EXISTS crear_pedido_1linea //

CREATE PROCEDURE crear_pedido_1linea(
    IN p_id_cliente     INT UNSIGNED,
    IN p_id_producto    INT UNSIGNED,
    IN p_cantidad       INT,
    IN p_metodo_pago    VARCHAR(50),
    IN p_id_direccion   INT UNSIGNED
)
BEGIN
    -- Variables locales
    DECLARE v_precio        DECIMAL(10,2);
    DECLARE v_iva_pct       DECIMAL(5,2);
    DECLARE v_stock         INT;
    DECLARE v_bruto         DECIMAL(12,2);
    DECLARE v_iva_amt       DECIMAL(12,2);
    DECLARE v_neto          DECIMAL(12,2);
    DECLARE v_id_pedido     INT UNSIGNED;
    DECLARE v_cliente_ok    INT DEFAULT 0;
    DECLARE v_producto_ok   INT DEFAULT 0;
    DECLARE v_dir_ok        INT DEFAULT 0;

    -- Handler para errores SQL genéricos -> rollback automático
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;

    ----------------------------------
    -- INICIO DE LA TRANSACCIÓN
    ----------------------------------
    START TRANSACTION;

    ----------------------------------
    -- VALIDACIÓN 1: Cantidad válida
    ----------------------------------
    IF p_cantidad IS NULL OR p_cantidad <= 0 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'ERROR: La cantidad debe ser mayor que 0.';
    END IF;

    ----------------------------------------------
    -- VALIDACIÓN 2: Cliente existe y está activo
    ----------------------------------------------
    SELECT COUNT(*) INTO v_cliente_ok
    FROM clientes
    WHERE id_cliente = p_id_cliente AND activo = 1;

    IF v_cliente_ok = 0 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'ERROR: El cliente no existe o está inactivo.';
    END IF;

    ----------------------------------------------------------
    -- VALIDACIÓN 3: Producto existe, activo, y obtener datos
    ----------------------------------------------------------
    SELECT COUNT(*) INTO v_producto_ok
    FROM productos
    WHERE id_producto = p_id_producto AND activo = 1;

    IF v_producto_ok = 0 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'ERROR: El producto no existe o está inactivo.';
    END IF;

    -- Obtener el precio, IVA y stock con bloqueo de fila (FOR UPDATE)
    -- Esto previene condiciones de carrera en entornos concurrentes
    SELECT precio, iva_porcentaje, stock_actual
    INTO v_precio, v_iva_pct, v_stock
    FROM productos
    WHERE id_producto = p_id_producto
    FOR UPDATE;

    ----------------------------------
    -- VALIDACIÓN 4: Stock suficiente
    ----------------------------------
    IF v_stock < p_cantidad THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'ERROR: Stock insuficiente para realizar el pedido.';
    END IF;

    --------------------------------------------------------------------
    -- VALIDACIÓN 5: Dirección pertenece al cliente (si este se indica)
    --------------------------------------------------------------------
    IF p_id_direccion IS NOT NULL THEN
        SELECT COUNT(*) INTO v_dir_ok
        FROM direcciones_cliente
        WHERE id_direccion = p_id_direccion AND id_cliente = p_id_cliente;

        IF v_dir_ok = 0 THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'ERROR: La dirección no pertenece al cliente indicado.';
        END IF;
    END IF;

    ----------------------------------
    -- CÁLCULOS
    ----------------------------------
    SET v_bruto   = ROUND(p_cantidad * v_precio, 2);
    SET v_iva_amt = ROUND(v_bruto * v_iva_pct / 100.0, 2);
    SET v_neto    = ROUND(v_bruto + v_iva_amt, 2);

    ----------------------------------
    -- INSERT: Pedido
    ----------------------------------
    INSERT INTO pedidos (
        id_cliente, fecha_pedido, estado,
        total_bruto, total_iva, total_neto,
        metodo_pago, id_direccion_envio
    ) VALUES (
        p_id_cliente, NOW(), 'PENDIENTE',
        v_bruto, v_iva_amt, v_neto,
        p_metodo_pago, p_id_direccion
    );

    SET v_id_pedido = LAST_INSERT_ID();

    ----------------------------------
    -- INSERT: Línea de pedido
    ----------------------------------
    INSERT INTO lineas_pedido (
        id_pedido, id_producto, cantidad,
        precio_unitario, iva_porcentaje, total_linea
    ) VALUES (
        v_id_pedido, p_id_producto, p_cantidad,
        v_precio, v_iva_pct, v_neto
    );

    ----------------------------------
    -- UPDATE: Reducir stock del producto
    ----------------------------------
    UPDATE productos
    SET stock_actual = stock_actual - p_cantidad
    WHERE id_producto = p_id_producto;

    ----------------------------------------------
    -- INSERT: Movimiento de stock (trazabilidad)
    ----------------------------------------------
    INSERT INTO movimientos_stock (
        id_producto, fecha_movimiento, tipo_movimiento,
        cantidad, stock_antes, stock_despues,
        referencia, observaciones
    ) VALUES (
        p_id_producto, NOW(), 'SALIDA',
        -p_cantidad, v_stock, v_stock - p_cantidad,
        CONCAT('PED-', LPAD(v_id_pedido, 6, '0')),
        'Salida automática por creación de pedido'
    );

    ----------------------------------
    -- COMMIT
    ----------------------------------
    COMMIT;

    -- Devolver información del pedido creado
    SELECT 
        v_id_pedido AS id_pedido_creado,
        p_id_cliente AS cliente,
        p_id_producto AS producto,
        p_cantidad AS cantidad,
        v_precio AS precio_unitario,
        v_iva_pct AS iva_porcentaje,
        v_bruto AS total_bruto,
        v_iva_amt AS total_iva,
        v_neto AS total_neto,
        (v_stock - p_cantidad) AS stock_restante;

END

DELIMITER ;

---------------------------------------
-- DEMOSTRACIÓN: En caso correcto
---------------------------------------

-- Lo primero verificamos que exista un producto con stock (buscar un producto activo con stock > 0).

SELECT id_producto, nombre, stock_actual, precio, iva_porcentaje
FROM productos
WHERE activo = 1 AND stock_actual > 5
LIMIT 5;

-- Ejemplo de llamada correcta (las IDs deberían ):
-- CALL crear_pedido_1linea(1, 1, 2, 'Tarjeta', NULL);

---------------------------------------------------------------
-- DEMOSTRACIÓN: Caso con error controlado (stock insuficiente)
---------------------------------------------------------------
-- Buscar un producto con stock 0 o muy bajo
SELECT id_producto, nombre, stock_actual
FROM productos
WHERE stock_actual <= 1 AND activo = 1
LIMIT 5;

-- Ejemplo de llamada que falla por stock:
-- CALL crear_pedido_1linea(1, <id_producto_sin_stock>, 999, 'PayPal', NULL);
-- Resultado esperado: ERROR 1644 (45000): ERROR: Stock insuficiente...