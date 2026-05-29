-- Crear base de datos
CREATE DATABASE IF NOT EXISTS ecommerce_dam1
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE ecommerce_dam1;

-- =========================
-- TABLA: clientes
-- =========================
CREATE TABLE clientes (
  id_cliente        INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  nombre            VARCHAR(50)      NOT NULL,
  apellidos         VARCHAR(80)      NOT NULL,
  email             VARCHAR(100)     NOT NULL UNIQUE,
  telefono          VARCHAR(20),
  fecha_registro    DATETIME         NOT NULL DEFAULT CURRENT_TIMESTAMP,
  activo            TINYINT(1)       NOT NULL DEFAULT 1,
  fecha_nacimiento  DATE             NULL,
  nif               VARCHAR(15)      NULL,
  genero            ENUM('M','F','O') NULL,
  INDEX idx_clientes_email (email),
  INDEX idx_clientes_apellidos (apellidos)
) ENGINE=InnoDB;

-- =========================
-- TABLA: direcciones_cliente
-- =========================
CREATE TABLE direcciones_cliente (
  id_direccion      INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  id_cliente        INT UNSIGNED    NOT NULL,
  alias             VARCHAR(50)     NOT NULL, -- Ej: "Casa", "Trabajo"
  nombre_receptor   VARCHAR(50)     NOT NULL,
  apellidos_receptor VARCHAR(80)    NOT NULL,
  telefono_contacto VARCHAR(20),
  direccion         VARCHAR(150)    NOT NULL,
  ciudad            VARCHAR(80)     NOT NULL,
  provincia         VARCHAR(80)     NOT NULL,
  codigo_postal     VARCHAR(10)     NOT NULL,
  pais              VARCHAR(80)     NOT NULL DEFAULT 'España',
  es_principal      TINYINT(1)      NOT NULL DEFAULT 0,
  fecha_creacion    DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_dir_cliente
    FOREIGN KEY (id_cliente) REFERENCES clientes(id_cliente)
    ON DELETE CASCADE ON UPDATE CASCADE,
  INDEX idx_dir_cliente (id_cliente),
  INDEX idx_dir_cp (codigo_postal)
) ENGINE=InnoDB;

-- =========================
-- TABLA: categorias
-- =========================
CREATE TABLE categorias (
  id_categoria      INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  nombre            VARCHAR(80)     NOT NULL,
  descripcion       VARCHAR(255),
  categoria_padre   INT UNSIGNED    NULL,
  activa            TINYINT(1)      NOT NULL DEFAULT 1,
  CONSTRAINT fk_categoria_padre
    FOREIGN KEY (categoria_padre) REFERENCES categorias(id_categoria)
    ON DELETE SET NULL ON UPDATE CASCADE,
  INDEX idx_categorias_nombre (nombre)
) ENGINE=InnoDB;

-- =========================
-- TABLA: productos
-- =========================
CREATE TABLE productos (
  id_producto       INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  nombre            VARCHAR(120)    NOT NULL,
  descripcion       TEXT,
  precio            DECIMAL(10,2)   NOT NULL,
  stock_actual      INT             NOT NULL DEFAULT 0,
  sku               VARCHAR(50)     NOT NULL UNIQUE,
  fecha_alta        DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
  activo            TINYINT(1)      NOT NULL DEFAULT 1,
  iva_porcentaje    DECIMAL(5,2)    NOT NULL DEFAULT 21.00,
  INDEX idx_productos_nombre (nombre),
  INDEX idx_productos_precio (precio),
  INDEX idx_productos_activo (activo)
) ENGINE=InnoDB;

-- =========================
-- TABLA: producto_categoria (N-N)
-- =========================
CREATE TABLE producto_categoria (
  id_producto       INT UNSIGNED    NOT NULL,
  id_categoria      INT UNSIGNED    NOT NULL,
  PRIMARY KEY (id_producto, id_categoria),
  CONSTRAINT fk_pc_producto
    FOREIGN KEY (id_producto) REFERENCES productos(id_producto)
    ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT fk_pc_categoria
    FOREIGN KEY (id_categoria) REFERENCES categorias(id_categoria)
    ON DELETE CASCADE ON UPDATE CASCADE,
  INDEX idx_pc_categoria (id_categoria)
) ENGINE=InnoDB;

-- =========================
-- TABLA: pedidos
-- =========================
CREATE TABLE pedidos (
  id_pedido         INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  id_cliente        INT UNSIGNED    NOT NULL,
  fecha_pedido      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
  estado            ENUM('PENDIENTE','PAGADO','ENVIADO','CANCELADO','DEVUELTO')
                    NOT NULL DEFAULT 'PENDIENTE',
  total_bruto       DECIMAL(12,2)   NOT NULL DEFAULT 0.00,
  total_iva         DECIMAL(12,2)   NOT NULL DEFAULT 0.00,
  total_neto        DECIMAL(12,2)   NOT NULL DEFAULT 0.00,
  metodo_pago       VARCHAR(50)     NULL,
  observaciones     VARCHAR(255)    NULL,
  id_direccion_envio INT UNSIGNED   NULL,
  fecha_actualizacion DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP
                    ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_pedido_cliente
    FOREIGN KEY (id_cliente) REFERENCES clientes(id_cliente)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_pedido_direccion
    FOREIGN KEY (id_direccion_envio) REFERENCES direcciones_cliente(id_direccion)
    ON DELETE SET NULL ON UPDATE CASCADE,
  INDEX idx_pedidos_cliente (id_cliente),
  INDEX idx_pedidos_fecha (fecha_pedido),
  INDEX idx_pedidos_estado (estado)
) ENGINE=InnoDB;

-- =========================
-- TABLA: lineas_pedido
-- =========================
CREATE TABLE lineas_pedido (
  id_linea          INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  id_pedido         INT UNSIGNED    NOT NULL,
  id_producto       INT UNSIGNED    NOT NULL,
  cantidad          INT             NOT NULL,
  precio_unitario   DECIMAL(10,2)   NOT NULL,
  iva_porcentaje    DECIMAL(5,2)    NOT NULL,
  total_linea       DECIMAL(12,2)   NOT NULL,
  CONSTRAINT fk_lp_pedido
    FOREIGN KEY (id_pedido) REFERENCES pedidos(id_pedido)
    ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT fk_lp_producto
    FOREIGN KEY (id_producto) REFERENCES productos(id_producto)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  INDEX idx_lp_pedido (id_pedido),
  INDEX idx_lp_producto (id_producto)
) ENGINE=InnoDB;

-- =========================
-- TABLA: pagos
-- =========================
CREATE TABLE pagos (
  id_pago           INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  id_pedido         INT UNSIGNED    NOT NULL,
  fecha_pago        DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
  importe           DECIMAL(12,2)   NOT NULL,
  metodo_pago       ENUM('TARJETA','PAYPAL','TRANSFERENCIA','CONTRAREEMBOLSO')
                    NOT NULL,
  estado_pago       ENUM('PENDIENTE','CONFIRMADO','FALLIDO','REEMBOLSADO')
                    NOT NULL DEFAULT 'CONFIRMADO',
  referencia_externa VARCHAR(100)   NULL,
  CONSTRAINT fk_pago_pedido
    FOREIGN KEY (id_pedido) REFERENCES pedidos(id_pedido)
    ON DELETE CASCADE ON UPDATE CASCADE,
  INDEX idx_pagos_pedido (id_pedido),
  INDEX idx_pagos_fecha (fecha_pago),
  INDEX idx_pagos_estado (estado_pago)
) ENGINE=InnoDB;

-- =========================
-- TABLA: envios
-- =========================
CREATE TABLE envios (
  id_envio          INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  id_pedido         INT UNSIGNED    NOT NULL,
  fecha_envio       DATETIME        NULL,
  fecha_entrega_estimada DATETIME   NULL,
  fecha_entrega_real DATETIME       NULL,
  empresa_transporte VARCHAR(80)    NOT NULL,
  codigo_seguimiento VARCHAR(100)   NULL,
  coste_envio       DECIMAL(10,2)   NOT NULL DEFAULT 0.00,
  estado_envio      ENUM('PENDIENTE','EN_TRANSITO','ENTREGADO','INCIDENCIA','DEVUELTO')
                    NOT NULL DEFAULT 'PENDIENTE',
  CONSTRAINT fk_envio_pedido
    FOREIGN KEY (id_pedido) REFERENCES pedidos(id_pedido)
    ON DELETE CASCADE ON UPDATE CASCADE,
  INDEX idx_envios_pedido (id_pedido),
  INDEX idx_envios_estado (estado_envio),
  INDEX idx_envios_empresa (empresa_transporte)
) ENGINE=InnoDB;

-- =========================
-- TABLA: movimientos_stock
-- =========================
CREATE TABLE movimientos_stock (
  id_movimiento     INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  id_producto       INT UNSIGNED    NOT NULL,
  fecha_movimiento  DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
  tipo_movimiento   ENUM('ENTRADA','SALIDA','AJUSTE') NOT NULL,
  cantidad          INT             NOT NULL,
  stock_antes       INT             NOT NULL,
  stock_despues     INT             NOT NULL,
  referencia        VARCHAR(100)    NULL, -- Ej: nº pedido, albarán, etc.
  observaciones     VARCHAR(255)    NULL,
  CONSTRAINT fk_ms_producto
    FOREIGN KEY (id_producto) REFERENCES productos(id_producto)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  INDEX idx_ms_producto (id_producto),
  INDEX idx_ms_fecha (fecha_movimiento),
  INDEX idx_ms_tipo (tipo_movimiento)
) ENGINE=InnoDB;