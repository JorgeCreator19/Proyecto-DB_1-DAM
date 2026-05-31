/**
 * api.js - Capa de comunicación con el backend Flask
 *
 * Todas las llamadas al backend pasan por aquí.
 * Si se cambia el puerto o la URL del backend, solo se cambia API_BASE.
 */

const API_BASE = "http://localhost:5000/api";

const api = {

    /**
     * Fetch con manejo de errores.
     */
    async _fetch(endpoint, options = {}) {
        try {
            const res = await fetch(`${API_BASE}${endpoint}`, {
                headers: { "Content-Type": "application/json" },
                ...options,
            });
            const data = await res.json();
            if (!res.ok) {
                throw new Error(data.error || `HTTP ${res.status}`);
            }
            return data;
        } catch (err) {
            if (err.message === "Failed to fetch") {
                throw new Error("No se pudo conectar con el backend. ¿Se está corriendo Flask?");
            }
            throw err;
        }
    },

    // --- Health ---
    health()          { return this._fetch("/health"); },

    // --- Stats ---
    stats()           { return this._fetch("/stats"); },

    // --- Productos ---
    productos(page = 1, search = "") {
        const params = new URLSearchParams({ page, per_page: 15 });
        if (search) params.set("search", search);
        return this._fetch(`/productos?${params}`);
    },
    producto(id)      { return this._fetch(`/productos/${id}`); },

    // --- Clientes ---
    clientes(page = 1, search = "") {
        const params = new URLSearchParams({ page, per_page: 15 });
        if (search) params.set("search", search);
        return this._fetch(`/clientes?${params}`);
    },
    cliente(id)       { return this._fetch(`/clientes/${id}`); },

    // --- Pedidos ---
    pedidos(page = 1, estado = "") {
        const params = new URLSearchParams({ page, per_page: 15 });
        if (estado) params.set("estado", estado);
        return this._fetch(`/pedidos?${params}`);
    },
    pedido(id)        { return this._fetch(`/pedidos/${id}`); },

    crearPedido(body) {
        return this._fetch("/pedidos", {
            method: "POST",
            body: JSON.stringify(body),
        });
    },

    // --- Categorías ---
    categorias()      { return this._fetch("/categorias"); },

    // --- Valoraciones ---
    valoraciones(pid) { return this._fetch(`/valoraciones/${pid}`); },
};