-- =============================================================================
-- MIGRATION 75 — Líder: las dos llaves cambiaron de nombre
-- =============================================================================
-- Medición: research/2026-11-17/LIDER_sitemaps.md, 2026-11-17. Preparada en el
-- worktree `ofertoon-lider` y **NO aplicada desde ahí**. El máximo global era 74
-- al reservar la 75 (barrido con `find` sobre los nueve árboles).
--
-- 🔴 Líder estuvo **cinco días en cero** (13 al 17 de noviembre, 4 llaves por
-- pasada, `ValueError: Líder: siteindex sin productSitemap`) y es la única
-- tienda que pasó de >1.000 items a nada. Lo que se movió fueron DOS cosas, y
-- esta migración arregla la que vive en la base:
--
--   1. El host de los sitemaps: `super.lider.cl` → `www.lider.cl`. Eso es
--      código y va en `scrapers/stores/lider.py`, en el mismo commit.
--   2. **Los slugs de categoría del path `/ip/<categoria>/<slug>/<ean>`**, que
--      son los `store_key` de esta tabla. Eso es esto.
--
-- Si se aplicara solo el fix de código, Líder pasaría de
-- `siteindex sin productSitemap` a `Líder: sitemap sin productos para
-- aceites-y-aderezos` y seguiría en cero. Las dos partes van juntas.
--
-- CÓMO SE MIDIERON LOS NOMBRES NUEVOS
-- Muestreando 12 de los 1.031 `productSitemap*.xml` (56.106 URLs `/ip/`, ~1,1%
-- del catálogo): **`aceites-y-aderezos` y `detergentes` no aparecen ni una vez**,
-- y sí aparecen `aceites-y-condimentos` y `limpieza-de-ropa`. Con URLs reales,
-- de las que después se bajaron las fichas:
--
--     /ip/aceites-y-condimentos/anis-molido/00844553201127            $2.390
--     /ip/limpieza-de-ropa/detergente-liquido-biolab-matic-5-litros…  $13.440
--
-- `lavado-y-planchado` NO es el reemplazo de `detergentes`: es
-- electrodomésticos (secadoras). El de detergente es `limpieza-de-ropa`.
--
-- ⚠️ EL TAMAÑO DE LAS LLAVES CAMBIA, Y HACE FALTA SABERLO
-- En la muestra, `aceites-y-condimentos` trae 7 URLs y `limpieza-de-ropa` 19, o
-- sea extrapolado ~640 y ~1.750 sobre los 1.031 sitemaps. Las llaves viejas
-- traían entre 569 y 1.149 items por día entre las dos. El orden de magnitud se
-- mantiene, pero **el canario va a ver un nivel nuevo** y su mediana móvil tarda
-- ~4 pasadas en absorberlo: los primeros `partial` después de aplicar esto son
-- esperados.
--
-- La publicación de Líder NO se toca: la 57 la dejó en `publish_enabled = TRUE`
-- por decisión del dueño y esta migración no la menciona. Su serie quedó en 4
-- días con stock y el piso pide 10, así que el primer candidato posible es ~10
-- días después de que la ingesta se recupere, no el 18-nov que el repo venía
-- repitiendo.
-- =============================================================================

BEGIN;

-- Idempotente por construcción: en una segunda corrida no matchea nada, porque
-- los nombres viejos ya no están.
UPDATE store_categories AS sc
   SET store_key = 'aceites-y-condimentos'
  FROM stores AS s
 WHERE s.id = sc.store_id
   AND s.slug = 'lider'
   AND sc.store_key = 'aceites-y-aderezos';

UPDATE store_categories AS sc
   SET store_key = 'limpieza-de-ropa'
  FROM stores AS s
 WHERE s.id = sc.store_id
   AND s.slug = 'lider'
   AND sc.store_key = 'detergentes';

COMMIT;

-- Después de aplicar, verificar el EFECTO y no el mensaje:
--   SELECT sc.store_key FROM store_categories sc
--     JOIN stores s ON s.id = sc.store_id WHERE s.slug = 'lider';
-- Tiene que devolver `aceites-y-condimentos` y `limpieza-de-ropa`. Y después de
-- la primera pasada, `scrape_runs` de Líder tiene que dejar de decir
-- `siteindex sin productSitemap`.
