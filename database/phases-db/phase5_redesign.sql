-- FASE 5 – REDISEÑO ESTRUCTURAL AVANZADO
-- Base de datos: ecommerce_dam1

-- Ampliación: Sistema de valoraciones, cupones de descuento y historial de precios de productos.

-- Nuevas tablas:
--   1. valoraciones         -> Reviews y puntuación de productos
--   2. cupones              -> Códigos de descuento configurables
--   3. cupones_uso          -> Registro de uso de cupones por pedido
--   4. historial_precios    -> Log de cambios de precio de productos

USE ecommerce_dam1;

----------------------------------------------------------------
-- TABLA 1: valoraciones
-- Justificación: Permite a los clientes dejar reseñas y puntuación sobre productos comprados.
-- Esencial en e-commerce para mejorar la experiencia de compra y obtener feedback.
--
-- Restricciones:
--   - CHECK: puntuación entre 1 y 5
--   - UNIQUE: un cliente solo puede valorar un producto una vez
--   - FK: solo clientes y productos válidos
----------------------------------------------------------------

CREATE TABLE valoraciones (
    id_valoracion   INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_cliente      INT UNSIGNED    NOT NULL,
    id_producto     INT UNSIGNED    NOT NULL,
    puntuacion      TINYINT UNSIGNED NOT NULL,
    titulo          VARCHAR(120)    NULL,
    comentario      TEXT            NULL,
    fecha_valoracion DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    verificada      TINYINT(1)      NOT NULL DEFAULT 0,
    -- CHECK: la puntuación debe estar entre 1 y 5
    CONSTRAINT chk_puntuacion CHECK (puntuacion BETWEEN 1 AND 5),
    -- UNIQUE: un cliente solo valora un producto una vez
    CONSTRAINT uq_cliente_producto UNIQUE (id_cliente, id_producto),
    -- FK al cliente
    CONSTRAINT fk_val_cliente
        FOREIGN KEY (id_cliente) REFERENCES clientes(id_cliente)
        ON DELETE CASCADE ON UPDATE CASCADE,
    -- FK al producto
    CONSTRAINT fk_val_producto
        FOREIGN KEY (id_producto) REFERENCES productos(id_producto)
        ON DELETE CASCADE ON UPDATE CASCADE,
    INDEX idx_val_producto (id_producto),
    INDEX idx_val_puntuacion (puntuacion)
) ENGINE=InnoDB;

----------------------------------------------------------------
-- TABLA 2: cupones
-- Justificación: Sistema de descuentos con control de vigencia,
-- límite de usos y tipo de descuento (en porcentaje o fijo).
--
-- Restricciones:
--   - UNIQUE: código de cupón irrepetible
--   - CHECK: descuento > 0, usos >= 0
--   - CHECK: fecha_fin posterior a fecha_inicio
----------------------------------------------------------------
CREATE TABLE cupones (
    id_cupon        INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    codigo          VARCHAR(30)     NOT NULL,
    descripcion     VARCHAR(255)    NULL,
    tipo_descuento  ENUM('PORCENTAJE','FIJO') NOT NULL DEFAULT 'PORCENTAJE',
    valor_descuento DECIMAL(10,2)   NOT NULL,
    compra_minima   DECIMAL(10,2)   NOT NULL DEFAULT 0.00,
    max_usos        INT UNSIGNED    NOT NULL DEFAULT 0,  -- 0 = ilimitado
    usos_actuales   INT UNSIGNED    NOT NULL DEFAULT 0,
    fecha_inicio    DATETIME        NOT NULL,
    fecha_fin       DATETIME        NOT NULL,
    activo          TINYINT(1)      NOT NULL DEFAULT 1,
    -- Código de cupón único
    CONSTRAINT uq_cupon_codigo UNIQUE (codigo),
    -- Descuento siempre positivo
    CONSTRAINT chk_valor_descuento CHECK (valor_descuento > 0),
    -- Usos no negativos
    CONSTRAINT chk_usos CHECK (usos_actuales >= 0),
    -- La fecha de fin debe ser posterior a la de inicio
    CONSTRAINT chk_fechas_cupon CHECK (fecha_fin > fecha_inicio),
    INDEX idx_cupon_codigo (codigo),
    INDEX idx_cupon_fechas (fecha_inicio, fecha_fin)
) ENGINE=InnoDB;

---------------------------------------------------------------
-- TABLA 3: cupones_uso
-- Justificación: Registra qué cupón se usó en cada pedido.
-- Esto permite auditoría de descuentos y evitar abusos.
--
-- Restricciones:
--   - UNIQUE: un cupón solo se usa una vez por pedido
--   - FK: cupón y pedido válidos
---------------------------------------------------------------

CREATE TABLE cupones_uso (
    id_uso          INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_cupon        INT UNSIGNED    NOT NULL,
    id_pedido       INT UNSIGNED    NOT NULL,
    id_cliente      INT UNSIGNED    NOT NULL,
    descuento_aplicado DECIMAL(10,2) NOT NULL,
    fecha_uso       DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    -- Un cupón solo se aplica una vez por pedido
    CONSTRAINT uq_cupon_pedido UNIQUE (id_cupon, id_pedido),
    CONSTRAINT fk_cu_cupon
        FOREIGN KEY (id_cupon) REFERENCES cupones(id_cupon)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_cu_pedido
        FOREIGN KEY (id_pedido) REFERENCES pedidos(id_pedido)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_cu_cliente
        FOREIGN KEY (id_cliente) REFERENCES clientes(id_cliente)
        ON DELETE CASCADE ON UPDATE CASCADE,
    INDEX idx_cu_cupon (id_cupon),
    INDEX idx_cu_pedido (id_pedido),
    INDEX idx_cu_cliente (id_cliente)
) ENGINE=InnoDB;

----------------------------------------------------------------
-- TABLA 4: historial_precios
-- Justificación: Registra cada cambio de precio de un producto.
-- Fundamental para el análisis de negocio, auditoría y cumplimiento
-- legal (en España, la ley obliga a mostrar el precio anterior en rebajas).
--
-- Restricciones:
--   - CHECK: precios positivos
--   - FK: producto válido
---------------------------------------------------------------

CREATE TABLE historial_precios (
    id_historial    INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_producto     INT UNSIGNED    NOT NULL,
    precio_anterior DECIMAL(10,2)   NOT NULL,
    precio_nuevo    DECIMAL(10,2)   NOT NULL,
    fecha_cambio    DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    motivo          VARCHAR(255)    NULL,
    -- Precios siempre positivos
    CONSTRAINT chk_precio_anterior CHECK (precio_anterior >= 0),
    CONSTRAINT chk_precio_nuevo CHECK (precio_nuevo >= 0),
    CONSTRAINT fk_hp_producto
        FOREIGN KEY (id_producto) REFERENCES productos(id_producto)
        ON DELETE CASCADE ON UPDATE CASCADE,
    INDEX idx_hp_producto (id_producto),
    INDEX idx_hp_fecha (fecha_cambio)
) ENGINE=InnoDB;

---------------------------------------------------------------------
-- TRIGGER: Registrar automáticamente los cambios de precio
-- Se activa antes de UPDATE en productos si el precio de este cambia
---------------------------------------------------------------------

DELIMITER $$

CREATE TRIGGER trg_historial_precio
BEFORE UPDATE ON productos
FOR EACH ROW
BEGIN
    IF OLD.precio <> NEW.precio THEN
        INSERT INTO historial_precios (id_producto, precio_anterior, precio_nuevo, motivo)
        VALUES (OLD.id_producto, OLD.precio, NEW.precio, 'Actualización de precio');
    END IF;
END$$

DELIMITER ;

------------------------------------------------
-- DATOS DE EJEMPLO para las nuevas tablas
------------------------------------------------

-- Cupones de ejemplo
INSERT INTO cupones (codigo, descripcion, tipo_descuento, valor_descuento, compra_minima, max_usos, fecha_inicio, fecha_fin)
VALUES
    ('BIENVENIDO10', 'Descuento de bienvenida 10%', 'PORCENTAJE', 10.00, 20.00, 1000, '2024-01-01 00:00:00', '2026-12-31 23:59:59'),
    ('VERANO25', 'Rebajas de verano 25€', 'FIJO', 25.00, 100.00, 500, '2025-06-01 00:00:00', '2025-09-30 23:59:59'),
    ('PREMIUM15', 'Descuento premium 15%', 'PORCENTAJE', 15.00, 50.00, 200, '2025-01-01 00:00:00', '2025-12-31 23:59:59');

-- Valoraciones de ejemplo (sobre productos existentes)
INSERT INTO valoraciones (id_cliente, id_producto, puntuacion, titulo, comentario, verificada)
VALUES
    (1, 1, 5, 'Excelente producto', 'Muy buena calidad y llegó rápido. Lo recomiendo.', 1),
    (2, 1, 4, 'Buena compra', 'Relación calidad-precio muy buena.', 1),
    (3, 2, 3, 'Normal', 'Cumple su función pero esperaba algo mejor.', 0),
    (1, 3, 5, 'Impresionante', 'Superó mis expectativas.', 1),
    (4, 1, 2, 'Mejorable', 'El acabado no es el mejor.', 0);

---------------------------------------------------------------
-- ANÁLISIS DEL IMPACTO EN EL MODELO
---------------------------------------------------------------
-- 
-- 1. INTEGRIDAD: Las nuevas tablas refuerzan la integridad con
--    constraints CHECK y UNIQUE que previenen los datos inconsistentes.
--
-- 2. RENDIMIENTO:
--    - valoraciones: Índice en id_producto para consultas rápidas
--      de rating promedio por producto.
--    - cupones: Índice compuesto en fechas para validar vigencia.
--    - historial_precios: El trigger añade una escritura extra por
--      cada UPDATE de precio, pero es asumible dado que los cambios
--      de precio son infrecuentes comparados con las lecturas.
--
-- 3. ESCALABILIDAD: Las tablas nuevas crecen linealmente con el
--    uso (una valoración por cliente-producto, un uso por cupón-pedido).
--    No generan explosión combinatoria.
--
-- 4. NORMALIZACIÓN: Se mantiene 3FN en todas las tablas nuevas.
--    No hay dependencias transitivas ni atributos calculados.