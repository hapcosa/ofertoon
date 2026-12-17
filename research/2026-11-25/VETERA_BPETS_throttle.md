# Vetera y B Pets: el throttle que la investigación del 9-nov no vio

Medido el **2026-11-25 entre las 14:30 y las 17:17 UTC**, desde la IP de
producción (`190.95.82.113`, que es la misma máquina donde corre
`ofertascl-scraper`), con `DEFAULT_USER_AGENT` y sin navegador. Las dos tiendas
quedan **conectadas** por la migración 80 con la configuración que esta medición
obliga; este documento es la evidencia de por qué esa configuración y qué queda
sin resolver.

---

## 1. El veredicto del 9-nov no se reproduce al ritmo de la familia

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

## 1 bis. ✅ Pero en frío entra, y eso cambia la conclusión

Después de **45 minutos sin pedirles nada**, a 1 página / 70 s (17:09-17:17 UTC):

```
vetera   p3 200 (39 items)   →  250+250+39 = 539 de 539   catálogo COMPLETO
bpets    p4 200 (250)  p5 200 (250)  p6 429 →  1.250 de 1.328 = 94%
```

**El throttle no es un techo de dos páginas.** Es real a 0,5 rps —ahí la página 2
falla siempre— pero los 429 de la primera hora los produjo la propia sonda: diez
requests a cada tienda en sesenta minutos. Arrancando en frío y a una página por
minuto, `vetera` **cierra su catálogo** y a `bpets` le falta **una sola página**
de seis.

Lo que esto no contesta, y solo la pasada real puede: el scraper llega a estas
dos llaves **después de recorrer otras 53 tiendas**, no en frío. Si el
presupuesto del borde cuenta por IP y por ventana larga, el estado del sistema
cuando les toca no es el de esta sonda.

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

**`vetera` entra completa; a `bpets` le falta una página de seis.** Y si en una
pasada entra menos, lo que se pierde **es la cola, no la serie**: el orden es
estable (cobertura 1,000 en dos recorridos el 9-nov, y las 539 y 1.250 fichas de
hoy son ids únicos sin una repetición entre páginas), así que las primeras N son
las mismas en cada pasada y acumulan baseline normalmente. Un SKU que aparece de
forma intermitente nunca llega a `MIN_DAYS`; uno que aparece siempre, sí.

**Qué mirar en la primera pasada real**, que es lo que contesta esto de verdad y
ninguna sonda puede:

```sql
SELECT store_key, status, items_ok, error, started_at
  FROM scrape_runs sr JOIN stores s ON s.id = sr.store_id
 WHERE s.slug IN ('vetera','bpets') ORDER BY started_at DESC LIMIT 10;
```

- `status = ok` con ~539 y ~1.328 items → el throttle de hoy era nuestro y una
  página por minuto alcanza, que es lo que la medición en frío sugiere.
- `partial` con bastante menos → el presupuesto es real dentro de una pasada
  completa y hay que decidir: aceptar la tajada, o bajar más el rps (no hay
  evidencia de que ayude: el espaciado no fue la variable que mandó), o pedir un
  feed.
- `failed` sin items → algo más está roto, porque un 429 a mitad de camino tiene
  que dar `partial`: `scrape_target` escribe el buffer pendiente incluso cuando
  el adaptador revienta, así que **lo ya leído no se pierde** (es el precedente
  de Nike del 12-oct, siete de sus diez corridas fallidas habían persistido
  entre 50 y 800 observaciones).

## 4 bis. ✅ Contestado: la primera pasada real, 2026-11-28 03:33 UTC

La migración 80 se aplicó el 25-nov 17:43. ⚠️ **El scraper no se recreó hasta el
28-nov**, así que durante 2 días y medio las dos llaves no produjeron ni una
corrida: `resolve_adapter` falla **antes** de abrir la fila de `scrape_runs`, así
que en la base el síntoma es cero filas —ni una `failed`— y en el log un
`ERROR runner adaptador de bpets no cargó`. Es el §Pasos 1.7 de CLAUDE.md
materializado: silencioso en la base, ruidoso solo en el log.

Con la imagen al día y disparando cada tienda a mano:

```
vetera/mascotas   03:33 → 03:38   500 vistos, 500 observaciones   [partial]
                  p1 200, p2 200, p3 429 (4 intentos)
bpets/mascotas    03:38 → 03:47   900 vistos, 900 observaciones   [partial]
                  p1-p3 200, p4 429 (4 intentos)
```

**Las dos llaves terminan `partial`, y hay que esperar que sigan así.** En
producción entró menos que en mi recorrido en frío de las 17:09 del 25-nov
(vetera 2 páginas contra 3; bpets 3 contra 5), o sea el presupuesto del borde
**es ruidoso**: no hay un número de páginas garantizado. Lo que sí es estable es
que las primeras páginas entran siempre, y son las mismas.

Lo que esto confirma y lo que no:

- ✅ **El filtro de centinelas funciona con dato real de producción.** Los dos
  SKU conocidos de las páginas que sí entraron —`Coatex 60 Cápsulas`
  (`50735003598946`) y `Cystaid 30 Cápsulas` (`46461732356253`)— **no existen
  como listing**, y sus páginas sobrevivieron enteras: bpets escribió 900 filas.
  Cero repdigits de 7+ dígitos en `price_points` de las dos tiendas.
- ✅ Las 1.400 observaciones entraron en `mascotas` con las dos tiendas en
  `publish_enabled = FALSE`. El detector las evaluó y rechazó las 10.204 por
  `history`, que es exactamente lo que corresponde el día uno.
- 🔴 **Evidencia nueva a favor de `skip_retry_on_429`**: cada página que da 429
  consume **4 intentos** (tres del backoff más el que sirve el rate limiter a los
  60 s), y los cuatro fallan. Son 3 requests regalados por llave y por pasada
  contra un borde que ya nos está frenando. Sigue siendo decisión del dueño.
- ❓ **Sin resolver**: si el `partial` permanente de estas dos llaves va a
  ensuciar el aviso post-pasada. El canario estadístico no se queja —el volumen
  es estable pasada a pasada, que es lo que mira—, pero el resumen de
  `failed/partial` las va a nombrar siempre.

## 5. Los centinelas, confirmados hoy con dato propio

Sobre el catálogo completo de `vetera` (539) y el 94% de `bpets` (1.250):

| tienda | precio | productos | detalle |
|---|---|---|---|
| `vetera` | **$9.999.999** | VETPLUS SAMYLIN **MEDIUM, SMALL y LARGE** | el informe del 19-nov contaba dos; son **tres**, los tres `available: true` y sin `compare_at_price` |
| `bpets` | **$1.111.111** | Coatex, Cystaid, **PROMAX ×3, Samylin ×3** | **ocho** de los 12 contados el 19-nov, todos VetPlus y `available: true`, y **los ocho con el precio real en `compare_at_price`** (de $19.990 a $115.368) |

Ese `compare_at_price` es la prueba de qué es el centinela: el Coatex vale
$24.750 y el comerciante escribió $1.111.111 en el campo del precio para decir
"consultá". Los 4 Synoquin que faltan están en las 78 fichas que el throttle no
dejó leer.

⚠️ **Once centinelas conocidos entran con estas dos tiendas**, y lo único que los
para es `266a060`. Es la diferencia con Cencosud, donde la misma guarda es
preventiva: acá el primer día de ingesta ya los trae.

Los filtra `shopify_family.parse_listing` desde `266a060`. **Sin ese fix, cada
uno de estos SKU se llevaba su página de 250 productos y el resto de la
colección, en silencio** — la corrida queda `partial` con items y `partial` con
items no enciende ninguna alarma.

## 6. Tres hallazgos laterales, dos de ellos para la familia entera

1. 🔴 **El endpoint de ficha SÍ trae `barcode`.** `/products/<handle>.json` del
   Samylin devuelve `barcode: 5031812507062`, y el listado del que vive el
   adaptador no lo trae nunca (0 de 1.629 variantes medidas hoy). O sea el GTIN
   de esta familia **existe y es alcanzable**, a un request por producto: 539
   requests para `vetera` — y con este throttle, nueve horas. No es viable con este throttle y no se implementó,
   pero el "Shopify no expone barcode" del docstring del módulo es exacto solo
   para el listado.
2. **27% del catálogo de `vetera` no tiene imagen** (144 de 539), contra 1 de
   1.250 en `bpets`. Degrada el copy, nunca la señal; el producto se emite igual.
3. **El mismo producto está en varias tiendas y el sistema no lo va a agrupar.**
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
