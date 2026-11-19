# Prompt — agente 3, mientras esperás las pasadas 3-4 de Lippi (~23:40 UTC). 2026-11-19 ~15:20 UTC

Pegá lo que está dentro del bloque.

---

```
Tu medición de Lippi sigue en curso y no hay nada nuevo que mirar hasta las
pasadas 3-4, previstas ~23:40 UTC. **No sondees Lippi mientras tanto** y no
toques `scrapers/http.py` ni `scrapers/stores/shopify_family.py` por ahora —
dejalos como están hasta que vuelvas a tu medición. Esta tarea es otra, en otro
árbol, y no se mezcla con la de Lippi.

Worktree nuevo, desde `main` ya integrado:

    cd ~/servicios/ofertoon
    git worktree add ../ofertoon-centinela -b feat/centinela-repdigit main
    cd ../ofertoon-centinela

Tu rama de Lippi (`feat/lippi-medicion`, en `ofertoon-lippi3`) queda intacta;
volvés ahí a las 23:40. No se toca mientras tanto.

LA TAREA: preparar —no desplegar— el centinela de repdigit que falta antes de
conectar `vetera` y `bpets`

Leé primero `research/2026-11-10/CENTINELAS.md` y
`research/2026-11-10/CENTINELAS_correccion.md`, enteros — son cortos y ya tienen
la medición y el error de método de quien los escribió, que no hay que repetir.

**El resumen, para no releer con otro error encima**: `scrapers/base.py` tiene
`MAX_PLAUSIBLE_CLP` para el centinela de $99.999.999.999 de Falabella, pero no
atrapa $9.999.999 ni $1.111.111 —las dos tiendas nuevas que el dueño quiere
conectar—, porque los dos están **debajo** del techo. Son repdigits: todos los
dígitos iguales. La medición del 10-nov sobre 156.195 listings midió **57
repdigits reales en producción, todos de 5 o 6 dígitos**, y dos de ellos
**legítimos** ($99.999 en un audífono, $999.999 en un notebook) — un repdigit a
secas los rechazaría también, falso positivo real. La salida que sobrevivió la
medición es acotar por magnitud: **repdigit de ≥7 dígitos**, porque ningún
retail chileno usa un precio psicológico de 7 cifras iguales, y los dos
centinelas que importan (los de vetera y bpets) son de exactamente 7.

🔴 **Por qué va en `scrapers/base.py` y no en `pricing/detector.py`.** No es una
guarda de detección, es una guarda de **ingesta**: la regla 4 de `CLAUDE.md` lo
dice para `MAX_PLAUSIBLE_CLP` y se aplica igual acá — *"un valor así envenena la
baseline del SKU para siempre... rechazarlo después no limpia `price_points`"*.
Si el repdigit llega a persistirse como `price_point`, da igual que el detector
lo rechace después: el `p50_60d` ya está contaminado. Tiene que fallar en el
mismo lugar donde hoy falla `MAX_PLAUSIBLE_CLP` —la construcción del
`PricePoint`, antes de que exista la fila—, no como un `reject_reason` nuevo en
`deal_candidates`.

TU TRABAJO, EN ESTE ORDEN

**(1) Re-medí el 57, no lo cites.** Un veredicto tiene fecha y ya tiene nueve
días; la base creció de 156.195 a 181.155 listings desde entonces. Repetí la
consulta —**con el cast correcto, `price_effective::bigint::text`**, que es
justo el error que el 10-nov costó horas— y confirmá si siguen siendo 5-6
dígitos o si apareció algo de 7+. El número que importa para tu decisión final
es **el falso positivo de HOY, no el de hace nueve días**.

**(2) Definí el regex con precisión, y decilo así en el código.** "Repdigit de
≥7 dígitos" tiene una ambigüedad que el dueño de la medición anterior no cerró
del todo: ¿son los 7+ dígitos TODOS iguales (`9999999`, el caso exacto de los
dos centinelas), o alcanza con una racha de 7 iguales dentro de un número más
largo (`19999999` tiene 7 nueves pero no es un repdigit puro)? Los dos
centinelas reales (`9999999`, `1111111`) son repdigits puros de exactamente 7
cifras — no hace falta más que eso para resolverlos, y una racha interna es una
superficie de falso positivo que nadie midió. **Restringite al caso puro**
(`^(\d)\1{6,}$` sobre `::bigint::text`) a menos que remidas y encuentres un
caso real que lo justifique.

**(3) Escribilo en `scrapers/base.py`, junto a `MAX_PLAUSIBLE_CLP`, siguiendo el
mismo patrón de validación que ya existe ahí** (la construcción del
`PricePoint`/`RawProduct` falla con un mensaje claro). Mirá primero cómo se
comporta hoy una violación de `MAX_PLAUSIBLE_CLP` de punta a punta —¿se
descarta la observación y la pasada sigue, o tira la llave entera a `failed`?—
y replicá exactamente ese comportamiento, no uno nuevo.

**(4) Tests, con el mutante.** Casos: los dos centinelas reales (7777777-estilo,
exactamente), un precio real de 7 dígitos que NO sea repdigit (ej. `1234567`,
tiene que pasar), y los dos falsos positivos históricos de 5-6 dígitos
(`99999`, `999999`, tienen que seguir pasando: por eso el piso es 7, no "cualquier
repdigit"). Rompé el código en disco —subí el piso a 8 o bajalo a 5— y confirmá
que algún test se queja en cada dirección.

**(5) Documentá la decisión en `research/2026-11-19/`**, no la tomes. El texto
del 10-nov ya dice la frase exacta: *"Ninguna se escribe hasta que el dueño
elija, y `scrapers/base.py` es decisión de producto."* Vos preparás el código y
los tests en tu rama, **sin mergear ni desplegar**, con el número de falsos
positivos re-medido al lado. El dueño decide si se aplica cuando decida conectar
`vetera`/`bpets`.

LO QUE **NO** HAY QUE HACER
  * **No mergees ni desplegués esto.** Es preparación para una decisión del
    dueño, no una corrida de código.
  * **No conectes `vetera` ni `bpets`.** Esa es otra tarea (investigación +
    migración), no esta.
  * **No toques `pricing/detector.py`** para este centinela: va en ingesta, no
    en el detector. Si te convencés de que tiene que ir ahí, decilo en el
    informe y pará — no lo escribas en los dos lugares.
  * **No toques `scrapers/http.py` ni `scrapers/stores/shopify_family.py`**: son
    tuyos para Lippi, pero esta tarea no los necesita y mezclar las dos
    confundiría qué rama lleva qué.
  * A las ~23:40 UTC, **volvé a `ofertoon-lippi3`** y seguí tu medición de
    Lippi. Esta tarea no la reemplaza.

SI VAS A ESCRIBIR UNA MIGRACIÓN
No hace falta para esto — es código, no datos. Si en algún punto creés que sí,
barré el número **justo antes**:

    cd ~/servicios && find ./ofertoon ./ofertoon-* -maxdepth 2 -path '*/migrations/*.sql' \
      -printf '%f\n' | grep -oE '^[0-9]+' | sort -n | tail -1

🔴 **No uses `ls`.** Aplicadas 74, máximo en disco **76 → libre el 77**, y se
vence en minutos si otro agente está trabajando a la vez.

CÓMO SE REPORTA
  * **Un veredicto tiene fecha.** El del 10-nov tiene nueve días; re-medilo antes
    de citarlo.
  * **Un control tiene que ejercitar la misma cadena de casts que la consulta
    real.** Es la lección que esta misma investigación ya pagó una vez.
  * **Que la respuesta sea "no se puede sin falsos positivos" es un resultado
    completo.** Si la re-medición encuentra un repdigit de 7+ dígitos legítimo,
    decilo y no fuerces la guarda.
  * Honestidad 100%, cero condescendencia. **Avisá cualquier decisión que tomes
    por tu cuenta.**
  * Español, directo, sin preámbulos.
```
