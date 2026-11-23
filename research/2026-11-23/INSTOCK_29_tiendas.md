# `in_stock`: auditoría de las 28 tiendas pendientes — 2026-11-23 15:44 UTC

`spdigital` ya tiene causa comprobada: su query GraphQL pide
`stockAvailability: IN_STOCK` ([auditoría anterior](../2026-11-19/SPDIGITAL_caida.md),
§4). Esta tabla cubre las otras **28**. La enumeración del encargo trae solo 27:
omite `newbalance`, que usa `MagentoHtmlAdapter` y también tiene cero `false`.

Leí la ruta que produce `RawProduct` en cada adaptador y sus muestras guardadas.
Contrasté con producción, solo lectura, mediante `price_points` de los **60 días
anteriores a 2026-11-23 15:44 UTC** (join `stores → listings → price_points`).
No hice requests a tiendas, no corrí el scraper y no cambié ningún adaptador.
Todos los conteos de abajo son observaciones con precio; **cero `false` en esa
tabla no demuestra que el origen nunca muestre agotados**.

## Resultado

La división pedida en «catálogo que solo lista comprables» o «bug de mapeo» no
agota los casos reales. El código muestra otros dos: listados **sin dato de
inventario** y agotados **descartados antes de emitir `RawProduct` porque no
tienen precio**. Forzar esos casos a uno de los dos grupos inventaría una causa.

| clave | conclusión que sí permite la evidencia |
|---|---|
| **F** | La vista omite agotados según control de ficha (`bip`) o según medición documentada de su catálogo (`sparta`, `urban`). La prueba de `bip` es más fuerte: compara ficha y listado del mismo SKU. |
| **M** | El adaptador **sí mapea una señal** de disponibilidad. No vimos un agotado emitido; no se probó que el catálogo lo filtre *por diseño*. |
| **S** | El listado usado **no ofrece una señal de inventario utilizable**. `True` es una suposición o una señal débil; no hay campo omitido demostrado. |
| **P** | Hay señal de agotado, pero el producto **no tiene precio y se descarta** antes de `RawProduct`. La serie pierde el día agotado; `price_points` no puede representarlo sin precio. |

**Bug de mapeo demostrado: ninguno.** Eso no convierte los `S` en seguros: en
especial Falabella y Paris pueden escribir precio con `in_stock=True` sin haber
verificado inventario. Tampoco convierte los `M` en fuentes que filtran por stock;
el dato de los últimos 60 días solo muestra el resultado de esta ingesta.
El reparto de las 28 es **F=3, M=14, S=8, P=3**.

## Tabla por tienda

`obs` y `false` vienen de `price_points`; las referencias son líneas de archivos
bajo `scrapers/stores/`, en el código actual de `main` incorporado al worktree de
Líder. La familia Magento usa un
parser compartido; sus diferencias de tema y configuración se revisaron en las
subclases citadas.

| tienda | obs / false | clave | motivo y código |
|---|---:|:---:|---|
| `falabella` | 1.144.450 / 0 | S | `falabella_family.py:148-203`: `results` tiene SKU y precios; el parser fija `in_stock=True` en :201. El fixture de búsqueda no trae campo de stock. La nota dice que el listado devuelve comprables, pero esa afirmación no queda probada para todos sus SKUs por el parser. |
| `sodimac` | 139.788 / 0 | S | Misma ruta `falabella_family.py:148-203`, `SodimacAdapter` en :389-419; `True` fijo, sin lectura de stock. |
| `tottus` | 664.375 / 0 | S | Misma ruta `falabella_family.py:148-203`; :451-453 aclara que `availability` en su payload son modalidades de despacho, **no inventario**. No es un campo de stock ignorado. |
| `andesgear` | 267.927 / 0 | M | `magento_html.py:195-223,320-356,552-587`: `_in_stock` lee marcadores del grid; retorna `True` si no hay vocabulario de stock. No hay prueba de que toda fila agotada conserve precio. |
| `construmart` | 22.836 / 0 | P | `magento_html.py:198-206,214-223,320-325,515-549`: el grid puede decir `stock unavailable`, pero las filas sin precio se descartan **antes** de `_in_stock`; con la sucursal elegida pueden ser hasta un tercio de la categoría (:536-541). |
| `kupfer` | 2.378 / 0 | P | `magento_html.py:198-206,320-325,496-512`: la etiqueta de stock se lee, pero el agotado sin precio queda fuera antes. La nota del parser reporta 0/72 agotados con precio en la muestra. |
| `mammut` | 15.760 / 0 | M | `magento_html.py:195-223,320-356,863-877`: mapeo común del grid; la subclase anotó `sin_stock=0` en su muestra, no una garantía de filtro. |
| `marmot` | 10.758 / 0 | M | `magento_html.py:195-223,320-356,880-891`: mismo mapeo; `sin_stock=0` en muestra. |
| `newbalance` | 28.861 / 0 | M | `magento_html.py:195-223,320-356,733-767`: mismo mapeo; `sin_stock=0` en muestra. **Faltaba en el listado del prompt.** |
| `sparta` | 35.198 / 0 | F | `magento_html.py:195-223,320-356,609-649`: la subclase documenta 108/108 filas de tres categorías con botón de compra y sin marcador de stock; concluye que esta vista oculta los agotados. Alcance de esa muestra, no prueba universal. |
| `speedo` | 12.285 / 0 | M | `magento_html.py:195-223,320-356,663-695`: mismos marcadores; su muestra anotó `sin_stock=0`. Los selectores propios de nombre/URL no alteran stock. |
| `thenorthface` | 42.114 / 0 | M | `magento_html.py:195-223,320-356,811-832`: mapeo común; muestra con `sin_stock=0`. |
| `trekbikeschile` | 18.146 / 0 | M | `magento_html.py:195-223,320-356,698-730`: mapeo común; muestra con `sin_stock=0`; selectores propios solo para nombre/URL/SKU. |
| `abc` | 21.902 / 0 | S | `salesforce_family.py:60-101`: tiles, SKU y precios, con `in_stock=True` fijo en :97. El fixture de la hoja tiene dos tiles sin marcador de inventario; la zona explícita en :105 selecciona una región, no es stock por producto. |
| `tricot` | 12.976 / 0 | S | `salesforce_family.py:158-187`: tiles y precio, `True` fijo en :184; el fixture no muestra marcador de stock en esos tiles. |
| `megabytes` | 4.440 / 0 | M | `woo_family.py:112-179,275-296`: la Store API entrega `is_in_stock` y :177 lo mapea; no hay filtro de stock en la URL de la familia (:204-208). Cero `false` no permite atribuir un filtro del servidor. Control de familia: `dandipet` sí produjo 3.196 `false`. |
| `urban` | 22.249 / 0 | F | `woo_family.py:177,254-272`: :263-266 registra 223/223 `is_in_stock=true` en una categoría y que esa tienda oculta agotados; el campo se mapea correctamente. |
| `lippi` | 62.238 / 0 | M | **Solo lectura** de `shopify_family.py:122-139,188-203,285-289,542-545,567-570`: 25% de las variantes medidas estaban agotadas, pero la fila es por **producto** y `in_stock=any(variant.available)`. El fixture tiene variantes `false` dentro de productos con alguna `true`. Cero productos completamente agotados emitidos en la serie no prueba un bug ni por sí solo un filtro del catálogo. |
| `bip` | 651 / 0 | F | `bip.py:78-87` mapea «Disponible»/«Agotado» y falla ante otro texto. [Control de ficha agotada](../2026-11-11/bip_notebooks.md) §9: SKU 36508 dice «Producto no Disponible» en su ficha y **no aparece** en la hoja de 66. Hay evidencia directa de omisión en esa vista. |
| `ferretek` | 162.824 / 0 | S | `ferretek.py:185-229`: `status` significa publicación, no stock (:26-29); el payload REST leído no trae inventario en `extension_attributes` (:226-229). `True` es supuesto explícito, no campo de stock sin mapear. |
| `hites` | 602 / 0 | M | `hites.py:31-58`: `.oos-tags` visible marca agotado; `d-none` lo oculta y :53-58 emite `True`. En el fixture las 36 tarjetas tienen la etiqueta oculta. Fuente capaz de señalar agotados; no se observó ninguno emitido. |
| `lider` | 6.421 / 0 | P | `lider.py:195-204`: el JSON-LD declara `OutOfStock`; el parser retorna `None` en :200-202 porque esa ficha carece de precio. No es bug de inversión del booleano: no se emite una observación monetaria. |
| `nomades` | 9.800 / 0 | M | `nomades.py:257-288`: lee `offers.availability` y marca `false` si es `OutOfStock`; la muestra anotada en :281-285 tenía 120/120 `InStock`, posible constante. No está probado que la vista filtre agotados. |
| `paris` | 480.835 / 0 | S | `paris.py:134-201`: `masterVariant` aporta SKU y precios, pero el listado no expone inventario por SKU; `published` no equivale a stock (:197-200). `True` fijo, una ceguera explícita. |
| `pc-express` | 16.106 / 0 | S | `pc_express.py:7-9,93-110`: no hay campo de stock; el botón de compra es una **señal débil** que :110 traduce a booleano. Cero `false` no prueba que el catálogo oculte agotados. |
| `ripley` | 3.205 / 0 | M | `ripley.py:66-74`: `inStock` viene en el listado y :72 lo compara estrictamente con `True`; el fixture de 14 productos trae los 14 `true`. No hay filtro de inventario explícito en el adaptador. |
| `spacestore` | 16.620 / 0 | M | `spacestore.py:11-17` activa emisión por producto; `shopify_family.py:188-203,285-289` mapea «alguna variante disponible». El fixture trae variantes `false` dentro de productos aún disponibles. No demuestra que un producto enteramente agotado llegue a la colección. |
| `tecnoplaza` | 1.650 / 0 | M | `tecnoplaza.py:14-23` hereda Woo y filtra solo nombres con «presentador»; `woo_family.py:177` mapea `is_in_stock`. El fixture trae `true` en los tres productos muestreados. Sin prueba de filtro por stock. |

## Qué cambia para el indicador

Para **F**, una ausencia puede ser agotamiento o desaparición editorial; la
estabilidad de serie no distingue ambas. En **S**, `in_stock=True` puede entrar
a la baseline aun si el producto no se puede comprar: es un riesgo distinto,
visible en Falabella y Paris. En **P**, la fuente reconoce el agotado pero la
observación con precio no existe, por lo que `price_points` deja un hueco. En
**M**, la ruta de mapeo está; falta evidencia de un producto enteramente agotado
que el origen siga listando **con precio** para concluir si el cero viene de la
selección del catálogo o de la distribución de inventario.

**No recomiendo corregir ningún mapeo con esta evidencia.** Para convertir un
`M` dudoso en causa cerrada haría falta comparar una ficha agotada conocida con
su presencia en el listado de la misma fecha. Para `S`, haría falta una fuente
de inventario por SKU; la ausencia del campo en el listado no se arregla
cambiando `True` por `False`.
