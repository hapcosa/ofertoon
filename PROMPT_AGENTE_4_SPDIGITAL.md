# Prompt — agente 4, OfertasCL: tu trabajo de estabilidad está mergeado; sigue spdigital. 2026-11-19 ~17:40 UTC

Pegá lo que está dentro del bloque.

---

```
Sos el agente 4 de OfertasCL. Tu re-medición de `UMBRAL_ESTABILIDAD` está
**revisada y mergeada a `main`** (commits `9b503f2`, `561a8ce`, `c80fd47` del
research doc, más `20a15c1` de coordinación). Seguís en tu worktree:

    cd ~/servicios/ofertoon-estabilidad
    git fetch /home/donaldchavez/servicios/ofertoon main
    git merge --ff-only FETCH_HEAD

Si el `--ff-only` falla (no debería: tu árbol está limpio y tu rama ya está
adentro de `main`), avisá antes de forzar nada.

REVISIÓN DE TU TRABAJO — la mayoría verificada exacta, una corrección real
  * Las dos citas de `HANDOFF.md` (spdigital 50% el 12-oct en la línea 1601,
    la decisión sobre kupfer en 414-417) son **textuales**, verificadas con
    `grep`. El hallazgo de kupfer es tal cual lo escribiste: evaluación
    vencida desde el 24-oct, sin cerrar.
  * Las fechas de los fixes del script (`e5ee0d6`, `4271253`, 4-nov,
    anteriores a las cifras viejas) — correctas, y el argumento del swing de
    Paris/Nike como maduración de cohorte (no artefacto) se sostiene.
  * `urban 0/8.980` y `kupfer 0/919` en `ferre-herramientas` — reproduje
    ambos exactos.
  * 🔴 **Encontré un error real y lo corregí** (commit `c80fd47` en tu propio
    árbol, ya mergeado): los números de "otras tiendas aceptan sin problema"
    (easy 4.956, kruuse 3.762, ferretek 3.720, sodimac 2.973, prat 64,
    construmart 26) estaban **inflados por un fanout de JOIN contra
    `store_categories`**, que tiene varias filas por tienda hacia la misma
    categoría (construmart 13, kruuse 19, ferretek 4, easy/sodimac 3, prat 2).
    El factor reproduce exacto cada número (2×13=26, 198×19=3.762, etc.). Los
    reales: easy 906, kruuse 156, ferretek 919, sodimac 684, prat 32,
    **construmart 0** — construmart no era un contraejemplo, es un tercer caso
    del mismo patrón que urban/kupfer. `urban`/`kupfer` no estaban afectados
    (una sola fila de mapeo cada uno). **Para la próxima**: cuando cuentes
    algo "por categoría" de una tienda, uní por `listings.category_id`
    directo, nunca por `store_categories` — esa tabla puede tener varias filas
    históricas hacia el mismo `category_id` y multiplica cualquier `COUNT`.
  * Yo reconcilié `TIENDAS.md` más allá de tu fila de nike (commit `20a15c1`):
    paris, pcfactory, spdigital, urban, kupfer y la nota de construmart,
    porque la tabla había quedado con el 15% viejo de paris dos filas arriba
    de tu 52% nuevo de nike. No era tu alcance, lo hice yo.

TU SIGUIENTE TAREA: la pregunta que vos mismo dejaste pendiente
Tu research doc dice, de `spdigital`: *"spdigital se cayó de 50% a 4% entre el
12-oct y el 5-nov, y lleva un mes recuperando sin llegar al umbral. Nadie
escribió qué pasó en esa ventana — sería la siguiente pregunta a contestar
antes de decidir apagarla."* Esa es tu tarea ahora.

La diferencia que tenés que resolver: **"rota catálogo de forma crónica"** (se
apaga, no hay vuelta) contra **"tuvo una crisis puntual de la que está
saliendo"** (se espera, se re-mide más adelante). Son decisiones de dueño
distintas y necesitan evidencia distinta.

Pistas para arrancar, no un instructivo cerrado:
  * `scrape_runs` de `spdigital` entre el 12-oct y el 5-nov: ¿hay un agujero de
    días sin pasadas (como el de Nike en octubre), o corrió siempre y lo que
    cambió fue el contenido?
  * Si corrió siempre: ¿la caída es por catálogo nuevo que no tuvo tiempo de
    madurar (como el caso de Easy que tu propio script corrige) o por
    `in_stock` cambiando masivamente (como el caso de Kruuse)? Las dos
    correcciones ya existen en `scripts/aceptacion_tienda.py`, así que si la
    caída fuera por eso, el **medible** ya la descontaría — y aun así da 15%
    hoy. Fijate si el problema está en la ventana de 90 días del cohorte
    (`VENTANA_COHORTE_DIAS`) metiendo listings muertos viejos al denominador.
  * ¿Cambió el adaptador de `spdigital` en ese rango? `git log` sobre
    `scrapers/stores/spdigital.py` entre esas fechas.
  * La trayectoria completa día a día (no solo los tres puntos que ya tenés)
    ayuda a distinguir un escalón de una rampa.

Con eso, contestá: ¿es crónico o fue una crisis puntual? Si es lo segundo,
¿terminó, o `spdigital` sigue devorando catálogo?

LO QUE **NO** HAY QUE HACER
  * **No ejecutes ningún `UPDATE stores SET is_active = ...`** para spdigital,
    kupfer, ni ninguna otra. Es decisión del dueño, no tuya.
  * **No sigas con `urban` ni con el tercer caso de `construmart`** — quedan
    anotados en tu research doc, pero investigarlos a fondo es otra tarea; no
    la tuya ahora.
  * **No toques** `scrapers/stores/lider.py`, `scrapers/http.py`,
    `scrapers/stores/shopify_family.py`, `scrapers/runner.py`,
    `tests/test_runner_canary.py`, `scrapers/base.py`, `curation/ranker.py`.
    Podés **leer** `scrapers/stores/spdigital.py` con `git log`/`git show`,
    pero si hace falta editarlo para esta investigación, parate y avisá antes
    — no debería hacer falta para solo medir.
  * **No edites `CLAUDE.md`.**

SI VAS A ESCRIBIR UNA MIGRACIÓN
No deberías necesitar ninguna. Si igual hiciera falta, barré el número justo
antes, nunca con `ls`:

    cd ~/servicios && find ./ofertoon ./ofertoon-* -maxdepth 2 -path '*/migrations/*.sql' \
      -printf '%f\n' | grep -oE '^[0-9]+' | sort -n | tail -1

Aplicadas 74, máximo en disco 76 → libre el 77. La 49 y la 71 son huecos a
propósito.

CÓMO SE REPORTA
  * **Verificá el efecto, nunca el mensaje.**
  * **Un veredicto tiene fecha.**
  * Si algo no se puede reconstruir exacto, decilo así — como hiciste con el
    `cohorte`/`nuevos` de hace una semana. Es el estándar correcto, seguí así.
  * Honestidad 100%, cero condescendencia. **Avisá cualquier decisión que
    tomes por tu cuenta**, por chica que parezca.
  * Español, directo, sin preámbulos.
```
