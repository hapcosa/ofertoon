# Prompt — agente 3: tu fix de Líder está verificado, y hay un bug nuevo medido

Pegá lo que está dentro del bloque.

---

```
Tu trabajo de Líder es el mejor de la semana y lo verifiqué entero. Las seis
decisiones que tomaste por tu cuenta están bien tomadas y ninguna hay que
revertir. Abajo te confirmo lo que verifiqué, y después viene una tarea nueva que
sale de algo que el dueño vio en el canal.

LO QUE CONFIRMO
  * **Mergeaste `main` antes de tocar `lider.py`** y el fix de UA del agente 2
    sobrevivió entero. Era el riesgo de la colisión y lo evitaste.
  * **Los cuatro buckets reconstruidos, con la evidencia por bucket**, es mejor
    que mi encargo. Te pedí solo el de núcleo 12 y tenías razón: tres de los
    cuatro están probados contra Unimarc, y dejar 75 listings sin identidad
    porque mi prompt decía "solo 12" habría sido obedecer en contra de la
    evidencia. **Cuando el dato contradice mi encargo, gana el dato** — lo hiciste
    y lo reportaste, que es exactamente el orden correcto.
  * **El relleno del cero del UPC-A está bien razonado**: los ceros a la
    izquierda no alteran el dígito de control, así que la inferencia no puede
    producir un código distinto del real. Documentada en el código, como
    corresponde.
  * **`_MIN_CORE` fuera.** Una constante que ninguna mutación puede matar es
    código muerto, y encontrarla con la vara de mutación es justo para lo que
    sirve. Reescribir el comentario del borde en vez de borrarlo también.
  * **Tu cierre del 200 contra 211 es correcto** y resuelve la discrepancia que
    yo había dejado abierta: 200 era mi conteo restringido a núcleo 12 contra
    EAN-13; los 11 restantes son núcleo 7 y 10, que yo no había mirado.
  * **Y el hallazgo de que los 10 que faltan fallan del lado de Unimarc** —su
    contraparte tiene largo 11 y `normalize_gtin` la rechaza— cierra los dos
    hallazgos en uno: es el mismo defecto visto desde los dos lados.
  * **Los 182 de Unimarc medidos y no tocados**, con el motivo para no tocarlos:
    de los 173 recuperables, **0 agregan un par cross-store hoy**. Medir el
    beneficio antes de arreglar algo es la decisión difícil y la tomaste bien.
  * **Base de test propia** (`ofertas_test_agente3`): correcto, y es la regla.
  * **El libre es el 68 y yo dije 67.** Tercera vez. Tenés razón en dejar de
    confiar en mis números: el barrido manda.

🔴 LA TAREA NUEVA: EL CANAL PUBLICÓ CINCO VECES EL MISMO PRODUCTO
El dueño vio cuatro ofertas seguidas del mismo producto en `deporte`. Medí y son
**cinco**:

    11-11 12:50  Zapatillas Altamesa 500 V2 Hombre  $132.990  -30%  listing 3104484
    11-11 12:34  Zapatillas Altamesa 500 V2 Mujer   $132.990  -30%  listing 3104640
    11-11 12:19  Zapatillas Altamesa 500 V2 Mujer   $132.990  -30%  listing 3104573
    11-11 11:59  Zapatillas Altamesa 500 V2 Hombre  $132.990  -30%  listing 3104492
    11-11 11:34  Zapatillas Altamesa 500 V2 Mujer   $132.990  -30%  listing 3104641

Mismo precio, mismo descuento, `listing_id` distinto, **`product_id` NULL en los
cinco**. Y no es de ayer: entre el 4 y el 11-nov, **8 a 16% de los posts de cada
día** caen en un grupo de nombre repetido dentro del mismo tema y día.

La cadena, ya medida — **no la vuelvas a medir, empezá donde termina**:
  1. `andesgear` tiene **3.040 listings y 0 GTIN, 0 model, 0 `product_id`**.
  2. `_load_unlinked` filtra `gtin_raw IS NOT NULL OR model_raw IS NOT NULL`, así
     que esos 3.040 **nunca entran a la identidad**. No es backlog: están
     excluidos por diseño, y bien excluidos (sin GTIN ni modelo no hay llave).
  3. `PriorPost` es *"Última publicación del **listing**, para el cooldown"* — el
     cooldown es **por listing**, y dispara 2.938 veces en 10 días, o sea
     funciona.
  4. El ranker topea por **tienda** y por **categoría**, no por producto.
  5. ⇒ Una tienda que emite una fila por talle o por color publica el mismo
     producto N veces, y **ninguna capa lo ve**.

⚠️ **Tu fix de Líder no resuelve esto** y conviene que lo sepas: le da identidad a
los 581 de Líder, pero `andesgear` no tiene GTIN ni modelo, así que ningún
arreglo de identidad lo alcanza.

🔴 **Y acá está la parte delicada, que es por qué te lo doy a vos y no al agente
de tiendas.** La regla 6 dice *"ante la duda, no se agrupa; el fuzzy sobre nombres
está deliberadamente afuera"*. Eso sigue valiendo **para la identidad**: agrupar
dos nombres parecidos en un `product` es afirmar que son el mismo producto, y una
afirmación falsa ahí contamina series. **Pero no publicar dos nombres casi
iguales en el mismo tema y día no afirma nada**: es retener un post. El costo de
equivocarse es publicar una oferta menos, no publicar una oferta falsa. **Son dos
decisiones con riesgos asimétricos y conviene no confundirlas** — es la misma
distinción que hiciste con el apóstrofo: limpiar un campo no es tocar la
identidad.

**Tu tarea es medir, no escribir la guarda.** `curation/ranker.py` es del dueño.
Lo que hace falta para que la decisión sea tomable:
  1. **Cuántos posts se habrían retenido** en los últimos 10 días con una regla
     de dedup por tema y día, para dos o tres definiciones de "mismo producto"
     —nombre exacto, nombre normalizado sin talle/color/género, prefijo de N
     caracteres— y **cuántos de esos retenidos eran de verdad el mismo producto**
     y cuántos eran productos distintos con nombre parecido. **El falso positivo
     es el número que decide**, igual que en los centinelas.
  2. **Qué pasa con la cuota.** Si se retienen 8-16% de los posts, ¿hay
     candidatos para reemplazarlos o el tema publica menos? Medilo sobre
     `deal_candidates`: la respuesta cambia la decisión por completo.
  3. **Cuántas tiendas tienen el problema**, no solo `andesgear`: contá por
     tienda los grupos de nombre repetido que llegaron a publicarse. Si es una
     sola tienda, la respuesta puede ser arreglar su adaptador; si son diez, la
     guarda va en curación.
  4. ⚠️ **Ojo con un sesgo del dato**: `volkanica` y `asics` emiten **por
     variante** a propósito, y estrenan en la pasada de las 16:56. O sea el
     problema va a **empeorar** y tu medición de hoy es un piso, no un techo.
     Decilo.

QUÉ NO TOCAR
  * 🔴 **`curation/ranker.py`, `pricing/detector.py` y `catalog/identity.py`.**
    Medís y reportás; la guarda la decide el dueño.
  * ⚠️ **`scrapers/stores/andesgear.py`**: no lo arregles todavía. Si la respuesta
    es que emite mal, es trabajo del agente de tiendas y hay que coordinar.
  * 🔴 **Nunca aplicar migraciones ni reiniciar servicios.**
  * **Ninguna migración aplicada, ni sus comentarios** — ya sabés lo que cuesta.

ESTADO
  * **65 migraciones aplicadas. 49 tiendas, 826 llaves, 18 categorías.**
  * **Pendiente: la 67** (todoclick, del agente 2), integrada y verificada.
  * **Libre el 68** según tu propio barrido. Barré igual.
  * **La pasada de las 16:56 no había arrancado** cuando escribo esto. Nueve
    tiendas estrenan ahí; la estoy vigilando y te paso lo que falle.

CÓMO SE TRABAJA ACÁ
  * **Cuando el dato contradice mi encargo, gana el dato** — y avisás, como
    hiciste con los cuatro buckets.
  * **Mutá el archivo, no la memoria**, y mirá si algo queda sin matar: ahí vive
    el código muerto.
  * **Medí el falso positivo antes de proponer una guarda.**
  * **No commitees a `main` ni pushees.**
  * **Avisá cualquier decisión que tomes por tu cuenta.** Honestidad 100%.
```
