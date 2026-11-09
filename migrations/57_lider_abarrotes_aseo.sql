-- Líder, conectado el 2026-11-09. Evaluar el 2026-12-09 con
--   python -m scripts.aceptacion_tienda --store lider
--
-- El robots.txt de super.lider.cl ofrece siteindex.xml y no prohíbe /ip/.
-- /v/ entrega 48 productos y ?page=2/999 repite la página 1. Las fichas /ip/
-- sí dan precio, stock y EAN, pero pesan ~0,8 MB cada una. Los cinco grupos
-- elegidos suman 2.086 URLs en el sitemap del 2026-11-09: ~1,6 GB/pasada,
-- ~3,2 GB/día con dos pasadas. No incluir frutas, carnes ni alcohol por las
-- decisiones de PLAN_SUPERMERCADO.md y HANDOFF.md.
--
-- Ingesta desde la aplicación de esta migración; publicación apagada hasta
-- evaluar 30 días de serie. La reejecución no cambia publish_enabled.

BEGIN;

INSERT INTO stores
    (slug, name, base_url, adapter, rate_limit_rps, is_active, publish_enabled)
VALUES
    ('lider', 'Líder', 'https://super.lider.cl',
     'scrapers.stores.lider:LiderAdapter', 1.0, TRUE, FALSE)
ON CONFLICT (slug) DO UPDATE SET
    name = EXCLUDED.name,
    base_url = EXCLUDED.base_url,
    adapter = EXCLUDED.adapter,
    rate_limit_rps = EXCLUDED.rate_limit_rps,
    is_active = EXCLUDED.is_active;

INSERT INTO store_categories (store_id, category_id, store_key)
SELECT s.id, c.id, v.store_key
FROM (VALUES
    ('aceites-y-aderezos'),
    ('arroz-y-legumbres'),
    ('pastas-y-salsas'),
    ('leche'),
    ('detergentes')
) AS v(store_key)
JOIN stores s ON s.slug = 'lider'
JOIN categories c ON c.slug = 'supermercado'
ON CONFLICT (store_id, category_id, store_key) DO NOTHING;

COMMIT;
