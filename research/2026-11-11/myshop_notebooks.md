# MyShop — notebooks, 11 de noviembre de 2026

Estado: **fuente comprobada**. Medición directa con `httpx`, `selectolax` y los
headers de `scrapers/http.py`, sin navegador. Llave propuesta:
`portabilidad-notebooks` → `tecno-notebooks`.

| # | Pregunta | Medición |
|---|---|---|
| 1 | Plataforma | HTML de catálogo renderizado por el servidor y JS propio `sphinxTienda-*.js`/`siteApp-*.js`. No hay firma Next, Nuxt, Woo, Shopify, VTEX ni Magento en la portada. Parser propio de tarjetas `.page_producto .single_product`. |
| 2 | Robots | `https://myshop.cl/robots.txt` dio 200; permite `/portabilidad-notebooks?page=N` y las dos fichas probadas. Sin `Crawl-delay` aplicable al UA del proyecto. Ritmo conservador: 0,5 rps. |
| 3 | Headers | En la misma página 1, cuatro intentos por variante: `DEFAULT_USER_AGENT` 4/4 HTTP 200 con 12 tarjetas; `BROWSER_USER_AGENT` 4/4; `BROWSER_HEADERS` 4/4. Sin redirección. Se elige el UA identificable. |
| 4 | Paginación | `?page=1..5`, doce tarjetas por página. `?page=6` devuelve HTTP 200 y cero tarjetas. Los cinco enlaces conservan el parámetro. El total permite cortar sin pedir la página vacía. |
| 5 | Orden | Dos barridos completos de cinco páginas: 60 SKU únicos cada uno, mismo conjunto y mismo orden. Orden predeterminado `Precio menor a mayor`. |
| 6 | Total | `.mys-listado__count` dice `Mostrando 1–12 de 60 productos` en la primera página; las cinco declararon 60. Canario exacto viable para la llave. |
| 7 | GTIN | 0/60 tarjetas exponen EAN/GTIN; solo SKU interno. Dos fichas (disponible y agotado) tampoco mostraron un EAN/GTIN identificable. No inferir GTIN del SKU. |
| 8 | Antes tachado | 25/60 tarjetas tienen `.old_price` mayor que el efectivo. Se guarda como evidencia, nunca alimenta el detector. |
| 9 | Stock | 59/60 tarjetas muestran unidades positivas; una, SKU 44420, muestra `0 disponibles`. Su ficha informa Internet 0 y Providencia 0. La disponible SKU 46762 muestra 10 en listado y 6+4 en ficha. La señal del listado coincide con existencias reales en ambos controles. |
| 10 | Centinelas | Las 60 tarjetas tenían precio positivo entero en CLP; máximo $9.592.898, bajo $100.000.000. |
| 11 | Llaves | Una sola llave del árbol principal `Portabilidad → Notebooks`; 60/60 nombres incluyen «Notebook». Es un catálogo con agotados, no una vitrina filtrada por stock. Sin otras llaves, no hay solapamiento interno. |
| 12 | Costo | Cinco requests, 989.193 bytes HTML descomprimidos (~0,99 MB) y hasta 60 listings por pasada. |

**Precio pagable.** Las 60 tarjetas marcan el precio principal como
`Transferencia / Efectivo` y muestran otro precio mayor para otros medios. La
ficha lo confirma como `Efectivo o Transferencia`. El efectivo está disponible
para cualquiera, por lo que el precio principal es `price_effective` con
`price_condition` explícita. El precio de otros medios no es `price_card`, que
representa un descuento con tarjeta propia. Tres nombres dicen
«REACONDICIONADO» u «Open Box»; se dejan identificables en el nombre para que
opere la guarda existente del detector.

**Límite.** Solo se midió la sección notebooks, no el catálogo completo de la
tienda. La fecha de conexión será la primera ingesta real; evaluar 30 días
después, con publicación inicialmente apagada.
