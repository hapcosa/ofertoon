-- =============================================================================
-- MIGRATION 73 — Lippi: retirar la colección vacía cortavientos-kids
-- =============================================================================
-- Investigación: research/2026-11-11/LIPPI_llaves_cero.md, actualizada el
-- 2026-11-17. La migración 45 ya enumeró cero productos en esta colección.
-- En producción, 24 corridas desde el 6 al 17-nov emitieron cero items:
-- 15 devolvieron página 1 vacía (`NotAListingPage`) y 9 fallaron por FetchError
-- durante la degradación general de Lippi. No se pierde ninguna observación de
-- este target. El 17-nov el HttpClient confirmó `products: []` en página 1 y
-- `/collections/cortavientos-kids.json` devolvió el handle: colección real
-- pero vacía. Una pasada sana deja de producir una alarma `failed` por él:
-- 1 menos por pasada (2 menos por día con la frecuencia actual).
--
-- Las otras doce llaves inicialmente señaladas NO se tocan. Cinco emitieron
-- productos entre el 13 y el 16-nov al fallar colecciones anteriores; sirven
-- de respaldo. Las restantes devuelven listados válidos o no se pudieron medir
-- hasta el final debido a HTTP 429. No hay base para desactivarlas juntas.
--
-- Preparada, no aplicada desde este worktree. Integrar en `main`, que ya tiene
-- aplicadas las 72 y 74, antes de migrar. La 71 de Autoplanet sigue fuera de
-- `main` bajo observación; no se incorpora por esta corrección de Lippi.
-- =============================================================================

BEGIN;

UPDATE store_categories AS sc
   SET is_active = FALSE
  FROM stores AS s, categories AS c
 WHERE sc.store_id = s.id
   AND sc.category_id = c.id
   AND s.slug = 'lippi'
   AND c.slug = 'deporte-vestuario'
   AND sc.store_key = 'cortavientos-kids'
   AND sc.is_active;

COMMIT;
