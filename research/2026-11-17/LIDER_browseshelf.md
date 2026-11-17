# ¿`browseshelfSitemap.xml` sirve como camino de descubrimiento? No — 2026-11-17

Encargo: medirlo, porque es lo único que cambiaría la **estructura** del costo en
vez de dividirlo por dos (283 KB y 1.917 URLs contra 855 MB del índice de
productos, 3.000× más chico).

**Respuesta: no sirve.** Se cae en la primera pregunta, y por un motivo distinto
del que el encargo contemplaba.

Medido a las 15:40 UTC del 2026-11-17 con el `HttpClient` del proyecto, **4
requests en total** (presupuesto dado: ~30).

---

## 0. Lo que no invalida nada: `robots.txt` permite `/browse/`

Leído por bloque de `User-agent`, que es la lección que este repo pagó tres
veces. El bloque que nos aplica en `www.lider.cl` es **una sola línea**:

    User-agent: *
    Allow: /
    (después un bloque de Googlebot-Image con 17 reglas, que no nos aplican)

Sin `Disallow`, sin `Crawl-delay`. `/browse/` está permitido.

⚠️ **Y eso desactualiza una línea de `TIENDAS.md`**, que dice de Líder *"No usa
`/search`, prohibido por robots"*. Eso era cierto en `super.lider.cl`; el host
nuevo no prohíbe nada para `*`. **No lo toqué** —agregar llaves o caminos no es
mi tarea en esta tanda— pero queda dicho porque es un veredicto con fecha
vencida.

---

## 1. ¿Traen precio en el listado? 🔴 No traen ni precio ni productos

    DEFAULT_USER_AGENT    200,  14 KB   title="Robot or human?"   ← bloqueado
    BROWSER_USER_AGENT    200, 158 KB   sin <title>

Sobre la respuesta buena, de 158 KB:

    'application/ld+json'        0
    '"@type":"Product"'          0
    '"price"'                    0
    'data-price'                 0
    '__NEXT_DATA__'              3

`www.lider.cl` es **Next.js** —no el stack de `super.lider.cl`— y su
`__NEXT_DATA__` pesa 103 KB. Lo abrí entero: **no hay un producto ni un precio
adentro.** `props.pageProps` tiene `initialData`, `bootstrapData`,
`initialSearchQueryVariables`… y de las 47 claves que suenan a precio o producto,
las 47 son **feature flags** (`enableRUPromoPrice`, `enableSingleSkuItem`,
`enablePriceSubheading`, `min_price: ''`, `max_price: ''`).

**El grid se arma en el cliente.** El HTML lista las rutas de su propio backend y
son las de Walmart Electrode/Orchestra:

    /orchestra/graphql        /orchestra/api/tempo      /orchestra/cph/graphql
    /orchestra/cartxo/graphql /api/autocomplete/v2      /graphql

Así que el camino es peor de lo que la pregunta contemplaba: no es "el listado no
trae precio y hay que entrar a la ficha", es que **el listado no trae nada**. Como
camino de descubrimiento HTML, `browseshelf` está muerto.

**Y acá paro, como dice el encargo.** La pregunta 2 (¿paginan? ¿cuántos productos
alcanzables?) **no la medí**: paginar un listado que no publica productos no tiene
qué contar.

---

## 2. Lo que sí queda identificado, y es otra tarea

Detrás de `/browse/` está **`/orchestra/graphql`**, que es de donde el propio
sitio saca el grid, con `enablePersistedQueries: false` en la config que sirve.
Eso **podría** ser el camino más barato de todos —es el que usa la tienda— pero:

- No es "un camino de descubrimiento": es **una integración nueva**, con su
  propia forma de query que habría que reconstruir.
- Le corresponden las doce preguntas de la Fase 0 de cero, igual que a una tienda
  nueva.
- **No lo sondeé**: tantear una GraphQL a ciegas para adivinar la query no es una
  medición, y el encargo dice explícitamente que no escriba el adaptador.

Lo dejo nombrado con su costo de entrada, que es lo que el dueño necesita para
elegir, y no como "lo siguiente" — porque en este repo "después" se vence.

---

## 3. La cobertura, que sale gratis del archivo y nunca fue el problema

Esta la contesté con el sitemap ya descargado, sin requests. Las 1.917 URLs tienen
1.813 slugs de categoría distintos en su path, y **sí cubren lo que importa**:

| slug | URLs en browseshelf |
|---|---|
| `aceites-y-condimentos` (llave de la 75) | **5** |
| `limpieza-de-ropa` (llave de la 75) | **6** |
| `ropa-y-accesorios-de-cama` | 6 |
| `decoracion` | 17 |
| `repuestos` | 11 |
| `aceites-y-aderezos` (la vieja) | 0 |
| `detergentes` (la vieja) | 0 |

Y hay slugs más finos que los nuestros: `detergente-liquido`,
`detergente-en-polvo`, `detergente-en-capsula`, `limpieza-y-aseo` (35 URLs).

🟢 **Dos cosas que esto confirma de rebote**: que los slugs viejos no existen en
ninguna parte del sitio nuevo —el browseshelf los da en 0, igual que el índice de
productos— y que la cobertura **no** era lo que iba a matar este camino. Lo mató
que el listado no publica datos.

---

## 4. Veredicto

| pregunta | respuesta |
|---|---|
| 1. ¿precio en el listado? | 🔴 **no, ni precio ni productos.** HTML de 158 KB, `__NEXT_DATA__` de 103 KB con solo feature flags |
| 2. ¿paginan? | **no medido**, y a propósito: sin productos no hay qué paginar |
| 3. ¿cobertura? | 🟢 buena: las 2 llaves de la 75 y las 3 fusionadas están todas |

**`browseshelf` no sirve como camino de descubrimiento**, así que la estructura
del costo no cambia por ahí y las opciones del dueño siguen siendo las tres de
`LIDER_sitemaps.md` §6: la caché por `If-Modified-Since` (divide el costo diario
por 2 y no toca la pasada de la mañana), correr el descubrimiento fuera de la
pasada, o aceptar la partición de `PASS_WINDOW`.

La cuarta —`/orchestra/graphql`— existe, está identificada y cuesta una Fase 0
completa.
