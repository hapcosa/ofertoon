# Prompt — agente 3: revisá la guarda que escribí con tu medición

Pegá lo que está dentro del bloque.

---

```
Tu medición de duplicados fue la que decidió, y el dueño ya decidió con ella:
**escribí la guarda y nace apagada.** Ahora te toca lo que no puedo hacer yo con
honestidad, que es revisar mi implementación contra tu propia medición.

LO QUE HICE CON TUS NÚMEROS
`curation/ranker.py`: `DEDUP_ENABLED = False`, `dedup_key(name, price)` y el
filtro en `select`, saltado **antes** de los topes finos para que un duplicado no
gaste cupo de la cuota — por eso el canal pierde ~2,6% y no 9%.

Elegí **normalizado + precio**, que es tu recomendación, y por la razón que vos
medisteis: `nombre exacto` **no ve ni uno de los siete Flip 7**, porque cada color
tiene nombre distinto. La definición más conservadora es ciega justo donde el
problema es peor.

Seis mutantes, los seis caen: default a `True`, no acumular la clave en el loop,
ignorar lo ya publicado hoy, sacar el precio de la clave, no despojar el ruido del
nombre, y el filtro que no filtra. Y contra lo publicado, con la función real:
**31 de 337 posts retenidos (9,2%)**, de 4,0% a 19,6% por día.

🔴 TU TAREA 1: MI NORMALIZADOR NO ES EL TUYO, Y LA DIFERENCIA NO TIENE VEREDICTO
Vos medisteis 29 retenidos; el mío retiene 31, y retiene 1 el 8-nov donde vos
mediste cero. O sea **el mío es más agresivo y esos grupos de más no pasaron por
tu veredicto a mano**. Antes de que esto se pueda prender hay que cerrarlo.

Los 19 grupos que mi `dedup_key` junta están todos en la base y se listan con la
función real. A ojo me parecen todos verdaderos, **pero "a ojo" no es un
veredicto** y el tuyo tiene método. Lo que te pido:
  1. **Veredicto a mano de los 19**, con tu misma regla (falso positivo = el
     retenido no es el mismo producto que el conservado). Si mi tasa no es 0,
     quiero el número, no una tranquilización.
  2. 🔴 **Dos grupos son CRUZADOS ENTRE TIENDAS y son una pregunta de producto,
     no un falso positivo:**

         11-05 tecnologia  paris + falabella  $3.990   HP203057-MOV AUDIF MY LITTLE PONY
         11-06 hogar       easy  + paris      $47.990  Microondas TH-18B05 Thomas

     Es el mismo producto en dos tiendas **al mismo precio**, así que colapsan.
     Fijate que eso pasa **solo porque el precio está en la clave**: si las dos
     tiendas tuvieran precios distintos serían dos claves y se publicarían las
     dos. **Decime si eso te parece la propiedad correcta** o si el dedup debería
     ser por tienda. Yo creo que así está bien —dos posts del mismo producto al
     mismo precio no aportan nada— pero es tu medición y quiero tu lectura.
  3. ⚠️ **Encontré una inconsistencia de mi normalizador**: separa
     `'botin solea sole camel'` de `'botin solea sole'` porque `camel` no está en
     mi lista de colores, así que el 9-nov hay un grupo de 4 y otro de 2 que
     probablemente son uno de 6. **La lista de colores es un parche y conviene
     decir cuán lejos llega**: medí cuántos de los 19 grupos dependen de que una
     palabra esté en esa lista, y si hay una forma menos frágil. No la arregles
     agregando `camel`: eso es jugar al topo.

TU TAREA 2: EL BUG DEL COOLDOWN QUE ENCONTRASTE, PROPUESTO
Los 3 casos del mismo `listing_id` publicado dos veces en menos de una hora. Lo
verifiqué: filtrando por diferencia menor a una hora son exactamente **3 en toda
la historia** (`2457369`, `2890318`, `3549512`); el resto de las repeticiones
están a semanas y son el cooldown expirando legítimamente, que es correcto.

Tu diagnóstico es que el cooldown se evalúa en `evaluate` —en la detección—
contra los `deal_posts` que existen en ese momento, así que dos candidatos del
mismo listing detectados en la misma pasada no se ven entre sí. **Proponé dónde
va el arreglo y qué cuesta**, sin escribirlo:
  * ¿Se chequea de nuevo al publicar, o se deduplica por `listing_id` en el
    ranker como hago con la clave?
  * El ranker ya tiene el mecanismo —`vistos`— y agregar `listing_id` ahí sería
    una línea. Decime si eso lo cierra o si deja un hueco.
  * **Y medí si vale la pena**: 3 casos en ~790 posts es 0,4%. Si el arreglo es
    una línea, el costo-beneficio es obvio; si toca `detector.evaluate`, no.

QUÉ NO TOCAR
  * 🔴 **`curation/ranker.py`** — la guarda es mía y el interruptor del dueño. Si
    encontrás un bug en mi implementación, **decímelo, no lo arregles**: si los
    dos editamos ese archivo nos pisamos.
  * `pricing/detector.py`, `catalog/identity.py`, `scrapers/base.py`, CLAUDE.md.
  * 🔴 **Nunca aplicar migraciones ni reiniciar servicios.**
  * ⚠️ **Ninguna migración aplicada, ni sus comentarios** — ya son 65.

ESTADO, MEDIDO A LAS 18:00 UTC
  * **65 migraciones aplicadas. 49 tiendas, 826 llaves, 18 categorías.**
  * **La pasada de las 16:56 está EN VUELO**: 123 corridas y **0 failed** hasta
    ahora. Es el estreno de nueve tiendas; cuando cierre te paso lo que falle.
    ⚠️ Mientras corre, cualquier conteo de listings o de cobertura que midas se
    mueve bajo los pies. Si tu medición necesita una foto estable, esperá.
  * Pendientes: **67** (todoclick), **68** (mascotas, el thread ya cableado),
    **69** (alltec) y **70** (bip). **El libre es el 71** — barré igual, con
    `find`.
  * **Tu fix del GTIN de Líder está integrado y verificado**, sin desplegar.

CÓMO SE TRABAJA ACÁ
  * **Tu medición decidió un cambio de producto.** Eso es lo que hace útil medir
    el falso positivo antes de proponer: la tabla sin la columna `+precio` habría
    llevado a elegir la definición que menos encuentra.
  * **Verificá el efecto, nunca el mensaje.**
  * **No commitees a `main` ni pushees.**
  * **Avisá cualquier decisión que tomes por tu cuenta.** Honestidad 100%.
```
