# Prompt — agente 4, OfertasCL: UMBRAL_ESTABILIDAD está stale desde el 9-nov, y el swing es grande. 2026-11-19 ~16:30 UTC

Pegá lo que está dentro del bloque en una sesión nueva.

---

```
Sos un agente de OfertasCL. Tu tarea es **medir, no implementar**: re-medir
`UMBRAL_ESTABILIDAD` (`scripts/aceptacion_tienda.py`), que `CLAUDE.md` tiene
escrito con datos del **2026-11-09**, y `TIENDAS.md` con datos del **2026-11-05**
en la fila de Nike — ambos con 10 y 14 días de atraso respectivamente.

    cd ~/servicios/ofertoon
    git worktree add ../ofertoon-estabilidad -b feat/estabilidad-tiendas main
    cd ../ofertoon-estabilidad

Nunca en `~/servicios/ofertoon`. Esto es lectura de base + un research doc +,
si corresponde, una fila de `TIENDAS.md`: no debería hacerte falta `pytest`,
pero si lo corrés, base propia (`ofertas_test_estabilidad`) y un proceso a la
vez.

YA CORRÍ ESTO YO (coordinación), a las 16:25 UTC del 19-nov — arrancás de acá,
no repitas el comando sin razón:

    cd ~/servicios/ofertoon
    set -a && . ./.env && set +a
    export DATABASE_URL="${DATABASE_URL/@postgres:5432/@localhost:5436}"
    python -m scripts.aceptacion_tienda

Filas que importan (hay más en la salida completa, volvé a correrlo si las
necesitás todas):

    tienda      días  cohorte  medible  maduros   %   %bruto  acept.  veredicto
    falabella   108    32799    32799     3025    9%      9%    4957  APAGAR
    paris       108     5087     5087     2365   46%     46%    5569  MANTENER
    nike         49     3487     3298     1699   52%     49%      86  MANTENER
    spdigital   108      181      181       27   15%     15%     412  APAGAR
    urban        57      276      276      220   80%     80%       0  REVISAR (sin aceptados propios)
    kupfer       56       24       24       23   96%     96%       0  REVISAR (sin aceptados propios)

LO QUE ESTO CONTRADICE, Y ES TU PRIMER TRABAJO: explicar el swing, no solo
reportarlo
  * `CLAUDE.md` (Estado, fechado 2026-11-09): *"`UMBRAL_ESTABILIDAD = 0.40` manda
    apagar Falabella (8%) y Paris (15%), que son el 46% del canal."* **Paris hoy
    da 46%, no 15%** — pasó de reprobar a aprobar cómodo. Falabella se mantiene
    reprobada (8%→9%, sin cambio real).
  * `CLAUDE.md` también dice *"Nike da 30%... 21% de sus listings a uno o dos
    días. Re-medir ~2026-11-10"* — vencido hace 9 días. Hoy da **52%**.
  * `TIENDAS.md` línea 69 (escrita el **2026-11-05**, confirmé con `git blame`)
    dice *"nike: 0% ⚠️ por el agujero de octubre, no por rotación"*. También
    quedó atrás.
  * **Antes de festejar el swing, descartá que sea un artefacto de medición**:
    el script tuvo dos fixes el **2026-11-04** (`e5ee0d6` días observados vs.
    calendario, `4271253` descuento de listings sin stock), **ambos antes** de
    que se escribieran las tres cifras viejas de arriba. O sea el salto de Nike
    y Paris **no es** porque el script se corrigió después de medirlos mal — ya
    estaba corregido cuando se escribieron. La hipótesis más simple es que son
    10-14 días más de historia acumulada destrabando cohortes que estaban al
    borde. Confirmalo mirando `nuevos` y `cohorte` de Nike y Paris en una
    corrida de hace una semana si podés reconstruirla, o al menos razonalo con
    `dias_con_serie` (columna `serie`) y `VENTANA_COHORTE_DIAS = 90`: ninguno de
    los dos tiene el agujero de octubre (14-18 oct) fuera de la ventana de 90
    días todavía, así que si siguiera pesando tendría que verse. Si no podés
    reconstruir el número exacto de hace una semana, decilo así — no inventes
    una serie intermedia.

TU SEGUNDO TRABAJO: lo que nadie estaba mirando
`spdigital` (15%, APAGAR, 412 aceptados ya publicados) y los dos `REVISAR`
(`urban` 80% y `kupfer` 96%, **ninguno con un candidato propio aceptado** pese a
estabilidad alta) no aparecen en ninguna decisión abierta de `CLAUDE.md` hoy.
Medí si son nuevos o si ya se habían visto y quedaron sin anotar — `grep` en
`research/` y en el historial de `CLAUDE.md` antes de asumir que son hallazgos.

QUÉ ESCRIBIR, Y DÓNDE
  * `research/2026-11-19/ESTABILIDAD_catalogo.md`: la re-medición completa, el
    descarte del artefacto de medición, y los hallazgos de `spdigital` /
    `urban` / `kupfer`.
  * `TIENDAS.md`: actualizá **solo** la fila de `nike` (línea 69) con el
    veredicto de hoy y la fecha. No toques ninguna otra fila — `lider` la está
    editando otro agente en paralelo en su propio worktree; si tu merge choca
    contra el suyo, es una línea distinta y no debería chocar, pero no lo des
    por sentado sin mirar.
  * **No edites `CLAUDE.md` directamente.** Es el archivo que todos los agentes
    leen primero y su sección Estado tiene una convención de formato propia;
    dejá la cifra nueva en tu research doc con una propuesta de redacción, y la
    coordinación decide cuándo y cómo plegarla ahí.

LO QUE **NO** HAY QUE HACER
  * **No ejecutes `UPDATE stores SET is_active = false`** para `falabella` ni
    `spdigital`. El script es una consulta, no una acción; apagar una tienda es
    decisión del dueño, y menos todavía con `falabella` (4.957 aceptados ya
    publicados) de por medio.
  * **No toques** `scrapers/stores/lider.py`, `scrapers/http.py`,
    `scrapers/stores/shopify_family.py`, `scrapers/runner.py`,
    `tests/test_runner_canary.py`, `scrapers/base.py`, `curation/ranker.py`.
    Todos tienen dueño esta sesión.
  * **No reinicies el scraper ni el publisher.**
  * **No commitees sin avisar**, pero esto sí podés commitearlo vos mismo en
    cuanto termines — es trabajo propio sin conflicto, a diferencia de lo que
    están esperando los otros agentes.

SI VAS A ESCRIBIR UNA MIGRACIÓN
No deberías necesitar ninguna para esto. Si igual hiciera falta, barré el
número justo antes, nunca con `ls`:

    cd ~/servicios && find ./ofertoon ./ofertoon-* -maxdepth 2 -path '*/migrations/*.sql' \
      -printf '%f\n' | grep -oE '^[0-9]+' | sort -n | tail -1

Aplicadas 74, máximo en disco 76 → libre el 77. La 49 y la 71 son huecos a
propósito.

CÓMO SE REPORTA
  * **Verificá el efecto, nunca el mensaje.**
  * **Un veredicto tiene fecha** — el tuyo también, cuando lo escribas.
  * Honestidad 100%, cero condescendencia. **Avisá cualquier decisión que
    tomes por tu cuenta**, por chica que parezca.
  * Español, directo, sin preámbulos.
```
