# Llaves activas que nunca emitieron — corte 17-nov-2026

Consulta de solo lectura a `scrape_runs` cruzada por
`(store_id, category_id, store_key)` con `store_categories.is_active`, y
contraste con `scripts/llaves_muertas.py` de la rama `feat/magento-canario`.
Resultado: **151 llaves**, **3.594 corridas**, **cero items acumulados** desde
el 6 o el 9-nov. La migración [76](../../migrations/76_desactivar_llaves_sin_items_no_estacionales.sql)
está preparada, **sin aplicar**. No se pidieron páginas nuevas ni se cambió
`publish_enabled` para preparar la 76. Las ocho rutas de nieve se comprobaron
después por separado en [LLAVES_NIEVE_HTTP.md](LLAVES_NIEVE_HTTP.md).

El script informa 152 «nunca» porque incluye `cortavientos-kids`, ya
inactiva por la 73; el cruce con `is_active` deja las 151 de esta decisión.

| Tienda | Cero activas | Desactivar en 76 | Conservar |
|---|---:|---:|---:|
| `mammut` | 34 | 19 | 15 |
| `marmot` | 42 | 11 | 31 |
| `newbalance` | 9 | 5 | 4 |
| `sparta` | 5 | 4 | 1 |
| `thenorthface` | 26 | 8 | 18 |
| `trekbikeschile` | 23 | 8 | 15 |
| `speedo` | 3 | 0 | 3 |
| `lippi` | 7 | 0 | 7 |
| `nomades` | 2 | 0 | 2 |
| **Total** | **151** | **55** | **96** |

Se desactivan únicamente rutas sin indicio de temporada en el nombre, con
**18 o 24 corridas en cero**. Cada terna y su motivo están enumerados en el
header de la 76. Una guarda `NOT EXISTS` impide desactivar una llave que
empiece a emitir antes de aplicar la migración; si eso pasa, el ahorro real
será menor que el previsto. El cambio es reversible y no borra series ni
corridas. Una llave desactivada **no se reactivará sola** si la tienda la
rellena después.

## Por qué quedan 96

- **72 con reposición de temporada plausible**: nieve/ski, abrigo, alta
  montaña, línea infantil, camping o vestuario de temporada. En Marmot hay
  **17 rutas cuyo prefijo es `ni-os/`** y **19 que contienen `ni-os` en cualquier
  parte**, no 18 rutas de nieve. Las dos adicionales son
  `equipamiento/mochilas/mochilas-para-ni-os` y
  `equipamiento/sacos-de-dormir/sacos-para-ni-os`. En todas las tiendas hay
  ocho llaves de nieve/ski en cero histórico, cuatro de Marmot; dos de esas
  cuatro también empiezan por `ni-os/`, así que los grupos se solapan.
  Por prudencia también se conservaron otras rutas
  infantiles y de abrigo. Esto es una hipótesis de reposición, no una prueba
  de que volverán a tener productos.
- **17 de rotación**: 15 rutas Trek de modelos, familias o niños, que pueden
  repoblarse al cambiar el catálogo, y dos destinos de Nomades (`madrid`,
  `roma`), cuyas ofertas cambian. Cero hoy no demuestra una categoría muerta.
- **7 de Lippi**: la deduplicación puede usar esas llaves si una anterior
  falla. La [investigación previa](../2026-11-11/LIPPI_llaves_cero.md) ya
  mostró que cinco de las trece sospechosas sí aportaron items cuando cambió
  el orden efectivo de cobertura; solo `cortavientos-kids` se retiró en la 73.

El informe `research/2026-11-17/MAGENTO_dos_patrones.md` de la rama
`feat/magento-canario` comprobó en vivo **tres URLs de Marmot** con categoría
válida y listado vacío.
No documenta una prueba HTTP individual de las 151. Las demás se clasificaron
con su serie de 18/24 corridas en cero y la ruta; el hecho de que todos los
adaptadores Magento deduplican entre llaves deja un riesgo residual de que
alguna sea respaldo futuro. Por eso la selección es conservadora y la 76
incluye la guarda de emisión positiva.

## Efecto medible por pasada

Con dos pasadas diarias, desactivar las 55 ahorraría **55 corridas de llave
por pasada, ~110 al día**, y dejaría **96 llaves históricamente vacías**
(~192 corridas al día). Cada una de las elegidas usa al menos una petición
HTTP por corrida; el ahorro exacto de peticiones no está registrado en
`scrape_runs`.

En la **última corrida de cada una** de las 151, había **61 `partial` por
canario** y **6 `failed` de Lippi por `FetchError`**; las demás quedaron `ok`
con cero items. Entre las 55 elegidas había 18 de esos `partial`. Si se
aplicara solo la 76 y se repitiera exactamente el estado observado, quedarían
**43 alarmas de canario y 6 fallos de Lippi por pasada** entre estas llaves.
El arreglo pendiente de `runner.py` convierte en `ok` las llaves cuya mediana
histórica también es cero: **esas 43 alarmas de canario desaparecerían por el
arreglo**, sin que la 76 pueda adjudicarse esa mejora. Los seis fallos de
Lippi son otra causa. La cifra «302 al día» del encargo mide ejecuciones de
llave, **no 302 alarmas**.

## Decisión del dueño para las rutas estacionales

1. **Mantenerlas mapeadas.** Se detecta automáticamente una reposición, a
   cambio de hasta 72 corridas de llave por pasada mientras estén vacías.
2. **Desmapearlas ahora y programar revisión en mayo.** Ahorra esas corridas,
   pero una reposición anterior a la revisión queda invisible y depende de
   que alguien recuerde reactivarlas.
3. **Cadencia reducida con reactivación automática.** Una comprobación
   programada, por ejemplo mensual y respetando `robots.txt`, consultaría
   solo las llaves dormidas y reactivaría las que vuelvan a emitir. Evita la
   dependencia de un recordatorio, pero requiere diseñar y desplegar un
   mecanismo nuevo. **No se implementó ni se eligió ninguna opción.**

La [comprobación HTTP posterior](LLAVES_NIEVE_HTTP.md) resolvió el estado actual
de las ocho rutas de nieve/ski: cinco categorías vacías válidas y tres con
productos. Todas siguen mapeadas; la decisión general sobre las otras rutas
estacionales permanece abierta.
