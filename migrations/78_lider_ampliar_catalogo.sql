-- =============================================================================
-- MIGRATION 78 — Líder: ampliar catálogo a pastas/salsas y cereales
-- =============================================================================
-- Investigación previa: research/2026-11-23/LIDER_ampliacion.md. Número 78
-- elegido con `find` sobre todos los worktrees justo antes de escribir este
-- archivo el 2026-11-23; máximo global observado: 77.
--
-- El adaptador ya descubre cualquier llave `/ip/<store_key>/…/<sku>` recibida
-- desde store_categories; este cambio es solo datos. Censo completo del
-- siteindex vivo del 23-nov: 1.031 sitemaps, 5.151.106 URLs. Pastas/salsas
-- tiene 220 SKU y cereales 226. Cero SKU compartidos entre las dos, contra
-- aceites-y-condimentos (1.013), contra limpieza-de-ropa (1.594) y contra los
-- 1.524 listings históricos de Líder. Arroz-y-legumbres se excluye porque un
-- SKU suyo sí aparece en el histórico bajo el antiguo slug de aceites.
--
-- Con limpieza en sondeo la pasada estimada es ~134 min; estas 446 fichas
-- agregan al menos 7 min 26 s a 1 rps. ~141,4 min sigue por encima de la
-- ventana de 120 min: el coordinador conoce este costo antes del despliegue.
-- No se modifica publish_enabled ni la lógica de baseline propia de 60 días.
--
-- Fecha de conexión de estas llaves: pendiente; será la primera ingesta real
-- posterior al despliegue coordinado, no la fecha de preparación de este SQL.
-- Evaluar aceptación tras 30 días observados desde esa primera ingesta.
-- No aplicar desde este worktree ni recrear el scraper acá.
-- =============================================================================

BEGIN;

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM stores WHERE slug = 'lider' AND is_active)
       OR NOT EXISTS (SELECT 1 FROM categories WHERE slug = 'supermercado')
       OR NOT EXISTS (
           SELECT 1 FROM store_categories sc JOIN stores s ON s.id = sc.store_id
            WHERE s.slug = 'lider' AND sc.store_key = 'aceites-y-condimentos'
       )
    THEN
        RAISE EXCEPTION 'Líder: faltan tienda, supermercado o llave base para ampliar catálogo';
    END IF;
END $$;

INSERT INTO store_categories (store_id, category_id, store_key)
SELECT s.id, c.id, v.store_key
  FROM (VALUES ('pastas-y-salsas'), ('cereales')) AS v(store_key)
  JOIN stores s ON s.slug = 'lider'
  JOIN categories c ON c.slug = 'supermercado'
ON CONFLICT (store_id, category_id, store_key) DO NOTHING;

COMMIT;

-- Verificar efecto tras aplicar en el despliegue coordinado:
-- SELECT sc.store_key, c.slug, sc.is_active
--   FROM store_categories sc JOIN stores s ON s.id = sc.store_id
--   JOIN categories c ON c.id = sc.category_id
--  WHERE s.slug = 'lider' ORDER BY sc.store_key;
-- Deben aparecer cuatro llaves, pastas y cereales activas, limpieza en el
-- modo que haya decidido el sondeo. La primera corrida real de cada llave
-- fija la fecha de conexión.
