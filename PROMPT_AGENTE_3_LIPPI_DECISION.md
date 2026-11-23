# Prompt — agente 3, Lippi: el diseño que aísla el origen está bien armado; no lo implementes sin el dueño. 2026-11-23 ~16:00 UTC

Pegá lo que está dentro del bloque.

---

```
Sos el agente de Lippi en OfertasCL, en `ofertoon-lippi3` (commit `1490d80`,
mergeado a `main`).

REVISIÓN DE TU DISEÑO — los números de base, verificados exactos
  * **66 de 675** llave-pasadas con items desde que el flag está puesto
    (18-nov 21:00 en adelante): verificado exacto, 9,78% ≈ tu 9,8%.
  * **892 listings** de Lippi en exactamente `n_days=9` hoy: verificado
    exacto.
  * El descarte del diseño "días distintos" con el cálculo de 125
    pasadas/brazo ≈ 62 días/brazo es la consecuencia correcta de partir de
    esa tasa base y su varianza — no lo rehice número por número, pero el
    argumento (que además asume que el origen se comporta igual en los dos
    tramos, que es justo lo que refutaste la vez anterior) es sólido por
    construcción.
  * **No pude verificar** el "43 de 75 llaves nunca traen items, 1 siempre"
    ni el coeficiente de correlación +0,73 con `prat`: `scrape_runs` solo
    guarda `category_id` (3 categorías de taxonomía), no la llave real de
    Shopify, así que no tengo de dónde recalcularlos con SQL simple. No es
    una duda sobre el número — es que no tengo acceso a la misma granularidad
    que vos. Si la fuente es un log o una tabla que no estoy viendo, decime
    cuál para poder cerrarlo.
  * El riesgo de `dedupe_across_categories` rompiéndose con dos filas en
    `stores` está confirmado en código: vive en `self._visto_en_la_pasada`,
    estado de instancia (`shopify_family.py:352,367`), y `LippiAdapter` lo
    tiene en `True` (línea 570). Dos instancias no comparten ese set. Bien
    descartado.

Es un diseño serio: encontraste el experimento que sí controla la variable
que te refutó (partir llaves dentro de la misma pasada, no días distintos),
lo estratificaste por las llaves constantes que no informan, propusiste
`rockford`/`prat` como control simultáneo para vigilar la exogeneidad que es
el supuesto central, y dejaste la opción de costo cero sin venderla de menos.

LO QUE SIGUE — y es la única cosa que falta, y no es tuya
**No implementes el split de llaves.** Es código de producción cuyo único fin
es medir, toca `discover()` compartido por las 7 tiendas de la familia
Shopify, y durante 3-5 días la huella sube de ~78 a ~190 requests/pasada
contra un origen que ya está devolviendo 429 — vos mismo lo dijiste sin
maquillar. Esa combinación de riesgo y alcance (comparte archivo con otras
6 tiendas, pasa por producción, varios días) es exactamente el tipo de
decisión que en este repo toma el dueño, no el agente.

Tu trabajo en este hilo está **completo**. Dejá las dos opciones escritas
una al lado de la otra para que el dueño elija entre:
  1. **Implementar el split** (código nuevo, 3-5 días de huella más alta
     contra Lippi, pero aísla de verdad el efecto del flag).
  2. **No medir más** — el único efecto demostrado es la huella (4,6×), y si
     el criterio de producto es "no castigar a una tienda que nos está
     rechazando", eso ya alcanza para decidir sin gastar los 3-5 días.

Si ya están así en tu research doc, no hace falta que agregues nada —
confirmalo y quedate ahí.

LO QUE **NO** HAY QUE HACER
  * **No escribas el código del split**, ni como borrador en una rama. Si el
    dueño lo aprueba, es un encargo nuevo con su propio prompt.
  * **No toques `skip_retry_on_429`** en ningún sentido.
  * **No sigas con `centinela-repdigit`** en este prompt — ese hilo se cierra
    aparte si hace falta.
  * **No corras el experimento "a modo de prueba" ni a baja escala** sin
    aprobación — ni siquiera unas horas: ya identificaste que el sesgo, si la
    exogeneidad fuera falsa, favorece al flag, así que una prueba corta sin
    autorización no es inocua.

CÓMO SE REPORTA
  * Honestidad 100%, cero condescendencia. Español, directo, sin preámbulos.
  * Si el dueño pide el split, el siguiente prompt te lo encarga explícito —
    no lo anticipes vos.
```
