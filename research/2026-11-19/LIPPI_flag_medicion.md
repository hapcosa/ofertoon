# Lippi con el flag prendido: la huella bajó 4,6× y la cobertura cayó con ella

Medición en curso, escrita el **2026-11-19 a las 13:45 UTC** con **dos** pasadas
con el flag. Todo desde `scrape_runs`; **cero requests a Lippi**.

**La §4 es una predicción registrada antes de ver las pasadas 3 y 4**, para que
sirvan de test y no de ajuste.

---

## 1. El flag está vivo, y eso no se discute

Desplegado el 18-nov 14:34 UTC. Verificado dentro del proceso que corre
(`docker exec` → `LippiAdapter.skip_retry_on_429 is True`) y, sobre todo, en el
efecto: **la duración de una corrida fallada**, que es la firma de no reintentar.

    pasada                    llaves  ok  con_items  items  dur_min  dur_failed
    2026-11-13 06:00 (sin)      76     4     15      1.623   14,2      10,7 s
    2026-11-13 18:00 (sin)      76     3      7        631   13,3      10,6 s
    2026-11-14 06:00 (sin)      76     2      6        759   13,7      10,5 s
    2026-11-14 18:00 (sin)      76     4     12        932   14,2      10,7 s
    2026-11-15 06:00 (sin)      76     3      5        379   13,2      10,6 s
    2026-11-15 18:00 (sin)      76     3      9        734   13,7      10,5 s
    2026-11-16 06:00 (sin)      76     4     13        730   14,2      10,6 s
    2026-11-16 18:00 (sin)      76     4      6        715   13,3      10,5 s
    2026-11-17 06:00 (sin)      76     2      5        708   13,8      11,1 s
    2026-11-17 19:00 (sin)      75    10     10        580   11,7      10,5 s
    2026-11-18 08:00 (sin)      75    11     11        604   11,4      10,7 s
    ────────────────────────────────────────────────────────────────────────────
    2026-11-18 21:27 (FLAG)     75     3      3        481    2,5       2,0 s
    2026-11-19 10:23 (FLAG)     75     3      3        337    2,5       2,0 s

Los `failed` caen de **10,5-11,1 s a 2,0 s** y la dispersión colapsa (1,7-2,1
contra 9,3-15,7). La pasada entera pasa de **11,4 a 2,5 minutos**. La huella
medida es de **~78 requests** contra los ~293 de antes, que es lo que el diseño
prometía.

⚠️ **`ok` sola engaña: la métrica correcta es `con_items`** —llaves con
`items_ok > 0`—, porque las `partial` también traen items. Antes del 17-nov las
pasadas tenían 2-4 `ok` pero **5-15 llaves con items**. Es el mismo error que
`ROCKFORD_PRAT_429.md` §0 corrigió contando solo `failed`, y acá habría
exagerado el efecto del flag en la dirección contraria.

---

## 2. No recuperó ninguna llave: entra una sola rotativa

Las dos llaves estables —`botines` (~297 items) y `botas` (18)— entran en todas
las pasadas, con flag y sin flag. Lo que cambia es la cola rotativa:

    pasada              llaves rotativas con items
    17-nov 20:15 (sin)  8   (zapatillas-ninos 65, gorros 37, guantes 36, plumas-hombre 43, …)
    18-nov 08:54 (sin)  9   (zapatillas-ninos 65, insulados-ninos 51, cortaviento-hombre 36, …)
    18-nov 21:27 FLAG   1   (polar-y-chiporros-mujer 166)
    19-nov 10:23 FLAG   1   (petos-mujer 22)

El conjunto **sigue rotando** —`polar-y-chiporros-mujer` y `petos-mujer` no
habían traído nada en las pasadas previas—, así que la rotación no era un efecto
de los reintentos. Lo que se perdió es el **ancho** de esa cola.

Y los 429 **subieron**: de 60-61 por pasada a **68**.

---

## 3. El mecanismo, medido sobre los datos que ya estaban guardados

La hipótesis del encargo original era el **lazo**: los reintentos sostienen el
throttle, sacarlos lo afloja. `LIPPI_presupuesto.md` §2 ya había mostrado que el
dato de adentro de la pasada no la sostiene. Ahora hay una hipótesis rival, y se
puede contrastar **sin esperar una sola pasada más**: los reintentos no eran
desperdicio, eran **el mecanismo por el que las llaves rotativas entraban**.

La duración de cada corrida delata cuántos intentos hicieron falta: con
`rate_limit_rps = 0,5` un request se espacia 2 s, y el backoff suma 1+2+4 = 7 s,
así que una llave que agota los tres reintentos tarda 9-13 s — exactamente las
`failed` medidas. Clasificando las **99 corridas que trajeron items** en las 11
pasadas sin flag, según si su **primera página** se resolvió al primer intento:

| | corridas | items |
|---|---:|---:|
| **A.** primera página al 1.er intento → sobreviviría al flag | 39 | 4.295 |
| **B.** necesitó reintentos → el flag la mata | **60 (61%)** | **4.100 (49%)** |

    A. ok      30 corridas  3.662 items   dur 0,4-6,1 s
    A. partial  9 corridas    633 items   dur 11,5-12,8 s  (la 1ª página rápida,
                                                            la última agotada)
    B. ok      20 corridas    964 items   dur 4,0-23,2 s
    B. partial 40 corridas  3.136 items   dur 13,0-23,0 s

**El 61% de las corridas que traían items, y el 49% de los items, dependían de un
reintento.** Una `ok` de una sola página que tarda **23,2 s** es precisamente una
llave que recibió 429, esperó, reintentó y **pasó**. Con el flag esa llave muere
en 2 s.

---

## 4. La predicción, registrada antes de las pasadas 3 y 4

Si el mecanismo es ése, el flag deja a Lippi en lo que la clase A aporta por
pasada, y nada más:

    llaves con items por pasada   39 / 11 pasadas = 3,5
    items por pasada           4.295 / 11 pasadas =  390

Contra lo ya observado con el flag: **3 y 3** llaves con items; **481 y 337**
items (media 409). Coincide en las dos magnitudes.

🔴 **Lo que las pasadas 3 y 4 tienen que mostrar si esto es correcto**: llaves con
items **clavadas en 3-4**, items entre **~300 y ~500**, y **ninguna** vuelta a los
5-15 de antes. Si en cambio aparece una pasada con 8+ llaves, el mecanismo está
mal descrito y esta sección se cae.

---

## 4bis. El costo traducido al producto: la maduración se detiene

Las llaves y los items son medios; el producto es **la serie de precios**. Y ahí
el efecto es más nítido que en cualquier otra métrica.

Recomputado desde `price_points` —días distintos **con stock**, el criterio de
`pricing/baselines.py`, nunca leyendo `listing_baselines.n_days` que se
sobreescribe—, para cada pasada se puede contar cuántos de los listings que tocó
**ya estaban maduros** (≥10 días, el piso de la migración 53) y cuántos no:

    pasada                 observados   ya maduros   inmaduros tocados
    2026-11-15 18:00 (sin)     734         309            390
    2026-11-16 06:00 (sin)     730         310            380
    2026-11-16 18:00 (sin)     715         309            250
    2026-11-17 06:00 (sin)     708         314            362
    2026-11-17 19:00 (sin)     580         323            219
    2026-11-18 08:00 (sin)     604         356            142
    ───────────────────────────────────────────────────────────────────
    2026-11-18 21:27 (FLAG)    481         308             20
    2026-11-19 10:23 (FLAG)    337         307             30

🔴 **Los listings inmaduros que una pasada alcanza a tocar caen de 142-390 a
20-30**, o sea entre 7× y 13× menos. El motivo es estructural y no es ruido: las
llaves que sobreviven al flag son **las que ya están maduras** —`botines` y
`botas` se observan todos los días desde el 6-nov—, así que la pasada gasta sus
~78 requests re-confirmando series que ya cruzaron el piso y casi no toca las que
todavía lo necesitan.

**Sin sesgo de ventana**: la primera observación de Lippi es del **2026-11-06**,
13,5 días atrás, así que **toda su historia entra en los 60 días** y el conteo de
días previos de cada listing es exacto, no truncado.

⚠️ **Lo que esto NO dice.** Cuántos listings *cruzan* el piso en una pasada es
ruido puro con el flag puesto, y conviene no confundirlo con lo de arriba: la
pasada del 18-nov hizo cruzar **153** (le tocó `polar-y-chiporros-mujer`, 166
listings que venían de 9 días) y la del 19-nov **0** (le tocó `petos-mujer`, 22
listings que no estaban al borde). Depende enteramente de qué llave rotativa
salga. Lo que sí es estable es el estancamiento del padrón inmaduro.

Y el estado de la serie al **2026-11-19**, para fechar: de los 3.612 listings de
Lippi con historia, **817 maduros**, **1.083 en exactamente 9 días**, 1.533 en
6-8 días, 179 en 1-5. El 17-nov eran 558 maduros y 1.173 al borde — la
maduración venía avanzando y es justo lo que el flag frena.

---

## 5. Lo que ya se puede decir, y lo que no

**Se puede decir**, con las dos pasadas y el análisis retrospectivo:

1. El flag **hace exactamente lo que prometía en la huella**: 293 → ~78 requests,
   11,4 → 2,5 min. Eso está confirmado y no depende de más pasadas.
2. **No recuperó ninguna llave.** Era el resultado que el encargo anticipaba como
   posible, y es el que salió.
3. **Además cuesta cobertura**, y el costo tiene mecanismo medido: los reintentos
   rescataban el 61% de las corridas con items.
4. **Y el costo cae donde más duele**: los listings inmaduros tocados por pasada
   bajan de 142-390 a 20-30 (§4bis), porque lo que sobrevive al flag son las dos
   llaves que ya están maduras. La maduración de Lippi se frena.

**No se puede decir todavía**: si el límite de Lippi cede por ventana larga. Esa
era la única razón por la que valía la pena intentarlo, y necesita días, no
pasadas. Los 429 subiendo de 60-61 a 68 no es alentador, pero dos pasadas no
miden una ventana larga.

**La decisión que esto le deja al dueño** —y es del dueño, no del agente—: el flag
compra una huella 3,8× menor a cambio de **~60% de las corridas que traían items**.
Si la apuesta es que Lippi afloje al recibir menos tráfico, hay que sostenerlo
varios días y medir. Si la apuesta era recuperar cobertura ya, **no funcionó y
revertirlo es una línea** (`skip_retry_on_429 = False` en `LippiAdapter`).

⚠️ Y el contexto de urgencia sigue vigente: Lippi tiene `publish_enabled = TRUE`
y **1.173 listings en exactamente 9 días con stock** contra un piso de 10. Cada
pasada que no los toca es historia que no se acumula, y con el flag se tocan
menos listings por pasada, no más.
