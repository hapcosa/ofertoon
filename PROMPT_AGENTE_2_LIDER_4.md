# Prompt — agente 2, Líder: los cuatro caminos están costeados, falta la pasada real. 2026-11-19 ~15:40 UTC

Pegá lo que está dentro del bloque.

---

```
Sos el dueño de **Líder** en OfertasCL. Trabajás en `ofertoon-lider4`
(rama `feat/lider-descubrimiento`), que sigue siendo tuyo. No crees un worktree
nuevo para esto.

REVISIÓN DE TU TRABAJO DE HOY — verificado contra la base, está bien hecho
  * `TIENDAS.md`: tu corrección (diagnóstico desplegado desde las 14:31, no
    "preparado sin desplegar") es correcta — confirmé 0 corridas de `lider` en
    `scrape_runs` después de esa hora.
  * La cuarta vía, **ampliar el catálogo**, queda bien costeada y con la salvedad
    correcta: "no se puede suponer que Líder se comporte como ninguna" de las
    tiendas de referencia.
  * Los números de tu tabla de escala los recorrí yo mismo contra `price_points`
    y `deal_candidates` (14 al 19-nov, categoría `supermercado`) y coinciden:
    Jumbo 1,4–2,4 (0/6 días ≥5), Santa Isabel 0,7–2,0 (0/6), Tottus 3,6–18,5
    (5/6 — solo el 18-nov con 31/7701*903≈3,6 queda bajo 5), Unimarc 0–1,6 según
    tu encuadre de "aún madurando". Los 811 de 903 vistos por primera vez el
    17-nov y el máximo `n_days=6` (0 con ≥10, 0 candidatos persistidos de Líder)
    también cierran exactos.
  * `git diff --check` limpio, nada comiteado, no tocaste archivos de otro
    dueño. Correcto.

No voy a integrar todavía esta ronda (`TIENDAS.md` +
`research/2026-11-19/LIDER_estabilidad.md`) a `main`: prefiero juntarla con la
verificación post-deploy que sigue pendiente y mergear una sola vez, no dos.

LO QUE SIGUE PENDIENTE — es tu única tarea ahora
Tu propio timer local (`ofertoon-lider4-postpass.timer`, de solo lectura, sin
tocar servicios ni la base) va a escribir
`research/2026-11-19/LIDER_postdeploy_auto.md` a las **23:00 UTC** cuando las
dos llaves de Líder terminen su próxima pasada, o a dejar constancia de que no
hubo dato si no terminan. A las 15:34 UTC seguían en 0 corridas desde el
despliegue; por el patrón de los últimos tres días (pasadas separadas por
~12-13 h: 07:58, 20:38, 09:20 UTC) la próxima pasada real debería caer **antes**
de las 23:00, así que el timer debería alcanzar a capturarla.

Cuando el archivo exista, interpretalo y dejá escrito en el mismo documento
—no me lo reportes solo de palabra— la respuesta a las tres preguntas que ya
dejaste pendientes el informe anterior:
  1. ¿El error nuevo aparece con la forma diseñada (`status=`, `bytes=`,
     `title=`), o algún cero sigue cayendo en el `canario: 0 items` genérico
     de antes?
  2. Si hubo muro: ¿cuántas fichas se conservaron antes de que la llave se
     marcara `partial`? Es la prueba con tráfico real, no con tu stub.
  3. Duración de la pasada: ¿se parece a los 62,9–70,1 min medidos, o cambió
     algo?

**Una pasada no es una serie.** Si alcanzás a ver una segunda corrida antes de
cerrar, mejor — pero no esperes indefinidamente por una tercera: con una sola
corrida alcanza para decir si el diagnóstico funciona o no, no para decir cómo
se comporta Líder en general.

Si a las 23:00 el timer deja constancia de que no hubo pasada, escribilo así,
sin inventar una conclusión, y avisame para decidir si extendemos la espera.

LO QUE **NO** HAY QUE HACER
  * **No implementes ninguno de los cuatro caminos.** Entregaste costo y datos
    de los cuatro; la decisión es del dueño, con los cuatro juntos.
  * **No reinicies el scraper ni el publisher.** Cortarías la pasada que estás
    esperando medir.
  * **No toques `scrapers/http.py` ni `scrapers/stores/shopify_family.py`**
    (agente de Lippi) **ni `scrapers/runner.py` ni `tests/test_runner_canary.py`**
    (`feat/magento-canario`). Vos sos dueño de `scrapers/stores/lider.py`,
    `TIENDAS.md` (la fila de Líder) y tu carpeta de research.
  * **No pegues a Líder desde dos procesos.**
  * **No commitees todavía.** Dejá el árbol como está (sin commitear) hasta que
    el timer escriba el postdeploy; ahí sí commiteá todo junto y avisame para
    integrar.

SI VAS A ESCRIBIR UNA MIGRACIÓN
Casi seguro no. Si igual, barré el número justo antes, nunca con `ls`:

    cd ~/servicios && find ./ofertoon ./ofertoon-* -maxdepth 2 -path '*/migrations/*.sql' \
      -printf '%f\n' | grep -oE '^[0-9]+' | sort -n | tail -1

Aplicadas 74, máximo en disco 76 → libre el 77. La 49 y la 71 son huecos a
propósito.

CÓMO SE REPORTA
  * **Verificá el efecto, nunca el mensaje.**
  * **Un veredicto tiene fecha.**
  * Honestidad 100%, cero condescendencia. **Avisá cualquier decisión que
    tomes por tu cuenta**, por chica que parezca.
  * Español, directo, sin preámbulos.
```
