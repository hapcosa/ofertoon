# Captura por producto tras el centinela de Falabella — 2026-11-24

**Veredicto a las 14:00 UTC del 24-nov-2026:** corregir **ahora** la construcción
de productos de `falabella_family`, dentro de su parser de listado. No mover el
`try` al runner ni desplegar una captura amplia a ciegas. Después, priorizar
`cencosud_family` por volumen y `shopify_family` antes de conectar `vetera` o
`bpets`; medir de nuevo antes de extenderse a las demás familias. Esta nota es
evaluación: no cambia código ni datos.

## 1. Dónde se puede recuperar la iteración

El nombre vigente de la función del runner es `scrape_target()`
(`scrapers/runner.py`), no `_run_category` como dice el prompt. Su único `try`
rodea `async for product in adapter.discover(category)`. El producto que dispara
la excepción se construye **dentro** de `discover()` o de una función que este
llama. Cuando un generador asíncrono propaga `ValueError`, queda cerrado. Se
comprobó con un generador de tres pasos: después de `yield`, `ValueError`, el
siguiente `anext` dio `StopAsyncIteration`; el tercer producto no se obtuvo.
Mover el `try` para envolver cada `anext` en el runner conservaría los productos
ya recibidos, pero **no reanudaría** el generador. El runner tampoco recibe el
SKU del producto rechazado para decidir si continuar. La vía central exigiría
cambiar el contrato `StoreAdapter` para emitir datos crudos/resultados por ítem,
o mover la construcción de `RawProduct` fuera de los adaptadores. Eso afecta
muchos módulos y al runner compartido con `feat/magento-canario`; no es una
corrección pequeña ni se justifica por estos dos eventos.

`vtex_family.parse_products()` ya usa el lugar correcto: `try/except
ValueError` alrededor de **cada** `RawProduct`, registra tienda, categoría y
SKU, y continúa el bucle. `falabella_family.parse_listing()` también recorre
`results` por ítem, pero hace `products.append(RawProduct(...))` sin esa
protección. El parser construye una lista completa por página (normalmente 48
productos); una excepción pierde esa página y detiene la paginación posterior.
Ya descarta `effective > MAX_PLAUSIBLE_CLP` antes de construir `RawProduct`.
La corrección específica más pequeña sería filtrar
`es_repdigit_centinela(effective)` junto a esa guarda y registrar el SKU;
mantener `RawProduct` como última barrera. Portar el `try/except ValueError`
de VTEX también cabe en ese bucle, pero capturaría además errores de
`price_condition` u otros errores de validación, y podría ocultar una deriva
del parser. El test necesario pone un centinela entre dos productos válidos
de la **misma página** y exige que salga el posterior y se siga paginando.

## 2. Daño observado y frecuencia

En producción, `falabella/cat720161/Smartphones` empezó el 24-nov a las
08:42:38 UTC y terminó `partial`, `items_ok=1510`, con el error de
`falabella/160163816` por `$9.999.999`. Las dos corridas previas dieron 1.713
y 1.749: se perdieron **203–239 observaciones** respecto de ellas (221 contra
su promedio, ~12,8% de esa llave). Lo ya emitido se persistió; el resto de la
llave no se verá hasta otra pasada. El precio centinela no entró en
`price_points`.

La consulta de los **60 días anteriores al 24-nov, 14:00 UTC** recorrió
5.600.457 `price_points`; 183.369 tenían parte entera de 7+ dígitos.
Aplicando el criterio exacto de `RawProduct` —parte entera (`trunc`) repdigit
pura de 7 u 8 cifras, que son las posibles bajo $100 millones— apareció
**una observación almacenada**: `$7.777.777` en el SKU Falabella `160287220`,
notebook MSI Open Box, el 19-nov a las 22:33 UTC. Sus siete observaciones
posteriores fueron de `$1.290.000`. La guarda, si hubiera estado activa,
habría rechazado ese punto y probablemente cortado su llave también. El
registro del 24-nov agrega **un segundo caso conocido**, ahora rechazado por
la guarda. Los dos son de Falabella; no hubo repdigits almacenados de 7+
dígitos de otras tiendas en esa ventana.

Son **dos casos conocidos en 60 días**, no una tasa pronosticable: el precio
rechazado no aparece en `price_points`, y una corrida cortada puede ocultar
otros productos posteriores. El punto antiguo de $7.777.777 **sigue en la
serie histórica**; corregir el parser no lo borra. Su eventual saneamiento de
datos requiere una decisión y una operación separadas.

## 3. Exposición por familia

Medición de solo lectura del 24-nov. Se cuentan las tiendas y llaves activas de
`stores`/`store_categories`. Para "observaciones por pasada" se promedió
`items_ok` de las últimas hasta cuatro corridas `ok`/`partial`, no manuales,
de cada llave durante los últimos siete días, y luego se sumaron esos promedios
por familia. Es una escala de exposición, no un pronóstico de pérdida por
evento. Los adaptadores que heredan de otra familia desde un módulo propio
(`volkanica`, `rockford`, `spacestore`, `asics`, `casaroyal`, `maderagarage`,
`tecnoplaza`) se agruparon con su familia real.

| familia o grupo | tiendas activas | observaciones/pasada aprox. | captura local de `ValueError` |
|---|---:|---:|---|
| Falabella (Falabella, Tottus, Sodimac) | 3 | 23.098 | no; daño observado |
| Cencosud (Jumbo, Santa Isabel) | 2 | 20.442 | no |
| Shopify (incl. Lippi, Petvet, Volkanica, Rockford) | 7 | 11.967 | no |
| Unimarc | 1 | 7.839 | no |
| Magento HTML | 10 | 7.449 | no |
| **VTEX** (incl. Nike, Colloky, Asics, CasaRoyal) | **4** | **7.381** | **sí** |
| Paris | 1 | 4.892 | no |
| Jumpseller | 4 | 4.134 | no |
| WooCommerce | 5 | 2.190 | no |
| Salesforce | 2 | 1.271 | no |
| Otros adaptadores individuales | 14 | 6.631 | no |

Total: 53 tiendas activas, unas 97.294 observaciones/pasada estimadas;
49 tiendas y ~89.913 observaciones/pasada fuera de VTEX. Cencosud es el
riesgo de volumen más cercano a Falabella. Shopify tiene menor volumen,
pero el estudio original encontró 2 SKU con `$9.999.999` en `vetera` y 12
con `$1.111.111` en `bpets`; ambas siguen sin conectar. En Shopify una
excepción dentro de `parse_listing` pierde la página en construcción y el
resto de la colección. La cifra de Shopify omite 25 llaves activas de Lippi
sin corrida `ok`/`partial` en los siete días medidos; la de "otros" incluye
las 15 llaves de SP Digital sin corrida reciente. Los volúmenes son por lo
tanto conservadores para esos grupos.

## 4. Caminos y costo

| camino | trabajo | costo de esperar o riesgo del cambio |
|---|---|---|
| Esperar | Ningún cambio. | Cada nuevo repdigit en Falabella puede truncar la llave; el caso medido dejó 203–239 observaciones sin tomar. La próxima pasada puede recuperar el producto, pero no la observación perdida. |
| Filtrar/capturar en `falabella_family` ahora | Un bucle, log con SKU y test de continuación; sin migración ni runner. | Salva el resto de la página y la paginación. Un `except ValueError` amplio podría ocultar errores ajenos al precio; preferir filtro específico del centinela o captura acotada. |
| Llevar la guarda a todas las familias | Revisar los puntos de construcción por familia y pruebas de continuidad; varios parsers arman listas completas por página. | Mayor superficie y coordinación. Solo Falabella tiene repdigits medidos en producción en estos 60 días; priorizar volumen y evidencia. |
| Cambiar el contrato/runner | Rediseñar lo que `discover()` emite y cómo se valida cada ítem; coordinar con `feat/magento-canario`. | Alto costo y riesgo de regresión; mover solo el `try` al runner no funciona. |

**Orden recomendado:** Falabella de inmediato; después Cencosud por sus
~20.442 observaciones/pasada; Shopify antes de conectar `vetera`/`bpets`
(y antes si aparece un centinela en una tienda Shopify activa). Unimarc y
Magento quedan como siguientes por volumen, sin urgencia demostrada por
repdigits. La decisión se debe revisar con nuevas corridas después del
primer cambio. No se tocó ningún adaptador, `scrapers/runner.py` ni la base.
