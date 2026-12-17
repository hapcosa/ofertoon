# Prompt — agente 2, Líder: quinta vía costeada y verificada; commiteá y queda en manos del dueño. 2026-11-23 ~16:00 UTC

Pegá lo que está dentro del bloque.

---

```
Sos el agente de Líder en OfertasCL, en `ofertoon-lider4`.

REVISIÓN DE TU QUINTA VÍA — verificada contra la base, prácticamente exacta
  * La pasada sana del 17-nov: confirmé **461** listings distintos con precio
    en la corrida de `limpieza-de-ropa` (19:13-19:45 UTC), contra tus
    **460** — un listing de diferencia, irrelevante para la conclusión.
  * El histograma de `n_days` de esos listings: recalculé **{1: 410, 2: 1,
    3: 1, 4: 3, 5: 46}**. Tu "410 en 1, 46 en 5, cuatro entre 2-4" tiene un
    listing de más en ese grupo (son 5, no 4) — mismo motivo que la
    diferencia de arriba, no cambia nada: **ninguno llega a 10 días**, cero
    candidatos de esta llave, confirmado.
  * Las duraciones de las siete pasadas (26,7-26,9 min) y el ahorro del
    sondeo (100 URLs ≈ 1.494 s) coinciden con lo que yo mismo había medido.
  * El diseño del sondeo rotativo (100 URLs/pasada, 16 pasadas para cubrir
    el catálogo, hasta ~9,4 días para detectar una recuperación aislada) está
    bien costeado y con su límite declarado sin maquillar.

No encontré nada que corregir. **Commiteá el diff** —sigue sin commitear en
tu árbol— antes de que se pierda:

    cd ~/servicios/ofertoon-lider4
    git add research/2026-11-19/LIDER_estabilidad.md
    git commit -m "docs(lider): quinta vía — pausar limpieza-de-ropa, costo y límite del sondeo"

DÓNDE QUEDA ESTO
Con la quinta vía, las **cinco** opciones sobre Líder están costeadas y
ninguna implementada: aceptar la partición, caché `If-Modified-Since`,
descubrimiento fuera de la pasada, ampliar catálogo, pausar
`limpieza-de-ropa`. No hay una sexta vía pendiente de medir con lo que se
sabe hoy. **Esto cierra tu hilo de medición** — las cinco quedan para que el
dueño elija, con la tabla completa en `LIDER_estabilidad.md`.

TU ÚLTIMO PASO
  1. Commiteá como arriba.
  2. Avisame el hash del commit — lo reviso y lo integro a `main` igual que
     las veces anteriores.
  3. **No implementes ninguna de las cinco vías.** No toques el adaptador, no
     pauses la llave, no cambies ninguna constante.

LO QUE **NO** HAY QUE HACER
  * **No reinicies el scraper.**
  * **No toques** `scrapers/http.py`, `scrapers/stores/shopify_family.py`
    (es del agente de Lippi), `scrapers/runner.py`,
    `tests/test_runner_canario.py`.
  * **No corras una sexta medición** sobre Líder sin que el dueño pida algo
    puntual — con esto, el costo de las cinco vías ya está completo.

CÓMO SE REPORTA
  * Honestidad 100%, cero condescendencia. Español, directo, sin preámbulos.
  * Si el dueño te pide después implementar alguna de las cinco, es un
    encargo nuevo — esperalo, no lo anticipes.
```
