# Duración real de las pasadas frente a `PASS_WINDOW`

**Consulta read-only a `scrape_runs`: 2026-11-09 15:59 UTC.** Se midió de
`MIN(started_at)` a `MAX(finished_at)` de cada recorrido completo, excluyendo
`is_partial_run`. Las corridas de una pasada empiezan una tras otra; para
separarlas se usó el reinicio del orden de tiendas, además del hueco temporal.
`PASS_WINDOW` vale **120 min** (`db.py`). Es una ventana para reconstruir y
anclar pasadas, **no un timeout que detenga el scraper**.

| Inicio UTC | Targets | Duración | Estado y lectura |
|---|---:|---:|---|
| 6-nov 15:34 | 727 | 99,1 min | Completa. |
| 7-nov 03:34 | 727 | 96,4 min | Completa. |
| 7-nov 15:34 | 727 | **167,8 min** | Completa pero degradada: 202 `failed`; Lippi 76 fallidas y 49,6 min, Mammut 56 fallidas y 37,4 min. |
| 8-nov 04:22 | 727 | 98,6 min | Completa. |
| 8-nov 16:22 | 727 | 94,2 min | Completa. |
| 9-nov 04:22 | 85 | 27,2 min hasta la última fila | Recorrido interrumpido en Jumbo; una fila seguía `running`. |
| 9-nov 04:54 | 802 | **99,3 min** | Nuevo recorrido completo, terminó 06:33. |

La agrupación ingenua por huecos de 120 min junta los **dos** recorridos del
9-nov y da 887 targets / 130,8 min. Eso **no** es una pasada de 130,8 min: el
orden volvió de Jumbo a Andesgear a las 04:54. La 54 se aplicó a las
13:43 UTC, después del recorrido completo de las 04:54, así que la duración
de ABC y Tricot **aún no está en estas pasadas**. La proyección previa de
110 min sobre 120 no sustituye esa medición posterior.

El 7-nov, una sola pasada sí excedió la ventana en 47,8 min. El cálculo de
`db.ultima_pasada` busca el menor `started_at` dentro de las últimas 2 h desde
el último target: tomó 16:22:55 en vez del inicio real 15:34:51, un corrimiento
de **48,1 min**. La siguiente pasada arrancó a las 04:22:55, doce horas desde
esa ancla artificial. El 9-nov, la unión de intentos produce una ancla
04:33:37, que tampoco es el inicio de ninguno de los dos. Por tanto, el
riesgo afecta la cadencia y la reconstrucción de volumen, incluso cuando el
recorrido completo reanudado tarda menos de 120 min.

La migración 56 de Spacestore suma solo **una llave, cuatro requests y ~8 s**
según la medición de su JSON. Ese costo marginal no explica los desbordes
observados, pero tampoco los resuelve. **No hay evidencia de una pasada
completa con ABC, Tricot y Spacestore juntos.** Antes de aplicar la 56 o
ampliar sus colecciones, medir una pasada completa con la 54 en producción y
decidir cómo preservar un ancla correcta cuando una pasada supera 120 min o
se reinicia a mitad. Cambiar `PASS_WINDOW` o la guarda de volumen es decisión
del dueño.

## Primera pasada tras la 54, todavía en curso

A las **16:47 UTC** empezó a observarse el recorrido iniciado 16:33:37:
61 targets de seis tiendas, hasta Falabella. ABC había escrito 820/820
observaciones y quedó `partial` porque la página inicial declaró 821
(`canario: 820 de 821`); una diferencia de un producto durante la paginación
no es una medición de duración ni justifica cambiar la guarda. Tricot aún no
había sido alcanzada. **No se infiere cuánto durará** esta pasada desde sus
primeros 13,5 min; la duración completa con la 54 queda pendiente de medir
cuando termine.
