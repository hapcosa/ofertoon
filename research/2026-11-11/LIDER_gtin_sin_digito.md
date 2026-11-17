# Líder publica el GTIN sin su dígito de control — 2026-11-11

Todo medido contra la base de producción entre las **14:30 y las 15:45 UTC del
2026-11-11**, antes de la pasada de las 16:56. El fix vive en
`scrapers/stores/lider.py`; no se tocó `catalog/identity.py` ni `normalize_gtin`.

---

## El bug, y por qué nada fallaba

Líder publica en su `sku` —y en el slug de la URL, **y en su propio campo
`gtin13`**— el GTIN **sin su dígito de control**, rellenado con ceros a la
izquierda hasta 14 caracteres:

    https://super.lider.cl/ip/aceites-y-aderezos/sal-ajo-pimienta/00780465534252
      JSON-LD de Líder    "gtin13":"00780465534252"    ← 14 chars, no es un EAN-13
      EAN-13 verdadero     7804655342521               ← no aparece en la página

El adaptador copiaba ese valor a `store_sku` **y** a `gtin_raw`, y ahí se cerraba
la trampa. La cadena, medida fila por fila:

    store_sku  = '00760412958299'
    gtin_raw   = '00760412958299'      ← idénticos
    brand/model= 'Los Boldos' / None
    normalize_gtin(gtin, sku)  = None      ← la guarda del SKU interno dispara
    normalize_gtin(gtin, None) = '00760412958299'
    canonical_key              = None      ← y model es NULL: no hay fallback

**La guarda estaba funcionando exactamente como fue diseñada.** Lo falso era la
premisa: acá el valor sí es un GTIN, solo que truncado, y coincide con el SKU
porque Líder usa el EAN como identificador de URL. El efecto:

    tienda      listings   con gtin_raw   con product_id
    unimarc        8.177         8.167           7.985
    colloky        5.032         5.021           5.032
    nike           4.471         4.471           4.471
    lider            581           581               0   ← 581 GTIN, cero vinculados

Y no era backlog: `assign_products` carga **763** filas por corrida —581 de
`lider` y 182 de `unimarc`— y **se saltea las 763**. El lote se rescaneaba dos
veces por día sin avanzar nunca, y sin un solo error en pantalla.

---

## La reconstrucción, y cómo está verificada

`gtin_desde_sku`: despojar los ceros, calcular el dígito de control GS1 (pesos 3
y 1 alternados desde la derecha), y aceptar solo si el resultado tiene un largo
de GTIN estándar.

    '00780465534252'  →  '780465534252'  →  '7804655342521'   (EAN-13)

**El control que importa es contra Unimarc**, que publica el EAN completo para el
mismo producto. De los **211** códigos que las dos tiendas comparten, **los 211**
tienen como último dígito exactamente el que calcula la función. Y los controles
que hacen que ese 211 signifique algo:

    control inverso — EAN-13 de Unimarc con dígito válido   7.697 / 7.707  (99,87%)
    control negativo — con el dígito corrido en uno              1 / 7.707  ( 0,01%)

El negativo es el que separa las dos lecturas: si el mecanismo fuera azar de
prefijo, el dígito equivocado coincidiría tanto como el correcto. Coincide el
0,01% de las veces.

### No se aplicó a ciegas: los cuatro largos de núcleo

Los 581 SKU de Líder tienen todos 14 caracteres, pero cuatro largos distintos de
núcleo una vez despojados los ceros:

| núcleo | n | reconstruido | estándar | evidencia |
|---|---|---|---|---|
| 12 | 506 | 13 dígitos | EAN-13 | **probado**: 200 coinciden con un EAN-13 de Unimarc |
| 11 | 43 | 12 dígitos | UPC-A | derivado del algoritmo, sin contraparte |
| 10 | 30 | 12 dígitos | UPC-A | **probado**: 10 coinciden con un código de Unimarc |
| 7 | 2 | 8 dígitos | EAN-8 | **probado**: `78098152` es la sal fina Lobos en Unimarc |

El bucket de núcleo 10 necesita una decisión extra y la tomé explícitamente:
`3077209094` + dígito da **11 dígitos**, que `normalize_gtin` rechaza por largo.
Son marcas estadounidenses —Downy `030772…`, Badia `033844…`, Ariel `020800…`,
Arm & Hammer `033200…`, Febreze— cuyo código real es un **UPC-A de 12 dígitos
que empieza con cero**, o sea Líder se comió también ese cero. Rellenarlo es
seguro porque **los ceros a la izquierda no alteran el dígito de control**. Sin
el relleno esos 30 listings se quedarían sin identidad.

**Ningún valor se inventa**: un núcleo cuyo resultado no cae en un largo estándar
devuelve `None` y el listing queda como está. Sobre los 581 de hoy no queda
ninguno afuera.

---

## El efecto sobre la identidad, medido y no asumido

Simulado con la función real del adaptador y el `canonical_key` del proyecto,
sobre los 581 listings que la base tiene hoy:

    ANTES   canonical_key no nulo:     0 / 581
    AHORA   canonical_key no nulo:   581 / 581      (llaves distintas: 581)
    largo del GTIN reconstruido:  13 → 506,  12 → 73,  8 → 2

    de esas 581 llaves, ya existen en `products`:   201   ← pares cross-store nuevos
    con qué tienda:                              unimarc: 201

**201, no 211.** Los 10 que faltan son los de núcleo 10 cuya contraparte en
Unimarc tiene **largo 11** (`30772090947`): `normalize_gtin` la rechaza, el
listing de Unimarc tampoco tiene `product_id`, y sin las dos puntas no hay par.
Esos 10 son un subconjunto del borde de Unimarc que se mide abajo — los dos
hallazgos son el mismo problema desde los dos lados.

**No hace falta migración de backfill.** `upsert_listing` resuelve
`gtin_raw = COALESCE(EXCLUDED.gtin_raw, listings.gtin_raw)`, así que el valor
nuevo **pisa** al viejo en la primera pasada después del despliegue, y
`assign_products` los toma porque siguen con `product_id IS NULL`.

---

## Los 182 de Unimarc son otra cosa — medido, no tocado

Entran en el mismo lote saltado, pero su causa no puede ser la de Líder: Unimarc
tiene 7.985 de 8.177 vinculados. Ninguno de los 182 tiene `gtin_raw = store_sku`
y ninguno tiene `model_raw`. La causa es **el largo**, que no cae en los
`{8, 12, 13, 14}` que `normalize_gtin` acepta:

| largo | n | qué son | ¿recuperable? |
|---|---|---|---|
| 11 | 172 | UPC-A sin su cero inicial — Downy, Temptations, Skittles | sí: los 172 tienen dígito de control válido y `0`+código da un UPC-A de 12 |
| 5 | 9 | códigos internos de granel de Almifrut (`96161`, `95274`…) | no: no son barcodes. 2 de 9 tienen control válido, que es el azar esperado (1/10) |
| 7 | 1 | Skittles `4016007` | sí, daría un EAN-8 |

🔴 **No lo arreglé, y hay un motivo medido para no hacerlo todavía**: de los 173
recuperables, **0 coinciden hoy con un código de otra tienda**. Arreglarlo no
agrega un solo par cross-store; solo les daría `product_id` propio a 173
listings. Es un borde de una tienda que funciona bien, el arreglo no es el mismo
que el de Líder —acá falta un cero, no un dígito de control— y 182 filas no son
un patrón. Queda escrito para que lo decida el dueño.

---

## Lo que esto no cambia

- **No se tocó `catalog/identity.py` ni `normalize_gtin`.** La guarda del SKU
  interno sigue viva y hay un test que falla si alguien la borra: SP Digital
  pone `NA0000086755` en los dos campos y tiene que seguir dando `None`.
- **El cross-store sigue apagado y es decisión del dueño.** Lo que este fix hace
  es que los 201 pares existan; publicarlos es otra cosa.
- **`store_sku` no cambia.** Sigue siendo el identificador de Líder, que es la
  llave de `ON CONFLICT (store_id, store_sku)`: tocarlo duplicaría los 581
  listings y les borraría la serie.
