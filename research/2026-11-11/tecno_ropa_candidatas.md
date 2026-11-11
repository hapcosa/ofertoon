# Candidatas de tecno y ropa — medición del 11 de noviembre de 2026

Under Armour, MGM Importaciones y Arte Insumos quedan en investigación;
Todoclick avanzó después de este triage a adaptador probado para su hoja de
notebooks. Las doce respuestas de esa conexión están en
[`todoclick_notebooks.md`](todoclick_notebooks.md).
Las cifras de abajo son de requests con `HttpClient` del proyecto, sin navegador
ni cambio de identidad de red. El UA por defecto incluye el sufijo
`(+ofertascl-bot)` y `Accept-Language: es-CL,es;q=0.9`.

## Under Armour: veredicto y headers

**Fuente comprobada (estado 2/5)** para el listado de calzado: el JSON dio 200
con 250 productos en la primera página. La ficha de ese primer producto dio
429, `Retry-After: 60`, con el juego completo por defecto de `HttpClient`.
Con `BROWSER_HEADERS_JSON` dio una vez 200 de 14.416 bytes, sin `Product`
JSON-LD ni prueba de precio/talla; al repetir, 429. Los juegos exactos y la
medición anterior de cobertura están en
[`volkanica_y_underarmour.md`](../2026-11-10/volkanica_y_underarmour.md).
No hay adaptador probado ni ingesta. El JSON prueba precios de catálogo; el HTML
de compra aún no prueba que el link que publicaría el bot sea accesible para su
cliente.

## Jumpseller: MGM Importaciones y Arte Insumos

Ambos `robots.txt` en el host `www.` responden 200 y anuncian `/api/mcp`. El
bloque que aplica al UA del proyecto permite el endpoint y no declara
`Crawl-delay`; aparecen directivas de 60, 10 y 5 segundos en bloques de otros
bots. Se usó `list_products(page=N, limit=100)` de `jumpseller_family`, con
`RPC_HEADERS` de la familia y 0,5 rps. Dos barridos completos de cada tienda
dieron los mismos IDs en el mismo orden, sin duplicados. El canario sigue siendo
estadístico porque MCP no declara un total.

| medición del catálogo completo | MGM Importaciones | Arte Insumos |
|---|---:|---:|
| productos únicos / requests por barrido | 2.290 / 23 | 315 / 4 |
| JSON descomprimido por barrido | 8.335.275 bytes | 462.272 bytes |
| filas que emite `parse_listing` | 3.634 | 321 |
| filas agotadas según variante o producto | 1.870 | 49 |
| productos con variantes / variantes | 534 / 1.878 | 2 / 8 |
| variantes con precio distinto del padre | 42 | 6 |
| variante agotada con padre disponible | 286 | 4 |
| barcode crudo / GTIN usable en filas emitidas | 7 / 6 | 0 / 0 |
| filas con `price_normal` válido | 151 | 0 |
| máximo `price_effective` | $850.000 | $50.000 |

Los GTIN usables se midieron después de la limpieza y de `normalize_gtin`,
contra las filas que realmente emite la familia. El cambio del apóstrofo en
`feat/mercadopago` todavía no está desplegado; estos números vienen del parser
local y no de la cobertura vieja de producción. Ninguna tienda mostró precio
centinela sobre el techo global de $100 millones.

**Control de stock:** el MCP sí devuelve falsos en las variantes, incluso bajo
un padre con `stock_available=true`. Una ficha disponible sin variantes de MGM
mostró su precio y botón «Agregar al Carro». Se probaron fichas agotadas y
disponibles de Arte Insumos, pero ambas páginas incluyen controles de compra en
el HTML, así que esa sonda no confirma por sí sola la semántica visual del stock.
En la primera página de MGM no había un producto agotado sin variantes para un
control equivalente. La evidencia sólida es el dato a nivel variante de MCP;
falta un control de compra inequívoco antes de una integración.

**Taxonomía:** la llave `all` evita solapamientos, pero MGM mezcla Hogar (706
productos), Mundo Arte (565), insumos (520), velas (359), cocina (284) y
ferretería (117), entre otros. Arte Insumos se concentra en moldes (127),
pigmentos (52) y accesorios para manualidades (72). Esas cifras son etiquetas
de categoría y se solapan, no una partición. No existe una categoría interna
para manualidades y una sola `all` de MGM tampoco puede mapearse honestamente
a tecno, ropa o ferretería. No se escribe subclase ni migración.

## PrestaShop y otras candidatas: triage, no investigación completa

`alltec.cl` confirmó firma PrestaShop en la portada. Su `robots.txt` responde
200, no declara `Crawl-delay` aplicable y prohíbe varias búsquedas/ordenaciones
por query string. La portada enlaza categorías estables. `20-procesadores` y
`55-tarjetas-de-video` devolvieron páginas válidas con «No hay productos en
esta categoría», mientras `49-tarjetas-de-red-pci-pcie-usb-wireless` mostró
14/14 productos con `.ajax_block_product`, precio y etiqueta de stock; los
primeros tres decían «Fuera de stock». Esto prueba que la tienda no está
bloqueada y que **PrestaShop requiere un parser propio**, pero no demuestra aún
qué departamentos aportan catálogo ni una cobertura útil. No se declara
inaccesible ni se escribe adaptador con una sola hoja de 14 productos.

`winpy.cl` respondió 200 en portada y robots. Su `Crawl-delay` aplicable es
**5 segundos** (`RobotFileParser` con el UA del proyecto), no el 10 citado por
documentos viejos. La portada no expuso firma de Shopify, PrestaShop, VTEX,
Magento, Jumpseller ni `__NEXT_DATA__`; plataforma y fuente de catálogo siguen
sin determinar.

`maconline.cl` redirigió a `www.maconline.com`, cuya portada y robots
respondieron 200. El robots declara un sitemap `.xml.gz`. La firma de plataforma
no se determinó con la portada. El host efectivo debe ser el punto de partida
de una investigación posterior; el 200 del dominio antiguo no identifica la
fuente de precios.

`stanley1913.cl` respondió 200 en portada y robots, tiene firma Shopify y
colecciones de hidratación, termos, camping y accesorios. No es una tienda de
ropa: falta decidir si esa línea de productos merece categoría propia y θ
inicial. Su robots anuncia un endpoint UCP/MCP, pero esta tanda no validó su
esquema ni su catálogo. Tampoco se escribe adaptador.

La revisión superficial de las otras seis candidatas tecnológicas dio:

| tienda | portada / robots | señal de plataforma | límite del resultado |
|---|---|---|---|
| Todoclick | 200 / 200; `www.` redirige al dominio raíz | PrestaShop | **adaptador probado** para 741 notebooks; ver investigación completa |
| Compuchile | 200 / 200 | sin firma de las familias buscadas en la portada | el veredicto viejo de PrestaShop no quedó confirmado |
| GlobalMac | 200 / 200 | PrestaShop, sitemap declarado | faltan catálogo y llaves |
| Mercado Digital | 200 / 404, también 404 en robots del dominio raíz | sin firma reconocida | falta descubrir fuente; 404 de robots no prueba bloqueo |
| BIP | 200 / 200, sitemap declarado | sin firma reconocida | falta descubrir fuente |
| PC Hardware | 200 / 404, también 404 en robots del dominio raíz | sin firma reconocida | falta descubrir fuente; 404 de robots no prueba bloqueo |

«Sin firma» significa solo que la portada no contenía las cadenas Shopify,
PrestaShop, VTEX, Magento, Jumpseller ni `__NEXT_DATA__`; no diagnostica su
plataforma. Todoclick ya tiene las doce respuestas de su llave de notebooks;
las otras cinco siguen en triage. Ninguna se declaró inaccesible.

## Revalidación posterior del mismo día

- **BIP** avanzó de triage a adaptador probado: la hoja `categoria/932`
  entregó 66 notebooks en cuatro páginas y dos barridos estables. Ver
  [las doce respuestas y la condición de efectivo/transferencia](bip_notebooks.md).
- **MacOnline** es Spree (firma `Spree.fetch_cart()` y rutas `/t/`).
  `/t/mac` es una portada sin grid de precios; `/t/macbook-air-m5` tiene dos
  productos, ambos con precio «Desde» por variantes. `/t/musica` sí pagina
  productos de audio (12 tarjetas en página 1), pero mezcla variantes con
  precio «Desde» y accesorios. Falta resolver el precio de variante comprable
  y separar hojas disjuntas antes de escribir adaptador.
- **Winpy** entrega 40 artículos en la primera página de
  `/portatiles/notebooks/` y enlaza `/paged/2/` a `/paged/4/`. El grid de esa
  página no publica un estado de stock; incluye «USADO». Su robots declara
  `Crawl-delay: 5`, de modo que cuatro páginas costarían al menos 20 s. Falta
  control de stock y catálogo completo.
- **Mercado Digital** hoy es una página de servicios de seguridad electrónica,
  sin precios ni fichas comprables en la navegación. **PC Hardware** muestra
  nombres de categorías y deriva «Consulte Aquí» al contacto, sin precio de
  producto. El 200 de sus portadas no constituye fuente de catálogo.

## Propuesta medida de categoría: manualidades

La categoría que falta sería **`manualidades`**: materiales y herramientas para
artesanía (moldes, resina, pigmentos, velas y jabón artesanal). No propongo
mezclarla con `ferre-herramientas`: son productos distintos aunque ambas tiendas
vendan pistolas de calor o pequeños utensilios. Su θ inicial sería **no
calibrado** y lo debe fijar el dueño antes de escribir una migración.

Se recorrió de nuevo `list_products(page=N, limit=100)` hasta el final en ambas
tiendas y se hizo la unión por `id` de producto, antes de llamar al parser. Las
filas son los `store_sku` que `parse_listing` emitiría, una por variante si la
hay. Por eso **productos y series no son intercambiables**:

| alcance posible | productos MGM | series MGM | series con stock MGM | series Arte Insumos | total de series |
|---|---:|---:|---:|---:|---:|
| núcleo: etiqueta `Mundo Arte` en MGM + catálogo entero de Arte Insumos | 565 | 934 | 499 | 321 (272 con stock) | **1.255** |
| ampliado: unión de `Mundo Arte`, `Mundo Velas`, `Mundo Resina Epóxica`, `Mundo Jabón`, `Moldes` y `Manualidades` + Arte Insumos | 646 | 1.055 | 552 | 321 | **1.376** |

Las etiquetas de MGM se solapan: sumarlas daría un número falso. El conjunto
ampliado añade 81 productos únicos sobre `Mundo Arte`. `Mundo Insumos y
suministros` añade muchos envases, bolsas y suministros de reventa (520
productos, 865 series por sí solo); **no lo incluyo** en manualidades sin una
clasificación más fina. Arte Insumos tiene 315 productos y 321 series en `all`.

Los **1.255 y 1.376 son techos de elegibilidad, no listings listos para
ingesta**. Incluso el núcleo de MGM tiene 32 productos que también llevan
etiqueta Hogar, Ferretería, Deportes o Tecnología; al revisar nombres aparecen
por ejemplo fusibles de auto y organizadores de zapatos, junto con insumos
legítimos para fabricar velas. Haría falta una llave o filtro estable que quite
los ajenos y no dependa de una vitrina editorial. El parser de la familia ya
resuelve precio y stock por variante, pero esa selección de catálogo y el θ son
decisiones pendientes. Ninguna de las dos tiendas se conecta con esta propuesta.
