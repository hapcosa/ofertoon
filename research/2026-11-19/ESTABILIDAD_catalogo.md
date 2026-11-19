# Re-medición de `UMBRAL_ESTABILIDAD` — 2026-11-19 ~17:00 UTC

Encargo de coordinación: `CLAUDE.md` tiene la cifra de Falabella/Paris fechada
**2026-11-09** y `TIENDAS.md` la de Nike fechada **2026-11-05**. Ambas vencidas
(10 y 14 días). Tarea: medir, explicar el swing, y mirar qué más dejó de
mirarse. No se tocó código, no se apagó ninguna tienda.

Corrida completa: `python -m scripts.aceptacion_tienda`, 2026-11-19 ~16:55 UTC,
contra la base de producción (`localhost:5436`), solo lectura. Reproduce los
números que coordinación ya había corrido a las 16:25 UTC — no hay drift en 30
minutos, como se espera de una consulta de solo lectura.

## 1. Tabla completa (filas con cohorte medible)

    tienda       días serie cohorte s/stock medible maduros   %  %bruto nuevos acept.  veredicto
    andesgear     54   50     2823       0    2823    2458   87%   87%     249   3491  MANTENER
    construmart   54   50      227       0     227     220   97%   97%       8      2  MANTENER
    easy         108  102     2112       0    2112    1138   54%   54%     258   1652  MANTENER
    falabella    108  102    32799       0   32799    3025    9%    9%   35282   4957  APAGAR
    ferretek      57   52     1592       0    1592    1587  100%  100%      31    930  MANTENER
    kruuse        54   49      628     517     111     102   92%   16%      20    198  MANTENER
    kupfer        56   51       24       0      24      23   96%   96%       1      0  REVISAR
    nike          49   44     3487     189    3298    1699   52%   49%    1391     86  MANTENER
    paris        108  101     5087       0    5087    2365   46%   46%    1618   5569  MANTENER
    pcfactory    108  101      356       0     356     272   76%   76%     134    795  MANTENER
    prat          57   48     1360     199    1161    1124   97%   83%       8     32  MANTENER
    sodimac      108  101      430       0     430     287   67%   67%     348    991  MANTENER
    spdigital    108   98      181       0     181      27   15%   15%       1    412  APAGAR
    urban         57   52      276       0     276     220   80%   80%      25      0  REVISAR

(Resto de tiendas: EN ESPERA, no tienen 30 días de historia o no tienen
`dias_con_serie` suficiente. Salida completa en el output del script.)

## 2. El swing de Falabella/Paris/Nike no es artefacto de medición

### Lo que dicen los documentos viejos vs. hoy

| tienda | cifra vieja | fecha | cifra hoy | lectura |
|---|---|---|---|---|
| falabella | 8% (`CLAUDE.md`) | 2026-11-09 | **9%** | sin cambio real, sigue APAGAR |
| paris | 15% (`CLAUDE.md`) | 2026-11-09 | **46%** | pasó de reprobar a aprobar cómodo |
| nike | "30%" (`CLAUDE.md`, prosa) | 2026-11-09 | **52%** | subió de nuevo |
| nike | 0% ⚠️ agujero de octubre (`TIENDAS.md:69`) | 2026-11-05 | **52%** | subió desde cero |

`TIENDAS.md:69` confirmado por `git blame`: commit `871d150a`, 2026-11-05
16:44 -03.

### Primer descarte: no es que el script se haya corregido después

El script tuvo dos fixes de metodología:

- `e5ee0d6` (2026-11-04) — maduración en días **observados**, no calendario.
- `4271253` (2026-11-04) — descuenta del denominador los listings que nunca
  tuvieron stock.

Los dos son **anteriores** a las tres cifras viejas citadas arriba (9 y 5 de
noviembre). O sea cuando se escribieron 8%/15%/0%/30%, el script ya corría con
la metodología de hoy. El swing no es "medimos mal y ahora medimos bien": la
metodología no cambió entre una medición y la otra.

### Segundo descarte: el agujero de octubre no sigue pesando, y tendría que verse si pesara

`VENTANA_COHORTE_DIAS = 90`. Hoy (19-nov) esa ventana cubre nacimientos entre
2026-08-21 y 2026-10-20 — **el agujero del 14 al 18 de octubre está adentro**,
no se cayó de la ventana. Lo mismo pasa con la ventana de 60 días que usa
`compute_baseline` para `n_days` (corre 2026-09-21 → 2026-11-19): el agujero
también está adentro. Si el agujero siguiera impidiendo que las series
maduraran, tendría que seguir viéndose en el `%` de hoy. No se ve.

Confirmación por `dias_con_serie` (columna `serie`): nike tiene hoy 44 días de
serie observada sobre 49 conectada (49-44=5, exactamente el agujero). Hace diez
días (11-nov-09) esos 44 habrían sido ~34 — **ya por encima de `MIN_DAYS=30`**.
O sea el gate de `dias_con_serie < MIN_DAYS` (el que castigaba a Nike con 0% el
2026-10-04, documentado en el docstring del script) **ya estaba liberado** para
el 9-nov. El 30% de esa fecha no era un cold-start del gate sistémico: ya era
el ratio real, solo que más bajo.

Paris tiene 101 días de serie sobre 108 conectada (108-101=7 de agujero
acumulado). Con holgura de sobra sobre 30 desde mucho antes del 9-nov — el gate
nunca fue el problema de Paris.

### La explicación que queda, y la que el histograma confirma

Lo que sí cambia con el calendario es cuántos listings de la cohorte
**individualmente** acumulan `n_days >= 30` dentro de la ventana de 60 días.
Histograma de `n_days` sobre la cohorte medible de hoy:

    tienda   <20   20-24  25-29  30-34  35+    maduros (>=30)
    nike     1425     74    100    202 1497    1699
    paris    2222    240    260    338 2027    2365

Hay 174 listings de Nike y 500 de Paris que estaban **en el borde** (20-29
días observados) al momento de esta corrida — la hipótesis de "cohortes al
borde destrabándose con más días de calendario" es consistente con lo que ya
pasó (el salto de 0%/30% a 52%/46% en 10-14 días) y predice que el ratio
debería seguir subiendo un poco más, no estabilizarse de golpe. También hay un
bloque grande por debajo de 20 (1425 nike, 2222 paris): no van a madurar pronto
— o son demasiado jóvenes para esta ventana o rotan antes de llegar.

**Lo que no pude reconstruir**: el `cohorte`/`nuevos` exacto de hace una semana.
Las tablas que alimentan la consulta (`listings`, `listing_baselines`) se
pisan con `UPDATE` en cada pasada — no hay versión histórica que consultar, y
no encontré una corrida anterior de `aceptacion_tienda` con las columnas
`nuevos`/`cohorte` capturadas para Nike o Paris (busqué en `research/` y en el
historial de `TIENDAS.md`/`HANDOFF.md`: solo están los `%` finales, no las
columnas crudas). No armo un número intermedio inventado — el argumento
anterior (gate liberado antes del 9-nov + histograma de hoy con masa al borde)
es la evidencia disponible, y es consistente con "no hay artefacto", pero no
es una reconstrucción exacta.

**Conclusión de esta sección**: el swing es real, no es un bug de medición
re-descubierto, y el mecanismo es maduración de cohorte por paso de calendario
(listings al borde de 30 días cruzando el umbral), no el agujero de octubre
perdiendo peso — ese agujero sigue adentro de ambas ventanas (90d y 60d) y no
se le puede atribuir el cambio.

Falabella, en cambio, **no se mueve** (8%→9%): su cohorte es 10x más grande
(32.799) y su problema no es "cohortes al borde", es rotación real de
catálogo — coherente con que lleve igual de reprobada desde antes del 9-nov.

## 3. Lo que nadie estaba mirando

### `spdigital` — ya estaba en una lista, no es un hallazgo nuevo, pero su historia es peor de lo que cualquier documento vigente dice

`TIENDAS.md` (fotografía del 5-nov, líneas 76 y 82-85) ya tenía a spdigital en
4% y en la lista de "cuatro tiendas bajo el umbral: apagarlas". No es nuevo que
spdigital esté mal — es una decisión abierta desde el 5-nov que nadie cerró
(ni se apagó, ni se explicó por qué no, a diferencia de Falabella/Paris que sí
tienen la justificación de "son el 46% del canal").

Lo que **ningún documento vigente dice** es la trayectoria completa:

    2026-10-12   50%   (HANDOFF.md:1601, sana, la peor del lote era Falabella con 49%)
    2026-11-05    4%   (TIENDAS.md, crisis)
    2026-11-19   15%   (hoy, recuperando pero sigue bajo el 40%)

spdigital se cayó de 50% a 4% entre el 12-oct y el 5-nov, y lleva un mes
recuperando sin llegar al umbral. Nadie escribió qué pasó en esa ventana —
sería la siguiente pregunta a contestar antes de decidir apagarla, porque
"rota demasiado catálogo de forma crónica" y "tuvo una crisis puntual de la
que está saliendo" piden decisiones distintas. Esto no lo investigué más: es
fuera del alcance de esta tarea, lo dejo anotado.

🔴 **Contestado el mismo día, y la palabra "recuperando" de arriba era
incorrecta** — ver [`SPDIGITAL_caida.md`](SPDIGITAL_caida.md). El 15% no es una
recuperación: es aritmética sobre una cohorte que se encogió de 643 a 181 cuando
la ventana de 90 días dejó salir el catálogo muerto de agosto. Mientras el
porcentaje "subía" de 3,2% a 14,9%, el catálogo con stock de la tienda bajaba de
52 productos a **0**. Y lo urgente que esta sección no vio: spdigital lleva
**60 de 60 corridas fallidas en 48 h** con HTTP 530 en su BFF y 503 en su
portada, medido el 19-nov 18:51 UTC — la tienda está caída, no rotando. El
indicador además **no puede** distinguir rotación de desabastecimiento para esta
tienda (su query filtra `stockAvailability: IN_STOCK`), ni para las otras 28 que
nunca emiten `in_stock = false`.

### `urban` y `kupfer` — REVISAR por 0 aceptados propios, pero no es un problema de madurez

Las dos alimentan **una sola categoría cada una**: `ferre-herramientas`
(θ=0.250, `min_history_days`=10). Y las dos tienen **0 de sus candidatos
evaluados aceptados, nunca**:

    tienda     aceptados / evaluados   rechazo
    urban           0 / 8.980          8.979 threshold, 1 ramp
    kupfer            0 / 919            919 threshold

⚠️ **Corrección de coordinación (19-nov, posterior a este informe)**: los
números de "otras tiendas aceptan sin problema" de la versión original de este
párrafo (easy 4.956, kruuse 3.762, ferretek 3.720, sodimac 2.973, prat 64,
construmart 26) estaban **inflados por un fanout de JOIN contra
`store_categories`**, que tiene varias filas por tienda mapeando al mismo
`category_id` (construmart tiene 13 filas hacia `ferre-herramientas`, kruuse 19,
ferretek 4, easy y sodimac 3, prat 2). Multiplicar `deal_candidates` por esa
tabla repite cada aceptado una vez por fila de mapeo — el factor reproduce
exacto: 2×13=26, 198×19=3.762, 930×4=3.720, 991×3=2.973, 32×2=64. Los números
reales, filtrando por `listings.category_id` directo (sin pasar por
`store_categories`):

    tienda        aceptados   evaluados
    easy               906       85.961
    kruuse             156        3.143
    ferretek           919       65.554
    sodimac            684      122.877
    prat                32       16.395
    construmart          0        5.251   ← no es un contraejemplo: también da 0

**`urban` (0/8.980) y `kupfer` (0/919) no cambian** — las dos mapean a
`ferre-herramientas` por una sola fila de `store_categories`, así que el fanout
no las tocaba; quedan verificadas de forma independiente.

θ=0.250 sigue sin estar roto para esta categoría: easy, kruuse, ferretek,
sodimac y prat aceptan con volumen real. Pero **`construmart` también da 0
aceptados en `ferre-herramientas`** y no debería haberse citado como
contraejemplo — es un tercer caso del mismo patrón que urban/kupfer, aunque su
estabilidad de cohorte (97%, cohorte de apenas 227) y su categoría secundaria
(`ferre-jardin`, donde sí tiene sus 2 aceptados) lo hacen menos urgente. No se
investigó más a fondo; queda para quien retome esto.

O sea **no es un problema de estabilidad ni de θ de categoría** para easy,
kruuse, ferretek, sodimac y prat: es que los precios de urban y kupfer, en
55-56 días de serie y ~9.000/~900 evaluaciones, nunca bajaron 25% contra su
propio p50 de 60 días. El detector está funcionando — esos catálogos
simplemente no descuentan (al menos en lo que se midió hasta ahora).

**`kupfer` no es un hallazgo nuevo — es una decisión que ya se tomó y está
vencida hace 26 días.** `HANDOFF.md:414-417` (Fase 1b, cerrada 2026-09-24):

> "Kupfer entra asumiendo que 24 listings no mueven el volumen del canal...
> Se evalúa el **2026-10-24**; si no deja un candidato aceptado propio,
> `UPDATE stores SET is_active = false WHERE slug = 'kupfer'`."

Hoy es 2026-11-19. La evaluación debía hacerse el 24-oct y no encontré rastro
de que se haya hecho (no hay research doc ni mención posterior en `HANDOFF.md`).
La condición que el propio dueño fijó como gatillo —cero candidatos aceptados
propios— **se sigue cumpliendo hoy, 26 días después de la fecha prometida**.
No ejecuté el `UPDATE` (está explícitamente fuera de alcance de esta tarea y
es decisión del dueño), pero esto no es una novedad que "nadie miraba": es una
decisión tomada que quedó sin cerrar y que no aparece en las decisiones
abiertas de `CLAUDE.md` hoy.

`urban` **sí parece nuevo**: en la fotografía del 5-nov (`TIENDAS.md:78`)
figuraba "sin dato" (su cohorte todavía no tenía 30 días). No encontré ninguna
fecha de evaluación pre-acordada para urban como la de kupfer — es la primera
vez que da un veredicto medible, y da REVISAR por la misma razón que kupfer
(cero aceptados en una categoría donde otras tiendas sí aceptan), sin que
exista todavía un criterio de cierre fijado de antemano.

## 4. Propuesta de redacción para `CLAUDE.md` §Estado

(No lo edité — queda acá para que coordinación lo pliegue cuando corresponda.)

> **Re-medido 2026-11-19.** Paris pasó de 15% a **46%** (estabilidad de
> cohorte) y Nike de 0%/30% a **52%**: ambos casos son cohortes que estaban al
> borde de los 30 días de historia y terminaron de madurar con el calendario,
> no un artefacto de medición (los fixes del script son del 4-nov, anteriores
> a las tres cifras viejas). Falabella se mantiene reprobada (8%→9%).
> `spdigital` sigue bajo el umbral (15%, viene de un 4% el 5-nov y de un 50%
> sano el 12-oct — la caída y la recuperación no están explicadas). **Nuevo:
> `kupfer` tiene su evaluación de aceptación vencida desde el 24-oct — HANDOFF
> fijó "si no deja un candidato aceptado propio, apagarla" y sigue en cero.**
> `urban` da el mismo patrón (0 aceptados en 8.980 evaluaciones de
> `ferre-herramientas`) sin tener un criterio de cierre fijado. Detalle en
> `research/2026-11-19/ESTABILIDAD_catalogo.md`.

## 5. Qué toqué y qué no

- Leí la base en modo solo lectura (`scripts.aceptacion_tienda` + 3 consultas
  ad-hoc de diagnóstico, todas `SELECT`). Nada se escribió en producción.
- No corrí `UPDATE stores SET is_active = false` para ninguna tienda.
- No toqué `CLAUDE.md`.
- Actualicé solo la fila de `nike` en `TIENDAS.md` (línea 69) con el veredicto
  de hoy y la fecha — ninguna otra fila.
- No toqué ningún archivo de la lista de "dueño esta sesión" del prompt.
