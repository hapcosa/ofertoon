-- =============================================================================
-- MIGRATION 72 — Pardo Repuesto: catálogo completo de repuestos y accesorios
-- =============================================================================
-- Investigación de las doce preguntas: INVESTIGACION_AUTO_REPUESTOS.md.
-- Preparada el 2026-11-11, NO aplicada desde este worktree. El barrido global
-- con `find` justo antes de escribirla dio 71: Autoplanet reservó la 71 en
-- ofertoon-autorepuestos. Esta 72 puede integrarse antes o después de la 71:
-- categoría y ruteo son idempotentes, con los mismos valores. Integrar la
-- secuencia completa antes de construir imagen y migrar desde main.
--
-- `pardorepuesto.cl` es Shopify. `all` dio 1.222 productos y exactamente los
-- mismos IDs, en el mismo orden, en dos recorridos completos; coincide con
-- las 1.222 fichas del sitemap. Las diez colecciones por tipo solo cubren 689
-- IDs (56,4%) y se solapan en 28. Las de vehículo también cruzan las de tipo:
-- `suspension` ∩ `toyota-hilux` = 4, `impacto` ∩ `mitsubishi-l200` = 9.
-- Una sola llave `all` evita duplicar series por compatibilidad y cubre el
-- catálogo entero. Cada producto tiene una variante; su `variant.id` es la
-- identidad estable. Tres IDs compartidos entre tipo y vehículo mantuvieron
-- el mismo variant ID, precio y handle.
--
-- 274/1.222 variantes están agotadas; 922/1.222 traen precio tachado mayor al
-- efectivo, que se guarda solo como evidencia. 0/1.222 traen barcode. Una
-- variante tiene precio cero y el parser la descarta: 1.221 filas emitibles.
-- Precio máximo $536.605, sin centinelas observados. Costo: 6 GET y ~2,46 MB
-- JSON por pasada, ~12 segundos a 0,5 rps. El robots de `*` no declara
-- Crawl-delay ni prohíbe este listado. Tras ~60 sondas exploratorias el host
-- devolvió un 429 en una ficha; diez minutos después el listado volvió a 200.
-- El primer ciclo de ingesta debe verificarse, no asumirse.
--
-- `auto-repuestos` nace o se reutiliza con θ 0.250 heredado de
-- `ferre-herramientas`, **NO CALIBRADO**, y `min_history_days=10` (concesión
-- temporal de la migración 53, a revertir junto con las demás categorías).
-- Ruteo al tema `ferreteria` existente: publicó 3,3,3,3,3,20,6,2 posts del
-- 4 al 11-nov frente a cuota 20. Pardo aún no tiene serie; no se puede medir
-- desplazamiento futuro. En el peor caso puede ocupar 20/20 lugares.
--
-- Nace con publish_enabled=FALSE. Fecha de conexión = primera ingesta REAL,
-- no la fecha de esta migración. Evaluar 30 días después con
-- `python -m scripts.aceptacion_tienda --store pardorepuesto`. `publish_enabled`
-- queda AFUERA del ON CONFLICT DO UPDATE: una reaplicación no cierra una tienda
-- que el dueño haya abierto tras la aceptación.
-- =============================================================================

BEGIN;

INSERT INTO categories (slug, name, discount_threshold, min_history_days)
VALUES ('auto-repuestos', 'Repuestos de auto', 0.250, 10)
ON CONFLICT (slug) DO NOTHING;

INSERT INTO stores
    (slug, name, base_url, adapter, rate_limit_rps, is_active, publish_enabled)
VALUES
    ('pardorepuesto', 'Pardo Repuesto', 'https://pardorepuesto.cl',
     'scrapers.stores.shopify_family:PardoRepuestoAdapter', 0.5, TRUE, FALSE)
ON CONFLICT (slug) DO UPDATE SET
    name = EXCLUDED.name,
    base_url = EXCLUDED.base_url,
    adapter = EXCLUDED.adapter,
    rate_limit_rps = EXCLUDED.rate_limit_rps,
    is_active = EXCLUDED.is_active;

INSERT INTO store_categories (store_id, category_id, store_key)
SELECT s.id, c.id, 'all'
  FROM stores s
  JOIN categories c ON c.slug = 'auto-repuestos'
 WHERE s.slug = 'pardorepuesto'
ON CONFLICT (store_id, category_id, store_key) DO NOTHING;

INSERT INTO telegram_tier_categories (tier_id, category_id, topic_id)
SELECT t.id, c.id, top.id
  FROM telegram_tiers t
  JOIN categories c ON c.slug = 'auto-repuestos'
  JOIN telegram_topics top ON top.tier_id = t.id AND top.slug = 'ferreteria'
 WHERE t.slug = 'vip'
ON CONFLICT (tier_id, category_id) DO NOTHING;

COMMIT;
