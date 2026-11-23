# Líder: diagnóstico del cero y costo del descubrimiento — 2026-11-19

## Efecto medido en `scrape_runs`

Consulta de solo lectura el 19-nov, sin truncar `error` en la consulta:

| inicio UTC | llave | estado | items | duración | error |
|---|---|---:|---:|---:|---|
| 17-nov 18:35 | aceites-y-condimentos | ok | 443 | 38,6 min | — |
| 17-nov 19:13 | limpieza-de-ropa | ok | 460 | 31,5 min | — |
| 18-nov 07:58 | aceites-y-condimentos | partial | 41 | 20,4 min | HTTP 520 en ficha Deleyda |
| 18-nov 08:18 | limpieza-de-ropa | partial | 0 | 26,9 min | canario: 0 items |
| 18-nov 20:38 | aceites-y-condimentos | partial | 34 | 21,8 min | HTTP 520 en ficha aceite de coco |
| 18-nov 21:00 | limpieza-de-ropa | partial | 0 | 26,9 min | canario: 0 items |
| 19-nov 09:20 | aceites-y-condimentos | ok | 301 | 36,0 min | — |
| 19-nov 09:56 | limpieza-de-ropa | partial | 0 | 26,9 min | canario: 0 items |

La 75 anduvo **una pasada**. La última duró **62,9 min para 301 items**, no
47,3 min; los 47,3 fueron una parcial cortada por 520. La sana del 17 consumió
**70,1 min** para 903. Una parcial subestima el costo sano.

## El 520 y el muro

Sonda con `HttpClient` del proyecto, un solo proceso, `rps=1.0` y
`max_retries=0`: **26 requests**. Doce fueron índice y ficha de control con UA
actual y headers completos, cuatro fechas de sitemaps/304, cuatro a las dos
URLs exactas de los 520 con UA actual, seis a las mismas con `BROWSER_HEADERS`.
Las URLs exactas dieron:

| ficha | UA actual, 2 intentos | headers completos, 3 intentos |
|---|---|---|
| Deleyda Gold | ficha real 227.780 B; muro `Robot or human?` 14.404 B | muro, muro, ficha real 227.880 B |
| aceite de coco Terra | 404; muro 14.404 B | muro, muro, 404 |

La misma URL alterna entre contenido, muro y 404. **Hay bloqueo intermitente
explícito**, también con headers completos; cambiarlos no lo cura. No apareció
520 en la sonda, así que no podemos adjudicar ese código al borde o al origen.
Tampoco es una caída estable: las fichas respondieron después. `HttpClient` no
reintenta 520 (`RETRYABLE_STATUS` no lo incluye); ese archivo es del otro agente.

`HttpClient.get_text` no expone el status exacto de un éxito; solo garantiza
200 o 206. Por eso el diagnóstico nuevo informa **`status=200|206`** para
cuerpos recibidos, y los `FetchError` conservan 404/520 exactos. Para guardar
200 frente a 206 habría que coordinar un cambio de la API compartida.

## Instrumentación preparada

`LiderAdapter.discover` registra en una excepción corta la llave, URLs
esperadas, 404, fichas sin precio, tamaño UTF-8, título, tipos JSON-LD y 120
caracteres de texto. El runner persiste los primeros **500 caracteres** en
`scrape_runs.error`; la muestra va antes de la URL y nunca incluye HTML entero.
Así se distinguen muro (`Robot or human?`), ficha real agotada (`Product`) y
cambio de estructura (`ProductGroup` u otro tipo).
Si el cero ocurre antes, por índice o sitemap inválido o sin URLs de la llave,
el error guarda también status aceptado, tamaño y muestra del cuerpo o una URL
del sitemap, además del número de mapas y URLs recorridas.

Si hay fichas válidas y muro, el adaptador conserva las válidas y al terminar
levanta error: el runner marca `partial` con el conteo del muro. Antes podía
cerrar `ok` tras saltear páginas de bloqueo como si fueran fichas sin `Product`.
Si hay cero, quedará `failed` en vez de `partial` para persistir el diagnóstico;
eso excluye ese cero de la historia del canario, sin perder observaciones. Hay
que mirar la primera pasada real tras desplegar.

**Control:** 17 tests de Líder pasan. Al mutar en disco `if blocked` para que
no levantara, el test con una ficha real y una bloqueada falló con
`DID NOT RAISE ValueError`; restaurado el código, volvió a pasar.

## Tres caminos para el dueño

`db.PASS_WINDOW` es **2 h** y `curation.MAX_AGE_HOURS` es **13 h**. El prompt
midió una pasada completa de **159 min**, 39 por encima de la ventana. Los
caminos atacan el costo del descubrimiento, no la inestabilidad de las fichas.

| camino | tiempo | frescura y costo |
|---|---|---|
| Aceptar la partición | Ahorro **0**; Líder costó 47,3 min en parcial, 62,9 en la última y 70,1 en la sana. | Precio de SKU accesible cada 12 h; `ultima_pasada` puede contar una pasada de más de 2 h como dos grupos y enmascarar bajo volumen. Persiste riesgo frente a caducidad de 13 h. Sin código nuevo. |
| Caché con `If-Modified-Since` | Si índice da 304, evita **1.031 sitemaps y al menos 17,2 min** de espera a 1 rps, más transferencia y parseo. Si cambió, ahorra casi cero en esa pasada. Restar solo ese piso a 159 deja **~142 min**. | Snapshot persistente y reemplazo atómico; `HttpClient` hoy trata 304 como `FetchError`, así que hace falta manejo local o coordinar API. El 19-nov el índice y tres sitemaps aún declaraban `Last-Modified` del **17-nov**, y el índice respondió 304. La hipótesis de regeneración diaria no está confirmada para estos dos días; no se puede prometer que cada mañana cambie ni que siempre se ahorre. |
| Descubrimiento fuera de la pasada | Quita al menos **17,2 min** del primer target cuando el índice cambia. Líder sano bajaría de 70,1 a **≤52,9 min**; la última, de 62,9 a **≤45,7**. El total de 159 quedaría **≤141,8 min** usando solo ese piso: no garantiza volver bajo 120. | Job separado y snapshot durable por llave con fecha y promoción atómica. Si falla, el scraper usa URLs viejas o no tiene lista; nuevos SKU esperan al siguiente snapshot y luego hasta 12 h a la pasada, posiblemente más si falla el job. SKU ya conocidos siguen refrescando precio cada 12 h. Dos procesos simultáneos duplican rps porque el limitador es por proceso: requieren horario sin solapamiento o presupuesto compartido. El canario debe conocer la edad del snapshot para no comparar poblaciones distintas. No se escribió este diseño: es elección del dueño. |
| Ampliar las llaves de catálogo | El descubrimiento de 1.031 sitemaps ya se paga, pero cada ficha adicional agrega **al menos 1 segundo** a 1 rps, más transferencia y parseo. Agregar 1.700 fichas cuesta **≥28 min por pasada**; no reduce los 159 min de la pasada completa. | Es la única de las cuatro opciones que puede subir el número de candidatos si 903 SKUs resultan insuficientes. Exige medir taxonomía y disjunción sobre SKU reales antes de elegir llaves. El tope nuevo de **5 posts por tienda y tema** limita el beneficio visible; no se agregaron llaves. Ver medición posterior abajo. |

El `Last-Modified` del índice y tres sitemaps seguía en 17-nov
02:07–02:27 UTC el 19-nov. Es evidencia de estos recursos, no garantía de
calendario para el futuro.

**Criterio de verificación fijado el 19-nov:** las dos filas de Líder en
`scrape_runs`, con `items_seen`, `status` y `error` completos. Un muro debe
dejar `title="Robot or human?"` y `bytes=14404`; ningún cero debe quedar solo
como `canario: 0 items`.

## Seguimiento del 19-nov: ¿alcanzan 903 fichas para el tope de 5?

Medido contra la base a las **~15:00 UTC**, antes de la primera pasada con el
diagnóstico nuevo. `MAX_PER_STORE_PER_DAY=5` se aplica por destino, y las dos
llaves de Líder van a `supermercado` (θ 0,250, historia mínima 10 días).
La última fila de Líder en `scrape_runs` seguía empezando a las **09:56 UTC**;
no había todavía una corrida posterior al despliegue de las 14:31 UTC. En ese corte, el efecto real del diagnóstico nuevo seguía pendiente; no
se interpreta el `canario: 0 items` anterior como un fallo del código
desplegado.
El timer transitorio `ofertoon-lider4-postpass.timer` programado para las
23:00 UTC se detuvo a las **16:08 UTC del 19-nov**, antes de ejecutarse. La
primera pasada real terminó a las 23:58 UTC. La verificación manual, extendida
a siete pasadas hasta el 23-nov, está en [LIDER_postdeploy_auto.md](LIDER_postdeploy_auto.md).
No se disparó scraping ni se tocaron servicios para medirla.

- Líder tiene **1.478 listings acumulados**, pero la pasada sana del 17-nov vio
  **903**. De éstos, **811 se vieron por primera vez el 17-nov**. El 19-nov, el mayor
  `listing_baselines.n_days` era **6**; **0 de 1.478** tenían 10 días y
  **0 candidatos** de Líder se habían persistido. No había tasa propia madura. Aun si
  la ingesta fuese diaria desde ahora, los 811 nuevos no llegarían a diez días
  distintos antes del **26-nov**; cada día perdido mueve esa fecha.
- Para no confundir corridas dobles con ofertas distintas, la comparación usa
  **listings distintos aceptados por día**, divididos por **listings distintos
  observados ese día** en `supermercado` de cada tienda. Multiplicar esa tasa
  por 903 supone una muestra uniforme de su surtido: es una escala ilustrativa,
  no una predicción de los precios de Líder. El detector y θ son los reales;
  el recorte de 13 h, cooldown y competencia del ranker pueden bajar los posts.

| tienda de referencia | observados/día | aceptados distintos/día, 14–19 nov | escala a 903 fichas | días cuya escala llega a 5 |
|---|---:|---:|---:|---:|
| Jumbo | 10.840–10.865 | 17–29 | **1,4–2,4** | **0/6** |
| Santa Isabel | 4.909–5.065 | 4–11 | **0,7–2,0** | **0/6** |
| Tottus | 7.464–7.763 | 31–158 | **3,6–18,5** | **5/6** |
| Unimarc | 6.793–6.812 | 0–12 | **0–1,6** | **0/6**; aún está madurando |

Con una frecuencia de ofertas como Jumbo o Santa Isabel, **903 fichas no
sostendrían cinco candidatos distintos diarios**. Con la de Tottus, sí en la
mayoría de estos seis días. El surtido de Líder son aceites y limpieza, así que
no se puede suponer que se comporte como ninguna de ellas. Para alcanzar cinco
al ritmo mediano de Jumbo harían falta **~2.600 fichas observadas y maduras**;
al de Santa Isabel, **~3.100**. Esos son órdenes de magnitud, no metas: podrían
requerir **~1.700–2.200 fichas adicionales**, o **≥28–37 min de requests por
pasada** solo por el límite de 1 rps, y agravarían el problema de tiempo.

La conclusión accionable es condicional: **optimizar el descubrimiento no
crea ofertas**. Primero hay que estabilizar las dos llaves y acumular 10 días
distintos de precios por SKU; entonces se mide la tasa propia de aceptados por
903 observados y se decide si vale pagar más catálogo. No se cambió el tope, la
cuota, θ ni las llaves.
