-- =============================================================================
-- MIGRATION 60 — Casa Royal, almacenamiento VTEX
-- =============================================================================
-- Investigación: research/2026-11-10/casaroyal.md. Fecha de preparación
-- 2026-11-10. Reservada la 59 para las tiendas de mascotas de otro worktree.
-- La 58 de categoría/tema mascotas sigue en otro worktree; antes de aplicar,
-- comprobar que las migraciones 58 y 59 ya estén integradas y que este archivo
-- sea el siguiente número libre. Esta migración NO se aplica desde el worktree.
--
-- Casa Royal expone API pública VTEX. `3/27` es Almacenamiento: 176 IDs en
-- cuatro páginas de hasta 50, dos barridos del 9-nov dieron el mismo conjunto.
-- 101 con stock, 75 agotados. 176 productReference, 0 EAN, 170 con ListPrice
-- mayor al Price; ese precio anterior NO alimenta el detector. `3/28` Redes
-- solapa dos IDs, por eso no se conecta. `7/53` Mascotas es otro rubro y no se
-- conecta aquí. El costo medido de 3/27 es 4 requests y 2,74 MB de JSON
-- descomprimido por pasada, ~8 s a 0,5 rps. Los ciclos observados con Líder
-- duraron ~68 min, pero incluyeron llaves parciales de otras tiendas: el
-- margen frente a PASS_WINDOW=120 min debe comprobarse tras la conexión.
--
-- La categoría interna tecno-componentes ya contiene almacenamiento de
-- Falabella y tiene θ propio; no se crea ni calibra una categoría nueva.
-- Nace con publish_enabled=false. La fecha de conexión es la primera ingesta
-- real, NO la fecha de esta migración. Evaluar 30 días después de esa primera
-- ingesta con `python -m scripts.aceptacion_tienda --store casaroyal`.
-- El ON CONFLICT no cambia publish_enabled: una migración repetida no debe
-- cerrar una tienda que el dueño haya abierto tras la aceptación.
-- =============================================================================

BEGIN;

INSERT INTO stores
    (slug, name, base_url, adapter, rate_limit_rps, is_active, publish_enabled)
VALUES
    ('casaroyal', 'Casa Royal', 'https://www.casaroyal.cl',
     'scrapers.stores.casaroyal:CasaRoyalAdapter', 0.5, TRUE, FALSE)
ON CONFLICT (slug) DO UPDATE SET
    name = EXCLUDED.name,
    base_url = EXCLUDED.base_url,
    adapter = EXCLUDED.adapter,
    rate_limit_rps = EXCLUDED.rate_limit_rps,
    is_active = EXCLUDED.is_active;

INSERT INTO store_categories (store_id, category_id, store_key)
SELECT s.id, c.id, '3/27'
FROM stores s
JOIN categories c ON c.slug = 'tecno-componentes'
WHERE s.slug = 'casaroyal'
ON CONFLICT (store_id, category_id, store_key) DO NOTHING;

COMMIT;
