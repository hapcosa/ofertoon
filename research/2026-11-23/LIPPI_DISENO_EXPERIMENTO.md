# Cómo se podría aislar el efecto del flag del estado del origen — 2026-11-23

Propuesta de **diseño**, no de implementación. Nada de esto está escrito ni
corrido, y `skip_retry_on_429` no se tocó. La decisión de ejecutarlo es del
dueño.

Parte de donde quedó [`LIPPI_flag_medicion.md`](../2026-11-19/LIPPI_flag_medicion.md):
la cobertura de Lippi está dominada por el estado del origen, que se mueve más
que el efecto que se busca medir. Lo que sigue es el cálculo de qué haría falta
para medirlo de verdad, y cuánto cuesta.

---

## 1. El diseño obvio está descartado con número

"Dejar el flag unos días, apagarlo otros días, comparar" hereda exactamente el
problema que ya se pagó. Costeado sobre la varianza real de las 20 pasadas
medidas:

    sin flag (11 pasadas):  media 9,0 llaves con items   sd 3,46
    con flag  (9 pasadas):  media 7,3 llaves con items   sd 5,68
    diferencia observada 1,67   sd combinada 4,70

Para detectar esa diferencia con α = 0,05 y poder 80%:

> **125 pasadas por brazo = 62 días por brazo**, o sea **~4 meses** para los dos.

Y eso **asumiendo que el origen se comporta igual en los dos tramos**, que es
justo lo que no se cumple. No es un diseño caro: es un diseño que no contesta.

---

## 2. El diseño que sí controla el origen: partir las llaves, no los días

La variable que molesta es el estado del origen. La única forma de controlarla
sin esperar meses es **que los dos brazos la vean al mismo tiempo**: dividir las
75 llaves de Lippi en dos mitades dentro de **la misma pasada**, una con el flag
y otra sin.

Las dos mitades corren con minutos de diferencia, contra el mismo origen, el
mismo día, con el mismo UA y el mismo rps. El estado del origen deja de ser una
variable y pasa a ser una constante del par.

### Lo que cuesta, medido

Tasa base real, sobre las 9 pasadas con flag: **66 de 675 llave-pasadas (9,8%)
traen items**. Con ~37 llaves por brazo y por pasada:

| diferencia a detectar | llave-pasadas por brazo | pasadas | **días** |
|---|---:|---:|---:|
| +15 pp (de 10% a 25%) | 191 | 5,2 | **2,6** |
| +10 pp (de 10% a 20%) | 387 | 10,5 | **5,2** |
| +5 pp (de 10% a 15%) | 1.343 | 36,3 | 18,2 |

**De 62 días por brazo a 3-5 días en total**, con el mismo poder. El factor ~12×
no viene de más datos: viene de eliminar la varianza entre pasadas.

### El refinamiento que lo hace más potente todavía

De las 75 llaves, en las 9 pasadas con flag **43 nunca trajeron items y 1 trajo
siempre**: esas 44 son constantes y no aportan información. Las **31
intermedias** son las que discriminan.

Dos consecuencias de diseño:

1. **Estratificar la asignación** por esa clase (nunca / intermedia / siempre),
   para que los dos brazos queden comparables y no se decida el resultado por un
   sorteo desafortunado.
2. **Cruzar los brazos entre pasadas** (cross-over): cada llave alterna de brazo,
   y se compara **consigo misma**. Eso elimina también la varianza entre llaves,
   que acá es enorme. El test pasa a ser pareado sobre las llaves discordantes.

Con cross-over y 31 llaves informativas, 6 pasadas (3 días) dan 186
llave-pasadas pareadas.

### El supuesto del que depende, y por qué se sostiene

Partir dentro de la pasada es válido **solo si el estado del origen es exógeno**
—si varía por sus propias razones y no por nuestro tráfico—. Si no lo fuera, el
brazo con reintentos (que gasta ~4× requests) contaminaría al brazo sin
reintentos y el experimento mediría otra cosa.

**La evidencia dice que es exógeno**, y es el mismo control que refutó mi
mecanismo:

    correlación del % de llaves con items, por día (11 días):
      lippi    vs rockford   r = +0,67
      lippi    vs prat       r = +0,73
      rockford vs prat       r = +0,85

    requests por pasada:  lippi ~78 | rockford ~18 | prat ~6

🟢 **`prat` hace ~6 requests por pasada y correlaciona +0,73 con Lippi.** Seis
requests no pueden mover el estado de un origen; si el patrón compartido
dependiera de nuestro tráfico, `prat` no podría sincronizar con una tienda que
manda trece veces más. Son tres tiendas distintas respondiendo a algo que no
controlamos.

⚠️ No es prueba, es evidencia fuerte. Y el diseño puede verificarlo mientras
corre: `rockford` y `prat` siguen como **control simultáneo** sin tratamiento, así
que si el origen resultara sensible a nuestro tráfico se vería como una
correlación entre el brazo-reintentos de Lippi y la cobertura de las otras dos.

---

## 3. Los costos y los riesgos, sin maquillar

**Implementación**: hoy el flag es un atributo de clase y aplica a la tienda
entera; el experimento lo necesita **por llave**. Son ~10-15 líneas en
`shopify_family.discover()` más tests: la asignación tiene que ser
**determinística y reproducible** —del tipo `hash(store_key, nº de pasada) % 2`—
para que el brazo de cada llave se pueda reconstruir después desde
`scrape_runs`, sin tabla nueva ni estado que se pueda desincronizar.

**Riesgos, en orden de importancia:**

1. 🔴 **Es código en producción cuyo único propósito es medir.** Toca el
   `discover()` que comparten las 7 tiendas de la familia Shopify. Un error ahí
   no cuesta un experimento, cuesta ingesta de siete tiendas. Mitigable con el
   default apagado y un test que fije que solo Lippi entra al experimento — la
   misma guarda por introspección que ya existe en
   `test_solo_lippi_lo_tiene_prendido`.
2. ⚠️ **Durante el experimento Lippi recibe más tráfico, no menos.** La mitad sin
   flag recupera sus reintentos, así que la huella vuelve de ~78 a ~190 requests
   por pasada (promedio de un brazo a 1 intento y otro a 4). Contra una tienda
   que está contestando 429, eso es ir en la dirección contraria durante 3-5
   días.
3. ⚠️ **Si el supuesto de exogeneidad fuera falso**, el resultado estaría sesgado
   **a favor** del flag (el brazo-reintentos degradaría a los dos). El control
   simultáneo lo detecta, pero no lo corrige.
4. ⚠️ **3-5 días en que la cobertura de Lippi es un experimento y no una
   operación.** Con 892 listings todavía en 9 días contra el piso de 10, es
   tiempo de maduración que se juega.

**Tiempo total**: ~1 día de implementación y revisión + 3 días de pasadas para
detectar 15 pp, 5 días para 10 pp.

---

## 4. Una variante más barata que descarto, y por qué

**Dos filas en `stores` para Lippi** —una apuntando a una subclase con el flag
apagado— repartiendo las llaves entre las dos. Serían 3 líneas y una migración,
sin tocar `discover()`.

🔴 **No sirve, y el motivo es del dominio**: `dedupe_across_categories` vive en la
**instancia** del adaptador (`self._visto_en_la_pasada`), así que dos filas son
dos instancias y el dedupe por pasada se rompe entre mitades — y Lippi cross-lista
fuerte (4.481 filas → 3.418 productos únicos). Además duplicaría la tienda para
`publish_enabled`, para la aceptación y para `MAX_PER_STORE_PER_DAY`. Es más
barata de escribir y más cara de entender.

---

## 5. La opción de costo cero, que es legítima

**No medirlo.** El único efecto demostrado del flag es la huella —2,5 min contra
11-14, ~78 requests contra ~293, `dur_failed` 2,0 s contra 10,5, confirmado en
nueve pasadas y sin depender del origen—. Si el criterio de producto es **no
castigar a una tienda que nos está rechazando**, el flag ya está justificado por
ese solo efecto y la pregunta de la cobertura no necesita respuesta.

**Costo: cero. Riesgo: se acepta no saber si cuesta cobertura**, y el dato
disponible dice que si cuesta algo, está por debajo de lo que esta serie puede
distinguir.

---

## 6. Qué recomiendo

**El (2) con cross-over si la pregunta importa, el (5) si no.** No hay un camino
intermedio honesto: el diseño del §1 ya se probó y lo único que produce es la
ilusión de una respuesta.

Y si se ejecuta el (2), la condición que yo pondría es que **el control
simultáneo de `rockford` y `prat` se mire antes de leer el resultado** — es lo que
me habría ahorrado la refutación de mi propio mecanismo.

---

## 7. De dónde sale cada número, para que se pueda recalcular

La revisión del 23-nov no pudo reproducir dos de estos por buscarlos en
`category_id` —que es la taxonomía interna, 3 valores—. **La granularidad de
llave está en `scrape_runs.store_key` (`text`)**, que es el handle de colección
de Shopify. Con eso los dos salen directo:

```sql
-- las 75 llaves por clase: 43 nunca / 31 intermedias / 1 siempre
with por_llave as (
  select sr.store_key, count(*) as pasadas,
         count(*) filter (where sr.items_ok > 0) as con_items
  from scrape_runs sr join stores st on st.id = sr.store_id
  where st.slug = 'lippi' and sr.started_at > '2026-11-18 14:34'
  group by 1
)
select case when con_items = 0 then 'nunca'
            when con_items = pasadas then 'siempre'
            else 'intermedia' end, count(*)
from por_llave group by 1;

-- la correlación NO necesita store_key: es el % de llaves con items por día
select st.slug, (sr.started_at - interval '3 hours')::date as dia,
       100.0*count(*) filter (where sr.items_ok > 0)/count(*) as pct
from scrape_runs sr join stores st on st.id = sr.store_id
where st.slug in ('lippi','rockford','prat') and sr.started_at > '2026-11-13'
group by 1,2;
```

Esa segunda serie, los 11 días que dan `r(lippi,prat) = +0,727`:

    día          lippi  rockford    prat
    2026-11-13    14,5      87,5    75,0
    2026-11-14    11,8      50,0    25,0
    2026-11-15     9,2      50,0     0,0
    2026-11-16    12,5      50,0     0,0
    2026-11-17     9,9      62,5    50,0
    2026-11-18     9,3      50,0    25,0
    2026-11-19     4,0      62,5    25,0
    2026-11-20     6,7      75,0     0,0
    2026-11-21    13,3     100,0   100,0
    2026-11-22    19,3     100,0   100,0
    2026-11-23     4,0      25,0     0,0

⚠️ **El `% de llaves` no es comparable en nivel entre tiendas** —Lippi tiene 75
llaves y `prat` 2, así que el 100% de `prat` son dos llaves— pero sí lo es en
**forma**, que es lo que mide la correlación: las tres suben el 21-22 y caen el
23. Y el nivel de Lippi (máximo 19,3%) contra su propio 83% pre-quiebre es otro
dato: **ni en el mejor día volvió a lo que era.**
