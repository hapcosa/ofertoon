# Madera Garage — catálogo de ferretería, 11 de noviembre de 2026

Estado de partida: **fuente comprobada**. Se consumió el MCP público de
Jumpseller con el UA del proyecto y el parser de la familia corregido en
`feat/mercadopago` (`f9d9408`, apóstrofo en barcode). No se editó la familia.

| # | Pregunta | Medición |
|---|---|---|
| 1 | Plataforma | El propio `robots.txt` anuncia `https://www.maderagarage.cl/api/mcp`; `tools/call` a `list_products` devolvió JSON-RPC de Jumpseller. El schema de la familia se documenta en `research/2026-11-10/MCP_JUMPSELLER.md`. |
| 2 | Robots | Host sin `www.` responde 301; en `www.`, robots HTTP 200 y permite `/api/mcp` al UA del proyecto. El bloque aplicable no declara `Crawl-delay`; 0,5 rps conservador. |
| 3 | Headers | Cuatro POST de página 1, `limit=1`, con cada variante: `DEFAULT_USER_AGENT` 4/4 HTTP 200 con producto, `BROWSER_USER_AGENT` 4/4 y `BROWSER_HEADERS` 4/4. Se elige el UA identificable. |
| 4 | Paginación | `list_products(page=1, limit=100)` devuelve 87 productos; página 2 devuelve lista vacía HTTP 200. La familia corta en la primera página incompleta. |
| 5 | Orden | Dos barridos completos de 87 ID cada uno: 87 únicos y exactamente el mismo orden. |
| 6 | Total | La respuesta es una lista de productos sin total declarado; canario estadístico, no exacto. |
| 7 | GTIN | 57/122 filas emitidas tienen barcode crudo, pero solo 8/122 GTIN usable con `barcode_limpio` + `normalize_gtin`. Ninguno de esos 57 trae apóstrofo ni espacios internos; el parser corregido preserva el resultado. |
| 8 | Antes tachado | 52/122 filas tienen `price_normal` válido mayor que el efectivo; se guarda solo como evidencia. |
| 9 | Stock | 52/122 filas agotadas. Nueve productos tienen 44 variantes; en tres, el padre dice `stock_available=true` pero alguna variante dice `false`. La familia usa el stock de cada variante. Ficha agotada «Set prensas esquina (4 un)» HTTP 200 sin botón de agregar al carro; ficha disponible «Soldadura Flux Core 0.8mm» HTTP 200 con botón y `Stock: 1`. |
| 10 | Centinelas | Máximo precio efectivo $84.900 sobre las 122 filas; ningún valor fuera del techo global. |
| 11 | Llaves | `all` devuelve el catálogo completo de 87 productos. La navegación incluye categorías cruzadas como «Ofertas GARAGE», «Garage Pro» y «Prensas»; una sola llave evita doble peso. El surtido es herramientas, insumos y protección para taller/carpintería, apto para `ferre-herramientas`. |
| 12 | Costo | Un POST de 195.239 bytes JSON por pasada, 87 productos y 122 listings; 0,6–1,3 s de respuesta en los dos barridos. |

Ocho de los nueve productos con variantes tienen precios distintos del padre.
Se emite por variante para no mezclar formatos o tamaños en la misma serie. La
fecha de conexión será la primera ingesta real; evaluar 30 días después con
publicación inicialmente apagada.
