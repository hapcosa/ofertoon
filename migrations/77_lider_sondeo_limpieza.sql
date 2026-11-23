-- =============================================================================
-- MIGRATION 77 — Líder: pausa de limpieza-de-ropa con sondeo durable
-- =============================================================================
-- Decisión del dueño: 2026-11-23. Estado y costo:
-- research/2026-11-23/LIDER_sondeo_estado.md y
-- research/2026-11-19/LIDER_estabilidad.md §Quinta vía.
-- Número 77 reservado con `find` sobre todos los worktrees el 2026-11-23;
-- máximo global observado: 76. No aplicar desde este worktree.
--
-- El modo vive en store_categories.is_active: FALSE quita la llave de los
-- targets del runner y de scrape_runs/canario. El adaptador la sondea desde la
-- pasada normal de aceites. Una ficha Product con precio habilita de nuevo la
-- llave para la SIGUIENTE pasada. La tabla solo guarda el snapshot de URLs y
-- su cursor; no duplica el modo.
--
-- Deploy coordinado: build de scraper → comprobar código en la imagen → aplicar
-- esta migración desde main completo → verificar fila y flag → recrear scraper.
-- =============================================================================

BEGIN;

CREATE TABLE IF NOT EXISTS lider_probe_state (
    store_id INTEGER NOT NULL REFERENCES stores(id) ON DELETE CASCADE,
    store_key TEXT NOT NULL,
    probe_urls TEXT[] NOT NULL DEFAULT '{}',
    next_offset INTEGER NOT NULL DEFAULT 0 CHECK (next_offset >= 0),
    PRIMARY KEY (store_id, store_key)
);

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM store_categories sc JOIN stores s ON s.id = sc.store_id
         WHERE s.slug = 'lider' AND sc.store_key = 'aceites-y-condimentos'
           AND sc.is_active
    ) OR NOT EXISTS (
        SELECT 1 FROM store_categories sc JOIN stores s ON s.id = sc.store_id
         WHERE s.slug = 'lider' AND sc.store_key = 'limpieza-de-ropa'
    ) THEN
        RAISE EXCEPTION 'Líder: faltan las llaves de aceites o limpieza para sondear';
    END IF;
END $$;

WITH newly_enabled AS (
    INSERT INTO lider_probe_state (store_id, store_key)
    SELECT s.id, sc.store_key
      FROM stores s JOIN store_categories sc ON sc.store_id = s.id
     WHERE s.slug = 'lider' AND sc.store_key = 'limpieza-de-ropa'
    ON CONFLICT (store_id, store_key) DO NOTHING
    RETURNING store_id, store_key
)
UPDATE store_categories sc SET is_active = FALSE
  FROM newly_enabled n
 WHERE sc.store_id = n.store_id AND sc.store_key = n.store_key;

-- Un replay no vuelve a pausar una llave que el sondeo ya recuperó.

COMMIT;

-- Verificar efecto:
-- SELECT sc.store_key, sc.is_active, p.next_offset, cardinality(p.probe_urls)
--   FROM store_categories sc JOIN stores s ON s.id=sc.store_id
--   LEFT JOIN lider_probe_state p ON p.store_id=s.id AND p.store_key=sc.store_key
--  WHERE s.slug='lider' ORDER BY sc.store_key;
-- limpieza-de-ropa debe estar FALSE con cursor 0; aceites debe seguir TRUE.
