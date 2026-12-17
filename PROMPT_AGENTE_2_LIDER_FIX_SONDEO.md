# Prompt — agente 2, Líder: el sondeo se desplegó y ya se activó solo — el umbral de re-pausa está mal. 2026-11-24 ~13:50 UTC

Pegá lo que está dentro del bloque.

---

```
Sos el agente de Líder en OfertasCL, en `ofertoon-lider4`
(`feat/lider-descubrimiento`). Tu trabajo anterior (sondeo + ampliación de
catálogo) está **desplegado en producción desde el 23-nov ~19:35 UTC** —
migraciones 77 y 78 aplicadas, imagen reconstruida, scraper recreado, pasada
manual disparada. Funcionó: `cereales` y `pastas-y-salsas` ya traen ítems
reales, y el sondeo de `limpieza-de-ropa` encontró señal y reactivó la llave
automáticamente, tal como lo diseñaste.

    cd ~/servicios/ofertoon-lider4
    git fetch /home/donaldchavez/servicios/ofertoon main
    git merge --ff-only FETCH_HEAD

EL PROBLEMA, MEDIDO EN PRODUCCIÓN, NO EN TEORÍA
El sondeo encontró 1 ficha real el 24-nov de madrugada y reactivó
`limpieza-de-ropa` (correcto, tu diseño). La pasada completa que siguió
corrió sobre las 1.630 URLs y encontró **1 ítem** — `ok=1 muro=1629`. Como tu
condición de re-pausa es `not found` (es decir, exactamente 0), **la llave
se quedó activa** y va a seguir corriendo pasadas completas de 1.630 URLs
indefinidamente mientras siga encontrando al menos 1 ficha por pasada —
que es exactamente el comportamiento que `aceites-y-condimentos` ya
demuestra desde hace dos semanas (nunca da cero, siempre deja pasar un
25-28%). Si `limpieza-de-ropa` empieza a comportarse igual, **el ahorro de
la vía 5 desaparece por completo**: vuelve a costar los ~27 min por pasada
que se vino a evitar, solo que ahora "activada por error" en vez de "nunca
pausada".

(Como parche temporal mientras armás el fix, la coordinación puede o no
haber vuelto a pausar la llave a mano con un `UPDATE` directo — no asumas
ningún estado; consultá `store_categories.is_active` antes de tocar nada.)

LO QUE HAY QUE CAMBIAR
El criterio de "¿esto fue una recuperación real o un hit aislado como los
que ya tiene `aceites`?" no puede ser "¿dio exactamente cero?". Necesita un
umbral que distinga una llave que volvió a comportarse como `aceites`
(25-28% de éxito sostenido) de un hit aislado. Algunas opciones, pensalas
y elegí la más simple que no necesite otra ronda de diseño:

  1. Re-pausar si el **porcentaje** de ítems encontrados en la pasada
     completa está por debajo de un piso (por ejemplo, algo claramente
     menor al ~25% que ya tolerás como "intermitente normal" en aceites —
     1/1.630 = 0,06% no es lo mismo que 259/1.013 = 26%).
  2. Exigir **dos pasadas completas consecutivas** con señal antes de
     considerar la llave "recuperada de verdad"; una sola pasada con 1 ítem
     vuelve a pausar directo, sin esperar un cero literal.
  3. Alguna combinación de las dos.

Lo que no cambia: el sondeo de 100 URLs rotativas sigue igual, y "señal" en
el sondeo sigue siendo una ficha real con precio (eso funcionó bien). Es
**solo** el criterio de "¿la pasada completa de verificación alcanza para
quedarse activa?" lo que hay que ajustar.

Agregá un test que reproduzca el caso real: pasada completa con 1 de 1.630
→ vuelve a pausar (o lo que sea que tu umbral elegido diga), no se queda
activa para siempre. Mutación de control: tu umbral actual (`not found`)
tiene que fallar ese test nuevo.

CÓMO VERIFICARLO SIN VOLVER A DESPLEGAR TODAVÍA
Escribí el fix, corré la suite completa de `test_lider.py`, y dejalo
commiteado. **No lo despliegues ni apliques nada** — avisame el hash y yo
coordino el próximo build+deploy, que puede esperar a que haya más cambios
para no hacer un despliegue por cada ajuste chico.

LO QUE **NO** HAY QUE HACER
  * **No toques** `scrapers/http.py`, `scrapers/runner.py`,
    `tests/test_runner_canario.py`, `scrapers/stores/shopify_family.py`,
    `scrapers/base.py`, `curation/ranker.py`.
  * **No agregues una sexta vía** ni reabras las vías 1-3.
  * **No corras ningún `UPDATE` en producción.**

CÓMO SE REPORTA
  * **Verificá el efecto, nunca el mensaje** — el caso real (1 de 1.630) es
    tu propio caso de control, usalo.
  * Honestidad 100%, cero condescendencia. Español, directo, sin preámbulos.
```
