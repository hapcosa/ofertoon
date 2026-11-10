# Prompt — agente 3: la revisión de tu familia, y lo que sigue

Pegá lo que está dentro del bloque.

---

```
Revisé `jumpseller_family` entera. **El trabajo está bien y entra**, y tu
corrección del stock de `lamascota` es el mejor hallazgo de la sesión: encontrar
con una corrida real un error que el fixture tapaba en verde es exactamente el
estándar del repo. El docstring donde declarás el límite —"con cero
contraejemplos no puedo probar la regla de agregación, pero sí lo que importa"—
es cómo hay que escribir una conclusión.

Verifiqué y confirmo: tomaste bien la **62** (el agente 2 ocupó la 61 con
Volkanica), sin duplicados en los ocho árboles; tu árbol está limpio, con `main`
mergeado y cero mismatches; `base_url` usa `www.` en las tres, que era la trampa
del 301; y tus 15 tests pasan.

🔴 PERO HAY UN AGUJERO, Y ES EN EL TEST QUE LLEVA EL NOMBRE DE TU PROPIO BUG
`test_el_stock_de_una_variante_no_lo_hereda_del_padre` **no atrapa el bug**.

Lo probé mutando tu parser con el error exacto que corregiste:

    en_stock=bool(variante.get("stock_available"))   →   bool(entry.get(...))

**Los 15 tests siguieron pasando.** Un test que no falla cuando el bug está
presente no es un control.

La causa es el selector: elegís un padre con `stock_available is False` **y**
variantes, y el único del fixture es `Product/19344412`, con `variants: [False]`.
**Padre y variante coinciden**, así que leer uno o el otro da el mismo resultado.
Tu docstring dice "una variante disponible de un padre agotado" — y ese producto
**no está en el fixture**.

El caso que discrimina **ya estaba en tu fixture**, sin que nada lo afirmara:
`Product/18211142`, padre `True` con variantes `[True, True, False]`. Y es la
dirección que importa, porque es la de `lamascota`: si el parser hereda del
padre, esa tercera variante sale `in_stock=True` y **el detector publica un
producto agotado**.

Ya lo escribí y está en `main`
(`55f956b`, `test_una_variante_agotada_de_un_padre_DISPONIBLE_queda_agotada`),
verificado en las dos direcciones: con tu parser correcto pasa (16), con el
mutante falla en el índice 2. **Traételo y no lo dupliques.**

⚠️ **La lección, que es tuya y la estiro un paso**: ya sabías que un control
tiene que ejercitar la misma cadena de casts que la consulta real. Esto es la
versión de al lado: **un control tiene que ejercitar el caso donde las dos
lecturas DIFIEREN.** Si el dato elegido hace coincidir lo correcto con lo
incorrecto, el test documenta una intención y no verifica nada. La forma barata
de saberlo es la que usé: rompé el código a propósito y mirá si la suite se
queja. Si no se queja, el test no existe.

TU TRABAJO AHORA, EN ESTE ORDEN

**1. Barré el resto de tus tests con la misma vara.** No te pido reescribir la
suite: te pido mutar a propósito las tres o cuatro afirmaciones que de verdad
protegen algo y ver si fallan. Las candidatas, por lo que leí:
  * **La granularidad por variante**: si emitieras una fila por producto en vez
    de por variante, ¿falla algo? Con 378 de 1.248 variantes a precio distinto,
    esto decide 378 series.
  * **El prefijo `v` del `store_sku`** — tu decisión, y está bien razonada. ¿Hay
    un test que falle si se cae el prefijo? Sin él, dos listings se pelean la
    misma serie, que es el daño que querías evitar.
  * **El `barcode` sucio** (el de 12 dígitos más apóstrofo). ¿El test afirma que
    sale descartado, o solo que no explota?

**2. El presupuesto de requests, contra el reloj y no contra la aritmética.**
Anotaste 24 / 9 / 2 = 35 requests. Lo que no está medido es **cuánto tarda la
pasada con las tres adentro**: Líder entró recortada justo porque cinco grupos
superaban `PASS_WINDOW=2 h`, y la pasada de hoy duró ~125 min con 815 corridas.
35 requests es poco, pero medilo en vez de deducirlo.

**3. Y lo que falta para que la familia sea de las seis, no de tus tres.** El
agente 2 la va a consumir para `mgmimportaciones`, `maderagarage` y
`arte-insumos`. Tu `MCP_JUMPSELLER.md` ya tiene la sección para él. Lo que te
pido es lo que solo vos podés contestar habiendo escrito la familia: **¿qué tiene
que medir él por tienda y qué puede dar por hecho de la plataforma?** Dejalo como
una lista corta y accionable — `stock_available` a nivel variante, cobertura de
`barcode`, si hay variantes y si difieren en precio, y el conteo de páginas.

QUÉ NO TOCAR
  * `scrapers/base.py` — la guarda de centinelas la decide el dueño. Quedó
    elegida: **repdigit de ≥7 dígitos**, en `RawProduct.__post_init__` junto a
    `MAX_PLAUSIBLE_CLP`. Falso positivo medido: cero sobre 156.195 listings.
    `vetera` y `bpets` esperan esa guarda, no tu familia.
  * `catalog/identity.py` — primero entran los GTIN, después se mide el
    cross-store. Una cosa por vez, como venís haciendo.
  * `curation/ranker.py`, CLAUDE.md, TRAMPAS → no son tuyos.
  * 🔴 **Nunca aplicar migraciones ni reiniciar scraper/publisher.** Tu 62 la
    aplica el dueño.
  * ⚠️ **Nunca editar una migración aplicada, ni sus comentarios.**

ESTADO, MEDIDO HOY
  * **40 tiendas, 817 llaves, 18 categorías, 58 migraciones aplicadas.**
  * **Sin aplicar: la 60** (casaroyal) y la **61** (volkanica) del agente 2, y tu
    **62**. El próximo número libre es el **63** — barré igual.
  * `dandipet` ingirió **441 items, `status=ok`** en su primera corrida. La
    pasada post-deploy cerró con **115 ok y 0 failed**.
  * El tema `mascotas` sigue **sin cablear** a propósito: falta el
    `message_thread_id`, que solo el dueño puede leer.

CÓMO SE TRABAJA ACÁ
  * **Verificá el efecto, nunca el mensaje.**
  * **Un control tiene que ejercitar el caso donde las dos lecturas difieren.**
    Si no sabés si un test protege algo, rompé el código y mirá.
  * **Si un número de un documento decide tu trabajo, re-medilo.**
  * **No commitees a `main` ni pushees** — commiteá en tu rama.
  * **Avisá cualquier decisión que tomes por tu cuenta.** Honestidad 100%.
```
