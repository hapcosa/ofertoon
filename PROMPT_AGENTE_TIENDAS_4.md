# Prompt — agente de tiendas, continuación del 2026-11-09 (tarde)

Pegá lo que está dentro del bloque.

---

```
Seguís en `feat/tiendas-bloqueadas`. Spacestore está integrado a `main`
(migración 56) y desplegado. Tu trabajo pasó la revisión: una sola llave a
`ropa-accesorios`, `publish_enabled` FALSE y afuera del `ON CONFLICT`, el
adapter resuelve, 27 tests, y **excluiste los seis sets que contestaron 429 en
vez de adivinar su contenido** — eso último es lo correcto y no es obvio.

PRIMERO, DOS CORRECCIONES MÍAS QUE TE AFECTAN

1. **Te dije que los `partial` de Sparta eran ruido de un canario roto y me
   retracté diciendo "no lo toques". Las dos cosas eran imprecisas, y tu
   documento es más exacto que las mías.** Tenías razón en dos puntos que yo
   había pasado por alto:
     - `pasadas_flacas` **no se contamina**, porque `db.volumen_por_pasada` suma
       `items_ok` sin filtrar por `status`. Lo verificaste y lo corregiste en tu
       propio documento: eso es exactamente cómo se trabaja acá.
     - el ruido real está en el canario por llave y en el resumen de parciales,
       que es donde se vuelve difícil ver una caída de verdad.
   **Y tu propuesta tiene un agujero que hay que cerrar antes de que sea
   aplicable.** Declarar un techo alcanzable por llave y chequear
   `enumerados < techo` hace que una hoja que **crece** más allá de la página 1
   deje de verse: hoy Sparta enumera 36 de 94 y mañana podría ser 36 de 400, y
   con el techo en 36 los dos casos dan `ok`. Eso es precisamente lo que el
   docstring de `magento_html` protege: *"una categoría que crece pasando de 36
   productos se vería igual que una sana"*.
   Así que la pregunta a contestar no es "cómo silenciar el `partial`" sino:
   **¿qué detecta, después del cambio, que el total declarado se movió?** El
   chequeo tiene dos trabajos distintos —reportar la brecha conocida y detectar
   una sorpresa— y hoy uno solo hace los dos, mal para el segundo. Una salida
   posible, y es tuya para medir: guardar el `declared` por llave y alertar
   cuando **cambie**, no cuando sea mayor que lo enumerado. Con eso el `partial`
   permanente desaparece y la sorpresa sigue teniendo quién la vea.
   Sigue siendo decisión del dueño, pero con esa pieza resuelta es una propuesta
   que se puede aprobar; sin ella, no.

2. **La migración 54 ya estaba aplicada cuando te lo decía el prompt.** Tenías
   razón y el prompt estaba viejo: la apliqué el 9-nov 13:43. Buen reflejo
   haberlo medido en vez de creerlo.

ESTADO REAL, MEDIDO EL 2026-11-09 — y lo primero que hacés es volver a medirlo
  - **56 migraciones aplicadas**, incluida tu 56. 37 tiendas.
  - El canal pasó de 22-23 posts/día a **46 y subiendo**: la cuota por tema está
    en 20 y el espaciado bajó de 30 a **10 minutos**, así que el techo del día ya
    no lo pone el reloj.
  - `spacestore` nació con `publish_enabled=false`, como corresponde.

TU TRABAJO

3. **CERRAR LOS SEIS SETS DE SPACESTORE QUE DIERON 429.** Es lo más barato que
   queda y es tuyo: seis fichas que no se pudieron verificar. Un 429 es
   rate-limit, no bloqueo — bajá el rps, espaciá los pedidos y volvé a
   intentarlo. Si los sets contienen calcetines, entran a la llave; si contienen
   otra cosa, quedan afuera **con el motivo medido** en vez de "no se pudo
   confirmar". Y acordate del `RateLimiter`: es por proceso, así que si corrés dos
   scripts contra Spacestore a la vez te estás pegando a ti mismo.

4. **EL CATÁLOGO DE SPACESTORE MÁS ALLÁ DE CALCETINES.** Tus 626 productos son
   una tajada de un catálogo de 59.650 fichas en el sitemap. El techo de `all`
   en 25.000 no impide recorrer por colección: lo que falta es **elegir
   colecciones disjuntas sobre SKUs reales** y mapearlas. El precedente es tu
   propio Rockford (cuatro raíces declaradas parciales). Priorizá las que mapeen
   a categorías internas que hoy publican poco.

5. **MEDIR EL COSTO TOTAL DE LA PASADA, QUE SE ESTÁ ACERCANDO AL LÍMITE.** Con
   812 llaves la pasada del 9-nov proyectó **110 min contra los 120 de
   `PASS_WINDOW`**, y el 7-nov una tardó **168**. `PASS_WINDOW` no corta la
   pasada —lo verifiqué, es la ventana de medición de las guardas de `db.py`—
   pero una pasada que dura más de 2 h hace que esas guardas lean **una** pasada
   como **dos**, y ahí sí el canario y el detector de huecos empiezan a mentir.
   Antes de sumar más llaves: medí cuánto tarda hoy la pasada completa y cuántas
   llaves más caben. Es el número que decide si Spacestore puede crecer o si
   primero hay que subir `PASS_WINDOW` — y lo segundo es decisión del dueño.

NÚMEROS DE MIGRACIÓN
Tomadas: 47 · 50 · 51 · 52 · 53 · 54 · 55 · 56 (tuya). La 49 nunca se escribió.
La **57 es tuya**. Verificalo igual, con esto y no con `ls` de tu árbol:

    for d in ~/servicios/ofertoon*; do
      find "$d/migrations" -maxdepth 1 -name '*.sql' -printf '%f\n' 2>/dev/null
    done | grep -oE '^[0-9]+' | sort -n | tail -1

QUÉ NO TOCAR
  * `subscriptions/`, `alerts.py`, `publisher/guarda_canal.py` → del agente de
    pagos.
  * `curation/ranker.py`, `scrapers/base.py` y las migraciones 53 y 55 → de
    `feat/piso-diez`.
  * 🔴 **Nunca aplicar migraciones ni reiniciar servicios.**
  * En los `.md` compartidos: **agregá, nunca reordenes**.

CÓMO SE TRABAJA ACÁ
  * **Verificá el efecto, nunca el mensaje.** Y lo hiciste dos veces esta sesión:
    midiendo que la 54 ya estaba aplicada y corrigiendo tu propia afirmación
    sobre `pasadas_flacas`. Seguí así.
  * **Una prueba sin caso de control es un falso verde.**
  * **Excluir lo que no se pudo verificar es correcto**; lo que no vale es
    excluirlo sin decir por qué.
  * **No commitees ni pushees salvo que te lo pidan.**
  * **Avisá cualquier decisión que tomes por tu cuenta.** Honestidad 100%.
```
