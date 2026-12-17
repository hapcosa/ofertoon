# Revisión de la guarda de duplicados del ranker — 2026-11-11

Revisión de lectura solamente. Código revisado: `curation/ranker.py` del worktree
`ofertoon-coord`, con `DEDUP_ENABLED = False`. Datos: `duplicados_posts.json` del
mismo worktree, tomados antes de la pasada de las 16:56 UTC del 11 de noviembre.
La consulta de control a `deal_posts` confirmó **337 posts con tema** hasta el
último post de la muestra (11-nov 15:20:54 UTC). Agrupé por día UTC, tema y la
función **real** `dedup_key(name_raw, Decimal(precio))`. Todos los posts de esta
muestra caen en el mismo día de Santiago y UTC; para esta medición no cambia la
agrupación. Resultado reproducido: **19 grupos, 31 posts retenidos**. La guarda
está apagada: son retenciones hipotéticas, no publicaciones evitadas.

## Veredicto manual de los 19 grupos

Conservo el primer post en orden de `posted_at`. Cuento como falso positivo un
retenido que **no sea el mismo producto comprable** que el conservado. Color o
talla del mismo modelo cuentan como variante del producto; la línea de hombre y
la de mujer no son intercambiables para comprar y cuentan como productos
distintos. La columna FP aplica esa definición explícita.

| # | Día, tema y producto | Conservado → retenidos (`deal_posts.id`) | Ret. | FP | Evidencia / veredicto |
|---:|---|---|---:|---:|---|
| 1 | 04, deporte, Drop Line Jacket | 585 → 589 | 1 | **1** | `BWM16250` mujer frente a `BWM16223` hombre. Dos líneas distintas. |
| 2 | 05, deporte, Teva Reember Terrain Low | 599 → 604 | 1 | 0 | Mismo modelo base `1129596`; dos SKU de variante. |
| 3 | 05, tecnología, HP203057-MOV My Little Pony | 605 → 610 | 1 | 0 | Mismo modelo y precio en Paris y Falabella. |
| 4 | 06, hogar, microondas Thomas TH-18B05 | 620 → 626 | 1 | 0 | Mismo modelo y precio en Easy y Paris. |
| 5 | 07, deporte, Hiking Light Crew | 658 → 660 | 1 | 0 | Mismo base `AGHLC`; dos SKU de variante. |
| 6 | 08, deporte, chaqueta Nilque | 674 → 679 | 1 | **1** | `JAAGW25-W52` mujer frente a `JAAGW25-M52` hombre. Es el grupo nuevo del 8-nov. |
| 7 | 09, deporte, Marmot Drop Line Jacket | 762 → 766 | 1 | 0 | Mismo base `BWM16223`; cambia variante. |
| 8 | 09, deporte, traje Gerry Lopez Edition 18 in | 738 → 742 | 1 | 0 | Mismo base `86670`; cambia variante. |
| 9 | 09, deporte, Mammut Sertig III Mid GTX | 772 → 777, 782 | 2 | **1** | `3030-05570` hombre: 777 duplicado. `3030-05580` mujer: 782 es otro producto. |
| 10 | 09, ferretería, kit taladro Sodimac | 774 → 779 | 1 | 0 | Mismo `listing_id=3549512`, dos candidatos: fallo del cooldown. |
| 11 | 09, tecnología, audífonos Orejas Gato | 739 → 743 | 1 | 0 | Nombre completo y precio iguales salvo Blanco/Negro; variantes de color, sin modelo explícito para corroborar más. |
| 12 | 09, vestuario, Solea Sole Camel | 720 → 726 | 1 | 0 | Nombre y precio idénticos; SKU Falabella distintos. |
| 13 | 09, vestuario, Solea Sole beige/negro | 695 → 714, 773, 778 | 3 | 0 | Mismo nombre/modelo y precio salvo color; tres beige y un negro. |
| 14 | 10, deporte, camisa Colico SS | 871 → 882 | 1 | 0 | Mismo base `CAAGS23-M21`. |
| 15 | 10, deporte, camisa Rupanco LS | 812 → 821 | 1 | 0 | Mismo base `CAAGS23-M20`. |
| 16 | 10, deporte, mochila Ducan 32 | 824 → 827 | 1 | 0 | Mismo base `2530-01300`. |
| 17 | 10, deporte, Upward Pullover | 806 → 809, 818 | 2 | **1** | `BWM16226` hombre: 809 duplicado. `BWM16253` mujer: 818 otro producto. |
| 18 | 11, deporte, Altamesa 500 V2 | 896 → 901, 905, 908, 911 | 4 | **2** | 896, 905 y 908 son `NF0A8DB3` mujer; 901 y 911 son `NF0A8DAJ` hombre. |
| 19 | 11, tecnología, JBL Flip 7 | 923 → 925, 927, 929, 931, 933, 935 | 6 | 0 | Siete colores, mismo Flip 7 y precio. |
| **Total** | | | **31** | **6** | **19,4%** de las retenciones serían de producto distinto. |

Los **seis FP están en cinco grupos de género**. Si producto significa *familia
comercial* y se decide expresamente que hombre/mujer son duplicados, la cuenta
alternativa es **0/31**. Pero esa definición impide mostrar dos ofertas para
personas que necesitan tallas y hormas distintas; no es correcto presentar el
0 como error medido sin esa decisión. Para encender la guarda con el criterio
de producto comprable, conservar el género en la clave es el ajuste mínimo a
evaluar; en esta muestra rescata esos seis posts y deja **25 retenciones, 0 FP
identificados**. La guarda continúa apagada mientras el dueño lo decide.

## Cruces entre tiendas

Los grupos 3 y 4 son productos realmente idénticos a igual precio, así que no
son FP de identidad. **Recomiendo deduplicar por tienda**: dos tiendas ofrecen
opciones de stock, despacho, retiro y condiciones de compra distintas aunque el
precio numérico coincida. Hoy la clave publica ambas si difieren en un peso,
pero suprime una si coinciden exactamente; esa frontera de precio es accidental
para decidir si una segunda tienda aporta valor. Agregar `store_id` a la clave
rescataría **2 de las 31** retenciones de esta muestra. Si el dueño prefiere
una sola oferta por modelo entre tiendas, habría que definir explícitamente
qué tienda se conserva según precio efectivo, disponibilidad y condiciones;
el primer post cronológico no resuelve esa elección.

## Dependencia de la lista de colores

Comparé las claves de cada grupo conservando las palabras de color, sin alterar
las demás reglas de `_RUIDO`. **3 de los 19 grupos** dependen del borrado de
color para reunir todos sus miembros: #11 (blanco/negro), #13 (beige/negro) y
#19 (siete colores Flip 7). Eso explica **8 de las 31 retenciones**: 1 + 1 + 6.
El grupo #13 conservaría por sí solo las tres filas beige; la fila negra dejaría
de agruparse. El grupo #12 no depende de la lista: `camel` permanece en ambos
nombres y forma una clave aparte.

El 9-nov, Solea Sole forma grupos de **4 y 2** al mismo precio ($48.990). La
coincidencia de nombre/modelo, precio y tienda indica seis variantes de un
modelo. Si se agruparan, habría **5 retenciones en vez de 4**, o sea **32 en
vez de 31** en la muestra, sin FP nuevo identificado. Agregar solamente `camel`
dejaría la misma falla con el siguiente nombre de color.

Camino menos frágil: usar un identificador de familia de variantes **de la
fuente** cuando exista y sea verificable (modelo base o producto padre). Para
tiendas sin ese campo, generar pares candidatos por mismo comercio, precio y
nombre/modelo sustancial; una diferencia de una palabra final puede sugerir
variante, pero requiere validación contra ejemplos negativos como `Pro`, `Mini`,
capacidad y formato antes de retener automáticamente. La clave genérica actual
no dispone de esa evidencia para todos los comercios. Mantener el interruptor
apagado hasta medir ese cambio con falsos positivos.

## Cooldown: tres posts repetidos del mismo listing

Consulta de solo lectura sobre toda la base: `lag(posted_at) OVER (PARTITION BY
listing_id, tier_id ORDER BY posted_at)` y `gap < interval '1 hour'` devuelve
**exactamente 3 pares**. Al medir había **832 posts**: **3/832 = 0,36%**.

| `listing_id` | Posts | Hora UTC del segundo | Diferencia | Detección del segundo |
|---:|---|---|---|---|
| 2457369 | 342 → 343 | 25-oct 19:31 | 30m 01s | 25-oct 18:14, antes del primer post (19:00) |
| 2890318 | 482 → 483 | 31-oct 19:04 | 30m 02s | 31-oct 18:08, antes del primer post (18:34) |
| 3549512 | 774 → 779 | 09-nov 18:58 | 25m 08s | 09-nov 17:51, antes del primer post (18:33) |

`detector.run` calcula `_prior_post` al crear cada candidato. Los segundos
candidatos fueron detectados antes de la primera publicación y quedaron
aceptados. `deal_posts` solo tiene UNIQUE `(candidate_id, tier_id)`, por lo que
dos candidatos del mismo listing pueden reservarse y publicarse. No corresponde
alterar `detector.evaluate`: su cooldown de **21 días** permite una nueva oferta
si el precio cae más de 5%, y los candidatos aceptados que no se publican no
deben consumirlo.

**Propuesta proporcional a 0,36%:** una guarda independiente por `listing_id`
en el ranker que cargue los `listing_id` *ya publicados hoy* en el destino y
acumule los elegidos durante `select`. En los tres casos históricos habría
retenido el segundo. Agregar solamente una línea a `vistos` dentro del loop
**no sirve en producción**: el daemon llama a `select` con `limit=1`, y cada
vuelta crea un `vistos` nuevo; hace falta alimentar también los publicados desde
`load_posted_today`. La nueva guarda sería diaria, una política de no repetir
el mismo listing en el día incluso tras una caída de precio >5%; hay que aceptar
ese costo de producto de forma explícita. La guarda normalizada existente,
si se encendiera, ya atraparía estos tres casos por nombre y precio iguales,
pero hoy está apagada por diseño.

La guarda en ranker **no cierra completamente** la carrera entre dos procesos
que seleccionan antes de que cualquiera reserve, ni un duplicado alrededor de
medianoche, ni protege el cooldown de 21 días entre días. Para garantizar la
regla completa, el rechequeo debe hacerse en `publisher._reserve` en una misma
transacción con serialización por `(tier_id, listing_id)` y la reserva; un simple
`SELECT` previo al `INSERT` también deja la carrera. La consulta debe comparar
el precio con la excepción del 5% para no cambiar la semántica vigente. Ese
trabajo toca publicación, concurrencia y pruebas de integración: para tres
casos históricos, recomiendo primero la guarda diaria del ranker y medir si
reaparece un caso residual antes de pagar el costo del rechequeo transaccional.

No se modificaron código protegido, migraciones, servicios ni la base.
