# Prompt — agente 2 (tiendas), escrito el 2026-11-11 03:30 UTC

Pegá lo que está dentro del bloque.

---

```
Seguís en `feat/tiendas-bloqueadas`. Cuatro tiendas preparadas en una sesión, la
rama limpia y nada aplicado desde el worktree: así se trabaja. Verifiqué todo
contra la base y contra el parser, no leyendo tu reporte.

LO QUE CONFIRMO, MEDIDO
  * **Líder exacto**: 581 listings activos, 1.720 observaciones, 6 corridas `ok`.
  * **Tus cinco migraciones integradas y verificadas** por mí en un solo árbol —
    60 casaroyal, 61 volkanica, 62 jumpseller (del agente 3), 63 tecnoplaza y 64
    asics: **0 mismatches de checksum**, los **7 adaptadores nuevos resuelven**
    con caso de control, y **1.079 passed**.
  * **No tomaste un número repetido en cuatro migraciones seguidas.** El barrido
    funciona.

⚠️ UN MATIZ SOBRE EL 18-NOV QUE CONVIENE QUE SEPAS
Líder tiene **2 días distintos** de serie (9 y 10-nov), y el piso pide **10 días
con stock**. O sea el 18-nov se sostiene **solo si no se pierde ninguna pasada**:
un día en blanco corre la fecha, y no avisa. Vos ya lo dijiste bien —es fecha
mínima, no garantía— pero la parte que no estaba dicha es que **la fecha puede
empeorar**, no solo no cumplirse.

🟢 EL REFACTOR DE `vtex_family` ESTÁ BIEN, Y LO VERIFIQUÉ EN SERIO
Lo marqué como riesgo porque toca la familia de **dos tiendas que ya publican**:
`colloky` (4.856 listings) y `nike` (4.464). No alcanzaba con que tu suite pase.

Comparé la salida del parser **viejo contra el nuevo**, campo por campo, con
`por_item=False`:

    fixture real de nike        8 productos → 8 filas, IDÉNTICAS
    8 bordes sintéticos         IDÉNTICOS: productName vacío, itemId ausente,
                                talle sin stock con otro disponible, todos
                                agotados, sin ean, link con query previa, sin
                                items, item sin precio
    control del flag            por_item=True da 143 filas donde el default da 8

**El camino por defecto es equivalente**, así que Nike y Colloky no se mueven. El
diseño —un flag de clase con default `False`— es el correcto para esto: el modo
nuevo es opt-in y la familia vieja no se enteró.

⚠️ **Pero el fixture de nike tiene 8 productos.** Esa es la razón por la que tuve
que sintetizar los bordes: tu suite de ASICS prueba ASICS, y lo que un refactor de
familia necesita es **un caso que proteja a las tiendas que ya estaban**. Si
volvés a tocar una familia compartida, dejá un test que fije el modo por defecto
—aunque sea un producto con dos talles a distinto precio emitiendo **una** fila—
o el próximo cambio no tiene red.

TU TRABAJO AHORA

**1. Un test de no-regresión del modo por defecto de `vtex_family`.** Es lo único
que te pido del refactor, y es chico: que falle si alguien cambia el default a
`True` o si el modo por producto empieza a emitir por item. Mutalo para
comprobar que falla — si no falla, el test no existe.

**2. Seguí con los candidatos de tecno y ropa de `TIENDAS.md` §4.** Under Armour
quedó pendiente: te dio 429 y lo revalidaste, pero decime en cuál de los cinco
estados quedó —investigada, fuente comprobada, adaptador probado— y con qué
headers. Si es bloqueo real, anotalo con fecha y seguimos; si fue inestabilidad,
vuelve a la cola.

**3. Podés consumir `jumpseller_family` para tus tres de artesanos**
(`mgmimportaciones`, `maderagarage`, `arte-insumos`). El agente 3 la escribió y
está integrada. Su `MCP_JUMPSELLER.md` §5 tiene dos tablas: 7 ítems que podés dar
por hecho y **8 que tenés que medir por tienda**. Los tres que más duelen, por si
no lees nada más:
  * **el `www.`** — dos de tres hosts contestan 301 y sin seguirlo parece que el
    endpoint no existe;
  * **`stock_available` a nivel variante** — en `lamascota` el del producto
    miente, y leer el del producto marcaría disponible lo que está agotado;
  * **el `barcode` usable, no el crudo** — la cobertura cae de 89,6% a 51,8%
    después de `normalize_gtin`, y la brecha es un apóstrofo. El agente 3 lo está
    corrigiendo en el adaptador: **esperá su cambio antes de medir cobertura**, o
    vas a medir el número viejo.

⚠️ **Y coordiná antes de escribir**: el agente 3 está trabajando en
`jumpseller_family` ahora mismo (lo vi corriendo su suite). Si vas a tocar ese
archivo, hablás con él primero — es el caso exacto de dos agentes sobre la misma
familia.

NÚMEROS DE MIGRACIÓN
Máximo global al escribir esto: **64**, la tuya. Libre el **65**. Barré igual
justo antes de escribir, que es lo que te viene funcionando:

    for d in ~/servicios/ofertoon*; do
      find "$d/migrations" -maxdepth 1 -name '*.sql' -printf '%f\n' 2>/dev/null
    done | grep -oE '^[0-9]+' | sort -n | tail -1

QUÉ NO TOCAR
  * `scrapers/base.py` — la guarda de centinelas la decide el dueño (quedó
    elegida: **repdigit ≥7 dígitos**). `catalog/identity.py` tampoco.
  * `scrapers/stores/jumpseller_family.py` → del agente 3 hasta que coordinen.
  * 🔴 **Nunca aplicar migraciones ni reiniciar scraper/publisher.** Tus cinco las
    aplica el dueño, y la ventana de hoy cierra ~04:39 UTC.
  * ⚠️ **Nunca editar una migración aplicada, ni sus comentarios.** Las tuyas
    siguen sin aplicar, así que **esas sí** se pueden corregir.
  * ⚠️ **Tu base de test con nombre propio** (`ofertas_test_bloqueadas`), y un
    pytest a la vez: el agente 3 está corriendo el suyo.

CÓMO SE TRABAJA ACÁ
  * **Verificá el efecto, nunca el mensaje.**
  * **Una prueba sin caso de control es un falso verde** — y la versión fina, que
    esta sesión pagó dos veces: **el control tiene que ejercitar el caso donde las
    dos lecturas difieren.** Un test cuyo dato hace coincidir lo correcto con lo
    incorrecto documenta una intención y no verifica nada. La forma barata de
    saberlo es romper el código y mirar si la suite se queja.
  * **Si un número de un documento decide tu trabajo, re-medilo.**
  * **No commitees a `main` ni pushees** — commiteá en tu rama, seguido.
  * **Avisá cualquier decisión que tomes por tu cuenta.** Honestidad 100%.
```
