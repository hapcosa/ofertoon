# Las ocho llaves de nieve, re-medidas 21 días después: una se murió

Medido el **2026-12-08 entre las 17:00 y las 17:25 UTC**. Cierra
`PROMPT_AGENTE_2_LLAVES.md` (17-nov) y **no rehace** su trabajo: el informe
`research/2026-11-17/LLAVES_NIEVE_HTTP.md` ya había medido las ocho y concluido,
correctamente para ese día, que ninguna era ruta muerta. Esto es lo que cambió.

---

## 0. La tarea ya estaba hecha, y lo verifiqué antes de tocar nada

El traspaso de coordinación del 25-nov lista "8 llaves de nieve/ski medidas
(18-nov)" entre las decisiones **ya cerradas, no reabrir**. El informe del 17-nov
está completo: las ocho con su HTTP, su conteo de grid y su decisión, con control
de clasificación infantil incluido. La migración 76 que lo acompañaba **está
aplicada** (17-nov 15:14 UTC).

Así que no repetí el método. Lo que hice es lo único que 21 días agregan: **poner
fecha al veredicto** y mirar la serie que entonces no existía.

## 1. 🔴 Lo que cambió: `marmot/ni-os/vestuario-ni-os/ropa-de-ski` da 404

Con el `HttpClient` del proyecto —nunca `curl`—, `max_retries=0`, y el
`rate_limit_rps` y los headers de cada adaptador:

| tienda | llave | 17-nov | **8-dic** | decisión |
|---|---|---:|---:|---|
| marmot | `ni-os/vestuario-ni-os/ropa-de-ski` | 200, grid 0 | **404** | 🔴 **desmapear** |
| marmot | `equipamiento/mochilas/escalada-y-nieve` | 200, 0 | 200, 0 | conservar: vacía |
| marmot | `mujer/chaquetas/nieve` | 200, 0 | 200, 0 | conservar: vacía |
| marmot | `ni-os/vestuario/nieve` | 200, 0 | 200, 0 | conservar: vacía |
| thenorthface | `ni-os/chaquetas/ski-snowboard` | 200, 0 | 200, 0 | conservar: vacía |
| thenorthface | `equipamiento/mochilas-tecnicas/ski-snowboard` | 200, 1 | 200, **2** | conservar: con productos |
| thenorthface | `hombre/chaquetas/ski-snowboard` | 200, 3 | 200, **2** | conservar: con productos |
| mammut | `equipamiento-mammut/ski` | 200, 2 | 200, **1** | conservar: con productos |

**El 404 se verificó dos veces, y con caso de control en la misma tienda y la
misma corrida**: `mujer/chaquetas/nieve` contestó 200 con 321.189 bytes
inmediatamente después. El 404 es de esa ruta, no del host ni del cliente.

⚠️ **Lo que NO sirvió de evidencia, y es un método a no repetir**: el criterio del
encargo incluía "ya no está en el menú / sitemap de la tienda". El `robots.txt`
de marmot declara un solo sitemap, `marmot_sitemap_2023.xml`, y ese archivo tiene
**2 URLs**. No contiene la ruta muerta **ni la ruta de control que está viva**,
así que ahí "no está en el sitemap" no distingue nada. Un patrón que no puede
matchear da cero por el patrón y no por los datos — es la misma trampa del
`ni-os` mangleado que el informe anterior documentó.

## 2. ⚠️ El hallazgo que 21 días de serie hacen visible: el grid no predice el aporte

El informe del 17-nov dejó anotado, con razón, que no establecía "cuánto
aportarán tras la deduplicación entre categorías". Hoy la serie lo contesta. De
las **tres llaves que mostraban productos en vivo**:

```
thenorthface/equipamiento/mochilas-tecnicas/ski-snowboard   63 corridas,  15 items, último HOY
thenorthface/hombre/chaquetas/ski-snowboard                 62 corridas,   0 items, NUNCA
mammut/equipamiento-mammut/ski                              63 corridas,   0 items, NUNCA
```

**Dos de las tres siguen en cero aunque su grid sirve productos hoy.** La causa
es la deduplicación por pasada de esta familia
(`magento_html.dedupe_across_categories`): un producto que ya entró por otra
llave no se vuelve a emitir, y la llave queda en cero **sin estar muerta ni
vacía**.

Consecuencias, y las dos importan:

- **"Llave en cero" tiene tres causas, no dos**: ruta muerta, categoría vacía, y
  **dedupe**. Cualquier informe que clasifique llaves en cero sin separar la
  tercera va a proponer desmapeos que no recuperan nada.
- **Desmapearlas no ahorra nada**: la request se hace igual, porque la hace la
  llave que gana. Y sí costaría: si mañana el producto deja de estar en la otra
  llave, esta era la que lo recuperaba.
- **No se puede atribuir con certeza**: ninguna tabla guarda qué llave encontró
  cada listing. Lo que sí es verificable es la contradicción —grid con productos
  y cero items en 62 corridas— y la única explicación compatible con el código.

## 3. La entrega: migración 88, una sola llave

`migrations/88_desmapear_ropa_de_ski_muerta.sql`, **sin aplicar**. Retira la
única ruta muerta y conserva las otras siete con su motivo anotado. Lleva:

- **guarda de aplicación**: el `DELETE` exige `NOT EXISTS` una corrida con
  `items_ok > 0`, así que si la tienda la repone entre la medición y la
  aplicación, la migración no la borra. Hoy lleva 63 corridas con 0 items.
- **reversión en una línea** en el header, con la categoría (`deporte-vestuario`)
  verificada en la base antes de escribirla.

Verificado sobre base descartable (`ofertas_mig88`, secuencia completa 01→88):

```
las 8 llaves          → 1 retirada, 7 conservadas ✅
llaves de marmot      → 74 (era 75)
dos reejecuciones     → 74, idempotente ✅
caso de control       → insertando una corrida de 5 items, la guarda la PROTEGE ✅
```

Ese último control es el que importa: una prueba sin el caso donde las dos
lecturas difieren es un falso verde.

## 3 bis. Re-verificado el 2026-12-17

Nueve días después, mismo método y mismo caso de control:

```
marmot/ni-os/vestuario-ni-os/ropa-de-ski   404, 404   ← sigue muerta
marmot/mujer/chaquetas/nieve (control)     200, 200   grid 0, sigue vacía
```

Las ocho siguen mapeadas: nadie las tocó. Y la que sí aporta sigue aportando —
`thenorthface/equipamiento/mochilas-tecnicas/ski-snowboard` pasó de 15 a **31
items** acumulados, mientras las otras dos con grid vivo siguen en **cero**, que
es la deduplicación del §2 sosteniéndose en el tiempo.

⚠️ La migración pasó de ser la `82` a la **`88`**: el 82 lo tomó `bot_por_tier`
entre el 9 y el 10-dic y ya está aplicada.

## 4. Lo que NO hice

- **No desmapeé ninguna de las siete restantes.** No hay historia de invierno
  chileno hasta junio de 2027 (las ocho tiendas se conectaron el 6-nov-2026), así
  que un 200 vacío es *compatible* con reposición estacional y no la demuestra.
  Desmapear congela una pérdida reversible.
- **No apliqué la migración**, ni desde este worktree ni desde ninguno.
- **No toqué `scrapers/runner.py`, el canario, ni ningún adaptador.**
- **No trabajé en `~/servicios/ofertoon-bloqueadas`**, que es el worktree que el
  prompt asignaba: es de otro agente y la regla es un agente, un árbol. Esto está
  en `ofertoon-centinela`, que es el mío. **Avisado a propósito.**
