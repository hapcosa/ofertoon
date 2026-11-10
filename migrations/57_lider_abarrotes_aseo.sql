-- Líder, conexión prevista el 2026-11-09. Medir aceptación el 2026-12-09 con
--   python -m scripts.aceptacion_tienda --store lider
--
-- El robots.txt de super.lider.cl ofrece siteindex.xml y no prohíbe /ip/.
-- /v/ entrega 48 productos y ?page=2/999 repite la página 1. Las fichas /ip/
-- sí dan precio, stock y EAN, pero pesan ~0,8 MB cada una. Se estudiaron cinco
-- grupos (2.086 URLs), pero la pasada de producción del 9-nov tardó 90 min:
-- agregarlos todos superaría PASS_WINDOW=2 h. Se activan 999 URLs de dos grupos,
-- ~0,8 GB/pasada y ~1,6 GB/día. Ampliar solo tras medir la primera pasada.
-- No incluir frutas, carnes ni alcohol por PLAN_SUPERMERCADO.md y HANDOFF.md.
--
-- Decisión del dueño del 2026-11-09: Líder puede empezar a publicar en cuanto
-- alcance el piso vigente de supermercado, 10 días distintos y 10 puntos con
-- stock. Nace con publish_enabled=true; el detector rechaza `history` antes de
-- ese piso. Los 30 días son para medir aceptación, no un bloqueo del canal.
-- La reejecución no modifica publish_enabled.

BEGIN;

INSERT INTO stores
    (slug, name, base_url, adapter, rate_limit_rps, is_active, publish_enabled)
VALUES
    ('lider', 'Líder', 'https://super.lider.cl',
     'scrapers.stores.lider:LiderAdapter', 1.0, TRUE, TRUE)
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
    ('detergentes')
) AS v(store_key)
JOIN stores s ON s.slug = 'lider'
JOIN categories c ON c.slug = 'supermercado'
ON CONFLICT (store_id, category_id, store_key) DO NOTHING;

COMMIT;
