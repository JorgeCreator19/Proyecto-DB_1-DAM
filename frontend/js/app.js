/**
 * app.js — Lógica principal del panel de tienda
 */

// ============================================================
//  TEMA OSCURO / CLARO
// ============================================================

const themeToggle = document.getElementById("theme-toggle");
const themeIcon = document.getElementById("theme-icon");
const themeLabel = document.getElementById("theme-label");

function getTheme() {
    return localStorage.getItem("theme") || "dark";
}

function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    if (theme === "dark") {
        themeIcon.textContent = "☀️";
        themeLabel.textContent = "Modo claro";
    } else {
        themeIcon.textContent = "🌙";
        themeLabel.textContent = "Modo oscuro";
    }
    localStorage.setItem("theme", theme);
}

themeToggle.addEventListener("click", () => {
    const current = getTheme();
    applyTheme(current === "dark" ? "light" : "dark");
});

applyTheme(getTheme());

// ============================================================
//  NAVEGACIÓN
// ============================================================

document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.addEventListener("click", () => navigateTo(btn.dataset.page));
});

function navigateTo(page) {
    document.querySelectorAll(".nav-item").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".page").forEach((p) => p.classList.remove("active"));
    document.querySelector(`.nav-item[data-page="${page}"]`).classList.add("active");
    document.getElementById(`page-${page}`).classList.add("active");

    switch (page) {
        case "dashboard":    loadDashboard(); break;
        case "productos":    loadProductos(); break;
        case "clientes":     loadClientes(); break;
        case "pedidos":      loadPedidos(); break;
    }
}

// ============================================================
//  HEALTH CHECK
// ============================================================

async function checkHealth() {
    const dot = document.querySelector(".status-dot");
    const text = document.querySelector(".status-text");
    try {
        await api.health();
        dot.className = "status-dot ok";
        text.textContent = "DB conectada";
    } catch {
        dot.className = "status-dot err";
        text.textContent = "Sin conexión";
    }
}

// ============================================================
//  DASHBOARD
// ============================================================

async function loadDashboard() {
    try {
        const data = await api.stats();

        document.getElementById("stat-clientes").textContent =
            data.total_clientes.toLocaleString("es-ES");
        document.getElementById("stat-productos").textContent =
            data.total_productos.toLocaleString("es-ES");
        document.getElementById("stat-pedidos").textContent =
            data.total_pedidos.toLocaleString("es-ES");
        document.getElementById("stat-ingresos").textContent =
            formatMoney(data.ingresos_totales);
        document.getElementById("stat-pendientes").textContent =
            data.pedidos_pendientes.toLocaleString("es-ES");

        renderBarChart(data.ventas_mensuales);
        renderTopProductos(data.top_productos);
    } catch (err) {
        console.error("Error cargando dashboard:", err);
    }
}

function renderBarChart(ventas) {
    const container = document.getElementById("chart-ventas");
    if (!ventas || ventas.length === 0) {
        container.innerHTML = '<p style="color:var(--text-faint);text-align:center;padding:40px">Sin datos</p>';
        return;
    }

    const sorted = [...ventas].sort((a, b) => a.mes.localeCompare(b.mes));
    const maxVal = Math.max(...sorted.map((v) => v.ingresos));

    container.innerHTML = sorted.map((v) => {
        const pct = maxVal > 0 ? (v.ingresos / maxVal) * 100 : 0;
        return `
            <div class="chart-bar-group">
                <span class="chart-bar-value">${formatMoneyShort(v.ingresos)}</span>
                <div class="chart-bar" style="height:${Math.max(pct, 3)}%"
                     title="${v.num_pedidos} pedidos"></div>
                <span class="chart-bar-label">${v.mes.slice(5)}</span>
            </div>`;
    }).join("");
}

function renderTopProductos(productos) {
    const container = document.getElementById("top-productos");
    if (!productos || productos.length === 0) {
        container.innerHTML = '<p style="color:var(--text-faint);text-align:center;padding:20px">Sin datos</p>';
        return;
    }

    container.innerHTML = productos.map((p, i) => `
        <div class="top-item">
            <span class="top-rank">${i + 1}</span>
            <div class="top-info">
                <div class="top-name">${esc(p.nombre)}</div>
                <div class="top-price">${formatMoney(p.precio)}</div>
            </div>
            <span class="top-sold">${p.total_vendido} uds</span>
        </div>`
    ).join("");
}

// ============================================================
//  PRODUCTOS
// ============================================================

let productosPage = 1;
let productosSearch = "";

document.getElementById("productos-search").addEventListener("input",
    debounce((e) => {
        productosSearch = e.target.value.trim();
        productosPage = 1;
        loadProductos();
    }, 350)
);

async function loadProductos() {
    const tbody = document.getElementById("productos-body");
    tbody.innerHTML = loadingRow(7);

    try {
        const res = await api.productos(productosPage, productosSearch);
        if (res.data.length === 0) {
            tbody.innerHTML = emptyRow(7, "No se encontraron productos");
            document.getElementById("productos-pagination").innerHTML = "";
            return;
        }

        tbody.innerHTML = res.data.map((p) => `
            <tr>
                <td class="cell-id">${p.id_producto}</td>
                <td class="cell-name">${esc(p.nombre)}</td>
                <td>${esc(p.sku)}</td>
                <td class="cell-money">${formatMoney(p.precio)}</td>
                <td>${p.stock_actual}</td>
                <td>${p.activo ? badge("Activo", "active") : badge("Inactivo", "inactive")}</td>
                <td><button class="btn-view" onclick="viewProducto(${p.id_producto})">Ver</button></td>
            </tr>`
        ).join("");

        renderPagination("productos-pagination", res.page, res.per_page, res.total, (p) => {
            productosPage = p;
            loadProductos();
        });
    } catch (err) {
        tbody.innerHTML = errorRow(7, err.message);
    }
}

async function viewProducto(id) {
    const content = document.getElementById("modal-producto-content");
    content.innerHTML = '<span class="spinner"></span> Cargando...';
    openModal("modal-producto");

    try {
        const p = await api.producto(id);
        const cats = p.categorias.map((c) => esc(c.nombre)).join(", ") || "Sin categoría";
        const ratingText = p.total_valoraciones > 0
            ? `${p.rating_medio} ★ (${p.total_valoraciones} val.)`
            : "Sin valoraciones";

        content.innerHTML = `
            <h2>${esc(p.nombre)}</h2>
            <p class="meta">SKU: ${esc(p.sku)} · ID: ${p.id_producto}</p>
            <div class="detail-grid">
                <div><span class="detail-label">Precio</span><span class="detail-value">${formatMoney(p.precio)}</span></div>
                <div><span class="detail-label">IVA</span><span class="detail-value">${p.iva_porcentaje}%</span></div>
                <div><span class="detail-label">Stock</span><span class="detail-value">${p.stock_actual}</span></div>
                <div><span class="detail-label">Estado</span><span class="detail-value">${p.activo ? "Activo" : "Inactivo"}</span></div>
                <div><span class="detail-label">Categorías</span><span class="detail-value">${cats}</span></div>
                <div><span class="detail-label">Rating</span><span class="detail-value">${ratingText}</span></div>
                <div><span class="detail-label">Fecha alta</span><span class="detail-value">${formatDate(p.fecha_alta)}</span></div>
            </div>
            ${p.descripcion ? `<p style="color:var(--text-soft);font-size:0.88rem">${esc(p.descripcion)}</p>` : ""}
        `;
    } catch (err) {
        content.innerHTML = `<p style="color:var(--red)">Error: ${esc(err.message)}</p>`;
    }
}

// ============================================================
//  CLIENTES
// ============================================================

let clientesPage = 1;
let clientesSearch = "";

document.getElementById("clientes-search").addEventListener("input",
    debounce((e) => {
        clientesSearch = e.target.value.trim();
        clientesPage = 1;
        loadClientes();
    }, 350)
);

async function loadClientes() {
    const tbody = document.getElementById("clientes-body");
    tbody.innerHTML = loadingRow(6);

    try {
        const res = await api.clientes(clientesPage, clientesSearch);
        if (res.data.length === 0) {
            tbody.innerHTML = emptyRow(6, "No se encontraron clientes");
            document.getElementById("clientes-pagination").innerHTML = "";
            return;
        }

        tbody.innerHTML = res.data.map((c) => `
            <tr>
                <td class="cell-id">${c.id_cliente}</td>
                <td class="cell-name">${esc(c.nombre)} ${esc(c.apellidos)}</td>
                <td>${esc(c.email)}</td>
                <td>${c.telefono || "—"}</td>
                <td>${c.activo ? badge("Activo", "active") : badge("Inactivo", "inactive")}</td>
                <td><button class="btn-view" onclick="viewCliente(${c.id_cliente})">Ver</button></td>
            </tr>`
        ).join("");

        renderPagination("clientes-pagination", res.page, res.per_page, res.total, (p) => {
            clientesPage = p;
            loadClientes();
        });
    } catch (err) {
        tbody.innerHTML = errorRow(6, err.message);
    }
}

async function viewCliente(id) {
    const content = document.getElementById("modal-cliente-content");
    content.innerHTML = '<span class="spinner"></span> Cargando...';
    openModal("modal-cliente");

    try {
        const c = await api.cliente(id);

        let dirHtml = "";
        if (c.direcciones && c.direcciones.length > 0) {
            dirHtml = `
                <p class="section-title">Direcciones</p>
                <table class="mini-table">
                    <thead><tr><th>Alias</th><th>Ciudad</th><th>CP</th><th>Ppal.</th></tr></thead>
                    <tbody>
                        ${c.direcciones.map((d) => `<tr>
                            <td>${esc(d.alias)}</td>
                            <td>${esc(d.ciudad)}, ${esc(d.provincia)}</td>
                            <td>${esc(d.codigo_postal)}</td>
                            <td>${d.es_principal ? "✓" : ""}</td>
                        </tr>`).join("")}
                    </tbody>
                </table>`;
        }

        let pedHtml = "";
        if (c.pedidos && c.pedidos.length > 0) {
            pedHtml = `
                <p class="section-title">Últimos pedidos</p>
                <table class="mini-table">
                    <thead><tr><th>ID</th><th>Fecha</th><th>Estado</th><th>Total</th></tr></thead>
                    <tbody>
                        ${c.pedidos.map((p) => `<tr>
                            <td>#${p.id_pedido}</td>
                            <td>${formatDate(p.fecha_pedido)}</td>
                            <td>${estadoBadge(p.estado)}</td>
                            <td>${formatMoney(p.total_neto)}</td>
                        </tr>`).join("")}
                    </tbody>
                </table>`;
        }

        content.innerHTML = `
            <h2>${esc(c.nombre)} ${esc(c.apellidos)}</h2>
            <p class="meta">ID: ${c.id_cliente} · Desde: ${formatDate(c.fecha_registro)}</p>
            <div class="detail-grid">
                <div><span class="detail-label">Email</span><span class="detail-value">${esc(c.email)}</span></div>
                <div><span class="detail-label">Teléfono</span><span class="detail-value">${c.telefono || "—"}</span></div>
                <div><span class="detail-label">Gasto total</span><span class="detail-value" style="color:var(--primary)">${formatMoney(c.gasto_total)}</span></div>
                <div><span class="detail-label">Estado</span><span class="detail-value">${c.activo ? "Activo" : "Inactivo"}</span></div>
            </div>
            ${dirHtml}
            ${pedHtml}
        `;
    } catch (err) {
        content.innerHTML = `<p style="color:var(--red)">Error: ${esc(err.message)}</p>`;
    }
}

// ============================================================
//  PEDIDOS
// ============================================================

let pedidosPage = 1;
let pedidosEstado = "";

document.getElementById("pedidos-estado-filter").addEventListener("change", (e) => {
    pedidosEstado = e.target.value;
    pedidosPage = 1;
    loadPedidos();
});

async function loadPedidos() {
    const tbody = document.getElementById("pedidos-body");
    tbody.innerHTML = loadingRow(7);

    try {
        const res = await api.pedidos(pedidosPage, pedidosEstado);
        if (res.data.length === 0) {
            tbody.innerHTML = emptyRow(7, "No se encontraron pedidos");
            document.getElementById("pedidos-pagination").innerHTML = "";
            return;
        }

        tbody.innerHTML = res.data.map((p) => `
            <tr>
                <td class="cell-id">#${p.id_pedido}</td>
                <td class="cell-name">${esc(p.nombre)} ${esc(p.apellidos)}</td>
                <td>${formatDate(p.fecha_pedido)}</td>
                <td>${estadoBadge(p.estado)}</td>
                <td class="cell-money">${formatMoney(p.total_neto)}</td>
                <td>${p.metodo_pago || "—"}</td>
                <td><button class="btn-view" onclick="viewPedido(${p.id_pedido})">Ver</button></td>
            </tr>`
        ).join("");

        renderPagination("pedidos-pagination", res.page, res.per_page, res.total, (p) => {
            pedidosPage = p;
            loadPedidos();
        });
    } catch (err) {
        tbody.innerHTML = errorRow(7, err.message);
    }
}

async function viewPedido(id) {
    const content = document.getElementById("modal-pedido-content");
    content.innerHTML = '<span class="spinner"></span> Cargando...';
    openModal("modal-pedido");

    try {
        const p = await api.pedido(id);

        let lineasHtml = "";
        if (p.lineas && p.lineas.length > 0) {
            lineasHtml = `
                <p class="section-title">Líneas del pedido</p>
                <table class="mini-table">
                    <thead><tr><th>Producto</th><th>Cant.</th><th>P.Unit.</th><th>Total</th></tr></thead>
                    <tbody>
                        ${p.lineas.map((l) => `<tr>
                            <td>${esc(l.producto_nombre)}</td>
                            <td>${l.cantidad}</td>
                            <td>${formatMoney(l.precio_unitario)}</td>
                            <td style="font-weight:600">${formatMoney(l.total_linea)}</td>
                        </tr>`).join("")}
                    </tbody>
                </table>`;
        }

        let pagoHtml = "";
        if (p.pago) {
            pagoHtml = `
                <p class="section-title">Pago</p>
                <div class="detail-grid">
                    <div><span class="detail-label">Método</span><span class="detail-value">${p.pago.metodo_pago}</span></div>
                    <div><span class="detail-label">Estado</span><span class="detail-value">${p.pago.estado_pago}</span></div>
                    <div><span class="detail-label">Importe</span><span class="detail-value">${formatMoney(p.pago.importe)}</span></div>
                    <div><span class="detail-label">Fecha</span><span class="detail-value">${formatDate(p.pago.fecha_pago)}</span></div>
                </div>`;
        }

        let envioHtml = "";
        if (p.envio) {
            envioHtml = `
                <p class="section-title">Envío</p>
                <div class="detail-grid">
                    <div><span class="detail-label">Transportista</span><span class="detail-value">${esc(p.envio.empresa_transporte)}</span></div>
                    <div><span class="detail-label">Estado</span><span class="detail-value">${p.envio.estado_envio}</span></div>
                    <div><span class="detail-label">Seguimiento</span><span class="detail-value">${p.envio.codigo_seguimiento || "—"}</span></div>
                    <div><span class="detail-label">Coste</span><span class="detail-value">${formatMoney(p.envio.coste_envio)}</span></div>
                </div>`;
        }

        content.innerHTML = `
            <h2>Pedido #${p.id_pedido}</h2>
            <p class="meta">${esc(p.cliente_nombre)} ${esc(p.cliente_apellidos)} · ${p.cliente_email}</p>
            <div class="detail-grid">
                <div><span class="detail-label">Fecha</span><span class="detail-value">${formatDate(p.fecha_pedido)}</span></div>
                <div><span class="detail-label">Estado</span><span class="detail-value">${estadoBadge(p.estado)}</span></div>
                <div><span class="detail-label">Bruto</span><span class="detail-value">${formatMoney(p.total_bruto)}</span></div>
                <div><span class="detail-label">IVA</span><span class="detail-value">${formatMoney(p.total_iva)}</span></div>
                <div><span class="detail-label">Total</span><span class="detail-value" style="color:var(--primary);font-weight:700">${formatMoney(p.total_neto)}</span></div>
            </div>
            ${lineasHtml}
            ${pagoHtml}
            ${envioHtml}
        `;
    } catch (err) {
        content.innerHTML = `<p style="color:var(--red)">Error: ${esc(err.message)}</p>`;
    }
}

// ============================================================
//  CREAR PEDIDO
// ============================================================

document.getElementById("btn-crear-pedido").addEventListener("click", async () => {
    const resultBox = document.getElementById("pedido-result");
    const btn = document.getElementById("btn-crear-pedido");

    const body = {
        id_cliente:  parseInt(document.getElementById("np-cliente").value),
        id_producto: parseInt(document.getElementById("np-producto").value),
        cantidad:    parseInt(document.getElementById("np-cantidad").value),
        metodo_pago: document.getElementById("np-metodo").value,
    };

    const dir = document.getElementById("np-direccion").value;
    if (dir) body.id_direccion = parseInt(dir);

    if (!body.id_cliente || !body.id_producto || !body.cantidad) {
        resultBox.className = "result-box error";
        resultBox.textContent = "Rellena los campos obligatorios.";
        return;
    }

    btn.disabled = true;
    btn.textContent = "Creando...";

    try {
        const res = await api.crearPedido(body);
        resultBox.className = "result-box success";
        resultBox.textContent = `✅ ${res.mensaje}\n\n` + JSON.stringify(res.resultado, null, 2);
    } catch (err) {
        resultBox.className = "result-box error";
        resultBox.textContent = `❌ ${err.message}`;
    } finally {
        btn.disabled = false;
        btn.textContent = "Crear Pedido";
    }
});

// ============================================================
//  MODALES
// ============================================================

function openModal(id) {
    document.getElementById(id).classList.add("show");
}

function closeModal(id) {
    document.getElementById(id).classList.remove("show");
}

document.querySelectorAll(".modal-overlay").forEach((overlay) => {
    overlay.addEventListener("click", (e) => {
        if (e.target === overlay) overlay.classList.remove("show");
    });
});

document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
        document.querySelectorAll(".modal-overlay.show").forEach((m) => m.classList.remove("show"));
    }
});

// ============================================================
//  PAGINACIÓN
// ============================================================

function renderPagination(containerId, currentPage, perPage, total, onPageChange) {
    const container = document.getElementById(containerId);
    const totalPages = Math.ceil(total / perPage);

    if (totalPages <= 1) { container.innerHTML = ""; return; }

    let html = `<button ${currentPage <= 1 ? "disabled" : ""} data-p="${currentPage - 1}">← Ant</button>`;

    const range = getPageRange(currentPage, totalPages);
    for (const p of range) {
        if (p === "...") {
            html += '<span class="page-info">…</span>';
        } else {
            html += `<button class="${p === currentPage ? "active" : ""}" data-p="${p}">${p}</button>`;
        }
    }

    html += `<span class="page-info">${total.toLocaleString("es-ES")} reg.</span>`;
    html += `<button ${currentPage >= totalPages ? "disabled" : ""} data-p="${currentPage + 1}">Sig →</button>`;

    container.innerHTML = html;
    container.querySelectorAll("button[data-p]").forEach((btn) => {
        btn.addEventListener("click", () => {
            const p = parseInt(btn.dataset.p);
            if (p >= 1 && p <= totalPages) onPageChange(p);
        });
    });
}

function getPageRange(current, total) {
    if (total <= 7) return Array.from({ length: total }, (_, i) => i + 1);
    const pages = [1];
    if (current > 3) pages.push("...");
    for (let i = Math.max(2, current - 1); i <= Math.min(total - 1, current + 1); i++) pages.push(i);
    if (current < total - 2) pages.push("...");
    pages.push(total);
    return pages;
}

// ============================================================
//  HELPERS
// ============================================================

function formatMoney(val) {
    if (val == null) return "—";
    return parseFloat(val).toLocaleString("es-ES", { style: "currency", currency: "EUR" });
}

function formatMoneyShort(val) {
    const n = parseFloat(val);
    if (n >= 1_000_000) return (n / 1_000_000).toFixed(1) + "M€";
    if (n >= 1_000) return (n / 1_000).toFixed(0) + "k€";
    return n.toFixed(0) + "€";
}

function formatDate(str) {
    if (!str) return "—";
    return new Date(str).toLocaleDateString("es-ES", { day: "2-digit", month: "2-digit", year: "numeric" });
}

function esc(text) {
    if (!text) return "";
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
}

function badge(text, type) {
    return `<span class="badge badge-${type}">${text}</span>`;
}

function estadoBadge(estado) {
    const map = { PENDIENTE: "pending", PAGADO: "paid", ENVIADO: "shipped", CANCELADO: "cancelled", DEVUELTO: "returned" };
    return badge(estado, map[estado] || "pending");
}

function loadingRow(cols) {
    return `<tr class="loading-row"><td colspan="${cols}"><span class="spinner"></span>Cargando...</td></tr>`;
}

function emptyRow(cols, msg) {
    return `<tr class="loading-row"><td colspan="${cols}">${msg}</td></tr>`;
}

function errorRow(cols, msg) {
    return `<tr class="loading-row"><td colspan="${cols}" style="color:var(--red)">Error: ${esc(msg)}</td></tr>`;
}

function debounce(fn, ms) {
    let timer;
    return (...args) => { clearTimeout(timer); timer = setTimeout(() => fn(...args), ms); };
}

// ============================================================
//  INICIO
// ============================================================

checkHealth();
loadDashboard();