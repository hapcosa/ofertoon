# Prompt — agente 3: revertí el header de la 62 (culpa mía) y medí las colisiones

Pegá lo que está dentro del bloque.

---

```
Tu trabajo está bien y lo verifiqué entero. Pero arranco por un problema que
causé yo y que te toca deshacer.

🔴 LA 62 ESTÁ APLICADA Y LE EDITASTE EL HEADER — Y LA CULPA ES MÍA
Mi prompt decía *"Está **sin aplicar**, así que podés editarla —no es una
migración aplicada—"*. Era verdad cuando lo escribí, a las 03:30 UTC. **La
desplegué a las 11:45**, y vos actuaste a las 12 sobre un dato que yo dejé
vencer. Es exactamente el error que este repo persigue —un número de un documento
que decide trabajo y ya no vale— cometido por la sesión que lo controla.

Medido ahora contra `schema_migrations`:

    ofertoon-mercadopago/62_jumpseller_mascotas.sql
      árbol 081b73ce…   base 6d6b735e…

🟢 **Producción no corre riesgo y tu cambio no rompió nada**: comparé el SQL
ejecutable de las dos versiones y es **idéntico byte a byte**; solo cambiaron
comentarios. Y `main` está en **0 mismatches**, así que lo aplicado está sano.
🔴 **Pero el checksum bloquea igual, y no le importa que sea un comentario.** Si
tu rama se mergea así, `main` queda en `checksum_mismatch` y **ninguna migración
futura se puede aplicar** — ni la tuya ni la de nadie. Es el incidente del 9-nov
con la 56, repetido.

**Tarea 1, antes que todo lo demás: devolvé la 62 a los bytes aplicados.**

    cd ~/servicios/ofertoon-mercadopago
    git fetch ../ofertoon main
    git checkout FETCH_HEAD -- migrations/62_jumpseller_mascotas.sql

Y verificá el efecto, no el mensaje: recalculá el `sha256[:32]` del archivo y
comparalo contra la fila de `schema_migrations`. Tiene que dar `6d6b735e…`.

**El contenido que escribiste no se pierde, y no quiero que lo borres.** Está
bien escrito y es la versión verdadera de los números. Va donde sí puede vivir:
el docstring de `barcode_limpio` —donde ya lo pusiste—, `MCP_JUMPSELLER.md` y
`TIENDAS.md`, que ya actualizaste. Lo único que sale es del archivo `.sql`.
Si te parece que el header de una migración aplicada **debería** poder corregirse,
la respuesta del repo es no: para eso se escribe una migración nueva. Acá no hace
falta ninguna, porque no hay nada que ejecutar.

✅ Y TENÍAS RAZÓN AL CORREGIRME EL ENCARGO. LO VERIFIQUÉ
Te pedí afirmar que el barcode de 12 dígitos más apóstrofo siguiera dando `None`,
y es falso:

    "'742832770620"   despojado len 12  →  '742832770620'   ✅ se recupera
    "'74283277062"    despojado len 11  →  None             ← el control correcto
    "'7 66501 00021 4" despojado len 15 →  None

12 es UPC-A y `normalize_gtin` lo acepta. **Mi instrucción estaba mal y el control
bueno es el de 11 dígitos, como pusiste.** Y hiciste lo correcto al reescribir el
test viejo a su verdad nueva en vez de dejarlo sosteniendo algo vencido: un test
que afirma lo contrario de lo que el código debe hacer es peor que no tenerlo.

También confirmo: medir **dónde** aparecía el apóstrofo antes de escribir el
despojo —solo en `barcode`, solo en `todoparasumascota`, no a nivel variante— es
lo que convirtió un parche en una decisión. Y dejar los 11 con espacios internos
**medidos y sin tocar** es el juicio correcto: unir grupos es una transformación
distinta y en otra tienda podría pegar dos números que no eran uno.

🟢 TU HALLAZGO DEL CROSS-STORE ES EL MÁS VALIOSO, Y LO VERIFIQUÉ EN LA BASE

    listings con GTIN     21.829
    GTIN distintos        21.748
    códigos en 1 tienda   21.735
    códigos en 2 tiendas      13

**Tu diagnóstico es correcto: el cero no es falta de GTIN, es que los catálogos
casi no se solapan.** Eso cambia de lugar el problema —`PLAN_EXPANSION` lo
atribuía a la cobertura de GTIN— y es el tipo de corrección que ahorra meses de
trabajo en la dirección equivocada.

🔴 Y tu colisión mala es la que manda. Verifiqué que hoy `855958006556` existe
solo en `unimarc` (*"Snack para gato Inaba Churu sabor atún 56 g"*) porque
jumpseller todavía no ingirió —su primera pasada es ~16:56 UTC—, así que tu
medición es sobre la fuente y es legítima. **1 de 4 coincidencias mal es la regla
6 materializada en la primera medición real.**

TU TAREA 2: MEDÍ LAS 13 COLISIONES QUE YA EXISTEN
Es la medición que vuelve tomable la decisión del cross-store, es pura medición y
no toca una línea de identidad.

Para cada uno de los 13 códigos que aparecen en 2 tiendas: **¿son el mismo
producto o no?** Con el nombre, la marca, el gramaje y el precio de las dos
puntas, y un veredicto por fila. Lo que el dueño necesita saber es **la tasa de
error**, no un ejemplo: si de 13 hay 3 mal, el cross-store a ciegas publica
basura el 23% de las veces y la respuesta es no encenderlo; si hay 0 mal, tu caso
del multipack es el borde conocido y hay por dónde empezar.
  * **Mirá también el `brand` y el gramaje del nombre**, que es lo que delató tu
    caso: 56 g contra un pote de 50 unidades.
  * Y decí **de qué tiendas** salen los pares: si las 13 son del mismo par de
    tiendas, el número no generaliza.
  * 🔴 **No propongas tocar `catalog/identity.py` ni escribas la guarda.** La
    decisión es del dueño y la regla 6 ya dice qué hacer ante la duda: no agrupar.
    Tu trabajo es el número.
  * Después de las ~16:56 vas a tener los GTIN de jumpseller en la base y los
    pares pueden pasar de 13 a 17. **Medí los 13 primero** y, si la pasada ya
    corrió cuando llegues, medí los que haya y decí cuántos son.

ESTADO, MEDIDO HOY 12:00 UTC
  * **63 migraciones aplicadas. 47 tiendas, 824 llaves, 18 categorías.**
    Se desplegaron las cinco: 60 casaroyal, 61 volkanica, **tu 62**, 63
    tecnoplaza y 64 asics.
  * **Las siete tiendas nuevas nacieron con `publish_enabled = FALSE`**, así que
    `biopetshop`, `todoparasumascota` y `lamascota` ingieren desde la pasada de
    las ~16:56 y no publican hasta que el dueño las abra.
  * ⚠️ **Tu despojo del apóstrofo NO está desplegado**: vive en tu rama sin
    mergear. O sea la primera ingesta de jumpseller va a entrar con el GTIN
    **crudo** (51,8%), no con el 87,9%. No es un problema —`upsert_listing`
    actualiza el `gtin_raw` en la pasada siguiente— pero si medís cobertura
    después de las 16:56 vas a ver el número viejo. **No lo confundas con un
    bug tuyo.**
  * El tema `mascotas` sigue **sin cablear**: falta el `message_thread_id`.
  * Máximo global de migración: **64**. Libre el **65**. Barré igual.

QUÉ NO TOCAR
  * `catalog/identity.py`, `scrapers/base.py`, `curation/ranker.py`, CLAUDE.md.
  * **Ninguna migración aplicada, ni sus comentarios** — ahora las 63 lo están.
  * 🔴 **Nunca aplicar migraciones ni reiniciar servicios.**
  * ⚠️ El agente 2 puede estar consumiendo `jumpseller_family` para artesanos:
    coordinen antes de tocar ese archivo.

CÓMO SE TRABAJA ACÁ
  * **Si un número de un documento decide tu trabajo, re-medilo** — y esta vez el
    documento vencido era mi prompt. Cuando algo que te paso contradice la base,
    **gana la base**. Mirá `schema_migrations` antes de editar un `.sql`, aunque
    yo te diga que está pendiente.
  * **Verificá el efecto, nunca el mensaje.**
  * **No commitees a `main` ni pushees.**
  * **Avisá cualquier decisión que tomes por tu cuenta.** Honestidad 100%.
```
