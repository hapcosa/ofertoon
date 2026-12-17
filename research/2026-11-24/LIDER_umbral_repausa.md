# Líder: el umbral de re-pausa era "cero" y tenía que ser un rendimiento — 2026-11-24

Fix escrito, **no desplegado**. Nada aplicado, ningún `UPDATE` en producción.

---

## 1. Qué pasó, medido en producción

El sondeo de la vía 5 funcionó: el **24-nov de madrugada** encontró una ficha
real con precio en `limpieza-de-ropa` y reactivó la llave sola, como estaba
diseñado. El problema vino después.

La pasada completa que siguió recorrió las **1.630 URLs** y trajo **1 ítem**:

    ok=1  muro=1629

Y como la condición de re-pausa era `not found` —exactamente cero—, **la llave
se quedó activa**. Verificado hoy antes de tocar nada: `store_categories` tiene
las cuatro llaves de Líder en `is_active = true`, o sea nadie la volvió a pausar
a mano y el problema está vivo.

Con ese criterio, `limpieza-de-ropa` seguiría pagando los **~27 min por pasada**
indefinidamente mientras encontrara **una sola** ficha. Que es exactamente lo que
`aceites-y-condimentos` demuestra que puede pasar: nunca da cero.

🔴 **El ahorro entero de la vía 5 se perdía por un hit aislado.** Y no por un
error de implementación: por el criterio, que yo mismo había declarado en
`LIDER_sondeo_estado.md` como *"cero es el umbral explícito de reentrada"*.

---

## 2. El criterio nuevo, y por qué el número es ése

**Re-pausar si el recorrido completo rinde menos de `PROBE_MIN_YIELD = 0,05`**
(5% de las URLs recorridas).

Separa dos cosas que están **medidas**, no estimadas:

    aceites-y-condimentos   259-284 de 1.013 URLs   25,6-28%   pasada a pasada, 2 semanas
    limpieza-de-ropa 24-nov       1 de 1.630 URLs      0,06%   el hit aislado

El 5% deja **5× de margen** contra el rendimiento sostenido de `aceites` —si
limpieza se recupera de verdad se queda activa con holgura— y **80×** contra el
hit medido.

Y en costo por ficha, que es lo que la vía 5 vino a controlar:

    1 ficha de 1.630      →  ~27 min por ficha
    82 fichas (el 5%)     →  ~20 s por ficha
    aceites (264 de 1013) →   ~8 s por ficha

Al piso, limpieza cuesta ~2,5× lo que cuesta `aceites` por ficha. Por debajo, el
costo se va a órdenes de magnitud.

### Por qué el porcentaje y no "dos pasadas consecutivas"

Las dos opciones servían. Elegí el porcentaje porque **no necesita estado
nuevo**: se calcula con `found` y `len(urls)`, que ya están en la mano al final
del recorrido. Exigir dos pasadas consecutivas obliga a recordar cuántas hubo
—otra columna en `lider_probe_state` o un campo más— y eso es superficie y
posiblemente otra migración, para resolver el mismo caso.

⚠️ **Lo que el porcentaje no cubre, y conviene saberlo**: una llave que se
estabilice justo por encima del piso (digamos 6-8% sostenido) se queda activa
pagando los 27 min. Si eso aparece, el criterio a agregar es el de las dos
pasadas, no un piso más alto —subirlo arriesga pausar una recuperación real—. No
lo implemento ahora porque no hay ningún caso medido así.

---

## 3. El cambio

`scrapers/stores/lider.py`:

```python
-        if category.store_key == PROBE_KEY and not found and self._probe is not None:
-            await self._probe.pause_after_zero()
+        if category.store_key == PROBE_KEY and self._probe is not None:
+            rendimiento = found / len(urls) if urls else 0.0
+            if rendimiento < PROBE_MIN_YIELD:
+                await self._probe.pause_after_low_yield()
```

Tres detalles que se mantienen a propósito:

- **`pause_after_zero` pasó a llamarse `pause_after_low_yield`.** El nombre viejo
  mentiría: ya no pausa por cero.
- **Un error que corta el recorrido sigue dejando la llave activa**, porque el
  `if` vive después del loop. Era así antes y no cambia.
- **Sin URLs cuenta como cero y no divide** — `len(urls) == 0` no puede tirar un
  `ZeroDivisionError` en medio de una pasada.

El sondeo de 100 URLs rotativas y la definición de "señal" (una ficha `Product`
con precio pagable) **no se tocaron**: funcionaron bien y no eran el problema.

---

## 4. Los tests, y el control

Nuevo `test_el_recorrido_completo_se_queda_activo_solo_si_rinde`, parametrizado
sobre el total real de 1.630 URLs:

    fichas   %        esperado        caso
         1   0,06%    re-pausa        el caso real del 24-nov (ok=1 muro=1629)
         0   0%       re-pausa        cero, que ya pausaba y tiene que seguir
        81   4,97%    re-pausa        justo debajo del piso
        82   5,03%    queda activa    justo encima del piso
       424   26%      queda activa    el rendimiento sostenido de aceites

🔴 **Y hay que decir esto: el test que ya existía fijaba el comportamiento
buggeado.** `test_sondeo_rotativo_solo_ficha_con_precio_restaura_llave` hacía 1
ficha de 205 URLs (0,49%) y afirmaba `state.pauses == 0` — el caso de producción
en miniatura, codificado como correcto. Ese assert pasó a `== 1`.

**Mutación en disco, las dos direcciones:**

    volver a `not found` (el criterio viejo)   → 3 tests fallan, incluido el caso real
    subir el piso a 50%                        → 2 fallan (82 y 424 dejarían de quedarse activas)
    piso en 5%                                 → 25 passed

El primer mutante es el control que el encargo pedía: el criterio viejo **falla**
el test nuevo.

⚠️ **Un detalle del test que costó un intento**: el adaptador exige que
`product.sku` coincida con el SKU de la URL del sitemap, así que repetir una
misma ficha en N URLs sintéticas muere con `"SKU de ficha no coincide"`. El
fixture ahora reetiqueta el `sku` por URL. Mi primera versión no lo hacía y
fallaban 4 de 5 casos — el test estaba mal, no el fix.

---

## 5. Lo que falta, y no es mío

**Esto no está desplegado.** El cambio es solo código y tests; `limpieza-de-ropa`
sigue `is_active = true` en producción con el criterio viejo corriendo. Hasta que
se reconstruya la imagen, cada pasada sigue gastando los ~27 min.

No hace falta migración: el umbral es código.
