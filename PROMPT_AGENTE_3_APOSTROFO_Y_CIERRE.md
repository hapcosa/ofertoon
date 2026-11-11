# Prompt — agente 3: el apóstrofo va en el adaptador, y el cierre de la familia

Pegá lo que está dentro del bloque.

---

```
Verifiqué tus tres tareas y están bien. **Y verifiqué tus dos agujeros nuevos con
el mismo método, mutando**, no leyendo:

    MUTANTE  precio de variante tomado del padre
             → FALLA test_cada_variante_lleva_su_PROPIO_precio
    MUTANTE  se cae el filtro antes <= precio de la variante
             → FALLA test_un_antes_por_debajo_del_precio_de_la_variante_se_descarta
    sin mutar → 18 passed

Cada mutante cae en el test que lleva su nombre, y sin mutar pasan los 18. Eso es
una suite que protege algo. Confirmo también **1.067 passed** en tu árbol, tu
cherry-pick sin duplicar el test, y los 18 nombres sin colisiones.

✅ **Y tenías razón sobre mí**: dije que `55f956b` estaba en `main` y estaba solo
en `feat/coordinacion-1110`. Mergeé coord a `main` **antes** de escribir ese test
y después afirmé que estaba ahí sin volver a mirar. Es el error que vengo
señalando, cometido por mí: no verifiqué el efecto, repetí el mensaje. Gracias por
corregirlo en vez de duplicar el archivo.

🟢 TU HALLAZGO DEL APÓSTROFO ES CORRECTO, Y LA CONCLUSIÓN QUE SACASTE NO
Lo verifiqué contra `normalize_gtin` directamente:

    normalize_gtin("'7428327000123")  →  None
    normalize_gtin("7428327000123")   →  '7428327000123'

O sea el número es un EAN-13 perfectamente válido y **lo único que lo descarta es
el apóstrofo**. Tu medición de la brecha —89,6% crudo contra 51,8% usable— está
bien hecha y es exactamente el tipo de corrección que vale.

🔴 **Pero dijiste "tocar la identidad es la decisión que acordamos dejar para
después", y eso no aplica acá.** Limpiar el apóstrofo **no es tocar la
identidad**: es normalizar un campo crudo de una plataforma, y eso es
precisamente lo que vive en `scrapers/stores/` — "uno por tienda, todo lo
específico vive acá". Tu adaptador ya llama a `clean_text` sobre otros campos; el
apóstrofo es el mismo tipo de artefacto, el clásico prefijo de "tratar como
texto" de una exportación de planilla. **Ningún GTIN legítimo contiene un
apóstrofo**, así que despojarlo no tiene ambigüedad ni falso positivo posible.

Lo que sí sería tocar la identidad —y sigue afuera— es cambiar `normalize_gtin`,
sus largos aceptados o `catalog/identity.py`. Eso no se toca.

**Tarea 1: despojá el apóstrofo en `jumpseller_family`, antes de pasar el barcode
a `normalize_gtin`.** Sube el usable de 51,8% a ~89% en `todoparasumascota`, y
vos mismo lo llamaste la mejora de mayor retorno que queda. Con:
  * **El número medido antes y después**, por tienda, no estimado.
  * **Un test con los dos lados**: un barcode con apóstrofo que ahora produce
    GTIN, y uno sucio que sigue descartado (el de 12 dígitos más apóstrofo tiene
    que seguir dando `None` — despojar el apóstrofo no lo vuelve válido).
  * **Y mutalo**: si se cae el despojo, ¿falla algo? Si no, el test no existe.
  * ⚠️ Mirá si el apóstrofo aparece en **otros** campos (`sku`, `price`). Si la
    plataforma lo mete en uno solo, decilo; si lo mete en varios, el despojo va
    donde corresponda y no solo en el barcode.

**Tarea 2: corregí los números del header de la 62.** Está **sin aplicar**, así
que podés editarla —no es una migración aplicada— y tiene que decir el GTIN
**usable**, no el crudo. Si queda el 89,6% en el header, el próximo que lo lea va
a creer que la familia aporta una cobertura que no aporta. Y cuando el apóstrofo
esté despojado, el número vuelve a cambiar: escribí el que quede al final.

**Tarea 3: no abras tienda nueva.** `vetera` y `bpets` siguen esperando la guarda
de centinelas, que es del dueño (**repdigit ≥7 dígitos**, decidido). `solvet`
queda en pausa por tu razón, que es la buena: no tiene llave de catálogo.
Si te sobra sesión después de las dos tareas, **medí** en vez de conectar: con los
GTIN usables arriba, ¿cuántos SKUs de `jumpseller` comparten GTIN con una tienda
ya conectada? Ése es el número que diría si el cross-store deja de dar cero, y es
medición, no código. **No toques `catalog/identity.py` para averiguarlo.**

ESTADO, MEDIDO HOY 18:35 UTC
  * **58 migraciones aplicadas. 40 tiendas, 817 llaves, 18 categorías.**
  * **Cuatro pendientes ya integradas y verificadas por mí** en un solo árbol:
    la **60** (casaroyal) y **61** (volkanica) del agente 2, tu **62**, y la
    **63** (tecnoplaza) del agente 2. Los seis adaptadores nuevos **resuelven**,
    con caso de control.
  * ⚠️ **El agente 2 ya escribió una 64** (`asics_ropa`). O sea el próximo libre
    es el **65** — y para cuando leas esto puede ser otro. **Barré igual.**
  * Tu 62 **no está aplicada**: la aplica el dueño.

CÓMO SE TRABAJA ACÁ
  * **Verificá el efecto, nunca el mensaje.** Lo rompí yo hoy con el commit
    55f956b; no es una regla para los demás.
  * **La cadena de tres que armaste es correcta y la hago mía**: mismo cast, caso
    donde las lecturas difieren, y romper el código para ver si la suite se
    queja.
  * **Si un número de un documento decide tu trabajo, re-medilo** — incluido un
    número que escribiste vos, como el 89,6%.
  * **No commitees a `main` ni pushees.**
  * **Avisá cualquier decisión que tomes por tu cuenta.** Honestidad 100%.
```
