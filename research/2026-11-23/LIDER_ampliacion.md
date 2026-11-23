# Líder: investigación previa a ampliar el catálogo — 2026-11-23

Esta nota se abrió **antes de escribir la migración**. El trabajo de esta rama
no aplica cambios en producción.

## Mecanismo existente

`LiderAdapter._load_urls()` lee las llaves recibidas en `self._categories`,
recorre los `productSitemap*.xml` del `siteindex.xml` y selecciona cada URL
`/ip/<store_key>/…/<sku>` por `path[2]`. `discover()` reutiliza esa lista y
`product_from_page()` recibe `CategoryRef`; no hay una lista de categorías
codificada en el adaptador. Para dos llaves nuevas de alimentación, alcanza una
migración de datos en `store_categories`.

## Taxonomía y primera muestra

El `categorySitemap.xml` y `browseshelfSitemap.xml` guardados el 17-nov (host
actual `www.lider.cl`) muestran estas ramas bajo `/content/alimentacion/`:

| llave candidata | subramas `/browse/` vistas | URLs en 30 sitemaps del 23-nov |
|---|---|---:|
| `arroz-y-legumbres` | arroz, legumbres, semillas-y-cereales | 7 |
| `pastas-y-salsas` | pastas, salsas, lasanas | 6 |
| `galletas-y-colaciones` | galletas, cereales, barras-de-cereal y otras | 17 |
| `cereales` | avenas, cereales, granolas | 9 |
| `chocolates` | pendiente de revisar | 24 |
| `azucar-y-endulzantes` | pendiente de revisar | 2 |

La muestra del 23-nov cubrió 30 de 1.031 sitemaps distribuidos por todo el
índice, 146.106 URLs. Encontró también 31 URLs de `aceites-y-condimentos` y
47 de `limpieza-de-ropa`. Las ocho llaves estudiadas fueron disjuntas por SKU
en **esa muestra**, pero una muestra no demuestra la disjunción del catálogo.
Se compararon también los SKU de esta muestra con los **1.524 SKU históricos**
de Líder en `listings` de la base productiva (consulta de solo lectura): arroz,
pastas y galletas dieron cero cruces. El censo completo repetirá el control.

Ejemplos reales del sitemap: arroz grado 2 Canoro 1 kg
`/ip/arroz-y-legumbres/arroz-grado-2-canoro-1-kg/00079919240418` y pasta
linguini picante Tiberino
`/ip/pastas-y-salsas/pasta-linguini-picante-putanesca-tiberino-1-x-200-gr/00803281769173`.
Que el slug suene correcto no basta para prometer fichas con precio; la
validación de fichas se documentará abajo.

## Censo completo y decisión

El 23-nov entre 18:01:54 y 18:19:11 UTC se recorrieron los **1.031**
`productSitemap*.xml` del índice vivo, a 1 rps, con el `HttpClient` del repo:
**5.151.106 URLs** de sitemap. Se extrajeron los SKU del último segmento de
URLs válidas `https://www.lider.cl/ip/<llave>/…/<sku>` y se deduplicaron
dentro de cada llave. Resultado:

| llave | SKU únicos |
|---|---:|
| `aceites-y-condimentos` | 1.013 |
| `limpieza-de-ropa` | 1.594 |
| `arroz-y-legumbres` | 230 |
| `pastas-y-salsas` | 220 |
| `galletas-y-colaciones` | 751 |
| `cereales` | 226 |
| `chocolates` | 910 |
| `azucar-y-endulzantes` | 155 |

Las **28 intersecciones por pares de SKU actuales son vacías** entre esas
ocho llaves. Se compararon además todos los SKU candidatos con los 1.524
`listings` históricos de Líder en producción (solo lectura). Apareció **un
cruce histórico**: `00780223700114`, hoy
`/ip/arroz-y-legumbres/sesamo-semillas/…`, fue un listing de
`/ip/aceites-y-aderezos/sesamo-semillas/…` entre el 9 y el 12-nov. Aunque
las llaves actuales sean disjuntas, **descarto arroz** para cumplir la
regla estricta de no agrupar ante duda. Pastas, cereales, galletas,
chocolates y azúcar tienen cero cruces con el histórico.

**Elección: `pastas-y-salsas` y `cereales`, 446 SKU nuevos en el sitemap.**
Son ramas de alimentación publicadas por Líder; pasta/salsas y
avena/granola/cereales amplían alimentos no perecederos. Se eligen dos
llaves moderadas para no sumar el costo de galletas (751) o chocolates
(910) cuando la ventana ya está excedida. `cereales` también aparece como
nombre de una subrama bajo `galletas-y-colaciones`, pero la llave
`/ip/cereales/` usada aquí tiene **cero SKU compartidos** con ella; la
clasificación de Líder, no la coincidencia de nombres, decide el alcance.

Se descargaron fichas reales del host actual después del censo. El fixture
`tests/fixtures/lider_ampliacion_20261123.json` conserva cuatro bloques
`Product` JSON-LD íntegros: una ficha en stock y una agotada por cada llave.
Pastas: Bornibus a $7.610 y palmito agotado. Cereales: yoghurt con cereal a
$760 y barra de cereal agotada. Los agotados se conservan como control del
parser, que devuelve `None` y no genera observación monetaria.

## Presupuesto

La pasada completa medida duró 159 min. El sondeo de limpieza ahorra ~25 min
netos, por lo que deja ~134 min de punto de partida: **ya excede** la ventana
`PASS_WINDOW` de 120 min. Cada URL nueva suma al menos un segundo a 1 rps,
más descarga y parseo. Las 446 URLs elegidas agregan un piso de **446 s =
7 min 26 s**; la pasada estimada pasa de ~134 a **~141,4 min**, al menos
~21 min sobre la ventana. Es una estimación a partir de corridas distintas,
no una duración prometida. La ampliación no arregla esa incompatibilidad;
el coordinador debe conocerla antes de desplegar.

## Verificación antes del commit

`tests/test_lider.py`: 20 tests pasaron, incluido el recorrido de las dos
llaves nuevas con cuatro fichas reales (una en stock y una agotada por llave).
En la base descartable `ofertas_test_lider4`, `migrate.apply_all` aplicó solo
la 78; una segunda ejecución aplicó cero. La consulta de efecto devolvió
cuatro llaves: aceites, cereales y pastas activas; limpieza pausada. Repetir
el SQL de la 78 directamente también conservó esas cuatro filas y sus flags.
No se aplicó la migración en producción ni se recreó el scraper.
