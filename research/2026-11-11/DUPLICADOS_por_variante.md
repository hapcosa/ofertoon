# El canal publica el mismo producto N veces — 2026-11-11

Medición, no propuesta. No se tocó `curation/ranker.py`, `pricing/detector.py`,
`catalog/identity.py` ni `scrapers/stores/andesgear.py`.

Ventana: **2026-11-04 → 2026-11-11**, los 346 posts que tienen tema asignado
(antes del 4-nov `deal_posts.topic_id` es NULL). Medido a las 16:20 UTC del
11-nov, **antes de la pasada de las 16:56**. Los scripts están al lado:
[`duplicados_dedup.py`](duplicados_dedup.py),
[`duplicados_veredictos.py`](duplicados_veredictos.py),
[`duplicados_cuota.py`](duplicados_cuota.py).

---

## 1. El caso del dueño no es el peor del día

Las cinco Altamesa están confirmadas, y los `store_sku` dicen qué son: dos
modelos base (`NF0A8DAJ` hombre, `NF0A8DB3` mujer) en cinco colores.

    11-11 12:50  Altamesa 500 V2 Hombre  $132.990  NF0A8DAJ_NFF2Z
    11-11 12:34  Altamesa 500 V2 Mujer   $132.990  NF0A8DB3_NFL6N
    11-11 12:19  Altamesa 500 V2 Mujer   $132.990  NF0A8DB3_NFKA3
    11-11 11:59  Altamesa 500 V2 Hombre  $132.990  NF0A8DAJ_NFL5I
    11-11 11:34  Altamesa 500 V2 Mujer   $132.990  NF0A8DB3_NFL5P

**El mismo día, en `tecnologia`, Paris publicó siete veces el mismo parlante**:
Flip 7 en Squad, Celeste, Púrpura, Negro, Rojo, Rosado y Azul, los siete a
$79.990 y -20%. Y el 9-nov Falabella publicó **seis** veces el botín Solea Sole
(beige ×3, negro, camel ×2), los seis a $48.990.

---

## 2. Cuántos posts se retendrían, y cuántos estarían mal retenidos

Seis definiciones de "mismo producto", agrupando por **tema y día**. El veredicto
de cada grupo está escrito a mano en `duplicados_veredictos.py`, que falla si un
grupo quedó sin veredicto o si un veredicto habla de un grupo que no existe.

Regla de conteo: el dedup conserva el **primer** post del grupo y retiene el
resto. Un retenido es **falso positivo** si no es el mismo producto que el
conservado. `género` cuenta aparte los cruces hombre/mujer del mismo modelo: es
el mismo producto comercial con otro SKU, y si eso cuenta como duplicado es una
decisión de producto, no una medición.

| definición | grupos | retenidos | falsos + | tasa FP | género | verdaderos |
|---|---|---|---|---|---|---|
| nombre exacto | 18 | 20 | **2** | **10%** | 0 | 18 |
| nombre normalizado (sin talle/color/género) | 21 | 33 | **3** | **9%** | 4 | 26 |
| prefijo de 18 chars | 40 | 64 | **36** | **56%** | 1 | 27 |
| prefijo de 24 chars | 34 | 44 | — | — | — | — |
| prefijo de 30 chars | 27 | 29 | **6** | **21%** | 0 | 23 |
| base del `store_sku` | 13 | 14 | — | — | — | aplica solo a 107 de 346 posts |

🔴 **El prefijo corto es el peor de todos y por un margen enorme**: con 18
caracteres, 36 de los 64 retenidos son productos distintos. El grupo
`'parlante bluetooth'` del 11-nov junta **once** posts: conserva el PartyBox
Ultimate de $829.990 y retiene un Xboom Stage 501, un Sleve Boom Go y los siete
Flip 7. O sea el prefijo **conserva el post equivocado** y descarta los que sí
eran duplicados entre sí. Otros: `'xiaomi redmi note '` junta un Note 11s con un
Note 11 Pro 5G; `'refrigerador frenc'` junta uno de 852 litros con dos de 516;
`'taladro percutor 1'` junta tres taladros de dos tiendas.

**El nombre exacto es el más seguro y el normalizado el que más duplicados
encuentra** con la misma tasa de error. Los 3 falsos positivos del normalizado
tienen todos la misma forma: **la clave se degenera en una frase genérica**.
`'botin'` junta un botín beige de $67.990 con uno café de $31.990, porque la
normalización le sacó el color y lo que quedó del nombre de Falabella fue una
palabra.

### Un detalle que decide: el precio separa los verdaderos de los falsos

| | grupos | retenidos | falsos + | tasa | género | verdaderos |
|---|---|---|---|---|---|---|
| nombre exacto | 18 | 20 | 2 | 10% | 0 | 18 |
| **nombre exacto + mismo precio** | 16 | 18 | **0** | **0%** | 0 | 18 |
| nombre normalizado | 21 | 33 | 3 | 9% | 4 | 26 |
| **normalizado + mismo precio** | 17 | 29 | **0** | **0%** | 4 | 25 |
| prefijo 18 | 40 | 64 | 36 | 56% | 1 | 27 |
| **prefijo 18 + mismo precio** | 21 | 34 | **2** | **6%** | 1 | 31 |
| prefijo 30 | 27 | 29 | 6 | 21% | 0 | 23 |
| **prefijo 30 + mismo precio** | 20 | 22 | **0** | **0%** | 0 | 22 |

Contando las tres definiciones sin el prefijo de 18 —nombre exacto,
normalizado y prefijo 30—: **los 11 grupos con falso positivo tienen precios
distintos entre sus puntas; los 11.** Y de los **55** grupos sin falso positivo,
**53** tienen precio idéntico. La única excepción es un producto real cuyos
colores cuestan distinto en la misma tienda: el parlante ILLUM Motomo PAPOBT23,
rojo $4.990 y azul $8.990, y las URLs de SP Digital confirman que es el mismo
modelo. (En el prefijo de 18 se suma una segunda: los Audífonos Sense Lite azul
$49.990 y púrpura $54.990.)

Con el precio en la clave, al prefijo de 18 le sobreviven **2** falsos positivos,
y son el caso difícil de verdad: dos productos distintos que comparten prefijo
**y** precio — unos Audífonos Bluetooth GAMEX y unos Evo Blue Sky, los dos a
$19.990, y el acondicionador Sedal Colágeno contra el Luminous UV, los dos a
$1.990.

⚠️ **No es una propuesta de guarda** — es que el dato dice que el precio es el
discriminante, y que sin él hay que elegir entre retener poco (nombre exacto) o
retener mal (prefijo).

---

## 3. Qué pasa con la cuota: el canal publicaría 6 menos en 8 días, no 33

La pregunta era si hay candidatos para reemplazar lo retenido. Sobran, y por
mucho: entre el 4 y el 11-nov hubo **4.260 candidatos aceptados y 346
publicados**. Pero el número que importa no es el sobrante bruto, porque un
reemplazo que es otra variante del mismo producto no sirve: hay que contar
**reemplazos con clave distinta de todo lo ya publicado ese día en ese tema**.

| definición | retenidos | posts que el canal perdería | % de los 346 |
|---|---|---|---|
| nombre exacto | 20 | **6** | 1,7% |
| nombre normalizado | 33 | **9** | 2,6% |
| prefijo 30 | 29 | **6** | 1,7% |

O sea **el dedup no cuesta el 6-10% del volumen: cuesta el 2%**. Con el nombre
exacto, 11 celdas día-tema tienen retenidos y **9 de las 11** tienen reemplazos
de sobra —el rango va de 4 a 170 claves distintas disponibles—; con el
normalizado son 14 de 16 y con el prefijo 30, 13 de 15.

Las dos celdas donde sí cuesta posts son las dos donde **el límite era la oferta,
no la cuota** — ahí se publicó todo lo que había:

    11-09 vestuario    falabella 10 aceptados / 10 publicados + nike 1/1   → 0 reemplazos
    11-11 deporte      andesgear  6 aceptados /  6 publicados             → 0 reemplazos

⚠️ Y el 11-11 es un día **incompleto**: la pasada de las 16:56 no había corrido
cuando se midió, así que su 0 es en parte artefacto de la ventana.

---

## 4. No es una tienda, son cinco — y ninguna es la más afectada sola

Retenidos por tienda, con la definición más estricta (nombre exacto) y con la
normalizada:

| tienda | posts | ret. exacto | % de sus posts | ret. normalizado | % |
|---|---|---|---|---|---|
| andesgear | 74 | 12 | 16% | 16 | 22% |
| falabella | 77 | 5 | 6% | 9 | 12% |
| paris | 49 | 1 | 2% | 5 | 10% |
| tottus | 75 | 1 | 1% | 1 | 1% |
| sodimac | 11 | 1 | 9% | 1 | 9% |
| spdigital | 17 | 0 | 0% | 1 | 6% |

**Seis de las nueve tiendas que publicaron tienen al menos un grupo.** Andesgear
es la mayor contribuyente en términos absolutos y relativos, pero arreglar solo
su adaptador dejaría afuera 8 de los 20 retenidos (nombre exacto) o 17 de los 33
(normalizado). Falabella y Paris emiten una fila por color desde su propio
catálogo, igual que andesgear.

Por día, la retención va de **0% (11-08) a 8% (nombre exacto)** y de **0% a 16%
(normalizado)**. El 8-16% diario del encargo es el extremo alto: el promedio es
6% con nombre exacto y 10% con el normalizado.

---

## 5. 🔴 La definición más segura de hoy será ciega mañana

`volkanica` y `asics` estrenan en la pasada de las 16:56 y emiten **una fila por
talla** a propósito —`emitir_por_producto = False` y `emitir_por_item = True`—,
decisión documentada en sus adaptadores: en volkanica 174 de 286 productos
cambian de precio entre variantes, y en asics cada talla tiene su propio precio y
su propio stock.

El problema es **dónde ponen la talla**: en el nombre. Simulado con los fixtures
reales y las funciones de parseo de las dos familias:

    ASICS — 6 filas de UN producto
      Polera ASICS Silver SS Top - Manga larga - Masculino - Naranjo - talla: 2XL
      Polera ASICS Silver SS Top - Manga larga - Masculino - Naranjo - talla: L
      …
    VOLKANICA — 10 filas de TRES productos
      Camisa Hombre Go to Shirt Green / S
      Camisa Hombre Go to Shirt Green / M
      …

| definición | asics (6 filas) | volkanica (10 filas) |
|---|---|---|
| nombre exacto | retendría **0** | retendría **0** |
| nombre normalizado | retendría 5 | retendría 7 |
| prefijo 30 | retendría 5 | retendría 7 |
| base del `store_sku` | retendría 0 | retendría 0 |

**El nombre exacto —la definición con menos falsos positivos hoy— no vería ni uno
de estos duplicados**, porque cada talla tiene un nombre distinto. Y la base del
`store_sku` tampoco: los SKU de las dos son ids numéricos opacos sin separador,
al revés de los `NF0A8DAJ_NFF2Z` de andesgear.

Así que la medición de hoy es un **piso**: con estas dos tiendas adentro el
problema crece, y crece justo en la dirección que la definición más conservadora
no cubre.

---

## 6. Un bug distinto que apareció midiendo: el mismo listing publicado dos veces

No es variante ni nombre parecido: es **el mismo `listing_id`**.

    post 774  2026-11-09 18:33:48  candidato 1503516  detectado 06:08
    post 779  2026-11-09 18:58:57  candidato 1552670  detectado 17:51
    los dos: listing 3549512, sodimac, Kit 20v Taladro, $89.990, -29%

El cooldown por listing funciona —rechaza 2.938 veces en 10 días— pero se evalúa
en `evaluate`, o sea **en la detección**, contra los `deal_posts` que existen en
ese momento. El candidato de las 17:51 se detectó **antes** de que el post de las
18:33 existiera, así que `_prior_post` no tenía nada que mirar. Después los dos
quedaron en el pool y el publisher publicó los dos.

**Son 3 casos en toda la historia del canal**, así que es raro y no explica lo que
vio el dueño. Queda escrito porque es una causa distinta y se arregla en otro
lugar.

---

## 7. Lo que la medición no decide

- **La guarda la decide el dueño.** `curation/ranker.py` no se tocó.
- **Esto no es la regla 6.** Agrupar dos nombres parecidos en un `product`
  afirma que son el mismo producto y contamina series; **no publicar dos nombres
  casi iguales en el mismo tema y día no afirma nada** y el costo de equivocarse
  es un post menos. Son dos decisiones con riesgos asimétricos.
- **Si la respuesta fuera arreglar `andesgear`**, hay que saber que 6 de 9
  tiendas tienen el patrón y que las dos que estrenan hoy lo tienen por diseño
  declarado. Eso no es trabajo de un adaptador.
- **El cruce hombre/mujer es la única decisión de producto que el dato no puede
  tomar**: 4 de los 33 retenidos del nombre normalizado son el mismo modelo en su
  línea de hombre y de mujer, al mismo precio. Si eso es un duplicado para el
  canal, el dueño lo dice; la medición solo lo separa.
