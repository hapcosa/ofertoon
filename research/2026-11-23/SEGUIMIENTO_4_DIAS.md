# Seguimiento de coordinación — 4 días sin que nadie midiera, 2026-11-23

Entre el 19-nov (23:00/23:40 UTC, cuando debían cerrar los timers de Líder y
Lippi) y hoy nadie volvió a estos tres hilos. `main` no se movió (sigue en
`a08ad64`), los worktrees de Líder y Lippi siguen con el mismo diff/commit que
el 19-nov, y ninguna tienda cambió `is_active`. La base, en cambio, sí siguió
corriendo — 4 días de pasadas reales son más evidencia que la que había al
cerrar la sesión anterior. Esto cierra los tres hilos con esa evidencia.

---

## 1. Líder: el diagnóstico funciona, y encontró una asimetría real entre sus dos llaves

Verificado contra `scrape_runs`, 7 pasadas entre el 19 y el 23-nov (una por
cada ~12-13 h, igual que antes del cambio):

    pasada (llave)                         ok   muro/404   duración
    19-nov 22:55  aceites-y-condimentos    264   123+529    36 min
    19-nov 23:31  limpieza-de-ropa           0     0+1594   27 min
    20-nov 12:57  aceites-y-condimentos    284   126+517    37 min
    20-nov 13:34  limpieza-de-ropa           0     0+1594   27 min
    21-nov 02:22  aceites-y-condimentos    264   129+534    36 min
    21-nov 02:58  limpieza-de-ropa           1     0+1593   27 min
    21-nov 15:53  aceites-y-condimentos    259   110+542    36 min
    21-nov 16:29  limpieza-de-ropa           0     0+1594   27 min
    22-nov 05:14  aceites-y-condimentos    279   135+504    40 min
    22-nov 05:54  limpieza-de-ropa           0     0+1594   27 min
    22-nov 18:39  aceites-y-condimentos    106   — (520 plano, no muro) 25 min
    22-nov 19:05  limpieza-de-ropa           0     0+1594   27 min
    23-nov 07:15  aceites-y-condimentos    264   123+526    36 min
    23-nov 07:51  limpieza-de-ropa           0     0+1594   27 min

El diagnóstico desplegado el 19-nov a las 14:31 UTC **funciona exactamente
como se diseñó**: todas las filas traen `status=200|206 bytes=14404
title="Robot or human?"` en vez del `canario: 0 items` genérico de antes, y
**conserva las fichas válidas** — `aceites-y-condimentos` nunca cae a `failed`
pese a perder 50-55% de sus URLs al muro, porque las 259-284 que sí pasan se
persisten antes de marcar `partial`. Es la prueba con tráfico real que el
prompt anterior pedía.

Lo que no se sabía el 19-nov y ya se puede afirmar con 7 pasadas: **las dos
llaves no son el mismo fenómeno**.

- `aceites-y-condimentos` es **estable y parcialmente accesible**: 259-284
  ítems en 6 de 7 pasadas (la séptima, 106, fue un 520 plano, no un muro —
  el bloqueo intermitente con headers completos que ya se había medido sigue
  ahí, aparte del muro). ~26-28% de las 1013 URLs pasan, consistente pasada
  tras pasada.
- `limpieza-de-ropa` está **esencialmente muerta**: 0 de 1594 URLs en 6 de 7
  pasadas, 1 sola en la séptima. No es ruido — es la misma llave, el mismo
  resultado, cuatro días seguidos.

Esto no estaba en ninguno de los documentos existentes y cambia la pregunta de
costo: no tiene sentido seguir pagando el rps de 1594 URLs/pasada por una
llave que no da señal hace al menos 4 días. **No se tocó nada** — es una
observación para quien retome Líder, no una acción tomada.

### La maduración, y por qué los "5 candidatos" no son una buena noticia todavía

`listing_baselines`: `n_days` máximo hoy es **10** (el piso mínimo exacto), 4
listings maduros, **5 candidatos persistidos** — los primeros de la tienda.
Los 5 tienen `reject_reason = 'threshold'`, **los cinco rechazados**:
`discount_real = 0` en los cinco (`price == p50_60d`, sin un solo descuento
todavía). No es el inicio de publicaciones, es el inicio de evaluación —
apenas empezó a cruzar el piso de 10 días, y lo primero que midió fue "sin
movimiento". Coherente con la nota del traspaso del 19-nov de que Líder
"nunca llena más de 5 lugares aunque tenga mil SKU": con `aceites-y-
condimentos` aportando ~270 ítems maduros por pasada y `limpieza-de-ropa`
aportando casi nada, el volumen de catálogo que puede madurar es mucho menor
de lo que las 1.478 llaves sugerían.

---

## 2. Lippi: el flag no se revirtió, y la ventana larga da una señal ambigua, no una respuesta

⚠️ **Corrección, horas después de escribir esto**: el agente que mide Lippi
(`feat/lippi-medicion`, commit `e188d00`) resolvió la ambigüedad que dejo
escrita abajo, y la resolvió mejor de lo que yo la dejé — con un control que a
mí no se me ocurrió (medir `rockford` y `prat`, que **no** tienen el flag, y
que suben y bajan los mismos días que Lippi; `prat` llegó a 0 `429` el 22-nov
sin flag alguno). Conclusión: la cobertura la domina el estado del origen, no
el flag, y la maduración **no se frenó** (558→817→1.322 listings maduros entre
el 17 y el 23-nov, ~126/día, el mismo ritmo de antes). Verifiqué los dos
números que más importan de esa corrección contra la base de forma
independiente — `maduros=1.322` hoy y `prat 429=0` el 22-nov — y los dos
cierran exactos. Dejo mi texto original abajo tal cual lo escribí, para que se
vea el error, pero **no lo tomen como vigente**: lo vigente es
`research/2026-11-19/LIPPI_flag_medicion.md` con la corrección del 23-nov.

`skip_retry_on_429 = True` sigue en el código desplegado (`shopify_family.py`
línea 577, sin commits posteriores). Nadie lo revirtió. Con 10 pasadas más de
datos desde el 19-nov, la pregunta que quedó abierta — *"si el límite de Lippi
cede por ventana larga, hay que sostenerlo varios días y medir"* — tiene una
respuesta, y es que **no es un sí limpio ni un no limpio**:

    pasada                       llaves con items   items   429 en la pasada
    18-nov 21:00 (FLAG, día 1)         3              481          68
    19-nov 10:00 (FLAG, día 1)         3              337          —
    20-nov 14:00 (FLAG, día 2)         5              516          66
    21-nov 03:00 (FLAG, día 3)        10              851          58
    21-nov 16:00 (FLAG, día 3)        10              838          58
    22-nov 06:00 (FLAG, día 4)        20            1.094          48
    22-nov 19:00 (FLAG, día 4)         9              940          59
    23-nov 08:00 (FLAG, día 5)         3              124          71

Las llaves con items **subieron de 3 a 20** entre el día 1 y el día 4 —20 es
más que el máximo pre-flag (15)—, y después **volvieron a 3** en la pasada de
esta mañana. El 22-nov a las 06:00 no fueron solo `botines`/`botas`: hubo 7
corridas de `deporte-calzado` y 12 de `deporte-vestuario` con items, varias
por encima de 100 — un ancho de cola que no se veía desde antes del flag.

**Lo que esto no es**: una confirmación limpia de que "Lippi afloja con menos
tráfico sostenido". Los 429 por pasada no bajan en la misma proporción (48-71,
contra 60-68 antes del flag): si el origen aflojara de verdad, debería verse
ahí también, y no se ve con la misma claridad que en `con_items`. La lectura
más honesta es que **la cola rotativa tuvo una racha ancha de 2-3 días y
volvió a angostarse**, consistente con lo que el informe del 19-nov ya decía
sobre la rotación (`polar-y-chiporros-mujer` y `petos-mujer` no habían
aparecido antes) — no se puede todavía separar "el origen aflojó" de "tocó una
racha favorable de qué llave rota".

**La decisión del dueño sigue abierta**, ahora con una semana de datos en vez
de dos pasadas: el flag sigue bajando la huella (~2,5 min contra 11,4-14,2
antes) y la cobertura sigue sin recuperarse de forma estable —el pico de 20
llaves duró una pasada, no se sostuvo—. Revertir sigue siendo una línea
(`skip_retry_on_429 = False` en `LippiAdapter`, `scrapers/stores/
shopify_family.py:577`); no lo hice, es decisión del dueño.

---

## 3. spdigital: sigue caída, cumplida la semana completa

Verificado en vivo hoy (23-nov 14:36 UTC, con headers de navegador):
`www.spdigital.cl` → **503**, `bff.spdigital.cl` → **530**. Mismos códigos que
el 19-nov. `scrape_runs` confirma: la última corrida con algún ítem fue el
**16-nov 07:16 UTC** — hoy hace **7 días**. 90+ corridas seguidas en `failed`
con 0 ítems desde entonces.

El informe del 19-nov (`SPDIGITAL_caida.md`) recomendaba "no apagarla por el
umbral hoy y re-medir el origen en unos días". Esos días ya pasaron y el
origen no se recuperó — **sigue siendo la misma recomendación** (no es un
problema que el umbral de estabilidad pueda diagnosticar, es una tienda con el
sitio entero caído), pero "unos días" ya no describe la situación: es una
semana. Si alguien retoma esto, el costo de mantenerla activa sigue siendo el
mismo que se midió el 19-nov (30 requests fallidas por pasada, ruido de
canario), y ahora hay una pregunta adicional que no estaba antes: **¿cuánto
tiempo de origen caído es razonable tolerar antes de que sea indistinguible
de abandono del sitio?** No la contesto yo — la dejo anotada.

---

## Qué toqué y qué no

- Todo lo de arriba es lectura: `scrape_runs`, `listing_baselines`,
  `deal_candidates`, dos `curl` con headers de navegador contra spdigital, y
  `git log`/`grep` sobre `shopify_family.py`.
- No corrí ningún `UPDATE`, no reinicié nada, no toqué código.
- No reabro la decisión de `kupfer` (sigue `is_active=true,
  publish_enabled=true`, sin cambios en 4 días) ni la de Falabella/Paris — ya
  están escritas en `TIENDAS.md` y siguen vigentes.
