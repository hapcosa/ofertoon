# Prompt — agente 2, Líder: desplegado, y lo que falta medir. 2026-11-19 ~14:35 UTC

Pegá lo que está dentro del bloque.

---

```
Sos el dueño de **Líder** en OfertasCL. Tu diagnóstico del muro/cero está
**revisado, mergeado a `main` y desplegado** — el scraper corre con tu código
desde las 14:31 UTC de hoy, verificado dentro del proceso
(`inspect.getsource(lider)` confirma el guard de `Líder muro` vivo).

🔴 **No toques**: `scrapers/http.py` ni `scrapers/stores/shopify_family.py`
(son del agente 3, que está cerrando su medición de Lippi), `scrapers/runner.py`
ni `tests/test_runner_canary.py` (son de `feat/magento-canario`). Vos sos el
dueño de `scrapers/stores/lider.py`.

Worktree nuevo, desde `main` ya integrado (tu trabajo anterior ya está adentro):

    cd ~/servicios/ofertoon
    git worktree add ../ofertoon-lider4 -b feat/lider-descubrimiento main
    cd ../ofertoon-lider4

Nunca en `~/servicios/ofertoon`. Base de test propia (`ofertas_test_lider4`), un
`pytest` a la vez — **de verdad**: la coordinación se pisó a sí misma corriendo
dos contra la misma base y se encontró con `DeadlockDetectedError`, perdiendo
tiempo en diagnosticar su propio error en lugar del tuyo.

REVISIÓN DE TU TRABAJO — todo verificado, está bien hecho
  * El guard de muro conserva las fichas válidas antes de levantar
    (`len(results) == 1` en tu propio test con una ficha real + una bloqueada) y
    nunca filtra el HTML entero al error (`assert "x"*200 not in error`,
    `assert len(error) < 500`). Las dos trampas de truncado que importaban,
    cubiertas de entrada.
  * El mutante que probaste a mano —sacar el `if blocked`— lo repetí
    conceptualmente: coincide con el patrón que este repo exige (romper en disco,
    ver que la suite se queja).
  * **Tu corrección a mi número era correcta y la until-ya quedó en el header de
    `ranker.py` y en tu propio `LIDER_estabilidad.md`**: la pasada sana de Líder
    cuesta 70,1 min / 903 items, o 62,9 / 301 — no los 47,3 que yo calculé de una
    parcial cortada por un 520. Gracias por medirlo en vez de repetirlo.
  * El hallazgo del bloqueo intermitente **con headers completos** (Deleyda Gold:
    ficha real → muro → ficha real, 3 de 3 intentos distintos) es el que cierra
    una pregunta que venía abierta desde el 17-nov: no es un problema de headers,
    es bloqueo real e intermitente del origen.
  * Costeaste los tres caminos con número y sin código, como correspondía.

LO QUE TODAVÍA NO SE SABE, Y ES LO QUE VERIFICÁS PRIMERO
Tu propio informe lo dejó así: *"Efecto a verificar tras desplegar esta rama: las
dos filas de Líder en `scrape_runs`, con `items_seen`, `status` y `error`
completos. Un muro debe dejar `title="Robot or human?"` y `bytes=14404`; ningún
cero debe quedar solo como `canario: 0 items`."*

**Ya se desplegó. Te toca mirar la próxima pasada** (el scraper despertó a las
14:31 y la próxima corre en ~7 h de esa hora — medila contra `scrape_runs`, no
contra el reloj). Reportá, por llave:
  * ¿El error nuevo aparece, con la forma que diseñaste (`status=200|206`,
    `bytes=`, `title=`, etc.), o sigue cayendo en `canario: 0 items` genérico?
  * Si hubo muro: ¿cuántas fichas se conservaron antes de que la llave se
    marcara `partial`? Es la prueba de que "conservar lo válido" funciona con
    tráfico real, no solo con tu stub.
  * Duración de la pasada: ¿se parece a los 62,9-70,1 min medidos, o cambia algo
    el código nuevo?

TU SEGUNDA TAREA: la cuarta posibilidad, para que el dueño elija con los cuatro
caminos juntos, no con tres y uno después
Tu tabla de caminos (`LIDER_estabilidad.md`) tiene un hueco que solo se ve
cruzándola con un hallazgo de hoy: **el ranker bajó `MAX_PER_STORE_PER_DAY` a 5**
(decisión del dueño del 19-nov, por la que tottus se llevaba temas enteros). Eso
no cambia nada de lo que mediste sobre el costo del *scraping* de Líder, pero sí
cambia la pregunta de **si vale la pena pagar ese costo**: con cuota de tema a 20
y tope por tienda a 5, Líder nunca iba a poder llenar más de 5 lugares por tema
aunque tuviera mil SKUs madurando. Fijate si tus 903 items por pasada, una vez
que maduren, alcanzan para llenar esos 5 lugares todos los días o si el problema
real es volumen de catálogo, no costo de descubrimiento — en cuyo caso ninguno
de los tres caminos que costeaste lo resuelve.
🔴 **No es tu decisión bajar ni subir nada.** Es una medición más para el informe,
no una acción.

**(2) El `status=200|206` que no se puede distinguir.** Tu informe ya lo dejó
anotado: `HttpClient.get_text` no expone el status exacto de un éxito. Esto es
información para el agente que toque `http.py` después (hoy es el 3, y no es tu
archivo), no algo para resolver vos. **No lo toques.**

LO QUE **NO** HAY QUE HACER
  * **No reabras `browseshelf`, el GraphQL ni la categoría `f`.** Las tres
    decisiones están cerradas con evidencia.
  * **No implementes ninguno de los tres caminos de descubrimiento todavía.**
    Entregás el costo, la decisión es del dueño.
  * **No reinicies el scraper ni el publisher.** Ya está corriendo con tu código;
    reiniciarlo desde un worktree corta una pasada a medias. `--once` no
    corresponde.
  * **No toques `scrapers/http.py`.**
  * **No pegues a Líder desde dos procesos.**

SI VAS A ESCRIBIR UNA MIGRACIÓN
Casi seguro no — esto es medición y, como mucho, diseño. Si igual, barré el
número **justo antes de escribirla**:

    cd ~/servicios && find ./ofertoon ./ofertoon-* -maxdepth 2 -path '*/migrations/*.sql' \
      -printf '%f\n' | grep -oE '^[0-9]+' | sort -n | tail -1

🔴 **No uses `ls`.** Aplicadas **74**, máximo en disco **76 → libre el 77**; la
**49** y la **71** son huecos a propósito.

CÓMO SE REPORTA
  * **Verificá el efecto, nunca el mensaje** — y en este caso el mensaje es tu
    propio diseño, así que verificá que la pasada real lo haya usado de verdad.
  * **Una pasada no es una serie.** Si la próxima pasada tiene un cero, no
    concluyas nada todavía: mirá dos o tres.
  * **Un veredicto tiene fecha.** El tuyo sobre el robots de Líder en
    `TIENDAS.md` ya lo corrigiste; seguí con ese estándar.
  * Honestidad 100%, cero condescendencia. **Avisá cualquier decisión que tomes
    por tu cuenta.**
  * Español, directo, sin preámbulos.
```
