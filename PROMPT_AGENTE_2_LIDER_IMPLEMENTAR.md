# Prompt — agente 2, Líder: el dueño aprobó implementar dos de las cinco vías. 2026-11-23 ~18:00 UTC

Pegá lo que está dentro del bloque.

---

```
Sos el agente de Líder en OfertasCL, en `ofertoon-lider4`
(`feat/lider-descubrimiento`). Hasta ahora medías y costeabas, sin
implementar. **Eso cambió**: el dueño decidió implementar dos de las cinco
vías de `LIDER_estabilidad.md`. Las otras tres (aceptar la partición, caché
304, descubrimiento fuera de pasada) **siguen sin implementarse** — la 1 es
no-acción por definición, y entre la 2 y la 3 el dueño todavía no eligió.
No las toques.

    cd ~/servicios/ofertoon-lider4
    git fetch /home/donaldchavez/servicios/ofertoon main
    git merge --ff-only FETCH_HEAD

Hacelas **en este orden**, cada una su propio commit. La primera es chica y
ya está completamente costeada; la segunda necesita una investigación corta
antes de escribir una sola línea.

---

## Tarea 1 — Pausar `limpieza-de-ropa` con sondeo de 100 URLs rotativas

Tu propio diseño de la quinta vía (`LIDER_estabilidad.md`, sección de la
quinta vía) ya especifica el comportamiento. Implementalo:

  * Mientras `limpieza-de-ropa` esté en modo "pausada": la llave pide **100
    de sus 1.594 URLs conocidas por pasada**, rotando sin reemplazo hasta
    cubrir el snapshot completo (16 pasadas por ciclo), no las 1.594.
  * "Señal" = una ficha `Product` con precio pagable — no alcanza con HTTP
    200 (el muro también da 200). Usá el mismo criterio que ya usás para
    distinguir muro de ficha real.
  * Si una pasada de sondeo encuentra al menos una señal: la **siguiente**
    pasada de esa llave vuelve a pedir las 1.594 URLs completas (sale del
    modo pausado). Si no hay señal, sigue rotando.
  * Si una pasada completa (no sondeo) vuelve a dar ~0 de nuevo, se puede
    volver a pausar — pero esa decisión de cuándo re-entrar en pausa
    dejala simple y explícita en el código, no la sobre-diseñes.

**Antes de escribir código**, resolvé el problema de estado y dejalo
anotado en un comentario o en tu research doc: ¿cómo sabe la llave en qué
grupo de 100 está parada, y si la pasada anterior encontró señal? Pensalo
contra lo que ya existe — por ejemplo, ¿alcanza con derivar el grupo de la
fecha/hora de la corrida (algo determinístico, sin estado nuevo), o hace
falta una fila de estado persistente? Las dos son válidas; la segunda
probablemente pide una migración chica (una columna o una tabla). Elegí la
más simple que cumpla el comportamiento de arriba, no la que te parezca más
elegante.

**No tiene que arrancar pausada por default** para esta primera versión: el
código tiene que *poder* pausar y recuperar una llave, pero si preferís que
la activación inicial (pausar `limpieza-de-ropa` ahora mismo) sea una fila
de datos separada (migración) en vez de un valor hardcodeado, mejor —
separa "el mecanismo" de "la decisión de usarlo en esta llave hoy".

Fixture y test: necesitás un caso con señal en el sondeo (restaura pasada
completa) y uno sin señal (sigue rotando) — el camino feliz solo no alcanza,
es justo la guarda que hay que probar.

---

## Tarea 2 — Ampliar las llaves de catálogo de Líder

**Primero investigá, no escribas la migración todavía.** Antes de agregar
una sola categoría nueva:

  1. Mirá el sitemap/taxonomía real de Líder (igual que investigaste
     `aceites-y-condimentos` y `limpieza-de-ropa` originalmente) y encontrá
     candidatas razonables — no hace falta llegar a los ~1.700-2.200 SKU
     que la medición anterior usó como orden de magnitud, pero la decisión
     de cuántas y cuáles es tuya, justificada con lo que veas.
  2. **Disjunción contra SKUs reales**, no contra nombres de categoría —
     la regla del repo es "ante la duda, no se agrupa". Verificá que las
     categorías nuevas no se solapen con `aceites-y-condimentos` ni
     `limpieza-de-ropa`.
  3. **Revisá si el adaptador ya es genérico sobre la llave** (si
     `scrapers/stores/lider.py` discover() funciona igual para cualquier
     slug de categoría de Líder) o si hace falta código nuevo. Si es
     genérico, esto puede ser **solo una migración de datos**
     (`store_categories`) — no inventes código que no hace falta.
  4. Costeá el tiempo que suman: cada categoría nueva pesa a 1 rps. Fijate
     si el total sigue siendo compatible con la ventana de 2 h una vez que
     sumes la tarea 1 (que resta ~25 min) — no lo mires aislado.

Con eso escrito y justificado, migración numerada:

    cd ~/servicios && find ./ofertoon ./ofertoon-* -maxdepth 2 -path '*/migrations/*.sql' \
      -printf '%f\n' | grep -oE '^[0-9]+' | sort -n | tail -1

🔴 **Barré el número justo antes de escribir, no uses el 77 que yo medí a
las 16:00 UTC** — puede estar tomado para cuando llegues a esta tarea.
`ls` no sirve, solo `find`.

Fixture con payload real de las categorías nuevas, con productos agotados
incluidos si el listado los muestra. Fecha de conexión anotada en el header
de la migración.

---

CÓMO SE DESPLIEGA ESTO — no lo hagas vos, pero dejalo listo
Después de integrar, el orden es: build de la imagen del scraper → verificar
que la imagen tiene los archivos nuevos → aplicar la migración (si la
tarea 2 la generó) → recién ahí recrear el scraper. **No lo ejecutes vos
mismo** — avisame cuando los dos commits estén listos y lo coordino con el
resto (Líder no es el único hilo con cambios pendientes de integrar).

LO QUE **NO** HAY QUE HACER
  * **No toques** `scrapers/http.py`, `scrapers/runner.py`,
    `tests/test_runner_canario.py`, `scrapers/stores/shopify_family.py`,
    `scrapers/base.py`, `curation/ranker.py`. Si cualquiera de las dos
    tareas te parece que *necesita* tocar alguno de estos, pará y avisá
    antes de hacerlo — no es tu archivo.
  * **No implementes la vía 1, 2 ni 3.** Solo la 4 y la 5.
  * **No reinicies el scraper ni apliques la migración.** Es trabajo del
    despliegue coordinado, no de este prompt.
  * **Un `pytest` a la vez**, contra tu propia base de test
    (`ofertas_test_lider4` o la que ya vengas usando).

CÓMO SE REPORTA
  * **Verificá el efecto, nunca el mensaje.** Para la tarea 1, el mutante
    de control es: sacar la condición de "señal" y confirmar que la suite
    se queja.
  * Honestidad 100%, cero condescendencia. **Avisá cualquier decisión que
    tomes por tu cuenta** — en especial el mecanismo de estado de la tarea 1
    y qué categorías elegiste en la tarea 2.
  * Español, directo, sin preámbulos.
```
