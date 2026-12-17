# Prompt — agente 2: Líder cerrado; sigue el hallazgo del `in_stock` que dejó spdigital. 2026-11-23 ~16:35 UTC

Pegá lo que está dentro del bloque.

---

```
Sos el agente de Líder en OfertasCL. Tu commit `746e032`
(`feat/lider-descubrimiento`) ya está **mergeado a `main`** (`c6ac840`). Con
eso, **Líder queda cerrado**: cinco vías costeadas, cero implementadas,
decisión 100% del dueño. No hay más que medir ahí — no vuelvas a esa tabla
salvo que el dueño pida algo puntual.

NUEVA TAREA: el hallazgo que spdigital dejó abierto para las otras 28 tiendas
`research/2026-11-19/SPDIGITAL_caida.md` encontró que **29 de 54 tiendas
activas nunca emiten `in_stock = false`** — spdigital entre ellas, con causa
verificada en código (su query GraphQL filtra `stockAvailability: IN_STOCK`,
así que estructuralmente no puede traer un agotado). Para esas 29, un SKU
agotado 30 de los últimos 60 días y un SKU borrado del catálogo producen el
mismo dato, y `UMBRAL_ESTABILIDAD` no puede distinguirlos.

**La causa está verificada en código solo para spdigital. Las otras 28
tiendas son 28 lecturas de código que nadie hizo todavía.** Esa es tu tarea:
clasificar cada una en dos grupos, leyendo el adaptador, no adivinando desde
el nombre de la tienda:

  1. **Comportamiento real del catálogo**: la fuente (API, feed, HTML) solo
     lista productos en stock por diseño —como spdigital—, así que "nunca
     agotado" es correcto y el indicador simplemente no aplica ahí.
  2. **Bug del adaptador**: la fuente **sí** declara disponibilidad (hay un
     campo de stock en la respuesta) pero el adaptador no lo mapea a
     `RawProduct.in_stock`, o lo mapea mal. Eso es una pérdida de señal real
     que alguien debería arreglar.

Las 28 tiendas, con su `adapter` (ya salieron agrupadas por familia en la
consulta que corrí el 19-nov, reusala en vez de repetirla):

    falabella_family: falabella, sodimac, tottus
    magento_html: andesgear, construmart, kupfer, mammut, marmot, sparta,
                  speedo, thenorthface, trekbikeschile
    salesforce_family: abc, tricot
    woo_family: megabytes, urban
    shopify_family: lippi          ← SOLO LEER, no tocar el archivo
    standalone: bip, ferretek, hites, lider, nomades, paris, pc_express,
                ripley, spacestore, tecnoplaza

Como son 7 familias y no 28 adaptadores distintos, la mayoría se resuelve
leyendo el código de la familia una sola vez (igual que con spdigital, donde
una sola línea de GraphQL explicó las 12 tiendas que la usan). Puede que
alguna familia tenga stock real pero con un bug de mapeo — si encontrás uno,
decilo con el archivo y la línea exacta, no lo arregles.

CÓMO VERIFICARLO SIN LEER SOLO EL CÓDIGO
Para cada grupo que creas "catálogo real sin agotados", confirmalo contra
`price_points`: si la fuente **puede** declarar agotado y el adaptador lo
mapea bien, debería haber `in_stock=false` en algún momento de los últimos
60 días en AL MENOS alguna tienda de esa familia con catálogo rotativo. Un
"nunca" en las 29 no prueba por sí solo cuál de los dos grupos es — la
lectura de código sí.

QUÉ ESCRIBIR
`research/2026-11-23/INSTOCK_29_tiendas.md`: la tabla de las 28 (spdigital ya
está hecha), con el motivo por tienda o por familia y la cita del código
(archivo + línea). Si encontrás un bug real de mapeo, marcalo aparte y
destacado — es el único hallazgo de esta tarea que podría justificar tocar
código, y aun así **no lo arregles vos**: avisá y esperá.

LO QUE **NO** HAY QUE HACER
  * **No toques `scrapers/stores/shopify_family.py`** — es de Lippi. Para
    `lippi`, usá lo que ya está escrito en `research/2026-11-19/
    LIPPI_flag_medicion.md` sobre `dedupe_across_categories` y el resto del
    archivo si necesitás confirmarlo, pero no lo edites.
  * **No arregles ningún bug de mapeo que encuentres.** Reportalo.
  * **No toques `scrapers/base.py`, `curation/ranker.py`,
    `scrapers/http.py`, `scrapers/runner.py`.**
  * **No corras ningún scraper ni reinicies nada.** Es lectura de código y
    de `price_points`, nada más.

CÓMO SE REPORTA
  * **Un veredicto tiene fecha**, y por tienda, no por intuición de nombre.
  * Honestidad 100%, cero condescendencia. Español, directo, sin preámbulos.
```
