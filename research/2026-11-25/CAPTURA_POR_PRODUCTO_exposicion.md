# Captura por producto: qué queda expuesto después de las tres familias

Medido el **2026-11-25 a las 17:10 UTC** contra producción. Cierra la promesa que
dejó abierta `research/2026-11-24/CAPTURA_POR_PRODUCTO.md` —*"medir de nuevo antes
de extenderse a las demás familias"*— y es la evidencia de la **decisión abierta
7** del traspaso de coordinación. **No cambia código.**

Con `falabella_family` (`f42e307`), `cencosud_family` (`2562666`) y
`shopify_family` (`266a060`) ya en `main`, lo protegido pasó a ser mayoría del
volumen. Lo que sigue dice **cuánto queda, dónde, y cuál es el orden** si se
decide seguir.

---

## 1. Quién está protegido, medido sobre el AST y no con grep

Dos mecanismos distintos cuentan como protección, y conviene no confundirlos:

- **captura por item**: un `try/except ValueError` alrededor de la construcción
  de cada `RawProduct` (lo que hace `vtex_family` desde antes, y `lider` desde su
  llamador).
- **filtro previo**: descartar el precio imposible **antes** de construir el
  `RawProduct` (lo que hacen ahora las tres familias nuevas).

| | adaptadores |
|---|---|
| captura por item | `vtex_family`, `lider` |
| filtro de techo **y** de repdigit | `falabella_family`, `cencosud_family`, `shopify_family` |
| filtro de techo **sin** repdigit (8) | `easy`, `kruuse`, `magento_html`, `nomades`, `paris`, `pcfactory`, `spdigital`, `woo_family` |
| 🔴 **ninguna guarda de precio** (10) | `alltec`, `bip`, `hites`, `jumpseller_family`, `myshop`, `pc_express`, `ripley`, `salesforce_family`, `todoclick`, `unimarc` |

⚠️ **Dos correcciones a lo que un grep diría**, y las dos importan:

1. **`ferretek` NO está protegido.** Tiene un `except ValueError`, pero envuelve
   un parser de fechas (`_parse_magento_date`), no la construcción del producto.
   Un grep de `except ValueError` lo cuenta como protegido y es falso.
2. **`lider` SÍ lo está**, y no se ve en su `parse`: el `try/except ValueError`
   está en el llamador, alrededor de `product_from_page(...)`. Además Líder pide
   **una ficha por request**, así que ahí un precio imposible cuesta un producto
   y no una página — es el único adaptador del sistema donde el modo de falla
   original nunca existió.

El recuento honesto queda en **5 de 24 adaptadores protegidos**, no 4.

## 2. Cuánto volumen queda expuesto

Promedio de `items_ok` de las últimas 4 corridas `ok`/`partial` no manuales de
cada llave en 7 días, sumado por módulo de adaptador:

```
modulo                 prot  tiendas  obs/pasada  obs 7+díg(60d)  repdigit  max $
falabella_family         sí        3      23.076          61.657         1   12.739.990
cencosud_family          sí        2      20.406               0         0      308.990
unimarc                   🔴       1       7.844               0         0      289.990
magento_html              🔴      10       7.395           4.354         0   10.990.000
shopify_family           sí        4       6.672             263         0    2.908.341
vtex_family              sí        2       6.238               0         0      449.990
paris                     🔴       1       4.871          40.194         0   11.000.000
jumpseller_family         🔴       3       4.016               0         0      300.000
woo_family                🔴       4       1.976             720         0    1.969.990
easy                      🔴       1       1.739           2.641         0   10.000.000
ferretek                  🔴       1       1.615           3.338         0    3.004.750
todoclick                 🔴       1         737           6.032         0    6.932.990
pcfactory                 🔴       1         604          13.318         0   15.194.990
kruuse                    🔴       1         501          45.670         0   68.299.000
pc_express                🔴       1         468           2.649         0   10.908.500
```

(la tabla completa son 32 módulos; se recortó a los de >400 obs/pasada más los
que tienen presencia en la zona de 7 dígitos)

**39.631 de 96.337 observaciones por pasada siguen sin protección: el 41%.** Las
tres familias nuevas más VTEX y Líder cubren el 59%.

## 3. El dato que ordena la lista, y no es el volumen

Un repdigit de 7+ dígitos solo puede existir donde los precios **llegan** a siete
dígitos. Cruzando las dos columnas aparece algo que el volumen solo no muestra:

**🔴 `unimarc` es el primero por volumen entre los expuestos (7.844 obs/pasada) y
el último por riesgo: cero observaciones de 7+ dígitos en 60 días, máximo
$289.990.** Un supermercado no puede producir un centinela de siete cifras
iguales. Ordenar por volumen lo habría puesto primero y habría sido trabajo
tirado — es el mismo error que ordenar `cencosud_family` por volumen (y de hecho
Cencosud resultó ser hardening preventivo por exactamente este motivo).

Nueve de los expuestos están en esa situación —cero presencia en la zona—:
`asics`, `jumpseller_family`, `maderagarage`, `rockford`, `salesforce_family`,
`spacestore`, `tecnoplaza`, `unimarc`, `volkanica`.

**El orden por riesgo real** (volumen × presencia en la zona, y cuánto cuesta el
cambio):

| # | módulo | obs/pasada | obs 7+díg | costo |
|---|---|---:|---:|---|
| 1 | **`paris`** | 4.871 | 40.194 | una línea: ya filtra el techo |
| 2 | **`magento_html`** | 7.395 | 4.354 | una línea que cubre **10 tiendas** |
| 3 | `easy` | 1.739 | 2.641 | una línea |
| 4 | `ferretek` | 1.615 | 3.338 | guarda nueva: no filtra nada hoy |
| 5 | `woo_family` | 1.976 | 720 | una línea, 4 tiendas |
| 6 | `todoclick`, `pcfactory`, `pc_express` | 604-737 | 2.649-13.318 | las tres sin guarda previa |
| — | `kruuse` | 501 | **45.670** | poco volumen, pero es el que más vive en la zona: su catálogo son rectificadoras de $68M |

## 4. La frecuencia sigue siendo bajísima, y eso también es el resultado

**En 60 días, el sistema entero tiene UN repdigit de 7+ dígitos almacenado**: el
de `falabella/160287220` del 19-nov ($7.777.777), ya cubierto. Los de
`vetera`/`bpets` no cuentan todavía porque las tiendas no están conectadas.

Así que extender el filtro a los 19 adaptadores restantes **no está respaldado
por una tasa de incidentes**: está respaldado por el costo asimétrico (un SKU
cuesta una página y la cola de la llave) y por el precedente de que, cuando pasa,
es silencioso —la corrida queda `partial` con items y `partial` con items no
enciende ninguna alarma—.

🔴 **Y hay un riesgo más grande que el repdigit en los 10 que no filtran nada**:
esos no filtran **tampoco el techo** (`MAX_PLAUSIBLE_CLP`), que es la guarda con
un incidente real y repetido —los $99.999.999.999 de Falabella—. Para ellos
cualquiera de las dos guardas se lleva la página. De ese grupo, los que además
tienen precios en la zona alta son `pc_express` ($10,9 M), `myshop` ($10,1 M),
`todoclick` ($6,9 M), `bip` ($4,8 M), `ripley` ($4,2 M), `alltec` y `hites`.
Ninguno llega al techo con precios reales, así que lo que los expone es un
centinela de la tienda, no un precio caro.

## 5. Lo que recomiendo, y lo que no decido

**Recomiendo**: `paris` y `magento_html` (una línea cada uno, 12.266 obs/pasada y
10 tiendas entre los dos), y después parar y volver a medir. El resto no tiene
evidencia que lo justifique hoy.

**No decido**: si se hace. No hay incidente medido fuera de Falabella, y el
traspaso de coordinación lo deja explícitamente como decisión abierta. Lo que
esta medición agrega es que **la lista tiene un orden con evidencia** y que el
orden no es el del volumen.

## 6. Lo que NO hice

- **No toqué ningún adaptador** ni `scrapers/runner.py`.
- **No apliqué ni desplegué nada.**
- No toqué `price_points` ni ningún dato histórico.
