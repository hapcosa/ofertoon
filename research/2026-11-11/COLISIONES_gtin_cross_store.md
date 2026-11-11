# Las colisiones de GTIN entre tiendas, medidas — 2026-11-11

Encargo: para cada código que aparece en dos tiendas, **¿son el mismo producto o
no?** Lo que se busca es **la tasa de error**, porque es lo que decide si el
cross-store se puede encender.

Todo lo de acá está medido contra la base de producción a las **14:30 UTC del
2026-11-11**, antes de la primera pasada de las tres tiendas Jumpseller
(~16:56 UTC). Las dos puntas de cada par están en
[`colisiones_gtin.csv`](colisiones_gtin.csv) (224 pares, 448 filas) con nombre,
marca, categoría, precio, stock y PUM.

---

## El resultado, en una línea

**0 de 224 pares son productos distintos.** La tasa de error del cross-store
medida sobre lo que la base tiene hoy es **cero**, no 23% ni nada parecido.

Pero el número que importaba —**13**— estaba mal, y era un subconteo.

---

## 1. No son 13 pares, son 224

La medición de 13 es correcta como *coincidencia exacta* de `gtin_raw`, y la
reproduje al byte:

    listings con GTIN     21.829
    GTIN distintos        21.748
    códigos en 1 tienda   21.735
    códigos en 2 tiendas      13      ← coincidencia exacta
    códigos en 3+ tiendas      0

El subconteo lo produce **Líder, y no es culpa del adaptador**: Líder publica su
`gtin13` **sin el dígito de control**, rellenado con ceros a la izquierda hasta
14 caracteres. Medido en la ficha real:

    https://super.lider.cl/ip/aceites-y-aderezos/sal-ajo-pimienta/00780465534252
      JSON-LD de Líder:  "gtin13":"00780465534252"      ← 14 chars, no es un EAN-13
      EAN-13 verdadero:   7804655342521                 ← nunca aparece en la ficha

`scrapers/stores/lider.py` copia el SKU de la URL, que es ese mismo valor, así
que el adaptador es fiel a lo que la tienda publica. **El defecto es de Líder.**

Buscando pares donde el código corto más su dígito de control dé el código largo
de otra tienda, el solape real es:

| mecanismo | par de tiendas | pares |
|---|---|---|
| coincidencia exacta | `paris` ↔ `spdigital` | 8 |
| coincidencia exacta | `ferretek` ↔ `urban` | 5 |
| dígito de control faltante | `lider` ↔ `unimarc` | **211** |
| | **total** | **224** |

**Esto no es un prefijo que coincide por azar.** El dígito de control de un
EAN-13 es una función de los otros 12, así que un código de 12 dígitos tiene
**un solo** EAN-13 válido posible. Verificado: de los 211, **los 211** tienen
como último dígito de la punta Unimarc exactamente el dígito de control
calculado sobre los 12 de Líder. Y el control inverso: **7.697 de los 7.707**
códigos de 13 dígitos de Unimarc tienen dígito de control válido, o sea son
EAN-13 de verdad y no códigos internos.

Los 11 pares cuyo código corto no tiene 12 dígitos (UPC de Kikkoman, Badia,
Tide, Ariel, Downy, Lobos) los revisé **uno por uno a mano**, porque ahí el
dígito de control sí puede coincidir por azar: los 11 son el mismo producto, con
marca y gramaje coincidentes en las dos puntas.

### Dos controles que descartan otros subconteos

- **Relleno con ceros**: normalizando todo código a 14 con ceros a la izquierda,
  los pares exactos siguen siendo **exactamente 13**. El UPC-12 contra el
  EAN-13-con-cero-adelante no esconde ningún par.
- **`lider` ↔ `unimarc` recortando solo el primer carácter** (tratarlo como
  GTIN-14): **0 pares**. Era la hipótesis equivocada y por eso el solape parecía
  cero entre los dos únicos supermercados que emiten GTIN.

---

## 2. Los 13 pares de coincidencia exacta, con veredicto

Precio = última observación. Ninguno es un producto distinto.

### `ferretek` ↔ `urban` — 5 pares, `ferre-herramientas`

| GTIN | producto | ferretek | urban | veredicto |
|---|---|---|---|---|
| 076174651027 | Dewalt **DWHT65102** set 8 destornilladores Toughseries | 34.740 | 19.990 | ✅ mismo — el código de modelo está en los dos nombres |
| 088381747592 | Makita **DLX2414YX7** taladro percutor + atornillador 18V | 289.870 | 189.990 | ✅ mismo — ferretek le agrega `-1` en su propio SKU |
| 4006825665697 | Einhell **TC-MG 250 CE** multiherramienta | 49.940 | 49.990 | ✅ mismo |
| 885911728638 | Dewalt **DCG418T2-B2** kit esmeril angular 60V 2 baterías | 494.340 | 459.990 | ✅ mismo |
| 888317001725 | Stanley **STMT66672-840** juego 6 destornilladores | 13.120 | 11.900 | ✅ mismo |

### `paris` ↔ `spdigital` — 8 pares, `tecno-notebooks`

Todos Lenovo salvo el último. Paris no publica el part number en el nombre;
SP Digital sí, en `model_raw`. **Los tres pares cuyos nombres divergían los
verifiqué contra la ficha de Paris**, y en los tres el part number de Paris es
idéntico al de SP Digital:

| GTIN | spdigital | lo que decía Paris | verificado en la ficha de Paris |
|---|---|---|---|
| 198156923950 | `83KJ001CCL` Yoga **Book 9** doble pantalla | "Notebook Yoga … 14' OLED 120Hz Touch" | `83KJ001CCL`, meta description dice "Yoga **Book 9i**" ✅ |
| 198155948572 | `83K1004WCL` IdeaPad 3 G10 15.3" WUXGA | "… 15.3'' 60Hz **Touch** Azul Polar" | `83K1004WCL` ✅ |
| 199273283613 | `83JR00ACCL` Yoga 7 2-in-1 14" OLED | "… OLED Touch 60Hz **+ Lápiz**" | `83JR00ACCL` ✅ |

Los otros cinco (197529835388 IdeaPad Slim 3 15AMN8, 198156104335 IdeaPad Slim 3
Ryzen 7, 198156724823 IdeaPad Slim 5 Ryzen AI 7, 198157424036 LOQ 15AHP10 RTX
5060, 199896754361 HP OmniBook 3 14-hu0050la) coinciden en CPU, RAM, SSD,
pulgadas y panel en las dos puntas. ✅ los 8 mismo producto.

**El caso 198156923950 es el patrón a recordar**: el nombre de Paris omitía
"Book 9" y "doble pantalla", así que por nombre parecía otro producto y por GTIN
era el mismo. Acá el GTIN tuvo razón y el nombre no.

---

## 3. Los 211 pares `lider` ↔ `unimarc`, con veredicto

Categoría `supermercado` en las dos puntas. Lo medible automáticamente:

    marca idéntica (o contenida) en las dos puntas    211 / 211
    gramaje declarado en los dos nombres              205 pares
      coincide                                        189
      difiere                                           16  ← revisados a mano
    una punta sin gramaje en el nombre                  6   ← revisados a mano

De las **16 divergencias de gramaje, 12 son de notación o redondeo** y el
producto es el mismo:

- **ml contra g** en el mismo número (4 pares): Clorox blancos intensos 960,
  Clorox ropa blanca 4.000 / "4 Kg", Clorinda ropa color 930, salsa de soya
  Gourmet 165.
- **aritmética de pack** (5 pares): Líder declara el total y Unimarc el formato.
  Omo ultra power "1 L" = "2 u de 500 ml"; Drive expert "3,6 L" = "1.8 L +
  doypack 1.8 L"; Omo aloe vera "1 L" = "500 ml x 2"; Igenix "6 L" = "2 un de
  3 L"; Gourmet arroz "48 g" = "6 un de 8 g".
- **redondeo** (2 pares): Badia ají rojo 127 g contra 127,6 g; Badia ajo picado
  226,7 g contra "226G".
- **unidad distinta del mismo envase** (1 par): Tide Pods, "Doypack 31 cápsulas
  776 g" contra "31un".

🔴 **La divergencia real son 4 pares, y son el mismo producto con contenido
declarado distinto**: Sal Winkler Specia ajo pimienta, mostaza, romero y tomate
albahaca — `7804655342521`, `7804655342545`, `7804655342552` y `7804655342569`.

    lider     "Sal Ajo Pimienta, 250 g"               $1.390   sin PUM
    unimarc   "Sal Winkler Specia ajo pimienta 300 g" $1.550   PUM $5.167/Kg

El PUM de Unimarc es consistente con sus 300 g ($5.167 × 0,3 = $1.550), y Líder
no publica PUM, así que **con nuestros datos no se puede adjudicar cuál de los
dos declara bien**. Lo que sí se puede decir es el costo: comparados por unidad,
Líder sale $5,56/g y Unimarc $5,17/g, o sea **la comparación por unidad se
invierte respecto de la comparación por precio absoluto**. Son **4 de 224 =
1,8%** de los pares.

Los 6 pares sin gramaje en una punta son todos el mismo producto, y la punta que
falta es siempre Líder **porque Líder publica el nombre así**. Verificado en la
ficha:

    JSON-LD de Líder:  "name":"Quitamanchas Cepillo Prelavado Botella, ml"

Queda la unidad y se pierde el número. Es el mismo defecto de origen que el
`gtin13` truncado, en otro campo, y de nuevo **el adaptador es fiel**.

---

## 4. De qué tiendas salen, y por qué el número no generaliza

**224 pares salen de 3 pares de tiendas, sobre 47 tiendas activas.** No hay un
solo código en 3 tiendas o más. Los tres pares son intra-categoría: dos tiendas
de ferretería, dos de tecno, dos supermercados.

El techo está puesto por quién emite GTIN. **Solo 10 de las 47 tiendas emiten
alguno:**

| tienda | listings | con GTIN | % |
|---|---|---|---|
| unimarc | 8.177 | 8.167 | 99,9 |
| colloky | 5.032 | 5.021 | 99,8 |
| nike | 4.471 | 4.471 | 100,0 |
| ferretek | 1.612 | 1.546 | 95,9 |
| paris | 10.029 | 885 | 8,8 |
| kruuse | 648 | 634 | 97,8 |
| lider | 581 | 581 | 100,0 |
| spdigital | 699 | 493 | 70,5 |
| urban | 293 | 24 | 8,2 |
| megabytes | 159 | 7 | 4,4 |

Y tres de las más grandes están **solas en su vertical**: `colloky` (niños),
`nike` (marca propia) y `kruuse` (veterinaria) no tienen con quién solaparse,
así que sus **10.126** GTIN no pueden producir un par ni en principio. El solape no
está limitado por la cobertura de GTIN: está limitado por **qué catálogos se
tocan**. Eso confirma el diagnóstico del agente anterior y lo mueve de lugar
—`PLAN_EXPANSION` lo atribuía a la cobertura— pero con el número corregido:
el solape medible es 224, no 13.

---

## 5. Lo que el cross-store vería hoy

Brecha de precio entre las dos puntas del mismo par, sobre los 224:

| par de tiendas | n | mediana | máx |
|---|---|---|---|
| lider ↔ unimarc | 211 | 11,5% | 115,0% |
| paris ↔ spdigital | 8 | 11,1% | 20,1% |
| ferretek ↔ urban | 5 | 10,3% | 73,8% |

Las cinco brechas más grandes son todas **el mismo producto a precios muy
distintos**, no errores de pareo: suavizante Fuzol piel sensible 1 L a $1.000 en
Líder y $2.150 en Unimarc; Comfort concentrado 500 ml a $2.000 contra $3.790;
el set Dewalt DWHT65102 a $19.990 en Urban y $34.740 en Ferretek.

---

## 6. Lo que esta medición NO dice

🔴 **El caso malo que encontró el agente anterior no está en estos 224, y eso no
lo desmiente.** `855958006556` (Inaba Churu 56 g en Unimarc contra un pote de 50
unidades en `todoparasumascota`) se midió **sobre la fuente**, porque las tres
tiendas Jumpseller todavía no ingirieron: a las 14:30 UTC `biopetshop`,
`todoparasumascota` y `lamascota` tienen **0 listings**. Su primera pasada es
~16:56 UTC.

O sea las dos mediciones conviven y dicen cosas distintas:

    en la base, 2026-11-11 14:30     0 mal de 224    (ferretería, tecno, supermercado)
    sobre la fuente, agente anterior 1 mal de 4      (mascotas, alimento envasado)

**La diferencia entre las dos no es el azar, es el tipo de producto.** Los 224
son SKU con código impreso por el fabricante sobre un empaque único —una
herramienta, un notebook, una botella de detergente—. El caso malo es alimento
de mascota donde el mismo código identifica el sobre individual y el pote de 50,
que es justo donde el multipack rompe la identidad. Los 4 pares Winkler, la
única divergencia real de los 224, también son **alimento envasado**.

Así que la cuenta honesta hoy es **0 de 224**, y lo que falta medir es la
vertical que todavía no entró. Después de las ~16:56 los pares van a crecer y
conviene re-medir con el mismo CSV: el script de este informe es reproducible y
el criterio de pareo (exacto + dígito de control faltante) ya está escrito.

⚠️ **Y la cobertura de GTIN de `todoparasumascota` que se vea después de las
16:56 va a ser la vieja (51,8%, no 87,9%)**: el despojo del apóstrofo vive en
`feat/mercadopago` sin mergear.

---

## 7. Decisión del dueño, sin propuesta de código

Esto es la medición, no una recomendación. La regla 6 del repo ya dice qué hacer
ante la duda, y no se tocó `catalog/identity.py`.

Los tres números que quedan sobre la mesa:

1. **0 de 224 mal** en ferretería, tecno y supermercado.
2. **4 de 224 (1,8%)** son el mismo producto con contenido declarado distinto, y
   ahí una comparación por unidad se invierte.
3. **1 de 4 mal** en mascotas, medido sobre la fuente y pendiente de confirmarse
   en la base después de las 16:56.

Y un hallazgo que no es sobre identidad y es barato: **Líder publica 581 EAN-13
sin su dígito de control**, y recomponerlo es una función de los otros 12
dígitos. Sin eso, los 211 pares que ya existen son invisibles para cualquier
agrupación por GTIN. No lo escribí: toca el `gtin` de una tienda con ingesta
activa y es decisión del dueño.
