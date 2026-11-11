# Alltec: componentes, medición del 11 de noviembre de 2026

Fuente pública medida con el UA identificable del proyecto, sin navegador. La
conexión propuesta usa solamente tres hojas de navegación: `34-ssd`, `63-amd`
y `64-nvidia`. Las tres mapean a `tecno-componentes` ya existente. El JSON
temporal de la medición (`/tmp/ofertoon_alltec_componentes.json`) conserva los
68 HTML de tarjeta del primer barrido; los fixtures del contrato se recortaron
de allí.

| # | Pregunta | Evidencia y decisión |
|---|---|---|
| 1 | Plataforma | PrestaShop antiguo: `robots.txt` lo declara; las páginas tienen `.ajax_block_product`, `product-count` y `schema.org/Offer`. No es el mismo HTML que Todoclick. |
| 2 | Robots | `https://www.alltec.cl/robots.txt` responde 200; permite las tres rutas y `?p=2` para el UA del proyecto, sin `Crawl-delay` aplicable. Usar 0,5 rps conservador. |
| 3 | Acceso | La hoja `34-ssd` dio HTTP 200 en **4/4** intentos con `DEFAULT_USER_AGENT`, **4/4** con `BROWSER_USER_AGENT` y **4/4** con `BROWSER_HEADERS`. URL y contenido de catálogo conservados. Elegir el UA identificable. |
| 4 | Paginación | Cada hoja ocupa una página: 27/27, 19/19 y 22/22. `34-ssd?p=2` responde 200 pero **redirige** a la URL sin parámetro y repite 27/27. El adaptador debe detenerse al total declarado; una página extra duplicaría la muestra. Si una hoja crece más allá de una página, fallar explícitamente hasta medir la paginación real. |
| 5 | Orden | Dos recorridos completos de las tres hojas: **68/68 IDs únicos** en cada uno, mismo orden por hoja. |
| 6 | Total/canario | `product-count` declara «Mostrando 1 - 27 de 27», «1 - 19 de 19» y «1 - 22 de 22». Canario exacto por hoja; validar IDs únicos y cantidad contra el total. |
| 7 | GTIN | 0/68 tarjetas con `gtin`/`ean` en `itemprop`; revisadas las tres hojas, no solo la primera. Dos fichas de control tampoco publicaron GTIN estructurado. No inferirlo del nombre ni de la URL. |
| 8 | `price_normal` | 30/68 tarjetas tienen `.old-price`; conservar solo cuando sea mayor que el precio actual. No usarlo para la señal de descuento. |
| 9 | Stock | `schema.org/InStock` en 23 y `OutOfStock` en 45 tarjetas. Ficha disponible [SSD Teamgroup 2437](https://www.alltec.cl/ssd/2437-256gb-ssd-sata3-6gbs-teamgroup-cx2-t253x6256g0c101.html) tiene `InStock` y control de cantidad; ficha agotada [SSD Crucial 688](https://www.alltec.cl/ssd/688-240gb-ssd-crucial-bx500-ct240bx500ssd1.html) dice «Este producto ya no se encuentra disponible». El botón existe también en su HTML, por lo que no se usa como prueba de stock. |
| 10 | Centinelas | Los 68 tienen precio CLP, rango $27.900–$1.799.900, sin valor extremo ni patrón centinela observado. |
| 11 | Llaves | `34-ssd`, `63-amd`, `64-nvidia` son nodos de la navegación de categorías; son SSD, tarjetas de video AMD y tarjetas de video NVIDIA. Intersecciones de IDs reales: **0/3 pares**. No son vitrina de ofertas ni página editorial. Los padres `21-almacenamiento` y `55-tarjetas-de-video` están vacíos en esta medición; no se usan. |
| 12 | Costo | Tres GET por pasada, 365.896 y 366.242 bytes HTML descomprimidos en los dos recorridos, 68 listings (23 comprables). A 0,5 rps, el costo mínimo de rate limit es ~6 s. |

El total de cada hoja cabe en el tamaño por defecto (27/27 como máximo). Si el
catálogo crece o cambia el contador, la integración debe fallar en lugar de
declarar una cobertura parcial como completa. Primera ingesta real = fecha de
conexión; evaluación de aceptación 30 días después. Publicación inicial apagada.

## Otros candidatos del mismo triage

- **GlobalMac:** `robots.txt` confirma PrestaShop, pero los cuatro enlaces
  principales de navegación (`apple-chile`, `accesorios-mac-pc`,
  `hardware-mac-pc`, `accesorios-mac`) devolvieron 404 el 11-nov. El sitemap
  anunciado devuelve un índice cuyo único destino es `magomerlin.cl` y fecha
  2021. No hay llave fiable para conectar sin descubrir otra fuente.
- **Compuchile:** `robots.txt` y la portada dan 200, pero el sitio actual es
  WordPress de soporte informático, sin catálogo. El texto ofrece servicios,
  no productos; `/wp-json/wc/store/v1/products?per_page=1` y
  `/wp-json/wp/v2/product_cat?per_page=100` dan `rest_no_route` (404). La
  atribución histórica de PrestaShop ya no describe el sitio actual.
