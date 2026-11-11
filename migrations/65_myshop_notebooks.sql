-- =============================================================================
-- MIGRATION 65 — MyShop, notebooks
-- =============================================================================
-- Investigación de las doce preguntas: research/2026-11-11/myshop_notebooks.md.
-- Preparada el 2026-11-11, NO aplicada desde este worktree. El máximo global de
-- migraciones era 64 al reservar este número; integrar la secuencia completa
-- antes de construir imagen y migrar desde main.
--
-- La llave de navegación Portabilidad → Notebooks entregó 60/60 SKU en dos
-- barridos idénticos de cinco páginas. El adaptador en vivo entregó 60/60 con
-- canario exacto. Un notebook estaba agotado y su ficha confirmó stock 0 tanto
-- en Internet como en tienda; otro tenía 6+4 unidades, las 10 del listado.
-- 25 tarjetas mostraron precio tachado, que solo se persiste como evidencia:
-- el detector compara contra la baseline propia de 60 días. El precio principal
-- es para efectivo/transferencia y la condición se guarda para el copy. El
-- precio de otros medios no es un precio con tarjeta propia. Máximo observado
-- $9.592.898, sin centinelas; 0/60 GTIN en el listado. Costo por pasada:
-- cinco requests, 989.193 bytes HTML y hasta 60 price_points.
--
-- Mapea a tecno-notebooks, categoría y θ existentes; no se altera θ.
-- Publicación inicial apagada. Primera ingesta real = fecha de conexión;
-- evaluar 30 días después con scripts.aceptacion_tienda --store myshop.
-- ON CONFLICT deja publish_enabled fuera de la actualización.
-- =============================================================================

BEGIN;

INSERT INTO stores
    (slug, name, base_url, adapter, rate_limit_rps, is_active, publish_enabled)
VALUES
    ('myshop', 'MyShop', 'https://myshop.cl',
     'scrapers.stores.myshop:MyShopAdapter', 0.5, TRUE, FALSE)
ON CONFLICT (slug) DO UPDATE SET
    name = EXCLUDED.name,
    base_url = EXCLUDED.base_url,
    adapter = EXCLUDED.adapter,
    rate_limit_rps = EXCLUDED.rate_limit_rps,
    is_active = EXCLUDED.is_active;

INSERT INTO store_categories (store_id, category_id, store_key)
SELECT s.id, c.id, 'portabilidad-notebooks'
FROM stores s
JOIN categories c ON c.slug = 'tecno-notebooks'
WHERE s.slug = 'myshop'
ON CONFLICT (store_id, category_id, store_key) DO NOTHING;

COMMIT;
