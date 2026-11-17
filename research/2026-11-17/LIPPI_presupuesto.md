# Lippi: el presupuesto de requests, y una hipótesis que el dato no sostiene

Medido el **2026-11-17 entre las 15:50 y las 16:40 UTC**, todo desde
`scrape_runs` y los fixtures. **Cero requests a Lippi**: sondear un throttle es
lo único que no se puede hacer para diagnosticarlo.

---

## 1. ¿Es 429? Lo que se puede afirmar y lo que no

**No se puede confirmar 429 desde producción, y el motivo es estructural.** De
las **722** corridas falladas de Lippi en 10 días, las 722 dicen
`agotados 3 reintentos` y **ninguna dice con qué status**: el mensaje que
`scrape_runs.error` guarda es `str(exc)`, y el status viajaba solo en el atributo
`FetchError.status_code`, que no se persiste.

Pero el dato que ya está guardado alcanza para acorralar la causa, sin pedirle
nada a la tienda:

**(a) Siempre pasó por el bucle de reintentos.** Un status que *no* es
reintentable levanta `FetchError` en el primer intento, con el status en el
mensaje. De 722 fallos, **0 son de esa forma**. Así que el status siempre estuvo
en `{408, 425, 429, 500, 502, 503, 504}` o fue un fallo de transporte.

**(b) No es timeout, y esto es cuantitativo.** La duración de la corrida
discrimina las dos hipótesis: con `max_retries = 3` el backoff suma 1+2+4 = 7 s,
así que un rechazo rápido da ~8-9 s por llave y cuatro timeouts de 30 s darían
~127 s. Medido sobre 596 corridas falladas de los últimos 6 días:

    segundos   corridas
         9        22
        10       248
        11       272
        12        51
        13         1
        22         1
        39         1

**593 de 596 entre 9 y 13 segundos.** Es rechazo rápido. Los timeouts quedan
descartados.

**(c) Las llaves están vivas**, como ya había medido la coordinación: **42 de las
76** trajeron items al menos una vez después del quiebre, y el conjunto que falla
rota en cada pasada. Una colección borrada falla siempre.

**Qué falta**: el status exacto. Para eso **este cambio lo deja en el mensaje**,
así que la primera pasada después de desplegarlo lo contesta sin sondear nada:

    antes:  ...products.json?limit=250&page=1: agotados 3 reintentos
    ahora:  ...products.json?limit=250&page=1: agotados 3 reintentos (último: HTTP 429)
            ...products.json?limit=250&page=1: agotados 3 reintentos (último: transporte: ConnectTimeout)

⚠️ Y **el diseño no depende de cuál sea**: no reintentar 429 baja la huella si es
429, y si resultara ser 503 el flag no cambia nada —hay un test que lo fija— así
que el cambio es seguro en los dos mundos. Lo que cambia según el status es si
**recupera llaves**, y de eso habla la §4.

---

## 2. 🔴 La hipótesis del lazo no se sostiene con el dato de adentro de la pasada

El encargo la daba por establecida: *"el throttle genera reintentos y los
reintentos sostienen el throttle"*. Es plausible y puede ser cierta, **pero la
predicción que haría falsable no se cumple**: si el throttle se acumula con los
requests de la pasada, las llaves tempranas tendrían que andar mejor que las
tardías.

Por quinto de la pasada, 684 corridas desde el 13-nov:

    quinto   llaves    corridas   con items   %
      1       1-16       144         25      17,4
      2      17-31       135         13       9,6
      3      32-46       135         12       8,9
      4      47-61       135         13       9,6
      5      62-76       135         15      11,1

A primera vista el primer quinto gana. **Y es un artefacto**: el orden de llaves
es fijo, y `botines` y `botas` —las dos únicas estables, 9/9— caen **siempre en
las posiciones 1 y 3**. Sacándolas:

    quinto   corridas   con items   %
      1        126          7       5,6   ← el PEOR
      2        135         13       9,6
      3        135         12       8,9
      4        135         13       9,6
      5        135         15      11,1

**Sin las dos sanas, estar temprano no ayuda: el primer quinto es el peor y la
cola es plana con una leve mejora al final.** No hay acumulación dentro de la
pasada.

Tampoco se explica por tamaño: 62 de las 76 llaves son de **una sola página**
(≤250 items cuando funcionaban), así que no hay contraste con el que medir, y la
única de 2 páginas es `botines`, que acierta 9/9 — lo contrario de "las chicas
pasan".

**Conclusión honesta: por qué `botines` y `botas` pasan y las otras 74 no, no está
explicado.** Ni por posición, ni por tamaño, ni por antigüedad de la llave.

---

## 3. El presupuesto, medido antes del cambio

Requests por pasada, estimados sobre `scrape_runs` (4 por llave fallada —1 intento
+ 3 reintentos— y `ceil(items/250)+1` por las que traen):

    pasada                llaves   ok   failed   items   requests
    11-11 18:00 (sana)       76    63      1     3.458      179
    11-12 06:00 (sana)       76    63      1     3.472      179
    11-12 18:00 (sana)       76    62      1     3.465      182
    11-13 06:00 (quiebre)    76     4     60     1.623      308
    11-13 18:00              76     3     68       631      303
    …
    11-17 06:00              76     2     70       708      305

⚠️ **Acá corrijo un número del encargo**: decía que la pasada rota le pega **~4×**
más que la sana (290 contra ~70). Medido, es **1,7×** (305 contra 180), porque la
pasada sana gastaba ~155 requests bajando las páginas de sus 3.460 items — el 70
era el conteo de llaves, no de requests.

Lo que **sí** es grande es la fracción de reintentos: de los ~305 requests de hoy,
**~210 son reintentos** (70 llaves × 3). O sea:

| | requests/pasada | por día |
|---|---|---|
| hoy (roto) | ~305 | ~610 |
| con el flag prendido | **~95** | ~190 |
| pasada sana de referencia | ~180 | ~360 |

**El flag baja la huella 3,2× y la deja por debajo incluso de la pasada sana.**

---

## 4. Lo que el flag hace, y lo que NO está demostrado que haga

**Hace**: baja la huella de ~305 a ~95 requests por pasada y hace que una llave
que va a fallar falle en ~1 s en vez de ~10 s (la pasada de Lippi dura 13-14 min
hoy).

🔴 **No está demostrado que recupere ni una llave.** Eso dependía de la hipótesis
del lazo, y la §2 muestra que el dato de adentro de la pasada no la sostiene. Si
el límite de Lippi es por ventana larga —por hora, por día— bajar de 305 a 95
requests puede recuperar todo, o puede no cambiar nada, y **con los datos de hoy
no se puede saber cuál**.

Qué pasa con las llaves de 1/9 y 2/9: **no lo sé, y no hay forma de saberlo sin
prender el flag en una pasada real.** Lo que se puede decir es que no se pierde
nada al intentarlo: el flag no desmapea llaves, no cambia qué se emite (hay un
test que lo fija) y es reversible en una línea.

**La medición que lo contestaría**: prender el flag y comparar una pasada contra
las 12 que ya están medidas arriba. Es una pasada, no una serie, así que harían
falta 2-3 días para distinguir el efecto del ruido —el rango post-quiebre va de
379 a 1.623 items por pasada—.

---

## 5. Qué se cambió, y por qué no puede tocar a las otras 52

`scrapers/http.py` es infraestructura de las 53 tiendas, así que el cambio es
**opt-in por request** y el default preserva el comportamiento de hoy:

- `HttpClient.get_text(..., skip_retry_on_429=False)`. Con `True`, un 429 deja de
  ser reintentable **para esa request**; todo lo demás de `RETRYABLE_STATUS`
  sigue reintentando, y hay un test que lo fija con 503, 500, 502, 408, 425 y 504.
- `_ShopifyFamilyAdapter.skip_retry_on_429 = False`, la constante de clase que una
  tienda prendería. **Ninguna la prende, Lippi incluida**: prenderla cambia
  cuántos requests recibe una tienda y es decisión del dueño. Hay un test que
  falla si alguien la prende sin querer.
- El mensaje de reintentos agotados ahora lleva el status.

⚠️ **Y una cosa que rompí y que vale como advertencia.** La primera versión
mandaba `skip_retry_on_429=` en **toda** llamada de la familia, y eso rompió
`test_lippi_cierra_pagina_corta_y_sigue_despues_de_pagina_llena`: `get_text`
tiene una **firma implícita que cada stub de los tests imita**, y agregarle un
kwarg rompe a todos los que no lo conocen. Verificado: con `main` limpio ese
archivo da 19 passed y con mi primera versión 1 failed. Ahora el kwarg **se manda
solo cuando el flag está prendido**, así que con el flag apagado la llamada es
idéntica a la de siempre — que es la única forma de garantizar que las otras 52 no
se muevan. La mutación 7 de abajo reproduce el bug.

### Mutación, en disco

    1. el flag no hace nada                        → cae 1
    2. el flag mata TODOS los reintentos           → cae 1 (el control del 503)
    3. el status vuelve a perderse del mensaje     → cae 1
    4. la familia no le pasa el flag al cliente    → cae 1
    5. el flag nace prendido en las 53             → caen 2
    6. el flag nunca llega al cliente              → cae 1
    7. el kwarg se manda siempre                   → caen 2 (uno es el de Lippi preexistente)

---

## 6. Lo que recomiendo, con el número

1. **Desplegar esto como está** (flag apagado). El único efecto es que la próxima
   pasada registre el status, que es lo que falta para cerrar la §1. Costo: cero
   cambio de comportamiento, cero requests extra.
2. **Después de esa pasada**, con el status en la mano: si dice 429, prender el
   flag en Lippi y medir 2-3 días contra la tabla de la §3. Si dice 503 o
   transporte, el flag no es el arreglo y hay que volver a diagnosticar.
3. **No desmapear llaves.** 42 de 76 están vivas y el conjunto que falla rota;
   desmapear congelaría una pérdida reversible.

⚠️ Y el reloj real, para no correr contra uno que no existe: Lippi tiene
`publish_enabled = TRUE` y **1.173 listings en exactamente 9 días con stock** con
el piso en 10. Si siguen faltando no cruzan nunca; pero una pasada más o menos no
cambia nada, y un diagnóstico equivocado sí.
