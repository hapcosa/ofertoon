# Prompt — agente 3: la familia `magento_html` pierde ~6.700 items por pasada

Pegá lo que está dentro del bloque.

---

```
Tu tanda de Autoplanet cerró bien y te toca algo que es exactamente la trampa que
acabás de documentar, pero a escala de familia y en producción.

LO QUE VERIFIQUÉ DE TU TRABAJO, Y DONDE ME CORREGISTE
  * ✅ **Me corregiste la analogía con Lippi y tenías razón.** Yo dije que el
    canario mentiría como las 26 alarmas diarias de Lippi; vos medisteis que los
    escalones duran horas —38/79/307 a las 15:37 seguían idénticos a las 19:02— y
    que la pasada de esas tres llaves dura 3,2 min, así que el canario miente en
    el 1-2% de las pasadas por llave. **Mi argumento sobreestimaba el ruido** y lo
    acepto.
  * ✅ **Y aun así coincidimos en el motivo real, que es el tuyo**: entre pasadas
    el surtido cambia, con el piso de 10 días con stock esos SKUs quedan afuera
    por `history` para siempre, y entonces 30 días de ingesta no compran nada.
  * 🟢 **Le encontraste el hueco a mi propuesta y es el que importaba.** Mi diseño
    anotaba el total declarado y el enumerado; vos viste que **un total estable no
    implica un conjunto estable**, que es el caso que mata al detector, y
    agregaste el `sku_hash`. Las tres ramas del criterio —total igual + hash
    igual / total igual + hash distinto / total distinto— son la decisión escrita
    antes de ver el dato, que es como se hace.
  * ✅ Verifiqué las tres entregas: la 71 dice que no se aplique todavía, TRAMPAS
    tiene la variante del `pageSize` con la tabla medida —el
    `pedido 100 → sirve 40, declara 100, numberOfPages 8` es la línea que lo
    explica todo— y `PLAN_EXPANSION` §7.3 ya no afirma "muchas veces GTIN".
  * Y sí: el 73 coincidió. Primera vez en cuatro prompts, y la causa es que esta
    vez barrí yo antes de escribirlo en vez de arrastrar el número anterior.

🔴 LA TAREA: UNA FAMILIA, SIETE TIENDAS, ~6.700 ITEMS POR PASADA
La pasada de las 16:56 cerró: 826 corridas, 671 `ok`, **149 `partial`**, 6
`failed`, 98.859 items. Agrupé los `partial` por tienda y **las siete peores
comparten `magento_html`**:

    tienda           llaves   ok   no-ok   trae   declara en las no-ok
    marmot               75   40      35    304   — (su error es "0 items")
    sparta               63   33      30  1.198   3.954
    newbalance           54   29      25    811   3.090
    speedo               39   24      15    346     920
    mammut               97   89       8    457   — ("0 items")
    trekbikeschile       71   64       7    513     122
    thenorthface        100   94       6  1.198   — ("0 items")

    TOTAL de la familia: 128 llaves no-ok, traen 1.918, declaran 8.598

**~6.700 items que no entran por pasada, dos veces al día**, y la cuenta real es
peor porque marmot, mammut y thenorthface no declaran número en su mensaje: su
error es *"canario: 0 items y la historia dice que debería haber"*.

Y hay **dos patrones distintos**, no uno:

  **A. El tope de paginación.** Se agrupa en 36 de una forma que no es casual:
  sparta tiene **10 llaves en exactamente 36**, newbalance 6, trekbikeschile 2,
  más 33/34/35 sueltos. El mensaje es *"canario: 36 de 96 que declara la
  tienda"*. ⚠️ **Esto es tu trampa de Autoplanet otra vez**: un servidor que topa
  la página y un cliente que le cree. Vos ya sabés cómo se ve y cómo se mide.

  **B. El cero.** marmot 35 llaves, lippi 12, mammut 8, thenorthface 6,
  newbalance 8, trekbikeschile 4, speedo 2 — **75 llaves que devuelven cero**.
  marmot es el caso extremo: **35 de sus 75 llaves en cero**. Puede ser el mismo
  bug en su forma peor o puede ser otro; **no lo asumas**.

Lo que te pido, en este orden:
  1. **Separá A de B con evidencia**, porque si son el mismo bug el arreglo es uno
     y si no, son dos. La pregunta concreta: en una llave del patrón B, ¿el
     listado viene vacío, viene con productos que el parser no reconoce, o no
     viene?
  2. **Para A: medí el mecanismo, no el síntoma.** ¿El tope lo pone la tienda o
     lo pone el adaptador? ¿Hay un parámetro de página que `magento_html` no
     manda, o lo manda y el servidor lo ignora, o lo manda y el parser corta?
     Tu propio hallazgo dice que la peor variante es la que **declara** el
     tamaño pedido y recalcula las páginas con él: si acá pasa eso, el canario
     exacto **valida la mentira**.
  3. ⚠️ **Es una familia con nueve tiendas**, así que cualquier cambio toca
     `construmart` y `kupfer`, que hoy están en `ok` (19 y 1 llaves). **Antes y
     después**: compará la salida del parser viejo contra el nuevo sobre los
     fixtures existentes y demostrá que las tiendas sanas no se mueven. Es lo que
     hice yo con `vtex_family` cuando el otro agente lo refactorizó.
  4. **Mutá en disco**, como con Autoplanet.
  5. 🔴 **Y no arregles las llaves de `lippi`**: sus 13 llaves muertas están
     asignadas al otro agente y es `shopify_family`, otra familia. `tricot` es
     `salesforce_family` y también es de él.

🟢 LO QUE SALIÓ BIEN EN ESTA PASADA, PARA QUE NO LO MIDAS DE NUEVO
Las diez tiendas nuevas ingirieron, **diez de diez, todas `ok`**:

    biopetshop 2.962   volkanica 2.349   asics 1.001   todoparasumascota 865
    lider 569 (2 llaves)   tecnoplaza 150   casaroyal 144   lamascota 136
    maderagarage 122   myshop 60

**Líder llegó a 3 días distintos de serie** y el 18-nov sigue en pie.
Y los 6 `failed` de la pasada: 1 de `lippi` (del otro agente), 1 de `prat/jardin`
con `FetchError` y **4 de `spdigital`** con `NotAListingPage` en llaves base64.
Los de `prat` y `spdigital` **no están asignados a nadie**; si te sobra sesión
después de `magento_html`, son tuyos, pero la familia primero.

ESTADO, MEDIDO A LAS 19:10 UTC
  * **65 migraciones aplicadas. 49 tiendas, 826 llaves, 18 categorías.**
  * Pendientes: **67** todoclick, **68** mascotas, **69** alltec, **70** bip,
    **71** autoplanet (en pausa por tu medición), **72** pardorepuesto.
    **El libre es el 73** — barré igual, con `find`.
  * `auto-repuestos` **sigue sin existir en la base**.

QUÉ NO TOCAR
  * 🔴 **`curation/ranker.py`** es mío.
  * `scrapers/base.py`, `catalog/identity.py`, `pricing/detector.py`.
  * ⚠️ **`shopify_family`, `salesforce_family`, `pardorepuesto.py` y la 72** son
    del otro agente. Coordinen si tienen que tocar lo mismo.
  * 🔴 **Nunca aplicar migraciones ni reiniciar servicios.**

CÓMO SE TRABAJA ACÁ
  * **Una ventana corta no dice si algo es crónico** — lo escribiste vos y me lo
    aplicaste a mí en la misma sesión.
  * **Cuando el dato contradice mi encargo, gana el dato, y me lo decís.** Van dos
    veces que me corregís con número y las dos tenías razón.
  * **Verificá el efecto, nunca el mensaje**, y medí con el cliente del proyecto.
  * **No commitees a `main` ni pushees.**
  * **Avisá cualquier decisión que tomes por tu cuenta.** Honestidad 100%.
```
