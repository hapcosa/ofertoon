-- =============================================================================
-- MIGRATION 88 — desmapear UNA llave muerta de marmot
-- =============================================================================
-- Cierra la tarea de `PROMPT_AGENTE_2_LLAVES.md` (17-nov): distinguir, en el
-- sitio de la tienda, una **categoría estacional vacía** (HTTP 200 + grid vacío
-- → se conserva, la tienda la repone) de una **ruta muerta** (404 / redirección
-- → se desmapea).
--
-- El informe `research/2026-11-17/LLAVES_NIEVE_HTTP.md` midió las ocho el 17-nov
-- y concluyó, correctamente para ese día, que **ninguna era ruta muerta**. Esta
-- migración existe porque **un veredicto tiene fecha**: re-medido el 2026-12-08,
-- una de las ocho cambió de clase.
--
-- 1. LA EVIDENCIA, MEDIDA EL 2026-12-08 ENTRE LAS 17:00 Y LAS 17:20 UTC
-- Con el `HttpClient` del proyecto (nunca `curl`: manda solo el User-Agent y en
-- este repo está escrito que lo que delata es la ausencia de `Accept-Language`),
-- `max_retries=0`, y el `rate_limit_rps` y los headers de cada adaptador:
--
--   tienda        llave                                          HTTP  grid  decisión
--   marmot    ni-os/vestuario-ni-os/ropa-de-ski                  404      –  🔴 DESMAPEAR
--   marmot    equipamiento/mochilas/escalada-y-nieve             200      0  conservar: vacía
--   marmot    mujer/chaquetas/nieve                              200      0  conservar: vacía
--   marmot    ni-os/vestuario/nieve                              200      0  conservar: vacía
--   thenorthface  ni-os/chaquetas/ski-snowboard                  200      0  conservar: vacía
--   thenorthface  equipamiento/mochilas-tecnicas/ski-snowboard   200      2  conservar: con productos
--   thenorthface  hombre/chaquetas/ski-snowboard                 200      2  conservar: con productos
--   mammut    equipamiento-mammut/ski                            200      1  conservar: con productos
--
-- El 404 se verificó **dos veces** y con **caso de control en la misma tienda y
-- la misma pasada**: `mujer/chaquetas/nieve` contestó 200 con 321.189 bytes
-- inmediatamente después. O sea el 404 es de esa ruta, no del host ni del
-- cliente.
--
-- ⚠️ **Lo que NO sirvió como evidencia, y conviene que quede escrito**: el
-- `robots.txt` de marmot declara un solo sitemap (`marmot_sitemap_2023.xml`) y
-- ese archivo tiene **2 URLs**. No contiene ni la ruta muerta ni la ruta de
-- control que está viva, así que "no está en el sitemap" no distingue nada en
-- esta tienda. La prueba es el 404 con control, no el sitemap.
--
-- 2. POR QUÉ SOLO UNA, Y POR QUÉ LAS OTRAS SIETE SE CONSERVAN
-- No hay historia de invierno chileno y no va a haberla hasta junio de 2027: las
-- ocho tiendas outdoor se conectaron el 2026-11-06. Un 200 con grid vacío es
-- **compatible** con reposición estacional y no la demuestra; desmapear congela
-- una pérdida que todavía es reversible. Por eso se conservan las cuatro vacías
-- y las tres con productos, y se retira **solo** la que el sitio ya no sirve.
--
-- 3. ⚠️ UN HALLAZGO NUEVO QUE 21 DÍAS DE SERIE HACEN VISIBLE
-- El informe del 17-nov dejó anotado que no establecía "cuánto aportarán tras la
-- deduplicación entre categorías". Medido hoy sobre `scrape_runs`, de las **tres
-- llaves que mostraban productos en vivo**:
--
--   thenorthface/equipamiento/mochilas-tecnicas/ski-snowboard   15 items, último hoy
--   thenorthface/hombre/chaquetas/ski-snowboard                  0 items, NUNCA
--   mammut/equipamiento-mammut/ski                               0 items, NUNCA
--
-- O sea **el grid en vivo no predice el aporte**: esta familia deduplica por
-- pasada (`dedupe_across_categories`), así que un producto que ya entró por otra
-- llave no se vuelve a emitir y la llave queda en cero sin estar muerta. Dos de
-- las tres están en ese caso. **No se desmapean**: su cero es de dedupe, no de
-- catálogo, y desmapearlas no recupera nada ni ahorra una request (la request se
-- hace igual). Queda anotado para que el próximo que mire "llaves en cero" no lo
-- lea como llave inútil. Atribuirlo con certeza no se puede: **ninguna tabla
-- guarda qué llave encontró cada listing**.
--
-- 4. REVERSIÓN, EN UNA LÍNEA
--     INSERT INTO store_categories (store_id, category_id, store_key)
--     SELECT s.id, c.id, 'ni-os/vestuario-ni-os/ropa-de-ski' FROM stores s, categories c
--      WHERE s.slug='marmot' AND c.slug='deporte-vestuario';
-- `deporte-vestuario` es la categoría a la que está mapeada hoy, verificado en
-- la base el 2026-12-08 antes de escribir esta línea.
--
-- 5. GUARDA DE APLICACIÓN
-- El DELETE exige que la llave **no haya emitido un solo item**: si entre esta
-- medición y la aplicación la tienda la repone y la llave trae productos, la
-- migración no la borra. Hoy lleva **63 corridas con 0 items**.
--
-- ⚠️ No aplicada, y no desde un worktree: `docker compose run db-migrate` ahí
-- escribe en la base real y saltea en silencio las migraciones del otro árbol.
-- =============================================================================

BEGIN;

DELETE FROM store_categories sc
 USING stores s
 WHERE sc.store_id = s.id
   AND s.slug = 'marmot'
   AND sc.store_key = 'ni-os/vestuario-ni-os/ropa-de-ski'
   -- Guarda: solo si la llave nunca trajo nada. Ver §5.
   AND NOT EXISTS (
         SELECT 1 FROM scrape_runs sr
          WHERE sr.store_id = sc.store_id
            AND sr.store_key = sc.store_key
            AND sr.items_ok > 0
       );

COMMIT;

-- Medido el 2026-12-08 y **re-verificado el 2026-12-17**: la ruta sigue dando
-- 404 en dos intentos y el control (`mujer/chaquetas/nieve`) sigue dando 200 en
-- dos intentos. Las ocho siguen mapeadas; nadie las tocó en nueve días.
-- Escrita como `82` el 8-dic y renumerada a `88` el 17-dic: el 82 lo tomó
-- `bot_por_tier`, que ya está aplicada.
-- Evidencia en `research/2026-12-08/LLAVES_NIEVE_remedicion.md`.
-- Las otras siete llaves de nieve/ski siguen mapeadas a propósito: cuatro son
-- categorías vacías válidas y tres sirven productos hoy.
