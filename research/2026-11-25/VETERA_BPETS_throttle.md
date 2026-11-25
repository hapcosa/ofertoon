# Vetera y B Pets: el throttle que la investigación del 9-nov no vio

Medido el **2026-11-25 entre las 14:30 y las 16:25 UTC**, desde la IP de
producción (`190.95.82.113`, que es la misma máquina donde corre
`ofertascl-scraper`), con `DEFAULT_USER_AGENT` y sin navegador. Las dos tiendas
quedan **conectadas** por la migración 80 con la configuración que esta medición
obliga; este documento es la evidencia de por qué esa configuración y qué queda
sin resolver.

---

## 1. El veredicto del 9-nov no se reproduce

`INVESTIGACION_mascotas.md` midió **dos recorridos completos de cada tienda sin
un solo error** (539/539 y 1.000/1.000, cobertura 1,000). Dieciséis días después,
sobre la misma ruta y con los mismos headers:

```
/collections/all/products.json?limit=250&page=N

  0,5 rps (default de la familia, 2 s)   p1 200   p2 429  Retry-After: 60
  1 página / 10 s                        p1 200   p2 429
  1 página / 20 s                        p1 429
  1 página / 60 s  (vetera)              p1 200   p2 200   p3 429 ×3 (120 s entre intentos)
  1 página / 60 s  (bpets)               p1 200   p2 200   p3 200   p4 429 ×3
```

El `429` no es un rechazo de borde ni un UA-sniffing: viene con
**`Retry-After: 60`**, o sea es la tienda pidiendo que esperemos. Y **no depende
del espaciado**: con 20 s entre páginas falló la primera, y con 60 s pasaron dos
o tres. Lo que se comporta como un presupuesto es la **cantidad de requests a esa
ruta en una ventana larga**, no la tasa instantánea.

**El throttle es de la ruta, no del host.** Con `page=3` de `vetera` en 429, en la
misma ventana y 90 s de diferencia:

```
/search/suggest.json?q=samylin                     200
/products/vetplus-samylin-medium-breed-tabs.json   200
/products/vetplus-samylin-small-breed-tabs.json    200
/collections/all/products.json?...&page=3          429  429  429
```

🔴 **Aviso de honestidad sobre esta medición**: parte del throttle lo causó la
propia sonda. Entre las 14:30 y las 15:10 le pegué unas diez veces a cada tienda
—`robots.txt`, `collections.json`, recorridos, aislamiento de UA— y el 429
apareció después de eso. No puedo separar "la tienda apretó en 16 días" de "nos
pusimos en la lista por sondear de más". Lo que sí es cierto **cualquiera sea la
causa**: a 0,5 rps la página 2 es 429, y eso es el default de la familia.

## 2. Qué headers pasan, medido aislando la variable

Tres intentos de cada juego, 25 s entre uno y otro, sobre `page=2`:

```
                      vetera   bpets
DEFAULT_USER_AGENT      200     200     ← el UA con `(+ofertascl-bot)` pasa
BROWSER_USER_AGENT      200     429
BROWSER_HEADERS         403     403     ← el juego completo de navegador NO pasa
```

Es el patrón de PetVet y de Lippi, y el **opuesto** al de Prat: acá ponerles
`_headers` traería el 403. Las dos clases nuevas heredan `_headers = None` a
propósito.

## 3. La configuración que sale de ahí

| | valor | por qué |
|---|---|---|
| `rate_limit_rps` | **1/60** | una página por minuto, que es exactamente el `Retry-After` que pide la tienda |
| `skip_retry_on_429` | **False (el default)** | la medición lo pide —el backoff de 1+2+4 s no le gana a una ventana de 60 s, solo gasta requests adentro de ella— pero **prenderlo es decisión del dueño** y hay un test que lo fija en Lippi y nadie más. Ver abajo |
| `_headers` | **None** | `BROWSER_HEADERS` da 403 |
| `store_key` | **`all`** | una llave por tienda, mínimo de requests, trivialmente disjunta |

🔴 **Acá me frenó un test del propio repo, y tenía razón.** Lo había prendido en
las dos clases; `test_solo_lippi_lo_tiene_prendido` falló, y su docstring dice
exactamente por qué: *"prenderlo es una decisión de producto —cambia cuántos
requests recibe una tienda— así que se mide, se reporta y la toma él"*, con
`rockford` y `prat` como precedente de tiendas con 429 a las que igual no se les
prendió. Lo dejé en el default y lo reporto. El costo de tenerlo apagado está
acotado: **3 requests extra por llave y por pasada, una sola vez**, porque el
primer 429 corta la llave. Prenderlo son dos líneas más el conjunto esperado de
ese test.

El runner es secuencial, así que el costo es reloj de pasada: **~3 min `vetera`
(3 páginas) y ~6 min `bpets` (6)**. Son las dos llaves más lentas del sistema.
Contra los 99-168 min que ya dura la pasada, entra.

⚠️ La columna `stores.rate_limit_rps` **no gobierna nada** —`db.py` la lee,
`runner.group_targets` la carga y nadie la aplica; el rps efectivo es el atributo
de clase— y además es `numeric(4,2)`, así que 0,0167 ni se puede representar. Se
deja en `0.02` para que no mienta con el 0.5 del default.

## 4. Lo que esto deja sin resolver

**No está garantizado el catálogo completo.** Hoy entraron 500 de 539 (`vetera`)
y 750 de 1.328 (`bpets`). Se conecta igual, y el motivo es que **lo que se pierde
es la cola, no la serie**: el orden es estable (cobertura 1,000 en dos recorridos
el 9-nov, y los 750 de hoy son 750 ids únicos sin repetición entre páginas), así
que las primeras N fichas son las mismas en cada pasada y acumulan baseline
normalmente. Un SKU que aparece de forma intermitente nunca llega a `MIN_DAYS`;
uno que aparece siempre, sí.

**Qué mirar en la primera pasada real**, que es lo que contesta esto de verdad y
ninguna sonda puede:

```sql
SELECT store_key, status, items_ok, error, started_at
  FROM scrape_runs sr JOIN stores s ON s.id = sr.store_id
 WHERE s.slug IN ('vetera','bpets') ORDER BY started_at DESC LIMIT 10;
```

- `status = ok` con ~539 y ~1.328 items → el throttle de hoy era nuestro y una
  página por minuto alcanza.
- `partial` con 500/750 → el presupuesto es real y hay que decidir: aceptar la
  tajada, o bajar más el rps (no hay evidencia de que ayude), o pedir un feed.
- `failed` sin items → algo más está roto, porque un 429 a mitad de camino tiene
  que dar `partial`: `scrape_target` escribe el buffer pendiente incluso cuando
  el adaptador revienta, así que **lo ya leído no se pierde** (es el precedente
  de Nike del 12-oct, siete de sus diez corridas fallidas habían persistido
  entre 50 y 800 observaciones).

## 5. Los centinelas, confirmados hoy con dato propio

| tienda | precio | productos | detalle |
|---|---|---|---|
| `vetera` | **$9.999.999** | VETPLUS SAMYLIN **MEDIUM, SMALL y LARGE** | el informe del 19-nov contaba dos; el buscador de la tienda devuelve **tres** |
| `bpets` | **$1.111.111** | `Coatex 60 Cápsulas`, `Cystaid 30 Cápsulas` | VetPlus las dos, `available: true`, y con `compare_at_price` **$24.750** y **$19.990** |

Ese `compare_at_price` es la prueba de qué es el centinela: el producto vale
$24.750 y el comerciante escribió $1.111.111 en el campo del precio para decir
"consultá". Los otros 10 que el 19-nov contó en `bpets` están en las 578 fichas
que el throttle no dejó leer.

Los filtra `shopify_family.parse_listing` desde `266a060`. **Sin ese fix, cada
uno de estos SKU se llevaba su página de 250 productos y el resto de la
colección, en silencio** — la corrida queda `partial` con items y `partial` con
items no enciende ninguna alarma.

## 6. Dos hallazgos laterales que valen para la familia entera

1. 🔴 **El endpoint de ficha SÍ trae `barcode`.** `/products/<handle>.json` del
   Samylin devuelve `barcode: 5031812507062`, y el listado del que vive el
   adaptador no lo trae nunca (0 de 1.629 variantes medidas hoy). O sea el GTIN
   de esta familia **existe y es alcanzable**, a un request por producto: 539
   requests para `vetera`. No es viable con este throttle y no se implementó,
   pero el "Shopify no expone barcode" del docstring del módulo es exacto solo
   para el listado.
2. **El mismo producto está en varias tiendas y el sistema no lo va a agrupar.**
   Por título exacto, `vetera` comparte 24 fichas con `petvet` y 16 con
   `biopetshop`; `bpets` 13 con `petvet`; `vetera` y `bpets` 11 entre sí. Cero
   `store_sku` en común (cada tienda vive en su espacio de ids) y ninguna aporta
   GTIN, así que `catalog/identity.py` las deja separadas —que es lo correcto
   para el detector, cada tienda con su baseline— y el efecto visible es que el
   canal puede publicar el mismo producto desde dos tiendas. No es nuevo:
   `petvet` y `biopetshop` ya se solapaban.

## 7. Lo que NO hice

- **No apliqué la migración 80** ni reconstruí la imagen. Está escrita y probada
  contra una base descartable (`ofertas_mig80`, secuencia completa 01→80, más dos
  reejecuciones para verificar idempotencia), nada más.
- **No toqué `telegram_topics` ni `telegram_tier_categories`**: el tema
  `mascotas` ya existe con su `message_thread_id`.
- **No reabrí la decisión de los fármacos veterinarios** (ya tomada, 2026-11-10).
- **No decidí lo de los servicios veterinarios de `bpets`** —21 fichas de
  consultas, exámenes y ecografías con precio real— porque es una decisión de
  producto. Queda en el §5 de la migración.
- **No toqué `scrapers/runner.py`**, nada de Líder, ni `price_points`.
