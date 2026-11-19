# `spdigital`: ni crónico ni crisis que termina — está caída hoy, y el indicador no mide lo que su veredicto dice. 2026-11-19 ~19:00 UTC

Encargo: resolver la pregunta que dejé abierta en
[`ESTABILIDAD_catalogo.md`](ESTABILIDAD_catalogo.md) §3 — spdigital cayó de 50%
(12-oct) a 4% (5-nov) y daba 15% hoy. ¿Rota catálogo de forma crónica (se apaga)
o tuvo una crisis puntual de la que sale (se espera y se re-mide)?

**Respuesta corta: ninguna de las dos.** Son tres hechos distintos apilados, y
uno de ellos es que la tienda **lleva tres días devolviendo cero** sin que nadie
lo haya notado. Además la pregunta, tal como está planteada, **no se puede
contestar con `UMBRAL_ESTABILIDAD`** para esta tienda — y tampoco para otras 28.

Todo medido contra producción (solo lectura) el 2026-11-19 entre las 18:30 y las
19:00 UTC. No se tocó código ni se apagó nada.

---

## 1. Lo primero, porque es lo urgente: spdigital está caída desde el 17-nov

    dia          corridas  ok  failed  items_ok
    2026-11-16      30      9      21        25
    2026-11-17      30      0      30         0
    2026-11-18      30      0      30         0
    2026-11-19      15      0      15         0   (medio dia)

**60 de 60 corridas fallidas en las últimas 48 h, cero items.** Es la **única**
tienda del sistema en ese estado (lo verifiqué sobre las 54: ninguna otra tiene
`sum(items_ok) = 0` en 48 h — la regresión de Lippi que `TIENDAS.md` documenta
ya pasó, lleva 57.554 observaciones en 60 días).

El error es el mismo en las 30 corridas:

    FetchError: https://bff.spdigital.cl/api/v1/saleor -> HTTP 530

Medido a mano hoy **2026-11-19 18:51 UTC**, con el UA del proyecto, una request
a cada host:

    https://bff.spdigital.cl/api/v1/saleor   HTTP/2 530   server: cloudflare
    https://www.spdigital.cl/                HTTP   503

**No es un bloqueo contra nosotros**: no hay 403, no hay 429, no hay challenge.
530 y 503 detrás de Cloudflare con `cf-ray` es **origen caído** — y el 503 de la
portada dice que no es solo la API, es el sitio entero. O sea la tienda está
fuera de línea, no cerrada para nosotros. Puede volver sola.

Esto es exactamente la lección que el header de la migración 31 ya había escrito
sobre esta misma tienda: *"El sistema sí avisó: el runner marcó `failed` las 20
corridas y la alerta de la pasada las reportó cada vez. **Nadie las leyó en diez
días.**"* Volvió a pasar, ahora al 100% y van tres días. No investigué el
alertado porque `scrapers/runner.py` tiene dueño esta sesión.

## 2. La "recuperación" de 4% a 15% no existe: es el denominador

Reconstruí el indicador **día a día desde `price_points`** (la serie cruda, que
no se pisa), reimplementando lo que mide `scripts/aceptacion_tienda.py`:
cohorte = nacidos en `[t-90, t-30)`, medible = con alguna observación con stock
hasta `t`, maduros = con ≥30 días distintos con stock y ≥30 puntos con stock en
`(t-60, t]`.

**Caso de control**: para hoy el replay da `cohorte 181 / medible 181 / maduros
27 = 14,9%`, y el script dice `181 / 181 / 27 = 15%`. **Coincide exacto**, así
que el método es fiel. Para el 12-oct da `619 / 301 = 48,6%` contra el
`620 / 308 = 50%` que `HANDOFF.md:1601` había anotado ese día: coincide dentro
de la hora de medición.

    fecha        cohorte  maduros      %      listings con stock ese dia
    2026-09-28       528      361   68,4%        319
    2026-10-12       619      301   48,6%         87   <- el "50% sano"
    2026-10-20       637      264   41,4%         86
    2026-10-21       639      257   40,2%         84
    2026-10-22       639      183   28,6%         84   <- escalon 1
    2026-10-26       642      171   26,6%         78
    2026-10-27       643       86   13,4%         74   <- escalon 2
    2026-11-01       643       79   12,3%         62
    2026-11-02       274       12    4,4%         62   <- escalon 3 (cohorte -57%)
    2026-11-05       250        8    3,2%         52   <- el "4%"
    2026-11-07       242       31   12,8%         42
    2026-11-13       227       31   13,7%         25
    2026-11-19       181       27   14,9%          0   <- hoy

Lo que pasó entre el 5-nov (3,2%) y el 7-nov (12,8%) **no es la tienda
mejorando**. Son dos movimientos de ventana:

- la cohorte se derrumbó de **643 a 274** el 2-nov, porque el borde inferior de
  `VENTANA_COHORTE_DIAS = 90` dejó salir el bloque grande de listings nacidos a
  principios de agosto, que ya estaban muertos y contaban como fallo;
- y el borde superior (`t-30`) dejó **entrar** la cohorte de principios de
  octubre, que todavía estaba viva y por lo tanto madura.

Mientras el porcentaje "subía" de 3,2% a 14,9%, el catálogo con stock de la
tienda bajaba de **52 productos a 0**. El numerador real nunca se recuperó:
27 maduros hoy contra 361 el 28-sep.

🔴 **Esto corrige algo que yo mismo escribí ayer.** `ESTABILIDAD_catalogo.md` §3
dice "recuperando pero sigue bajo el 40%" y `TIENDAS.md` quedó con "la
recuperación parcial no está explicada". **No hay recuperación parcial que
explicar: el 15% es aritmética sobre una base que se encogió un 72%.** Es
justo la trampa que el propio docstring del script advierte para la ventana de
cohorte, leída al revés: la ventana evita que el indicador *se hunda* con
catálogo muerto viejo, y el precio es que también puede *levantarlo* cuando ese
catálogo muerto se cae del denominador.

## 3. La caída real es una rampa de siete semanas, no un escalón

Los tres escalones del indicador (22-oct, 27-oct, 2-nov) **no son eventos**: son
ecos con tres semanas de retraso de una sola cosa, que es el catálogo con stock
desapareciendo. Las series de la tienda, por día, con listings distintos
observados **con stock**:

    10-16 sep    ~390        13 llaves x 2 pasadas, 26/26 ok, ~780 items/dia
    28 sep        319
    30 sep         86        26/26 ok  <- mismas llaves, todas ok, 78% menos productos
    01 oct         92
    12 oct         87        dia de la migracion 31
    20 oct         86
    01 nov         62
    13-16 nov      25
    17-19 nov       0

El quiebre está entre el **28-sep y el 30-sep**, y es de la tienda, no nuestro:
el 30-sep corrieron **las mismas 13 llaves, las 26 corridas en `ok`**, y
devolvieron 86 productos donde dos semanas antes devolvían ~390. Una pasada
sana no puede perder el 78% del catálogo; la tienda lo perdió.

Lo que vino después está documentado y es consistente:

- **9-oct**: `Category:1493` deja de devolver productos; `Category:1293` ya
  estaba así. La **migración 31** (verificada el 12-oct, con llave de control)
  las apaga: *"devuelven cero productos desde su API... no es la tienda caída ni
  el adaptador"*. Las llaves activas pasan de 17 a 15 (se ve en las corridas:
  34/día → 30/día el 13-oct).
- **14-19 oct**: seis días sin ninguna pasada — el agujero de octubre, sistémico.
- **oct→nov**: `NotAListingPage` creciendo semana a semana (18 → 5 → 12 → 1 →
  34 → **81** en la semana del 9-nov): cada vez más llaves devolviendo cero.
- **16-17 nov**: el `NotAListingPage` es reemplazado por `FetchError` HTTP 530.
  90 en la semana. La tienda se cae entera.

Y el adaptador **no cambió** en toda la ventana: último commit de
`scrapers/stores/spdigital.py` es `d56eadf`, **2026-09-21**, anterior al 50%
sano del 12-oct. No es una regresión nuestra.

⚠️ **Lo que no puedo atribuir**: `scrape_runs` no guarda qué llave encontró cada
listing (la misma limitación que el header de la migración 58 documenta para el
backfill de mascotas), así que no puedo decir *cuáles* de las 13 llaves perdieron
los ~300 productos entre el 28-sep y el 30-sep. Solo que todas estaban en `ok`.

## 4. El hallazgo que hace que la pregunta original no se pueda contestar con este indicador

**spdigital no puede emitir un producto agotado.** Su query GraphQL filtra en el
origen (`scrapers/stores/spdigital.py:61`):

    filter: {isPublished: true, categories: $categories, stockAvailability: IN_STOCK}

Comprobado en los datos: **0 de 11.957 observaciones** de los últimos 60 días
tienen `in_stock = false`, y las 700 listings históricas tienen al menos una
observación con stock. Consecuencias directas:

1. La corrección de Kruuse (la columna `s/stock`, que saca del denominador a los
   listings que nunca tuvieron stock) es un **no-op estructural** para esta
   tienda: siempre va a dar 0.
2. Un SKU **agotado 30 de los últimos 60 días** y un SKU **borrado del catálogo**
   producen exactamente los mismos datos: dejan de aparecer. El indicador cuenta
   los dos como fallo de maduración, y el veredicto los imprime como *"rota
   demasiado catálogo"*.

O sea: para spdigital, `UMBRAL_ESTABILIDAD` **no distingue rotación de
desabastecimiento**, que es precisamente la distinción que se me pidió resolver.
La resolví con la serie cruda y con el 530 de hoy, no con el indicador.

**Y no es un caso aislado: 29 de las 54 tiendas nunca emiten `in_stock = false`.**

    falabella   1.098.720 obs, 0 sin stock      tottus    604.081, 0
    paris         479.669, 0                    andesgear 252.207, 0
    ferretek      159.304, 0                    sodimac   142.890, 0
    lippi          57.554, 0                    spdigital  11.957, 0
    (y 21 más: thenorthface, sparta, urban, newbalance, construmart, abc,
     trekbikeschile, pc-express, spacestore, mammut, speedo, tricot, marmot,
     nomades, lider, megabytes, ripley, kupfer, tecnoplaza, hites, bip)

Del otro lado sí lo emiten, y mucho: kruuse 81%, todoparasumascota 77%,
asics 65%, inforingen 57%, biopetshop 56%, volkanica 36%, nike 6,6%.

⚠️ **Verifiqué la causa en código solo para spdigital** (el filtro `IN_STOCK`).
Para las otras 28 no la verifiqué — puede ser filtro en origen, puede ser que el
adaptador descarte lo agotado, puede ser que el listado de la tienda no lo
muestre. La consecuencia para el indicador es la misma sea cual sea la causa,
pero **la causa por tienda está sin medir** y son 28 greps, no una conclusión que
pueda dar hoy.

Esto toca directamente la decisión abierta de `CLAUDE.md`
(*"`UMBRAL_ESTABILIDAD = 0.40` manda apagar Falabella (8%) y Paris (15%)"*):
para Falabella —1,1M de observaciones, ni una sin stock— el 9% puede ser
rotación de catálogo, desabastecimiento, o las dos, y **el indicador no lo
separa**. No lo medí para Falabella; lo dejo señalado, no concluido.

## 5. Y mientras el indicador decía 13%, la tienda publicaba

Dato que hay que tener antes de decidir cualquier cosa:

    semana del 09-nov   18 posts   <- su mejor semana desde octubre
    semana del 26-oct    4 posts
    semana del 19-oct   15 posts
    semana del 21-sep    2 posts

    ultimo candidato aceptado: 2026-11-12 07:00 UTC
    ultimo post publicado:     2026-11-12 14:28 UTC
    total historico:           412 aceptados

Con un catálogo vivo de 25-60 productos y una "estabilidad" de 13%, spdigital
puso **18 posts en una semana**. Hardware descuenta fuerte, así que un
subconjunto chico pero maduro alcanza. Apagarla el 5-nov por el 4% le habría
costado al canal esos 18 posts. Lo que la calló no fue la rotación: fue el 530.

Estado actual en `stores`: `is_active = true`, `publish_enabled = true`,
15 de 17 llaves activas.

## 6. Veredicto, fechado 2026-11-19

**Crónico ni crisis puntual: la tienda se está apagando sola, y hoy está
apagada.** Desglosado, porque cada parte tiene una reversibilidad distinta:

| hecho | evidencia | reversible? |
|---|---|---|
| El catálogo con stock cayó ~390 → 25 entre el 28-sep y el 16-nov | pasadas en `ok` con las mismas llaves devolviendo 78% menos; `NotAListingPage` creciendo | depende de si es desabastecimiento o borrado, y **eso no lo podemos ver** (§4) |
| El sitio entero está caído desde el 17-nov | 60/60 corridas `failed`, HTTP 530 en el BFF y 503 en la portada, medido hoy 18:51 UTC | sí, si el origen vuelve |
| La "mejora" de 4% → 15% | replay día a día: cohorte 643 → 181 | no es una mejora, es el denominador |
| Seguía publicando hasta el 12-nov | 18 posts la semana del 9-nov | sí, si vuelve el origen |

**Lo que recomiendo que decida el dueño** (yo no decido ni ejecuto nada):

1. **No apagar spdigital por `UMBRAL_ESTABILIDAD` hoy.** Para esta tienda ese
   indicador no mide rotación (§4), y el 15% de hoy no es una recuperación (§2).
   El argumento honesto para apagarla sería otro: lleva tres días sin devolver
   nada.
2. **Re-medir el origen en unos días** — `curl -sI https://www.spdigital.cl/`.
   Si vuelve el 200, la tienda vuelve a ~25-60 productos vivos que valían 18
   posts/semana hace una semana. Si sigue en 503/530 en una semana, ahí sí es
   una tienda muerta, y el motivo no tiene nada que ver con rotar catálogo.
3. **Mientras esté caída cuesta 30 requests fallidas por pasada** más el ruido
   en el canario. Es el único costo de dejarla encendida; no envenena ninguna
   baseline (sin observaciones no hay puntos nuevos).
4. **Aparte y más grande que spdigital**: que 29 de 54 tiendas sean ciegas al
   agotado cambia lo que significa `UMBRAL_ESTABILIDAD` para todas ellas,
   Falabella incluida. Eso es una tarea de medición propia (28 adaptadores), no
   un subproducto de esta.

## 7. Decisiones que tomé por mi cuenta

- **Le pegué dos requests a spdigital** (una al BFF, una a la portada) para
  fechar el 530 en vez de citar el error de `scrape_runs`. Es "un 403 tiene
  fecha" aplicado; son 2 requests contra una tienda que el scraper toca 30 veces
  por pasada, así que el costo es nulo. No volví a pegarle.
- **Leí `scrapers/stores/spdigital.py`** (permitido por el prompt) para verificar
  el filtro `IN_STOCK`. No lo edité.
- **Corrijo mi propio documento de ayer**: agregué un puntero en
  `ESTABILIDAD_catalogo.md` §3 porque la frase "recuperando" era incorrecta, y
  actualicé la fila de `spdigital` en `TIENDAS.md`, que decía que la caída y la
  recuperación no estaban explicadas. Las dos cosas son consecuencia directa de
  esta medición; el resto de los dos archivos quedó intacto.
- **No ejecuté ningún `UPDATE stores`**, ni para spdigital ni para kupfer.
- **No investigué** `urban` ni `construmart` (fuera de alcance por el prompt), ni
  el alertado del runner (`scrapers/runner.py` tiene dueño esta sesión).
