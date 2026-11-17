# Lippi: reevaluación de trece llaves ruidosas — 2026-11-17

## Por qué el diagnóstico del 11-nov ya no alcanza

Las trece llaves tenían cero `items_seen` en sus primeras 13 corridas, pero
`LippiAdapter.dedupe_across_categories=True`: la corrida cuenta productos
**emitidos**, no filas de la colección. Si una llave anterior emitió el mismo
producto, esta llave suma cero aunque su URL sirva un listado válido. El
canario marca cero como `partial` después de tres corridas incluso cuando la
mediana histórica también es cero.

Consulta de solo lectura a `scrape_runs` el 17-nov: las trece tienen 24
corridas cada una. **Cinco ya emitieron productos** cuando el dedupe no los
había consumido en llaves anteriores:

| Llave | Corridas con emisión | Items acumulados |
|---|---:|---:|
| `sandalias-ninos` | 1 | 30 |
| `zapatos-ninos` | 3 | 37 |
| `insulados-ninos` | 1 | 50 |
| `impermeables-ninos` | 1 | 92 |
| `zapatos` | 1 | 53 |

Son respaldo real cuando otra llave falla; **desactivarlas perdería ingesta**.
Las otras ocho siguen con cero acumulado. Una de ellas,
`cortavientos-kids`, falló en las 24 corridas: **15 `NotAListingPage`** con
página 1 vacía y **9 `FetchError`** durante la degradación general. La
investigación original de la migración 45 también midió cero productos en
su fuente. Una comprobación focalizada el 17-nov con `HttpClient`, tras diez
minutos sin peticiones, obtuvo `products: []` en la página 1 y la ficha
`/collections/cortavientos-kids.json` devolvió la colección con ese mismo
handle: **la URL existe y la colección está vacía**, no es un handle mal
escrito ni una página que el parser no entienda.

Las **otras siete** con cero acumulado (`botas-mujer`, tres `botines-*`, dos
`sandalias-*` y `zapatillas-ninos`) tuvieron al menos una corrida completa
con estado `partial` y motivo exclusivo del canario por cero items. La última
de `botas-mujer` fue el 17-nov; las demás, el 12-nov. Eso descarta una página
1 vacía o una excepción del parser en esas corridas: la fuente entregó un
listado, pero el adaptador no emitió productos para ese target. En las seis
colecciones sondeadas en vivo se comprobó que sí había productos válidos;
`zapatillas-ninos` queda sin comprobación de su contenido actual por el 429.

## La regresión que ahora domina Lippi

| Pasadas UTC | `ok` por pasada | `failed` por pasada | Items por pasada |
|---|---:|---:|---:|
| 11-nov | 63, 63 | 1, 1 | 3.443, 3.458 |
| 12-nov | 63, 62 | 1, 1 | 3.472, 3.465 |
| 13-nov | 4, 3 | 60, 68 | 1.623, 631 |
| 14-nov | 2, 4 | 69, 63 | 759, 932 |
| 15-nov | 3, 3 | 70, 66 | 379, 734 |
| 16-nov | 4, 4 | 62, 69 | 730, 715 |
| 17-nov mañana | 2 | 70 | 708 |

Son 76 llaves por pasada. No hay ninguna corrida activa al medir el 17-nov.
Entre el 13 y el 17-nov, Lippi acumuló **597 `failed` en 684 corridas**; de
las otras tiendas, solo SP Digital superó 30 fallos en ese intervalo (72 de
135). Por tanto, no parece una caída general de todo el scraper.
`scrape_runs.error` guarda `FetchError: ... agotados 3 reintentos` sin el status
HTTP final. Una sonda aislada con el `HttpClient` del proyecto el 17-nov sí
observó **HTTP 429** después de seis listados válidos. Eso prueba un 429 en la
sonda, no que todos los fallos desde el 13-nov tuvieran ese status.
El contenedor del scraper fue recreado a las 13:18 UTC del 17-nov, así que los
logs de la pasada de la mañana ya no están en el contenedor actual. A las
13:35 UTC se verificó que `python -m scrapers.runner` estaba ejecutándose,
pero `scrape_runs` aún tenía **cero corridas desde la recreación**. No se
reinició ni se disparó el servicio desde esta investigación.

El 7-nov fue un incidente anterior y más amplio: Lippi hizo 62 `ok`, 13
`partial`, 1 `failed` y 3.457 items por la mañana; en la tarde sus 76 llaves
fallaron. En ese mismo recorrido fallaron 56 de Mammut, 24 de Kruuse y otras
tiendas. Los logs ya no guardan el status HTTP de entonces; no se le atribuye
una causa concreta.

## Comprobación del origen y decisión

La sonda usa `HttpClient`, sin `curl`, después de verificar que no corre ninguna
pasada. El primer intento a 0,5 rps devolvió listados válidos para
`botas-mujer` (17 productos), `botines-hombre` (113), `botines-mujer` (113),
`botines-ninos` (41), `sandalias-hombre` (38) y `sandalias-mujer` (27), y luego
HTTP 429 en `sandalias-ninos`. Todos los IDs válidos de esas seis colecciones,
salvo un producto nuevo de `botines-mujer`, ya tenían listing de Lippi en la
misma categoría interna. El campo `fresh_this_pass` de la primera sonda era
impreciso: buscaba observaciones desde el 11-nov sin fecha de término y, al
correr el 17-nov, incluía seis días. No se usa como prueba de la pasada del
11-nov.

Después de una pausa superior a diez minutos se intentó una segunda sonda a
**0,1 rps**, sin reintentos. `botas-mujer`, `botines-hombre` y
`botines-mujer` volvieron a servir listados válidos; la cuarta solicitud,
`botines-ninos`, recibió **HTTP 429** y la sonda se detuvo. En la pasada del
11-nov, 17 de 17, 112 de 113 y 112 de 113 IDs actuales de esas tres llaves
respectivamente ya tuvieron una observación en la base. El resultado parcial
queda en `lippi_13_probe_result.json`, con el intervalo temporal acotado a la
pasada del 11-nov. El script guarda cada llave antes de avanzar para no repetir
las solicitudes que sí terminaron.

El 429 aun a 0,1 rps impide consultar hoy los trece listados. La comprobación
focalizada confirmó que `cortavientos-kids` existe y está vacía; sus **15
respuestas vacías** históricas y cero emisiones respaldan retirar **solo esa
llave** mediante la migración 73. La
migración queda preparada y **sin aplicar**. Su efecto esperado en una pasada
sana es **1 alarma menos de las 13 originales**, o **2 al día**; en la pasada
degradada del 17-nov quitaría uno de 70 `failed`. No se atribuye esa mejora a
las otras doce llaves. Las cinco que ya emitieron siguen activas; las siete
restantes no se desactivan sin probar su cobertura y su papel de respaldo.

La regresión del 13-nov es un problema separado y mayor: una pasada que antes
ingería ~3.450 items de Lippi quedó en 379–932 desde el 14-nov. Bajar la tasa
de 0,5 a 0,1 en esta sonda no evitó el 429; no se cambia la tasa de producción
por esa prueba. Hace falta diagnosticar el acceso de la tienda sin solapar la
pasada ni seguir pidiendo al host mientras responde 429.

## Tráfico innecesario corregido en el adaptador

El adaptador Shopify compartido seguía pidiendo la página siguiente aunque la
actual trajera menos del límite de 250. En una hoja de Lippi con 17 productos
eso producía un GET de página 2 vacía. La investigación de la migración 45
registra 76 hojas; casi todas tenían menos de 250 productos, así que había
aproximadamente **una petición vacía por llave y pasada sana**. Se habilitó
`stop_on_short_page` **solo en `LippiAdapter`**, conservando el comportamiento
de las otras tiendas Shopify. El test usa una respuesta real recortada como
página corta y una página sintética llena como control: una petición frente a
dos. Al desactivar el flag en el archivo real el test falló; restaurado, 44
tests Shopify pasaron.

La reducción de peticiones es una consecuencia del código y del tamaño de las
hojas, **no una recuperación de producción medida**: el 429 reapareció incluso
a 0,1 rps después de tres listados. La primera pasada que ejecute esta versión
debe verificarse en `scrape_runs` antes de atribuirle un efecto sobre la ingesta.
