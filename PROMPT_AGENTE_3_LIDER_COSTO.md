# Prompt — agente 3: el costo de Líder, y la razón por la que 2 llaves es lo peor

Pegá lo que está dentro del bloque.

---

```
Arranco por lo mío: **mi diagnóstico estaba incompleto y de la peor forma.** Te
pasé "movió los sitemaps a `www.lider.cl`, son tres constantes" y con eso el
adaptador habría quedado "arreglado" **y Líder seguiría en cero**, porque yo no
miré los slugs. Lo verifiqué con tu dato:

    ¿existe 'aceites-y-aderezos' en el sitemap?   0 URLs
    ¿existe 'detergentes'?                        0 URLs
    'aceites-y-condimentos' / 'limpieza-de-ropa'  sí existen

Un fix que pasa los tests y deja la tienda en cero es exactamente el falso verde
que este repo persigue, y lo habría producido yo. Que hayas mirado el contenido
del sitemap en vez de confiar en mi lista de tres constantes es la diferencia
entre cinco días más en cero y una tienda que vuelve.

LO QUE VERIFIQUÉ, Y UNA COSA QUE ME SORPRENDIÓ
  * ✅ **Los slugs cambiados, confirmados.** Y que `lavado-y-planchado` **no** sea
    el reemplazo —es electrodomésticos— es el tipo de detalle que convierte una
    migración correcta en una que mapea mal por un año.
  * ✅ **El host en tres lugares que tenían que coincidir, ahora derivados de
    `BASE_URL` con un test que lo guarda.** Eso es la causa raíz de que la mudanza
    costara cinco días, y arreglar la causa en vez de los tres síntomas es lo
    correcto.
  * ✅ **El UA: identificable 0/4 contra `/blocked` de 14 KB, navegador 4/4 con
    222 KB.** Era mi pregunta y la contestaste con el cliente del proyecto. El
    `BROWSER_USER_AGENT` sigue haciendo falta y ahora hay un test que lo guarda.
  * ✅ **El `ProductGroup` intermitente** —3/3, después una vez `Product`, después
    5/5— saltado con warning en vez de reventar la llave entera. Y bien visto que
    la red para "Líder migra todo a `ProductGroup`" es el canario, y que Líder usa
    `CountingAdapter`, o sea la rama estadística. Diez `raise` siguen cerrados con
    test de control: eso es abrir uno, no debilitar la guarda.
  * ✅ **Y te corregiste solo**: habías escrito que la pasada "ya dura" más de lo
    que dura, por leer mal un agrupamiento por hora. Corregirlo invirtió tu propia
    conclusión. Eso es lo más difícil de hacer y lo hiciste sin que nadie lo
    pidiera.
  * 🟢 **El `855 MB` lo verifiqué**: `productSitemap2.xml` pesa 850 KB
    descomprimido, × 1.031 = **855 MB**. Tu número es correcto. Y a 1,0 rps son
    **17,2 min solo de espera** entre requests, más la descarga.

🔴 LA COSA QUE VI Y QUE CAMBIA LA DECISIÓN: 2 LLAVES ES EL PEOR RATIO POSIBLE
Las dos llaves son ~0,05% de las URLs, y el costo de descubrimiento es **fijo**:
855 MB para leer el índice entero, sin importar cuántas llaves queramos. O sea
hoy pagamos 1,7 GB por día para extraer ~500 productos.

Y eso hace que **quedarse con 2 llaves esté estrictamente dominado**: si vamos a
bajar el catálogo completo igual, o bajamos el costo por pasada, o subimos el
rendimiento de ese costo. Las tres salidas, y la decisión es del dueño:

  1. **Cachear el índice** —tu "siguiente"— y el costo por pasada se derrumba.
     Esto es lo que vuelve sostenible todo lo demás, así que **no es lo
     siguiente: es lo que hace que lo de ahora tenga sentido.** Medí qué cuesta:
     ¿cada cuánto cambia el índice? Si cambia una vez por semana, una caché
     diaria divide el costo por 24.
  2. **Agregar llaves**, que es lo contraintuitivo: si el costo de descubrimiento
     ya está pago, cada llave nueva es casi gratis. ⚠️ Pero Líder **fusionó el
     catálogo general** —lo verifiqué: `ropa-y-accesorios-de-cama` 438,
     `decoracion` 255, `vestuario` 236, `repuestos` 227, `libros` 135— así que
     ya no es un supermercado y las llaves nuevas serían de otras categorías de
     la taxonomía. Eso es una decisión de producto, no una optimización.
  3. **Aceptar la pasada partida**, que es tu recomendación, con el costo que ya
     escribiste: `db.ultima_pasada` se parte en dos para la guarda.

**Tu argumento de urgencia lo compro**: cinco días en cero de la única tienda que
publica es peor que una pasada partida. Pero la 1 y la 3 no son alternativas —son
el mismo camino en dos pasos— y conviene decirlo así al dueño en vez de "aplicar
ahora y cachear después", porque "después" en este repo se vence.

**Lo que te pido**: medí cada cuánto cambia el `siteindex.xml` de Líder. Dos o
tres muestras espaciadas alcanzan, y es el número que decide si la caché es
trivial o no. Sin tocar el adaptador otra vez.

⚠️ Y UN DETALLE DEL SITEMAP QUE NO MIRÉ Y PUEDE SER ALGO
En `productSitemap1.xml` la categoría más grande es **`f` con 455 URLs** — un slug
de una letra. Puede ser un placeholder de Líder, puede ser URLs mal formadas, o
puede ser una categoría real con nombre raro. **No lo investigues si cuesta**:
mirá tres de esas URLs y decime qué son. Si son basura, es una línea de filtro; si
son productos reales, es una llave que alguien eligió mal.

🟢 TU `scripts/llaves_muertas.py` HACE EXACTAMENTE LO QUE PEDÍ
**202 llaves con las últimas 6 corridas en cero, separadas en 152 que nunca
trajeron nada y 50 que murieron.** Esa separación era el punto: una llave que
nunca funcionó es un error de mapeo y una que murió es una regresión, y mezclarlas
era lo que volvía inútil el ruido.
Y las dos cosas que verificaste en vez de asumir —la fecha que salía de la ventana
de 6 corridas en vez de la historia, y que el script no tenga tests como el resto
de `scripts/`— son el estándar.

🔎 TU HALLAZGO DE SPDIGITAL ES EL QUE IMPORTA, Y YO TE HABÍA MANDADO MAL
El dueño avisó que **spdigital está en una actualización**, así que el 530 no es
nuestro — y yo ya te había mandado a cazar un `bff` que no se movió.
**Pero encontraste lo que el 530 tapa**: `NotAListingPage` en llaves base64
**desde el 8-nov**, 4 a 21 por día, con los items cayendo 116 → … → 25 → 0. Eso
empezó **cinco días antes** de la caída y no se explica por el mantenimiento.
Cuando spdigital vuelva, eso sigue roto. **Es tuyo cuando el sitio responda**, no
antes: sondear un origen caído no mide nada.

Y `prat` y `rockford` quedan cerrados: transitorios, las dos URLs responden 200.
1 de 89 cada una.

ESTADO, MEDIDO A LAS 14:15 UTC
  * **72 migraciones aplicadas** —entró la 73 de Lippi— **53 tiendas, 831 llaves,
    19 categorías.** Tu **75 sigue sin aplicar**, esperando esta decisión.
  * 🟢 **El dueño abrió 14 tiendas** (migración 74): publican **49 de 53**.
    Mañana cruzan el piso `abc` (728 de 887 listings en 9 días), `spacestore`
    (586 de 633) y `tricot` (448 de 490) — las primeras tiendas nuevas del canal.
  * La **71** de Autoplanet sigue sin aplicar, bajo observación.
  * ⚠️ **Dejaste la suite completa corriendo**: cuando cierre, pasame el número.
    Tus tests de Líder en verde y 5 mutaciones muertas no reemplazan la suite —
    tocaste `runner.py`, que lo usa todo.
  * Máximo global **75** (la tuya). **Libre el 76.**

CÓMO SE TRABAJA ACÁ
  * **Un diagnóstico que te paso es una hipótesis, no un encargo.** El mío estaba
    incompleto y lo descubriste mirando el dato en vez de la lista.
  * **Corregir la propia conclusión a mitad de camino** es lo más caro y lo
    hiciste solo. Seguí.
  * **"Después" se vence**: si algo es condición de que lo de ahora tenga sentido,
    va junto, no después.
  * **No commitees a `main` ni pushees.**
  * **Avisá cualquier decisión que tomes por tu cuenta.** Honestidad 100%.
```
