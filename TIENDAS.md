# TIENDAS.md

Censo de tiendas: **las que están conectadas hoy** y **las que van a entrar**, con
el estado real de cada una. Escrito el **2026-11-05**, con actualización de
producción del **2026-11-06** inmediatamente abajo.

**Actualización 2026-11-06:** producción tiene **31 tiendas activas y 727 llaves**
tras aplicar las migraciones 40–46. Se inició la primera ingesta dirigida de
`ripley`, `hites`, `pc-express`, `megabytes`, `inforingen`, `colloky`, `nomades`,
`speedo`, `trekbikeschile`, `newbalance`, `lippi`, `thenorthface`, `mammut` y
`marmot`. Los recuentos y errores de la primera pasada están en el bloque nuevo
de [`HANDOFF.md`](HANDOFF.md). `ripley` y `pc-express` acumulan puntos con
`publish_enabled = false`; las otras doce tienen publicación habilitada, sujeta
a la historia mínima observada y a la detección/curación habitual — ⚠️ que desde
la migración 48 (6-nov) son **20 días, no 30**. Unimarc tiene su migración 47
escrita y sin aplicar, y nace con `publish_enabled = false`. Imperial sigue sin
fuente estable (403). Las tablas siguientes son la **fotografía del 5-nov**, no
el estado actual de las tiendas ya conectadas.

Los datos de la primera tabla salen de consultar la base de producción
(`stores`, `store_categories`, `listings`), no de memoria. Los de las demás salen
de las mediciones de `INVESTIGACION_*.md`.

⚠️ **Las migraciones 40–46 ya están aplicadas en producción.** La 40 aplicada
incluye `publish_enabled` y PC Express, añadidos el 6-nov al archivo del
worktree principal antes de aplicarla. Su checksum debe mantenerse idéntico al
de esa versión; revisar [`HANDOFF.md`](HANDOFF.md) antes de integrar otros
worktrees.

**Actualización 2026-11-07:** Rockford y Sparta están en estado **adaptador
probado**, con las migraciones 50 y 52 integradas pero aún sin aplicar en
producción. Sparta usa una primera tajada de 63 hojas sin SKUs cruzados entre
categorías internas; detalle y límites en
[`research/2026-11-07/`](research/2026-11-07/README.md).

**Actualización 2026-11-17 — auto-repuestos y Lippi:** **Pardo Repuesto** está
en estado **adaptador probado**, todavía sin ingesta: Shopify `all` cubrió las
1.222 fichas del sitemap con una llave y emitirá 1.221 variantes con precio
válido. La migración **72 ya está aplicada** en producción; la tienda está
activa y con publicación apagada, pero aún **no tiene `scrape_runs`** al
verificarla el 17-nov. Crea `auto-repuestos` (θ 0.250 sin calibrar) y la rutea
a `ferreteria`. [Doce respuestas](INVESTIGACION_AUTO_REPUESTOS.md). La
migración 71 de Autoplanet sigue fuera de `main` bajo observación por
oscilación de surtido y no se recomienda aplicarla aún.
**Lippi** sí ingesta, pero desde el 13-nov tiene una regresión de acceso:
597 de 684 corridas fallaron hasta el 17-nov. La migración **73 preparada y sin
aplicar** retira solo su colección `cortavientos-kids`, comprobada vacía;
las otras doce llaves inicialmente ruidosas se conservan porque cinco ya
aportaron datos en pasadas degradadas. [Medición](research/2026-11-11/LIPPI_llaves_cero.md).

Documentos hermanos: [`TIENDAS_PROHIBIDAS.md`](TIENDAS_PROHIBIDAS.md) (las que no
se pueden), [`INVESTIGACION_deporte_outdoor.md`](INVESTIGACION_deporte_outdoor.md),
[`INVESTIGACION_ropa.md`](INVESTIGACION_ropa.md),
[`INVESTIGACION_hardware.md`](INVESTIGACION_hardware.md),
[`INVESTIGACION_viajes.md`](INVESTIGACION_viajes.md),
[`INVESTIGACION_TANDA2.md`](INVESTIGACION_TANDA2.md).

---

## 1. Fotografía del 5-nov: 17 tiendas, 165 llaves

| tienda | familia / adaptador | llaves | listings | estabilidad de cohorte |
|---|---|---|---|---|
| **falabella** | `falabella_family` | 11 | **64.421** | ⚠️ **9%** (re-medido 2026-11-19, sin cambio real desde el 8% del 5-nov — ver `research/2026-11-19/ESTABILIDAD_catalogo.md`) |
| **jumbo** | `cencosud_family` | 6 | 14.240 | sin evaluar (conectada 4-nov) |
| **paris** | `paris` | 10 | 9.709 | 🟢 **46%** (re-medido 2026-11-19; era 15% el 5-nov — cohortes que estaban al borde de 30 días terminaron de madurar con el calendario, no un artefacto de medición — ver `research/2026-11-19/ESTABILIDAD_catalogo.md`) |
| **tottus** | `falabella_family` | 8 | 8.485 | sin evaluar |
| **santaisabel** | `cencosud_family` | 6 | 6.404 | sin evaluar (conectada 4-nov) |
| **nike** | `vtex_family` | 5 | 4.174 | 🟢 **52%** (re-medido 2026-11-19; el 0% del 5-nov era el gate de `dias_con_serie` por el agujero de octubre, ya liberado — ver `research/2026-11-19/ESTABILIDAD_catalogo.md`) |
| **andesgear** | `magento_html` | 25 | 3.025 | 🟢 **79%** |
| **easy** | `easy` | 8 | 3.021 | 🟢 **96%** por cohorte (34% transversal, que miente) |
| **sodimac** | `falabella_family` | 5 | 2.393 | sin dato |
| **ferretek** | `ferretek` | 7 | 1.606 | 🟢 **99%** |
| **prat** | `shopify_family` | 3 | 1.363 | 🟢 **96%** |
| **pcfactory** | `pcfactory` | 12 | 924 | 🟢 **76%** (re-medido 2026-11-19; era 39% el 5-nov — ver `research/2026-11-19/ESTABILIDAD_catalogo.md`) |
| **spdigital** | `spdigital` | 17 | 699 | 🔴 **CAÍDA, una semana completa** — última corrida con ítems el 16-nov 07:16 UTC; re-verificado en vivo el 23-nov 14:36 UTC, mismos códigos (530 BFF, 503 portada). El 15% de cohorte **no fue nunca una recuperación del 4%**: era el denominador encogiéndose de 643 a 181. "Re-medir en unos días" (19-nov) ya venció sin cambios — ver `research/2026-11-19/SPDIGITAL_caida.md` y `research/2026-11-23/SEGUIMIENTO_4_DIAS.md` |
| **kruuse** | `kruuse` | 24 | 641 | 🟢 **81%** (14% bruto, corregido por los 518 sin stock) |
| **urban** | `woo_family` | 1 | 293 | ⚠️ **REVISAR** — 80% estable pero **0 de 8.980** candidatos aceptados en `ferre-herramientas`, la única categoría que alimenta (re-medido 2026-11-19, primera vez con cohorte medible) |
| **construmart** | `magento_html` | 19 | 234 | 🟢 **92%**, pero **0** aceptados en `ferre-herramientas` específicamente (sus 2 aceptados históricos son de `ferre-jardin`) |
| **kupfer** | `magento_html` | 1 | 25 | 🔴 **Evaluación vencida desde el 2026-10-24** — `HANDOFF.md` ya fijó "si no deja un candidato aceptado propio, apagarla" y sigue en **0 de 919** en `ferre-herramientas`, su única categoría. No se ejecutó el `UPDATE`; es decisión del dueño. |

⚠️ **Dos tiendas siguen bajo `UMBRAL_ESTABILIDAD = 0.40`** (re-medido
2026-11-19): `spdigital` (15%) y `falabella` (9%, sin cambio real desde el
5-nov). `paris` (46%) y `pcfactory` (76%) ya lo superan — el 5-nov estaban
reprobadas, y el swing no es un artefacto de medición, ver
`research/2026-11-19/ESTABILIDAD_catalogo.md`. **No se apagó ninguna**, y es
decisión de producto. El umbral además está sin calibrar.

⚠️ Y hay un problema con lo que ese umbral mide: **29 de las 54 tiendas nunca
emiten `in_stock = false`** —falabella y spdigital entre ellas—, así que para
ellas un SKU agotado 30 de los últimos 60 días y un SKU borrado del catálogo
producen los mismos datos. El veredicto imprime "rota demasiado catálogo" sin
poder distinguir rotación de desabastecimiento. Medido el 2026-11-19 en
`research/2026-11-19/SPDIGITAL_caida.md` §4; la causa por tienda está verificada
en código solo para spdigital.

**Categorías alimentadas** (15): `belleza`, `deporte-calzado`,
`deporte-equipamiento`, `deporte-vestuario`, `ferre-herramientas`, `ferre-jardin`,
`hogar-electro`, `ropa-accesorios`, `ropa-calzado`, `supermercado`, `tecno-audio`,
`tecno-celulares`, `tecno-componentes`, `tecno-notebooks`, `tecno-tv`.

⚠️ Dos categorías están alimentadas por **una sola tienda**: `deporte-calzado` y
`deporte-equipamiento` (solo Andesgear), y `ropa-accesorios` (solo Nike). Eso las
hace frágiles al tope `MAX_PER_STORE_PER_DAY`.

---

## 2. Listas para conectar: medidas y con veredicto

Entran con **cero líneas de adaptador** salvo donde se indica. Falta por cada una:
fixture con payload real, fila en `stores` + `store_categories`, y migración con
fecha de conexión anotada.

| tienda | familia | llaves medidas | SKUs | dup. residual | θ medible | notas |
|---|---|---|---|---|---|---|
| **colloky** | `vtex_family` | **4 raíces** | **3.530** | **1,00×** (disjuntas) | 🟢 57,5% | 🟢 Jaccard **1,0000**, canario exacto, GTIN 99,8%. ⚠️ Necesita **categoría nueva**: su raíz `Ropa` (1.449) no tiene dónde caer |
| **trekbikeschile** | `magento_html` | **93 hojas** | 513 de 527 (97,3%) | **1,05×** | 🟢 42,4% | Config Sparta (`paginates=False`). ⚠️ Ticket hasta **$10,9M** (bicicletas) |
| **speedo** | `magento_html` | **70 hojas** | 383 de 425 (90,1%) | **1,15×** | 🟢 41,5% | Config Sparta. Requiere los selectores nuevos (`name_selector`/`url_selector`/`sku_selector`) |
| **sparta** | `magento_html` | **63 hojas en migración 52** | **1.208** re-medidos el 6-nov | sin cruces entre categorías internas | 🟢 41,6% | Adaptador probado; publicación apagada al conectar. `Disallow: /*?` limita a 36 productos por hoja; 29 hojas darán `partial` conocido. [Detalle](research/2026-11-07/sparta.md) |
| **lippi** | `shopify_family` | **76 hojas** | 3.418 de 3.581 (95,4%) | **1,31×** | 🟢 11,6% | 🟢 Flag `emitir_por_producto` **ya implementado y testeado**. UA: `DEFAULT_USER_AGENT` (su 429 es por headers) |
| **newbalance** | `magento_html` | **81 hojas** | 909 de 1.408 (64,6%) | 1,87× | 🟢 39,5% | ✅ Vitrinas excluidas por decisión del dueño (se pierde el 35%) |
| **infor-ingen** | `woo_family` | **14 llaves** | **1.615** | **1,048×** | 🟢 100% muestra | 🟢 Jaccard **1,0000**, canario exacto (`count==enumerado` en 58/58), stock real |
| **megabytes** | `woo_family` | **9 llaves** | 327 | 1,15× | 🟢 91% muestra | 🟢 Jaccard **1,0000**. ⚠️ **Solo con `DEFAULT_USER_AGENT`** (los headers de navegador la rompen). Canario estadístico, no exacto |

### Las cuatro de Magento del grupo `Crawl-delay: 3` — medidas

Parsean con los selectores por defecto y comparten el robots de Andesgear
(`paginates=True`). Barrido completo, 803 hojas:

| tienda | hojas cat. | dup. residual | θ medible | notas |
|---|---|---|---|---|
| **mammut** | 97 | **1,27×** | 🟢 55,3% | 🟢 **193/193 hojas sin un error**; vitrinas aportan 10 exclusivos |
| **marmot** | 77 | **1,24×** | 🟢 64,8% | 🟢 **144/144 sin error**; 23 exclusivos |
| **thenorthface** | 113 | **1,40×** | 🟢 36,5% | 58 exclusivos. ⚠️ pmax **$6.999.990** — verificar si es centinela |
| **kliper** | 111 | 1,26× | 🟢 51,3% | ⚠️ **886 SKUs exclusivos (36%)** en vitrinas, el grueso en el eje **`marcas` (670)**, que es eje legítimo de un multimarca |

⚠️ **Estos porcentajes de cobertura NO son el techo de catálogo**: el barrido lee
solo la página 1 de cada hoja y las cuatro **sí paginan**, así que en producción
recolectan mucho más. De esta medición se lee **qué llaves usar**, no cuánto se
alcanza. Kliper declara 13.769 productos y el barrido vio 2.462.

⚠️ **Y antes de conectarlas las cuatro hay una decisión**: `kliper` declara
**13.769 productos** y su menú enlaza `/marcas/the-north-face`, `/marcas/marmot`,
`/marcas/mammut` y **`/marcas/andesgear`** — vende las marcas de las otras tres
**y de una tienda ya conectada**. Conectar las cuatro es contar el mismo catálogo
cuatro veces en el presupuesto de pasada, y la misma oferta podría salir dos veces
al canal con dos precios.

---

## 3. Medidas, con una decisión pendiente

| tienda | familia | qué falta decidir |
|---|---|---|
| **nomades.com** | 🔴 adaptador **escrito** (`scrapers/stores/nomades.py`) | 🟢 24 llaves, **282 SKUs CLP**, solapamiento **cero**, canario exacto, 24 requests/pasada. Falta **categoría nueva** (`viajes-tours`) con θ heredado, y el fixture + tests |
| **spacestore** | `shopify_family` | Entra con cero código (1,31 variantes/producto), pero **vende merchandising Disney**: no tiene categoría en el sistema |
| **hites / tricot / abc** | 🔴 `salesforce_family` (no existe) | Un adaptador cubre las tres. 🟢 Orden estable (Jaccard 1,0000 ×3). ⚠️ Hites publica **tres precios** y el más prominente exige su tarjeta; ABC cotiza **por zona de inventario** (caso Construmart) |
| **marathon** | 🔴 `salesforce_family` | Sumaría la cuarta a esa familia |
| **cruceros.cl** | 🔴 adaptador nuevo | 🟢 14.285 zarpadas con sitemap propio. Pendiente del **soporte de moneda** (cotiza en USD, aprobado por el dueño el 5-nov) |

**Casa Royal — actualización 2026-11-10:** investigación de las doce preguntas completa para `3/27` Almacenamiento: 176 productos, 101 con stock y 75 agotados en la medición, cuatro requests y 2,74 MB por pasada. Adaptador, fixture y migración 60 preparados en `feat/tiendas-bloqueadas`; publicación inicial apagada y despliegue pendiente. [Medición y límites](research/2026-11-10/casaroyal.md). Under Armour queda pendiente por HTTP 429 en la revalidación del 10-nov; Stanley 1913 necesita categoría y θ inicial no calibrado.

**Volkanica y Under Armour — revalidación 2026-11-11:** con el UA real del proyecto ambas colecciones JSON respondieron 200 en dos barridos completos el 10-nov. Volkanica `vestuario` tiene 286 prendas y 2.349 variantes; se preparó la migración 61 a `deporte-vestuario`, una serie por variante y publicación apagada. Under Armour `calzado` tiene 552 productos y **fuente JSON comprobada**, pero su ficha de compra respondió de nuevo 429 con `DEFAULT_USER_AGENT` y sigue sin adaptador probado. [Medición, headers y límites](research/2026-11-10/volkanica_y_underarmour.md).

**TecnoPlaza — actualización 2026-11-10:** la categoría Woo 58 de audio declaró y entregó 154 IDs en dos barridos idénticos; cuatro presentadores mal categorizados se excluyen. Se preparó la migración 63 a `tecno-audio`, publicación apagada y despliegue pendiente. La 62 está reservada para Jumpseller en otro worktree. [Investigación y límites](research/2026-11-10/tecnoplaza.md).

**ASICS — actualización 2026-11-10:** `Ropas` VTEX (llave `35`) entregó 165/165 productos en dos barridos idénticos. Sus 1003 tallas tenían EAN; 995 precio y 647 estaban agotadas. Once prendas tenían precios distintos entre tallas, por lo que se preparó la migración 64 a `deporte-vestuario`, con una serie por `itemId`, publicación apagada y despliegue pendiente. El UA identificable recibió 429; el de navegador abrió la API cuatro veces. [Investigación y límites](research/2026-11-10/asics.md).

**MyShop — actualización 2026-11-11:** la llave de navegación `portabilidad-notebooks` entregó 60/60 SKU en dos barridos completos con orden idéntico. Stock real contrastado con dos fichas, incluido un agotado; precio principal de efectivo/transferencia y máximo $9.592.898. Adaptador y migración 65 preparados para `tecno-notebooks`, publicación apagada y despliegue pendiente. [Investigación y límites](research/2026-11-11/myshop_notebooks.md).

**Madera Garage — actualización 2026-11-11:** el MCP Jumpseller del host `www.` entregó 87 productos y 122 listings en dos barridos idénticos; 52 filas agotadas y 8 con GTIN usable. Adaptador por subclase y migración 66 preparados para `ferre-herramientas`, publicación apagada y despliegue pendiente. `mgmimportaciones` y `arte-insumos` también tienen fuente MCP comprobada: 2.290 y 315 productos respectivamente, pero `all` mezcla hogar/manualidades con otras categorías y no hay taxonomía interna adecuada. No se conectan aún. [Madera Garage](research/2026-11-11/maderagarage.md) · [medición de candidatas](research/2026-11-11/tecno_ropa_candidatas.md).

---

## 4. Necesitan más medición antes de decidir

| tienda | familia probable | qué falta |
|---|---|---|
| **stanley1913**, **underarmour** | `shopify_family` | Stanley tiene portada/robots accesibles y firma Shopify, pero su surtido es termos/hidratación, no ropa: necesita categoría y θ inicial. Under Armour es **fuente comprobada (2/5)**: JSON de calzado 200 con 250 productos en página 1; ficha 429 con el `HttpClient` identificable y `Retry-After: 60`. Un 200 corto con `BROWSER_HEADERS_JSON` no demostró precio ni talla y volvió a 429. Sin adaptador probado. [Medición y headers](research/2026-11-11/tecno_ropa_candidatas.md). |
| **todoclick** | 🟢 **adaptador probado** — `scrapers.stores.todoclick` | La hoja `notebooks-483` entregó 741/741 IDs en dos barridos idénticos de 19 páginas; 81 con stock y 660 agotados, contrastados en fichas. El adaptador en vivo emitió 735/735 filas tras descartar tres sin precio y tres con el valor anómalo $21.539.990; canario exacto. Una alerta de patrón repetido y fuera del rango comprable detecta cambios plausibles del centinela sin rechazar valores nuevos; el patrón simple daba 28 falsos positivos. Migración 67 preparada, sin aplicar, con publicación apagada. [Doce respuestas y límite de la alerta](research/2026-11-11/todoclick_notebooks.md). |
| **alltec** | 🟢 **adaptador probado** — `scrapers.stores.alltec` | Tres hojas de componentes (`34-ssd`, `63-amd`, `64-nvidia`) dan 68/68 IDs en dos barridos estables, sin solapamiento; 23 con stock, 45 agotados. Canario exacto en una página por hoja; el adaptador vivo reprodujo los 68. Migración 69 preparada, sin aplicar, con publicación apagada. [Doce respuestas](research/2026-11-11/alltec_componentes.md). |
| **compuchile**, **globalmac** | 🔴 requieren nueva fuente | GlobalMac tiene los cuatro enlaces principales de categorías en 404 y sitemap apuntando a otro dominio. Compuchile ahora es un sitio de servicios WordPress, sin catálogo ni ruta WooCommerce. [Revalidación](research/2026-11-11/alltec_componentes.md). |
| **sipoonline**, **toptec**, **rutaoutdoor** | 🔴 `jumpseller_family` | Solo firma. Las tres con `Crawl-delay` 60/10/5 |
| **biopetshop**, **todoparasumascota**, **lamascota** | 🟢 **adaptador probado** — `jumpseller_family` (módulo nuevo, 2026-11-10) | **3.966 filas (3.302 productos) en 35 requests y 66,3 s de reloj medido** por el **MCP server** que su `robots.txt` anuncia en la primera línea (`/api/mcp`, JSON-RPC 2.0, sin credenciales). Una llave `all` por tienda. 🟢 **Aportan GTIN** —**usable 87,9% y 61,2%** después de que el adaptador despoje el apóstrofo de planilla que traían 313 barcodes (448 → 760, +312 medido); `biopetshop` 0,3%, o sea es por tienda— que es lo único que desbloquearía el cross-store y ninguna otra familia da en esta vertical. Stock real **en la variante** (20 de 49 agotadas en `lamascota`, donde el nivel de producto miente), y 30,3% de las variantes de `biopetshop` tienen precio distinto del producto → una fila por variante. Orden estable (cobertura 1,0000, mismo orden). Sin centinelas. ➖ No declaran total → canario estadístico. Migración **62 sin aplicar**, las tres con `publish_enabled=FALSE`, aceptación **2026-12-10**. Ver [`research/2026-11-10/MCP_JUMPSELLER.md`](research/2026-11-10/MCP_JUMPSELLER.md) |
| **sistemax** | 🔴 `opencart_family` | Solo firma |
| **cocha**, **travelsecurity** | 🔴 nuevo | Falta la ruta de catálogo de su sección de paquetes |
| **imperial** | 🔴 `occ_family` (Oracle Commerce Cloud) | [Revalidación 6-nov](research/2026-11-06/IMPERIAL.md): 403 «Access Denied» en 6/6 intentos; el 5-nov hubo 11 precios en una respuesta y luego 520. Sin fuente estable |
| **myshop** | 🟢 **adaptador probado** — `scrapers.stores.myshop` | 60/60 notebooks, canario exacto, control agotado y precio de efectivo/transferencia explícito. Migración 65 preparada, aún sin ingesta. Ver medición del 11-nov. |
| **bip** | 🟢 **adaptador probado** — `scrapers.stores.bip` | `categoria/932` dio 66/66 IDs únicos en cuatro páginas y dos barridos estables; los agotados no figuran hoy en el listado, contrastado con una ficha pública agotada. Cuatro fichas confirmaron que el precio del grid es de efectivo/transferencia; una se vuelve a verificar por pasada y la condición viaja en `price_condition`. Canario estadístico, sin GTIN ni `price_normal`. Migración 70 preparada, sin aplicar, con publicación apagada. [Doce respuestas](research/2026-11-11/bip_notebooks.md). |
| **winpy**, **maconline**, **mercadodigital**, **pchardware** | 🔴 requieren más medición o no tienen catálogo | Winpy muestra HTML de productos pero no stock en la hoja de notebooks y declara `Crawl-delay: 5`. MacOnline usa Spree: `/t/mac` es una portada sin precios; sus hojas de audio tienen precios «Desde» por variantes y requieren resolver cuál se puede comprar. Mercado Digital es una página de servicios de seguridad electrónica y PC Hardware muestra categorías sin precios ni fichas comprables. [Revalidación](research/2026-11-11/tecno_ropa_candidatas.md). |
| ~~**unimarc**~~ | ✅ **adaptador probado** — `scrapers.stores.unimarc` | Las doce preguntas contestadas el 2026-11-06 (`research/2026-11-06/INVESTIGACION_unimarc.md`). 8 llaves, 8.213 entradas, 169 requests/pasada. El canal de venta quedó fijado en `co_sc=39` (el precio **sí** dependía de él) y la condición del precio viaja hasta el copy (`price_condition`, migración 47 **sin aplicar**). Nace con `publish_enabled = FALSE`: ingesta desde el día uno, canal recién tras la aceptación del **2026-12-06**. Lo que sigue abierto: qué sucursal física es el canal 39 — el endpoint que lo traduce exige sesión |
| **lider** | 🟡 sus dos llaves no son el mismo fenómeno | Diagnóstico desplegado el 19-nov a las 14:31 UTC y verificado sobre siete pasadas reales (19 al 23-nov): **13 de 14** corridas registraron el muro diseñado (`status=200|206`, `bytes=14404`, `title="Robot or human?"`), la otra un `HTTP 520` plano — ningún cero quedó con el mensaje genérico del canario. `aceites-y-condimentos` es **estable y parcial** (259-284 de 1013 URLs, ~27%, conservadas antes de marcar `partial`); `limpieza-de-ropa` está **esencialmente muerta** (0 items en 6 de 7 pasadas). No hubo una sola pasada sana en la ventana medida. Primeros 5 candidatos persistidos (23-nov): los cinco `threshold` (0% de descuento, recién empieza a evaluar). Publicación habilitada por decisión del dueño, sujeta a historia mínima; aceptación 2026-12-09. El GTIN se reconstruye desde el SKU, ver [medición](research/2026-11-11/LIDER_gtin_sin_digito.md). [Diagnóstico y cuatro caminos](research/2026-11-19/LIDER_estabilidad.md), [verificación de las 7 pasadas](research/2026-11-19/LIDER_postdeploy_auto.md), [seguimiento de coordinación](research/2026-11-23/SEGUIMIENTO_4_DIAS.md). |
| **pc-express** | 🟢 conectado el 6-nov; publicación pausada | [8 llaves públicas, 458/458 SKU y 458 puntos iniciales en producción](research/2026-11-06/PC_EXPRESS.md). Precio principal: transferencia. Falta control negativo de stock antes de publicar |
| **latamairlines** | 🔴 nuevo | Pasa con `BROWSER_HEADERS`; su `sitemapindex` da timeout |
| **dandipet** | 🟢 **adaptador probado** — `woo_family:DandipetAdapter` | Las doce preguntas el 2026-11-09 ([`INVESTIGACION_mascotas.md`](INVESTIGACION_mascotas.md)). 446 productos, 1 llave (cat. **20**, 98,4% del catálogo), 5 requests/pasada, canario **exacto** por `X-WP-Total`, 28,5% agotados, orden estable (cobertura 1,000), sin GTIN, sin centinelas (máx $89.990). Migración **59 sin aplicar**; nace con `publish_enabled = FALSE`, aceptación **2026-12-10** |
| **petvet** | 🟢 **adaptador probado** — `shopify_family:PetvetAdapter` | 2.390 productos, 1 llave (`all`, 100%), 10 requests/pasada, 17,6% de variantes agotadas, orden estable, sin barcode, sin centinelas (máx $140.680). 🔴 **403 con `BROWSER_HEADERS` las 4 veces**, 200 con el UA identificable: el patrón de Lippi, no el de Prat. Migración **59 sin aplicar**, `publish_enabled = FALSE`, aceptación **2026-12-10** |
| **solvet** | 🟡 **fuente comprobada**, en pausa | 1.102 productos pero **sin llave que cubra el catálogo**: su mayor categoría es `Farmacia` con 271 (25%). Greedy rehecho el **10-nov sobre las 100 categorías** (antes solo las 18 mayores): **22 llaves y 655 SKUs = 71%** del universo alcanzable de 917, cero solapes par a par. La decisión de fármacos del 10-nov **ya no la frena**; lo que la frena es el diseño: muchas de las 22 son **ejes de marca** de 6-13 productos (`Gigwi`, `Indomitable`, `Bil-Jac`), o sea 22 corridas por pasada con el canario casi ciego. Entra si aparece una llave de catálogo o si el dueño acepta 22 llaves por el 59% del catálogo real |
| **tusmascotas** | 🟡 **fuente comprobada**, en pausa | La más grande de la vertical (**12.785**) y la más sucia: **59,2% agotados** —más agotados que vivos— y **96,7%** del catálogo con "antes" declarado |
| **bpets**, **vetera** | 🟡 **fuente comprobada**, bloqueadas por centinelas | Usan centinelas **por debajo** de `MAX_PLAUSIBLE_CLP`: $1.111.111 (12 productos) y $9.999.999. Necesitan un techo por tienda antes de entrar. `vetera` además es **67% fármaco** y marca propia (510 de 539 con vendor `Vetera`) |
| **agropets** | 🟡 **fuente comprobada**, en pausa | 764 productos pero mezcla **ganado** (94 SKUs) con mascotas |
| **all-vet** | 🔴 **fuera por robots** | Es WooCommerce y su Store API lleva query string en cada llamada; su `Disallow: /*?` **le prohíbe la API entera** — no es el techo de página 1 que parecía. Declara además `Crawl-delay: 60` |

---

## 5. Lo que NO entra

Detalle y razón medida en [`TIENDAS_PROHIBIDAS.md`](TIENDAS_PROHIBIDAS.md). Resumen:

- 🔴 **Bot management firme**: Decathlon, **Nice One** (403 con
  `cf-mitigated: challenge`, re-confirmado el 5-nov), MTS, Adidas, MercadoLibre.
- ✅ **Corregidas el 2026-11-05 — estaban como firmes y son viables**: **Unimarc**
  (su catálogo vive en `__NEXT_DATA__` de las páginas de categoría; 719/719 SKUs
  con EAN) y **PC Express** (el host real es `tienda.pc-express.cl`, al que
  `www.pc-express.cl` redirige 301). Detalle y la letra chica de las promociones
  de multicompra y del Club Unimarc en `TIENDAS_PROHIBIDAS.md`.
- 🟠 **Rutas prohibidas por su `robots.txt`**: **Doite** (`/collections/*`),
  **Lider** (`/search*`, pero sus fichas `/ip/` sí están permitidas), **Kayak**
  (`/flights/` y `/hotels/`).
- 🔴 **Precio de un tercero que rota** (rompe la baseline por SKU): Kayak,
  **solotodo.cl**, MercadoLibre.
- 🔴 **Tarifa inaccesible**: **JetSmart** (motor de reservas prohibido por su
  robots), **Sky** (shell de JS, habría que revertir bundles).
- 🔴 **Sin SKU en el grid**: **weplay.cl** (1 de 36 filas lo trae).
- ⚫ **No son tiendas**: dafiti.cl (cerró Chile), mountain.cl (copia HTTrack de
  2022), zmart.cl (cambió a juguetes), tecnoshop.cl y ggames.cl (dominios
  secuestrados), pcofertas.cl (en venta), y ~20 dominios cuyo DNS no resuelve.

---

## 6. Orden sugerido de conexión

El criterio es costo de implementación contra catálogo aportado y estabilidad
esperada, no simpatía por la vertical.

1. **Colloky** — cero código, 3.530 SKUs disjuntos, la mejor medida de toda la
   Fase 0. Bloqueada solo por la categoría nueva.
2. **Infor-Ingen + Megabytes** — cero código (`woo_family`), llaves resueltas,
   orden estable, ~30 requests por pasada entre las dos. Y la vertical de hardware
   **necesita tiendas que acumulen serie**, que es exactamente lo que miden.
3. **Trek + Speedo** — 1,05× y 1,15× de solapamiento residual. Speedo necesita los
   selectores nuevos, que ya están en la familia.
4. **Lippi** — el flag ya está implementado y testeado.
5. **nomades.com** — llena un tema que hoy está mudo, 24 requests por pasada, y el
   adaptador ya está escrito.
6. **Sparta, New Balance, y las cuatro de `Crawl-delay: 3`** — la primera tajada
   de Sparta ya está escrita en la migración 52; quedan la aplicación y la
   primera ingesta. Las demás requieren medir solapamiento con Kliper.
7. **`salesforce_family`** (hites, tricot, abc, marathon) — el mejor retorno por
   adaptador escrito que queda, pero es un adaptador nuevo y le faltan 5 de las 12
   preguntas.

⚠️ **Y el recordatorio que vale para todas**: una tienda nueva **no publica nada
durante 30 días** (`MIN_POINTS`/`MIN_DAYS` son un rechazo, no un default). El
retorno de todo esto se ve en diciembre de 2026, no en noviembre.

⚠️ **Conectar por tandas, midiendo la duración de la pasada después de cada una.**
El runner es secuencial y `db.PASS_WINDOW` son 2 h; la pasada ya usa ~57 min, así
que el presupuesto que queda es de ~1 h de requests.

## Actualización del 2026-11-09 — ABC y Tricot

La fila Salesforce y la prioridad 7 anteriores son el estado previo a la
re-medición. ABC y Tricot quedaron en **adaptador probado**, documentadas en
[`research/2026-11-07/salesforce.md`](research/2026-11-07/salesforce.md).
La migración 54 conecta solo `/mujer/ropa-mujer/` de ABC (820 productos en la
última pasada) y nueve hojas limpias y disjuntas de Tricot (465 de 1.122
declarados, sin paginar por robots). Ambas nacen con `publish_enabled=false`.
En una pasada de lectura sin base de datos, los adaptadores emitieron 820 y
465 observaciones. La migración sigue sin aplicar; no hay fecha de conexión ni
evaluación de 30 días hasta la primera ingesta real.


## Actualización del 2026-11-09 — Space Store, calcetines

La fila antigua de Spacestore como tienda sin categoría corresponde al
merchandising general. Se preparó una primera tajada verificable:
[`research/2026-11-09/spacestore.md`](research/2026-11-09/spacestore.md).
`calcetines` entrega 632 productos en cuatro requests, de los cuales el
adaptador emite 626 con nombre de prenda a `ropa-accesorios` (Vestuario).
`tazones` y `funko-pop` siguen sin categoría interna. La migración 56 está
escrita **sin aplicar**, con `publish_enabled=false`; no hay fecha de conexión
hasta la primera ingesta real. El costo medido de la llave es 1,53 MB y ~8 s a
0,5 rps. Un control agotado de la misma tienda confirmó
`variants.available=false` frente al botón deshabilitado de la ficha.

**Estado de la 54 al 2026-11-09 13:57 UTC:** ya figuraba aplicada en `schema_migrations` desde las 13:43 UTC. Las frases anteriores que la llaman pendiente describen el estado previo a esa hora.


### Corrección del 2026-11-09 — los seis sets sí son calcetines

La cifra anterior de 626 quedó superada: seis sets sin “calcetines” en el
título dieron 429 en sus PDPs, pero el `body_html` del JSON de la colección
confirmó calcetines en los seis. El adaptador de Space Store emite ahora la
llave `calcetines` completa: **632 productos**, cuatro requests. La migración
56 sigue sin aplicar. Ver [`research/2026-11-09/spacestore.md`](research/2026-11-09/spacestore.md).
