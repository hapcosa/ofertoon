# Líder: cinco días en cero, y eran dos mudanzas — 2026-11-17

Líder venía trayendo entre 569 y 1.149 items por día y desde el **13-nov** trae
cero, con `ValueError: Líder: siteindex sin productSitemap` en las 4 llaves de
cada pasada. Es la única tienda que murió así, e importa el doble porque es una
de las que **publica** (`publish_enabled = TRUE` desde la migración 57).

    09-nov   571        13-nov   0
    10-nov 1.149        14-nov   0
    11-nov   569        15-nov   0
    12-nov 1.132        16-nov   0
                        17-nov   0

Todo medido el 2026-11-17 entre las 13:35 y las 14:50 UTC con el `HttpClient`
del proyecto.

---

## 1. El diagnóstico que venía dado: confirmado y ampliado

**Confirmado**: el host se movió. Y con un detalle que importa — `super.lider.cl`
**sigue respondiendo** su `siteindex.xml` (72 KB, 1.033 entradas), así que no hay
404 ni bloqueo que delate nada: lo que cambió es el contenido.

    https://super.lider.cl/siteindex.xml   200 · 1.033 entradas · hosts: {www.lider.cl: 1033}
    https://www.lider.cl/siteindex.xml     200 · 1.033 entradas · hosts: {www.lider.cl: 1033}
      1.031 contienen 'productSitemap'
          0 matchean el fullmatch que el adaptador exigía

🔴 **Y había una segunda mudanza que no estaba en el diagnóstico: los slugs de
categoría.** Muestreando 12 de los 1.031 sitemaps (56.106 URLs `/ip/`, ~1,1% del
catálogo):

    ¿existe 'aceites-y-aderezos' como path[2]?   no apareció ni una vez
    ¿existe 'detergentes'?                       no apareció ni una vez
    categorías que suenan parecido:              aceites-y-condimentos
                                                 limpieza-de-ropa
                                                 lavado-y-planchado
                                                 aerosoles-y-desinfectantes

Con URLs reales, de las que después se bajaron las fichas:

    /ip/aceites-y-condimentos/anis-molido/00844553201127              $2.390
    /ip/limpieza-de-ropa/detergente-liquido-biolab-matic-5-litros…   $13.440

`lavado-y-planchado` **no** es el reemplazo de `detergentes`: es
electrodomésticos (secadora portátil). El de detergente es `limpieza-de-ropa`.

**Arreglar solo el código habría movido el error de
`siteindex sin productSitemap` a `sitemap sin productos para
aceites-y-aderezos`, con la tienda igual en cero.** Las dos partes van juntas:
el host en `scrapers/stores/lider.py` y los `store_key` en la migración **75**.

### El cuarto lugar que me pidieron buscar

La ficha se arma desde la URL del sitemap, así que debería seguir sola — y
**verificado**, sigue: `product_from_page` lee una ficha del host nuevo sin
tocarla.

    sku=00780175728099  gtin=7801757280997  precio=13440  stock=True
    'Detergente Liquido Biolab Matic 5 Litros Pack 2 Unidades'

Pero apareció **otro** lugar, que no es de URLs sino de manejo de error. Ver §3.

---

## 2. El UA contra el host nuevo: el fix del otro agente sigue haciendo falta

Era la pregunta explícita y la respuesta es que **no se puede volver al UA
identificable**. Cuatro intentos de cada uno sobre una ficha del host nuevo:

    DEFAULT_USER_AGENT (identificable)   0/4   14 KB, /blocked, sin JSON-LD
    BROWSER_USER_AGENT                   4/4  222 KB, con Product JSON-LD

El `BROWSER_USER_AGENT` que el otro agente puso en las fichas el 11-nov se
mantiene, y ahora está medido contra `www.lider.cl` y no solo contra
`super.lider.cl`. Hay un test que falla si alguien lo saca.

---

## 3. 🔴 El tercer problema: una ficha intermitente que tiraba la llave entera

De las **26** URLs que el sitemap da para las dos llaves nuevas, bajé las 26:

    Product         21
    HTTP 404         4   ← el adaptador ya las saltea con un warning
    ProductGroup     1

Esa última sirve HTTP 200, 242 KB, con un bloque `ProductGroup` dentro de una
lista y **ningún `Product`** — es una ficha de variantes. El adaptador levantaba
`ValueError: ficha sin Product JSON-LD`, y eso deja la **llave entera** en
`failed`: es exactamente el error que se comió 2 corridas el 11-nov.

Y es **intermitente**, que es lo que vuelve la decisión obligatoria. Sobre la
misma URL:

    3 de 3   ProductGroup
    1        Product        ← la pesqué sirviendo Product al rearmar el fixture
    5 de 5   ProductGroup

⚠️ **Acá me corrijo a mí mismo**: cuando la medí 3/3 escribí "no es transitorio",
y en una ventana más larga **flipea**. Es la misma lección que vengo aplicando a
los demás: tres intentos seguidos no dicen si algo es estable. El veredicto
honesto es 8 de 9 `ProductGroup`, intermitente.

Con `raise`, esa sola URL dejaría la llave en `failed` en ~9 de cada 10 pasadas y
sin patrón. **Ahora se saltea con un warning**, y la red para el caso que de
verdad importa —que Líder migre todo a `ProductGroup`— no es el `raise`: es el
canario, que compara los items de la llave contra su propia historia. El
adaptador tolera una ficha; la pasada entera la vigila el canario. Los otros diez
`raise` del módulo siguen cerrados, y hay un test que lo controla con un precio
fuera de rango.

---

## 4. ⚠️ El costo del descubrimiento se multiplicó por ~100, y es una decisión

Líder no solo mudó los sitemaps: los **fusionó con el catálogo entero de
lider.cl**. Las categorías más grandes del índice nuevo son
`ropa-y-accesorios-de-cama` (4.964 URLs en la muestra), `decoracion`,
`vestuario`, `calzado`, `audifonos-y-accesorios`, `repuestos`, `libros`. Es
Walmart Chile completo, no el supermercado.

Medido sobre 4 sitemaps reales (todos de 5.000 URLs, 849-854 KB):

| | |
|---|---|
| sitemaps de producto | **1.031** |
| URLs totales | **~5,15 millones** |
| peso por sitemap | **852 KB** |
| **requests por pasada, solo descubrimiento** | **1.032** |
| **bytes por pasada, solo descubrimiento** | **~858 MB** |
| a 1,0 rps (el `rate_limit_rps` de Líder) | **17 min** |
| a 0,5 rps | 34 min |
| URLs de las 2 llaves en la muestra | **26 de 56.106 (0,05%)** |

O sea el adaptador recorre 858 MB para quedarse con ~2.400 fichas, y lo hace dos
veces por día.

🔴 **Y eso cruza `db.PASS_WINDOW`, que es el detalle que decide.** Medido: la
pasada de hoy arrancó 05:48:11 y su última corrida terminó 07:41:23, o sea **113
minutos** — justo por debajo de las 2 h de la ventana (94% de ella). Sumarle los
17 min del descubrimiento de Líder la deja en **~130 min, por encima de las 2 h**.

Y la ventana no es decorativa: `db.ultima_pasada` define "una pasada" como las
corridas que arrancaron dentro de `PASS_WINDOW` de la última, así que una pasada
más larga **se parte en dos** para la guarda de volumen — el modo de falla que
`runner.pasadas_flacas` existe para ver quedaría enmascarado por una pasada
contada como dos mitades flacas.

⚠️ Me equivoqué una vez acá y queda escrito: la primera versión de esta sección
decía "la pasada ya dura 2,7 h", leyendo mal un agrupamiento por hora. Son 113
min. La diferencia cambia la conclusión de "+10% sobre algo ya excedido" a
"**esto es lo que la hace cruzar**".

**No lo resolví porque es decisión, no mecánica**, y las opciones medibles son:

1. **Cachear el índice y los sitemaps entre pasadas.** El surtido cambia lento;
   recorrer 858 MB dos veces por día para encontrar las mismas 2.400 fichas es lo
   que se paga de más. Es la que más ahorra y la que más código nuevo pide.
2. **Elegir sitemaps por nombre**: no se puede. Los nombres son
   `productSitemap<N>.xml` sin semántica, y las dos llaves no se concentran —en
   11 sitemaps repartidos por todo el rango no apareció ninguna URL de ellas.
3. **Entrar por `browseshelfSitemap.xml`** (283 KB, 1.917 URLs
   `/browse/<cat>/<sub>/<ids>`), que son páginas de listado. Mucho más barato
   para descubrir, pero habría que medir si esas páginas paginan y traen precio —
   el docstring del módulo dice que los listados `/v/` topan en 48.
4. **Aceptar los 17 min.** Es lo que esta rama hace hoy: restaura la tienda sin
   cambiar el diseño, y con el costo de cruzar la ventana. Defendible como estado
   transitorio —Líder lleva cinco días en cero y es de las que publican— pero no
   como permanente.

**Mi recomendación**: aplicar el fix y la 75 ahora, porque cinco días en cero de
la única tienda que publica es peor que una pasada partida; y poner la caché del
índice (opción 1) como lo siguiente, antes de que la ventana partida se vuelva el
estado normal. La decisión es del dueño y el número está arriba.

---

## 5. Lo que queda

- `scrapers/stores/lider.py`: el host ahora se deriva de `BASE_URL` en **un solo
  lugar** (`HOST` y `PRODUCT_SITEMAP_RE` salen de ahí). Vivía en tres que tenían
  que coincidir, y ésa es la razón por la que la mudanza costó cinco días.
- `migrations/75_lider_llaves_nuevas.sql`: los dos `store_key`. **Escrita y sin
  aplicar.** Verificada contra una base descartable propia: deja
  `aceites-y-condimentos` y `limpieza-de-ropa`, no toca `publish_enabled` y es
  idempotente al re-correrla.
- Fixture nuevo `lider_www_fichas.json`: 8 fichas reales del host nuevo más la
  ficha `ProductGroup` como control. El fixture viejo se mantiene porque sus 15
  payloads reales traen **6 agotados**, que el nuevo no tiene.
- 12 tests, y las 5 mutaciones en disco mueren: el host viejo (3 tests), el
  `netloc` desacoplado (2), la regex laxa que matchearía `categorySitemap` (2),
  el `raise` restaurado (2) y sacar el UA de navegador (1).

⚠️ **Y lo que esto NO arregla**: la serie de Líder quedó en **4 días con stock**
y el piso de la categoría pide 10. El primer candidato posible es ~10 días
después de que la ingesta se recupere, **no el 18-nov** que el repo venía
repitiendo.
