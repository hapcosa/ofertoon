# Space Store — primera tajada de calcetines lista para revisión

**Medición: 2026-11-09 14:01–14:03 UTC.** Fuente oficial:
`https://spacestore.cl/collections/{handle}/products.json?limit=250&page=N`, con
TLS verificado y `DEFAULT_USER_AGENT` identificable del proyecto. `robots.txt`
respondió 200, permite `/`, no declara `Crawl-delay` y no prohíbe las tres rutas
medidas. Se esperaron al menos 2 s entre solicitudes. El `www` y el endpoint
raíz no sirven como juicio sobre estas rutas del ápex. Los resúmenes y los IDs
medidos están junto a esta nota; el contrato de stock está en
`tests/fixtures/spacestore_catalog.json`.

| Llave completa | IDs únicos | Variantes | Requests | JSON decodificado | Rango CLP | Agotados completos |
|---|---:|---:|---:|---:|---:|---:|
| `tazones` | 387 | 405 | 3 | 849.363 B | 18.990–145.990 | 0 |
| `funko-pop` | 266 | 266 | 3 | 526.288 B | 33.990–132.990 | 8 |
| `calcetines` | 632 | 697 | 4 | 1.528.449 B | 14.990–275.990 | 0 |

Las tres colecciones tienen **1.285 IDs únicos** y **cero intersecciones**.
Frente al 7-nov: `tazones` 386→387, 384 comunes (Jaccard 0,9871);
`funko-pop` 266→266, todos comunes; `calcetines` 639→632, los 632 actuales
ya estaban (Jaccard 0,9890). Cada llave terminó en página vacía. `all` alcanza
el tope Shopify de 25.000 y el sitemap enumera 59.650 URLs de producto: estas
tres llaves son una tajada, no cobertura total.

## Decisión de conexión

La migración 56 conecta **solo `calcetines` → `ropa-accesorios`**. En sus 632
productos, 626 títulos identifican calcetines, calcetas, medias o soquetes.
Los otros seis son sets de regalo cuyo título omite la prenda. Sus PDPs
devolvieron 429 con pausas de 2 s, pero el `body_html` de las páginas 1 y 2
del mismo JSON de colección respondió 200 y confirma calcetines en los seis.
Se emite la colección completa: 632 productos y 697 variantes, 24 variantes
agotadas en 24 productos mixtos, ninguno totalmente agotado. No hay barcode
en las 697 variantes. El `vendor` es `Space Store` en todas las filas y no
se usa como marca.

Cuatro productos tienen precios distintos entre talles; en dos de ellos el
talle más barato está agotado. `shopify_family._elegir_variante` usa el talle
**disponible** más barato, y el fixture prueba $18.990 frente a $17.990
agotado. Se emite una serie por producto. El rango de la colección es
$14.990–$275.990; no se observaron centinelas. Diez variantes de la colección
traen `compare_at_price`, todas mayores que `price`: `price_normal` conserva
ese dato declarado, pero la oferta se calcula contra la serie propia de 60
días. No hay tarjeta de tienda ni GTIN.

El control negativo de stock es un producto de la **misma tienda** que sí
permanece en su colección: `Funko Pop! Marvel Duende Verde Navideño`, ID
8452447993922, aparece en `funko-pop/products.json` con
`variants.available=false`. Su ficha pública respondió 200 y mostró botón
**Agotado deshabilitado** y `OutOfStock`. El parser lo emite con
`in_stock=false` en el contrato. En `calcetines` no hubo un agotado completo;
el control demuestra la semántica del campo en la tienda, no afirma que la
colección conectada contenga uno hoy.

`tazones` y `funko-pop` requieren categorías internas nuevas con umbrales
apropiados; no se asignan a electrodomésticos ni a vestuario. El alcance de
la migración deja esas dos llaves fuera. La 56 suma **una llave, 4 requests,
1,53 MB y ~8 s** a 0,5 rps; el presupuesto previo era una proyección de 110
min sobre `PASS_WINDOW` de 120 min, por lo que hay que medir la primera pasada
real antes de ampliar la tienda. `publish_enabled=false` permite acumular 30
días observados antes de evaluar publicación. La 54 ya estaba aplicada cuando
se consultó `schema_migrations` a las 13:57 UTC; la 56 no se aplicó.

## Reproducción

Desde este worktree, para repetir métricas e IDs de cada llave:

```bash
PYTHONPATH=. /home/donaldchavez/servicios/ofertoon/.venv/bin/python research/2026-11-07/shopify_audit.py collection https://spacestore.cl calcetines --max-pages 20
PYTHONPATH=. /home/donaldchavez/servicios/ofertoon/.venv/bin/python research/2026-11-07/shopify_audit.py collection https://spacestore.cl tazones --max-pages 20
PYTHONPATH=. /home/donaldchavez/servicios/ofertoon/.venv/bin/python research/2026-11-07/shopify_audit.py collection https://spacestore.cl funko-pop --max-pages 20
PYTHONPATH=. /home/donaldchavez/servicios/ofertoon/.venv/bin/python research/2026-11-07/compare_ids.py research/2026-11-09/spacestore_tazones_ids.json research/2026-11-09/spacestore_funko-pop_ids.json research/2026-11-09/spacestore_calcetines_ids.json
```

Verificar el control de stock en la ficha
`https://spacestore.cl/collections/funko-pop/products/funko-pop-marvel-duende-verde-navideno`
solo si el servidor vuelve a aceptar consultas; las seis fichas ambiguas
respondieron 429 al final de la medición y no justifican reintentos ahora.

## Revisión del 2026-11-09 — seis sets y presupuesto

Las fichas individuales de seis sets dieron 429, sin más intentos. Se revisó
el `body_html` en `products.json`: las páginas 1 y 2 dieron 200 con el
User-Agent identificable y TLS verificado. Los seis contienen calcetines:

| ID | Página | Contenido identificado |
|---|---:|---|
| 8452754178114 | 1 | Tres pares Star Wars y un pin. |
| 8452749885506 | 1 | Calcetines R2-D2 y un pin. |
| 8452746674242 | 1 | Calcetines multicolores Star Wars y un pin. |
| 8452554358850 | 2 | Calcetines Black Panther y un pin. |
| 8452554260546 | 2 | Calcetines Doctor Strange y un pin. |
| 8452370989122 | 2 | Tres pares Mickey Mouse y un pin. |

Reproducir con
`PYTHONPATH=. python research/2026-11-09/spacestore_descriptions.py`.
El 429 de PDP no impidió comprobar la taxonomía en el catálogo; se quitó
el filtro por título que dejaba fuera seis productos válidos.

La tajada conectable es de **632 productos**, comparada con las
59.650 entradas de producto del sitemap medido el 7-nov. El cociente (~1,1%)
es una referencia de escala, **no una cobertura exacta**: el sitemap no
resuelve la pertenencia a la taxonomía interna ni garantiza una serie con
precio y stock para cada entrada. `tazones` y `funko-pop` siguen fuera de la
migración 56 por categoría, aunque sus 653 IDs se hayan medido.

El costo marginal de la 56 es pequeño, pero el margen de pasada no está
garantizado. La consulta read-only de `scrape_runs` encontró una pasada
degradada de **167,8 min el 7-nov**, por encima de `PASS_WINDOW=120 min`, y
una pasada completa de **99,3 min el 9-nov** tras un intento interrumpido.
La 54 (ABC/Tricot) se aplicó después de esa última pasada, por lo que todavía
no hay duración real del conjunto 54+56. Detalle y efecto sobre el ancla en
[`pass_window.md`](pass_window.md). La proyección anterior de 110 min no
sustituye esas mediciones.

---

## ⚠️ Los 632 no están en el header de la migración 56, y no pueden estar

La 56 se aplicó en producción el **2026-11-09 15:32:46** con el header que
decía 626 productos y seis sets excluidos. Después se midió que los seis sets
**sí** contienen calcetines —sus `body_html` de la colección, consultados en dos
páginas que respondieron 200— y el adaptador pasó a emitir **632**.

Ese cambio es del **adaptador**, no de la migración: la llave es la misma
(`calcetines` → `ropa-accesorios`) y el SQL no cambió ni una línea. Pero el
header sí se había reescrito, y **`migrate.py` calcula el checksum sobre el
archivo completo, comentarios incluidos**, así que la 56 quedó en
`checksum_mismatch` contra la versión aplicada y eso bloquea **toda** aplicación
posterior — no solo la suya.

Por eso el archivo se restauró byte a byte a la versión aplicada y los números
corregidos viven acá:

    productos emitidos      632  (el header dice 626)
    variantes               697  (el header dice 691)
    los seis sets           SÍ son calcetines, confirmado por `body_html`
    observaciones/pasada    hasta 632

Y el presupuesto, que es lo que el header alcanzó a agregar y también vale:
`PASS_WINDOW = 120 min`; una pasada degradada del 7-nov duró **167,8 min** y una
completa de 802 llaves el 9-nov duró **99,3 min**, pero la 54 de ABC/Tricot se
aplicó después, así que **no hay medición de una pasada con 54 + 56 adentro**.
Ver `pass_window.md` antes de ampliar la tajada.

**La regla, que no es obvia**: una migración aplicada está congelada **entera**,
no solo su SQL. Corregir un comentario cuesta lo mismo que corregir una tabla.
