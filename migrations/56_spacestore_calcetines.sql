-- =============================================================================
-- MIGRATION 56 — Space Store, primera tajada de calcetines
-- =============================================================================
-- Medición y comandos: research/2026-11-09/spacestore.md. Se escribe sin
-- aplicar. La 56 estaba libre al revisar todas las copias locales del repo.
-- La 54 ya figuraba aplicada en schema_migrations el 2026-11-09 13:43 UTC;
-- verificar de nuevo la secuencia completa antes de cualquier despliegue.
--
-- El catálogo Shopify total es mucho mayor (sitemap: ~59.650 URLs de
-- producto; `all` llega al tope de 25.000). Esta migración conecta SOLO la
-- colección de navegación `calcetines` bajo `ropa-accesorios`, no la tienda
-- completa. El 2026-11-09 devolvió 632 IDs en 3 páginas + una final vacía;
-- 626 títulos nombran calcetines, calcetas, medias o soquetes. Los otros seis
-- son sets cuyo título no lo dice: sus PDPs respondieron 429, pero sus
-- `body_html` de la colección, consultados en dos páginas 200, confirman
-- calcetines en los seis. Se emiten los 632 productos de la llave completa.
-- `tazones` (387 IDs) y `funko-pop` (266) quedaron fuera porque no existe una
-- categoría interna apta; las tres colecciones medidas no comparten IDs.
--
-- Los 632 productos tienen 697 variantes; cuatro tienen precios
-- distintos por talle. Se emite una serie por producto y se elige la talla
-- disponible más barata, igual que en la familia Shopify. El rango de la
-- colección completa fue $14.990-$275.990; no hubo centinelas ni barcodes.
-- El vendor `Space Store` no se interpreta como marca. `compare_at_price`
-- queda solo como evidencia: el descuento real usa la baseline propia.
-- En la colección no hubo productos enteramente agotados, pero un Funko
-- agotado permaneció en su colección y su PDP mostró el botón Agotado
-- deshabilitado; coincide con `variants.available=false` del JSON.
--
-- Costo de esta llave: 4 requests (3 con productos + final vacía),
-- 1.528.449 bytes de JSON descomprimido (~1,53 MB), ~8 s a 0,5 rps,
-- hasta 632 observaciones. No suma nuevas llaves de
-- categorías ajenas ni presupone cobertura completa del catálogo.
-- Presupuesto global: PASS_WINDOW=120 min. Una pasada degradada del 7-nov
-- duró 167,8 min; el 9-nov una pasada completa de 802 llaves duró 99,3 min,
-- pero la 54 de ABC/Tricot se aplicó después. No hay medición real de una
-- pasada con 54+56. Ver research/2026-11-09/pass_window.md antes de ampliar
-- o desplegar esta tajada: el desborde altera el ancla de la cadencia.
--
-- La fecha de conexión será la primera ingesta real en scrape_runs; evaluar
-- 30 días observados después con
--   python -m scripts.aceptacion_tienda --store spacestore
-- Nace con publish_enabled=false. ON CONFLICT no toca esa columna para no
-- volver a cerrar una tienda que el dueño haya abierto tras la aceptación.
-- =============================================================================

BEGIN;

INSERT INTO stores
    (slug, name, base_url, adapter, rate_limit_rps, is_active, publish_enabled)
VALUES
    ('spacestore', 'Space Store', 'https://spacestore.cl',
     'scrapers.stores.spacestore:SpacestoreAdapter', 0.5, TRUE, FALSE)
ON CONFLICT (slug) DO UPDATE SET
    name = EXCLUDED.name,
    base_url = EXCLUDED.base_url,
    adapter = EXCLUDED.adapter,
    rate_limit_rps = EXCLUDED.rate_limit_rps,
    is_active = EXCLUDED.is_active;

INSERT INTO store_categories (store_id, category_id, store_key)
SELECT s.id, c.id, 'calcetines'
FROM stores s
JOIN categories c ON c.slug = 'ropa-accesorios'
WHERE s.slug = 'spacestore'
ON CONFLICT (store_id, category_id, store_key) DO NOTHING;

COMMIT;
