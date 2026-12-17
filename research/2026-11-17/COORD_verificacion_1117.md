# Verificación de la sesión coordinadora — 2026-11-17, 14:30–15:10 UTC

Todo medido contra producción (`localhost:5436`) con asyncpg y con el código del
proyecto (`compute_baseline`, `evaluate`, `resolve_adapter`), no con
reimplementaciones. Los scripts quedaron en el scratchpad de la sesión; las
consultas están transcritas acá donde el número depende de la forma del query.

## 1. Los tres chequeos pre-deploy: los tres en verde

| chequeo | resultado | control |
|---|---|---|
| checksums vs `schema_migrations` | **72 aplicadas, 0 mismatches**, 0 en disco sin aplicar | un checksum falso contra `01_core.sql` da `MISMATCH` ✅ |
| números duplicados (todos los árboles) | **1 colisión**: `57_lider_abarrotes_aseo.sql` con dos checksums — el viejo está en `ofertoon-piso10`, worktree abandonado | — |
| resolución de adapters | **53 de 53 resuelven** | módulo inexistente → `ModuleNotFoundError`; clase inexistente → `AttributeError` ✅ |

⚠️ **El barrido de números se venció en 15 minutos.** A las 14:35 el máximo
global era 75 y declaré libre el 76; a las 14:52 el agente de
`feat/tiendas-bloqueadas` commiteó la **76**. Máximo real **76 → libre el 77**, y
va a vencerse otra vez. Confirma la regla del traspaso: el número se barre justo
antes de escribir, nunca se reparte por adelantado.

## 2. 🔴 El evento del 18-nov no va a ocurrir, y se puede medir hoy

El traspaso decía: verificá el 18-nov que `abc`, `spacestore` y `tricot`
aparezcan en el canal. **No hace falta esperar.** La condición del detector es

    baseline.n_days < min_history_days OR baseline.n_points < min_history_days
    (pricing/detector.py:198, min_history_days = 10 en las 19 categorías)

Simulando la evaluación de mañana con la serie real de hoy —piso puesto en 9,
los días que ya tienen, para que el piso **no** sea el limitante—:

| tienda | listings | cruzan el piso | aceptados | rechazo |
|---|---|---|---|---|
| abc | 887 | 728 | **0** | 728 `threshold` |
| spacestore | 633 | 586 | **0** | 586 `threshold` |
| tricot | 490 | 448 | **0** | 448 `threshold` |

`threshold` es el rechazo normal, así que por sí solo no dice nada. Lo que
decide es la distancia a θ (0.350 en las tres, `ropa-*`):

| tienda | listings con `discount_real` ≤ 0 | **máximo de la tienda entera** | listings que movieron de precio |
|---|---|---|---|
| abc | 727 de 728 | 0.0911 | 110 de 728 |
| spacestore | 584 de 586 | 0.1220 | **2** de 586 |
| tricot | 448 de 448 | **0.0000** | **0** de 448 |

Control, lo que de verdad se publica en `ropa-*` (14 días, 68 posts):
`ropa-calzado` min **0.3834** / avg 0.452 / max 0.7001 · `ropa-vestuario` min
**0.4000** · `ropa-accesorios` min 0.4000. **No es un casi**: es 4× de brecha.

**Van a cruzar el piso y a publicar cero.** El flag está en TRUE y el piso se
cumple; lo que falta es que el precio baje contra su propia serie. Y el
diagnóstico que el traspaso sugería —mirar `reject_reason`— habría mostrado
`threshold`, que se lee como "funcionando normal".

### Y el motivo es la tesis del proyecto, medida

Descuento **declarado por la tienda** contra descuento **real**, última pasada:

| tienda | obs | con descuento declarado | declarado medio | declarado máx | real máx |
|---|---|---|---|---|---|
| abc | 776 | 748 | 37.0% | 71% | **0.0911** |
| spacestore | 587 | 8 | 23.9% | 28% | 0.1220 |
| tricot | 464 | **464 de 464** | **70.1%** | 84% | **0.0000** |

Tricot declara 70% de descuento en el 100% de su catálogo y su
`price_effective` **no se movió una sola vez en 17 observaciones**
(ej. sku 125620: 3.990 fijo, `price_normal` 7.990). El adaptador lee bien —toma
el precio de oferta, no el normal—; lo que pasa es que la oferta es permanente,
o sea no es una oferta. **El detector está haciendo exactamente su trabajo.**
Esto no es una falla a arreglar: es el producto funcionando.

## 3. 🔴 Lippi: las llaves no están muertas, nos están limitando

El quiebre es **una pasada**, no una curva: `2026-11-12 18:00` cerró con 62/76
llaves ok y 3.465 items; `2026-11-13 06:00` cerró con **4/76** y 1.623.

El control que separa las dos lecturas — en cuántas de las 9 pasadas desde el
quiebre cada llave trajo items:

| | estructural esperaría | **medido post-quiebre** | **control pre-quiebre (9→12-nov)** |
|---|---|---|---|
| 0/9 | muchas | 34 llaves | 13 llaves |
| 1/9 | ~0 | 24 llaves | 0 |
| 2/9 | ~0 | 13 llaves | 0 |
| 3-4/9 | ~0 | 3 llaves | 0 |
| 9/9 | muchas | **2 llaves** | **63 llaves** |

Pre-quiebre es **perfectamente bimodal** (63 sanas, 13 que nunca funcionaron —
el dato que el traspaso ya tenía). Post-quiebre está **disperso**, y
**42 de las 76 llaves trajeron items al menos una vez**. Una colección borrada
falla siempre; esto falla por pedido.

**Consecuencia para la decisión: "desmapear las que fallan" no es una acción
coherente** — el conjunto que falla rota en cada pasada. Solo `botines` (294
items/pasada) y `botas` (18) están en 5/5; las otras 40 están vivas y hambreadas.
Desmapearlas congelaría la pérdida en vez de medirla.

**Y hay un lazo que el traspaso no tenía:** `max_retries = 3` y **429 está en
`RETRYABLE_STATUS`** (`scrapers/http.py:138,186`). Con ~71 llaves fallando, la
pasada le manda a Lippi ≈ 71×4 + 5 ≈ **290 pedidos**, contra ~70 cuando estaba
sana: la pasada rota le pega **~4× más** que la pasada buena. Duración medida
13,2–14,2 min por pasada, consistente. El throttle genera reintentos y los
reintentos sostienen el throttle.

**Opción que no estaba en la lista**: dejar de reintentar 429 en Lippi (o
back-off duro) baja nuestra huella 4× **sin perder una sola llave**. Es una línea,
reversible, y es la que señalan los datos. No la apliqué: es decisión del dueño.

Lo que sí confirmo del traspaso, con el número: **1.173 listings en exactamente
9 días con stock**, y conservar solo las dos llaves estables pierde
**396 de 708 items (56%)**. Ambos correctos.

Control de red: `andesgear`, `mammut`, `thenorthface`, `marmot`, `nomades` y
`trekbikeschile` siguen trayendo items en las últimas 14 h. Es Lippi, no nosotros.

## 4. Riesgo de despliegue: la 71 se aplica sola si se mergea

`migrations/71_autoplanet_auto_repuestos.sql` (rama `feat/auto-repuestos`, **sin
aplicar a propósito**) inserta `autoplanet` con **`is_active = TRUE`**
(`publish_enabled = FALSE` y correctamente afuera del `ON CONFLICT`).

`schema_migrations` tiene 72, 73 y 74 **sin la 71**: es un hueco. `migrate.py`
aplica lo que su `glob` encuentra y no detecta huecos, así que **si
`feat/auto-repuestos` se mergea a `main` antes de la decisión del dueño, el
próximo `db-migrate` —o cualquier `docker compose up` de `scraper` o
`publisher`— arranca la ingesta de Autoplanet en silencio.** No publicaría
(flag en FALSE), pero empezaría a escribir `price_points` de un catálogo que
oscila, que es justo lo que la pausa evita.

**Mitigación**: integrar `feat/auto-repuestos` sin su migración, o decidir
Autoplanet antes de mergear. No toqué ninguna rama.

## 5. Revisión del trabajo de los agentes

**Migración 76 (`feat/tiendas-bloqueadas`) — correcta, no la bloqueo.** Retira 55
mapeos en 6 tiendas (mammut 19, marmot 11, trekbikeschile 8, thenorthface 8,
newbalance 5, sparta 4). Verificado: **0 llaves de Lippi, 0 llaves estacionales**
—deja las rutas de temporada activas hasta decisión del dueño, que es la decisión
abierta nº7—, documenta cada fila con su motivo, es reversible en una línea, trae
guarda de aplicación (una llave que emitió items desde la medición queda activa) y
declara "no se aplicó desde este worktree". Y por mi hallazgo nº3, conservar las
llaves de Lippi era además lo correcto por un segundo motivo.

**Corrección del agente 3 — verificada y es él quien tiene razón.**
`issubclass(LiderAdapter, CountingAdapter)` da **False** (`CountingAdapter` es un
`Protocol` en `scrapers/base.py:285`; `LiderAdapter` tiene MRO
`[LiderAdapter, object]`). Líder cae en la rama estadística del canario.

**Falsa alarma que levanté y cierro con el número**: `ofertoon-pcx-historial`
muestra `M migrations/40_ripley_hites.sql`, una migración **aplicada**. No es
riesgo de checksum: el contenido es idéntico al de producción
(`cdfface6ab7d49b131c3c7cc42c0c1c1` en los dos) y la `M` es contra el HEAD de esa
rama, que está 35 commits atrás. **`git status` no mide checksums; el checksum es
del contenido.**

**Trabajo abandonado, para el dueño**: `ofertoon-pcx-historial` tiene sin
commitear el adaptador `scrapers/stores/pc_express.py`, 3 fixtures y 2 tests, en
una rama de hace 12 días. `pc-express` ya corre en producción (494 listings, 36%
de movimiento), así que probablemente está superado — pero nadie lo verificó y el
worktree sigue ahí. No lo commiteé: no es mío y puede ser trabajo muerto.

## 6. Estado medido, 15:10 UTC

**72 migraciones · 53 tiendas · 49 publicando · 831 llaves · 19 categorías ·
175.376 listings activos · 0 suscriptores activos · 0 pasadas en vuelo.**

Canal: 59, 71, 72, 68, 67, 73, 63, 74 posts/día del 9 al 16-nov; 40 en lo que va
del 17. Últimos 3 días por tienda: tottus 50, falabella 40, andesgear 33,
paris 29, colloky 21, jumbo 16, mammut 5, pcfactory 4, marmot 3, easy 2,
santaisabel 2, thenorthface 2, **lippi 1**. Por tema: tecnología 66,
supermercado 66, deporte 44, vestuario 27, hogar 2, belleza 2, ferretería 1,
**viajes y mascotas 0**.

Última pasada: 05:48 → 07:41 UTC, 826 corridas, **92.986 items**. Últimas 24 h:
1.179 `ok`, 293 `partial`, 180 `failed`.

⚠️ **El scraper se reinició a las ~14:05 UTC** y nadie lo mencionó. No hubo daño:
la última pasada había cerrado a las 07:41, así que no cortó nada, y el runner
leyó bien la base — `última pasada hace poco; la próxima en 3.7 h`. **No
corresponde `--once`.** Procesos verificados con `ps`, no con `docker ps`:
`publisher.daemon` 6d 22h, `scrapers.runner` 25 min.

## 7. Lo que NO hice

No apliqué migraciones, no mergeé ramas, no reinicié servicios, no toqué ninguna
tienda por HTTP (Lippi se diagnosticó entero desde `scrape_runs`, cero pedidos) y
no tomé ninguna de las 12 decisiones del dueño.
