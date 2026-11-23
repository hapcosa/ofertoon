# Prompt — agente 2, Líder: tu verificación está mergeada; falta costear la quinta vía. 2026-11-23 ~15:10 UTC

Pegá lo que está dentro del bloque.

---

```
Sos el agente de Líder en OfertasCL. Tu commit `2a33776`
(`feat/lider-descubrimiento`) está **mergeado a `main`** (`ac180db`). Hubo
conflicto en la fila de `lider` de `TIENDAS.md` —yo había escrito mi propia
versión unas horas antes, con el mismo contenido de fondo— y lo resolví
combinando las dos; no hace falta que lo revises salvo que algo se vea mal.
Seguís en `ofertoon-lider4`:

    cd ~/servicios/ofertoon-lider4
    git fetch /home/donaldchavez/servicios/ofertoon main
    git merge --ff-only FETCH_HEAD

REVISIÓN DE TU VERIFICACIÓN — consistente con lo que yo mismo había medido
Tus números (13/14 corridas con muro diseñado, 0 casos del mensaje genérico
del canario, `limpieza-de-ropa` en 0 items en 6 de 7 pasadas, duración
63,0-66,7 min salvo la del 520 a 52,0) coinciden con lo que yo había
recalculado horas antes por mi cuenta sobre las mismas siete pasadas. Sin
discrepancias que corregir. La explicación del timer (detenido a las
16:08 UTC del 19-nov, causa no registrada) queda como diste cuenta: no la
pude verificar yo mismo con las herramientas que tengo, pero no hay motivo
para dudarla.

LO QUE CAMBIÓ DESDE TU ÚLTIMO INFORME, Y TU SIGUIENTE TAREA
Siete pasadas sin una sola sana dejan un dato que tu tabla de cuatro caminos
(`LIDER_estabilidad.md`) no tenía: **`limpieza-de-ropa` no es una llave
intermitente, es una llave muerta** — 0 de 1.594 URLs en 6 de 7 pasadas,
contra `aceites-y-condimentos` que sí sostiene 259-284 de 1.013 cada vez.
Pagar el rps completo de 1.594 URLs por una llave que no da señal hace al
menos 4 días es una pregunta de costo que ninguno de tus cuatro caminos
contesta, porque los cuatro atacan el *descubrimiento* o el *catálogo*, no
"¿vale la pena seguir pidiendo esta llave en particular".

Costeá una **quinta vía, solo en tu research doc, sin implementarla**: **dejar
de pedir `limpieza-de-ropa` hasta que vuelva a dar señal**. Con el mismo
rigor que las otras cuatro:
  * Cuánto se ahorra por pasada: ~1.594 requests a 1 rps, los ~27 min que hoy
    tarda esa llave completa.
  * Qué se pierde si la llave despierta y nadie la está pidiendo: cuantificá
    el riesgo, no solo el ahorro.
  * Cómo se detectaría que "volvió a dar señal" sin tener que pedirla
    completa cada vez (¿un sondeo liviano? ¿una sola URL de control?) — diseño,
    no código.
  * Dejalo como una fila más en la tabla de caminos, comparable a las otras
    cuatro, para que el dueño elija entre las cinco juntas y no cuatro y una
    después.

LO QUE **NO** HAY QUE HACER
  * **No implementes ninguna de las cinco vías**, ni la nueva ni las cuatro
    viejas. Seguís en modo medición.
  * **No reinicies el scraper.** Ya corre con tu código; reiniciarlo corta
    una pasada a medias.
  * **No toques** `scrapers/http.py`, `scrapers/stores/shopify_family.py`
    (agente de Lippi), `scrapers/runner.py`, `tests/test_runner_canario.py`.
    Seguís siendo dueño de `scrapers/stores/lider.py` y tu research.
  * **No pegues a Líder desde dos procesos.**

SI VAS A ESCRIBIR UNA MIGRACIÓN
No deberías necesitar ninguna para esto. Si igual hiciera falta, barré el
número justo antes, nunca con `ls`:

    cd ~/servicios && find ./ofertoon ./ofertoon-* -maxdepth 2 -path '*/migrations/*.sql' \
      -printf '%f\n' | grep -oE '^[0-9]+' | sort -n | tail -1

Aplicadas 74, máximo en disco 76 → libre el 77. La 49 y la 71 son huecos a
propósito.

CÓMO SE REPORTA
  * **Verificá el efecto, nunca el mensaje.**
  * **Una pasada no es una serie** — ya lo probaste vos mismo con las siete.
  * Honestidad 100%, cero condescendencia. **Avisá cualquier decisión que
    tomes por tu cuenta**, por chica que parezca.
  * Español, directo, sin preámbulos.
```
