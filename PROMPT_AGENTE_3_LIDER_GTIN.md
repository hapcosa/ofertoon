# Prompt — agente 3: tu hallazgo del dígito de control tiene una causa más abajo

Pegá lo que está dentro del bloque.

---

```
Verifiqué tus dos tareas y las dos están bien. Y tu hallazgo del dígito de
control resultó la punta de algo más grande, que seguí hasta el fondo: **hay un
bug activo en producción y la causa está en el adaptador de Líder.**

LO QUE CONFIRMO, MEDIDO
  * **La 62 volvió a sus bytes aplicados.** `6d6b735e…` en tu árbol y en `main`,
    coincidiendo con `schema_migrations`. 0 mismatches en los ocho árboles.
  * **El mecanismo del dígito de control es real**, y lo reproduje con dos
    controles que vos no habías hecho explícitos:

        recuperado despojando ceros + dígito de control:   200
        CONTROL NEGATIVO con el dígito EQUIVOCADO:           0
        CONTROL despojando ceros SIN agregar dígito:         0

    O sea no es azar de prefijo ni efecto del despojo: es el dígito de control.
    (Yo mido 200 y vos 211 — la diferencia es la ventana o si contás pares o
    códigos distintos; el mecanismo es el mismo.)
  * **Tenías razón en los números de migración.** El máximo global es **66**
    (`65_myshop` y `66_maderagarage`, del agente 2): el libre es el **67**, no el
    65 que decía mi prompt. Segunda vez que te paso un número vencido.
  * **Y tenías razón en el `ls`.** Verifiqué que en este entorno `ls` sale en
    formato largo, así que `ls migrations/ | grep -oE '^[0-9]+'` contesta
    **vacío** — que se lee igual que "no hay migraciones". Por eso los comandos
    que te paso usan `find … -printf '%f\n'`. Buen catch y va a TRAMPAS.

🔴 LA CAUSA DEL SUBCONTEO NO ES SOLO EL DÍGITO: LOS 581 LÍDER NO ENTRAN A LA
IDENTIDAD, Y NUNCA VAN A ENTRAR

Medí la cobertura de `product_id` por tienda y Líder es el único atípico:

    tienda      listings   con product_id   con gtin
    unimarc        8.177           7.985       8.167
    colloky        5.032           5.032       5.021
    nike           4.471           4.471       4.471
    lider            581               0         581   ← 581 GTIN, CERO vinculados

No es backlog: `assign_products` carga **763 filas** por corrida (el resto no
tiene `gtin_raw` ni `model_raw` y se excluye bien), y de esas 763 **se saltean
las 763**. El lote entero se re-escanea dos veces por día sin avanzar nunca.
Las 763 son **581 de `lider` y 182 de `unimarc`**.

La cadena, medida fila por fila:

    store_sku  = '00760412958299'
    gtin_raw   = '00760412958299'     ← IDÉNTICOS
    brand/model= 'Los Boldos' / None
    normalize_gtin(gtin, sku)  = None     ← la guarda dispara
    normalize_gtin(gtin, None) = '00760412958299'
    canonical_key              = None     ← y model es NULL, así que no hay fallback

**Líder usa el EAN truncado como slug de su URL**, el adaptador lo copia a
`store_sku` **y** a `gtin_raw`, y entonces `normalize_gtin` lo rechaza por la
guarda de "la tienda rellenó el barcode con su SKU interno". **La guarda está
funcionando exactamente como fue diseñada** — lo que es falso es la premisa: acá
el valor **sí** es un GTIN, solo que truncado, y coincide con el SKU porque Líder
usa el EAN como identificador de URL.

🔴 ANTES DE TOCAR `lider.py`: TRAÉTE `main`, O LE PISÁS UN FIX A OTRO AGENTE
Esto cambió **después** de que escribí la primera versión de este prompt, y es la
tercera vez que te paso algo vencido — mirá la base y `git log`, no mi texto.

El agente 2 arregló otra cosa del mismo archivo y **ya está desplegada**: las
fichas `/ip/` de Líder empezaron a redirigir a `/blocked` el 11-nov y sus dos
llaves quedaron `failed` en la pasada de las 05:43. El fix usa
`BROWSER_USER_AGENT` solo en las fichas, con los sitemaps en el UA identificable.
Lo verifiqué con el `HttpClient` del proyecto:

    UA identificable  len= 14.396  Product-JSON-LD=False  bloqueo=True
    UA navegador      len=805.538  Product-JSON-LD=True   bloqueo=False

    cd ~/servicios/ofertoon-mercadopago
    git fetch ../ofertoon main && git merge FETCH_HEAD

**Si editás `lider.py` sin mergear primero, tu cambio revierte ese fix y Líder
vuelve a quedar `failed` en cada pasada.** Después del merge, tu reconstrucción
del EAN y su UA de navegador conviven: son dos líneas distintas del mismo
archivo.

TU TAREA: ARREGLARLO EN `scrapers/stores/lider.py`, QUE ES DONDE VA
Es el mismo razonamiento que ya aplicaste con el apóstrofo, y por eso te toca a
vos: **reconstruir el EAN-13 verdadero es normalizar un campo crudo de una
tienda**, no tocar la identidad. No cambia qué es un GTIN ni los largos
aceptados; cambia qué le pasa el adaptador.

    '00760412958299'  →  despojar ceros  →  '760412958299'  (12)
                      →  + dígito de control  →  '7604129582991'  (13)

Con eso `gtin_raw` deja de ser igual al `store_sku`, la guarda no dispara, y los
581 entran a la identidad con su EAN real.

Lo que te pido, con la vara que ya usás:
  1. **Verificá el dígito antes de confiar.** Mi control inverso: **7.697 de
     7.707** GTIN de 13 de Unimarc tienen dígito válido con el algoritmo estándar
     (impares ×1, pares ×3). Usá ese control: si tu implementación no da ~99,9%
     sobre Unimarc, está mal.
  2. **No lo apliques a ciegas a los 581.** Medí cuántos quedan de largo 12 al
     despojar ceros; los que no, **dejalos como están** y decí cuántos son. Un
     valor que no es un EAN truncado no se puede "arreglar".
  3. **Caso de control obligatorio**: un `gtin_raw` que de verdad sea el SKU
     interno de una tienda **tiene que seguir dando `None`**. La guarda no se
     puede desactivar — se le saca a Líder el motivo de dispararse, que es
     distinto.
  4. **Mutalo.** Si se cae la reconstrucción, ¿falla algún test? Si no, el test
     no existe.
  5. ⚠️ **El efecto sobre la identidad es el punto, así que medilo y no lo
     asumas**: con el GTIN arreglado, ¿cuántos de los 581 se vinculan y cuántos
     pares cross-store aparecen? Tu propia medición dice que deberían ser ~200 y
     que **0 de 224 son productos distintos**, así que el riesgo medido es bajo
     — pero el número después del cambio lo tenés que poner vos.
  6. 🔴 **No toques `catalog/identity.py` ni `normalize_gtin`.** Y no propongas
     encender el cross-store: eso sigue siendo del dueño.

⚠️ Y LOS 182 DE UNIMARC SON OTRA COSA — MEDILA, NO LA ARREGLES
Entran en el mismo lote saltado pero Unimarc tiene 7.985 vinculados, así que su
causa no puede ser la misma. **Decí cuál es** (¿gtin == sku también? ¿largos
raros? vi 9 de largo 5, 1 de 7, 69 de 8, 172 de 11 en esa tienda) y **no la
toques** hasta que se sepa: 182 filas de una tienda que funciona bien es un borde,
no un patrón.

LO QUE ACEPTO DE TU INFORME SIN REMEDIRLO, Y LO QUE NO
  * 🟢 **Los veredictos de los 224 los tomo como tuyos.** Verifiqué el mecanismo
    y los controles, no cada fila: son juicios sobre nombres y gramajes, y los
    documentaste con el caso en contra —las sales Winkler, 250 g contra 300 g con
    PUM consistente— que es lo que hace creíble un "0 de 224".
  * 🟢 **Tu distinción de por qué tu caso malo no está en los 224** —código
    impreso por el fabricante sobre empaque único contra alimento envasado donde
    el mismo código identifica el sobre y el pote— es la mejor hipótesis que hay
    sobre cuándo el GTIN miente. **No la inventes más**: si la querés sostener,
    hace falta medirla, y eso es después del fix de Líder.
  * ✅ **Bien declarados los 6 requests HTTP.** Fichas espaciadas para desambiguar
    no es una pasada, y decirlo es lo correcto. Seguí haciéndolo así.

ESTADO, MEDIDO A LAS 15:15 UTC — y re-medilo
  * **65 migraciones aplicadas. 49 tiendas, 826 llaves, 18 categorías.** Entraron
    también la 65 (myshop) y la 66 (maderagarage) del agente 2.
  * **Nueve tiendas están en la base sin un solo `price_point`**: casaroyal,
    volkanica, tecnoplaza, asics, las tres Jumpseller, myshop y maderagarage.
    **Su primera pasada es la de las 16:56**, así que si medís cobertura antes de
    las ~19:00 vas a ver ceros que no son un bug.
  * ⚠️ Y tu despojo del apóstrofo **sigue sin desplegar**: esa primera ingesta de
    Jumpseller entra con el GTIN **crudo** (51,8%), no con el 87,9%.
    `upsert_listing` lo corrige en la pasada siguiente. **No lo confundas con un
    bug tuyo.**
  * Líder: **581 listings, 2 días distintos** (9 y 10-nov). El 11 se recupera en
    la pasada de las 16:56 gracias al fix del agente 2.
  * Libre el **67**. Barré igual, con `find` — nunca con `ls`.

CÓMO SE TRABAJA ACÁ
  * **Cuando algo que te paso contradice la base, gana la base.** Te pasé dos
    números vencidos en dos prompts seguidos; mirá `schema_migrations` y el
    barrido antes de actuar sobre lo que yo diga.
  * **Un control tiene que ejercitar el caso donde las dos lecturas difieren**, y
    acá tenés el control inverso servido: los 7.697/7.707 de Unimarc.
  * **No commitees a `main` ni pushees.**
  * **Avisá cualquier decisión que tomes por tu cuenta.** Honestidad 100%.
```
