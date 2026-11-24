# Prompt — agente 3: el centinela ya costó datos reales en Falabella — evaluar generalizar la captura por producto. 2026-11-24 ~13:55 UTC

Pegá lo que está dentro del bloque en una sesión nueva (o retomá
`ofertoon-centinela` si seguís con contexto de esa tarea).

---

```
Sos un agente de OfertasCL. El centinela repdigit (`scrapers/base.py`,
`f274db7`, mergeado el 23-nov) está en producción desde ayer. Hoy, 24-nov a
las 08:42 UTC, disparó por primera vez en una tienda real: Falabella tenía
un listing (`160163816`, categoría `cat720161/Smartphones`) con
`price_effective = $9.999.999` — un centinela real, no una prueba.

LO QUE YA SE SABÍA Y AHORA ES UN HECHO MEDIDO
El informe original (`research/2026-11-19/CENTINELA_REPDIGIT.md` §3) ya
advertía que solo `vtex_family` captura el `ValueError` por producto y
sigue; los otros 23 módulos (incluido `falabella_family`) no, así que un
centinela corta el resto de la iteración de esa llave. Eso se aceptó como
costo conocido, pero hasta hoy era solo para `vetera`/`bpets` (sin
conectar). **Ya le pasó a una tienda grande y conectada**: esa categoría de
Falabella quedó `status=partial` con **1.510 ítems**, contra **1.713 y
1.749** de las dos pasadas anteriores — se perdieron unos 200-240 productos
de esa pasada puntual, no toda la categoría, pero una parte real.

TU TAREA: evaluar, no implementar todavía
¿Conviene generalizar la captura por producto más allá de `vtex_family`?
Investigá, no asumas la respuesta:

  1. **¿Hay un punto centralizado donde capturar esto una sola vez, en vez
     de 23 adaptadores por separado?** Mirá cómo `runner._run_category`
     envuelve el `async for` de `discover()`. ¿Se puede mover el `try` para
     que envuelva cada `yield`/iteración individual en vez de el generador
     entero, sin romper el contrato de `StoreAdapter`? Si la respuesta
     requiere tocar `scrapers/runner.py`, **no lo toques** — es de
     `feat/magento-canario` — pero decime si esa es la vía correcta de
     todos modos, para que se coordine con ese hilo.
  2. Si no hay vía centralizada razonable, **cuantificá el riesgo real por
     familia**, no por las 23 una por una: ¿cuántas tiendas activas y
     cuántas observaciones por pasada tiene cada familia que NO captura por
     producto? `falabella_family` (falabella, sodimac, tottus) es la más
     grande por volumen — ¿hay otras con volumen comparable que valga la
     pena priorizar?
  3. **¿`falabella_family` sola es un cambio chico?** Mirá cómo
     `vtex_family` lo resuelve hoy y si el mismo patrón se puede portar sin
     rediseñar nada.
  4. El costo de NO arreglarlo: con el centinela ya enganchando casos reales
     (este de hoy), ¿qué tan seguido se puede esperar que esto vuelva a
     pasar? Es medible: contá cuántas veces en los últimos 60 días un
     precio hubiera sido un centinela si la guarda ya hubiera estado puesta
     (puede ser 0 fuera de este caso — medilo, no lo supongas).

Escribí la evaluación en `research/2026-11-24/CAPTURA_POR_PRODUCTO.md` con
una recomendación clara (arreglar ya, en qué orden, o esperar) y el costo de
cada camino. **No toques ningún adaptador todavía** — esto es diseño y
medición, igual que se hizo con el centinela original.

LO QUE **NO** HAY QUE HACER
  * **No implementes el fix** en esta tarea, ni en `falabella_family` ni en
    ningún otro módulo.
  * **No toques `scrapers/runner.py`** aunque concluyas que ahí está la
    solución correcta — avisá, no lo hagas.
  * **No toques `scrapers/stores/shopify_family.py`** si en algún momento
    retomás el hilo de Lippi en el mismo worktree — separá los dos trabajos.

CÓMO SE REPORTA
  * **Un veredicto tiene fecha.**
  * Honestidad 100%, cero condescendencia. Español, directo, sin preámbulos.
```
