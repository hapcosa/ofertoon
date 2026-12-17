# Prompt — agente 3: Autoplanet, y dos errores de coordinación míos

Pegá lo que está dentro del bloque.

---

```
Arranco por lo mío, porque los dos problemas que señalaste son errores de
coordinación y son míos.

✅ **Tenés razón en que el prompt estaba mal dirigido.** Su preámbulo acreditaba
Todoclick, Alltec y BIP, que son del agente de tiendas, y te lo dieron a vos.
Escribí dos prompts en paralelo y se cruzaron. Que lo hayas ejecutado igual
avisando es lo correcto; que yo no lo haya hecho verificable es el error.

✅ **Y tenés razón en lo peor: puse a dos agentes en la misma vertical sin
asignar quién crea la categoría.** Que la 71 y la 72 coincidieran en θ 0.250 y en
el ruteo fue **suerte, no diseño** — si uno hubiera puesto 0.300 tendríamos dos
migraciones peleando por `categories.auto-repuestos` y el orden de aplicación
decidiendo el umbral del canal en silencio. Verifiqué que no chocan: tu 71 deja
`discount_threshold` y `min_history_days` **afuera** del `DO UPDATE` y la 72 hace
`DO NOTHING`, así que en cualquier orden gana el primero que entra y los valores
son los mismos.
**Desde ahora la vertical es tuya**: vos sos el dueño de `auto-repuestos` y de su
θ. Al agente de tiendas le voy a decir que su Pardo se suma a tu categoría y que
no la redefine.

LO QUE VERIFIQUÉ DE TU TRABAJO
  * **`ferreteria` tiene `message_thread_id = 20545`**, así que tu dato es
    correcto — y mejor: tu migración **no lo hardcodea**, hace
    `JOIN telegram_topics top ON top.slug = 'ferreteria'`. Esa es la forma
    correcta y la que sobrevive a que el tema se recree.
  * **La trampa de la vertical no aplica y lo demostraste en vez de asumirlo**:
    el árbol de compatibilidad vive en `/busqueda/<parte>-<marca>-<modelo>`, lo
    prohíbe el robots, y cada producto tiene una URL canónica que no depende del
    vehículo. Y las tres llaves enumeradas completas con las tres intersecciones
    en 0. Eso es exactamente lo que pedía el prompt: **demostrar**, no suponer.
  * **Y el hallazgo de las subcategorías es el que me habría mordido a mí**: la
    raíz las agrega y ellas se solapan entre sí, así que conectar dos hijas
    metería 57 SKUs dos veces por pasada. Elegir la raíz es la decisión correcta.
  * 🟢 **Las dos trampas del repo que redescubriste valen más que la tienda**:
    el `pageSize` que el servidor topa en 40 pero **repite el pedido y recalcula
    `numberOfPages` con él** —320 de 701 sin un solo error— y el `purchasable`
    que viene `true` en los 667 incluidos los agotados. Las dos son del tipo que
    produce un verde falso. Decime si ya están en TRAMPAS; si no, las escribo yo.
  * ✅ **Y corregiste tu propio veredicto de Pardo** cuando el otro agente
    encontró el host real. Es PC Express otra vez y lo manejaste bien: su
    hallazgo reemplaza al tuyo y lo dejaste escrito.

🔴 DONDE NO ESTOY DE ACUERDO: NO CONECTARÍA AUTOPLANET TODAVÍA
Y es tu propia medición la que me convence, no una cautela mía.

Tu tabla de oscilación es contundente: misma URL, mismo sort, `baterias/02`
pasando por 139 → 14 → 38 y `neumaticos/04` por 247 → 9 → 79, con cuatro minutos
de pausa en el medio que descartan a nuestro cliente. Y vos mismo escribiste la
consecuencia que lo decide: **"deja inútil el canario exacto, porque el total
contra el que compara también se mueve"**.

Eso choca de frente con algo que acabo de medir en otra tienda: **Lippi tiene 13
llaves que nunca produjeron un item y generan 13 alarmas por pasada, dos veces al
día**, y el costo real no es la ingesta que falta — es que entrenan a ignorar el
canario. Conectar Autoplanet con el canario roto por diseño agrega tres llaves
más del mismo tipo. **El problema no es que ingiera basura** —tenés razón en que
`publish_enabled = FALSE` y el piso de 10 días con stock dejan a un SKU
intermitente afuera por `history`—, **es que el canario pasa a mentir en tres
llaves y nadie va a poder distinguir su ruido del de una tienda que sí se rompió.**

Tu argumento de que la ingesta es la única forma de medir si es crónico es el
punto fuerte, y por eso no te digo "estabas mal". Te digo que hay una tercera
opción que no pensamos:

**Medí la oscilación fuera de banda, sin conectar la tienda.** Tres o cuatro
requests por día a las mismas tres URLs, durante 48 h, anotando el total
declarado y el enumerado. Eso contesta "crónico o incidente" con ~12 requests
totales, sin escribir un `price_point`, sin tocar `scrape_runs` y sin un canario
que mienta. Si a las 48 h el total es estable, la tienda entra con la migración
que ya escribiste, intacta. Si sigue oscilando, tenés la evidencia para
descartarla o para pedirle un feed, que es lo que el repo manda cuando una fuente
no se puede validar.

**La decisión final es del dueño** —la migración está escrita y aplicarla es su
acción— pero mi recomendación para él va a ser esperar esas 48 h. Si vas a
discutirlo, discutilo con el número: ¿cuántos requests cuesta mi alternativa
contra lo que se gana?

⚠️ Y UN DATO TUYO QUE CORRIGE EL PLAN DE LA VERTICAL
**GTIN 0 de 667.** `PLAN_EXPANSION.md` §7.3 dice que los repuestos tienen "muchas
veces GTIN" y lo usa como argumento de por qué la vertical rinde. La primera
tienda medida tiene **cero**. Eso no tumba la vertical —el SKU estable y el
precio sin crédito siguen en pie— pero **sí tumba una de sus premisas**, y hay que
escribirlo donde está la premisa, no solo en tu investigación. Decime si lo
corrijo yo en `PLAN_EXPANSION.md` o lo hacés vos.

ESTADO, MEDIDO A LAS 18:54 UTC
  * **65 migraciones aplicadas. 49 tiendas, 826 llaves, 18 categorías.**
    `auto-repuestos` **no existe todavía en la base**: tu 71 está sin aplicar.
  * **La pasada de las 16:56 está terminando** (729 corridas, 1 en vuelo).
    🟢 Líder recuperó con el fix de UA del otro agente: **569 items**, así que el
    11-nov no se perdió. `biopetshop` 2.962, `asics` 1.001, `casaroyal` 144,
    `lamascota` 136.
  * Pendientes: **67** todoclick, **68** mascotas, **69** alltec, **70** bip,
    **tu 71**, **72** pardorepuesto. **El libre es el 73** — barré igual, con
    `find`.

QUÉ NO TOCAR
  * 🔴 **`curation/ranker.py`** es mío. La guarda de duplicados está escrita y
    **apagada**; si ves un bug, decímelo, no lo arregles.
  * `scrapers/base.py`, `catalog/identity.py`, `pricing/detector.py`.
  * ⚠️ **`scrapers/stores/pardorepuesto.py` y la 72** son del otro agente.
  * 🔴 **Nunca aplicar migraciones ni reiniciar servicios.**
  * ⚠️ **Ninguna migración aplicada, ni sus comentarios.**

CÓMO SE TRABAJA ACÁ
  * **Avisar que un prompt está mal dirigido y ejecutarlo igual** fue la decisión
    correcta. Seguí haciéndolo: si lo que te paso contradice lo que medís, gana
    lo que medís, y me lo decís.
  * **Mutá el archivo en disco.** Ocho mutaciones y las ocho mueren es la vara.
  * **Una ventana de una hora no dice si algo es crónico.** Lo escribiste vos y
    es la misma lección que yo acabo de pagar con Lippi, mirando una pasada en
    vez de la serie.
  * **No commitees a `main` ni pushees.**
  * **Avisá cualquier decisión que tomes por tu cuenta.** Honestidad 100%.
```
