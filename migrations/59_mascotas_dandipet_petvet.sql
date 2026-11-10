-- =============================================================================
-- MIGRATION 59 — Dandi Pet y PetVet, primeras tiendas de la vertical mascotas
-- =============================================================================
-- ⚠️ **DEPENDE DE LA 58**, que crea la categoría `mascotas` y su tema. Aplicada
-- sola, los `store_categories` de acá fallan porque el slug no existe. Las dos
-- se aplican juntas o ninguna.
--
-- Investigación completa —las **doce** preguntas— en `INVESTIGACION_mascotas.md`
-- (2026-11-09). El documento previo de candidatos solo contestaba tres.
--
-- 0. POR QUÉ ESTAS DOS Y NO LAS OCHO
-- De 16 candidatas de mascotas y veterinarias, 8 sirven técnicamente. Entran
-- **dos**, porque "dos o tres tiendas bien medidas valen más que ocho a medias"
-- y porque las otras seis tienen cada una un motivo medido:
--
--   tienda            catálogo  agotados  compare>price  fármaco  problema
--   petvet.cl    ✅      2.390     17,6%        94,4%       18%   —
--   dandipet.cl  ✅        446     28,5%        12,8%       21%   —
--   solvet.cl    ⏸      1.102     40,1%        28,4%       25%   sin llaves disjuntas (§3)
--   tusmascotas  ⏸     12.785     59,2%        96,7%        —    más agotados que vivos
--   bpets.cl     ⏸      1.328     45,1%        54,5%       18%   centinela $1.111.111
--   vetera.cl    ⏸        539      2,0%         0,0%       67%   centinela $9.999.999 + marca propia
--   agropets.cl  ⏸        764     29,3%         2,0%       35%   mezcla ganado con mascotas
--   all-vet.cl   🔴         —         —            —         —    robots prohíbe la API (§4)
--
-- 1. NO ERA "SOLO LA FILA", Y CONVIENE QUE QUEDE DICHO
-- §Pasos 1.3 dice que si la familia ya existe no se escribe código. **No es
-- exacto**: `woo_family` y `shopify_family` tienen una **subclase por tienda**
-- (`UrbanAdapter`, `MegabytesAdapter`, `PratAdapter`, `LippiAdapter`…) con
-- `slug` y `base_url` de clase, y el `adapter` de `stores` apunta a esa clase.
-- Así que una tienda nueva de una familia existente son ~5 líneas de código más
-- su docstring con la evidencia — que es lo que hacen `DandipetAdapter` y
-- `PetvetAdapter`. Es barato, pero no es cero, y la imagen hay que reconstruirla
-- antes de migrar (§Pasos 1.7): si `stores.adapter` nombra una clase que la
-- imagen no tiene, `resolve_adapter` falla y las llaves quedan `failed`.
--
-- 2. UNA SOLA LLAVE POR TIENDA, Y ES UNA DECISIÓN MEDIDA
-- Una petshop cross-lista por **especie × tipo × etapa de vida**: tres ejes
-- sobre el mismo catálogo. Medido sobre ids reales, no sobre los `count`
-- declarados:
--
--   dandipet.cl    60 categorías declaran 1.871 sobre 446 reales   → 4,2×
--                  top-6: unión 444, suma 1.152                    → 2,59×
--                  `todos los productos` ⊇ PERRO (272) y GATO (138)
--   petvet.cl      la colección `alimentos-perros` DECLARA 2.615,
--                  más que el catálogo completo (2.390)
--
-- La salida es más simple que elegir hojas disjuntas: **la llave que es el
-- catálogo entero**. `dandipet` → categoría **20** (`todos los productos`, 439
-- de 446 = 98,4%); `petvet` → colección **`all`** (2.390 = 100%). Una llave sola
-- es trivialmente disjunta consigo misma.
--
-- Y acá eso no pierde nada, a diferencia del caso Sparta: **las dos tiendas
-- rutean entera su oferta a la MISMA categoría interna** (`mascotas`), así que
-- no hay dos θ compitiendo por un SKU y el orden de `db.load_store_targets` no
-- decide nada.
--
-- ⚠️ Las llaves que parecen catálogo y son **vitrina** quedan afuera a
-- propósito: `dandipet` tiene `BLACK FRIDAY` (139) y `SALE` (104). Prat perdió
-- 240 series cuando el comerciante reeditó una.
--
-- 3. `solvet.cl` QUEDA AFUERA POR UN MOTIVO MEDIDO, NO POR FALTA DE TIEMPO
-- Es la única de las ocho **sin una llave que cubra el catálogo**: su categoría
-- mayor es `Farmacia` con 271 de 1.102 (25%). Busqué un conjunto disjunto con un
-- greedy sobre las 18 categorías mayores, verificando disjunción par a par:
-- el mejor da **3 llaves y 502 SKUs = 46% del catálogo**, y la mayor de las tres
-- es justamente `Farmacia`. Conectarla así tiraría más de la mitad del catálogo
-- y dejaría la tienda sesgada a medicamentos. Queda para cuando se decida el
-- punto de §5.
--
-- 4. `all-vet.cl` NO ENTRA, Y NO POR EL MOTIVO QUE PARECÍA
-- El prompt la trataba como "el patrón de Sparta: `paginates = False` y techo de
-- página 1". Eso vale para una tienda que se raspa por HTML. **`all-vet` es
-- WooCommerce y la Store API lleva query string en CADA llamada**
-- (`?per_page=100&page=N&category=id`), así que su `Disallow: /*?` no le pone un
-- techo: le prohíbe la API entera. Declara además `Crawl-delay: 60`, que el
-- documento de candidatos no había registrado.
--
-- 5. LA DECISIÓN DE PRODUCTO QUE ESTA MIGRACIÓN **NO** TOMA
-- Entre el **15% y el 67%** del catálogo de esta vertical son medicamentos
-- veterinarios (heurística deliberadamente sobre-inclusiva: cuenta `mg`, `ml`,
-- `pipeta`, `comprimido`, antiparasitarios, vacunas). En las dos que entran:
-- `petvet` **18%** y `dandipet` **21%**. El repo ya excluyó ópticas por lo mismo.
-- Si el dueño decide que el canal no publica fármacos, la vertical se achica y
-- hay que recortar por categoría interna — no por llave, porque la llave es el
-- catálogo entero. **Queda abierto y es suyo.**
--
-- 6. LAS DOS NACEN CON `publish_enabled = FALSE`
-- Ingesta desde el día uno, canal recién cuando el dueño las abra a mano después
-- de la aceptación. La columna queda **afuera del `ON CONFLICT DO UPDATE`**
-- porque el default es TRUE y una reejecución no puede abrir al canal una tienda
-- que el dueño todavía no evaluó.
--
-- Conectadas el **2026-11-10** → evaluar el **2026-12-10**:
--     python -m scripts.aceptacion_tienda --store dandipet
--     python -m scripts.aceptacion_tienda --store petvet
--
-- 7. COSTO Y CANARIO
-- **15 requests por pasada** entre las dos (5 + 10), contra los 99-168 min que
-- ya dura la pasada y los 120 de `PASS_WINDOW`: no mueve la aguja. Ninguna
-- declara `Crawl-delay`, así que `rate_limit_rps = 0.5` (el default conservador
-- de las dos familias). `dandipet` sostiene el **canario exacto** (`X-WP-Total`
-- en el header); `petvet` no declara total y va con el estadístico.
--
-- Las llaves solo tienen efecto en la pasada SIGUIENTE.
-- =============================================================================

BEGIN;

INSERT INTO stores (slug, name, base_url, adapter, rate_limit_rps, is_active) VALUES
    ('dandipet', 'Dandi Pet', 'https://dandipet.cl',
     'scrapers.stores.woo_family:DandipetAdapter', 0.5, TRUE),
    ('petvet', 'PetVet', 'https://petvet.cl',
     'scrapers.stores.shopify_family:PetvetAdapter', 0.5, TRUE)
ON CONFLICT (slug) DO UPDATE
    SET name     = EXCLUDED.name,
        base_url = EXCLUDED.base_url,
        adapter  = EXCLUDED.adapter;
-- `publish_enabled` NO se toca acá: ver §6.

UPDATE stores SET publish_enabled = FALSE WHERE slug IN ('dandipet', 'petvet')
   AND publish_enabled IS DISTINCT FROM FALSE
   AND NOT EXISTS (SELECT 1 FROM deal_posts dp
                    JOIN deal_candidates dc ON dc.id = dp.candidate_id
                    JOIN listings l ON l.id = dc.listing_id
                   WHERE l.store_id = stores.id);
-- El `NOT EXISTS` es la guarda de la reejecución: si la tienda ya publicó, el
-- dueño la abrió a mano y esta migración no se la vuelve a cerrar.

-- Una llave por tienda: el catálogo entero. Ver §2.
INSERT INTO store_categories (store_id, category_id, store_key)
SELECT s.id, c.id, v.store_key
  FROM (VALUES
        ('dandipet', 'mascotas', '20'),    -- "todos los productos": 439 de 446
        ('petvet',   'mascotas', 'all')    -- colección `all`: 2.390 = 100%
       ) AS v(store_slug, category_slug, store_key)
  JOIN stores     s ON s.slug = v.store_slug
  JOIN categories c ON c.slug = v.category_slug
ON CONFLICT (store_id, category_id, store_key) DO NOTHING;

COMMIT;

-- Conexión 2026-11-10 → aceptación 2026-12-10. θ de `mascotas` = 0.250 heredado
-- y SIN CALIBRAR (migración 58 §1): ninguna de las dos sirve para fijarlo
-- midiendo, porque `petvet` declara "antes" en el 94,4% de su catálogo y
-- `dandipet` en el 12,8%.
