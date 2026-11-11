# ASICS Chile, ropa deportiva VTEX — investigación 2026-11-10

**Decisión:** preparar una llave, `35` (Ropas), mapeada a
`deporte-vestuario`. Emitir una serie por `itemId` (talla), con publicación
inicial apagada. Migración 64 pendiente de integrar junto con la 62 reservada
en otro worktree. La evaluación de aceptación será 30 días después de la
primera ingesta real.

## Las doce preguntas

1. **Plataforma:** VTEX de verdad. `https://www.asics.cl/api/catalog_system/pub/category/tree/3` devolvió JSON con `Ropas` id 35 y sus nueve subcategorías. La API de productos devolvió la estructura VTEX `items`/`sellers`/`commertialOffer` y `Resources`. La tienda enlaza `https://www.asics.cl/ropas` en su propio árbol.
2. **Robots:** `https://www.asics.cl/robots.txt` respondió 200. `RobotFileParser` permite la URL exacta `products/search?fq=C:/35/&_from=0&_to=49` para el UA del proyecto y no encontró `Crawl-delay` aplicable. Se vuelve a revisar antes del despliegue.
3. **Acceso:** el `DEFAULT_USER_AGENT` recibió 429 en cuatro intentos de la misma URL del árbol. `BROWSER_USER_AGENT`, `BROWSER_HEADERS` y `BROWSER_HEADERS_JSON` recibieron 200 en cuatro intentos cada uno. Con `BROWSER_HEADERS_JSON`, las ocho páginas de los dos barridos de ropa respondieron 206/200, y una ficha y su `?skuId=` respondieron 200. No se reduce el ritmo para intentar curar un 429 causado por el UA.
4. **Paginación:** `_from` y `_to`, 50 productos por página; `35` dio 50+50+50+15, con 206 en las primeras tres páginas y 200 en la última. El `Resources` de la primera fue `0-49/165`.
5. **Orden:** dos recorridos completos de los cuatro rangos devolvieron los mismos 165 `productId` en el mismo orden, sin duplicados.
6. **Total:** 165 enumerados y 165 declarados por `Resources`. El canario de la familia compara productos enumerados, aunque el adaptador ASICS emitió 995 tallas con precio en una pasada real de `discover()`.
7. **GTIN:** los 1003 `items` de las cuatro páginas traían `ean` y `itemId` únicos. En el modo por talla, el EAN identifica la variante real; la marca es Asics en los 165 productos.
8. **Precio anterior:** `ListPrice` existe; en el parser usual, 98 de los 165 productos dieron un `price_normal` mayor que el precio efectivo. Ese dato se guarda solo como evidencia. El descuento real se calcula con nuestra propia mediana de precios observados.
9. **Stock:** cada talla trae `IsAvailable` y `AvailableQuantity`. Hubo 356 tallas disponibles y 647 agotadas, aunque los 165 productos tenían alguna talla disponible. La primera página ya ofreció 150 tallas disponibles y 152 agotadas; el fixture real incluye ambas. Una pasada real de `discover()` emitió 995 filas con precio: 354 disponibles y 641 agotadas. El parser por talla usa el stock de **esa talla**, no el agregado del producto.
10. **Centinelas:** 995 de 1003 tallas tenían precio positivo. Máximo observado en las cuatro páginas: $151.992 CLP, bajo el techo de $100.000.000. Las ocho tallas sin precio se omiten. La ficha real mostró el precio correspondiente en el HTML.
11. **Llave e identidad:** se conecta solo `35` (`Ropas`), una categoría de navegación propia; las 165 entradas son ropa deportiva (76 poleras, 34 chaquetas, 28 shorts, 9 calzas, 6 polerones, 5 petos, 5 pantalones y 2 faldas). No se conectan subcategorías del mismo árbol: solaparían productos. En 11 de 165 productos cambiaba el precio entre tallas, y en 647 tallas cambiaba la disponibilidad; una serie por producto mezclaría precios y stock distintos. La URL `?skuId=<itemId>` responde 200; [VTEX documenta ese parámetro para la talla elegida](https://developers.vtex.com/docs/troubleshooting/modal-layout-closes-when-i-click-a-sku).
12. **Costo:** cuatro requests y 8.535.958 bytes JSON descomprimidos por pasada; hasta 995 listings con precio, 356 de ellos comprables al medir. A 0,5 rps, el piso por ritmo es ~8 segundos, más latencia y persistencia. Es un incremento moderado frente a `PASS_WINDOW=120 min`, pero se verifica en la primera corrida real. `publish_enabled=false` hasta la aceptación 30 días después de esa corrida.

**Límite:** la medición de disponibilidad y precio es una foto del 10-nov; el
catálogo puede variar. Las dos pasadas idénticas descartan un problema de orden
durante la prueba, no garantizan estabilidad futura. La migración no se aplica
desde este worktree.
