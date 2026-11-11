# TecnoPlaza audio — investigación 2026-11-10

**Decisión:** preparar una sola llave, categoría WooCommerce 58, con filtro de
presentadores de diapositivas mal clasificados por la tienda. Mapa interno
`tecno-audio`. Migración 63 sin aplicar, pendiente de integrar la 62 que otro
worktree reservó para tiendas Jumpseller. Publicación inicial apagada.

## Las doce preguntas

1. **Plataforma y origen:** WooCommerce Store API pública en `https://tecnoplaza.cl/wp-json/wc/store/v1/products`. La categoría 58 se llama `Audio y Audífonos` en el endpoint de categorías; su ficha de producto usa el mismo dominio y respondió 200.
2. **Robots:** `https://tecnoplaza.cl/robots.txt` respondió 200 el 10-nov. El bloque aplicable al UA del proyecto permite la URL exacta del API y no declara `Crawl-delay` (`RobotFileParser`). No se usa una ruta de búsqueda prohibida.
3. **Acceso:** con `DEFAULT_USER_AGENT`, categorías, dos páginas de productos, página final vacía, consulta de stock y una ficha respondieron 200. El endpoint de categorías había dado `ReadTimeout` en dos corridas anteriores; este veredicto es del 10-nov y debe repetirse antes de despliegue.
4. **Paginación:** `per_page=100&page=N&category=58`: 100+54+0; la tercera página vacía con 200 termina el catálogo. El header `X-WP-Total` fue 154 en las tres páginas.
5. **Orden y repetición:** dos barridos completos del 10-nov devolvieron los mismos 154 IDs, en el mismo orden, sin duplicados. Se recorre toda la llave, no solo la primera página.
6. **Total:** 154 productos enumerados y 154 declarados. Los 154 tenían precio y `is_in_stock=true` al medir. El adaptador excluye cuatro presentadores, por lo que el máximo esperado inicial es 150 productos de audio; no se declara canario exacto de 150 porque el catálogo puede cambiar.
7. **Identidad:** 151 de 154 tienen `sku` de texto; ninguno produjo GTIN en el parser. Los 154 IDs de producto son únicos y la familia usa ese ID como `store_sku`, no el SKU libre. El parser encontró marca en 121; falta identidad cross-store donde no hay GTIN/modelo.
8. **Precio anterior:** los 154 precios API son enteros CLP (`currency_minor_unit=0`), máximo $715.329. El parser no encontró ningún `regular_price` mayor que el precio vigente en esta muestra; en cualquier caso ese campo solo es evidencia y el detector compara contra nuestro `p50_60d`.
9. **Stock:** `is_in_stock` existe en cada producto. La categoría 58 respondió `X-WP-Total: 0` y `[]` al pedir `stock_status[]=outofstock`; la misma consulta global también devolvió 0. No existe un agotado real accesible hoy para fixture. Se prueba la guarda con una copia sintética de un producto real marcada sin stock, identificada como sintética. Una desaparición posterior del listado no agrega un precio nuevo.
10. **Centinelas y unidad:** los 154 precios son CLP enteros y el mayor, $715.329, queda bajo el techo $100.000.000. Una ficha real respondió 200 y contenía el precio API. La familia descarta precio no entero, ausente o fuera de plausibilidad.
11. **Llaves, pureza y solapamiento:** solo categoría 58. Nueve de sus productos también figuran en `Gaming`, pero no se conecta esa otra llave: un solo recorrido evita observaciones dobles. La tienda clasificó **cuatro presentadores inalámbricos** como audio (IDs 620, 284, 283, 237); un filtro por el término estable `presentador` excluye esos cuatro. Las otras coincidencias fuera de una búsqueda textual simple eran audífonos con nombres en inglés o mal codificados. No hay subcategorías de 58 para separar limpiamente los presentadores.
12. **Costo y aceptación:** 3 requests (incluida página vacía), 431.911 bytes de JSON descomprimido por pasada, más hasta 150 escrituras. Frente al `PASS_WINDOW=120 min`, el costo incremental esperado es pequeño, pero los ciclos observados con Líder tuvieron llaves parciales y su margen es provisional. `publish_enabled=false`; la fecha de evaluación es **30 días después de la primera ingesta real**, no 30 días después de escribir el SQL.

La migración 63 no se aplica desde el worktree. La 62 de Jumpseller y la 63
deben integrarse en orden; cualquier despliegue requiere construir primero la
imagen que incluye el adaptador.
