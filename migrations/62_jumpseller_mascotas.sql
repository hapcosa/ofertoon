-- =============================================================================
-- MIGRATION 62 — las tres Jumpseller de mascotas, por su MCP server
-- =============================================================================
-- ⚠️ **ES LA 62 Y NO LA 61.** El prompt que encargó este trabajo decía que el
-- máximo global era 60 y que lo libre era el 61; el barrido de los ocho árboles
-- justo antes de escribir este archivo dio **61** (`60_casaroyal` y
-- `61_volkanica`, los dos del agente 2 y sin commitear). **Gana el barrido.**
-- Es la cuarta sesión seguida en que el número del prompt no es el correcto, y
-- por eso el barrido se hace al escribir y no al leer el prompt.
--
-- Depende de la **58** (crea la categoría `mascotas`): aplicada sola, los
-- `store_categories` de acá fallan porque el slug no existe.
--
-- 0. QUÉ CAMBIÓ RESPECTO A MI PROPIO VEREDICTO DEL 9-NOV
-- `INVESTIGACION_mascotas.md` §4 decía que Jumpseller **no valía la pena**, con
-- un cálculo de ~187 min para las tres. Ese cálculo estaba construido sobre un
-- `Crawl-delay: 60` que **no nos aplica**: el documento de candidatos lo leyó
-- buscando la directiva en todo el `robots.txt` en vez del bloque
-- `User-agent: *`, donde el 60 está bajo `SemrushBot`. Re-medido el 2026-11-10
-- volcando el robots completo de las tres: **el bloque que nos aplica no declara
-- ningún presupuesto**.
--
-- Y había una fuente que nadie había mirado: **el `robots.txt` anuncia un
-- endpoint MCP en su primera línea**.
--
--     # MCP endpoint: https://www.todoparasumascota.cl/api/mcp
--
-- Es un MCP server de storefront (`jumpseller_storefront 0.1.0`), JSON-RPC 2.0
-- sobre POST, **sin credenciales**, con siete herramientas. `/api/mcp` **no está
-- prohibido** por el robots: los `Disallow` de `/api/` son `analytics` y `cart`.
-- Si hubiera pedido token, acá se terminaba (regla 6 de §Investigación: se pide
-- acceso, no se evade).
--
-- **El costo real, medido**: `list_products` con `limit=100` recorre las tres en
-- **35 requests ≈ 70 segundos** a 0,5 rps. Contra los ~187 min que yo había
-- calculado, y contra los 120 de `PASS_WINDOW`.
--
--     tienda                    productos  filas  requests  seg  GTIN usable
--     www.biopetshop.cl             2.327   2.962       24   46,6        0,3%
--     www.todoparasumascota.cl        865     865        9   16,6       87,9%
--     lamascota.cl                    110     139        2    2,3       61,2%
--                                   -----   -----     ----  ----
--                                   3.302   3.966       35   66,3
--
-- Las **filas** son más que los productos porque las variantes se emiten aparte
-- (§3). Los segundos son **reloj de pared de una corrida real de `discover()`**,
-- no aritmética: **65,5 s para las tres**, que es **0,87%** de la pasada de hoy
-- (~125 min con 815 corridas) y queda lejísimos de `PASS_WINDOW = 2 h`. Se midió
-- con reloj porque Líder entró recortada justo por ese límite.
--
-- 1. 🟢 LO QUE ESTA FAMILIA APORTA Y NINGUNA OTRA: **GTIN**
-- `PLAN_EXPANSION.md` §1 pregunta 7 dice que el GTIN "es lo único que
-- desbloquearía el cross-store, que hoy da **cero mensajes**". Ninguna familia
-- del repo lo trae en esta vertical: Shopify 0 de 9.773 variantes
-- (Prat/Doite/Lippi) y 0 de 5.042 en las tres Shopify de mascotas; Woo, ningún
-- atributo de EAN.
--
-- ⚠️ **Hay que distinguir dos números, porque yo los confundí primero.** La
-- cobertura **cruda** del campo es 89,6% en `todoparasumascota` y 73,3% en
-- `lamascota`; el **GTIN usable** —lo que queda después de limpiar y validar,
-- medido sobre las filas que la familia emite— es lo que sirve. El header de
-- esta migración declara el **usable**.
--
-- ✅ **La brecha era un apóstrofo, y está despojado.** 313 de los 775 barcodes
-- de `todoparasumascota` venían como `'742832770620`, el prefijo con que una
-- planilla marca "tratá esto como texto". `normalize_gtin` los descartaba bien
-- —no puede saber que es un artefacto— y `barcode_limpio` los despoja en el
-- adaptador, que es donde va lo específico de una plataforma. **No toca la
-- identidad**: no cambia qué es un GTIN ni los largos aceptados.
-- Medido con el adaptador real, antes y después:
--
--     tienda                 filas   GTIN antes      GTIN ahora        Δ
--     todoparasumascota        865   448 (51,8%)     760 (87,9%)    +312
--     lamascota                139    79 (60,3%)      85 (61,2%)      +6*
--     biopetshop             2.962    10 ( 0,3%)      10 ( 0,3%)      +0
--
--     (*) el +6 de `lamascota` es movimiento de catálogo (131 → 139 filas), no
--     el despojo: sus barcodes no traen apóstrofo. El artefacto es de
--     `todoparasumascota`, no de la plataforma.
--
-- Quedan 15 descartados (1,9%): **11 con espacios internos**
-- (`'7 66501 00021 4'`, el EAN impreso con separadores de grupo) y 4 con largos
-- 7, 11 y 15. Los espacios **no se limpian**: es una transformación distinta que
-- en otra tienda podría unir dos números que no eran uno. Queda medido.
--
-- ⚠️ **Pero es por tienda y no por plataforma**: `biopetshop` trae 2 de 2.324
-- (0,1%). Y el campo viene sucio: largos 11, 12, 14 y 15, y al menos un barcode
-- que la tienda publica **con un apóstrofo adelante** (`'742832770620`).
-- `normalize_gtin` ya descarta lo que no es GTIN —acepta 12, 13 y 14 dígitos— y
-- recibe el `sku` como segundo argumento para atrapar a la tienda que rellena el
-- barcode con su SKU interno. **La familia expone el GTIN cuando está y no lo
-- inventa cuando no** (regla 6).
--
-- 🔴 **Y no se toca `catalog/identity.py` en este cambio.** Primero entran los
-- GTIN, después se mide si el cross-store aparece. Una cosa por vez.
--
-- 2. UNA LLAVE POR TIENDA — `all`, el catálogo entero
-- Mismo criterio que la 59 y por la misma razón medida: una petshop cross-lista
-- por **especie × tipo × marca** y ningún conjunto de hojas es disjunto.
-- `list_products` **sin** el argumento `category` devuelve el catálogo completo,
-- así que `store_key = 'all'` es trivialmente disjunta consigo misma y cubre el
-- 100%. Acá no pierde nada porque las tres rutean entero a `mascotas`: no hay
-- dos θ compitiendo por un SKU.
--
-- 3. UNA FILA POR VARIANTE CUANDO HAY VARIANTES, Y LO DECIDIÓ EL DATO
-- Las variantes del MCP traen **`price`, `stock_available`, `sku` y `barcode`
-- propios**, y de las 1.248 de `biopetshop` **378 (30,3%) tienen precio distinto
-- del producto**. No es el caso de Lippi —donde la variante es el talle y solo
-- 0,6% difería— sino el de Prat: acá la variante es el formato (el kilaje del
-- saco). Por eso la familia **no** tiene un flag `emitir_por_producto`: emite por
-- variante cuando hay variantes y por producto cuando no, que es lo que el dato
-- pide. 1.711 de 2.324 productos de `biopetshop` y **865 de 865** de
-- `todoparasumascota` no tienen variantes.
--
-- ⚠️ El `store_sku` de una variante lleva **prefijo `v`** porque los GID de
-- Jumpseller salen de dos secuencias distintas (`Product/` y `ProductVariant/`)
-- y un id de producto podría coincidir numéricamente con uno de variante — dos
-- listings peleándose la misma serie. Es una decisión de la familia, anotada en
-- su docstring.
--
-- 4. 🔴 EL STOCK SE LEE EN LA VARIANTE, NO EN EL PRODUCTO — Y ME EQUIVOQUÉ ANTES
-- Mirando solo el nivel de producto, los 105 de `lamascota` vienen con
-- `stock_available: true` y yo concluí que la tienda "no lista sus agotados,
-- patrón Urban Comercial". **Es falso.** La corrida real de `discover()` contra
-- el endpoint vivo —no el fixture, que pasaba en verde— dio **131 filas con 20
-- agotadas**: de sus 49 variantes, **20 están agotadas**.
--
-- El campo del producto se comporta como un **OR sobre las variantes**: no hay
-- ni un producto con todas sus variantes agotadas, así que ninguno puede decir
-- `false`. Con cero contraejemplos no se puede *probar* la regla de agregación,
-- pero sí lo que importa: **leer solo el nivel de producto marcaría 20 variantes
-- agotadas como disponibles** y el detector publicaría algo que no se puede
-- comprar. La familia lee la variante cuando hay variantes, y hay un test que lo
-- afirma (`test_el_stock_de_una_variante_no_lo_hereda_del_padre`).
--
-- ⚠️ Y la descripción de `list_products` dice "List *available* products", pero
-- ese "available" es **publicado**, no *con stock*: la prueba es que las otras
-- dos devuelven `false` por centenares (1.216 y 669). La herramienta no filtra.
--
-- Por eso las cuentas de abajo son de **filas emitidas** y no de productos:
-- `lamascota` son 82 filas de producto + 49 de variante = **131**.
--
-- 5. LAS DOCE PREGUNTAS: LO QUE ESTÁ Y LO QUE FALTA
-- Contestadas y medidas: plataforma real (1), robots y presupuesto (2), headers
-- (3 — pasa con `DEFAULT_USER_AGENT`), paginación y fin de catálogo (4),
-- **orden estable** (5: dos recorridos completos de cada tienda, cobertura
-- **1,0000**, cero duplicados y **el mismo orden**), GTIN (7), `price_normal`
-- (8: 0,1% / 62,9% / 25,7% ⇒ el θ no se fija midiendo acá), stock (9),
-- centinelas (10: máximos $99.000 / $300.000 / $109.990, **sin repdigits**),
-- llaves disjuntas (11) y costo (12).
-- ➖ **No declara el total de la categoría** (6), así que estas tres van con el
-- canario **estadístico** y no con el exacto.
--
-- 6. LAS TRES NACEN CON `publish_enabled = FALSE`
-- Ingesta desde el día uno, canal recién cuando el dueño las abra a mano
-- después de la aceptación. La columna queda **afuera del `ON CONFLICT DO
-- UPDATE`**, y el `UPDATE` de abajo no vuelve a cerrar una tienda que ya publicó.
--
-- Conectadas el **2026-11-10** → evaluar el **2026-12-10**:
--     python -m scripts.aceptacion_tienda --store biopetshop
--     python -m scripts.aceptacion_tienda --store todoparasumascota
--     python -m scripts.aceptacion_tienda --store lamascota
--
-- 7. 🔴 CONSTRUIR LA IMAGEN ANTES DE MIGRAR
-- `stores.adapter` nombra tres clases de un módulo **nuevo**
-- (`scrapers/stores/jumpseller_family.py`). Si la imagen no lo tiene,
-- `resolve_adapter` falla y las tres llaves quedan `failed` en cada pasada
-- (§Pasos 1.3 y 1.7). Verificado con caso de control: las tres resuelven, y una
-- clase inexistente del mismo módulo lanza `AttributeError`.
--
-- Las llaves solo tienen efecto en la pasada SIGUIENTE.
-- =============================================================================

BEGIN;

INSERT INTO stores (slug, name, base_url, adapter, rate_limit_rps, is_active) VALUES
    ('biopetshop', 'Bio Pet Shop', 'https://www.biopetshop.cl',
     'scrapers.stores.jumpseller_family:BiopetshopAdapter', 0.5, TRUE),
    ('todoparasumascota', 'Todo Para Su Mascota', 'https://www.todoparasumascota.cl',
     'scrapers.stores.jumpseller_family:TodoparasumascotaAdapter', 0.5, TRUE),
    ('lamascota', 'La Mascota', 'https://lamascota.cl',
     'scrapers.stores.jumpseller_family:LamascotaAdapter', 0.5, TRUE)
ON CONFLICT (slug) DO UPDATE
    SET name     = EXCLUDED.name,
        base_url = EXCLUDED.base_url,
        adapter  = EXCLUDED.adapter;
-- `publish_enabled` NO se toca acá: ver §6.

UPDATE stores SET publish_enabled = FALSE
 WHERE slug IN ('biopetshop', 'todoparasumascota', 'lamascota')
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
        ('biopetshop',        'mascotas', 'all'),   -- 2.324 productos, 24 requests
        ('todoparasumascota', 'mascotas', 'all'),   --   865 productos,  9 requests
        ('lamascota',         'mascotas', 'all')    --   105 productos,  2 requests
       ) AS v(store_slug, category_slug, store_key)
  JOIN stores     s ON s.slug = v.store_slug
  JOIN categories c ON c.slug = v.category_slug
ON CONFLICT (store_id, category_id, store_key) DO NOTHING;

COMMIT;

-- Conexión 2026-11-10 → aceptación 2026-12-10. θ de `mascotas` = 0.250 heredado
-- y SIN CALIBRAR (migración 58 §1): ninguna de las tres sirve para fijarlo
-- midiendo, porque declaran "antes" en 0,1%, 62,9% y 25,7% de su catálogo.
