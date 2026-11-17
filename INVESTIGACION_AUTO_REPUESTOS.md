# Investigación de auto-repuestos — Pardo Repuesto, 2026-11-11

**Estado verificado el 2026-11-17:** la migración 72 ya figura aplicada en
`schema_migrations`; `pardorepuesto` está activo con `publish_enabled=FALSE`,
pero aún no tiene corridas en `scrape_runs`. La primera ingesta real y la fecha
de evaluación siguen pendientes. La migración 71 de Autoplanet permanece fuera
de `main` por oscilación del surtido.

Fuente: `https://pardorepuesto.cl`, recorrida con `scrapers.http.HttpClient`
(User-Agent identificable del proyecto), sin `curl`. Estado: **fuente comprobada**;
la migración y el adaptador se preparan por separado y no se aplican desde este
worktree. Se eligió una tienda con catálogo reproducible antes de ampliar la
lista de candidatas.

## Las doce preguntas de la Fase 0

| # | Pregunta | Evidencia medida |
|---:|---|---|
| 1 | Plataforma | Shopify real: firma en HTML y `robots.txt`; `/collections.json` y `/collections/all/products.json` devuelven JSON de productos. No se infirió por la portada sola. |
| 2 | Robots y presupuesto | El bloque `User-agent: *` no declara `Crawl-delay` y no prohíbe `/collections/all/products.json`; prohíbe carrito, checkout, cuenta, filtros y otras rutas. Se usa 0,5 rps conservador de la familia. |
| 3 | Acceso y headers | Cuatro GET consecutivos de la página 1 con `HttpClient` y `DEFAULT_USER_AGENT` devolvieron 250 productos. Dos barridos completos también pasaron. Después de ~60 consultas exploratorias a este host, un GET de ficha recibió 429 incluso con un reintento; se detuvieron las sondas. Diez minutos después, un único GET de la página 1 a 0,2 rps respondió 200 y se guardó el fixture. No se atribuye el 429 a UA ni se baja el rps de producción a ciegas; cada pasada pediría solo 6 GET. |
| 4 | Paginación | `page=1..5` con `limit=250`: **250, 250, 250, 250, 222**. La página 6 devuelve `products: []`, final normal para `shopify_family`. |
| 5 | Orden | Dos recorridos completos dieron **1.222/1.222 IDs iguales en el mismo orden**, sin duplicados dentro de `all`. |
| 6 | Total declarado | `collections.json` lista 20 colecciones con `products_count`, pero no declara `all`. Los dos `sitemap_products_*.xml` contienen **1.222 fichas de producto** y una URL de portada extra; las 1.222 fichas coinciden exactamente con los 1.222 `handle` de `all`. El canario de la familia es estadístico, no se finge un total exacto por request. |
| 7 | GTIN/EAN | **0/1.222** variantes exponen `barcode` en el JSON. El campo `sku` del comerciante no se toma como GTIN; la identidad estable del listing es el `variant.id` Shopify. |
| 8 | Precio anterior | **922/1.222** variantes traen `compare_at_price > price`. Se conserva como `price_normal`, nunca como baseline del descuento. |
| 9 | Stock | `variants[].available` está en todas; **274/1.222** son `false` (22,4%). Entre los marcados agotados está el amortiguador Kia Rio JB a $48.293; entre los disponibles, el aceite Total Quartz a $75.894. Las fichas HTML del mismo storefront exponen esos mismos `variant.id` y precio; el estado se midió en el JSON. El fixture de contrato debe incluir ambos estados. |
| 10 | Centinelas | Máximo de precio declarado sobre las 1.222 variantes: **$536.605**; un registro trae precio 0 y el parser lo descarta, quedando **1.221 filas emitibles**. No hay un precio sobre el techo de plausibilidad en esta muestra. |
| 11 | Llaves y cobertura | Se eligió **una llave `all`**, disjunta consigo misma y que cubre **1.222/1.222 (100%)** de las fichas del sitemap. Las diez colecciones por tipo dan 717 filas pero solo 689 IDs únicos (28 duplicados) y **56,4%** del catálogo. El eje de vehículo cross-lista: `suspension` ∩ `toyota-hilux` = 4 IDs, `impacto` ∩ `mitsubishi-l200` = 9 y `puerta` ∩ `repuestos-navara-np300` = 9. Tres IDs compartidos entre `suspension` y `toyota-hilux` conservan exactamente el mismo `variant.id`, precio y handle. Es ID del repuesto, no de la combinación vehículo/repuesto. |
| 12 | Costo | Cinco páginas útiles suman **2.457.645 bytes** de JSON; la sexta es pequeña y vacía. Son **6 GET por pasada**, ~12 segundos a 0,5 rps más transferencia, **1.221 listings** emitidos. Los dos recorridos de investigación tardaron 18,4 s acumulados con el mismo `HttpClient` y llamadas adicionales aparte. Es marginal frente a la ventana de 120 minutos; la duración final de la pasada debe verificarse tras conectar. |

## Precio y alcance

El JSON y dos fichas HTML expresan el mismo `price` en `currencyCode: "CLP"`.
No aparece una condición de tarjeta propia en el listado. La URL pública y
`products.json` no incluyen sucursal ni vehículo, y el mismo repuesto visto
desde una colección de tipo y otra de vehículo conserva precio e ID. Esa es la
serie que se propone: precio público sin ubicación seleccionada. No hay
evidencia para afirmar que cada sucursal física tenga el mismo precio.

Los 1.222 productos son de la tienda de repuestos y accesorios de auto; se
rutean enteros a la categoría nueva `auto-repuestos`, con θ inicial **0.250 no
calibrado**, heredado de `ferre-herramientas`. La categoría se rutea al tema
existente `ferreteria`, sin crear otro `message_thread_id`. El tier `vip` tiene
ese tema cableado (`message_thread_id=20545`) y cuota 20 según la base de hoy.
El `min_history_days=10` es la misma concesión temporal que las categorías
existentes; se debe revertir junto con ellas cuando el servicio se ofrezca.
La ocupación observada del tema `ferreteria` del 4 al 11-nov fue
**3, 3, 3, 3, 3, 20, 6 y 2** posts por día local: siete de ocho días dejan
14–18 lugares de la cuota de 20; el 9-nov no dejó ninguno. Pardo todavía no
tiene serie ni candidatos aceptados, por lo que no hay un número medido de
desplazamiento futuro. Con tope por categoría y cuota ambos en 20, podría
ocupar hasta **20/20** lugares cuando madure; la competencia real se mide tras
la conexión, no se deduce de ese máximo.

`vendor` no es siempre marca: 1.073 productos dicen `Generico`/`GENERICO` y 97
dicen `PARDO REPUESTO LTDA`; esos dos valores se descartan como marca. Los otros
vendedores se conservan cuando representan una marca real. Los 1.222 productos
tienen una sola variante, por lo que el default de Shopify (una fila por
variante) produce una serie por repuesto sin multiplicar tallas ni formatos.

## Decisión de llave y límite de acceso

Se descartan las colecciones por vehículo porque cross-listan repuestos; se
descartan las colecciones por tipo porque cubren solo 56,4% y también se solapan
entre sí. `all` es catálogo, no vitrina: coincide con las 1.222 fichas del
sitemap y se sostuvo en dos recorridos completos. Un único `store_key` evita
que el mismo SKU entre varias veces o cambie de categoría interna por orden de
llaves.

El 429 llegó después de muchos probes en pocos minutos, no durante los dos
recorridos completos. Tras una pausa de diez minutos, una única consulta para
recortar el fixture volvió a responder 200. La configuración de producción
requiere solo seis requests por pasada; aun así, el primer ciclo real debe
verificarse en `scrape_runs` antes de atribuir cualquier fallo a una causa.

La fecha de conexión será la **primera ingesta real**, no la fecha de este
documento. La evaluación con `scripts.aceptacion_tienda --store pardorepuesto`
corresponde 30 días después de esa primera ingesta. La publicación nace apagada.
