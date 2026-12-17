-- =============================================================================
-- MIGRATION 70 — BIP, hoja de notebooks
-- =============================================================================
-- Investigación de las doce preguntas: research/2026-11-11/bip_notebooks.md.
-- Preparada el 2026-11-11, NO aplicada desde este worktree. Integrar las
-- migraciones 67-69 antes de construir la imagen y aplicar esta.
--
-- `categoria/932` es el nodo de navegación «Notebooks»: 66 IDs únicos en
-- cuatro páginas (20+20+20+6), mismo orden en dos barridos. `166` contiene
-- 64 de esos 66 y `718` uno; elegir solo 932 evita duplicar observaciones.
-- La tienda no declara total: canario estadístico. Una ficha agotada (36508)
-- quedó fuera del listado, que hoy muestra 66 disponibles. El precio del grid
-- es de efectivo/transferencia: comprobado en cuatro fichas, una por página,
-- frente al precio mayor de otros medios. `price_condition` lo explicita y
-- el adaptador verifica una ficha en cada pasada antes de emitir filas.
-- No hay GTIN ni precio_normal en 66 tarjetas. Rango $265.990–$2.849.990,
-- sin centinela observado. Costo: 4 GET de grid + 1 ficha, ~1,33 MB HTML,
-- 0,5 rps. θ de tecno-notebooks no cambia; el descuento usa baseline propia.
--
-- Publicación inicial apagada. Fecha de conexión = primera ingesta real;
-- evaluar 30 días después con scripts.aceptacion_tienda --store bip.
-- ON CONFLICT no actualiza publish_enabled.
-- =============================================================================

BEGIN;

INSERT INTO stores
    (slug, name, base_url, adapter, rate_limit_rps, is_active, publish_enabled)
VALUES
    ('bip', 'BIP Computer Store', 'https://bip.cl',
     'scrapers.stores.bip:BipAdapter', 0.5, TRUE, FALSE)
ON CONFLICT (slug) DO UPDATE SET
    name = EXCLUDED.name,
    base_url = EXCLUDED.base_url,
    adapter = EXCLUDED.adapter,
    rate_limit_rps = EXCLUDED.rate_limit_rps,
    is_active = EXCLUDED.is_active;

INSERT INTO store_categories (store_id, category_id, store_key)
SELECT s.id, c.id, '932'
FROM stores s
JOIN categories c ON c.slug = 'tecno-notebooks'
WHERE s.slug = 'bip'
ON CONFLICT (store_id, category_id, store_key) DO NOTHING;

COMMIT;
