# Centinelas de repdigit: el cero era falso, pero la conclusión aguanta

Verificación de la coordinadora, 2026-11-10 17:30 UTC. El agente 3 reportó
**cero repdigits en producción** con tres casos de control. Re-medido, **son 57**
en `price_effective` y **103** en `price_normal`.

Y aun así su titular sobrevive, por una razón distinta de la que dio: **ninguno
llegó al canal.**

## Cómo se produjo el cero — y yo lo reproduje antes de verlo

`price_effective` es **`numeric(12,2)`**, no entero. Entonces:

    price_effective::text            →  '68299000.00'
    '68299000.00' ~ '^([0-9])\1{4,}$'  →  false, SIEMPRE

El regex está anclado en `$` y el `.00` lo rompe. **Ninguna fila podía matchear,
cualquiera fuera el dato.** El cero estaba garantizado por el tipo de la columna.

Mi primer control no lo detectó porque probé el regex contra el **literal**
`'99999999999'`, no contra el texto que produce la columna. Un control que no
ejercita la misma cadena de cast que la consulta real no es un control:

    -- lo que yo hice (inútil)
    SELECT '99999999999' ~ '^([0-9])\1{4,}$';                  -- true, y no prueba nada
    -- lo que había que hacer
    SELECT 1111111::numeric(12,2)::bigint::text ~ '^([0-9])\1{4,}$';   -- true

La consulta correcta usa **`::bigint::text`**.

🔎 Y un dato que salió del control roto: `99999999999::numeric(12,2)` **desborda**
(`numeric field overflow`, el límite es 10^10). El centinela de $99.999.999.999 de
Falabella que motiva `MAX_PLAUSIBLE_CLP` **no es almacenable en esta columna**:
hay dos guardas, no una, y la del tipo nadie la había anotado.

## Los 57, uno por uno — y acá está el problema de la guarda propuesta

Cinco listings, y **no son la misma cosa**:

| tienda | producto | obs | precios | valor | lectura |
|---|---|---|---|---|---|
| falabella | Audífonos soundcore Q31i ANC | 8 | **1** | 999.999 | 🔴 centinela: ese audífono no vale CLP 1M |
| paris | Celular BLU J5L 1GB/32GB | 22 | **1** | 999.999 | 🔴 centinela: gama baja, no vale CLP 1M |
| falabella | AUDÍFONO TWS ANC Travel | 8 | 2 | 28.490 ↔ **99.999** | 🔴 el peor caso: outlier dentro de una serie buena |
| falabella | Galaxy Book6 14" Core 5 256GB | 23 | 5 | 809.990–**999.999** | 🟢 **precio real**: un notebook en ese rango |
| paris | Celular BLU J4 1GB/32GB | 22 | **1** | 99.999 | 🟢 **precio real**: gama baja a CLP 100k |

🔴 **Un detector de repdigit a secas rechazaría los dos últimos, que son precios
legítimos.** En CLP, `99.999` y `999.999` son precios psicológicos corrientes
—"justo por debajo del redondo"— no anomalías. El falso positivo de la regla (a)
no es hipotético: está **medido, y es 2 de 5 listings**.

O sea el discriminante **no es el patrón de dígitos**. Es la plausibilidad contra
la serie del propio SKU o su categoría. El caso del TWS lo muestra: `99.999`
junto a `28.490` en la misma serie es detectable como outlier; `999.999` en un
notebook no lo es por ningún patrón.

## Por qué el bug igual NO está activo

    posts de listings afectados        0
    candidatos evaluados              12
    de ellos aceptados                 0

**Cero publicados y cero aceptados.** El titular del agente 3 era correcto; el
camino para llegar, no. Y la diferencia importa: con el cero falso, la conclusión
"no hay bug" era un accidente del tipo de la columna; con los 57 medidos, es un
hecho sobre el detector, que rechazó los 12 candidatos.

## Lo que sí confirmo del reporte del agente 3

🟢 **El falso positivo del techo por monto está bien medido y es letal.** Los
listings sobre $20M son **todos de `kruuse` y todos reales** —rectificadoras
Metallkraft, generadores diésel Unicraft— y el de **$68.299.000 se repite 77
pasadas con el mismo valor** desde el 26-sep. Un centinela no sobrevive así.
Cualquier techo por debajo de $68,3M corta productos reales.

🟢 **Y su observación de que el centinela envenena la baseline y no la
observación** es la que manda: si entra, rechazarlo después no limpia
`price_points`. Por eso se resuelve **antes** de conectar `vetera` ($9.999.999) y
`bpets` ($1.111.111), no después.

## La propuesta, corregida

La (a) del agente 3 —repdigit ahora— **no se puede aplicar tal cual**: tiene 2
falsos positivos medidos de 5 casos. Lo que queda, para que el dueño decida:

1. **Repdigit acotado por magnitud.** Los repdigits problemáticos de las dos
   tiendas nuevas son de **7 dígitos** ($9.999.999, $1.111.111); los legítimos
   medidos son de **5 y 6** ($99.999, $999.999). Un repdigit de ≥7 dígitos no es
   un precio psicológico de ningún retail chileno. **Falso positivo medido en
   producción: cero** — ninguno de los 57 tiene 7 dígitos.
2. **Outlier contra la serie propia**, que es lo único que atrapa el caso del TWS
   ($99.999 junto a $28.490). Más caro y con cold-start propio: un SKU nuevo no
   tiene serie contra la que ser outlier.
3. **Techo por tienda**, descartado por ahora: `kruuse` lo vuelve inaplicable
   global y por tienda es una tabla que hay que mantener.

**Ninguna se escribe hasta que el dueño elija**, y `scrapers/base.py` es decisión
de producto. Lo que cambió con esta medición es que la (1) ahora tiene un número
que la vuelve tomable: **cero falsos positivos sobre 156.195 listings**.

## La regla de método, otra vez

Un cero es el resultado más fácil de producir por accidente. **El control tiene
que ejercitar la misma cadena de transformación que la consulta real** — probar
el regex contra un literal cuando la consulta lo aplica sobre `numeric::text` es
verificar otra cosa. Lo pagué yo primero y por eso lo vi.
