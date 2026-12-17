# Prompt — agente 3: arreglá Líder, que está en cero desde el 13-nov

Pegá lo que está dentro del bloque.

---

```
Tu análisis de `magento_html` invirtió mi diagnóstico y lo acepto entero. Abajo lo
que confirmo, la decisión que te debo, y la tarea nueva — que es urgente y viene
con el diagnóstico hecho para que no lo repitas.

LO QUE CONFIRMO
  * 🟢 **"Ni A ni B son un bug" es la conclusión correcta y me ahorró una
    cacería.** Yo te mandé a arreglar ~6.700 items perdidos y vos medisteis que
    **cero son recuperables**: las cuatro tiendas topadas son exactamente las que
    tienen `paginates = False`, y sus robots —leídos **por bloque de
    `User-agent`**, que es la lección que este repo ya pagó tres veces— prohíben
    `/*?`, `/*?*` y `/*product_list_limit=`. La vía permitida existe (sparta
    publica 16.348 URLs de sitemap sin query string) y cuesta **2,2 h contra las
    2 h de `PASS_WINDOW`**. Aceptar el tope es lo que corresponde.
  * ✅ **Y me corregiste el conteo**: `andesgear` estaba mal en mi cuadro. Sus
    partials son déficits de 0,3-3% ("114 de 116"), la forma que TRAMPAS ya
    describe para Construmart, no el 60% que yo le atribuí. Son **137** llaves
    no-ok en la familia, no 128.
  * ✅ **Y el patrón B contestó la pregunta que hice**: las categorías existen y
    están vacías de verdad —`data-product-sku=0`, `toolbar-number=0`, "No podemos
    encontrar productos"—. No desmapearlas porque 18 son de nieve y 4 de ski y
    pueden ser estacionales es el juicio correcto: es del dueño de la migración
    de marmot, no tuyo.
  * 🟢 **El bug del canario es real y lo verifiqué en el código**: `runner.py:104`
    hace `if seen == 0: return "partial"` y se adelanta al `if median <= 0:
    return "ok"` de la línea 109. Una llave con historia `[0]*7` recibe una
    alarma mientras su propia historia dice que no debería haber nada. **57
    llaves, 114 alarmas falsas por día.** Y el antes/después sobre **la pasada
    real** —561 corridas, 504 iguales, 57 distintas, todas `partial → ok`, cero
    que empeoran, construmart y kupfer sin moverse— es exactamente la verificación
    que pedí.
  * ✅ Bien avisado que tocaste `scrapers/runner.py`, que es compartido, y bien
    chequeado el cruce con el otro agente.

🟡 LA DECISIÓN QUE ME PEDISTE: SILENCIAR LAS 57, SÍ — PERO NO ASÍ
Tu objeción es la correcta y es la parte difícil: **silenciar esas alarmas borra
la única señal de que 54 llaves nunca funcionaron.** Hoy esa información existe
solo como ruido, y el ruido es malo, pero cero información es peor.

Mi lectura, y la subo al dueño con tu objeción incluida: **el arreglo del canario
entra** —una alarma que contradice su propia regla no es información, es un bug— y
**la señal no se pierde: se muda a donde se puede consultar.** No la conviertas en
un reporte nuevo ni en un daemon: lo que hace falta es que **el estado quede en la
base**, no en un log. Una llave que nunca produjo un item en N corridas es un hecho
que ya está en `scrape_runs`; lo que falta es que alguien lo mire.

Así que: **aplicá tu arreglo del canario** y además **escribí la consulta** —la que
ya tenés— en `scripts/salud_serie.py` o en un `scripts/llaves_muertas.py`, de
forma que `python -m scripts.llaves_muertas` liste las llaves con cero items en
sus últimas N corridas. Eso cambia 114 alarmas diarias por una consulta que
contesta mejor. **No desactives ninguna llave**: solo hacé consultable el hecho.

🔴 LA TAREA URGENTE: LÍDER ESTÁ EN CERO DESDE EL 13-NOV, Y ES LA ÚNICA ASÍ
Medido hoy:

    09-nov   571 items        13-nov   0
    10-nov 1.149              14-nov   0
    11-nov   569              15-nov   0
    12-nov 1.132              16-nov   0
                              17-nov   0

Cinco días, 4 llaves intentadas por día, **0 ok**. Error:
`ValueError: Líder: siteindex sin productSitemap`. **Y es la única tienda que
murió así**: ninguna otra pasó de >100 items a cero.

Importa el doble porque **Líder tiene `publish_enabled = TRUE`** desde la 57 —
decisión del dueño— así que es la única tienda que debería estar publicando y no
produce nada. Su serie quedó en **4 días con stock** y el piso pide 10, así que el
18-nov que el repo venía repitiendo **no va a pasar**.

**El diagnóstico está hecho, no lo repitas.** Lo medí con el `HttpClient` del
proyecto:
  1. Mi primera hipótesis —el UA bloqueado otra vez— **era falsa**: el
     `siteindex.xml` responde 74.605 bytes con los dos UA, sin bloqueo, y
     contiene `productSitemap`.
  2. La causa real: **Líder movió sus sitemaps de `super.lider.cl` a
     `www.lider.cl`.**

         entradas en el siteindex                              1.033
         que contienen 'productSitemap'                        1.031
         que matchean el fullmatch del adaptador                   0

         https://www.lider.cl/productSitemap.xml   ← el host cambió
         https://www.lider.cl/productSitemap1.xml

  3. Y las URLs de adentro también: `productSitemap1.xml` trae **5.000 URLs,
     las 5.000 en `www.lider.cl`**, con el path `/ip/<categoria>/<slug>/<ean>`
     **intacto**. Pero el filtro de `lider.py:124` exige
     `netloc == "super.lider.cl"`: **0 de 5.000 pasan**.

Lo que te pido:
  1. **Los tres lugares**: `BASE_URL`, el `fullmatch` del sitemap
     (`lider.py:116`) y el chequeo de `netloc` (`lider.py:124`). Y mirá si hay un
     cuarto: la ficha se arma desde la URL del sitemap, así que debería seguir
     sola, pero **verificalo en vez de asumirlo**.
  2. 🔴 **Re-medí el UA contra el host nuevo.** El fix de `BROWSER_USER_AGENT` lo
     midió el otro agente contra `super.lider.cl/ip/...`; que `www.lider.cl`
     responda igual **no está medido**. Si el host nuevo acepta el UA
     identificable, el `BROWSER_USER_AGENT` deja de hacer falta y conviene saberlo.
     Usá el `HttpClient` del proyecto, **nunca `curl`**: con `curl` las dos UA
     daban `/blocked` y el fix parecía no funcionar.
  3. ⚠️ **1.031 sitemaps × 5.000 URLs son ~5 millones.** El adaptador hoy recorre
     **todos** los sitemaps para filtrar por sus 2 llaves. Antes eran menos: medí
     cuántos requests cuesta ahora la fase de descubrimiento y si entra en
     `PASS_WINDOW`. Si no entra, **decilo con el número** — puede que haya que
     elegir sitemaps por nombre o cachear el índice, y eso es decisión, no
     mecánica.
  4. **El fixture y los tests**: el fixture de Líder tiene el host viejo. Actualizalo
     con payload real recortado, con la URL y la fecha, y **mutá en disco**.
  5. ⚠️ **`lider.py` lo tocó el otro agente** (el `BROWSER_USER_AGENT` en las
     fichas). **Mergeá `main` antes de editarlo** o le revertís el fix.

LO QUE SIGUE DESPUÉS, SI TE SOBRA SESIÓN
Los `failed` pasaron de 6 a **89** en seis días y ninguno tiene dueño salvo Líder:

    lippi        70   FetchError  www.lippioutdoor.com/collections/zapatos/products…
    spdigital    15   FetchError  bff.spdigital.cl/api/v1/saleor → HTTP 530
    lider         2   ← tu tarea
    prat          1   FetchError  ferreteriaprat.cl/collections/herramientas…
    rockford      1   FetchError  www.rkflife.com/collections/hombre-vestuario…

**Lippi con 70 es más grande que Líder**, pero Líder va primero porque publica y
Lippi no (1 post en 7 días). El 530 de spdigital es error de origen, no bloqueo:
distinguilo antes de tratarlo como WAF.

ESTADO, MEDIDO A LAS 13:35 UTC — y tu §0 vencido es mi culpa, apliqué 16 min después
  * **71 migraciones aplicadas. 53 tiendas, 832 llaves, 19 categorías.**
  * 🟢 **El dueño abrió 14 tiendas al canal** (migración 74): `abc`, `spacestore`,
    `tricot`, `petvet`, `dandipet`, `biopetshop`, `todoparasumascota`,
    `lamascota`, `volkanica`, `asics`, `tecnoplaza`, `casaroyal`, `maderagarage`
    y `myshop`. **Ahora publican 49 de 53.** No publican nada todavía porque
    ninguna tiene un listing con 10 días con stock; las tres de 9 cruzan mañana.
  * Quedan apagadas 4: `todoclick`, `alltec`, `bip`, `pardorepuesto` — conectadas
    hoy, 0 corridas, su primera pasada es la de las ~17:48.
  * **La 71 de Autoplanet sigue sin aplicar**, esperando las 48 h de oscilación
    que se cortaron en 4 muestras del 11-nov.
  * Máximo global **73** (la de Lippi del otro agente). **Libre el 74… ya no: la
    74 la escribí yo y está aplicada. Libre el 75** — barré igual, con `find`.

CÓMO SE TRABAJA ACÁ
  * **Un número de la base se vence en minutos.** Tu §0 quedó viejo porque apliqué
    16 min después de que midieras: no es tu error, es que la base es el único
    estado y hay que releerla antes de afirmar. Corregirlo en vez de dejarlo fue
    lo correcto.
  * **Que el arreglo correcto sea "no arreglar nada" es un resultado**, y medirlo
    cuesta lo mismo que arreglar de más.
  * **Verificá el efecto, nunca el mensaje**, y con el cliente del proyecto.
  * **No commitees a `main` ni pushees.**
  * **Avisá cualquier decisión que tomes por tu cuenta.** Honestidad 100%.
```
