# El tope por tienda: por qué solo tottus aparecía en supermercado, y el cambio

Medido el 2026-11-19 contra producción, a pedido del dueño ("hay que bajarle a
eso, cada tienda debe tener su lugar"). Pregunta original: ¿por qué solo tottus
publica en `supermercado`?

## No era que las otras estuvieran apagadas

Las cinco tiendas de `supermercado` (jumbo, lider, santaisabel, tottus, unimarc)
tienen `is_active = TRUE` y `publish_enabled = TRUE`. Jumbo y santaisabel sí
publicaban, mucho menos: 19 y 3 posts contra 114 de tottus en 7 días. Unimarc
tenía **12 candidatos aceptados y 0 posts**. Lider tenía 0 candidatos en toda su
historia — consecuencia de los cinco días en cero (13→17-nov), `n_days` máximo 6
contra el piso de 10, no relacionado con esto.

## El mecanismo: `MAX_PER_STORE_PER_DAY = 20` == la cuota misma

Desde la decisión del dueño del 2026-11-07, `MAX_PER_STORE_PER_DAY` y
`MAX_PER_CATEGORY_PER_DAY` quedaron iguales a la cuota de cada tema (20): "no
importa el spam, lo que importa son las ofertas". Con eso, el ranker ordena los
aceptados del tema por `score DESC` y los primeros 20 ganan, sin reserva por
tienda. Verificado el 15-nov: el score #20 de tottus ese día fue **60.000**; el
mejor score que jumbo o santaisabel pudieron ofrecer fue **40.830** y **35.980**.
Tottus no ganaba por configuración — ganaba por tener descuentos reales más
profundos y más veces. Pero el tope de 20 significaba que ganar implicaba
**llevarse las 20**, no una porción.

## El costo medido en los otros 8 temas, no solo en supermercado

El mismo patrón se repite donde hay una tienda dominante, con picos más fuertes
que los de supermercado:

| tema | fecha | lo que pasó |
|---|---|---|
| vestuario | 16-nov | colloky: **204** aceptados ese día, sola; el resto 0 |
| deporte | 14-nov | andesgear: **58** aceptados, única tienda con aceptados ese día |
| tecnologia | 14-nov | falabella 42 + paris 22, pcfactory 1 (aplastado, no ausente) |
| supermercado | 4 de 6 días | tottus 20/20, jumbo/santaisabel/unimarc en 0 **con aceptados ese mismo día** |

`hogar` y `ferreteria` no muestran el patrón: su problema es escasez de
candidatos (1-5 aceptados/día entre todas sus tiendas), no monopolio — ninguna
tienda ahí se acerca a 20, así que el tope nunca fue el limitante ahí.

## La decisión y su costo explícito

`MAX_PER_STORE_PER_DAY` → **5**. `MAX_PER_CATEGORY_PER_DAY` se deja en 20: ningún
tema tiene el problema por categoría (todos menos uno tienen 3+ categorías
propias), así que nunca fue el tope que se llenaba solo.

**Lo que esto no resuelve**: en un día donde una sola tienda domina y nadie más
tiene aceptados (colloky el 16-nov, andesgear el 14-nov), el tema pasa de
publicar 20 (de una tienda) a publicar 5 — la cuota queda sin usar el resto, no
se reparte entre más tiendas porque no las hay ese día. Es la contrapartida
explícita de priorizar variedad sobre volumen, no un efecto lateral no visto.

En los días con 4+ tiendas produciendo (supermercado 19-nov: tottus 115, jumbo
17, unimarc 12, santaisabel 5), el cambio sí cumple el objetivo: 5+5+5+5=20,
cuota llena con cuatro tiendas en vez de una.

## Lo que se tocó

- `curation/ranker.py`: `MAX_PER_STORE_PER_DAY = 20 → 5`, comentario con la
  medición y la fecha.
- `tests/test_ranker.py::test_una_sola_tienda_puede_llenar_un_tema` reescrito a
  `test_una_sola_tienda_no_puede_llenar_un_tema` — documenta el comportamiento
  nuevo, no se borró, por la misma convención que la vez anterior.
- No se tocó ninguna migración: es una constante de Python, no estado de la base.
- Requiere rebuild del publisher (`docker compose build publisher`) para quedar
  vivo; el cambio no toca la base.
