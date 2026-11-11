# BIP: hoja de notebooks, medición del 11 de noviembre de 2026

Fuente: `https://bip.cl/categoria/932`, nodo «Notebooks» de la navegación
propia. Medida con el cliente HTTP y los UA del proyecto; sin navegador ni API
privada. La muestra temporal de las 66 tarjetas del primer barrido está en
`/tmp/ofertoon_bip_notebooks.json`; el contrato conserva tarjetas reales
recortadas en `tests/fixtures/`.

| # | Pregunta | Respuesta medida |
|---|---|---|
| 1 | Plataforma | HTML público servido por una aplicación PHP propia; la paginación usa `data-ci-pagination-page` de estilo CodeIgniter. La página no tiene firmas de Shopify, PrestaShop, VTEX, Magento, Spree, WooCommerce ni Next.js. La fuente usada es el grid HTML, no una API inferida. |
| 2 | Robots | `https://www.bip.cl/robots.txt` responde 200 con `User-agent: *`, `Allow: /`, sitemap y ningún `Crawl-delay` aplicable. Se usa 0,5 rps conservador. |
| 3 | Acceso | La misma primera página dio 200 y 20 tarjetas en **4/4** intentos con `DEFAULT_USER_AGENT`, **4/4** con `BROWSER_USER_AGENT` y **4/4** con `BROWSER_HEADERS`, sin redirección a otra página. Se usa el UA identificable. |
| 4 | Paginación | URLs de offset: `/categoria/932`, `/20`, `/40`, `/60`. Son 20+20+20+6 tarjetas. El enlace `rel=next` apunta al offset siguiente y desaparece en `/60`. `/80` devuelve 200 con cero tarjetas: no se debe pedir para decidir el fin. El adaptador valida el offset y sigue solo el enlace de la página actual. |
| 5 | Orden | Dos recorridos completos, el mismo día: 66/66 IDs únicos, orden idéntico. 4 páginas en cada uno. |
| 6 | Total/canario | No hay total independiente declarado en el HTML; el total 66 se infiere al recorrer hasta que falta `rel=next`. Por eso el canario es **estadístico**, nunca exacto. Un ID repetido o una página vacía antes del final debe fallar. |
| 7 | GTIN | 0/66 tarjetas con `gtin` o `ean` estructurado en cuatro páginas. Las fichas de control tampoco publicaron esos campos. El número final `_NNNNN` de cada URL es ID de BIP, no GTIN. |
| 8 | `price_normal` | 0/66 tarjetas con precio anterior; no se crea uno a partir de «Otros Medio Pago», que es un medio de pago diferente, no un precio tachado. La categoría interna `tecno-notebooks` y θ existentes se heredan sin alteración. |
| 9 | Stock | Las 66 tarjetas actuales dicen «Disponible». La ficha del [SKU 36508](https://bip.cl/notebook-expertbook-b1-i71355u-16gb-1tb-ssd-14-fhd-wifi-6e-w11pro-90nx0811m00xt0-pn-90NX0811-M00XT0_36508) responde 200, dice «Producto no Disponible» y **no está** entre los 66 IDs de la hoja; la tienda oculta agotados de esta vista hoy. La ficha del [SKU 37710](https://bip.cl/notebook-245-g10-ryzen-3-7330u-8gb-ddr4-256gb-ssd-14-win11-81s77lt_37710) sí está listada, disponible y comprable. No se infiere stock del botón «Agregar», que también aparece en HTML de agotados de otras capturas. |
| 10 | Centinelas y CLP | 66/66 tarjetas con precio CLP entre $265.990 y $2.849.990. No se vio precio centinela. El listado muestra el **precio de efectivo/transferencia**: cuatro fichas, una por página (IDs 37710, 39668, 37890, 40267), repitieron exactamente el precio de tarjeta bajo la etiqueta «Precio Efectivo / Transferencia», con «Otros Medio Pago» mayor. Esa condición debe viajar en `price_condition`; no se puede publicar el número como precio universal. |
| 11 | Llave y solapamiento | `932` es el nodo «Notebooks» en el menú, no una vitrina `cyber`/`liquidación`; 66/66 nombres son notebook, MacBook o laptop. Aparecen productos normales junto a algunos reacondicionados o en liquidación, cuya condición sigue visible en nombre. La hoja `166` (Notebook) dio 64 IDs, **todos** dentro de los 66 de `932`; `718` (Notebook Gamer) dio 1, también dentro. Se conecta solo `932`. |
| 12 | Costo | 4 GET de listado por pasada; 1.076.484 y 1.076.485 bytes HTML descomprimidos en los dos barridos. Añadir una ficha de control por pasada para verificar que la etiqueta del precio siga siendo efectivo/transferencia eleva el costo a 5 GET y ~1,33 MB, al menos 10 s de rate limit a 0,5 rps. Emite hasta 66 listings comprables en la muestra. |

La hoja tiene 4 páginas y no hay total declarado. El adaptador debe rechazar
una página repetida, vacía o con `rel=next` inesperado; la caída de volumen la
vigila el canario estadístico del runner. La primera ingesta real será la fecha
de conexión y la aceptación se evalúa 30 días después. Publicación inicial
apagada.

El contrato usa las cuatro páginas reales y extractos de una ficha disponible
y una agotada. Al quitar la comparación de la etiqueta «Precio Efectivo /
Transferencia» **del archivo del adaptador en disco**, la prueba de la ficha
falló; se restauró el archivo antes de correr la batería final.
