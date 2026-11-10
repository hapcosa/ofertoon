# PLAN_SUPERMERCADO.md

Plan para las ofertas de supermercado. Escrito el **2026-10-19**, con todo lo
medido ese día contra producción.

Vive aparte de [`PLAN_TIENDAS.md`](PLAN_TIENDAS.md) porque no es una fase más de
conexión de tiendas: el supermercado rompe dos supuestos del sistema —el rango de
ticket y la unidad de compra— y eso cambia el copy y el destino, no solo el
adaptador.

**Actualizado el 2026-10-19 con tres decisiones del dueño del producto** (§2 y §6),
que simplificaron el plan: el supermercado va como tema del canal, Belleza va
aparte, y el ahorro unitario bajo vale porque se compran varias unidades de algo
almacenable. Con eso, la fase bloqueante dejó de ser "cambiar el score" y pasó a
ser "cablear el tema y guardar el precio por unidad de medida".

---

## 1. La tesis: el supermercado no entra con la vara actual, y el problema está medido

`detector.compute_score` es `discount_real*100 + below_floor*50`, y su docstring
dice por qué excluye el precio absoluto:

> No entra el precio absoluto: un 40% en un notebook y un 40% en un taladro valen
> lo mismo para el suscriptor de su canal, y ponderar por ticket inundaría los
> canales de electrónica cara.

**Ese razonamiento es correcto dentro de un rango de ticket comparable**, y
notebook contra taladro lo es. El supermercado no: medido el 2026-10-19 sobre los
candidatos aceptados reales, el ahorro p50 por categoría va de $12.000 a $220.000,
y el catálogo de supermercado que ya está conectado tiene ticket p50 **$2.690**.

    categoría               ahorro p50 de sus aceptados
    tecno-tv                    $220.000
    tecno-notebooks             $170.000
    tecno-celulares             $110.000
    hogar-electro                $80.000
    ferre-herramientas           $40.000
    tecno-componentes            $12.000
    supermercado (proyectado)       ~$670     ← θ 0.25 sobre $2.690

Con el score actual, un 25% de supermercado puntúa **igual** que un 25% de un
televisor. Y no es teórico: el 2026-10-19, con `deporte-equipamiento` y
`tecno-audio` recién habilitados, el canal ya mostró la inversión:

    score 45,0   −30%   ahorro $9.000    Banano Jester Lumbar
    score 38,6   −26%   ahorro $1.800    Estuche para AirPods
    score 37,5   −25%   ahorro $20.000   Taladro atornillador

El estuche de $1.800 de ahorro le gana el lugar a un taladro que ahorra once veces
más. Con supermercado adentro y ahorros de $670, el efecto se multiplica.

**Esa era la conclusión hasta la decisión de la §2**, y ahí cambia: el problema
real no es el ahorro unitario bajo sino que compita de igual a igual con un
televisor en la misma cuota. Resuelto eso con un destino separado, el piso en CLP
deja de ser bloqueante. Lo que sigue en pie de esta sección es el diagnóstico: **el
score no distingue $1.800 de $20.000**, y eso sigue siendo cierto dentro del canal
general — el estuche de AirPods le está ganando el lugar a un taladro hoy.

---

## 2. La unidad de compra: resuelto, y cambia el diseño

**Decidido el 2026-10-19 por el dueño del producto**, y la respuesta corrige el
encuadre de la §1:

> «Sí vale el ahorro de $670. Generalmente son cosas que vale la pena porque se
> compran varias unidades, y son cosas consumibles que puedes guardar harto
> tiempo.»

O sea el ahorro relevante de una oferta de supermercado **no es el unitario**, es
`ahorro_unitario × unidades que uno carga`, y lo que lo vuelve real es que el
producto sea **almacenable**. Un detergente a −30% con $670 de ahorro por unidad
son $4.000 si llevás seis, y se pueden llevar seis porque no se vencen la semana
que viene.

Tres consecuencias de diseño, en orden de importancia:

1. **El piso de ahorro en CLP deja de ser el prerrequisito** (ver §5, Fase 1). Un
   piso duro sobre el ahorro unitario haría justo lo contrario de lo que se quiere:
   rechazaría los $670 que en la práctica valen $4.000. Y como el supermercado va a
   su propio tema (decisión 1 de abajo), tampoco compite con el televisor, que era
   el otro motivo para el piso.
2. **El copy tiene que mostrar el precio por unidad de medida.** Es lo que convierte
   "−30%" en una decisión de stockear: *"el kilo a $3.242 contra $4.600 habitual"*.
   Y el dato **ya está disponible y lo estamos tirando** — ver §2bis.
3. **Refuerza la exclusión de perecederos**, ahora por una segunda razón
   independiente de la estacionalidad: lo que no se puede guardar no se compra en
   cantidad, así que no participa del mecanismo que hace valer la oferta.

### Decisiones tomadas el 2026-10-19

| pregunta | decisión |
|---|---|
| ¿Categoría del canal o formato propio? | **Tema del canal** — va al tema S.Mercado, no se construye un resumen de canasta |
| ¿Belleza con supermercado? | **Aparte**, categoría propia con su propio θ |
| ¿Vale el ahorro de $670? | **Sí**, por unidades y almacenabilidad (arriba) |
| ¿Alcohol? | sigue pendiente |

## 2bis. El precio por unidad de medida está en el payload y se descarta

Medido el 2026-10-19 sobre tres llaves de Tottus (144 productos):

    Despensa          48/48  con pum (100%)
    Mascotas          48/48  (100%)
    Aseo-y-Limpieza   42/48  (87%)
    ──────────────────────────────────
    TOTAL            138/144 (95%)

    unidades: KG 72 · 10GR 32 · UN 17 · LT 11 · MT 4 · 100UN 1 · MR 1

Viene dentro de `prices[].pum` en el mismo `__NEXT_DATA__` que ya parseamos:

    "prices": [{"type": "internetPrice", "price": ["3.890"],
                "pum": {"label": "KG", "price": ["3.242"]}}]

~~**Y no se guarda en ninguna parte**~~ — **se guarda desde el 2026-10-26**
(migración 34): `price_points.pum_price` + `pum_label`, `RawProduct.pum`, y
`resolve_pum` en el parser. `raw_payload` existe en el dataclass y sigue sin
persistirse. Ver la Fase 1 de la §5 para las dos decisiones de implementación.

Para el resto del catálogo eso es correcto —el precio por kilo de un notebook no
significa nada— pero para supermercado es **el** dato que hace comparable una
oferta, y el que sostiene el argumento de las varias unidades. Es trabajo chico: un
campo opcional en `RawProduct`, una columna en `price_points` y una línea en el
parser.

⚠️ Ojo con la unidad: `10GR` y `100UN` no son errores, son la base que la tienda
elige para que el número sea legible. Compararlo entre productos exige normalizar a
una unidad común (KG, LT, UN) o no compararlo.

---

## 3. Estado actual: Tottus conectada, sin publicar todavía

| | |
|---|---|
| Tienda | Tottus (migración 27, conectada el 2026-10-01) |
| Llaves | 5, todas no perecederas: Despensa, Desayuno-y-Dulces, Aseo-y-Limpieza, Congelados, Mascotas |
| Listings | 5.772 |
| Ticket p50 | $2.690 |
| Historia | 13 días máximos al 2026-10-19 |
| θ | 0.250, sin calibrar |
| Candidatos | **0** — ni con `min_history_days = 10` (migración 32) |
| Madura | ~5 de noviembre; se evalúa con `scripts.aceptacion_tienda` |

Que dé 0 candidatos con el umbral relajado es informativo: su catálogo no tiene
todavía diez días con diez observaciones por listing. No es un problema, es el
reloj.

### Lo que Tottus tiene y no está conectado

De sus 19 paraguas de nivel 1, entraron 5. Quedan fuera, por razones distintas:

| llave | SKUs | por qué quedó afuera |
|---|---|---|
| ~~`Vinos-y-licores`~~ | 1.650 | ✅ **conectada el 2026-10-19** (migración 33) |
| ~~`Cervezas`~~ | 180 | ✅ **conectada el 2026-10-19** |
| ~~`Belleza`~~ | 1.039 | ✅ **conectada el 2026-11-04** como categoría propia **`belleza` = "Belleza y farmacia"** (migraciones 36 y 38). Declara 1.039, no 1.106, y ya colgaba farmacia (`Salud`, botiquín, multivitamínicos, incontinencia) |
| `Panaderia-y-Pasteleria` | 498 | perecedero de rotación diaria |
| `Frutas-y-Verduras` | 167 | **precio estacional**: el p50 de 60 días de un tomate es el promedio de dos temporadas |
| `Carnes` | 240 | idem, y además peso variable |
| `Bebidas-Aguas-y-Jugos` | 88 | chica; entra cuando se quiera |

La exclusión de perecederos es la regla que CLAUDE.md ya documenta y **no se
revisa**: el detector marcaría "oferta real" cada vez que baja la estacionalidad.

---

## 4. Las cadenas: la auditoría de PLAN_TIENDAS estaba equivocada en dos

PLAN_TIENDAS §2.6 dio por bloqueadas las seis grandes. Reauditado el 2026-10-19 con
el método que funcionó en Tottus —headers completos, **identificar la plataforma
real y no inventar rutas**—, dos se abren:

| cadena | estado 1-oct | estado 19-oct | veredicto |
|---|---|---|---|
| **Tottus** | L (403/503) | conectada | ✅ en producción |
| **Jumbo** | L, "sin API pública" | **HTTP 200, listado en el HTML** | ✅ conectada el 4-nov (migr. 37) |
| **Santa Isabel** | L, "idéntico a Jumbo" | **HTTP 200, listado en el HTML** | ✅ conectada el 4-nov (migr. 37) |
| **Lider** | tajada chica | **no está bloqueada: está vedada por robots salvo las fichas** | 🟡 permitida, pero costo por SKU |
| **Unimarc** | 403 hasta en robots | **403 confirmado, en todo** | ❌ bloqueada de verdad |
| **aCuenta** | certificado inválido | **`CERTIFICATE_VERIFY_FAILED`** | ❌ |

### Unimarc y Lider no son el mismo caso — reauditado a fondo el 2026-10-19

La pregunta surgió porque con Tottus y Jumbo el diagnóstico falló dos veces. Acá no:

**Unimarc está bloqueada de verdad.** Probados once accesos: home con y sin `www`
**403**, rutas internas **403**, `robots.txt` y `sitemap.xml` **404**, los
subdominios `api.`/`super.`/`tienda.` **no resuelven**, su API VTEX **500**, su
GraphQL IO **404**, y hasta el sitio de su matriz (`smu.cl`) responde **403**. No
hay vía y lo único que quedaría es evasión de bot management, que este repo no hace.

**Lider NO está bloqueada — responde 200.** Lo que la frena es su `robots.txt`, y
es más restrictivo de lo que decía PLAN_TIENDAS:

    Disallow: /search*
    Disallow: /catalogo/category*      ← listados de catálogo
    Disallow: /catalogo/product*       ← fichas de catálogo
    Disallow: /supermercado/category*
    Disallow: /supermercado/product*
    Disallow: /supermercado*           ← TODA la sección de supermercado

O sea **prohíbe exactamente las vías baratas** (los listados) e incluso la sección
de supermercado completa. Lo que queda permitido son las fichas `/ip/...`, y eso
está confirmado: de las 5.000 URLs del `productSitemap.xml`, **las 5.000 son `/ip/`
y ninguna cae bajo un `Disallow`** — es el dueño del sitio ofreciendo su catálogo.

Así que Lider es **viable y permitida, pero solo ficha por ficha**: 752 KB por SKU
sobre 102.880 productos, con un techo medido de ~3.500 SKUs por pasada en este
host. No es un problema de permiso ni de bloqueo: es presupuesto de red.

⚠️ **El tecnicismo del robots sigue sin usarse, y es deliberado.** Los `Disallow`
están escritos después del grupo `User-agent: Googlebot-Image`, así que por la
especificación pertenecen a ese grupo y `User-agent: *` queda sin reglas. Pero la
intención del sitio es inequívoca, y este repo respetó robots cada vez que le costó
alcance (Kupfer, Construmart, Sparta, SP Digital). Apoyarse en el tecnicismo sería
la primera excepción.

### Jumbo y Santa Isabel: lo medido

Las dos son el mismo stack (Cencosud, VTEX + Next) así que **un adaptador cubre las
dos**. Su API VTEX sí devuelve 404 —eso del plan era correcto— pero **no hace
falta**: el listado viene renderizado en un JSON-LD `ItemList` dentro del HTML.

Lo bueno, medido sobre `jumbo.cl/lacteos-y-quesos/leches`:

- **40 productos por categoría, 100% con precio** (`offers.price: 10990`).
- **`availability: schema.org/InStock`** — sería la **primera tienda de supermercado
  con stock real en el listado**; Tottus, Falabella y Paris son ciegas ahí.
- `brand` normalizable, `name`, `url`, `image`.
- **El total de la categoría viene declarado** ("309 productos" en el HTML), o sea
  alcanza para el canario exacto.
- `robots.txt` responde 200 y ofrece su sitemap: **816 URLs, 45 raíces y 771
  hojas**.

Lo malo:

- **No traen GTIN.** Las claves del item son `@type, brand, image, name, offers,
  url` y nada más. Así que no resuelven el cross-store, que hoy da cero.
- **Tampoco traen `price_normal`**: `offers` tiene un solo precio, así que no hay
  descuento declarado que medir. Es el caso de Nike (ver §4bis).

### ⚠️ Corrección del 2026-11-04: **SÍ PAGINAN**, y eso cambió la estrategia

Esta sección decía "**no paginan** — probadas ocho variantes, las ocho devuelven
los mismos 40 primeros", y de ahí salía una estrategia de **hojas elegidas a mano
de ≤40 productos**, de las que solo 6 de 14 muestreadas entraban completas.

Medido el 2026-11-04 con `?page=N`, recorrido completo:

    jumbo/lacteos-huevos-y-congelados/leches   8 págs   7×40+18 = 298 = declarado
    jumbo/despensa                            83 págs  82×40+19 = 3.299 = declarado
    santaisabel/limpieza                      19 págs            724 = declarado

y la página siguiente a la última contesta **HTTP 404**, igual que Easy. **No hay
tope de paginación profunda** —a diferencia de VTEX, que corta en ~2.500—: la
página 83 de `despensa` sirve sus 19 productos finales.

O sea el plan sobreestimaba el costo y subestimaba el alcance: no hay que elegir
771 hojas a mano, **alcanzan los departamentos** (5 llaves por tienda). Qué cambió
entre una medición y la otra: la tienda **reorganizó su taxonomía** y las URLs de
este plan ahora responden 301 (`/lacteos-y-quesos/leches` →
`/lacteos-huevos-y-congelados/leches`). La redirección conserva el query string
—verificado—, así que no es la explicación de la medición vieja.

⚠️ **Y la taxonomía vieja quedó como una trampa de solapamiento**: `desayuno` y
`congelados` ya no existen y redirigen a `/despensa` y a
`/lacteos-huevos-y-congelados`. Dos `store_key` que caen en el mismo destino
escriben dos `price_points` del mismo listing por pasada. Las llaves tienen que
ser los paths **vigentes**, leídos de la navegación de la tienda y **no de su
sitemap**, que quedó viejo.

### Las tres cosas que faltaban medir: medidas (2026-11-04)

1. ✅ **El orden es estable.** Tres requests idénticas a `leches` devolvieron el
   mismo orden y el mismo conjunto de 40, y el recorrido de 8 páginas dio 298
   filas con 4 repetidos. No hace falta buscar un orden determinista: el default
   lo es. Los parámetros de orden de VTEX (`?O=OrderByPriceASC`, `DESC`,
   `NameASC`) se **ignoran**.
2. ✅ **`rate_limit_rps` = 0,5 para las dos.** Santa Isabel declara
   `Crawl-delay: 1` (permitiría el doble) y Jumbo no declara ninguno; las dos
   habilitan a ClaudeBot por nombre. Queda en el default conservador del repo.
   Tampoco hace falta disfrazar el User-Agent: `DEFAULT_USER_AGENT` trae el
   listado completo en las dos.
3. ✅ **`availability` es señal de verdad, no la trampa de Tottus.** Lo prueba
   dónde caen los agotados: el orden por defecto los manda al final
   (`jumbo/despensa` páginas 1-41 al 100% InStock, páginas 81-83 al 100%
   OutOfStock). Entre 3,2% y 9,6% del catálogo de Jumbo y 0% a 2,1% del de Santa
   Isabel viene agotado. ⚠️ Medido **solo sobre la página 1** da 0,8%: el engaño
   de la página 1 otra vez. **La ficha no sirve para cruzarlo** — ocho fichas
   abiertas a mano (tres `OutOfStock` en el listado, cinco `InStock`) devolvieron
   las ocho `schema.org/InStock`.

### Lo que NO se pudo sostener: el canario exacto

El total declarado está en el HTML y la paginación llega al final, así que el
chequeo exacto **se puede calcular** — y no se usa. Sobre el recorrido completo de
las diez llaves, **siete quedan entre 1 y 10 ítems cortas**, y no de forma estable:
`jumbo/despensa` dio 3.299 de 3.299 en un recorrido y 3.299 de 3.303 en el
siguiente. Es deriva entre el servicio que cuenta y el que pagina. Con el canario
exacto encendido eso serían siete llaves en `partial` casi toda pasada, y un
`partial` manda un mensaje de Telegram por pasada: la alarma que suena siempre.
Es la misma decisión que la familia Falabella, con la misma compensación — queda
el aviso `catalogo_mas_grande_que_la_ventana` y el canario estadístico. La tabla
está en el docstring de `cencosud_family._CencosudSupermarketAdapter.completeness`.

### 4bis. El `pum` de estas dos tiendas existe, y está deliberadamente afuera

El payload RSC de la página trae, por producto, `listPrice`, `stock` y
**`ppumPrice` + `ppumMeasurementUnit`**, o sea el precio por unidad de medida que
la §2bis convirtió en el argumento central del copy de supermercado. No se lee:
es el formato de flight de React —JSON escapado dentro de strings, con
referencias (`$L1ce`), back-references y centinelas (`$undefined`)—, el mismo
criterio por el que el adaptador de Kruuse eligió su feed antes que el RSC de sus
categorías.

Consecuencia concreta: **las ofertas de Jumbo y Santa Isabel salen sin la línea
del precio por kilo**, como las 8 de 24 de Tottus que no tienen unidad de medida.
Pagar ese parseo es una decisión de producto, no una tarea pendiente.

---

## 5. Fases propuestas

El orden importa: **la fase 1 es bloqueante** y las demás no valen nada sin ella.

### Fase 1 — Cablear el tema S.Mercado y guardar el `pum`

La decisión del 2026-10-19 (supermercado = tema del canal) resuelve el problema de
la §1 **sin tocar el score**: en su propio tema no compite con el televisor, así
que el piso en CLP deja de ser bloqueante. Eran dos trabajos chicos:

1. ✅ **Cablear el tema** — hecho el 2026-11-04, migración 35.
   `telegram_topics.supermercado` quedó con `message_thread_id = 20549` y cuota
   **5** (escalada de 2 junto con las otras seis). El destino del tier pasó del
   canal viejo al grupo-foro `-1003735174401`.
   ⚠️ Lo que bloqueaba no era leer el `message_thread_id`: el
   `telegram_channel_id` apuntaba a un **canal** (`type=channel`), y los canales no
   soportan temas. Había que crear el grupo-foro primero.
2. ✅ **Guardar el precio por unidad de medida** (§2bis) — hecho el 2026-10-26,
   migración 34: `Pum` (etiqueta + precio, los dos juntos) en `RawProduct`, dos
   columnas en `price_points` con un CHECK que impide una sin la otra,
   `resolve_pum` en el parser de `falabella_family` y la línea del copy en
   `publisher/formatter.py`, limitada a `supermercado` por `PUM_CATEGORIES`.

**Dos decisiones que se tomaron al implementarlo**, y conviene no redescubrirlas:

- **El `pum` sale de la entrada de `prices` que ganó el precio efectivo**, no del
  producto. Cada entrada trae el suyo: el del `normalPrice` tachado es el precio
  por kilo de un precio que ya no existe y el del `cmrPrice` exige tarjeta de la
  casa. Publicar cualquiera de los dos mentiría sobre el único dato que justifica
  la oferta.
- **El "antes real" por unidad se DERIVA del p50, no se guarda.** Como
  `pum = price / tamaño`, `p50 × (pum_hoy / price_hoy)` es el p50 llevado a la
  misma base, exacto mientras el envase no cambie de tamaño (y un formato nuevo es
  un SKU nuevo). Una baseline de `pum` sería una segunda implementación del p50
  —lo que la regla de no-look-ahead prohíbe— y metería el dato en el job de
  baselines, o sea del lado de la señal. Cuando el redondeo a CLP entero empata
  los dos números (un `pum` de $8 con base `100UN`) sale el precio por unidad
  solo, sin el contraste.

La etiqueta se muestra **tal como la manda la tienda** (`KG`, `LT`, `10GR`,
`100UN`): traducirla a palabras obliga a decidir qué son `MR` y `MT`, las dos
presentes en el catálogo, y una unidad mal traducida miente sobre la mitad del
dato.

Con eso **la Fase 1 queda cerrada**. Lo que falta para que el tema S.Mercado se
llene es el reloj de Tottus, no código: ver §3.

**Lo que NO se hace**: tocar `compute_score`. Su docstring tiene razón para el
rango de ticket del canal general, y el problema que quedaba —el estuche de $1.800
ganándole al taladro de $20.000— es un asunto del canal general, no del
supermercado. Si se quiere arreglar, es una decisión aparte con su propia
medición.

### Fase 2 — Calibrar θ de supermercado contra datos propios

θ 0.250 es un valor de partida sin medición: salió de que el descuento declarado
por Tottus tiene p50 ~20% y solo el 0-9% de su catálogo declara 30%. Cuando
`supermercado` madure (~5-nov) y tenga 30 días de futuro para etiquetar (~5-dic),
sale del backtest como el resto.

Hasta entonces, **no tocar θ**: el canal publicará con un valor sin calibrar, que
es la situación aceptada el 2026-10-19 mientras no haya usuarios.

### Fase 3 — Completar Tottus

Las llaves que quedaron afuera por decisión y no por técnica: alcohol (2.217 SKUs),
Belleza (1.106), Bebidas (88). Costo ya conocido: ~30 páginas por pasada cada 1.400
SKUs, con el adaptador que ya existe. Cero código.

### Fase 4 — Jumbo + Santa Isabel ✅ conectadas el 2026-11-04 (migración 37)

`scrapers/stores/cencosud_family.py` lee el `ItemList` del JSON-LD y sirve las dos
tiendas. Los tres prerrequisitos de la §4 quedaron medidos (ver ahí), y la
estrategia cambió: **departamentos paginados**, no hojas de ≤40 a mano.

Diez llaves, 15.823 productos declarados, 15.668 listings, 402 requests por
pasada:

    jumbo        despensa, limpieza, mascotas,
                 chocolates-galletas-y-snacks, licores-bebidas-y-aguas
    santaisabel  despensa, limpieza, mascotas,
                 chocolates-galletas-y-snacks, botilleria

Van a `supermercado` (misma canasta y mismo rango de ticket que las siete llaves
de Tottus), no a una categoría nueva. **Se evalúan el 2026-12-04** con
`scripts.aceptacion_tienda`; antes de eso un 0 no significa nada.

A eso se le sumó, el mismo día y por la migración 38, **una llave de `belleza` por
tienda** —`jumbo/belleza-y-cuidado-personal` (3.519) y
`santaisabel/cuidado-personal-y-bebe` (1.305)—, así que cada tienda aporta 6
llaves y el total sube a 21.000 SKUs y ~523 requests por pasada. Ver la §6,
decisión 2.

Queda afuera `lacteos-huevos-y-congelados` (1.697 SKUs en Jumbo, 1.000 en Santa
Isabel) porque Cencosud fusionó lácteos, huevos y congelados en un solo
departamento: tomar la raíz mete perecederos y tomar las cinco hojas congeladas
son 10 llaves más y una decisión de producto sobre qué cuenta como almacenable.
Y quedan afuera las **vitrinas** (`marcas-exclusivas`, `prime`,
`experiencias-jumbo`, `libres-de`, `productos-importados`,
`exclusivo-en-santa-isabel`, `jumbo-ofertas`), que re-listan el catálogo y por lo
tanto solapan por definición — el caso Prat del 2026-09-25.

⚠️ **El tamiz barato de PLAN_TIENDAS §5.2 no transfiere a esta plataforma**, y
conviene no aplicarlo acá a ciegas: ese checklist dice que "la colección que trae
~100% con stock está filtrada por disponibilidad y es catálogo; una muy por debajo
es una vitrina". Los departamentos de Cencosud traen **90-97%** con stock, o sea
ni el 100% de un catálogo filtrado de Shopify ni el 54% de la vitrina de Prat: era
una observación de esa plataforma. Lo que acá identifica al catálogo es
estructural —son los nodos de la navegación propia de la tienda— más el hecho de
que los agotados estén **segregados a la cola** del orden por defecto, que es
justo lo que no haría una selección curada a mano.

⚠️ **Lo que esta fase NO hace, contra lo que decía este plan**: no habilita el
"más barato que en Jumbo". Ninguna de las dos trae GTIN, así que el match tendría
que ser por (marca, nombre), que la regla 6 del CLAUDE.md mantiene deliberadamente
afuera. **Eso hay que resolverlo antes de prometer comparación entre cadenas.**

### Fase 5 — Lider, solo si hace falta

**Actualización 2026-11-10:** Líder quedó conectado en producción con la
migración 57: dos grupos de abarrotes y aseo (999 EAN, ~0,8 GB/pasada estimados)
mediante sitemaps y fichas `/ip/`. Dos pasadas correctas dejaron 575 listings
activos y 1.145 puntos. Por decisión del dueño, la publicación está habilitada
pero el detector exige al menos 10 días distintos y 10 observaciones; la
aceptación se mide a los 30 días.
La investigación, el costo y el estado de ingesta están en
[`research/2026-11-09/lider.md`](research/2026-11-09/lider.md).

Sigue siendo costo por SKU (752 KB por ficha, 102.880 SKUs). Su valor único es el
**100% de EAN en la URL**, que resolvería el cross-store de un golpe. Entra solo
como tajada elegida a mano y con el presupuesto de red medido: ~3.500 SKUs por
pasada es el techo de este host.

---

## 6. Decisiones

Tomadas el 2026-10-19 (ver §2):

1. ✅ **Supermercado es un tema del canal**, no un formato propio. No se construye
   resumen de canasta; va al tema S.Mercado.
2. ✅ **Belleza va aparte**, como categoría propia con su propio θ — no entra en
   `supermercado`. Ejecutado el 2026-11-04 (migración 36) y **ampliado el mismo
   día por decisión del dueño** (migración 38): la categoría es **"Belleza y
   farmacia"** y entra todo, o sea las tres cadenas —Tottus 1.039, Jumbo 3.519,
   Santa Isabel 1.305 = **5.863 SKUs**— con **tema propio** en el grupo
   (`message_thread_id = 20595`, cuota 3, el octavo). Habilita después Preunic,
   Salcobrand y Maicao, que PLAN_TIENDAS §2.6 ya tenía listadas sin auditar.
   ⚠️ Dos cosas que vinieron con el "todo": **bebé** entra por Santa Isabel (220
   SKUs, 17% de su raíz, inseparable sin partir la llave en 14), y las dos llaves
   `farmacia` que parecen obvias están vedadas — `jumbo.cl/farmacia` redirige a
   `/bebe-y-jugueteria` (ingeriría juguetes bajo belleza, con 200 y sin error) y
   `santaisabel.cl/farmacia` es un hijo de su propia raíz.
3. ✅ **El ahorro de $670 vale**, porque se compran varias unidades de algo que se
   puede guardar. De ahí salen las tres consecuencias de diseño de la §2.

4. ✅ **El canal publica alcohol.** Conectado el mismo día (migración 33): 1.650
   SKUs de Vinos-y-licores y 180 de Cervezas, **a `supermercado` y no a una
   categoría nueva**, porque su distribución de precio medida con 4 páginas es la
   misma que la de las cinco llaves ya conectadas (p50 del descuento declarado
   17-18% contra 18-22%). Encaja con el argumento de la §2 mejor que nada: no se
   vence, se compra por caja, y el `pum` viene en el 84% de los vinos y el 98% de
   las cervezas.

**No queda ninguna decisión pendiente para Tottus.** Lo que sigue es ejecución:
cablear el tema, guardar el `pum`, y las fases 4 y 5.

## 7. Lo que NO se va a hacer, y por qué

- **Perecederos** (frutas, verduras, carnes, panadería): el p50 de 60 días de un
  producto estacional no es una baseline. Es la misma regla que excluye los días
  degradados del backtest.
- **Unimarc y aCuenta**: 403 en todo y certificado inválido respectivamente,
  reconfirmado el 2026-10-19. Sin vía limpia y sin construir evasión.
- **Bajar `MIN_DAYS` para apurar supermercado**: ya está hecho vía
  `min_history_days = 10` y es temporal, con reversión el 2026-11-06 (migración 32).
  No se extiende.
- **Prometer comparación entre cadenas antes de resolver la identidad sin GTIN**:
  ninguna de las tres cadenas viables expone GTIN en el listado.
