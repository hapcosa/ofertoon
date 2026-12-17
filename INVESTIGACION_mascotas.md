# Investigación — mascotas y veterinarias

Medido el **2026-11-09** con `DEFAULT_USER_AGENT`, sin navegador. Entregable de
la Fase 0 de [`PLAN_EXPANSION.md`](PLAN_EXPANSION.md) §1: **las doce preguntas**,
no las tres que ya contestaba
`research/2026-11-09/CANDIDATOS_mascotas_artesanos_viajes.md`.

Estado de cada tienda en los cinco de CLAUDE.md: todas quedan en **fuente
comprobada** (se recorrió el catálogo y se obtuvieron precios). Ninguna llega a
*adaptador probado* porque ninguna lo necesita — las ocho viables son de
familias que ya existen.

---

## 0. El resumen, y es incómodo

**Ocho de las dieciséis candidatas sirven técnicamente. Pero la vertical entera
aporta menos catálogo vivo que las cuatro llaves de supermercado que ya
tenemos**, y tres de las ocho tienen problemas que no son de scraping.

| tienda | familia | catálogo | agotados | `compare>price` | fármaco | GTIN | centinela |
|---|---|---|---|---|---|---|---|
| `tusmascotas.cl` | woo | **12.785** | **59,2%** | **96,7%** | — | 0% | no |
| `petvet.cl` | shopify | 2.390 | 17,6% | **94,4%** | 18% | 0% | no |
| `bpets.cl` | shopify | 1.328 | 45,1% | 54,5% | 18% | 0% | 🔴 **$1.111.111** |
| `solvet.cl` | woo | 1.102 | 40,1% | 28,4% | 25% | 0% | no |
| `agropets.cl` | woo | 764 | 29,3% | 2,0% | 35% | 0% | no |
| `vetera.cl` | shopify | 539 | 2,0% | 0,0% | **67%** | 0% | 🔴 **$9.999.999** |
| `dandipet.cl` | woo | 446 | 28,5% | 12,8% | 21% | 0% | no |
| `lionpetshop.cl` | woo | 305 | 30,2% | 14,4% | 15% | 0% | no |
| `all-vet.cl` | woo | — | — | — | — | — | 🔴 robots, ver §2 |

Catálogo **vivo** (descontando agotados) de las ocho: ~11.600 SKUs. Las cuatro
llaves de supermercado que la migración 58 re-apunta ya traen **1.497 SKUs por
pasada** de mascotas, con series que en muchos casos ya tienen historia.

---

## 1. Las doce preguntas

**1 · ¿Qué plataforma usa DE VERDAD?** El documento de candidatos midió la firma
en el HTML, que dice "es WooCommerce" — no que su API responda. Son cosas
distintas y las medí aparte: la Store API de las seis Woo responde (37 a 100
categorías) y `/collections.json` de las tres Shopify también. ✅

**2 · ¿`robots.txt` permite el listado? ¿`Crawl-delay`?** Re-parseado **por
bloques de `User-agent`** el 2026-11-09. Dos correcciones al documento de
candidatos en §2.

**3 · ¿Pasa con `DEFAULT_USER_AGENT`?** Las nueve, sin tocar headers. Ningún 403,
ningún 429. No hizo falta `BROWSER_USER_AGENT`. ✅

**4 · ¿Pagina? ¿Cómo señala el final?** Woo: `page=N` con `per_page=100`, final
con `[]` y HTTP 200 — el guard `NotAListingPage` de la familia ya lo distingue
por número de página. Shopify: `page=N` con `limit=250`, final con
`{"products": []}`. Recorridos completos sin un solo error. ✅

**5 · ¿El orden es estable entre requests?** **Sí, en las siete medidas**, y esto
se midió como manda la pregunta: **dos recorridos completos** de cada tienda
contando únicos.

```
dandipet.cl      400/400 vs 400/400   cobertura 1.000   dup intra-recorrido 0
lionpetshop.cl   305/305 vs 305/305   cobertura 1.000   0
solvet.cl        400/400 vs 400/400   cobertura 1.000   0
agropets.cl      400/400 vs 400/400   cobertura 1.000   0
petvet.cl      1000/1000 vs 1000/1000 cobertura 1.000   0
bpets.cl       1000/1000 vs 1000/1000 cobertura 1.000   0
vetera.cl        539/539 vs 539/539   cobertura 1.000   0
```

Ninguna tiene el problema de Tottus (`_score,desc` con boost de publicidad,
0,911 de cobertura). Es el resultado esperable de una API paginada por id, pero
costaba dos recorridos comprobarlo y la pregunta 5 existe porque ignorarla sale
caro. ✅

**6 · ¿Declara el total?** Woo: sí, en el **header** `X-WP-Total` (y
`X-WP-TotalPages`), o sea canario **exacto** y no estadístico. Shopify: no, hay
que recorrer. ✅/➖

**7 · ¿Trae GTIN/EAN?** **Cero, en las ocho.** Medido sobre el catálogo completo,
no sobre la página 1:
- Shopify: 0 de 5.042 variantes con `barcode` — consistente con lo que la
  familia ya sabía (0 de 9.773 en Prat/Doite/Lippi).
- Woo: ningún atributo de EAN. Los que hay son `peso`, `colores`, `sabor`,
  `bodega`.

⇒ Estas tiendas **no aportan identidad de producto**. Por la regla 6
(GTIN → marca+modelo → nada) es aceptable: degrada el copy, nunca la señal.

**8 · ¿Trae `price_normal`?** Sí, pero **es justo el número que el proyecto
existe para no creer**, y en dos tiendas al extremo: `tusmascotas` lo declara en
el **96,7%** de su catálogo y `petvet` en el **94,4%**. Un "descuento" que
aplica a 19 de cada 20 productos no es un descuento, es el precio de lista.
No cambia nada operativamente —la regla 1 dice que el descuento se mide contra
la baseline propia— pero sí significa que **el θ de estas tiendas no se puede
fijar midiendo `price_normal`** y hay que heredarlo, anotándolo como herencia.

**9 · ¿Hay señal de stock, y es señal?** Sí y sí. Woo `is_in_stock` y Shopify
`variants[].available` son stock real, y la prueba de que no es un campo
decorativo es la **varianza entre tiendas**: de 2,0% (`vetera`) a 59,2%
(`tusmascotas`) de agotados. Un campo que siempre dice `true` no produce ese
rango. ⚠️ Y el dato en sí es una advertencia: **`tusmascotas` tiene más del
doble de productos agotados que a la venta**.

**10 · ¿Usa precios centinela?** 🔴 **Sí, y pasan `MAX_PLAUSIBLE_CLP`.** Ver §3,
que es el hallazgo transferible de esta investigación.

**11 · ¿Las llaves son disjuntas sobre SKUs reales?** **No, y por lejos.** Es el
caso Sparta pero peor, porque una petshop cross-lista por tres ejes a la vez
(especie × tipo de producto × etapa de vida). Cruzado sobre ids reales, no sobre
los `count` declarados:

```
dandipet.cl     top-6: unión 444, suma 1.152 → 2,59× de duplicación
                  "todos los productos" ∩ PERRO = 272
                  "todos los productos" ∩ GATO  = 138
lionpetshop.cl  top-6: unión 298, suma   517 → 1,73×
                  Perros ∩ "Etapa de vida" = 78   (todo "Etapa de vida" está en Perros)
                  Perros ∩ "Alimento Seco" = 76
solvet.cl       top-6: unión 565, suma 1.004 → 1,78×
                  Farmacia ∩ "Farmacia Perro" = 210  (contención total)
                  Farmacia ∩ "Farmacia Gato"  = 109  (contención total)
```

Y la suma de TODOS los `count` declarados contra el catálogo real da el tamaño
del problema: `dandipet` 1.871 contra 446 (**4,2×**), `lionpetshop` 1.031 contra
305 (**3,4×**), `agropets` 1.776 contra 764 (2,3×), `solvet` 2.624 contra 1.102
(2,4×).

**Pero tiene una salida limpia, y es más simple que elegir hojas disjuntas**:
estas tiendas son chicas y varias exponen una categoría que es el catálogo
entero (`dandipet` → "todos los productos", id 20, 439 de 446). **Una sola llave
por tienda es trivialmente disjunta consigo misma**, recorre el catálogo
completo y evita el problema de raíz. El costo es que se pierde la categoría
interna de la tienda — que acá no importa, porque **todo va a la misma categoría
`mascotas`** (migración 58). El caso Sparta era distinto justamente porque ahí
las llaves cruzaban `deporte-vestuario` con `deporte-equipamiento` y el θ
cambiaba; acá no hay dos θ en juego.

⚠️ Y ojo con las llaves que **parecen** categorías y son vitrinas: `dandipet`
tiene `BLACK FRIDAY` (139) y `SALE` (104). Una vitrina curada a mano se ve igual
que un catálogo hasta que el comerciante la reedita — Prat perdió 240 series
así. No se usan.

**12 · ¿Cuánto cuesta por pasada?** Barato, salvo Jumpseller (§4):

| tienda | requests/pasada | notas |
|---|---|---|
| `tusmascotas.cl` | 128 | `per_page=100`, 12.785 productos |
| `petvet.cl` | 10 | `limit=250` |
| `solvet.cl` | 12 | |
| `bpets.cl` | 6 | |
| `agropets.cl` | 8 | |
| `dandipet.cl` | 5 | |
| `lionpetshop.cl` | 4 | |
| `vetera.cl` | 3 | |

Sin `Crawl-delay` declarado en ninguna de las ocho, así que `rate_limit_rps`
queda en el default. **~176 requests ≈ 3 minutos** para las ocho juntas, contra
los 99-168 min que ya dura la pasada y los 120 de `PASS_WINDOW`. No mueve la
aguja. ✅

---

## 2. Dos correcciones al documento de candidatos

**🔴 `all-vet.cl` queda fuera, y no por el motivo que decía el prompt.** El
prompt lo trataba como "el patrón de Sparta y Kupfer: `paginates = False` y techo
de página 1, el repo ya lo sabe manejar". Eso vale para una tienda que se raspa
por HTML. **`all-vet` es WooCommerce, y la Store API lleva query string en CADA
llamada** (`?per_page=100&page=N&category=id`). Su `Disallow: /*?` no le pone un
techo de una página: **le prohíbe la API entera**. No hay tajada chica que
rescatar.

Y declara **`Crawl-delay: 60`**, que el documento de candidatos no registró —
dato que de todos modos ya no cambia nada.

**La regla de parseo, otra vez.** Mi primera sonda marcó `prohibe_querystring` en
las seis Woo, porque `/*?add-to-cart=` empieza igual que `/*?`. Es la tercera vez
que el robots de estas tiendas se lee mal en este repo (magento/`image/`, los
bloques de `User-agent`, y ahora esto). La regla que mata una query string es
**exactamente** `/*?` o `/*?*`, sin sufijo; cualquier cosa después del `?` la
acota a esa query.

---

## 3. 🔴 El hallazgo transferible: centinelas POR DEBAJO del techo

`MAX_PLAUSIBLE_CLP = 100.000.000` existe por los $99.999.999.999 de Falabella.
**Esta vertical usa centinelas dos a cien veces más chicos, que pasan el techo
limpios y envenenarían la baseline del SKU para siempre** (regla 4):

```
vetera.cl    $9.999.999   VETPLUS SAMYLIN MEDIUM BREED TABS
                          VETPLUS SAMYLIN SMALL BREED TABS
bpets.cl     $1.111.111   Synoquin (×4), Samylin (×3), PROMAX (×3),
                          Coatex, Cystaid                       — 12 productos
```

Dos cosas que lo hacen más que una curiosidad:

1. **Son repdigits** (`9999999`, `1111111`): nadie cobra eso, es el placeholder
   que pone el comerciante cuando el producto no tiene precio de lista.
2. **Son los MISMOS productos en dos tiendas distintas y sin relación** —
   Samylin y Synoquin, ambos de VetPlus. O sea no es la maña de un comerciante:
   es cómo el rubro marca "pedilo por receta / consultá precio".

⇒ Para conectar `bpets` o `vetera` haría falta un techo **por tienda** más bajo
que el global, o filtrar repdigits. No lo implemento: tocar `scrapers/base.py` es
de `feat/piso-diez` y además es una decisión de diseño, no un detalle. **Lo
reporto y lo dejo escrito como requisito previo de esas dos.**

---

## 4. ~~Jumpseller: medido, y NO vale la pena para estas tres~~

> 🔴 **CORREGIDO EL 2026-11-10: esta sección estaba mal y la conclusión era la
> opuesta.** Todo el cálculo de abajo se apoya en un `Crawl-delay: 60` que **no
> nos aplica**: el documento de candidatos lo leyó buscando la directiva en todo
> el `robots.txt` en vez del bloque `User-agent: *`, donde el 60 está bajo
> `SemrushBot`. El bloque que nos aplica **no declara ningún presupuesto**.
>
> Y hay una fuente que no miré: el `robots.txt` de las tres **anuncia un endpoint
> MCP en su primera línea**. Es un MCP server JSON-RPC sin credenciales que
> sirve el catálogo paginado con **precio entero en CLP, `stock_available` y
> `barcode`** — GTIN, que ninguna familia del repo aporta en esta vertical.
>
> **El costo real: 3.294 productos de las tres en 35 requests ≈ 70 segundos**,
> contra los ~187 min que calculé acá. Jumpseller pasa a ser la plataforma de
> **mejor** retorno, no la peor.
>
> Medición completa en
> [`research/2026-11-10/MCP_JUMPSELLER.md`](research/2026-11-10/MCP_JUMPSELLER.md).
>
> **Lo único de abajo que sigue en pie** es que no hay endpoint JSON *clásico*
> (`/products.json`, `/api/v1/products.json`): nueve rutas de nueve fallan. El
> catálogo está, pero por MCP.
>
> La lección, que es la de este repo y me la aplico: **si un número de un
> documento decide tu trabajo, re-medilo.** Yo heredé el 60 y construí una
> conclusión entera encima sin volver a leer el robots.

### Lo que decía (incorrecto, conservado para que la corrección se entienda)


El prompt pedía decidirlo con el número delante. Acá está.

**No hay endpoint JSON.** Probé `/products.json`, `/api/v1/products.json`: **404
en las tres**. Lo único público es el sitemap, o sea habría que escribir parseo
HTML posicional — no es "una familia más" como Woo o Shopify, donde el catálogo
viene servido.

Y el `Crawl-delay: 60` decide solo. Tamaño del sitemap y costo a 1 request/min:

| tienda | URLs en sitemap | páginas de listado (~20/pág) | minutos/pasada |
|---|---|---|---|
| `biopetshop.cl` | 2.418 | ~121 | **121** |
| `todoparasumascota.cl` | 935 | ~47 | **47** |
| `lamascota.cl` | 371 | ~19 | **19** |
| | | **total** | **~187 min = 3,1 h** |

`PASS_WINDOW` son **2 horas** y la pasada ya dura 99-168 min. **Las tres
Jumpseller de mascotas, solas, exceden la ventana entera.** Y por fichas sería
muchísimo peor: 2.418 fichas de biopetshop a 1/min son **40 horas**.

⇒ **`jumpseller_family` no se justifica por el lado de mascotas.** Puede
justificarse por las tres del otro agente (`mgmimportaciones`, `maderagarage`,
`arte-insumos`) si sus catálogos son chicos — no las medí, son de su lane.
**Si él la escribe, estas tres mascotas NO son clientes de esa familia**: el
costo las deja afuera aunque el adaptador exista. Dicho para que no se escriba
el adaptador contando seis tiendas cuando son tres.

---

## 5. Lo que recomiendo conectar, y lo que no

> 🔧 **Refinado el 2026-11-10, sobre `solvet.cl`.** Con la decisión del dueño de
> ese día —los fármacos entran— lo único que frenaba a `solvet` era su cobertura
> disjunta, que yo había medido en **46% con 3 llaves**. Ese número salió de
> correr el greedy sobre las **18 categorías mayores de 100**. Rehecho sobre
> **las 100**, el mejor conjunto disjunto da **22 llaves y 655 SKUs = 71%** del
> universo alcanzable (917; el catálogo es 1.102, así que 185 productos no
> cuelgan de ninguna categoría listable). Control de disjunción par a par:
> cero solapes.
>
> **Pero sigue en pausa, y por una razón mejor que la cobertura**: de esas 22
> llaves, muchas son **ejes de marca** con 6 a 13 productos (`Gigwi`,
> `Indomitable`, `Goofy`, `Bil-Jac`). Eso son 22 corridas de `scrape_runs` por
> pasada, y en las de menos de ~15 productos el canario queda apenas arriba de
> `CANARY_MIN_ITEMS = 5`, o sea casi ciego. Contra `dandipet` y `petvet`, que
> cubren 98,4% y 100% con **una** llave, es un diseño frágil: cualquier categoría
> nueva del comerciante queda afuera en silencio.
>
> ⇒ `solvet` entra el día que tenga una llave de catálogo, o si el dueño acepta
> 22 llaves de marca a cambio del 59% de su catálogo real.

**Conectar ahora (3):** `petvet.cl`, `solvet.cl`, `dandipet.cl`. Catálogo limpio,
sin centinelas, stock real, costo despreciable, orden estable, y son
`shopify_family` + `woo_family` → **no se escribe código, solo la fila**.
Suman ~3.900 SKUs, ~3.000 vivos.

**Conectar después, con un requisito previo (2):** `bpets.cl` y `vetera.cl`
necesitan la decisión sobre centinelas del §3. `vetera` además es 67% fármaco y
marca propia (510 de 539 productos son vendor "Vetera"): es una farmacia de
marca, no una tienda de ofertas.

**No conectar sin una decisión de producto (2):** `tusmascotas.cl` es la más
grande (12.785) y la más sucia — 59,2% agotados y 96,7% con "descuento"
declarado. `agropets.cl` mezcla **ganado** (94 SKUs) con mascotas, que es otra
vertical.

**Fuera (1):** `all-vet.cl` por robots (§2) — y es **peor** de lo que decía
acá: su bloque `*` trae además `Crawl-delay: 60`, `Request-rate: 6/60m` y
`Visit-time: 0300-1200`, o sea 6 requests por hora y solo entre las 03:00 y las
12:00. Un catálogo de 300 productos tardaría ~50 h. `Request-rate` y
`Visit-time` son directivas que el `RateLimiter` del proyecto **no conoce**.

**Y las tres Jumpseller vuelven a la mesa** (`todoparasumascota`, `lamascota`,
`biopetshop`): el §4 estaba mal, su costo real es ~70 s para las tres juntas y
su MCP trae GTIN. Ver la corrección del §4.

### La decisión de producto que no tomo

**Entre el 15% y el 67% del catálogo de estas tiendas son medicamentos
veterinarios.** El repo ya excluyó ópticas por lo mismo. La pregunta no es
técnica: ¿el canal publica un antiparasitario con receta? Mi medición por tienda
está en la tabla del §0 y la heurística está deliberadamente sobre-inclusiva
(cuenta `mg`, `ml`, `pipeta`, `comprimido`) porque para una decisión de "¿esto se
publica?" es más seguro sobre-contar.

Si la respuesta es "solo alimento y accesorio", la vertical se achica mucho y
`vetera` desaparece entera. **Es del dueño.**

---

## 6. Lo que esto NO dice

No medí las tres Jumpseller más allá del costo (no hacía falta: el costo las
descarta) ni ninguna tienda del lane del otro agente. `petclick.cl` (PrestaShop)
quedó sin sondear: es la única plataforma sin familia en el repo y abrirla pedía
un presupuesto que preferí gastar en terminar las doce preguntas de las ocho que
sí tienen familia.
