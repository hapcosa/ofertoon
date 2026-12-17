-- =============================================================================
-- MIGRATION 80 — Vetera y B Pets, tercera y cuarta Shopify de `mascotas`
-- =============================================================================
-- ⚠️ **DEPENDE DE CÓDIGO QUE NO ESTÁ EN LA IMAGEN VIEJA.** `stores.adapter`
-- apunta a `VeteraAdapter` y `BpetsAdapter`, dos clases nuevas de
-- `scrapers/stores/shopify_family.py`. Si esta migración se aplica antes de
-- reconstruir la imagen, `resolve_adapter` falla y las dos llaves quedan
-- `failed` en cada pasada (§Pasos 1.7).
--
-- Y **depende del fix `266a060`** (ya en `main`): el filtro de
-- `es_repdigit_centinela` en `shopify_family.parse_listing`. Sin él, el primer
-- centinela de cualquiera de las dos se lleva la página entera y el resto de la
-- colección. No es hipotético: los dos centinelas están medidos abajo.
--
-- Investigación: `INVESTIGACION_mascotas.md` (2026-11-09) contestó las doce
-- preguntas; **re-medido el 2026-11-25** antes de conectar, y una respuesta
-- cambió. El detalle del cambio está en
-- `research/2026-11-25/VETERA_BPETS_throttle.md`.
--
-- 1. 🔴 LO QUE CAMBIÓ EN 16 DÍAS: EL THROTTLE
-- La investigación del 9-nov recorrió 539/539 y 1.000/1.000 **dos veces cada
-- una, sin un solo error**. El 25-nov eso NO se reproduce. Medido desde la IP de
-- producción (190.95.82.113, que es esta máquina), con `DEFAULT_USER_AGENT`:
--
--   `/collections/all/products.json?limit=250&page=N`
--     a 0.5 rps (default de la familia)   p1 200, p2 **429** `Retry-After: 60`
--     a 60 s entre páginas                p1 200, p2 200, p3 **429** ×2
--     el 429 reaparece hasta una hora después sobre la misma ruta
--
-- ✅ **Y después de 45 min de reposo, a 1 página / 70 s, el cuadro cambia**:
--   `vetera` cerró **539 de 539** (3 páginas: 250+250+39) sin un 429, y `bpets`
--   llegó a **1.250 de 1.328** (5 páginas, 94%) antes del 429 en la sexta. O sea
--   el throttle es real a 0,5 rps pero **no es un techo de dos páginas**: los 429
--   de la primera hora los causó la propia sonda, que le pegó unas diez veces a
--   cada tienda. Arrancando en frío y a una página por minuto, `vetera` entra
--   completa y a `bpets` le falta una página.
--
--   y el throttle es **de esa ruta**, no del host: con la ruta en 429,
--   `/search/suggest.json` y `/products/<handle>.json` contestaron 200 en la
--   misma ventana, 90 s uno del otro.
--
-- Consecuencias, las tres:
--
--   (a) **`rate_limit_rps = 1/60` en las dos clases** — una página por minuto,
--       que es exactamente lo que la tienda pide en su `Retry-After`. El
--       default 0.5 garantiza que la llave muera en la página 2.
--   (b) ⚠️ **`skip_retry_on_429` queda APAGADO**, aunque la medición lo pida:
--       contra un `Retry-After: 60`, el backoff de 1+2+4 s no le gana y solo
--       gasta tres requests dentro de la ventana que la tienda pidió esperar.
--       **Prenderlo es decisión del dueño** —cambia cuántos requests recibe una
--       tienda— y hay un test que lo fija en Lippi y nadie más
--       (`test_solo_lippi_lo_tiene_prendido`). El costo de dejarlo apagado está
--       acotado: 3 requests extra por llave y por pasada, una sola vez, porque
--       el primer 429 ya corta la llave. Si se decide prenderlo son dos líneas:
--       `skip_retry_on_429 = True` en `VeteraAdapter` y `BpetsAdapter`, más el
--       conjunto esperado de ese test.
--   (c) **`vetera` entra completa; a `bpets` le falta una página.** Medido en
--       frío el 25-nov: 539/539 y 1.250/1.328 (94%). Se conecta igual
--       y es una decisión consciente: el orden es estable (cobertura 1,000 en
--       dos recorridos, 9-nov), así que las primeras 500 fichas son las MISMAS
--       en cada pasada y acumulan baseline; lo que entra tarde es la cola.
--       Parte del throttle de hoy lo causó la propia medición —se le pegó unas
--       diez veces a cada tienda en una hora—, así que **la primera pasada real
--       hay que mirarla**: `scrape_runs.status` de las dos llaves dice si con
--       una página por minuto alcanza para el catálogo.
--       Lo que la pasada real agrega y ninguna sonda puede: el scraper llega a
--       estas dos llaves después de recorrer otras 53 tiendas, no en frío.
--       Y lo ya leído **no se pierde** cuando la página siguiente da 429:
--       `scrape_target` escribe el buffer pendiente también cuando el adaptador
--       revienta y marca la corrida `partial`, no `failed` (el precedente de
--       Nike del 12-oct está en su propio comentario).
--
-- ⚠️ La columna `stores.rate_limit_rps` de abajo es **declarativa, y doblemente
-- así**: (a) `db.py` la lee y `runner.group_targets` la carga, pero **nadie la
-- aplica** — el rps efectivo es el atributo de clase del adaptador; y (b) es
-- `numeric(4,2)`, así que 1/60 = 0,0167 **no se puede representar** y se guarda
-- como `0.02`. Se deja en 0.02 por no dejarla en el default engañoso de 0.5, no
-- porque el número haga algo.
--
-- 2. COSTO POR PASADA, QUE ACÁ SÍ IMPORTA
-- El runner es secuencial (una tienda, una llave, una página a la vez), así que
-- a una página por minuto estas dos llaves suman **~3 min (`vetera`, 3 páginas)
-- y ~6 min (`bpets`, 6 páginas)** de reloj de pasada. Contra los 99-168 min que
-- ya dura, entra; pero son las dos llaves más lentas del sistema y conviene que
-- esté escrito antes de que alguien busque por qué la pasada creció 9 minutos.
--
-- 3. UNA SOLA LLAVE POR TIENDA: `all`
-- Mismo criterio que `petvet` (migración 59 §2) y `pardorepuesto`. `vetera`
-- tiene 7 colecciones que suman 610 sobre 539 reales —o sea se solapan— y la
-- mayor (`farmacia-general-veterinaria`) cubre 412 de 539. `bpets` publica
-- **250+ colecciones** con vitrinas de 425 (`black-friday`,
-- `ofertas-destacadas`, `cyber-mascotas-2026`, todas con el mismo número) y
-- paraguas de 1.380 (`productos-para-mascotas`). `all` es disjunta consigo
-- misma, cubre todo y cuesta el mínimo de requests, que acá es la moneda.
-- Las vitrinas quedan afuera a propósito: Prat perdió 240 series cuando el
-- comerciante reeditó una.
--
-- 4. LO MEDIDO EL 2026-11-25 (500 fichas de cada una)
--
--   tienda   fichas            var/prod  agotadas  compare>price  sin img  barcode
--   vetera     539/539   100%      1,00      2,0%        0,0%         27%      0%
--   bpets    1.250/1.328  94%      1,32     46,3%       55,0%          0%      0%
--
--   * **Los centinelas son reales y son más de los contados.** `vetera`:
--     **tres** y no dos, $9.999.999 en VETPLUS SAMYLIN MEDIUM, SMALL y LARGE,
--     los tres `available: true`. `bpets`: **ocho** de los 12 contados el 19-nov
--     —Coatex, Cystaid, PROMAX ×3 y Samylin ×3, todos VetPlus y todos
--     `available: true`—; los 4 Synoquin están en las 78 fichas que faltaron.
--     **Los ocho de `bpets` traen el precio de verdad en `compare_at_price`**,
--     entre $19.990 y $115.368: el centinela no es un producto caro, es
--     "consultá precio" escrito en el campo del precio.
--     ⚠️ O sea **once centinelas conocidos entran por esta migración**, y lo
--     único que los para es el filtro de `266a060`.
--   * **`emitir_por_producto = False` en las dos, y está medido**: en `bpets`,
--     49 de sus 86 productos multi-variante (**57%**) tienen precios distintos
--     entre variantes, así que la variante es un formato real (el kilaje del
--     saco) como en Prat y PetVet, no el talle de Lippi. En `vetera` la pregunta
--     es vacía: las 539 fichas tienen una sola variante.
--   * **`vetera` no declara descuentos** (0 de 539 con `compare_at > price`), lo
--     contrario de `petvet` (94,4%). Ninguna de las dos sirve para fijar θ
--     midiendo el "antes" declarado.
--   * **27% del catálogo de `vetera` no tiene imagen** (144 de 539). Degrada el
--     copy, no la señal.
--
-- 5. LA DECISIÓN DE PRODUCTO QUE ESTA MIGRACIÓN **NO** TOMA
-- Los fármacos veterinarios **sí entran** (decisión del dueño, 2026-11-10), y
-- por eso `vetera` puede existir siendo 67% farmacia de marca propia. Lo que
-- aparece ahora es otra cosa: **`bpets` vende servicios veterinarios con precio
-- real** — 21 de las 1.250 fichas medidas son consultas, exámenes y ecografías,
-- entre $20.000 y $79.990 (`Ecografía Abdominal para Mascotas` $55.000,
-- `Consulta Veterinaria Presencial para Perros` $20.000). Entran como listings
-- cualquiera y el canal
-- las podría publicar como oferta. **Queda abierto y es del dueño**; si se
-- decide que no, el recorte es por título/`product_type` en el adaptador, no por
-- llave, porque la llave es el catálogo entero.
-- Las que ya no entran son las 9 fichas "Auxilia" de precio **$0** —dos de ellas
-- con 86 variantes cada una, 227 variantes entre las nueve— porque `parse_price`
-- descarta el cero: sin eso serían 227 series idénticas de servicios sin precio
-- publicado.
--
-- 6. DISJUNCIÓN: LIMPIA EN SKU, Y LO QUE ESO NO CUBRE
-- Medido el 2026-11-25 contra los 7.318 listings activos de `mascotas`:
-- **cero `store_sku` en común** con `biopetshop`, `petvet`, `dandipet`,
-- `lamascota`, `todoparasumascota`, `jumbo`, `santaisabel` y `tottus` — esperable,
-- porque cada tienda vive en su propio espacio de ids.
-- ⚠️ Lo que sí hay es **el mismo producto en varias tiendas**: por título
-- exacto, `vetera` comparte 24 fichas con `petvet` y 16 con `biopetshop`;
-- `bpets` 13 con `petvet`; y `vetera` con `bpets` 11. Ninguna de las tres
-- aporta GTIN, así que `catalog/identity.py` **no las va a agrupar** (GTIN →
-- marca+modelo → nada) y cada tienda mantiene su propia serie, que es lo
-- correcto para el detector. El efecto visible es que el canal puede publicar el
-- mismo producto desde dos tiendas distintas. No es nuevo —`petvet` y
-- `biopetshop` ya se solapan— y esta migración no lo cambia.
--
-- 7. LAS DOS NACEN CON `publish_enabled = FALSE`
-- Ingesta desde el día uno, canal recién cuando el dueño las abra a mano
-- después de la aceptación. La columna queda **afuera del
-- `ON CONFLICT DO UPDATE`** porque el default es TRUE y una reejecución no puede
-- abrir al canal una tienda que el dueño todavía no evaluó.
--
-- Conectadas el **2026-11-25** → evaluar el **2026-12-25**:
--     python -m scripts.aceptacion_tienda --store vetera
--     python -m scripts.aceptacion_tienda --store bpets
--
-- 8. NADA DE TELEGRAM ACÁ
-- La categoría `mascotas` ya existe (migración 58, θ **0.250 SIN CALIBRAR**) y
-- su tema ya tiene `message_thread_id` (migración 68). Esta migración **no toca
-- `telegram_topics` ni `telegram_tier_categories`**: solo agrega dos tiendas y
-- sus dos llaves.
--
-- Las llaves solo tienen efecto en la pasada SIGUIENTE.
-- =============================================================================

BEGIN;

INSERT INTO stores (slug, name, base_url, adapter, rate_limit_rps, is_active) VALUES
    ('vetera', 'Vetera', 'https://vetera.cl',
     'scrapers.stores.shopify_family:VeteraAdapter', 0.02, TRUE),
    ('bpets', 'B Pets', 'https://bpets.cl',
     'scrapers.stores.shopify_family:BpetsAdapter', 0.02, TRUE)
ON CONFLICT (slug) DO UPDATE
    SET name           = EXCLUDED.name,
        base_url       = EXCLUDED.base_url,
        adapter        = EXCLUDED.adapter,
        rate_limit_rps = EXCLUDED.rate_limit_rps;
-- `publish_enabled` NO se toca acá: ver §7. Y `rate_limit_rps` es declarativa:
-- el rps que gobierna es el atributo de clase del adaptador (§1).

UPDATE stores SET publish_enabled = FALSE WHERE slug IN ('vetera', 'bpets')
   AND publish_enabled IS DISTINCT FROM FALSE
   AND NOT EXISTS (SELECT 1 FROM deal_posts dp
                    JOIN deal_candidates dc ON dc.id = dp.candidate_id
                    JOIN listings l ON l.id = dc.listing_id
                   WHERE l.store_id = stores.id);
-- El `NOT EXISTS` es la guarda de la reejecución: si la tienda ya publicó, el
-- dueño la abrió a mano y esta migración no se la vuelve a cerrar.

-- Una llave por tienda: el catálogo entero. Ver §3.
INSERT INTO store_categories (store_id, category_id, store_key)
SELECT s.id, c.id, v.store_key
  FROM (VALUES
        ('vetera', 'mascotas', 'all'),   -- 539 de 539 leídos el 25-nov
        ('bpets',  'mascotas', 'all')    -- 1.250 de 1.328 leídos el 25-nov (94%)
       ) AS v(store_slug, category_slug, store_key)
  JOIN stores     s ON s.slug = v.store_slug
  JOIN categories c ON c.slug = v.category_slug
ON CONFLICT (store_id, category_id, store_key) DO NOTHING;

COMMIT;

-- Conexión 2026-11-25 → aceptación 2026-12-25. θ de `mascotas` = 0.250 heredado
-- y SIN CALIBRAR (migración 58 §1): ninguna de las dos sirve para fijarlo
-- midiendo, porque `vetera` no declara "antes" en ninguna ficha y `bpets` en el
-- 55%.
