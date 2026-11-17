-- Cablear el tema `mascotas`. Número 68: barrido de los ocho árboles el
-- 2026-11-11 a las 16:10 UTC dio máximo 67 (todoclick, sin aplicar).
--
-- El `message_thread_id` lo leyó el dueño del link de un mensaje del tema, que
-- es la única forma de obtenerlo: `t.me/c/3735174401/20911/20912` → el del medio
-- es el thread. Una migración no lo puede inventar (CLAUDE.md §Pasos 2).
--
-- 🟢 Esto NO empieza a publicar, y está medido antes de aplicar:
--
--     categoría `mascotas`  → candidatos acumulados: 0
--     petvet    2.760 listings  publish_enabled = FALSE
--     dandipet    441 listings  publish_enabled = FALSE
--
-- Las dos tiendas que llenan la categoría están apagadas, así que el tema queda
-- cableado y en silencio hasta que el dueño las abra. Lo que sí habilita es que
-- cuando las abra, el destino exista: un tema sin `message_thread_id` no es un
-- destino y sus candidatos se pierden sin un solo error.
--
-- ⚠️ Lo que esta migración NO resuelve, y sigue siendo decisión del dueño:
--
-- 1. **El backfill.** `upsert_listing` no pisa `category_id` a propósito, y acá
--    está la prueba medida: de los ~1.497 SKUs de mascotas que entran por jumbo,
--    santaisabel, tottus y unimarc, solo **2** quedaron en la categoría nueva
--    (uno de jumbo, uno de santaisabel) — los que se crearon después de la 58.
--    El resto sigue publicándose como `supermercado` y va a seguir así para
--    siempre. Ningún `UPDATE` lo expresa: ninguna tabla de items guarda con qué
--    llave se encontró cada listing. La variante ejecutable es re-leer la llave
--    de la fuente, o sea una pasada del scraper.
-- 2. **Los duplicados.** Medido el 2026-11-11: entre el 4 y el 11-nov, 8-16% de
--    los posts de cada día caen en un grupo de nombre repetido dentro del mismo
--    tema y día, y el 11-nov `deporte` publicó cinco veces las mismas zapatillas.
--    El cooldown es por listing (`PriorPost`), el ranker topea por tienda y
--    categoría, y una tienda que emite una fila por talle publica el mismo
--    producto N veces. `petvet` emite por producto, pero el tema `mascotas`
--    hereda la misma curación, así que el riesgo es el mismo.
--
-- Revertir es una línea:
--     UPDATE telegram_topics SET message_thread_id = NULL WHERE slug = 'mascotas';

BEGIN;

UPDATE telegram_topics
   SET message_thread_id = 20911
 WHERE slug = 'mascotas'
   AND message_thread_id IS DISTINCT FROM 20911;

COMMIT;
