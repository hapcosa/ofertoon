# Candidatos medidos — mascotas, veterinarias, artesanos y viajes

Medido el **2026-11-09** con los headers del proyecto (`DEFAULT_USER_AGENT`), sin
navegador. Esto contesta **las preguntas 1, 2 y 3** de las doce
(`PLAN_EXPANSION.md` §1): plataforma real, `robots.txt` y que el host responda.
**Las otras nueve no están medidas** — paginación, orden estable, totales, GTIN,
`price_normal`, stock, centinelas, llaves disjuntas y costo por pasada. Sin esas
nueve no se escribe un adaptador.

Nada de esta lista está investigado. Están **encontradas y sondeadas**, que es el
primer peldaño de los cinco estados de CLAUDE.md.

---

## 1. Mascotas — 8 de 9 con plataforma conocida

| dominio | plataforma | robots | `Crawl-delay` | prohíbe |
|---|---|---|---|---|
| `dandipet.cl` | **woocommerce** | 200 | — | solo `add-to-cart` |
| `tusmascotas.cl` | **woocommerce** | 200 | — | nada clave |
| `lionpetshop.cl` | **woocommerce** | 200 | — | solo `add-to-cart` |
| `petclick.cl` | **prestashop** | 200 | — | `?order=`, `?tag=`, `?id_currency=` |
| `todoparasumascota.cl` | **jumpseller** | 200 | **60** | `/search`, `?filter=` |
| `lamascota.cl` | **jumpseller** | 200 | **60** | `/search`, `?filter=` |
| `biopetshop.cl` | **jumpseller** | 200 | **60** | `/search`, `?filter=` |
| `pethome.cl` | shopify | 200 | — | 🔴 **`Disallow: /` para `*`** |
| `petshopper.cl` | — | — | — | ⚫ el DNS no resuelve |

**Lo que esto vale, y es más que una lista**: tres son `woo_family` y una es
`shopify_family`, **familias que ya existen** — si pasan las nueve preguntas que
faltan, no se escribe código, solo la fila. Y **tres son Jumpseller**, que hoy
está en `TIENDAS.md` §4 como "solo firma, no hay familia": con tres candidatos
reales de la misma vertical, `jumpseller_family` pasa de hipótesis a algo que
cubriría varias tiendas de una vez. Las tres declaran `Crawl-delay: 60`, que es
el número a respetar y el que decide si entran en el presupuesto de pasada.

`petclick.cl` es el primer PrestaShop con el catálogo accesible: su robots
prohíbe los parámetros de orden y moneda, no el catálogo.

---

## 2. Veterinarias — 6 de 7, y dos cosas que no son tiendas

| dominio | plataforma | robots | prohíbe |
|---|---|---|---|
| `agropets.cl` | **woocommerce** | 200 | solo `add-to-cart` |
| `solvet.cl` | **woocommerce** | 200 | solo `add-to-cart` |
| `all-vet.cl` | **woocommerce** | 200 | ⚠️ `/*?` — **ninguna query string**, el caso Sparta |
| `petvet.cl` | **shopify** | 200 | solo `sort_by` |
| `bpets.cl` | **shopify** | 200 | solo `/recommendations` |
| `vetera.cl` | **shopify** | 200 | solo `/recommendations` |
| `osm.cl` | wix | 200 | `?lightbox=` |

`all-vet.cl` prohíbe toda query string, así que sería `paginates = False` con
techo de página 1 — el patrón de Sparta y Kupfer, que el repo ya sabe manejar.

⚠️ **Y una advertencia de producto que no es técnica**: una farmacia veterinaria
vende **medicamentos con receta**. El repo ya excluyó ópticas por lo mismo
(`AREAS.md`), y acá hay que decidir si el canal publica un antiparasitario o solo
alimento y accesorios. **No es una decisión de agente.**

---

## 3. Artesanos, ferretería e insumos — 7 de 8

| dominio | plataforma | robots | prohíbe |
|---|---|---|---|
| `mgmimportaciones.cl` | **jumpseller** | 200 | `/search`, `?filter=` |
| `maderagarage.cl` | **jumpseller** | 200 | `/search`, `?filter=` |
| `arte-insumos.cl` | **jumpseller** | 200 | `/search`, `?filter=` |
| `gemalabs.cl` | **shopify** | 200 | solo `/recommendations` |
| `ferretodo.cl` | **woocommerce** | 200 | solo `add-to-cart` |
| `ferreteriastore.cl` | woo (+firma vtex) | 200 | solo `add-to-cart` |
| `oviedo.cl` | sin firma | 200 | `?sort=`, `?order=`, `?marca=` |
| `ferreonline.cl` | — | — | ⚫ el DNS no resuelve |
| `mundodeljoyero.cl` | sin firma | 200 | 🔴 `Disallow: /`, `Crawl-delay: 120` |
| `lumbetas.cl` | sin firma | 200 | nada clave |
| `cuchillosbravo.cl` | sin firma | 200 | 🔴 `Disallow: /` |

**Tres Jumpseller más.** Sumadas a las tres de mascotas son **seis candidatos
Jumpseller**, y eso convierte a `jumpseller_family` en la familia con mejor
retorno de las que faltan: un adaptador para seis tiendas de dos verticales
distintas.

`ferreteriastore.cl` muestra firma de VTEX y de WooCommerce a la vez — hay que
identificar la plataforma de verdad antes de decidir, que es la regla 4 de
§Investigación (Tottus estuvo descartada semanas por eso).

---

## 4. Viajes: ya hay una tienda, y hoteles/cabañas probablemente no entran

**Corrección a un supuesto**: sí hay tienda de viajes conectada —`nomades.com`,
**24 llaves y 280 listings** desde el 6-nov—. El tema Viajes publica 0 de 20
porque la tienda recién cruza el piso de historia el **15-nov**, no porque falte
catálogo.

Y sobre hoteles y cabañas, medido y no supuesto:

| dominio | plataforma | robots | qué se midió |
|---|---|---|---|
| `almabosque.cl` | sin firma | 200 | precios por noche **estáticos** en la home: $85.000 / $110.000 / $135.000 según 2-3, 4 o 6 personas |
| `anulen.cl` | sin firma | 200 | mismo patrón |
| `cabanaschilenas.com` | sin firma | 200 | directorio de terceros; prohíbe `/*?*` |
| `cocha.com` | sin firma | 200 | 🔴 `Disallow: /` para `*` |
| `travelsecurity.cl` | — | — | el host no responde con los headers del proyecto |

🔴 **El hallazgo que decide la vertical**: en `almabosque.cl` los precios de la
home son **tarifa de mostrador** y el botón "Reservar" manda a un motor externo
(`almabosque.com-book.direct`), donde el precio real depende de fecha y
ocupación. O sea el número que se puede raspar **no es el que se paga** — es
estructuralmente lo mismo que el `price_normal` que la regla 1 prohíbe usar como
referencia.

Y el problema de fondo es peor que el acceso: **una noche de hotel no es un SKU
estable**. El p50 de 60 días compararía una noche de Navidad con una de marzo, y
el detector marcaría "oferta real" cada vez que baja la temporada. Es el mismo
motivo por el que ya están descartados Kayak, JetSmart y Sky, y el mismo criterio
que sacó `frutas-y-verduras` de Tottus y Unimarc.

⇒ **Lo que sí sirve en viajes son los paquetes con precio publicado**, que es
exactamente lo que hace `nomades`. Alojamiento por noche no, salvo que alguien
encuentre un sitio que venda **paquetes de fecha fija** con un SKU seguible.

---

## Lo que esto NO dice

Ninguna de estas 27 filas autoriza a escribir un adaptador. Faltan las nueve
preguntas que deciden si una tienda sirve, y dos de ellas ya tienen alerta
levantada acá: el `Crawl-delay: 60` de las tres Jumpseller de mascotas (costo por
pasada) y el `Disallow: /*?` de `all-vet.cl` (techo de página 1).

Y una nota sobre la medición misma: **este documento se rehizo dos veces porque
la sonda estaba mal**. La primera versión daba "magento" en las 27 tiendas,
porque el patrón `mage/` matchea `image/`. La segunda daba `Disallow: /` en 6 de
7 veterinarias, porque leía las líneas sin mirar bajo qué `User-agent` estaban —
el mismo error que ya había cometido leyendo el robots de Tricot. Con el parseo
por bloques, los bloqueos reales son **3 de 27**.
