-- =============================================================================
-- MIGRATION 61 — Volkanica, vestuario outdoor por variante
-- =============================================================================
-- Investigación de doce preguntas: research/2026-11-10/volkanica_y_underarmour.md.
-- Preparada el 2026-11-10, NO aplicada desde el worktree. La 60 es Casa Royal,
-- también pendiente de despliegue; el siguiente número libre se revalidó en
-- todos los worktrees antes de escribir esta migración.
--
-- La colección de navegación `vestuario` dio 286 productos y 2.349 variantes
-- únicas en dos barridos idénticos, páginas 250+36+0. De las variantes, 1.504
-- tenían stock y 845 estaban agotadas. Una ficha agotada devolvió 200 y mostró
-- «agotado». Cero barcodes; 2.345 SKU de texto, pero la identidad de serie es
-- el ID estable de variante de Shopify. El máximo precio fue $649.000 CLP.
-- 1.481 compare_at_price > price quedan solo como evidencia: el detector usa
-- exclusivamente nuestra mediana p50_60d.
--
-- En 174/286 productos el precio varía entre tallas. Emitir por producto
-- mezclaría distintas tallas en una misma serie al variar el stock. El adapter
-- usa el default de shopify_family, una serie por variante; 2.349 RawProduct
-- potenciales por pasada. La única llave evita solapamientos. Va a la categoría
-- existente `deporte-vestuario` (θ ya definido), como Lippi outdoor; alimenta
-- el tema Deporte, no Vestuario. No se toca θ.
--
-- Costo: 3 requests con página final vacía y ~3,16 MB JSON descomprimido por
-- pasada a 0,5 rps, más las escrituras de variantes. Los ciclos medidos antes
-- duraron ~68 min pero otras tiendas tuvieron llaves parciales: comprobar el
-- presupuesto de 120 min en la primera pasada real.
--
-- Nace con publish_enabled=false. La conexión se fecha en la primera ingesta
-- efectiva, no en esta migración. Evaluar 30 días después con
-- `python -m scripts.aceptacion_tienda --store volkanica`. ON CONFLICT omite
-- publish_enabled para no cerrar una tienda abierta tras la aceptación.
-- =============================================================================

BEGIN;

INSERT INTO stores
    (slug, name, base_url, adapter, rate_limit_rps, is_active, publish_enabled)
VALUES
    ('volkanica', 'Volkanica', 'https://www.volkanica.cl',
     'scrapers.stores.volkanica:VolkanicaAdapter', 0.5, TRUE, FALSE)
ON CONFLICT (slug) DO UPDATE SET
    name = EXCLUDED.name,
    base_url = EXCLUDED.base_url,
    adapter = EXCLUDED.adapter,
    rate_limit_rps = EXCLUDED.rate_limit_rps,
    is_active = EXCLUDED.is_active;

INSERT INTO store_categories (store_id, category_id, store_key)
SELECT s.id, c.id, 'vestuario'
FROM stores s
JOIN categories c ON c.slug = 'deporte-vestuario'
WHERE s.slug = 'volkanica'
ON CONFLICT (store_id, category_id, store_key) DO NOTHING;

COMMIT;
