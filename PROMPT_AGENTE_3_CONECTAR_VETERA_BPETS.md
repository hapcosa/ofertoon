# Prompt — agente 3: conectar vetera y bpets — el prerrequisito ya está. 2026-11-25 ~15:10 UTC

Pegá lo que está dentro del bloque.

---

```
Sos el agente que arregló la captura por producto en las tres familias
(Falabella, Cencosud, Shopify). El dueño decidió: **conectá `vetera.cl` y
`bpets.cl` ahora.** Tu fix de `shopify_family.py` (`266a060`, ya mergeado a
`main`) es justo el prerrequisito que esto necesitaba — sin él, el primer
centinela real de cualquiera de las dos se hubiera llevado la página
entera en silencio.

    cd ~/servicios/ofertoon-centinela
    git fetch /home/donaldchavez/servicios/ofertoon main
    git merge --ff-only FETCH_HEAD

LO QUE YA ESTÁ INVESTIGADO — no lo repitas, partí de acá
`INVESTIGACION_mascotas.md` (2026-11-09) ya contestó las doce preguntas para
las dos. Resumen de lo que importa para conectar:

  * Las dos son `shopify_family`, paginan por `?page=N&limit=250`, cierran
    con `{"products": []}`. Sin `robots.txt` que las bloquee, sin 403/429
    con `DEFAULT_USER_AGENT`.
  * Orden estable, cobertura 1.000 en dos recorridos completos:
    `vetera.cl` 539/539, `bpets.cl` 1.000/1.000 (el catálogo real es 1.328,
    la muestra midió 1.000).
  * **Una sola llave por tienda, catálogo completo** — no hace falta elegir
    categorías disjuntas: la categoría interna de cada tienda no importa
    porque las dos van enteras a `mascotas` (la categoría ya existe,
    migración 58, θ 0.250 sin calibrar, tema ya cableado con
    `message_thread_id`). Confirmá el handle exacto de la colección
    "catálogo completo" contra `/collections.json` de cada tienda —el doc
    no lo deja escrito literal, así que verificalo en vivo antes de
    escribir la fila.
  * Sin GTIN en ninguna (0 de 5.042 variantes con `barcode` en toda la
    familia Shopify) — esperado, no es bloqueante (regla 6).
  * `price_normal` existe pero no se usa para el descuento (regla 1); no
    hace falta nada especial ahí.
  * Centinelas conocidos, usalos en el fixture: `vetera.cl` 2 productos a
    **$9.999.999** (VETPLUS SAMYLIN MEDIUM/SMALL BREED); `bpets.cl` 12 a
    **$1.111.111** (Synoquin ×4, Samylin ×3, PROMAX ×3, Coatex, Cystaid).
    Tu guarda de `shopify_family.py` ya los filtra — el fixture tiene que
    probarlo con datos reales de estas dos tiendas, no solo el genérico que
    ya escribiste.
  * **Decisión de producto ya tomada, no la reabras**: los medicamentos
    veterinarios entran al canal (2026-11-10). `vetera` es 67% fármaco y
    marca propia (510/539 vendor "Vetera") — no es motivo para excluirla.

LO QUE TENÉS QUE DECIDIR VOS, INVESTIGANDO, NO ADIVINANDO
  * **`emitir_por_producto`**: ¿tiene sentido en estas dos, o conviene por
    variante? El centinela de `vetera` es el precio del PRODUCTO completo
    (no una talla/presentación puntual) — es el mismo patrón que ya
    probaste con el fixture de Lippi en tu test de Shopify. Mirá si estas
    tiendas tienen variantes reales (presentación, peso) que importen para
    el detector, o si son mayormente un producto = una variante.
  * Si alguna de las dos declara `MAX_PLAUSIBLE_CLP` en algún otro producto
    legítimo caro (medicamentos veterinarios importados pueden ser caros),
    confirmá que no choca con el techo global antes de dar por buena la
    conexión.

IMPLEMENTACIÓN
  1. Subclases en `scrapers/stores/shopify_family.py` (`slug`, `base_url`,
     la llave de catálogo completo) — mismo patrón que las 7 que ya
     existen. Es código chico, no "solo la fila": reconstruí la imagen
     antes de migrar (paso 7 más abajo).
  2. Fixture con payload real de cada tienda: productos en stock, al menos
     uno agotado, y los centinelas conocidos de cada una.
  3. Tests de contrato: que las dos lleguen a `RawProduct` con los campos
     esperados, que el centinela se filtre con datos reales de cada tienda
     (no el genérico), control de agotados.
  4. Migración numerada — **barré el número justo antes de escribirla**,
     no asumas que el 80 sigue libre:

         cd ~/servicios && find ./ofertoon ./ofertoon-* -maxdepth 2 -path '*/migrations/*.sql' \
           -printf '%f\n' | grep -oE '^[0-9]+' | sort -n | tail -1

     La fila de `stores` nace con **`publish_enabled = FALSE`** (fuera del
     `ON CONFLICT DO UPDATE`), fecha de conexión anotada en el header, fecha
     de evaluación = conexión + 30 días. `store_categories` apunta a
     `mascotas` (la categoría ya existe, no hace falta crearla).
  5. **No cambies nada de `telegram_topics` ni `telegram_tier_categories`**
     — el tema `mascotas` ya existe y ya tiene `message_thread_id`
     cableado; esta migración solo agrega las dos tiendas y sus llaves.
  6. Test de disjunción: no hace falta elegir entre categorías internas
     (una sola llave cada una), pero sí verificá que ninguna de las dos
     comparte SKU con las cuatro llaves de mascotas que ya alimentan la
     categoría (jumbo, santaisabel, tottus, unimarc) — es poco probable
     entre un supermercado y una veterinaria, pero la regla es medir, no
     asumir.

LO QUE **NO** HAY QUE HACER
  * **No apliques la migración ni reconstruyas la imagen de producción.**
    Preparala completa (código + fixture + tests + migración) en tu rama,
    commiteá, y avisame — yo coordino el build + aplicación + apertura de
    `publish_enabled` cuando corresponda, junto con el resto de lo que ya
    está esperando el mismo despliegue.
  * **No toques `telegram_topics`/`telegram_tier_categories`** — el tema ya
    existe.
  * **No reabras la decisión de los fármacos veterinarios.**
  * **No toques** `scrapers/runner.py`, nada de Líder
    (`scrapers/stores/lider.py`, migraciones 77-79), `falabella_family.py`
    ni `cencosud_family.py` — esos hilos ya están cerrados.

CÓMO SE REPORTA
  * **Las doce preguntas, o decí explícitamente cuáles ya estaban
    contestadas y cuáles verificaste de nuevo.**
  * Un veredicto tiene fecha — el handle de colección que confirmes en vivo
    hoy puede no ser el mismo que cuando se escribió el doc de hace 16 días.
  * Honestidad 100%, cero condescendencia. Español, directo, sin preámbulos.
```
