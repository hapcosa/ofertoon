-- =============================================================================
-- MIGRATION 67 — Todoclick, hoja de notebooks
-- =============================================================================
-- Investigación de las doce preguntas: research/2026-11-11/todoclick_notebooks.md.
-- Preparada el 2026-11-11, NO aplicada desde este worktree. El máximo global
-- de todos los worktrees era 66 al reservar este número. Integrar la secuencia
-- completa antes de construir la imagen y migrar desde main.
--
-- La llave de navegación `notebooks-483` declaró 741 artículos en 19 páginas.
-- Dos barridos dieron los mismos 741 ID únicos y en el mismo orden. Hay 660
-- agotados y 81 con stock, contrastados con fichas de compra. Tres tarjetas
-- carecen de precio y tres muestran el valor anómalo $21.539.990, repetido en
-- notebooks agotados distintos; el adaptador excluye ese valor exacto. Emite
-- hasta 735 listings de la muestra, 81 comprables. Seis tarjetas tienen
-- precio tachado, guardado solo como evidencia; la señal compara contra la
-- baseline propia de 60 días. No hay GTIN en el listado (0/741).
--
-- Total en el HTML = canario exacto; se cuentan IDs antes de filtrar precio.
-- Costo medido: 19 GET, 13.082.114 bytes HTML descomprimidos, 0,5 rps. El
-- padre `notebook-477` solapa y mezcla accesorios; `notebooks-gamer-667` es
-- disjunto pero tiene solo un producto con stock y queda para otra decisión.
--
-- Mapea a tecno-notebooks, categoría y θ existentes; θ no se modifica.
-- Publicación inicial apagada. Fecha de conexión = primera ingesta real;
-- evaluar 30 días después con scripts.aceptacion_tienda --store todoclick.
-- ON CONFLICT no actualiza publish_enabled.
-- =============================================================================

BEGIN;

INSERT INTO stores
    (slug, name, base_url, adapter, rate_limit_rps, is_active, publish_enabled)
VALUES
    ('todoclick', 'Todoclick', 'https://todoclick.cl',
     'scrapers.stores.todoclick:TodoclickAdapter', 0.5, TRUE, FALSE)
ON CONFLICT (slug) DO UPDATE SET
    name = EXCLUDED.name,
    base_url = EXCLUDED.base_url,
    adapter = EXCLUDED.adapter,
    rate_limit_rps = EXCLUDED.rate_limit_rps,
    is_active = EXCLUDED.is_active;

INSERT INTO store_categories (store_id, category_id, store_key)
SELECT s.id, c.id, 'notebooks-483'
FROM stores s
JOIN categories c ON c.slug = 'tecno-notebooks'
WHERE s.slug = 'todoclick'
ON CONFLICT (store_id, category_id, store_key) DO NOTHING;

COMMIT;
