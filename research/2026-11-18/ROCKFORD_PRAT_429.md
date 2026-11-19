# Rockford y Prat: ¿el mismo 429 que Lippi? — 2026-11-18

Medido entre las **15:00 y las 15:10 UTC**, todo desde `scrape_runs`. **Cero
requests a Rockford, Prat, Lippi y TecnoPlaza**: sondear un throttle es lo único
que no se puede hacer para diagnosticarlo.

El disparador: el cambio que registra el status encontró 429 en más tiendas que
Lippi. Lo que sigue contesta si son el mismo fenómeno, y **no propone ningún
cambio** — prender el flag en otra tienda es decisión del dueño.

---

## 0. Dos correcciones al conteo, y la que importa es la segunda

El conteo de la coordinación fue `lippi 121 · rockford 4 · prat 3`. Medido
contando **todas** las corridas cuyo `error` contiene `HTTP 429`, sin filtrar por
status:

| tienda | coordinación | medido | por qué difiere |
|---|---:|---:|---|
| lippi | 121 | **121** | coincide |
| rockford | 4 | **6** | 2 por pasada son `failed`, **1 es `partial`** |
| prat | 3 | **4** | el 17-nov una de las dos fue `partial` |

**Las corridas `partial` también traen 429.** Contar solo `failed` subestima
cuántas llaves toca el rechazo, y en Rockford cambia la lectura de "4 fallas
acumuladas, puede ser ruido" a **"3 de sus 4 llaves reciben 429 en cada
pasada"**.

⚠️ **Pero el conteo de 429 no mide el daño, y en Rockford los dos números
apuntan a lados opuestos.** De sus 3 llaves con 429, una no pierde
prácticamente nada (§2). El número que decide es el de items, no el de 429.

---

## 1. ¿Por pasada o acumuladas? Por pasada, y son estables

Las dos pasadas con status registrado —17-nov 20:16 y 18-nov 09:16— son
**idénticas llave por llave**:

    rockford/calzado-hombre     ok        6 s   535 / 534 items   sin 429
    rockford/calzado-mujer      partial  17 s   594 / 595 items   429 en page=4
    rockford/hombre-vestuario   failed   10 s     0 items         429 en page=1
    rockford/mujer-vestuario    failed   10 s     0 items         429 en page=1

    prat/herramientas-y-maq.    partial/failed   1000 / 0 items   429 en page=1
    prat/jardin                 failed           0 / 0 items      429 en page=1

**Rockford: 3 de 4 llaves con 429 por pasada. Prat: 2 de 2, el 100%.** No son
acumuladas: son el estado de cada pasada.

Las fechas de quiebre, en cambio, **no coinciden**:

    prat       primer fallo   2026-11-05 06:32 UTC   (las 2 llaves)
    rockford   primer fallo   2026-11-13 19:06 UTC   (las 3 llaves)
    lippi      quiebre        2026-11-13 06:00 UTC

Rockford y Lippi se quiebran **el mismo día**, con ~13 h de diferencia. Prat se
había quebrado **ocho días antes**. Esa coincidencia no alcanza para afirmar
causa común y no se investigó más: lo que sí se puede descartar está en la §4.

---

## 2. ¿Rotan las llaves que fallan? Rockford **no**, y eso lo separa de Lippi

Es el control que distingue throttle de llave muerta, y en Lippi fue decisivo.
Reproducido con el mismo discriminador —en cuántas de las últimas 10 pasadas
cada llave trajo items—. La columna de Lippi reproduce exacto la tabla de la
coordinación (32/25/13/3/1/2), que es lo que valida el método:

    pasadas con items   lippi   rockford   prat
            0/10          32        1       -
            1/10          25        -       1
            2/10          13        1       -
            3/10           3        -       1
            4/10           1        -       -
           10/10           2        2       -

**Lippi es disperso: una cola larga de llaves que entran una o dos veces de
diez.** Ese es el conjunto que rota.

**Rockford es bimodal: dos llaves en 10/10 y dos en 0-2/10.** El patrón sobre 11
pasadas desde el quiebre es fijo, no rotatorio:

    calzado-hombre      11 ok,  0 partial,  0 failed   ← ni un solo 429
    calzado-mujer        2 ok,  9 partial,  0 failed
    hombre-vestuario     1 ok,  0 partial, 10 failed
    mujer-vestuario      1 ok,  2 partial,  8 failed

**En Prat no se puede medir rotación: con dos llaves no hay forma.** Las dos
están tocadas y ninguna es estable.

### ¿Les cuesta items, o fallan llaves que no traían nada igual?

Promedio de `items_ok` por corrida, cada tienda contra **su propio** pre-quiebre:

    rockford (pre: 9 corridas al 100% ok)      antes   hoy    efecto
      calzado-hombre                             524    531   intacta
      calzado-mujer                              602    596   −7 items (−1,2%)
      hombre-vestuario                         1.090      0   pérdida total
      mujer-vestuario                            705     28   −96%
      ──────────────────────────────────────────────────────────────────
      por pasada                               ~2.920 ~1.129  −61%

    prat (pre: 32 corridas al 100% ok, antes del 5-nov)
      herramientas-y-maquinarias               1.087    232   −79%
      jardin                                      48      5   −90% (48 items)

🔴 **El dato que cambia la decisión sobre Rockford**: `calzado-mujer` recibe 429
y **no pierde nada** —596 contra 602 items—, porque el rechazo le llega en
`page=4`, después de haber bajado tres páginas. Las que cuestan son las dos que
fallan en `page=1`. O sea en Rockford **el 429 toca 3 llaves y daña 2**.

⚠️ **Y una corrección mía, que es la trampa de la ventana de medición.** Mi
primera medición de Prat usó una ventana que arrancaba el **6-nov** y daba
"1.087 → 232" como "357 → 232", o sea **−35% en vez de −79%**: la ventana ya
empezaba dentro de la degradación, así que el "antes" estaba contaminado con el
"después". Cada tienda hay que medirla contra **su propia** fecha de quiebre, y
las tres son distintas.

---

## 3. TecnoPlaza no es este fenómeno, y es la prueba de que el cambio discrimina

    tecnoplaza/58   failed   128 s   0 items
    error: .../wp-json/wc/store/v1/products?...: agotados 3 reintentos
           (último: transporte: ReadTimeout)

**128 segundos** son cuatro timeouts de 30 s, exactamente el cálculo con el que
`LIPPI_presupuesto.md` §1(b) descartó timeouts en Lippi —ahí 593 de 596 corridas
caían entre 9 y 13 s—. Acá el mismo cálculo los **confirma**. Es WooCommerce,
otra familia, y **el flag no le aplica**: no hay 429 que no reintentar.

---

## 4. Lo que SÍ se puede descartar: no es nuestro código

Si la causa fuera el cliente HTTP o la familia Shopify —código compartido—, las
otras tiendas de la familia tendrían que haberse caído igual. Las siete
subclases de `_ShopifyFamilyAdapter`, mismo cliente y mismo `rate_limit_rps`:

    tienda          % ok antes del 13-nov   % ok desde el 16-nov   429
    petvet                  100                    100              0
    spacestore              100                    100              0
    volkanica               100                    100              0
    pardorepuesto             -                    100              0
    ────────────────────────────────────────────────────────────────────
    rockford                100                     30              6
    lippi                    83                      8            121
    prat                      0                     10              4

**Cuatro de las siete están intactas y sin un solo 429.** El rechazo es del
origen y es por tienda — que es exactamente el supuesto del diseño opt-in del
flag, y queda confirmado en vez de asumido.

---

## 5. Un hueco en mi propia guarda, encontrado al medir esto

`test_solo_lippi_lo_tiene_prendido` recorría **cuatro clases a mano**
—`LippiAdapter`, `PratAdapter`, `PardoRepuestoAdapter`, `PetvetAdapter`— y la
familia tiene **siete**: `RockfordAdapter`, `SpacestoreAdapter` y
`VolkanicaAdapter` viven en módulos propios y **quedaban afuera de la guarda**.
Prenderles el flag no rompía ningún test — y Rockford es justo la tienda sobre la
que el dueño tiene la decisión abierta.

Ahora la guarda recorre la familia por **introspección**, con dos pisos que
evitan el falso verde: importa todo `scrapers.stores` antes de pedir
`__subclasses__()` (sin eso devuelve de menos y el test pasaría por no mirar
nada) y afirma que encontró ≥7 clases.

**El control, en disco** — prendiendo el flag en `RockfordAdapter`:

    guarda vieja (lista a mano)      1 passed    ← pasa en verde
    guarda nueva (introspección)     1 failed    ← "Extra items: 'RockfordAdapter'"

Las dos lecturas difieren exactamente ahí, que es lo que hace al control válido.

---

## 6. El número para la decisión del dueño — no se ejecutó nada

Ninguna de las dos tiendas tiene el flag prendido, y **no se propone prenderlo**:
va el costo y el beneficio de cada una.

**Prat es el caso más parecido a Lippi**, y el más barato de intentar: es
`PratAdapter`, de la familia, así que el flag es **una línea**. 429 en el 100% de
sus llaves, las dos fallan en `page=1` y pierde ~**900 items por pasada** (−79%).
Pero el argumento **no es la huella**: con 2 llaves el flag ahorra ~6 requests por
pasada, contra los ~210 de Lippi. Lo que se gana es saber si el límite cede; y
como ya falla en `page=1`, si no recupera nada no se pierde nada.

**Rockford es el caso donde el flag ahorra poco y no se espera que recupere.**
Ahorra ~9 requests por pasada. De sus 3 llaves con 429, las 2 que duelen fallan
en `page=1` —sin reintentos fallarían igual, solo más rápido— y la tercera
(`calzado-mujer`) **no pierde items**, así que no hay nada que recuperar ahí.

🟢 **Y en Rockford hay un camino con más valor que el flag, que es otra
decisión.** `calzado-mujer` recibe su 429 en `page=4` **después** de haber
traído los 595 items, y Rockford **no tiene `stop_on_short_page`** —Lippi sí—.
Esa cuarta página es un request que no hace falta, y no hay que sondear nada
para verlo: **sale de la aritmética de `items_ok` que ya está guardada.** Con
`emitir_por_producto` cada producto del payload es una fila, así que una página
llena son 250:

    llave                items pre-quiebre   páginas con datos   pedidas   sobra
    calzado-hombre              524          250+250+24  = 3        4        1
    calzado-mujer               602          250+250+102 = 3        4        1
    hombre-vestuario          1.090          250×4 +90   = 5        6        1
    mujer-vestuario             705          250+250+205 = 3        4        1
    ─────────────────────────────────────────────────────────────────────────
                                                           14       18       4

Las cuatro llaves terminaban `ok` **pidiendo una página vacía de más**, y es esa
página sobrante la que hoy devuelve 429 en `calzado-mujer`. Prenderle
`stop_on_short_page` le devolvería el `ok` con los mismos items y **sin tocar el
flag ni el 429**, y ahorraría **4 de 18 requests por pasada (22%)** en las
cuatro llaves.

⚠️ **Es una deducción, no una sonda, y su supuesto está declarado**: que cada
página llena emita exactamente 250 filas. Rockford tiene
`dedupe_across_categories`, así que un solapamiento restaría filas y correría la
cuenta; el docstring del adaptador midió **una sola coincidencia** entre las
cuatro llaves —y cae entre las dos de vestuario, no en `calzado-mujer`—, así que
para esta llave el supuesto se sostiene. Lo que lo confirmaría sin pedir nada es
una pasada que vuelva a dejarla en `ok`.

**TecnoPlaza**: el flag no aplica, es timeout. Si el origen sigue así, lo que
corresponde medir es otra cosa.
