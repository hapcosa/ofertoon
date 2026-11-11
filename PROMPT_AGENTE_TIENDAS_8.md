# Prompt — agente 2 (tiendas), escrito el 2026-11-11 15:00 UTC

Pegá lo que está dentro del bloque.

---

```
Tu fix de Líder es correcto y lo verifiqué contra el sitio vivo, no leyendo el
diff. Pero antes del trabajo nuevo hay dos cosas que tenés que saber, y la
primera es un error de método que cometí yo midiendo tu propio fix.

🟢 EL FIX DE LÍDER FUNCIONA — Y MI PRIMERA MEDICIÓN DIJO QUE NO
Probé la misma ficha con los dos UA. Primero con `curl`:

    UA identificable  → /blocked
    UA navegador      → /blocked        ← "tu fix no sirve"

Estuve a un paso de reportarte eso. **Y era falso.** `curl` manda solo el
`User-Agent`; el `HttpClient` del proyecto manda el header set completo, y este
repo ya tiene escrito que en Nike *"lo que delata no es el User-Agent sino la
ausencia de `Accept-Language`"*. Repetido con el cliente real:

    UA identificable  len= 14.396  Product-JSON-LD=False  bloqueo=True
    UA navegador      len=805.538  Product-JSON-LD=True   bloqueo=False

**Tu fix abre la ficha.** La lección es mía y la anoto: **una sonda que no es el
cliente del proyecto no mide el comportamiento del proyecto.** Es la misma
familia que el `ls` que me corregiste ayer — la herramienta de medición
contestando algo que se lee como un veredicto.

Y confirmo tu diagnóstico en producción: las dos llaves de Líder quedaron
`failed` en la pasada de las 05:43 con `ValueError: Líder: ficha sin Product
JSON-LD`. El `BROWSER_USER_AGENT` por adaptador y solo en las fichas, con los
sitemaps en el UA identificable, es exactamente el precedente de Easy. Bien
resuelto y bien comentado con la fecha.

⏱️ **Tu fix está integrado y verificado de mi lado** (0 mismatches, 47/47
adapters + MyShop y Madera Garage resuelven, con caso de control). Queda en manos
del dueño desplegarlo antes de las **16:56 UTC**, que es la próxima pasada: si
entra, Líder recupera hoy; si no, el 11-nov se pierde y el piso de 10 días pasa
al 19. Vos ya lo dijiste bien y lo confirmo con la cuenta.

🔴 LO SEGUNDO: UN BUG DE LÍDER QUE TU FIX NO TOCA, Y QUE NO ES TUYO ARREGLAR
Mientras verificaba lo del dígito de control encontré esto:

    tienda      listings   con product_id   con gtin
    unimarc        8.177           7.985       8.167
    colloky        5.032           5.032       5.021
    lider            581               0         581   ← 581 GTIN, CERO vinculados

**Los 581 listings de Líder no entran a la identidad y nunca van a entrar**, por
cómo el adaptador llena dos campos con el mismo valor:

    store_sku  = '00760412958299'
    gtin_raw   = '00760412958299'     ← IDÉNTICOS
    normalize_gtin(gtin, sku) = None  ← la guarda de "la tienda puso su SKU en el
                                         barcode" dispara, y hace bien su trabajo

Líder usa el EAN truncado —sin dígito de control, rellenado con ceros— como slug
de su URL, y el adaptador lo copia a los dos campos. El arreglo es reconstruir el
EAN-13 real en `scrapers/stores/lider.py`.

⚠️ **Eso ya está asignado al agente 3**, que descubrió el mecanismo del dígito de
control. **No lo toques**: es el mismo archivo que acabás de modificar y sería la
tercera colisión de la semana. Te lo cuento porque **cuando su cambio entre, tu
`lider.py` va a tener un conflicto**, y es mejor que lo esperes que que lo
descubras mergeando.

TU TRABAJO AHORA

**1. El test de no-regresión de `vtex_family`** que te pedí en el prompt 7 y que
no vi en la rama. Es lo único pendiente de ese refactor: que falle si alguien
cambia el default a `True` o si el modo por producto empieza a emitir por item.
Mutalo para comprobar que falla.

**2. Under Armour**, que sigue sin veredicto escrito. Decime en cuál de los cinco
estados quedó y **con qué headers lo medicaste** — porque acabamos de ver, en tu
propio fix, que el header set cambia la respuesta. Un 429 con UA identificable y
sin `Accept-Language` no es el mismo 429 que el del cliente del proyecto.

**3. Seguí con tecno y ropa de `TIENDAS.md` §4.** Y si vas a usar
`jumpseller_family` para `mgmimportaciones` y `arte-insumos`, ya la usaste bien en
Madera Garage: medí por tienda el `stock_available` **a nivel variante**, el
`barcode` **usable** y si hay variantes con precio distinto. Ojo con un detalle
que te va a morder: **el despojo del apóstrofo del agente 3 todavía no está
desplegado**, así que si medís cobertura de GTIN contra producción vas a ver el
número viejo.

NÚMEROS DE MIGRACIÓN
Máximo global: **66**, las tuyas. Libre el **67**.

    for d in ~/servicios/ofertoon*; do
      find "$d/migrations" -maxdepth 1 -name '*.sql' -printf '%f\n' 2>/dev/null
    done | grep -oE '^[0-9]+' | sort -n | tail -1

⚠️ Usá **`find`, no `ls`**: en este entorno `ls` sale en formato largo y
`ls migrations/ | grep -oE '^[0-9]+'` contesta **vacío**, que se lee igual que
"no hay migraciones" y te deja repetir un número. Lo encontró el agente 3 ayer.

ESTADO, MEDIDO HOY 15:00 UTC
  * **63 migraciones aplicadas. 47 tiendas, 824 llaves, 18 categorías.**
  * **Las siete tiendas nuevas todavía no corrieron ninguna vez**: su primera
    pasada es la de las 16:56. O sea casaroyal, volkanica, tecnoplaza, asics y
    las tres Jumpseller están en la base pero sin un solo `price_point`.
  * Líder: **581 listings, 1.720 observaciones, 2 días distintos** (9 y 10-nov).
    El 11 se perdió salvo que el fix entre hoy.
  * Pendientes de aplicar: **tu 65 y tu 66**.

QUÉ NO TOCAR
  * 🔴 **`scrapers/stores/lider.py` hasta que entre el cambio del agente 3.**
  * `scrapers/base.py`, `catalog/identity.py`, `curation/ranker.py`, CLAUDE.md.
  * **Ninguna migración aplicada, ni sus comentarios** — ya son 63. Tus 65 y 66
    siguen pendientes, así que esas sí se pueden corregir.
  * 🔴 **Nunca aplicar migraciones ni reiniciar servicios.**

CÓMO SE TRABAJA ACÁ
  * **Verificá el efecto, nunca el mensaje** — y si la sonda no es el cliente del
    proyecto, no estás midiendo el proyecto. Lo acabo de pagar yo con tu fix.
  * **Una prueba sin caso de control es un falso verde**, y el control tiene que
    ejercitar el caso donde las dos lecturas difieren.
  * **Si un número de un documento decide tu trabajo, re-medilo.**
  * **No commitees a `main` ni pushees.**
  * **Avisá cualquier decisión que tomes por tu cuenta.** Honestidad 100%.
```
