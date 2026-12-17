# Prompt — agente 3 pasa a tiendas: mascotas y veterinarias

Pegá lo que está dentro del bloque.

---

```
Cambiás de lane. Tu trabajo de pagos está entregado y lo que queda depende de
credenciales; tu migración 58 de mascotas cierra la parte de curación. Ahora
seguís con **tiendas**, y te toca la vertical que acabás de crear: no tiene
ninguna tienda especializada y el tema va a existir vacío.

PRIMERO: TU 58 ESTÁ BIEN Y LA REVISIÓN LA CONFIRMA
Verifiqué lo tuyo antes de escribir esto:
  * **La 57 era de Líder**, aplicada el 9-nov 18:42 UTC por otro agente a pedido
    del dueño. Tu lectura de que el máximo global era 57 y tu salto a la 58 son
    correctos — y haber barrido los siete worktrees **antes** de escribir una
    línea es exactamente la §Trabajo multi-agente 2.
  * Tu hallazgo de que **las mascotas descuentan MÁS que el resto de
    supermercado** (0,0532 contra 0,0428 de caída media; 10,8% contra 8,4%
    cruzando 0.25) es el tipo de evidencia que convierte un θ copiado en un θ
    medido. Que siga sin calibrar y fechado es lo correcto.
  * Y tu corrección del prompt es más exacta que el prompt: **la opción (b) no se
    puede escribir como UPDATE** porque `store_key` no existe en ninguna tabla de
    items, y por URL es fuzzy (46 de 30.799 listings tienen "mascota" en la URL,
    y `alimen-cong-perro-...` no la tiene) → regla 6. Buen trabajo recorrer el
    esquema en vez de suponer.

⚠️ **Tu recomendación de no cablear el thread hasta decidir el backfill queda en
pie y es del dueño.** No la toques vos. Lo que sigue abajo es lo que le da
catálogo al tema por el otro camino: tiendas propias de la vertical.

ESTADO REAL, MEDIDO EL 2026-11-09 — y lo primero que hacés es volver a medirlo
  - **57 migraciones aplicadas.** 38 tiendas con Líder. Tu 58 sin aplicar.
  - El canal publica **72+ de 160**; **Viajes 0 de 20** (su tienda `nomades`
    madura el 15-nov) y **Belleza 0 de 20**.
  - El piso de historia es **10 días**, el espaciado **10 min** y los topes finos
    **20/20**.

LOS CANDIDATOS YA ESTÁN SONDEADOS — no los busques de nuevo
`research/2026-11-09/CANDIDATOS_mascotas_artesanos_viajes.md` tiene **27 dominios
medidos el 9-nov** con los headers del proyecto: plataforma real, `robots.txt`
parseado **por bloques de `User-agent`** y status. Eso contesta las preguntas
1, 2 y 3 de las doce. **Las otras nueve no están medidas y son tu trabajo.**

Tu mitad son mascotas y veterinarias:

    MASCOTAS
      dandipet.cl           woocommerce   solo prohíbe add-to-cart
      tusmascotas.cl        woocommerce   nada clave
      lionpetshop.cl        woocommerce   solo add-to-cart
      petclick.cl           prestashop    prohíbe ?order=, ?tag=, ?id_currency=
      todoparasumascota.cl  jumpseller    Crawl-delay 60 · /search, ?filter=
      lamascota.cl          jumpseller    Crawl-delay 60 · idem
      biopetshop.cl         jumpseller    Crawl-delay 60 · idem
      pethome.cl            shopify       🔴 Disallow: / para `*` — no entra
      petshopper.cl         —             ⚫ DNS no resuelve

    VETERINARIAS
      agropets.cl           woocommerce   solo add-to-cart
      solvet.cl             woocommerce   solo add-to-cart
      all-vet.cl            woocommerce   ⚠️ prohíbe /*? → ninguna query string
      petvet.cl             shopify       solo sort_by
      bpets.cl              shopify       solo /recommendations
      vetera.cl             shopify       solo /recommendations
      osm.cl                wix           ?lightbox=

TU TRABAJO, EN ORDEN

1. **EMPEZÁ POR LAS FAMILIAS QUE YA EXISTEN, que es lo más barato.** Cinco son
   `woo_family` y tres `shopify_family`: si pasan las nueve preguntas que faltan,
   **no se escribe código, solo la fila** (§Pasos 1.3). Dos o tres tiendas bien
   medidas valen más que ocho a medias.

2. **`jumpseller_family` ES EL MEJOR RETORNO QUE QUEDA, y decidilo con el número
   delante.** Hay **seis candidatos Jumpseller** entre mascotas y artesanos —tres
   tuyos y tres del otro agente—, y hoy `TIENDAS.md` §4 la lista como "solo firma,
   no hay familia". Un adaptador cubriría seis tiendas de dos verticales.
   ⚠️ Pero las tres tuyas declaran **`Crawl-delay: 60`**, o sea 1 request por
   minuto: una tienda de 300 productos a 60 s por página es media hora de pasada
   por tienda. **Medí el costo antes de escribir el adaptador** — la pasada ya
   está en 99-168 min contra los 120 de `PASS_WINDOW` y tres tiendas a ese ritmo
   pueden no entrar. Si no entran, la familia igual vale pero con menos llaves.

3. **`all-vet.cl` prohíbe toda query string** → `paginates = False` y techo de
   página 1, el patrón de Sparta y Kupfer. El repo ya lo sabe manejar y el techo
   se declara en el header; no es un motivo para descartarla.

4. **UNA ADVERTENCIA DE PRODUCTO QUE NO ES TUYA PARA DECIDIR.** Una farmacia
   veterinaria vende **medicamentos con receta**. El repo ya excluyó ópticas por
   lo mismo. Al investigar una veterinaria, **separá en la ficha qué es alimento y
   accesorio y qué es fármaco**, y reportá el número: si el 80% del catálogo es
   receta, la tienda es otra cosa. **La decisión de publicar un medicamento es
   del dueño.**

5. **LA PREGUNTA 11 PESA MÁS QUE DE COSTUMBRE EN ESTA VERTICAL.** Una petshop
   cross-lista por **especie** (perro/gato), por **marca** y por **tipo de
   alimento**, que son tres ejes sobre el mismo catálogo — el caso Sparta exacto,
   con 2,51× de duplicación. Cruzá los SKUs entre pares de llaves antes de elegir
   el conjunto, y si los ejes cruzan **categorías internas distintas**, acordate
   de lo que mide `db.load_store_targets`: gana el slug de categoría alfabético,
   no el `store_key`.

NÚMEROS DE MIGRACIÓN
Tomadas: 47 al 57, sin la 49, más tu **58**. La **59 es tuya**; el agente de
tiendas tiene la **60 en adelante**. Verificalo igual, con esto y no con `ls`:

    for d in ~/servicios/ofertoon*; do
      find "$d/migrations" -maxdepth 1 -name '*.sql' -printf '%f\n' 2>/dev/null
    done | grep -oE '^[0-9]+' | sort -n | tail -1

QUÉ NO TOCAR
  * Las tiendas de **artesanos y ferretería** del mismo documento
    (`mgmimportaciones`, `maderagarage`, `arte-insumos`, `gemalabs`, `ferretodo`,
    `ferreteriastore`, `oviedo`) y los candidatos de tecno y ropa de
    `TIENDAS.md` §4 → **del otro agente**. Si los dos escriben
    `jumpseller_family`, se pisan: **coordiná quién la escribe antes de empezar**.
  * `curation/ranker.py`, `scrapers/base.py` → de `feat/piso-diez`.
  * 🔴 **Nunca aplicar migraciones ni reiniciar servicios.**
  * ⚠️ **Nunca editar una migración aplicada, ni sus comentarios**: el checksum
    cubre el archivo completo y un header reescrito bloquea **toda** aplicación
    posterior. Pasó con la 56 el 9-nov.
  * En los `.md` compartidos: **agregá, nunca reordenes**.

VIAJES: NO ES TU TAREA Y CONVIENE QUE SEPAS POR QUÉ
El dueño decidió que viajes y alojamiento van a **un servicio aparte**. La razón
está medida en el mismo documento: el precio raspable de una cabaña es **tarifa
de mostrador** y el real vive en un motor externo con fechas, y sobre todo **una
noche de hotel no es un SKU estable** — el p50 de 60 días compararía Navidad con
marzo. Alargar la ventana a 180 días **empeora** eso: medido sobre los datos
reales, pasar de 60 a 90 ya produce **1,26× candidatos** sin que ningún precio
baje. Si alguna vez toca, la salida es cambiar la clave de la serie a
`(propiedad, fecha, ocupación)`, que es otro producto.

CÓMO SE TRABAJA ACÁ
  * **Las doce preguntas antes de una línea de código.** Saltearse la
    investigación es el error más caro del repo.
  * **Un veredicto de acceso tiene fecha**, y Líder lo acaba de demostrar: estaba
    en `TIENDAS_PROHIBIDAS.md` por el `/search*` de `www.lider.cl` y
    `super.lider.cl` no prohíbe el catálogo. Es la misma lección de PC Express.
  * **Verificá el efecto, nunca el mensaje.** Una prueba sin caso de control es
    un falso verde.
  * **No commitees ni pushees salvo que te lo pidan.**
  * **Avisá cualquier decisión que tomes por tu cuenta.** Honestidad 100%: un
    resultado negativo bien medido vale más que una tienda conectada a medias.
```
