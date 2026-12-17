# Centinelas por debajo del techo: medido en producción, y qué guarda propongo

Medido el **2026-11-10** contra producción en **solo lectura**. Escala real
re-medida al empezar: **40 tiendas** activas (el prompt decía 38), **817** llaves
activas, **156.195** listings activos.

---

## 0. El resultado, primero

> 🔴 **CORREGIDO EL 2026-11-10: mi cero era FALSO, y por el tipo de una columna.**
> `price_points.price_effective` es **`numeric(12,2)`**, así que
> `price_effective::text` produce `'68299000.00'` — y mi regex anclado en `$` no
> podía matchear **ninguna** fila, cualquiera fuese el dato. El cero estaba
> garantizado por el cast, no medido. Con `::bigint::text` hay **57 en
> `price_effective` y 103 en `price_normal`**.
>
> **Y mi caso de control no lo atrapó porque probé el regex contra el literal
> `'99999999999'`, no contra el texto que produce la columna.** La lección es más
> fina que "poné un control": **un control tiene que ejercitar la misma cadena de
> casts que la consulta real**, o valida otra cosa. Me la anoto.
>
> 🟢 Lo que **sobrevive**: de los 5 listings afectados, **0 publicados y 0
> aceptados** de 12 candidatos evaluados — el bug no está activo. Pero con el cero
> falso eso era un accidente del tipo de columna; con los 57 medidos es un hecho
> sobre el detector.
>
> 🔴 **Y tumba mi propuesta (a) tal como la escribí**: `99.999` y `999.999` son
> precios psicológicos corrientes en CLP, y **`$999.999` es real en un Galaxy
> Book6 y centinela en un soundcore Q31i** — mismo número, ninguna regla de
> patrón los separa. Un repdigit a secas rechaza 2 de 5 listings, los dos
> legítimos. Lo que queda en pie es el umbral: **≥7 dígitos**, donde el falso
> positivo medido sí es cero porque los 57 de producción son de 5 o 6.
>
> Detalle en
> [`CENTINELAS_correccion.md`](CENTINELAS_correccion.md). Todo lo que sigue abajo
> se escribió con el cero falso: **el §1 y el §3 están mal**; el §2 (el falso
> positivo del techo, medido sobre `kruuse`) y el §4-§5 siguen válidos.

### ~~No hay ni un centinela en producción~~ (falso, ver arriba)

~~Cero precios repdigit en los 60 días de la ventana de baseline, en **cualquier**
magnitud, y cero en los 774 posts publicados.~~

⇒ **Esto es prevención, no un incendio.** Mi hallazgo del 9-nov (`vetera.cl`
$9.999.999 y `bpets.cl` $1.111.111) sigue siendo real, pero esas dos tiendas
**no están conectadas** — y por eso vale la pena resolverlo *antes* de
conectarlas, que es cuando sale barato.

---

## 1. Lo que medí, con su caso de control

```sql
-- repdigit = todos los dígitos iguales: 1111111, 9999999, 99999999999…
WHERE price_effective::text ~ '^(.)\1*$'
```

| medición | resultado |
|---|---|
| repdigits en `price_points`, 60 días, **cualquier** precio | **0 observaciones, 0 listings** |
| repdigits en los precios de `deal_posts` publicados | **0** |
| **control** — posts totales, para que el 0 signifique algo | **774 posts**, 721 listings |
| **control** — cobertura de la consulta sobre $500k | **392.331 observaciones**, 9.021 listings |
| **control** — el regex contra valores conocidos | detecta `1111111`, `9999999`, `99999999999`, `999999`, `111111`; **no** detecta `1234567`, `43990`, `140680` |

El control del regex no es decorativo: mi primera consulta devolvió vacío y un
vacío se lee igual que "la consulta está mal escrita". Verifiqué que **detecta el
centinela real de Falabella** (`99999999999`) antes de creerle al cero.

## 2. 🔴 El falso positivo de un techo más bajo: lo mata

El prompt pedía medir el falso positivo **antes** de proponer. Acá está, y
descarta la opción del techo:

| tramo | observaciones | listings | tiendas |
|---|---|---|---|
| $1-2M | 87.116 | 2.471 | 22 |
| $2-5M | 49.373 | 1.078 | 16 |
| $5-10M | 8.961 | 167 | 9 |
| $10-20M | 3.439 | 57 | 8 |
| ≥ $20M | 1.394 | **20** | **1** |

Los 20 listings de arriba de $20M son **todos de `kruuse`** y **todos reales**:

```
$68.299.000  Rectificadora plana de precisión Metallkraft FSM 4080 PRO   (76 pasadas)
$57.499.000  Sierra de cinta horizontal para metal Metallkraft HMBS 440  (76 pasadas)
$46.399.000  Sierra huincha horizontal Metallkraft HMBS 440              (76 pasadas)
$39.499.000  Sierra escuadradora Holzkraft CASADEI XENIA 70/32 A         (34 pasadas)
$37.099.000  Generador eléctrico diésel sincrónico Unicraft PG-D 1380 T  (76 pasadas)
```

`kruuse` vende **maquinaria industrial**, y la prueba de que no son placeholders
es que **se repiten 76 veces** —una por pasada durante 38 días— con el mismo
valor. Un centinela no es estable: es el valor que aparece cuando no hay precio.

⇒ **Cualquier techo global por debajo de $68,3M corta productos reales.** Y un
techo **por categoría interna** tampoco sirve para el caso que importa: los $68M
reales viven en `ferre-herramientas`, y los centinelas de VetPlus vivirían en
`mascotas` — pero el techo tendría que ser *por tienda*, porque dentro de
`mascotas` convivirían `petvet` (máx $140.680) y `vetera` ($9.999.999).

## 3. El falso positivo del detector de repdigit: **cero medido**

Sobre 60 días, 40 tiendas, 156.195 listings y todo el rango de precios: **ni un
solo precio legítimo del sistema es repdigit**. Los precios reales de este
catálogo terminan en `990`, `890`, `680`, `000` — nunca en siete dígitos
iguales.

⚠️ **Cero observado no es cero garantizado**, y conviene decirlo: un precio de
$11.111 o $1.111 es concebible. Por eso el umbral de dígitos importa — con
**≥6 dígitos** (o sea desde $111.111) el detector no toca la zona donde viven los
precios chicos, y ahí el cero medido es el cero de 392.331 observaciones.

## 4. Las dos opciones, con lo que cuesta cada una

**No escribo ninguna**: es una decisión de producto y `scrapers/base.py` además
no es mi archivo.

### (a) Detector de repdigit — el que los números favorecen

Rechazar un `price_effective` cuyo texto sean ≥6 dígitos todos iguales.

- **Falso positivo medido: 0** sobre 392.331 observaciones de $500k arriba y 0
  en todo el rango.
- **Atrapa los dos casos conocidos**: $9.999.999 y $1.111.111.
- Barato: una condición junto al techo que ya existe.
- ⚠️ **No atrapa los centinelas que no son repdigit.** Un comerciante que ponga
  $1.234.567 o $9.000.000 pasa igual. O sea reduce el riesgo, no lo cierra.

### (b) Techo por tienda

Un `max_plausible_clp` por fila de `stores`, con default al global.

- **Cierra el caso de verdad**: `vetera` con techo $200.000 rechaza su
  $9.999.999 sea repdigit o no.
- ⚠️ Pero **hay que elegir 40 números** y cada uno es una decisión con falso
  positivo propio: el de `kruuse` tendría que ser ≥$68,3M y el de `petvet`
  podría ser $200.000 — y el día que `petvet` liste un producto caro de verdad,
  el techo lo come en silencio.
- Es más superficie: columna, migración, y el adaptador tiene que leerla.

### Lo que yo haría, y por qué

**(a) ahora y (b) solo si aparece un centinela que (a) no atrape.** El falso
positivo de (a) está medido en cero y su costo es una condición; (b) pide 40
decisiones de producto para un problema que hoy tiene cero casos en producción.
Y el orden importa: (a) se puede poner antes de conectar `vetera` y `bpets`, que
es el momento en que el riesgo pasa de teórico a real.

⚠️ Y una cosa que ninguna de las dos arregla: **el centinela envenena la baseline
del SKU, no la observación**. Si uno entra, rechazarlo después no limpia los
`price_points` ya escritos — hay que borrarlos a mano. Por eso esto se resuelve
antes de conectar, no después.

## 5. De paso: la regla 7 de CLAUDE.md está vencida

La lista de `reject_reason` de la regla 7 dice `out_of_stock`, `history`, `ramp`,
`threshold`, `above_floor`, `cooldown`. Medido en las últimas 12 h, la base tiene
**dos más**:

```
threshold     27.962      refurbished    1.763   ← no está en la regla 7
ramp             752      server_hw         27   ← tampoco
out_of_stock     204      (aceptados)      260
cooldown         156      above_floor        58
```

No lo corrijo yo —CLAUDE.md lo toca la coordinadora— pero lo dejo medido: la
regla dice que esos valores "no se cambian porque rompen la comparabilidad del
histórico", y ya hay dos que el documento no conoce.
