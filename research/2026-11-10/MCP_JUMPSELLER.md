# El MCP de Jumpseller sirve el catálogo — y con GTIN

Medido el **2026-11-10** con los headers del proyecto. **Invierte la conclusión
de `INVESTIGACION_mascotas.md` §4**, que decía que Jumpseller no valía la pena.

> ⚠️ Esa conclusión mía estaba construida sobre un `Crawl-delay: 60` que **no
> existe** para nosotros: la sonda del documento de candidatos buscó la directiva
> en todo el archivo en vez del bloque `User-agent: *`. Re-medido acá volcando el
> robots completo de las tres. **Es el mismo error de parseo por bloques que este
> repo ya cometió tres veces** — y esta vez me costó una conclusión entera, no un
> dato suelto.

---

## 1. Lo que re-medí del robots, de primera mano

Volcado completo de los tres, aislando el bloque que nos aplica:

| tienda | `/api/mcp` prohibido para `*` | presupuesto declarado para `*` |
|---|---|---|
| `lamascota.cl` | **no** | **ninguno** |
| `www.biopetshop.cl` | **no** | **ninguno** |
| `www.todoparasumascota.cl` | **no** | **ninguno** |

Los `Disallow` de `/api/` son `/api/analytics/`, `/api/cart` y `/api/cart/`. El
bloque `*` de las tres **no declara `Crawl-delay`, `Request-rate` ni
`Visit-time`**, así que rige el default conservador del proyecto.

Y el endpoint **se anuncia solo**, en un comentario de la primera línea:

```
# MCP endpoint: https://www.todoparasumascota.cl/api/mcp
```

⚠️ **Dos de los tres hosts necesitan `www.`**: sin él, `biopetshop.cl/api/mcp` y
`todoparasumascota.cl/api/mcp` contestan **301**, que leído sin seguir el
redirect parece "no existe".

## 2. Qué es: un MCP server de storefront, sin credenciales

JSON-RPC 2.0 sobre HTTP. `initialize` contesta:

```json
{"protocolVersion":"2024-11-05","capabilities":{"tools":{}},
 "serverInfo":{"name":"jumpseller_storefront","version":"0.1.0"}}
```

**No pide token ni credenciales** — si las hubiera pedido, acá se terminaba
(regla 6 de §Investigación: se pide acceso, no se evade). `tools/list` expone
**siete** herramientas:

| herramienta | para qué |
|---|---|
| **`list_products`** | catálogo paginado: `page`, `limit` (máx **100**), `category` |
| `search_products` | búsqueda por nombre/descripción/SKU |
| `get_product` | ficha por id o permalink |
| `list_categories` · `get_category` | la navegación de la tienda |
| `get_store_info` · `search_policies` | metadatos y páginas de la tienda |

## 3. 🟢 Trae precio, stock Y GTIN — las tres cosas

Recorrido del catálogo completo de las tres por `list_products` (`limit=100`):

| tienda | productos | requests | `stock_available` | **barcode** | `compare_at_price` | precio máx |
|---|---|---|---|---|---|---|
| `www.biopetshop.cl` | **2.324** | 24 | 1.213 `false` / 1.111 `true` | 0,1% | 0,1% | $99.000 |
| `www.todoparasumascota.cl` | **865** | 9 | 669 `false` / 196 `true` | **89,6%** | 62,9% | $300.000 |
| `lamascota.cl` | **105** | 2 | 105 `true` | **73,3%** | 25,7% | $109.990 |
| | **3.294** | **35** | | | | |

Tres cosas que esto cambia:

1. **`price` es entero en CLP en el 100% de los casos** (105/105, 2.324/2.324,
   865/865). No tiene la trampa de `currency_minor_unit` de la Store API de Woo.
2. **`stock_available` es booleano y discrimina de verdad**: 52% y 77% de
   agotados en dos de las tres.
   🔴 **CORREGIDO el 2026-11-10 (más tarde el mismo día): lo que escribí de
   `lamascota` era falso.** Acá decía que da `true` en 105 de 105 y que por eso
   "oculta lo agotado, patrón Urban Comercial". La corrida real de `discover()`
   —no el fixture, que pasaba en verde— dio **131 filas con 20 agotadas**: el
   stock vive en la **variante**, y de sus 49 variantes **20 están agotadas**.
   El campo del producto se comporta como un **OR sobre las variantes** (no hay
   ningún producto con todas agotadas, así que ninguno puede decir `false`).
   ⇒ **Leer solo el nivel de producto marcaría 20 variantes agotadas como
   disponibles.** La familia lee la variante cuando hay variantes.
3. 🟢 **`barcode` en el 89,6% y el 73,3%.** Esto es lo importante: **ninguna
   familia del repo aporta GTIN en esta vertical** —Shopify 0 de 5.042
   variantes, Woo ningún atributo de EAN— y `PLAN_EXPANSION.md` §1 pregunta 7
   dice que el GTIN "es lo único que desbloquearía el cross-store, que hoy da
   cero mensajes". Dos de estas tres lo traen. ⚠️ `biopetshop` no (0,1%), así que
   es **por tienda y no por plataforma**: hay que medirlo en cada una.

## 4. El costo, que es el número que decide

**3.294 productos en 35 requests.** A 0,5 rps son **~70 segundos** para las tres
juntas, contra los 99-168 min que ya dura la pasada y los 120 de `PASS_WINDOW`.

Comparado con lo que yo había estimado ayer sobre el `Crawl-delay` falso:

| | ayer (con el 60 s falso) | hoy, medido |
|---|---|---|
| las tres Jumpseller de mascotas | ~187 min | **~70 s** |
| conclusión | "no vale la pena" | **es la plataforma de mejor retorno** |

Y el retorno real es mayor que "seis tiendas comparten plataforma": es que el MCP
da **catálogo + stock + GTIN en un solo endpoint paginado**, que es más de lo que
dan `woo_family` y `shopify_family`.

## 5. Para el agente de artesanos — el MCP es de la PLATAFORMA

`mgmimportaciones.cl`, `maderagarage.cl` y `arte-insumos.cl` son Jumpseller y
**no las medí** (son de tu lane). Lo que te sirve de acá, para que no lo midas
dos veces:

- El endpoint es `https://<host>/api/mcp`, JSON-RPC 2.0, **sin credenciales**.
- **Probá con `www.`**: dos de mis tres daban 301 sin él.
- `list_products` con `limit=100` y `page=N` recorre el catálogo entero.
- El `robots.txt` del bloque `*` **no declara presupuesto** y `/api/mcp` no está
  prohibido — pero **verificalo en las tuyas**, que es el error que me costó la
  conclusión de ayer.
- **El `barcode` es por tienda, no por plataforma** (89,6% / 73,3% / 0,1%):
  medilo en cada una.
- **Coordinemos quién escribe `jumpseller_family`.** Yo no la escribí todavía;
  si la tomás vos, estas tres de mascotas **sí** son clientes válidas ahora que
  el costo cayó — lo contrario de lo que decía mi documento de ayer.

## 6. Lo que falta antes de escribir el adaptador

Esto contesta las preguntas 1, 2, 3, 4, 6 y 12 de las doce. **Faltan cinco** y
no las medí: orden estable entre requests (p5), fracción real de GTIN sobre más
de una página —el 89,6% es sobre el catálogo completo, así que ésta está, pero
el formato del barcode no está validado como EAN-13—, `price_normal` como señal
(p8), centinelas sobre el catálogo completo (p10, el máximo observado es
$300.000 y no hay repdigits) y **llaves disjuntas** (p11): `list_categories`
existe pero no crucé los SKUs, y en esta vertical el cross-listing por especie ×
tipo × etapa de vida llegó a 4,2×.

La salida probablemente sea la misma que en la 59: **una sola llave por tienda**,
porque `list_products` sin `category` ya devuelve el catálogo completo.
