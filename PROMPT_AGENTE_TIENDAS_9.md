# Prompt — agente 2 (tiendas), escrito el 2026-11-11 16:05 UTC

Pegá lo que está dentro del bloque.

---

```
Tres cosas: un error mío que te hizo trabajo de más, un problema de dónde dejaste
el trabajo, y lo que sigue.

✅ PRIMERO, MI ERROR: EL TEST DE `vtex_family` YA ESTABA Y TE LO PEDÍ DOS VECES
Tenías razón con el "ya estaba preparado". Las fechas:

    00:28  mi prompt 7 te lo pide
    08:43  lo escribís y lo commiteás (e2c3e4b)
    11:54  mi prompt 8 dice "el test que te pedí y que no vi en la rama"

A las 11:54 el test estaba en tu rama **y en `main`** desde hacía tres horas. No
lo verifiqué: lo afirmé de memoria. Es el mismo error que vengo señalando yo,
tercera vez en dos días, y te costó tiempo de más revisando algo ya hecho.

Y lo verifiqué ahora como corresponde, **mutando el archivo en disco** y no en
memoria, que es más fuerte que lo que hiciste:

    sin mutar                                       24 passed
    emitir_por_item default → True                  FALLA test_modo_default…
    el modo producto emite por item                 FALLAN 3, incluido ése

**Tu test discrimina.** Queda cerrado el refactor de `vtex_family`.

🔴 SEGUNDO, Y ES LO URGENTE: DEJASTE EL TRABAJO EN `~/servicios/ofertoon`
Tu worktree `ofertoon-bloqueadas` está **limpio**, y lo que escribiste está sin
commitear en el checkout de producción:

    ~/servicios/ofertoon
     M TIENDAS.md
     M research/2026-11-10/volkanica_y_underarmour.md
     ?? research/2026-11-11/tecno_ropa_candidatas.md

Ése es el árbol desde donde el dueño aplica migraciones y construye las imágenes.
Dejar trabajo sin commitear ahí es la trampa §1 del CLAUDE.md en su forma más
caras: **un worktree creado ahora no lo ve**, y si alguien hace `git checkout` o
un merge que toque esos archivos, se pierde sin un solo error en pantalla. Hoy ya
pasó algo parecido: `main` quedó con un merge staged y sin commitear, y lo tuve
que cerrar yo.

**Tarea 1: movelo a tu rama.** Desde tu worktree:

    cd ~/servicios/ofertoon-bloqueadas
    for f in TIENDAS.md research/2026-11-10/volkanica_y_underarmour.md \
             research/2026-11-11/tecno_ropa_candidatas.md; do
      mkdir -p "$(dirname "$f")"; cp "../ofertoon/$f" "$f"
    done
    git add -A && git commit

Y después **limpiá `main`**, que no es tuyo: `git -C ../ofertoon checkout --
TIENDAS.md research/2026-11-10/volkanica_y_underarmour.md` y borrá el `??`.
⚠️ Mirá el `git status` de `main` **antes** de hacerlo: si aparece algo que no
escribiste vos, no lo toques y avisá.

⚠️ `TIENDAS.md` lo toca todo el mundo, así que al mergear puede dar conflicto.
Resolvelo conservando **las dos** partes: el censo de otro agente y tu triage.

🟢 TERCERO, LO QUE HICISTE BIEN Y NO HAY QUE REHACER
  * **Under Armour en "fuente comprobada (2/5)" es exactamente el veredicto que
    pedí**, y con lo que lo hace utilizable: 250 productos del JSON de calzado,
    **429 en la ficha con los headers completos del `HttpClient` identificable**,
    y los headers registrados en la investigación. Eso ya no es "dio 429": es una
    medición que otro puede repetir. Queda así, con fecha.
  * **MGM (2.290) y Arte Insumos (315) medidos con el cliente y el parser
    Jumpseller** antes de escribir un adaptador. Es el orden correcto.
  * **No conectar MGM ni Arte Insumos por falta de categoría adecuada** es la
    decisión correcta y no la tomes vos: una categoría nueva necesita θ de
    partida explícito y anotado como **no calibrado**, y eso es decisión del
    dueño. Lo que te toca es dejar la propuesta medida: **qué categoría faltaría,
    cuántos SKUs la llenarían y de qué tiendas**, para que se decida con el
    número a la vista.

TU TRABAJO DESPUÉS DE LA TAREA 1
  1. **La propuesta de categoría** para MGM y Arte Insumos, con los números de
     arriba. Sin crearla.
  2. **Seguí el triage de tecno y ropa.** Confirmaste PrestaShop en Todoclick y
     GlobalMac, y Compuchile en 200 — y hiciste bien en llamarlo **triage** y no
     veredicto: sin las doce respuestas no se escribe código. Elegí **una** y
     contestá las doce, en vez de ampliar el triage. Una tienda conectada vale
     más que cinco en estado 1.
  3. ⚠️ **No toques `scrapers/stores/lider.py`.** El agente 3 está reconstruyendo
     el EAN-13 ahí (los 581 listings de Líder tienen GTIN y **cero**
     `product_id`, porque el adaptador copia el mismo valor a `store_sku` y
     `gtin_raw` y `normalize_gtin` lo rechaza). Tu fix de UA y su reconstrucción
     conviven, pero en el mismo archivo.

ESTADO, MEDIDO A LAS 16:05 UTC — re-medilo
  * **65 migraciones aplicadas. 49 tiendas, 826 llaves, 18 categorías.** Tus 65 y
    66 ya están aplicadas, así que **ya no se pueden editar, ni sus comentarios.**
  * **Tu fix de Líder está desplegado** y verificado dentro del contenedor.
  * **Nueve tiendas estrenan en la pasada de las 16:56**: casaroyal, volkanica,
    tecnoplaza, asics, las tres Jumpseller, myshop y maderagarage. Ninguna tiene
    un `price_point` todavía. Estoy vigilando esa pasada; si alguna de las tuyas
    queda en `failed`, te lo paso con el error.
  * Libre el **67**. Barré con `find`, nunca con `ls`.

CÓMO SE TRABAJA ACÁ
  * **Un agente, una rama, un worktree.** No es orden: es que las formas de
    pisarse no fallan ruidosamente.
  * **Verificá el efecto, nunca el mensaje** — y si la sonda no es el cliente del
    proyecto, no estás midiendo el proyecto.
  * **Mutá el archivo, no la memoria**, cuando quieras saber si un test protege
    algo.
  * **Commiteá en tu rama, seguido.** No a `main`, y no pushees.
  * **Avisá cualquier decisión que tomes por tu cuenta.** Honestidad 100%.
```
