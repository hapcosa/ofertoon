-- =============================================================================
-- MIGRATION 64 — ASICS Chile, ropa deportiva por talla
-- =============================================================================
-- Investigación: research/2026-11-10/asics.md (2026-11-10). La categoría VTEX
-- 35 `Ropas` declara 165 productos y entregó 165 en dos barridos idénticos de
-- cuatro páginas. Sus 1003 tallas tienen EAN; 995 tenían precio positivo y
-- 356 estaban disponibles. En 11 productos el precio cambia entre tallas, por
-- eso el adaptador emite un listing por itemId/talla, con URL `?skuId=` y stock
-- del item. El precio anterior de VTEX no alimenta el detector: se compara
-- únicamente con nuestra propia baseline de precios observados.
--
-- Una sola llave de navegación evita duplicados entre padre y subcategorías.
-- `deporte-vestuario` existe y ya tiene θ; aquí no se cambia ni se calibra.
-- 4 requests y 8,54 MB JSON descomprimidos por pasada, más hasta 995 puntos.
-- Publicación inicial apagada; primera ingesta real = fecha de conexión.
-- Evaluar 30 días después con `scripts.aceptacion_tienda --store asics`.
-- Nunca aplicar desde este worktree. Antes del despliegue, integrar la 62 y
-- construir la imagen con AsicsAdapter; verificar hashes de migraciones
-- aplicadas y efecto en base tras migrar desde la secuencia completa.
-- =============================================================================

BEGIN;

INSERT INTO stores
    (slug, name, base_url, adapter, rate_limit_rps, is_active, publish_enabled)
VALUES
    ('asics', 'ASICS Chile', 'https://www.asics.cl',
     'scrapers.stores.asics:AsicsAdapter', 0.5, TRUE, FALSE)
ON CONFLICT (slug) DO UPDATE SET
    name = EXCLUDED.name,
    base_url = EXCLUDED.base_url,
    adapter = EXCLUDED.adapter,
    rate_limit_rps = EXCLUDED.rate_limit_rps,
    is_active = EXCLUDED.is_active;

INSERT INTO store_categories (store_id, category_id, store_key)
SELECT s.id, c.id, '35'
FROM stores s
JOIN categories c ON c.slug = 'deporte-vestuario'
WHERE s.slug = 'asics'
ON CONFLICT (store_id, category_id, store_key) DO NOTHING;

COMMIT;
