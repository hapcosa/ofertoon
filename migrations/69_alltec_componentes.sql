-- =============================================================================
-- MIGRATION 69 — Alltec: SSD y tarjetas de video AMD/NVIDIA
-- =============================================================================
-- Investigación de las doce preguntas: research/2026-11-11/alltec_componentes.md.
-- Preparada el 2026-11-11, NO aplicada desde este worktree. El número 68 fue
-- ocupado por 68_mascotas_message_thread_id.sql en ofertoon-coord mientras se
-- investigaba esta tienda; integrar esa migración antes de la 69.
--
-- Las tres hojas de navegación, 34-ssd, 63-amd y 64-nvidia, dieron 27, 19 y
-- 22 productos respectivamente. Dos barridos completos dieron los mismos 68
-- IDs, en el mismo orden y sin solapamiento. 23 estaban disponibles y 45
-- agotados; la semántica del stock se contrastó con fichas de compra. La
-- fracción de GTIN declarado fue 0/68; 30 tarjetas traían old-price, que es
-- solo evidencia y nunca la baseline del detector. Precios: $27.900–$1.799.900,
-- sin centinelas vistos.
--
-- El contador HTML permite un canario exacto. Cada hoja cabe en una página;
-- ?p=2 redirige a la página 1, de modo que el adaptador falla explícitamente
-- si una hoja crece y deja de caber. Costo: tres GET y ~366 KB HTML por pasada,
-- 0,5 rps. Mapea a tecno-componentes, categoría y θ existentes; θ no cambia.
--
-- Publicación inicial apagada. Fecha de conexión = primera ingesta real;
-- evaluar 30 días después con scripts.aceptacion_tienda --store alltec.
-- ON CONFLICT no actualiza publish_enabled.
-- =============================================================================

BEGIN;

INSERT INTO stores
    (slug, name, base_url, adapter, rate_limit_rps, is_active, publish_enabled)
VALUES
    ('alltec', 'Alltec', 'https://www.alltec.cl',
     'scrapers.stores.alltec:AlltecAdapter', 0.5, TRUE, FALSE)
ON CONFLICT (slug) DO UPDATE SET
    name = EXCLUDED.name,
    base_url = EXCLUDED.base_url,
    adapter = EXCLUDED.adapter,
    rate_limit_rps = EXCLUDED.rate_limit_rps,
    is_active = EXCLUDED.is_active;

INSERT INTO store_categories (store_id, category_id, store_key)
SELECT s.id, c.id, v.store_key
FROM stores s
JOIN categories c ON c.slug = 'tecno-componentes'
CROSS JOIN (VALUES ('34-ssd'), ('63-amd'), ('64-nvidia')) AS v(store_key)
WHERE s.slug = 'alltec'
ON CONFLICT (store_id, category_id, store_key) DO NOTHING;

COMMIT;
