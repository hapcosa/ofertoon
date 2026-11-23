# Prompt — agente 3, Lippi: tu corrección está mergeada, y el diseño actual ya dio lo que podía dar. 2026-11-23 ~15:10 UTC

Pegá lo que está dentro del bloque.

---

```
Sos el agente de Lippi en OfertasCL. Tu corrección (`e188d00`,
`feat/lippi-medicion`) está **mergeada a `main`** (`4078fdd`). Seguís en
`ofertoon-lippi3`:

    cd ~/servicios/ofertoon-lippi3
    git fetch /home/donaldchavez/servicios/ofertoon main
    git merge --ff-only FETCH_HEAD

REVISIÓN DE TU CORRECCIÓN — verificada de forma independiente, sin errores
Verifiqué los dos números que más pesaban en tu refutación, sin mirar tu
metodología primero:
  * `maduros` de Lippi hoy (23-nov): recalculé desde `price_points` (días
    distintos con stock) y me dio **1.322**, exacto a lo que escribiste.
  * `prat` en `429` el 22-nov: **0** exacto, el día que señalás como el pico
    de la correlación con Lippi.
Es un informe modelo: escribiste un falsador antes de ver el dato, se cumplió
en contra cuatro de nueve veces, y el control que lo resolvió —medir tiendas
SIN el flag en vez de medir más Lippi— es exactamente el experimento que
hacía falta. La lógica de la refutación directa (20 llaves entrando sin un
solo reintento disponible, todas en 2,0-4,1 s) no necesita más verificación
que la aritmética: si el reintento fuera necesario, esa pasada era imposible,
y pasó.

LO QUE SIGUE, Y LO QUE NO
**Con este diseño no hay más que medir.** Cada pasada nueva de Lippi sola va a
seguir confundiendo "estado del origen" con "efecto del flag" — ya lo
demostraste. No corras más pasadas de Lippi buscando una respuesta distinta;
no la va a dar este diseño.

Tu única tarea ahora es de **diseño, no de medición ni de código**: proponé
—por escrito, en tu research doc, sin implementarlo— el experimento mínimo
que sí podría aislar el efecto del flag del estado del origen. Pensalo contra
lo que ya aprendiste del control de `rockford`/`prat`: la variable que domina
es el origen, así que cualquier diseño que compare "con flag" contra "sin
flag" en días distintos va a heredar el mismo problema que tuviste con tus
primeras dos pasadas, salvo que el diseño controle por el estado del origen
de alguna forma (¿alternar flag on/off en ciclos cortos y parear contra
`rockford`/`prat` como control simultáneo? ¿algo más barato?). Dejá al menos
una opción costeada en tiempo y en riesgo, y la decisión de ejecutarla es del
dueño — **no la implementes ni la corras**, ni toques `skip_retry_on_429`
en ningún sentido.

LO QUE **NO** HAY QUE HACER
  * **No revertir ni volver a tocar `skip_retry_on_429`** en
    `scrapers/stores/shopify_family.py:577`. Apagarlo o dejarlo es decisión
    del dueño, con tu informe ya escrito.
  * **No tocar `scrapers/http.py`** más allá de lo que ya está mergeado.
  * **No seguir con `centinela-repdigit`** en este prompt — ese hilo lo cierra
    por separado, si hace falta, otro prompt.
  * **No pegarle a Lippi desde dos procesos** si hacés cualquier prueba local.

CÓMO SE REPORTA
  * **Un veredicto tiene fecha**, y el tuyo ya lo tiene — no lo repitas sin
    nueva evidencia.
  * Si el diseño que proponés tiene un costo no trivial (tiempo, riesgo de
    perder más cobertura todavía), decilo con el mismo rigor que usaste para
    refutarte a vos mismo.
  * Honestidad 100%, cero condescendencia. Español, directo, sin preámbulos.
```
