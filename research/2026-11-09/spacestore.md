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
Los otros seis son sets de regalo sin prenda identificada; sus PDPs devolvieron
429 al intentar comprobar su contenido, incluso con pausas de 2 s. Se detuvo
la prueba y el adaptador los excluye por título. El filtro protege la categoría
si llegan más sets ambiguos; no se interpreta el 429 como bloqueo permanente.
La muestra elegible tiene 626 productos y 691 variantes, 24 variantes agotadas
en 24 productos mixtos, ninguno totalmente agotado. No hay barcode en las 697
variantes originales. El `vendor` es `Space Store` en todas las filas y no se
usa como marca.

Cuatro productos tienen precios distintos entre talles; en dos de ellos el
talle más barato está agotado. `shopify_family._elegir_variante` usa el talle
**disponible** más barato, y el fixture prueba $18.990 frente a $17.990
agotado. Se emite una serie por producto. El rango elegible es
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
