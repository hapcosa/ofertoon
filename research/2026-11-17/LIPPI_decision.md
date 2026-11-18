# Lippi: decisión pendiente por pérdida de cobertura — 17-nov-2026

Medición de solo lectura en producción a las **14:12 UTC**. `lippi` sigue con
`publish_enabled = TRUE`. La última pasada usó 76 llaves; ahora hay **75
activas** porque la migración 73 retiró `cortavientos-kids` después de esa
pasada. **Esta investigación no cambió su configuración ni hizo nuevas
peticiones a Lippi.**

## Qué cambió

| Día UTC | Pasadas de llaves | `ok` | `partial` | `failed` | Items persistidos |
|---|---:|---:|---:|---:|---:|
| 12-nov | 152 | 125 | 25 | 2 | 6.937 |
| 13-nov | 152 | 7 | 17 | 128 | 2.254 |
| 14-nov | 152 | 6 | 14 | 132 | 1.691 |
| 15-nov | 152 | 6 | 10 | 136 | 1.113 |
| 16-nov | 152 | 8 | 13 | 131 | 1.445 |
| 17-nov, mañana | 76 | 2 | 4 | 70 | 708 |

El quiebre empieza el **13-nov**: de 2 fallos el día anterior a 128. De los
128 `failed` de ese día, **127 son `FetchError`**; también hubo 15 `partial`
con `FetchError` que guardaron algo antes de fallar. La comparación homogénea
es por pasada: el 12-nov entraron 3.472 y 3.465 items, frente a 708 en la
mañana del 17-nov (**~80% menos**). La suma diaria 6.937 → 708 mezcla dos
pasadas con una y exagera la caída relativa.

La prueba del **5-nov** aisló los headers: el User-Agent identificable dio
cuatro HTTP 200 y, con él, 161 solicitudes a 0,5 rps recorrieron 117
colecciones sin error ([migración 45](../../migrations/45_lippi_outdoor.sql)).
Ese resultado explica el incidente de entonces; **no identifica la causa del
13-nov**. La [investigación del 17-nov](../2026-11-11/LIPPI_llaves_cero.md)
observó HTTP 429 con el `HttpClient` y los headers correctos después de seis
listados a 0,5 rps; tras una pausa mayor de diez minutos, apareció otro 429
en la cuarta solicitud a 0,1 rps. Por ello, **cambiar solo los headers o bajar
la tasa a 0,1 rps no quedó demostrado como solución**. No se descarta una
política de tasa de ventana larga ni se conoce el status HTTP de cada corrida:
`scrape_runs.error` solo conserva `FetchError` con reintentos agotados. No hay
base para atribuir todos los fallos a 429 ni para diagnosticar el mecanismo
exacto del rechazo.

## Lo que todavía entra

La pasada del **17-nov 06:32–06:46 UTC** emitió 708 items desde **cinco**
llaves, aunque solo dos terminaron `ok`:

| Llave | Estado | Items | Desde el 13-nov |
|---|---|---:|---|
| `botines` | `ok` | 294 | 9/9 corridas `ok` |
| `botas` | `ok` | 18 | 9/9 corridas `ok` |
| `zapatillas` | `partial` | 336 | 2/9 corridas emitieron |
| `hidratacion` | `partial` | 48 | 1/9 corridas emitió |
| `shorts-ninos` | `partial` | 12 | 2/9 corridas emitieron |

Las tres `partial` con items fallaron en una página posterior a la primera.
Hubo otra `partial` por canario con cero items y 70 `failed`. Por ahora solo
`botines` y `botas` son **estables**; juntas aportaron 312/708 items (44%) en
esta pasada. Mantener solo esas dos perdería los otros **396 items (56%)**
que sí entraron hoy, además de recuperaciones intermitentes en otras llaves.

## Efecto sobre la serie y urgencia

De los **3.491 listings observados el 12-nov**, solo **703** reaparecieron el
17-nov; **2.788** dejaron un hueco ese día y **859** no tienen ninguna
observación posterior al 12-nov. El 17-nov hubo 708 listings observados en
total. Los 708 `price_points` nuevos tienen `in_stock = TRUE`; faltar en el
listado **no escribe `in_stock = FALSE`**, ni desactiva el listing. La fuente
Shopify de Lippi oculta productos sin talles disponibles, de modo que esta
medición no permite separar agotados reales de productos omitidos por fallos.

Recalculando desde `price_points` los días distintos con stock de los últimos
60 días —el mismo criterio temporal de `pricing/baselines.py`, con el piso
efectivo de **10 días y 10 puntos** de `categories.min_history_days`—, el
12-nov había **0** listings maduros y el 17-nov hay **558**. No hubo una
pérdida instantánea de madurez: aún no vencen observaciones de la ventana de
60 días. Pero solo **346 de esos 558** fueron observados el 17-nov; los otros
**212** ya tienen historia suficiente pero precio/stock desactualizados.
Otros **1.173** listings están en 9 días con stock; si siguen faltando, no
cruzan el piso. El efecto urgente es que **se frena la maduración y se reduce
el catálogo fresco elegible**, aunque la historia acumulada siga guardada.

## Opciones para el dueño — ninguna ejecutada

1. **Pedir a Lippi un feed, API o contacto técnico.** Es la salida prevista
   por la regla de investigación cuando el origen rechaza las solicitudes.
   Cuesta tiempo de contacto, negociación e integración; mientras tanto se
   acumulan huecos y se retrasa la maduración. No se contactó a la tienda.
2. **Desactivar las llaves que fallan y conservar las estables.** Si se dejan
   solo `botines` y `botas`, se evitan intentos de otras 73 llaves por pasada
   y baja el ruido, pero se renuncia a los 396 items que aportaron tres de
   esas llaves hoy y a cualquier recuperación posterior. Requiere definir
   explícitamente cuáles conservar y seguir midiendo cobertura.
3. **Poner `publish_enabled = FALSE` mientras dure la degradación.** El canal
   dejaría de contar Lippi, una decisión de producto. Si la ingesta permanece
   activa, la serie puede seguir creciendo en las llaves que respondan; esta
   opción por sí sola no reduce errores ni repara la cobertura.

## Seguimiento de otras tiendas, sin sondas HTTP

**SP Digital:** el dueño informó que está en actualización; HTTP 530 es error
de origen. `scrape_runs` muestra 15-nov: 18/30 `ok`, 50 items;
16-nov: 9/30, 25; 17-nov hasta 14:12 UTC: **0/15, 0**. La última corrida fue
a las 07:17 UTC. No hay pasada posterior que permita afirmar recuperación;
corresponde reconsultar tras la actualización, sin buscar otro endpoint ahora.

**Prat y Rockford (observación opcional):** en la mañana del 17-nov, Prat tuvo
1 `ok` de 2 llaves y 47 items; Rockford, 2 `ok`, 1 `partial` con 250 items y
1 `failed` de 4 llaves, 1.376 items en total. También hay `FetchError`, pero
el error persistido no identifica status HTTP ni demuestra que compartan la
causa de Lippi. No se cambiaron.
