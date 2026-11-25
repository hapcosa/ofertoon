-- =============================================================================
-- MIGRATION 79 — Líder: snapshot atómico del índice y URLs por llave
-- =============================================================================
-- Decisión del dueño: 2026-11-24, vía 2 de research/2026-11-19/LIDER_estabilidad.md.
-- Número 79: máximo global 78, barrido con find sobre todos los worktrees justo
-- antes de escribir esta migración. No aplicar desde este worktree.
--
-- Un 304 del siteindex solo permite omitir los 1.031 sitemaps si el validador
-- corresponde exactamente al snapshot completo de URLs. Una sola fila y un
-- solo UPSERT evitan mezclar versiones al interrumpirse el recorrido. NULL en
-- last_modified obliga a recorrer de nuevo; la tienda puede omitir ese header.
-- La caché no cambia ni el modo ni el cursor de lider_probe_state.
-- =============================================================================

CREATE TABLE IF NOT EXISTS lider_discovery_cache (
    store_id INTEGER PRIMARY KEY REFERENCES stores(id) ON DELETE CASCADE,
    index_last_modified TEXT,
    urls_by_key JSONB NOT NULL
);

-- Verificar efecto en base de prueba, sin desplegar:
-- SELECT s.slug, c.index_last_modified, jsonb_object_keys(c.urls_by_key)
--   FROM lider_discovery_cache c JOIN stores s ON s.id = c.store_id;
