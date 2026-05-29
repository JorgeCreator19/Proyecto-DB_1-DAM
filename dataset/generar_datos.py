import random
import datetime
from collections import defaultdict

import sys
import re
import hashlib

# =========================
# CONFIG / SEED
# =========================

def seed_from_id(user_id: str) -> int:
    """
    Genera una seed numérica estable a partir de un identificador cualquiera
    (DNI/NIE/pasaporte/ID extranjero).

    Regla:
    1) Si hay un bloque de dígitos de 6 a 12, se usa como seed directa.
    2) Si no hay dígitos, se usa un hash SHA-256 estable y se convierte a int.
    """
    s = user_id.strip().upper()

    # 1) Si hay números, usar un bloque razonable
    m = re.search(r"(\d{6,12})", s)
    if m:
        return int(m.group(1))

    # 2) Si no hay números, hash estable -> 32-bit
    digest = hashlib.sha256(s.encode("utf-8")).hexdigest()
    return int(digest[:8], 16)


def usage_exit() -> None:
    raise SystemExit(
        "Uso:\n"
        "  python generar_datos.py <IDENTIFICADOR> [salida.sql]\n\n"
        "Ejemplos:\n"
        "  python generar_datos.py 12345678Z\n"
        "  python generar_datos.py X1234567L datos_insert.sql\n"
        "  python generar_datos.py AB123456 salida.sql\n"
        "  python generar_datos.py PASSPORT-ABCDEF salida.sql\n"
    )


if len(sys.argv) < 2:
    usage_exit()

ID_INPUT = sys.argv[1]
SEED = seed_from_id(ID_INPUT)
random.seed(SEED)

OUT_PATH = sys.argv[2] if len(sys.argv) >= 3 else "datos_insert.sql"

# =========================
# SIZE SETTINGS
# =========================

N_CLIENTES = 20000
N_DIRECCIONES = 30000
N_CATEGORIAS = 200
N_PRODUCTOS = 10000
N_PEDIDOS = 50000
N_LINEAS = 200000

# =========================
# DATA POOLS
# =========================

nombres_m = [
    'Juan','Carlos','Jose','Miguel','Antonio','Francisco','David','Javier','Daniel','Pedro',
    'Manuel','Alejandro','Rafael','Sergio','Fernando','Alvaro','Ruben','Pablo','Angel','Adrian'
]
nombres_f = [
    'Maria','Carmen','Ana','Isabel','Laura','Marta','Sara','Patricia','Elena','Lucia',
    'Cristina','Paula','Raquel','Beatriz','Silvia','Nuria','Andrea','Rocio','Sonia','Teresa'
]
apellidos = [
    'Garcia','Fernandez','Gonzalez','Rodriguez','Lopez','Martinez','Sanchez','Perez','Gomez','Martin',
    'Jimenez','Ruiz','Hernandez','Diaz','Moreno','Muñoz','Alvarez','Romero','Alonso','Gutierrez',
    'Navarro','Torres','Dominguez','Vazquez','Ramos','Gil','Ramirez','Serrano','Blanco','Molina'
]

ciudades = [
    ('Madrid','Madrid'),('Barcelona','Barcelona'),('Valencia','Valencia'),('Sevilla','Sevilla'),
    ('Zaragoza','Zaragoza'),('Malaga','Malaga'),('Murcia','Murcia'),('Palma','Islas Baleares'),
    ('Las Palmas de Gran Canaria','Las Palmas'),('Bilbao','Bizkaia'),
    ('Alicante','Alicante'),('Cordoba','Cordoba'),('Valladolid','Valladolid'),('Vigo','Pontevedra'),
    ('Gijon','Asturias'),('A Coruna','A Coruna'),('Granada','Granada'),('Vitoria-Gasteiz','Alava'),
    ('Elche','Alicante'),('Oviedo','Asturias')
]

tipos_via = ['Calle','Avenida','Plaza','Paseo','Camino','Ronda','Travesia']
calles = [
    'Mayor','Real','Del Sol','De la Luna','Del Mercado','De la Estacion','Del Mar','Del Rio',
    'De la Paz','De la Libertad','De la Iglesia','De las Flores','De los Olivos','Del Parque',
    'De la Fuente','De la Escuela'
]

categorias_base = [
    'Electronica','Informatica','Telefonia','Hogar','Cocina','Jardin','Deporte','Moda','Calzado','Belleza',
    'Salud','Libros','Papeleria','Juguetes','Bebes','Automovil','Mascotas','Videojuegos','Musica','Oficina'
]

producto_adj = [
    'Profesional','Compacto','Avanzado','Basico','Premium','Eco','Smart','Pro','Max','Mini',
    'Plus','Lite','Ultra','Hibrido','Inalambrico','Reforzado'
]
producto_noun = [
    'raton','teclado','monitor','portatil','tablet','smartphone','auriculares','altavoz','impresora',
    'router','camara','cafetera','sarten','aspirador','taladro','bicicleta','zapatillas','chaqueta',
    'reloj','mochila','libro','cuaderno','juego','set de maquillaje','suplemento','collar para mascota'
]

transportistas = ['Correos','SEUR','MRW','DHL','GLS','UPS','NACEX']
metodos_pago = ['TARJETA','PAYPAL','TRANSFERENCIA','CONTRAREEMBOLSO']
estados_pedido = ['PENDIENTE','PAGADO','ENVIADO','CANCELADO','DEVUELTO']

# =========================
# HELPERS
# =========================

def esc(s: str) -> str:
    return s.replace("\\", "\\\\").replace("'", "''")

def rand_date(start: datetime.datetime, end: datetime.datetime) -> datetime.datetime:
    # inclusive start, exclusive end
    delta = end - start
    seconds = int(delta.total_seconds())
    return start + datetime.timedelta(seconds=random.randrange(seconds))

def chunked(iterable, n):
    for i in range(0, len(iterable), n):
        yield iterable[i:i+n]

def fmt_dt(dt: datetime.datetime) -> str:
    return dt.strftime('%Y-%m-%d %H:%M:%S')

def fmt_d(d: datetime.date) -> str:
    return d.strftime('%Y-%m-%d')

start_reg = datetime.datetime(2022, 1, 1)
end_now = datetime.datetime(2026, 1, 16, 10, 0, 0)

# =========================
# GENERATION
# =========================

# Categories
cats = []
for i in range(1, N_CATEGORIAS + 1):
    base = random.choice(categorias_base)
    nombre = f"{base} {i:03d}" if i > len(categorias_base) else base
    descripcion = f"Productos de {base.lower()} para uso diario y profesional."
    padre = None
    if i > 20 and random.random() < 0.7:
        padre = random.randint(1, 20)
    activa = 1 if random.random() < 0.95 else 0
    cats.append((nombre, descripcion, padre, activa))

# Products
prods = []
for i in range(1, N_PRODUCTOS + 1):
    nombre = f"{random.choice(producto_noun).title()} {random.choice(producto_adj)}"
    descripcion = f"{nombre} con excelente relacion calidad-precio, garantia y soporte en Espana."
    precio = round(random.uniform(3.5, 1299.0), 2)
    sku = f"SKU-{i:06d}"
    fecha_alta = rand_date(datetime.datetime(2021, 1, 1), end_now)
    activo = 1 if random.random() < 0.97 else 0
    iva = random.choice([4.00, 10.00, 21.00])
    stock_actual = 0
    prods.append((nombre, descripcion, precio, stock_actual, sku, fecha_alta, activo, iva))

# producto_categoria mapping
pc = []
for pid in range(1, N_PRODUCTOS + 1):
    k = random.randint(1, 5)
    cat_ids = random.sample(range(1, N_CATEGORIAS + 1), k)
    for cid in cat_ids:
        pc.append((pid, cid))

# Clientes
clientes = []
for i in range(1, N_CLIENTES + 1):
    genero = random.choices(['M','F','O'], weights=[0.48, 0.50, 0.02])[0]
    if genero == 'M':
        nombre = random.choice(nombres_m)
    elif genero == 'F':
        nombre = random.choice(nombres_f)
    else:
        nombre = random.choice(nombres_m + nombres_f)

    ape1 = random.choice(apellidos)
    ape2 = random.choice(apellidos)
    apes = f"{ape1} {ape2}"
    email = f"{nombre}.{ape1}.{i}@example.com".lower().replace(' ', '')
    telefono = f"6{random.randint(10000000, 99999999)}"
    fecha_registro = rand_date(start_reg, end_now)
    activo = 1 if random.random() < 0.96 else 0
    nacimiento = datetime.date(random.randint(1950, 2006), random.randint(1, 12), random.randint(1, 28))
    nif_num = random.randint(10000000, 99999999)
    nif = f"{nif_num}{random.choice('TRWAGMYFPDXBNJZSQVHLCKE')}"
    clientes.append((nombre, apes, email, telefono, fecha_registro, activo, nacimiento, nif, genero))

# Direcciones
aliases = ['Casa','Trabajo','Segunda residencia','Familia','Almacen','Oficina']
direcciones = []
dirs_por_cliente = defaultdict(list)
for did in range(1, N_DIRECCIONES + 1):
    id_cliente = random.randint(1, N_CLIENTES)
    alias = random.choice(aliases)

    c = clientes[id_cliente - 1]
    nombre_receptor = c[0]
    apellidos_receptor = c[1]
    telefono_contacto = c[3]

    via = random.choice(tipos_via)
    calle = random.choice(calles)
    num = random.randint(1, 199)
    piso = random.choice(['',' 1A',' 2B',' 3C',' 4D',' 5E',' Bajo',' Atico'])
    direccion = f"{via} {calle}, {num}{piso}".strip()

    ciudad, provincia = random.choice(ciudades)
    cp = f"{random.randint(1000, 52999):05d}"

    # Mantengo "Espana" como en tu generador original (si quieres "España", cambia aquí)
    pais = 'Espana'
    es_principal = 0
    fecha_creacion = rand_date(c[4], end_now)

    direcciones.append((
        id_cliente, alias, nombre_receptor, apellidos_receptor, telefono_contacto,
        direccion, ciudad, provincia, cp, pais, es_principal, fecha_creacion
    ))
    dirs_por_cliente[id_cliente].append(did)

# Ensure one principal per cliente when has address
for cid, dids in dirs_por_cliente.items():
    principal = random.choice(dids)
    idx = principal - 1
    row = list(direcciones[idx])
    row[10] = 1
    direcciones[idx] = tuple(row)

# Pedidos and lines
pedidos = []
lineas = []

lineas_por_pedido = [1] * N_PEDIDOS
remaining = N_LINEAS - N_PEDIDOS
for _ in range(remaining):
    lineas_por_pedido[random.randrange(N_PEDIDOS)] += 1

sum_bruto = [0.0] * N_PEDIDOS
sum_iva = [0.0] * N_PEDIDOS
sum_neto = [0.0] * N_PEDIDOS

for pid in range(1, N_PEDIDOS + 1):
    id_cliente = random.randint(1, N_CLIENTES)
    fecha_pedido = rand_date(datetime.datetime(2022, 1, 1), end_now)
    estado = random.choices(estados_pedido, weights=[0.10, 0.55, 0.20, 0.10, 0.05])[0]
    metodo_pago_txt = random.choice(['Tarjeta','PayPal','Transferencia bancaria','Contra reembolso'])
    observ = random.choice([None, None, None, 'Entrega en horario de manana', 'Dejar en conserjeria', 'Llamar antes de entregar', 'Paquete regalo'])

    dids = dirs_por_cliente.get(id_cliente)
    id_dir = random.choice(dids) if dids else None

    pedidos.append([id_cliente, fecha_pedido, estado, 0.0, 0.0, 0.0, metodo_pago_txt, observ, id_dir])

    for _ in range(lineas_por_pedido[pid - 1]):
        id_producto = random.randint(1, N_PRODUCTOS)
        cantidad = random.randint(1, 5)
        precio_unitario = prods[id_producto - 1][2]
        iva_pct = float(prods[id_producto - 1][7])

        bruto = round(cantidad * float(precio_unitario), 2)
        iva_amt = round(bruto * iva_pct / 100.0, 2)
        neto = round(bruto + iva_amt, 2)

        sum_bruto[pid - 1] += bruto
        sum_iva[pid - 1] += iva_amt
        sum_neto[pid - 1] += neto

        lineas.append((pid, id_producto, cantidad, round(float(precio_unitario), 2), iva_pct, neto))

for i, p in enumerate(pedidos):
    p[3] = round(sum_bruto[i], 2)
    p[4] = round(sum_iva[i], 2)
    p[5] = round(sum_neto[i], 2)

# Pagos
pagos = []
for pid, p in enumerate(pedidos, start=1):
    estado = p[2]
    if estado in ('PAGADO','ENVIADO','DEVUELTO'):
        metodo = random.choice(metodos_pago)
        estado_pago = random.choices(['CONFIRMADO','REEMBOLSADO'], weights=[0.92, 0.08])[0] if estado == 'DEVUELTO' else 'CONFIRMADO'
        fecha_pago = p[1] + datetime.timedelta(hours=random.randint(0, 72))
        ref = f"PAY-{pid:06d}-{random.randint(1000, 9999)}"
        pagos.append((pid, fecha_pago, p[5], metodo, estado_pago, ref))
    elif estado == 'PENDIENTE' and random.random() < 0.25:
        metodo = random.choice(metodos_pago)
        fecha_pago = p[1] + datetime.timedelta(hours=random.randint(0, 24))
        ref = f"PAY-{pid:06d}-{random.randint(1000, 9999)}"
        pagos.append((pid, fecha_pago, p[5], metodo, 'PENDIENTE', ref))
    elif estado == 'CANCELADO' and random.random() < 0.10:
        metodo = random.choice(metodos_pago)
        fecha_pago = p[1] + datetime.timedelta(hours=random.randint(0, 24))
        ref = f"PAY-{pid:06d}-{random.randint(1000, 9999)}"
        pagos.append((pid, fecha_pago, p[5], metodo, 'FALLIDO', ref))

# Envios
envios = []
for pid, p in enumerate(pedidos, start=1):
    estado = p[2]
    if estado in ('ENVIADO','DEVUELTO'):
        fecha_envio = p[1] + datetime.timedelta(days=random.randint(1, 5))
        est = random.choices(['EN_TRANSITO','ENTREGADO','INCIDENCIA','DEVUELTO'], weights=[0.25, 0.60, 0.10, 0.05])[0]
        if estado == 'DEVUELTO':
            est = 'DEVUELTO'
        entrega_est = fecha_envio + datetime.timedelta(days=random.randint(1, 4))
        entrega_real = entrega_est + datetime.timedelta(days=random.randint(0, 2)) if est in ('ENTREGADO','DEVUELTO') else None
        empresa = random.choice(transportistas)
        seg = f"TRK{pid:08d}{random.randint(10, 99)}"
        coste = round(random.uniform(0, 12.99), 2)
        envios.append((pid, fecha_envio, entrega_est, entrega_real, empresa, seg, coste, est))

# Movimientos de stock
movs = []
stock = [0] * (N_PRODUCTOS + 1)

# Initial stock
for prod_id in range(1, N_PRODUCTOS + 1):
    inicial = random.randint(0, 250)
    stock_antes = stock[prod_id]
    stock_despues = stock_antes + inicial
    stock[prod_id] = stock_despues
    fecha = rand_date(datetime.datetime(2021, 1, 1), datetime.datetime(2023, 1, 1))
    movs.append((prod_id, fecha, 'ENTRADA', inicial, stock_antes, stock_despues, f"ALB-{prod_id:06d}", 'Stock inicial de almacen'))

# Salidas by order lines (skip cancelled)
for (id_pedido, id_producto, cantidad, precio_u, iva_pct, total_linea) in lineas:
    estado = pedidos[id_pedido - 1][2]
    if estado == 'CANCELADO':
        continue

    stock_antes = stock[id_producto]
    if stock_antes >= cantidad:
        stock_despues = stock_antes - cantidad
        tipo = 'SALIDA'
        obs = 'Salida por venta'
        cantidad_mov = -cantidad
    else:
        ajuste = cantidad + random.randint(0, 10)
        stock_despues = stock_antes + ajuste - cantidad
        tipo = 'AJUSTE'
        obs = 'Ajuste de inventario y salida por venta'
        cantidad_mov = (stock_despues - stock_antes)

    stock[id_producto] = stock_despues
    fecha = pedidos[id_pedido - 1][1] + datetime.timedelta(hours=random.randint(0, 48))
    movs.append((id_producto, fecha, tipo, cantidad_mov, stock_antes, stock_despues, f"PED-{id_pedido:06d}", obs))

# =========================
# WRITE SQL
# =========================

with open(OUT_PATH, 'w', encoding='utf-8') as f:
    f.write("SET NAMES utf8mb4;\n")
    f.write("SET FOREIGN_KEY_CHECKS=0;\n")
    f.write("START TRANSACTION;\n\n")

    # Trazabilidad (no guardamos el ID literal; solo la seed)
    f.write("-- DATASET INDIVIDUAL\n")
    f.write(f"-- Numeric seed: {SEED}\n")
    f.write(f"SET @seed = {SEED};\n\n")

    # categorias
    f.write("-- ============\n-- DATOS: categorias\n-- ============\n")
    for chunk in chunked(cats, 500):
        values = []
        for (nombre, desc, padre, activa) in chunk:
            padre_sql = 'NULL' if padre is None else str(padre)
            values.append(f"('{esc(nombre)}','{esc(desc)}',{padre_sql},{activa})")
        f.write("INSERT INTO categorias (nombre, descripcion, categoria_padre, activa) VALUES\n  " + ",\n  ".join(values) + ";\n")
    f.write("\n")

    # productos
    f.write("-- ============\n-- DATOS: productos\n-- ============\n")
    for chunk in chunked(prods, 300):
        values = []
        for (nombre, desc, precio, stock_actual, sku, fecha_alta, activo, iva) in chunk:
            values.append(
                "("
                f"'{esc(nombre)}','{esc(desc)}',{precio:.2f},{stock_actual},'{sku}','{fmt_dt(fecha_alta)}',{activo},{iva:.2f}"
                ")"
            )
        f.write("INSERT INTO productos (nombre, descripcion, precio, stock_actual, sku, fecha_alta, activo, iva_porcentaje) VALUES\n  " + ",\n  ".join(values) + ";\n")
    f.write("\n")

    # producto_categoria
    f.write("-- ============\n-- DATOS: producto_categoria\n-- ============\n")
    for chunk in chunked(pc, 1000):
        values = [f"({pid},{cid})" for pid, cid in chunk]
        f.write("INSERT INTO producto_categoria (id_producto, id_categoria) VALUES\n  " + ",\n  ".join(values) + ";\n")
    f.write("\n")

    # clientes
    f.write("-- ============\n-- DATOS: clientes\n-- ============\n")
    for chunk in chunked(clientes, 500):
        values = []
        for (nombre, apes, email, tel, f_reg, activo, nac, nif, gen) in chunk:
            values.append(
                "("
                f"'{esc(nombre)}','{esc(apes)}','{esc(email)}','{tel}','{fmt_dt(f_reg)}',{activo},'{fmt_d(nac)}','{nif}','{gen}'"
                ")"
            )
        f.write("INSERT INTO clientes (nombre, apellidos, email, telefono, fecha_registro, activo, fecha_nacimiento, nif, genero) VALUES\n  " + ",\n  ".join(values) + ";\n")
    f.write("\n")

    # direcciones_cliente
    f.write("-- ============\n-- DATOS: direcciones_cliente\n-- ============\n")
    for chunk in chunked(direcciones, 500):
        values = []
        for (id_cliente, alias, nom_r, ape_r, tel_c, dir_txt, ciudad, prov, cp, pais, principal, f_crea) in chunk:
            values.append(
                "("
                f"{id_cliente},'{esc(alias)}','{esc(nom_r)}','{esc(ape_r)}','{tel_c}','{esc(dir_txt)}','{esc(ciudad)}','{esc(prov)}','{cp}','{esc(pais)}',{principal},'{fmt_dt(f_crea)}'"
                ")"
            )
        f.write("INSERT INTO direcciones_cliente (id_cliente, alias, nombre_receptor, apellidos_receptor, telefono_contacto, direccion, ciudad, provincia, codigo_postal, pais, es_principal, fecha_creacion) VALUES\n  " + ",\n  ".join(values) + ";\n")
    f.write("\n")

    # pedidos
    f.write("-- ============\n-- DATOS: pedidos\n-- ============\n")
    for chunk_start in range(0, len(pedidos), 300):
        chunk = pedidos[chunk_start:chunk_start + 300]
        values = []
        for (id_cliente, fecha, estado, tbr, tiva, tnet, mp, obs, id_dir) in chunk:
            dir_sql = 'NULL' if id_dir is None else str(id_dir)
            obs_sql = 'NULL' if obs is None else f"'{esc(obs)}'"
            mp_sql = 'NULL' if mp is None else f"'{esc(mp)}'"
            values.append(
                f"({id_cliente},'{fmt_dt(fecha)}','{estado}',{tbr:.2f},{tiva:.2f},{tnet:.2f},{mp_sql},{obs_sql},{dir_sql},'{fmt_dt(fecha)}')"
            )
        f.write("INSERT INTO pedidos (id_cliente, fecha_pedido, estado, total_bruto, total_iva, total_neto, metodo_pago, observaciones, id_direccion_envio, fecha_actualizacion) VALUES\n  " + ",\n  ".join(values) + ";\n")
    f.write("\n")

    # lineas_pedido
    f.write("-- ============\n-- DATOS: lineas_pedido\n-- ============\n")
    for chunk in chunked(lineas, 500):
        values = []
        for (id_pedido, id_prod, cant, precio_u, iva_pct, total_linea) in chunk:
            values.append(f"({id_pedido},{id_prod},{cant},{precio_u:.2f},{iva_pct:.2f},{total_linea:.2f})")
        f.write("INSERT INTO lineas_pedido (id_pedido, id_producto, cantidad, precio_unitario, iva_porcentaje, total_linea) VALUES\n  " + ",\n  ".join(values) + ";\n")
    f.write("\n")

    # pagos
    f.write("-- ============\n-- DATOS: pagos\n-- ============\n")
    for chunk in chunked(pagos, 500):
        values = []
        for (id_pedido, fecha_pago, importe, metodo, estado_pago, ref) in chunk:
            ref_sql = 'NULL' if ref is None else f"'{esc(ref)}'"
            values.append(f"({id_pedido},'{fmt_dt(fecha_pago)}',{importe:.2f},'{metodo}','{estado_pago}',{ref_sql})")
        f.write("INSERT INTO pagos (id_pedido, fecha_pago, importe, metodo_pago, estado_pago, referencia_externa) VALUES\n  " + ",\n  ".join(values) + ";\n")
    f.write("\n")

    # envios
    f.write("-- ============\n-- DATOS: envios\n-- ============\n")
    for chunk in chunked(envios, 500):
        values = []
        for (id_pedido, f_env, f_est, f_real, emp, seg, coste, est) in chunk:
            f_env_sql = 'NULL' if f_env is None else f"'{fmt_dt(f_env)}'"
            f_est_sql = 'NULL' if f_est is None else f"'{fmt_dt(f_est)}'"
            f_real_sql = 'NULL' if f_real is None else f"'{fmt_dt(f_real)}'"
            seg_sql = 'NULL' if seg is None else f"'{esc(seg)}'"
            values.append(f"({id_pedido},{f_env_sql},{f_est_sql},{f_real_sql},'{esc(emp)}',{seg_sql},{coste:.2f},'{est}')")
        f.write("INSERT INTO envios (id_pedido, fecha_envio, fecha_entrega_estimada, fecha_entrega_real, empresa_transporte, codigo_seguimiento, coste_envio, estado_envio) VALUES\n  " + ",\n  ".join(values) + ";\n")
    f.write("\n")

    # movimientos_stock
    f.write("-- ============\n-- DATOS: movimientos_stock\n-- ============\n")
    for chunk in chunked(movs, 500):
        values = []
        for (id_prod, fecha, tipo, cantidad, antes, despues, ref, obs) in chunk:
            ref_sql = 'NULL' if ref is None else f"'{esc(ref)}'"
            obs_sql = 'NULL' if obs is None else f"'{esc(obs)}'"
            values.append(f"({id_prod},'{fmt_dt(fecha)}','{tipo}',{cantidad},{antes},{despues},{ref_sql},{obs_sql})")
        f.write("INSERT INTO movimientos_stock (id_producto, fecha_movimiento, tipo_movimiento, cantidad, stock_antes, stock_despues, referencia, observaciones) VALUES\n  " + ",\n  ".join(values) + ";\n")

    f.write("\nCOMMIT;\n")
    f.write("SET FOREIGN_KEY_CHECKS=1;\n")

print("Generado:", OUT_PATH)
print("Seed numérica:", SEED)
print("Lineas:", len(lineas), "Pagos:", len(pagos), "Envios:", len(envios), "Movs:", len(movs))