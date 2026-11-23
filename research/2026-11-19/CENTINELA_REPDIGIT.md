# El centinela repdigit, preparado y sin desplegar — 2026-11-19

Re-medición y código listos en `feat/centinela-repdigit`. **Nada mergeado, nada
desplegado, `vetera` y `bpets` siguen sin conectar.** La decisión es del dueño.

Todo desde la base en solo lectura, el **2026-11-19 entre las 15:30 y las 16:10
UTC**.

---

## 1. La re-medición: el veredicto del 10-nov aguanta, y se reforzó

El número que había tenía nueve días y la base creció. Re-medido con el cast
correcto (`::bigint::text`, el que costó la corrección del 10-nov):

| | 2026-11-10 | **2026-11-19** |
|---|---|---|
| listings activos | 156.195 | **181.155** |
| tiendas activas | 40 | **53** |
| observaciones (60 d) | — | **4.799.787** |
| repdigits de **7+** dígitos en `price_effective` | 0 | **0** |

**El control, ejercitando la misma cadena de casts que la consulta real** —la
lección que esta investigación ya pagó una vez—:

    1111111::numeric(12,2)::bigint::text ~ '^(\d)\1{6,}$'  →  true   (centinela bpets)
    9999999::numeric(12,2)::bigint::text ~ '^(\d)\1{6,}$'  →  true   (centinela vetera)
     999999::numeric(12,2)::bigint::text ~ '^(\d)\1{6,}$'  →  false  (notebook real)
      99999::numeric(12,2)::bigint::text ~ '^(\d)\1{6,}$'  →  false  (celular real)
    1234567::numeric(12,2)::bigint::text ~ '^(\d)\1{6,}$'  →  false  (7 díg, no repdigit)
   19999999::numeric(12,2)::bigint::text ~ '^(\d)\1{6,}$'  →  false  (racha interna)

**El cero que importa no es el cero global, que sería trivial.** De las **172.488
observaciones que sí viven en la zona de 7+ dígitos** —4.119 listings, hasta los
$68.299.000 reales de `kruuse`—, **ninguna es repdigit**.

### Los repdigits que sí existen, y por qué el piso es 7

Todos de 3 a 6 dígitos. Los de ≥$10.000, uno por uno:

    tienda      producto                                  díg  obs  valor
    paris       Celular Blu J5L 1GB/32GB                   6    40  999.999   🔴 centinela
    falabella   Audífonos soundcore Q31i ANC 50H           6     8  999.999   🔴 centinela
    falabella   Galaxy Book6 (14", Core 5) 256 GB          6     4  999.999   🟢 real
    todoclick   Notebook Dell Latitude 7440 i7 16GB        6     4  999.999   🟢 real  ← NUEVO
    paris       Celular BLU J4 1GB/32GB                    5    40   99.999   🟢 real
    falabella   AUDÍFONO TWS ANC + ENC TRAVEL              5     1   99.999   🔴 outlier

🟢 **Y la evidencia a favor del piso de 7 se reforzó**: el 10-nov había **un**
falso positivo legítimo en 6 dígitos (el Galaxy Book6); hoy hay **dos**, porque
apareció el Dell Latitude de `todoclick`. Una guarda de ≥6 dígitos mataría hoy un
listing real más que hace nueve días.

⚠️ Lo que la guarda **no** atrapa, y conviene decirlo: el audífono TWS a $99.999
junto a $28.490 en su propia serie es un centinela y tiene 5 dígitos. Ese caso
solo lo agarra un detector de outlier contra la serie propia — más caro y con
cold-start. No es lo que esta guarda resuelve.

---

## 2. El regex: repdigit **puro**, no racha interna

`^(\d)\1{6,}$` sobre la parte entera. Los dos centinelas reales son puros de
exactamente 7 cifras; aceptar una racha dentro de un número más largo
(`19999999`) agregaría superficie de falso positivo que **nadie midió**. Está
fijado en un test.

---

## 3. 🔴 El hallazgo que cambia el encargo: hoy el techo **no** descarta la
observación, cuesta la llave

El encargo pedía mirar cómo se comporta una violación de `MAX_PLAUSIBLE_CLP` de
punta a punta y replicarlo. Medido, **la respuesta no es la que el encargo
suponía, y no es uniforme**:

- `RawProduct.__post_init__` lanza `ValueError`, y el `RawProduct` se construye
  **dentro del `discover()` del adaptador**.
- `runner._run_category` envuelve el `async for` entero en un `try`: cualquier
  excepción corta la iteración y la corrida termina **`partial`** (si ya vio
  algo) o **`failed`**.
- **Solo `vtex_family` captura ese `ValueError` por producto** (loguea
  `precio_implausible` y sigue). Los otros **23 módulos de `scrapers/stores/`
  construyen `RawProduct` sin protección.**

⇒ Para 23 de 24 adaptadores, **un precio implausible cuesta el resto de la
llave en esa pasada, no una observación.**

### Y eso pega justo donde la guarda hace falta

`vetera` y `bpets` son **Shopify**, no VTEX. Peor: `shopify_family.parse_listing`
construye los `RawProduct` de **toda la página** en una lista antes de emitirlos,
así que un centinela se lleva la página completa de 250 productos y lo que
quedara de la colección.

    vetera.cl    2 productos con $9.999.999   (catálogo 539)
    bpets.cl    12 productos con $1.111.111   (catálogo 1.328, ~6 páginas)

El precedente está **en el mismo archivo**: `GTIN_MAX_CHARS` documenta por qué un
GTIN largo **no** lanza —"es ruido conocido de las tiendas y hacerlo gritar
cuesta la llave entera de esa pasada"— y cita el caso de `unimarc`, ~1.700
observaciones perdidas por pasada. Un centinela de precio es exactamente la misma
clase de cosa: ruido conocido del rubro, no un bug del adaptador.

**Decisión que tomé, y la aviso**: implementé el `raise`, igual que
`MAX_PLAUSIBLE_CLP`, porque es lo que el encargo pidió replicar y porque cumple
lo único que no es negociable —que el centinela **nunca** se persista como
`price_point`, que es donde envenena la baseline—. **No toqué ningún adaptador**:
`shopify_family.py` está fuera del alcance de esta tanda y además es el archivo
que estoy usando en la medición de Lippi.

🔴 **Pero entonces la guarda, sola, no alcanza para conectar `vetera` y
`bpets`.** Quien las conecte tiene que decidir una de estas dos, y es parte de
esa tarea, no de ésta:

1. **Que `shopify_family` capture el `ValueError` por producto**, como ya hace
   `vtex_family`. Es el camino barato y hay precedente idéntico en el repo.
2. Un filtro en el adaptador de esas tiendas antes de construir el `RawProduct`.

Sin una de las dos, conectar `bpets` significa perder páginas enteras de su
catálogo en cada pasada — **silenciosamente**, porque la corrida queda `partial`
y `partial` con items no enciende ninguna alarma.

---

## 4. Lo que quedó escrito

- `scrapers/base.py`: `REPDIGIT_MIN_DIGITOS = 7`, `_REPDIGIT_RE`,
  `es_repdigit_centinela()` y la validación en `RawProduct.__post_init__`, junto
  al techo y con el mismo patrón.
- `tests/test_raw_product_centinela.py`: 12 casos — los dos centinelas reales,
  los cuatro precios legítimos medidos en producción, el 7-dígitos-no-repdigit,
  la racha interna, la rectificadora de `kruuse`, y dos controles (que el piso de
  7 es lo que separa los grupos, y que centinela y techo son guardas distintas).

**Mutación en disco**, las dos direcciones:

    piso a 8  → 5 tests fallan   (los centinelas de 7 dígitos dejan de atraparse)
    piso a 5  → 3 tests fallan   (los dos notebooks y el BLU dejan de pasar)
    piso a 7  → 12 passed

---

## 5. Lo que NO hice, a propósito

- **No mergeé ni desplegué.** Es preparación para una decisión del dueño.
- **No conecté `vetera` ni `bpets`.**
- **No toqué `pricing/detector.py`**: esto es ingesta. Si el centinela llega a
  `price_points`, que el detector lo rechace no limpia nada — regla 4.
- **No toqué `scrapers/http.py` ni `scrapers/stores/shopify_family.py`**, que son
  los de la medición de Lippi en curso.
