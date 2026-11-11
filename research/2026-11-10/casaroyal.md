# Casa Royal — almacenamiento VTEX, 2026-11-10

**Estado:** adaptador y migración 60 preparados en `feat/tiendas-bloqueadas`, sin
aplicar. La 57 canónica se integró desde `main` y sus checksums, junto con las
58 migraciones aplicadas en producción, se verificaron sin diferencias el
10-nov. La 58 (tema mascotas) y la 59 (tiendas mascotas) ya estaban aplicadas
entonces. La 60 sigue pendiente de despliegue con una imagen que incluya el
adaptador. Publicación inicial apagada; la evaluación de aceptación ocurre 30
días después de la primera ingesta real.

## Las doce preguntas

1. **Plataforma:** VTEX, API pública `GET /api/catalog_system/pub/products/search?fq=C:/3/27/&_from=0&_to=49` en `https://www.casaroyal.cl`. El árbol de categorías también responde 200.
2. **Robots:** `https://www.casaroyal.cl/robots.txt` respondió 200 el 9-nov. No prohíbe esa ruta API ni declara `Crawl-delay`. Se vuelve a comprobar antes de desplegar.
3. **Acceso:** la API devolvió 206 `Partial Content` con el user agent normal del proyecto. La familia VTEX ya interpreta 206 y el header `Resources`. Revalidación de una ficha de la llave el 10-nov: 206, `Resources: 0-0/176`.
4. **Paginación:** `_from`/`_to`, hasta 50 por respuesta. Cuatro rangos cubren 176 productos; el total sale de `Resources`. No hay offset profundo ni página repetida en esta llave.
5. **Orden:** dos barridos completos del 9-nov devolvieron los mismos 176 `productId`, sin duplicados. La familia deduplica por `store_sku` y compara el total enumerado contra el declarado.
6. **Total:** 176 productos en `3/27` Almacenamiento; 101 con stock y 75 agotados en la medición del 9-nov. El control real del 10-nov incluye uno con stock (`productId` 111680) y otro agotado (114287). El runner exige `enumerados/declarados` coherentes.
7. **GTIN e identidad:** cero `ean` llenos en los 176 ítems; los 176 tienen `productReference`. La familia guarda `itemId` como SKU de tienda y `productReference` como modelo. No se promete comparación entre tiendas si falta marca o modelo utilizable.
8. **Precio anterior:** 170 de 176 muestran `ListPrice > Price`. `ListPrice` solo queda como evidencia; el descuento real usa nuestra mediana `p50_60d` de precios observados.
9. **Stock:** VTEX publica `IsAvailable` y `AvailableQuantity` por ítem. El fixture trae un artículo agotado con precio ($449.990) y otro disponible ($129.990); el parser los distingue. El detector no publica agotados.
10. **Centinelas:** máximo observado en la llave $1.499.990, debajo del techo de plausibilidad de $100.000.000. Los precios entran como CLP entero; la familia descarta precio ausente o inválido.
11. **Llaves y solapamiento:** se conecta **solo `3/27`**. `3/28` Redes tiene 73 productos y dos IDs coincidentes con `3/27`; se excluye para evitar doble categoría. `7/53` Mascotas tiene 11 productos y corresponde al trabajo de mascotas. `3/27` mapea a `tecno-componentes`, como Almacenamiento de Falabella.
12. **Costo:** cuatro requests, 2.735.793 bytes de JSON descomprimido por pasada; ~8 segundos a 0,5 rps, más latencia. Los dos ciclos de producción ya medidos con Lider fueron 67:53 y 67:23 frente a `PASS_WINDOW = 120 min`. Tuvieron 8 y 10 llaves `partial` de otras tiendas, principalmente canarios de Andesgear y cuatro llaves vacías de Lippi el 10-nov; por eso el margen es provisional. Una llave pequeña cabe probablemente, pero no se infiere un costo marginal exacto hasta su primera pasada.

## Otras candidatas: mediciones iniciales del 9–10 de noviembre

Los párrafos siguientes conservan la primera medición. La revalidación posterior
preparó Volkanica (migración 61) y TecnoPlaza (63); Under Armour sigue en
investigación porque su ficha respondió 429 aun cuando el listado fue accesible.
Ver [Volkanica y Under Armour](volkanica_y_underarmour.md),
[TecnoPlaza](tecnoplaza.md) y el estado actual en [`TIENDAS.md`](../../TIENDAS.md).

- **Under Armour, calzado deportivo:** Shopify, colección `calzado` con 555 productos y 6.417 variantes; tres páginas con productos y una vacía, 4.674.329 bytes descomprimidos. Dos barridos del 9-nov dieron los mismos 555 IDs. Todas las fichas de la colección tenían al menos una variante comprable; 468 tenían algunas tallas agotadas. Habría que emitir **una serie por producto** y mapear a `deporte-calzado`, que ya existe. El 10-nov el primer request de revalidación respondió **429**, así que no se prepara su migración hasta comprobar acceso estable. Robots permitía `/collections/` el 9-nov.
- **Stanley 1913, recipientes y termos:** Shopify, `collections/all` tenía 308 IDs en dos barridos del 9-nov, 250+58 y página final vacía; ~1.224.355 bytes descomprimidos. 12–13 productos agotados según el momento. Hay 306 SKU llenos, cero barcodes. Un PDP agotado respondió 200 y mostraba «agotado». Es una buena vertical para Hogar, pero requiere categoría y θ inicial explícitamente **no calibrado**; no se conecta sin esa decisión de producto.
- **TecnoPlaza, audio:** WooCommerce, categoría 58 con 154 IDs en dos barridos del 9-nov; 2 páginas, 447.009 bytes, 151 SKU llenos, todos con stock entonces. El catálogo global marcaba 512 productos. La categoría llamada `Celulares` incluye accesorios y no se mapea por nombre. Falta control real de agotado en la llave y repetir accesibilidad estable tras timeouts anteriores.
- **Volkanica, vestuario:** el sitio oficial enlaza `https://www.volkanica.cl/collections/vestuario`; `robots.txt` respondió 200 el 10-nov y no prohíbe esa ruta ni declara `Crawl-delay` para `User-agent: *`. Sin embargo, el primer request a `collections/vestuario/products.json?limit=250&page=1` respondió **429** el 10-nov; no se reintentó ni se conectó. Su nombre de colección no basta para afirmar cobertura o stock.

## Verticales nuevas elegidas para investigar

1. **Utensilios y recipientes de hogar:** Stanley ofrece artículos físicos con IDs y precios comparables; Hogar publicaba 6/20 el 9-nov. Requiere categoría y θ no calibrado antes de conexión.
2. **Juguetes y coleccionables:** Space Store ya tiene una colección `funko-pop` de 266 IDs medida en la investigación de la migración 56. Es SKU físico estable y podría alimentar Hogar si se crea una categoría correcta; falta medir el comportamiento de stock y decidir el tema, por eso no se añade todavía.
3. **Equipo de ejercicio:** Sparta ya tiene 39 SKU de máquinas en `deporte-equipamiento`. La identidad y precio se pueden seguir, pero Deporte estaba casi lleno (18/20 el 9-nov), por lo que ampliar esa vertical tiene menor prioridad que Hogar.

No se propone servicio clínico, óptica a medida ni entrada de evento: no mantienen
una identidad de SKU y precio comparable durante la ventana de 60 días.
