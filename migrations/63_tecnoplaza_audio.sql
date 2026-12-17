-- =============================================================================
-- MIGRATION 63 — TecnoPlaza, audio WooCommerce acotado
-- =============================================================================
-- Las doce preguntas: research/2026-11-10/tecnoplaza.md. Preparada el
-- 2026-11-10, NO aplicada desde el worktree. La 62 ya está reservada en otro
-- worktree para mascotas Jumpseller; integrar la secuencia antes de desplegar.
--
-- La categoría Woo 58 `Audio y Audífonos` declaró y devolvió 154 IDs en dos
-- barridos idénticos (100+54+0, X-WP-Total=154). Cuatro presentadores de
-- diapositivas (IDs 620, 284, 283, 237) estaban mal categorizados por la
-- tienda. TecnoPlazaAdapter excluye `presentador` del nombre, hasta 150 audios
-- en la medición. No se conecta la categoría `Gaming`, que comparte nueve IDs.
--
-- Los 154 tenían precio CLP entero y stock; el máximo fue $715.329, bajo el
-- techo de plausibilidad. `stock_status[]=outofstock` respondió [] para la
-- categoría y para el catálogo global: no se inventa un agotado real. Un test
-- sintético verifica la guarda `is_in_stock` y se declara como tal. La familia
-- usa el ID de producto como store_sku; 151 SKU de texto, 0 GTIN en el parser.
-- Ningún `regular_price` fue mayor al efectivo; el detector usa la propia
-- baseline `p50_60d`, nunca el precio tachado.
--
-- Mapea a `tecno-audio`, categoría y θ existentes. Costo de esta llave: tres
-- requests, 431.911 bytes de JSON descomprimido y hasta 150 observaciones por
-- pasada. Revalidar PASS_WINDOW tras la primera ingesta, ya que los ciclos
-- previos de ~68 min incluyeron llaves parciales de otras tiendas.
--
-- Nace con publish_enabled=false. La fecha de conexión es la primera ingesta
-- real; evaluar 30 días después con
-- `python -m scripts.aceptacion_tienda --store tecnoplaza`.
-- ON CONFLICT no modifica publish_enabled.
-- =============================================================================

BEGIN;

INSERT INTO stores
    (slug, name, base_url, adapter, rate_limit_rps, is_active, publish_enabled)
VALUES
    ('tecnoplaza', 'TecnoPlaza', 'https://tecnoplaza.cl',
     'scrapers.stores.tecnoplaza:TecnoPlazaAdapter', 0.5, TRUE, FALSE)
ON CONFLICT (slug) DO UPDATE SET
    name = EXCLUDED.name,
    base_url = EXCLUDED.base_url,
    adapter = EXCLUDED.adapter,
    rate_limit_rps = EXCLUDED.rate_limit_rps,
    is_active = EXCLUDED.is_active;

INSERT INTO store_categories (store_id, category_id, store_key)
SELECT s.id, c.id, '58'
FROM stores s
JOIN categories c ON c.slug = 'tecno-audio'
WHERE s.slug = 'tecnoplaza'
ON CONFLICT (store_id, category_id, store_key) DO NOTHING;

COMMIT;
