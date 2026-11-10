-- =============================================================================
-- MIGRATION 58 — `mascotas` se separa de supermercado, con tema propio
-- =============================================================================
-- ⚠️ ESTA MIGRACIÓN IBA A SER LA 57 Y NO PUDO. El agente de tiendas tomó la 57
-- para Líder el mismo 2026-11-09 y ya está en `main`, así que el número libre
-- por la regla del repo (`max(todas las ramas) + 1`) es el 58. Es la colisión
-- de §Trabajo multi-agente 2 evitada por un pelo: el número se verificó contra
-- los siete worktrees Y contra todas las ramas antes de escribir una línea.
--
-- 0. POR QUÉ ESTA VERTICAL ES LA MÁS BARATA QUE QUEDA
-- No hay tienda nueva que investigar: **el catálogo de mascotas ya está
-- entrando y nadie lo ve como tal**. Cuatro llaves lo traen y las cuatro están
-- mapeadas a `supermercado`. Medido en `scrape_runs` del 2026-11-09, promedio
-- de `items_ok` de las corridas de noviembre:
--
--     tienda       llave                       SKUs/pasada
--     jumbo        mascotas                        685
--     tottus       CATG27078/Mascotas              389
--     unimarc      mascotas                        241
--     santaisabel  mascotas                        182
--                                                -----
--                                                1.497
--
-- Contra los 30.799 listings de `supermercado`, las mascotas son ~4,9% del
-- catálogo. Líder (migración 57, del mismo día) **no** trae una llave de
-- mascotas: sus cinco grupos son abarrotes y aseo. Si alguna vez se agrega, va
-- a esta categoría.
--
-- 1. EL θ ES 0.250 Y **NO ESTÁ CALIBRADO** — pero tampoco es una copia
-- El riesgo de poner el θ de `supermercado` sin pensar es suponer que un
-- alimento para perro descuenta como un fideo. Eso se puede medir sin esperar
-- al backtest, y se midió el 2026-11-09 sobre los 60 días de `price_points` de
-- las cuatro tiendas, separando por nombre (`perro|gato|mascota|whiskas|
-- pedigree|purina|dog chow|cat chow|master dog|royal canin|…`) los listings con
-- al menos 10 observaciones con stock. La caída es `1 − min / p50`:
--
--                          listings  caída media   p90    ≥0.20   ≥0.25   ≥0.30
--     mascotas (nombre)         610     0,0532    0,2588   13,6%   10,8%    8,0%
--     resto de supermercado  12.506     0,0428    0,2130   11,3%    8,4%    6,5%
--
-- **Las mascotas descuentan algo MÁS que el resto del supermercado, no menos**:
-- un 29% más de listings cruzan 0.25 (10,8% contra 8,4%). O sea 0.250 es el
-- mismo número que `supermercado` pero por una razón medida, y si algo sugiere
-- es que la categoría va a rendir un poco más por listing, no menos.
--
-- ⚠️ **Y sigue SIN CALIBRAR, que es distinto de "sin fundamento".** Esto es una
-- muestra emparejada por nombre —una heurística, no la llave— sobre los
-- listings que ya tienen serie, y mide cuán hondo cae el mínimo contra el p50:
-- es un prior, no la precisión del detector. La calibración de verdad necesita
-- **30 días de serie + 30 de futuro para etiquetar** (CLAUDE.md §Pasos 2) y no
-- puede hacerse antes. θ 0.250 es un punto de partida explícito, fechado el
-- **2026-11-09**, y el primer backtest que incluya esta categoría manda sobre él.
--
-- Orden de magnitud de lo que cabe esperar, para que el backtest tenga contra
-- qué contrastarse: 1.497 listings × 10,8% que cruzan 0.25 alguna vez en 60 días
-- ≈ 160 eventos, ≈ **2,7 ofertas/día**. El gate de F1 pide ≥3/día con ≥80% de
-- precisión, así que esta categoría nace **justo en el borde del volumen** y
-- bajarle el θ es la palanca obvia si no llega. No se toca acá: es decisión de
-- producto.
--
-- `min_history_days = 10` explícito, igual que las otras 17 (migración 53). No
-- es cosmético: **el default de la columna es 30**, así que una categoría nueva
-- que no lo diga nace con un piso tres veces más alto que todas las demás y su
-- tema queda vacío veinte días extra sin que nadie entienda por qué. Cuando se
-- revierta la concesión de los 10 días —`UPDATE categories SET
-- min_history_days = 20`, regla 5— esta fila se revierte con todas.
--
-- 2. 🔴 LA TRAMPA QUE DECIDE ESTA MIGRACIÓN: RE-APUNTAR UNA LLAVE **NO MUEVE
--    NI UN LISTING**
-- `db.upsert_listing` tiene, a propósito:
--
--     category_id = COALESCE(listings.category_id, EXCLUDED.category_id)
--
-- La primera categoría que vio un listing manda para siempre, porque si mandara
-- la última el listing rebotaría de categoría entre pasadas y con él su umbral
-- de descuento. Consecuencia directa: los ~1.497 SKUs de mascotas que ya están
-- en la base **siguen en `supermercado`**, y a esta categoría solo caen los SKUs
-- nuevos.
--
-- Cuántos son los nuevos, medido: descontando los picos de conexión de tiendas
-- (5.019 el 4-nov, 10.827 el 5-nov, 6.375 el 9-nov), el régimen estable de las
-- cuatro cadenas juntas es de **23 a 90 listings nuevos por día en TODAS sus
-- llaves**. Al 4,9% que representan las mascotas, eso son **1 a 5 por día**, y
-- cada uno necesita después 10 días de serie para ser candidato.
--
-- **O sea la opción (a) "solo las llaves" no es lenta: para llenar un tema es
-- inviable.** Al ritmo medido, el tema de mascotas tardaría meses en tener
-- catálogo propio mientras 1.497 SKUs de mascotas siguen publicándose como
-- supermercado.
--
-- 3. LA OPCIÓN (b) COMO ESTÁ ENUNCIADA **NO SE PUEDE ESCRIBIR**
-- "Un `UPDATE listings SET category_id` para los listings de esas cuatro
-- llaves" presupone que la base sabe qué llave encontró cada listing. **No lo
-- sabe.** Verificado recorriendo el esquema entero el 2026-11-09:
-- `store_key` existe en exactamente dos tablas, `store_categories` (la
-- configuración) y `scrape_runs` (la corrida, no sus items). `listings` tiene
-- `store_id, product_id, category_id, store_sku, url, …` y ninguna referencia a
-- la llave; `price_points` solo tiene `listing_id`.
--
-- Las dos formas de adivinarlo, y por qué ninguna sirve para un UPDATE:
--   * **Por URL**: no funciona. Las URLs son slugs de producto, no rutas de
--     categoría — `jumbo.cl/alimen-cong-perro-cerdo-barf-200g-1983644/p` es
--     alimento para perro y no dice "mascotas" en ninguna parte. De los 30.799
--     listings de supermercado, solo **46** tienen "mascota" en la URL.
--   * **Por nombre**: es la heurística de la §1, y sirve para estimar una
--     distribución pero no para reescribir filas. Regla 6: ante la duda no se
--     agrupa, y el fuzzy sobre nombres está deliberadamente afuera del sistema.
--
-- **(b') La variante que SÍ es ejecutable, y no es una migración.** La llave
-- vuelve a ser derivable en cuanto alguien la lee de la fuente: una pasada de
-- las cuatro llaves de mascotas devuelve sus `store_sku`, y `(store_id,
-- store_sku)` sí identifica un listing. El backfill sería entonces:
--
--     UPDATE listings SET category_id = (SELECT id FROM categories WHERE slug='mascotas')
--      WHERE store_id = $1 AND store_sku = ANY($2);
--
-- Necesita una corrida del scraper y un script de una vez — acción del dueño,
-- no de una migración, igual que el `message_thread_id` de la §4. Su costo, para
-- que se decida con los números delante: **re-atribuye ~1.497 series que ya
-- existen**. Su historia de precios no se toca (vive en `price_points`, que es
-- por `listing_id`), pero **cambia el θ que las juzga** —hoy 0.250 de
-- supermercado, mañana el de mascotas, que arranca en el mismo 0.250 y va a
-- moverse cuando se calibre— y los `deal_candidates` ya persistidos siguen
-- apuntando a `supermercado`, así que el histórico de esa categoría queda
-- mezclado: antes del backfill incluye mascotas, después no.
--
-- **Recomendación, y la decisión es del dueño**: aplicar esta migración (que es
-- la opción (a): correcta de acá en adelante y sin tocar una sola serie) y
-- **no cablear el `message_thread_id` hasta decidir el backfill**. Un tema
-- cableado sobre una categoría que tarda meses en llenarse es un tema vacío a la
-- vista de los suscriptores; sin cablear no es un destino y no molesta a nadie.
--
-- 4. EL TEMA NACE SIN `message_thread_id`, Y ESO ES LO CORRECTO
-- Una migración no puede inventar ese número: sale del link de un mensaje del
-- tema (`t.me/c/3735174401/<thread>/<mensaje>`) y lo tiene que leer el dueño.
-- Un tema sin thread existe en la tabla pero **no es un destino**:
-- `poster.load_active_topics` exige `message_thread_id IS NOT NULL`, así que
-- esperar no rompe nada. Cuando el tema exista en el grupo:
--
--     UPDATE telegram_topics SET message_thread_id = <thread>
--      WHERE slug = 'mascotas'
--        AND tier_id = (SELECT id FROM telegram_tiers WHERE slug = 'vip');
--
-- 5. LA ARITMÉTICA CON NUEVE TEMAS, VERIFICADA Y NO SUPUESTA
-- CLAUDE.md §Pasos 2 manda rehacer las dos cuentas al mover una cuota:
--
--     categorías × MAX_PER_CATEGORY_PER_DAY ≥ cuota → 1 × 20 = 20 ≥ 20  ✔ justo
--     tiendas_maduras × MAX_PER_STORE_PER_DAY ≥ cuota → 4 × 20 = 80 ≥ 20  ✔
--
-- Y no se dedujo: se corrió `ranker.select` con 25 candidatos de una sola
-- categoría repartidos en las cuatro tiendas y `max_per_day=20`. Devolvió
-- **20**, de las cuatro tiendas — o sea manda la cuota y no el tope, que es lo
-- que la cuenta promete.
--
-- `daily_quota = 20` es el mismo de los otros ocho (migración 55) y también el
-- techo del CHECK `telegram_topics_quota_sane` (0..20). Con una sola categoría
-- ruteada, el tope por categoría y la cuota se tocan en 20 y ninguno manda sobre
-- el otro — la misma situación de `hogar` y `supermercado`. El techo del chat
-- pasa de **8 × 20 = 160** a **9 × 20 = 180/día**, que hoy es teórico: el
-- limitante real es el reloj del publisher (un mensaje por chat por vuelta, poll
-- de 300 s → ~12/h) y el 9-nov el canal publicó 61.
--
-- 6. DOS EFECTOS LATERALES MEDIDOS DE RE-APUNTAR LAS LLAVES
--   * **El canario pierde la historia de esos cuatro targets.** `db` busca las
--     corridas previas por `(store_id, category_id, store_key)`, así que cambiar
--     la categoría les resetea la ventana. Con `CANARY_MIN_HISTORY = 3` las tres
--     primeras pasadas corren solo contra el piso absoluto `CANARY_MIN_ITEMS = 5`
--     — y estas llaves traen entre 182 y 685, o sea 36 veces el piso. **No puede
--     dar un `partial` espurio** y la mediana se reconstruye en ~1,5 días a dos
--     pasadas diarias. Ninguno de los cuatro adaptadores declara total
--     (`CountingAdapter` es solo spdigital), así que no hay chequeo de
--     completitud que se vea afectado.
--   * **Cambia el orden de dedupe dentro de la pasada, sin efecto medido.**
--     `db.load_store_targets` ordena por `(store_slug, category_slug,
--     store_key)` y `cencosud_family` emite cada SKU una sola vez por pasada,
--     quedándose con la primera llave del orden. Como `mascotas` ordena antes
--     que `supermercado`, la llave de mascotas pasa a ganar los empates. El
--     único caso en que eso movería un SKU es si las llaves se solaparan, y la
--     migración 38 §4 midió el árbol de Cencosud cruzando departamentos
--     completos: **0 de solapamiento** entre `limpieza` y `belleza` en Jumbo y
--     en Santa Isabel. El árbol es disjunto por departamento; dicho con su
--     fecha (2026-11-04) porque es evidencia heredada, no medida hoy.
--
-- 7. QUÉ ESPERAR
-- Las llaves re-apuntadas solo tienen efecto en la pasada SIGUIENTE. Primeros
-- candidatos posibles de un SKU nuevo: fecha de la pasada + 10 días
-- (`min_history_days`). Con el backfill (b') serían inmediatos, porque esas
-- series ya tienen historia.
-- =============================================================================

BEGIN;

-- La categoría. θ explícito y NO CALIBRADO (§1); `min_history_days` explícito
-- porque el default de la columna es 30 y todas las demás están en 10.
INSERT INTO categories (slug, name, discount_threshold, min_history_days)
VALUES ('mascotas', 'Mascotas', 0.250, 10)
ON CONFLICT (slug) DO UPDATE
    SET name = EXCLUDED.name;
-- `discount_threshold` y `min_history_days` quedan AFUERA del DO UPDATE por el
-- mismo motivo que el `message_thread_id` del tema: son números que el dueño va
-- a mover —θ cuando se calibre, el piso cuando se revierta la concesión de los
-- 10 días— y una reejecución de esta migración no puede devolverlos al valor
-- de hoy en silencio.

-- Las cuatro llaves pasan de `supermercado` a `mascotas`. Idempotente: en una
-- segunda corrida no matchea nada porque ya no apuntan a supermercado.
UPDATE store_categories AS sc
   SET category_id = (SELECT id FROM categories WHERE slug = 'mascotas')
  FROM stores AS s
 WHERE s.id = sc.store_id
   AND sc.category_id = (SELECT id FROM categories WHERE slug = 'supermercado')
   AND (s.slug, sc.store_key) IN (
        ('jumbo',       'mascotas'),
        ('santaisabel', 'mascotas'),
        ('tottus',      'CATG27078/Mascotas'),
        ('unimarc',     'mascotas')
       );

-- El tema, SIN thread: lo cablea el dueño con el UPDATE del §4.
INSERT INTO telegram_topics (tier_id, slug, name, message_thread_id, daily_quota)
SELECT t.id, 'mascotas', 'Mascotas', NULL, 20
  FROM telegram_tiers t
 WHERE t.slug = 'vip'
ON CONFLICT (tier_id, slug) DO UPDATE
    SET name        = EXCLUDED.name,
        daily_quota = EXCLUDED.daily_quota;
-- `message_thread_id` queda AFUERA del DO UPDATE a propósito: una reejecución
-- de esta migración no puede descablear un tema que el dueño ya conectó.

-- Y el ruteo de la categoría al tema.
INSERT INTO telegram_tier_categories (tier_id, category_id, topic_id)
SELECT t.id, c.id, top.id
  FROM telegram_tiers t
  JOIN categories c   ON c.slug = 'mascotas'
  JOIN telegram_topics top ON top.tier_id = t.id AND top.slug = 'mascotas'
 WHERE t.slug = 'vip'
ON CONFLICT (tier_id, category_id) DO UPDATE
    SET topic_id = EXCLUDED.topic_id;

COMMIT;

-- Llaves re-apuntadas el 2026-11-09. θ 0.250 sin calibrar; se puede calibrar
-- cuando la categoría tenga 30 días de serie + 30 de futuro.
