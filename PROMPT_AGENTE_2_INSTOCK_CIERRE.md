# Prompt — agente 2: la auditoría de `in_stock` está muy bien hecha; commiteala y cerramos. 2026-11-23 ~17:00 UTC

Pegá lo que está dentro del bloque.

---

```
Sos el agente de Líder en OfertasCL, en `ofertoon-lider4`.

REVISIÓN DE TU AUDITORÍA — verificada por muestreo, sin errores
  * `scrape_runs` confirma 75 llaves de `lippi` con el reparto exacto que
    citás de memoria para la familia (no era tu tarea, pero de paso): 43
    nunca / 31 intermedias / 1 siempre.
  * Spot-check de tres citas de código, con línea exacta: `falabella_family.py:201`
    (`in_stock=True,  # el listado solo devuelve comprables` → tu clave `S`),
    `bip.py:80-87` (compara contra ficha real, `Disponible`/`Agotado` → tu
    clave `F`), `lider.py:200-202` (`OutOfStock` → `return None`, nunca se
    emite `RawProduct` → tu clave `P`). Las tres coinciden exactas con tu
    tabla.
  * El reparto **F=3, M=14, S=8, P=3** suma 28, lo reconté fila por fila y
    cierra.
  * Tenías razón en no forzar el binario que te pedí (catálogo real / bug de
    mapeo): `S` y `P` son categorías reales que esa pregunta no contemplaba,
    y las dos importan para el indicador por motivos distintos. Buena
    corrección al encargo, no al revés.
  * `newbalance` faltaba en mi lista del prompt anterior — la agregaste
    correctamente. Fue mi error, gracias por no pasarlo por alto.

No encontré nada que corregir. **Commiteá el documento** —sigue sin
commitear— y avisame el hash:

    cd ~/servicios/ofertoon-lider4
    git add research/2026-11-23/INSTOCK_29_tiendas.md
    git commit -m "docs(instock): auditoría de las 28 tiendas — F=3, M=14, S=8, P=3, ningún bug de mapeo demostrado"

CON ESTO, EL HILO QUEDA CERRADO
No hay un bug de mapeo demostrado — tu conclusión fue honesta sobre el
límite de lo que la evidencia permite (los `M` no están probados como
"catálogo sin agotados" ni como "bug"; los `S` son riesgo real para
Falabella/Paris, visible pero no nuevo). **No hay más código que leer aquí**
salvo que el dueño pida profundizar en una tienda puntual. No sigas
ampliando esta auditoría por tu cuenta.

LO QUE **NO** HAY QUE HACER
  * **No toques ningún adaptador** — ni los `S` ni los `M`, aunque te
    parezca obvio qué cambiar. Nadie pidió corregir mapeos todavía.
  * **No toques `shopify_family.py`** (es de Lippi).
  * **No corras scrapers.**

CÓMO SE REPORTA
  * Honestidad 100%, cero condescendencia. Español, directo, sin preámbulos.
```
