# Volkanica vestuario y revalidación de Under Armour — 2026-11-10

**Decisión:** preparar Volkanica con la única llave `vestuario` en la categoría
interna `deporte-vestuario`. Preparar la migración 61 sin aplicarla; la tienda
nace con publicación apagada. Under Armour tiene fuente JSON comprobada, pero
permanece sin adaptador probado: el listado es accesible con los headers del
proyecto, mientras la ficha del producto elegido respondió 429 y no hubo un
control real de producto completamente agotado. No se declara prohibida.

## Las doce preguntas de Volkanica

1. **Plataforma y ruta:** Shopify. La [colección oficial de Vestuario](https://www.volkanica.cl/collections/vestuario) usa `collections/vestuario/products.json?limit=250&page=N`; es una categoría de navegación, no `sale` ni una vitrina de promociones.
2. **Robots:** `https://www.volkanica.cl/robots.txt` respondió 200 el 10-nov. El bloque aplicable a `User-agent: *` permite la ruta sencilla de la colección y no declara `Crawl-delay`. `RobotFileParser.can_fetch` confirmó la URL exacta. Se evitan filtros y ordenaciones que robots prohíbe.
3. **Acceso:** el 10-nov la misma página 1 dio 200 con `DEFAULT_USER_AGENT` y con `BROWSER_HEADERS_JSON`, 403 con `BROWSER_HEADERS` para HTML. Un user agent genérico anterior dio 429. Dos barridos completos con el UA real del proyecto devolvieron todas las páginas con 200. El 429 anterior no demuestra bloqueo ni límite de tasa.
4. **Paginación:** límite 250, página 1 = 250 productos, página 2 = 36, página 3 = `[]` con 200. La familia Shopify ya distingue una página 1 vacía (error) de la página final vacía.
5. **Orden y repetición:** dos barridos del 10-nov devolvieron exactamente los mismos 286 IDs en el mismo orden, sin IDs duplicados. Una relectura posterior mantuvo 286, aunque el tamaño de la primera respuesta cambió levemente; el canario de esta familia es estadístico, no un total declarado por Shopify.
6. **Cobertura y stock de productos:** 286 productos, 277 con al menos una variante disponible, 9 completamente agotados. Hay 2.349 variantes con ID único: 1.504 disponibles y 845 agotadas. La ficha del producto agotado de la muestra respondió 200 y mostró «agotado».
7. **Identidad:** cero `barcode` en 2.349 variantes; 2.345 `sku` de texto llenos. La familia usa el ID de variante como `store_sku` estable, no el SKU libre del vendedor; el nombre agrega talla/color y la URL lleva `?variant=<id>`. Ocho `vendor` distintos corresponden a marcas, incluidos Patagonia y La Sportiva. Sin GTIN no se promete cruce entre tiendas.
8. **Precio anterior:** 1.481 variantes tienen `compare_at_price` mayor al precio vigente. Ese número solo se conserva como evidencia. Una ficha disponible respondió 200 y su HTML contiene el precio de la variante del fixture. El descuento real seguirá siendo `1 − price_today / p50_60d` de nuestra serie.
9. **Stock y granularidad:** `variants[].available` distingue tallas; el fixture real contiene un producto con stock y otro con sus tres tallas agotadas. **174 de 286 productos** tienen precios distintos entre variantes, a menudo porque una talla agotada mantiene el precio normal mientras otra disponible está rebajada. Emitir una sola serie por producto haría saltar la baseline al cambiar la talla elegida. Por eso Volkanica usa el default de la familia: **una serie por variante**, a diferencia de Lippi. El parser del catálogo completo emitió 2.349 `RawProduct`, 1.504 disponibles y 845 agotados, con 2.349 SKU únicos.
10. **Centinelas y moneda:** todos los 2.349 precios se pudieron leer como CLP enteros; el máximo observado fue $649.000, bajo el techo $100.000.000. La familia descarta precios fraccionarios o inválidos.
11. **Llaves y categoría:** se conecta **solo `vestuario`**, sin solapamientos entre llaves. Los tipos de producto son Chaquetas 128, Pantalones 70, Poleras y camisas 62 y otras prendas 26. Doce títulos sin palabras del filtro simple siguen siendo ropa al revisar nombre y `product_type` (jeans, abrigo, petos, tricotas). Como Lippi, es vestuario outdoor y mapea a `deporte-vestuario`, con θ existente; por eso alimentará el tema **Deporte**, no el tema Vestuario.
12. **Costo y aceptación:** tres requests por pasada (incluida la página final vacía), 3.162.994 bytes de JSON descomprimido en el primer barrido; ~6 segundos a 0,5 rps más latencia y ~2.349 escrituras de listing, de las cuales 1.504 tendrían stock. Los ciclos del runner con Lider fueron ~68 min frente a `PASS_WINDOW=120 min`, pero incluían llaves parciales de otras tiendas; el margen es provisional. `publish_enabled=false` hasta evaluar 30 días después de la **primera ingesta real**, no de la fecha de este documento.

## Under Armour: re-medición sin promoción a tienda conectada

- `robots.txt` respondió 200, permitió la URL exacta de `collections/calzado/products.json` y no declaró `Crawl-delay` aplicable.
- Página 1: 200 y 250 productos con `DEFAULT_USER_AGENT` y `BROWSER_HEADERS_JSON`; 403 con `BROWSER_HEADERS` de HTML. Dos barridos completos con el UA del proyecto dieron 552 IDs idénticos, 250+250+52+0 páginas, 4.645.500 bytes por barrido. La medición previa de 555 difiere por cambios normales de catálogo entre horas.
- Los 552 productos tenían al menos una talla disponible; 6.372 variantes, 464 productos con algunas tallas agotadas, cero barcodes. El precio máximo observado fue $191.990. Una búsqueda de 12 páginas de `collections/all` no halló un producto totalmente agotado: la tienda parece ocultarlos de ese listado, como Lippi. Se puede probar la rama sin stock sintéticamente, pero no fingir un fixture real que hoy no existe.
- La ficha del primer producto de la colección respondió **429** con el UA del proyecto, aunque su JSON seguía en 200. No se repitió ni se cambió de identidad para sortearlo. Hasta verificar una URL de compra accesible y la política de stock, no se agrega esta tienda. Si entra, `calzado` iría a `deporte-calzado`; sus muchas tallas exigen medir primero la variación de precio antes de decidir la granularidad de la serie.

## Coordinación con Jumpseller

El agente 3 investiga `/api/mcp` de la plataforma para sus tiendas de mascotas.
Esta investigación no golpeó ningún host Jumpseller ni escribió una familia
compartida. El resultado de esa investigación se reutilizará si luego se abren
las candidatas de artesanía y hogar.

## Under Armour: revalidación del 11 de noviembre

**Estado: fuente comprobada para la colección JSON, sin adaptador probado.** La
primera página de `collections/calzado/products.json?limit=250&page=1` volvió a
responder **200 con 250 productos** usando `DEFAULT_USER_AGENT` y
`Accept-Language: es-CL,es;q=0.9`. El robots siguió en 200, permitió esa URL y
no declaró `Crawl-delay` aplicable. Los dos barridos completos del 10-nov siguen
siendo la prueba de cobertura y orden; esta revalidación no fue otro barrido.

La ficha oficial del producto `3027000-001-N11`, tanto en `/products/` como en
`/collections/calzado/products/`, quedó **429 con `DEFAULT_USER_AGENT`** en
intentos repetidos; la respuesta declaró `Retry-After: 60`. Con
`BROWSER_HEADERS` de HTML hubo **403** y una respuesta con parámetro de desafío
de Shopify. Con `BROWSER_HEADERS_JSON` hubo respuestas variables, entre **200
de 14.437 bytes** y **429**; no se confirmó que el 200 contuviera la ficha real
con precio y talla, así que no se cuenta como acceso de compra verificado. Una
repetición posterior de ambas identidades (`DEFAULT_USER_AGENT` y
`BROWSER_HEADERS_JSON`) dio **429/429**. La [ficha oficial](https://www.underarmour.cl/collections/calzado/products/zapatilla-hombre-ua-charged-surge-4-under-armour-3027000-001-n11)
existe para compradores, pero el adaptador HTTP del proyecto no accede a ella de
forma estable.

Se mantiene en la cola de investigación: la **fuente de precios y stock del
listado está comprobada**; falta validar una URL de compra accesible para el
proyecto y una política de stock que no anuncie una talla agotada. No se añade
migración ni se declara la tienda prohibida por un bloqueo de ficha fechado.

### Control con el cliente real, 11-nov (segunda sonda)

Se usó `HttpClient` del repo con `max_retries=0` para no confundir la respuesta
inicial con un reintento, 0,5 rps y `follow_redirects=True`. Su juego por defecto
incluyó `User-Agent: ... (+ofertascl-bot)`, `Accept-Language: es-CL,es;q=0.9`,
`Accept: */*`, `Accept-Encoding: gzip, deflate` y `Connection: keep-alive`.
La misma sesión HTTP solicitó primero el JSON de `calzado` y luego la ficha
oficial del primer producto del JSON:

| solicitud | headers adicionales | respuesta | contenido comprobado |
|---|---|---|---|
| `calzado/products.json?limit=250&page=1` | ninguno | 200, 250 productos | el primer `handle` coincide con la ficha probada |
| ficha de `3027000-001-N11` | ninguno | **429**, `Retry-After: 60` | 18 bytes, sin producto |
| la misma ficha | `BROWSER_HEADERS_JSON` completo de `scrapers/http.py` | 200 de 14.416 bytes una vez; **429** al repetir | el 200 no tenía `Product` JSON-LD; no prueba precio ni talla comprable |

`BROWSER_HEADERS_JSON` cambia simultáneamente a UA sin sufijo, `Accept:
application/json`, `Accept-Language: es-CL,es;q=0.9,en;q=0.8`, `Sec-Fetch-*`,
`Sec-Ch-Ua-*` y los demás headers de ese diccionario. No se atribuye el 200 a
uno solo de ellos. Una segunda respuesta 429 de 169 bytes traía
`TOO_MANY_REQUESTS`. **Estado: fuente comprobada (2/5)**; sigue sin adaptador
probado ni URL de compra verificada. El 200 corto no cambia el veredicto.
