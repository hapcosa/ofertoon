-- =============================================================================
-- MIGRATION 66 — Madera Garage, herramientas de taller
-- =============================================================================
-- Investigación: research/2026-11-11/maderagarage.md. Preparada el 2026-11-11,
-- NO aplicada desde este worktree. El máximo global era 65 al reservar la 66.
-- Integrar la secuencia completa y el fix de barcode del agente 3 antes de
-- construir imagen y migrar desde main; no aplicar una rama por separado.
--
-- El MCP público de Jumpseller en el host www. entregó 87 productos en un POST
-- de 195.239 bytes; la página 2 vino vacía. Dos barridos devolvieron los mismos
-- 87 ID en el mismo orden. El parser emite 122 listings, 52 agotados, 8 con
-- GTIN usable y 52 con precio anterior tachado. Nueve productos tienen
-- variantes; ocho difieren de precio del padre, y en tres el stock del padre
-- True oculta variantes agotadas. El parser de familia lee stock de variante.
-- Máximo efectivo $84.900, sin centinelas observados. No hay total declarado:
-- canario estadístico. Una sola llave `all` evita solapamientos de vitrinas.
--
-- Mapea a ferre-herramientas, θ existente. El tachado no alimenta el detector;
-- solo la propia baseline de 60 días mide el descuento real. Publicación nace
-- apagada. Primera ingesta real = fecha de conexión; evaluar 30 días después
-- con scripts.aceptacion_tienda --store maderagarage. ON CONFLICT no modifica
-- publish_enabled.
-- =============================================================================

BEGIN;

INSERT INTO stores
    (slug, name, base_url, adapter, rate_limit_rps, is_active, publish_enabled)
VALUES
    ('maderagarage', 'Madera Garage', 'https://www.maderagarage.cl',
     'scrapers.stores.maderagarage:MaderaGarageAdapter', 0.5, TRUE, FALSE)
ON CONFLICT (slug) DO UPDATE SET
    name = EXCLUDED.name,
    base_url = EXCLUDED.base_url,
    adapter = EXCLUDED.adapter,
    rate_limit_rps = EXCLUDED.rate_limit_rps,
    is_active = EXCLUDED.is_active;

INSERT INTO store_categories (store_id, category_id, store_key)
SELECT s.id, c.id, 'all'
FROM stores s
JOIN categories c ON c.slug = 'ferre-herramientas'
WHERE s.slug = 'maderagarage'
ON CONFLICT (store_id, category_id, store_key) DO NOTHING;

COMMIT;
