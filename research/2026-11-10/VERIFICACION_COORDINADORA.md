# Verificación coordinadora — 2026-11-10, medido contra producción

Todo lo de acá se midió contra la base `:5436` y contra la red el 2026-11-10
entre las 14:50 y las 15:15 UTC. Los números que corrigen un documento están
marcados. Método: medir lo que el sistema ya produjo, no deducirlo.

## Estado, contra lo que decían los documentos

| | documento | medido | |
|---|---|---|---|
| Tiendas activas | 38 | **38** | ✅ |
| Tiendas que publican | 35 | **35** (`abc`, `spacestore`, `tricot` en FALSE) | ✅ |
| Llaves activas | 813+ | **815** | corrige |
| Categorías | 17 | **17** | ✅ |
| Listings activos | 151.546 | **156.195** | corrige, +4.649 |
| Migraciones aplicadas | "57" | **56 filas**, máximo `57_lider` | corrige |
| Piso de historia | 10 días | **10 en las 17** | ✅ |

⚠️ **"57 migraciones aplicadas" es falso y la confusión es de nombre contra
cuenta**: hay **56 filas** en `schema_migrations` y el archivo de número más alto
es el `57_`. Cuadra porque la 49 nunca se escribió (01-48 + 50-57 = 56).

## El canal: el volumen del 9-nov era 97, no 72

    2026-11-01  14      2026-11-06  23
    2026-11-02  25      2026-11-07  22
    2026-11-03  25      2026-11-08  23
    2026-11-04  34      2026-11-09  97   ← el documento decía 72+
    2026-11-05  25      2026-11-10  47   (a las 15:00 UTC, aún abriendo)

El 72 no estaba mal medido: estaba medido **antes de que el día cerrara**. Es el
mismo error de método que el "cero del 6-nov", y la lección es la misma — un
contador de un día en curso no es el total del día.

**La cuota ya es el limitante en la mitad de los temas.** El 9-nov cuatro temas
cerraron **clavados en 20/20**:

    tema          9-nov   10-nov (15:00 UTC)   cableado
    deporte        20/20        14              sí
    ferreteria     20/20         5              sí
    supermercado   20/20        14              sí
    tecnologia     20/20        14              sí
    vestuario      11/20         0              sí
    hogar           6/20         0              sí
    belleza         0/20         0              sí
    viajes          0/20         0              sí

🟢 **`hogar` y `vestuario` en 0 hoy no son un bug del ranker ni de la cuota: no
tienen un solo candidato aceptado en 12 h.** Medido sobre `deal_candidates`: de
260 aceptados, 133 van a `deporte`, 76 a `tecnologia`, 46 a `supermercado` y 5 a
`ferreteria`. Cero para `hogar`, `vestuario`, `belleza` y `viajes`.
El limitante de esos cuatro es **el detector**, no el reloj ni el tope.

## Dos `reject_reason` que CLAUDE.md no documenta

La regla 7 lista seis valores. En las últimas 12 h la base tiene **ocho**:

    threshold    27.962      cooldown       156
    refurbished   1.763      above_floor     58
    ramp            752      server_hw       27
    out_of_stock    204      (accepted)     260

`refurbished` y `server_hw` **no están en la lista de la regla 7**. No es un bug
—son guardas nuevas— pero la lista del CLAUDE.md está vencida.

## 🔴 El bloqueo real: la 57 aplicada no existe en ningún commit

El chequeo 1 contra `schema_migrations`:

    árbol                     archivos  mismatch  pendientes
    ofertoon (main)                 56         0  --
    ofertoon-bloqueadas             57         1  60
    ofertoon-coord                  56         1  --
    ofertoon-expansion              45         0  --
    ofertoon-mercadopago            58         1  58, 59
    ofertoon-pcx-historial          46         0  --
    ofertoon-piso10                 56         1  --
    ofertoon-unimarc                49         0  --

    57_lider_abarrotes_aseo.sql   árbol 05834819…   base 012b7ad4…

**La versión que corre en producción está sin commitear en el árbol de trabajo de
`main`.** Los cuatro árboles que nacieron del commit llevan la versión vieja, y
un checksum distinto en un archivo ya aplicado **bloquea toda aplicación
posterior** — o sea la 58, la 59 y la 60 no se pueden aplicar desde ninguno de
esos árboles.

El diff no es cosmético:

    publish_enabled   FALSE → TRUE      (decisión del dueño del 9-nov)
    grupos activos    5 → 2             (999 URLs; PASS_WINDOW=2 h)

Verificado en la base, que es lo que decide: `lider` tiene `publish_enabled=TRUE`
y **2** llaves (`aceites-y-aderezos`, `detergentes`). Gana el árbol de trabajo.

🟢 `scrapers/stores/lider.py` también está sin commitear, pero su diff es **solo
docstring** (2 líneas): el código desplegado y el commiteado se comportan igual.
El único riesgo es el checksum.

## Líder: las cifras del agente 2 son exactas

    listings activos        575
    corridas                4, todas `ok` (2 por llave)
    items_ok              1.145  (aceites 640 + detergentes 505)
    última corrida        2026-11-10 05:28 UTC

Primer día posible de publicación: **18-nov** (10 días distintos con stock). Es
una fecha mínima, no una garantía de oferta.

## Números de migración — sin duplicados

Barrido de los ocho árboles: **cero** números con dos nombres distintos.
Máximo global **60** (`60_casaroyal`, en `ofertoon-bloqueadas`, sin commitear).
**El próximo libre es el 61.**

    58_mascotas_categoria_y_tema.sql     ofertoon-mercadopago (commiteada)
    59_mascotas_dandipet_petvet.sql      ofertoon-mercadopago (commiteada)
    60_casaroyal_almacenamiento.sql      ofertoon-bloqueadas  (SIN commitear)

## Adapters — con caso de control

Sobre `main`: **38/38** de la base resuelven. Los tres pendientes **no**, y es lo
esperado: viven en los árboles de los agentes.

    scrapers.stores.casaroyal:CasaRoyalAdapter      ModuleNotFoundError  (60)
    scrapers.stores.shopify_family:PetvetAdapter    AttributeError       (59)
    scrapers.stores.woo_family:DandipetAdapter      AttributeError       (59)

Sobre `ofertoon-mercadopago`: petvet y dandipet **✅ resuelven**, casaroyal no.
Caso de control (`scrapers.stores.no_existe`): **falla con `ModuleNotFoundError`**
en los dos árboles, así que la sonda no es un falso verde.

⚠️ Confirma el §Pasos 1.3: las subclases de familia **tienen** que estar en la
imagen. Aplicar la 59 sin el código de `mercadopago` deja esas llaves en `failed`
cada pasada.

### Y un falso verde que produje yo

Mi primera sonda de checksums salió con **exit 0 y cero líneas**: le faltaba la
llamada `asyncio.run(main())`. Definía la verificación y no la ejecutaba. Un
`$? == 0` sin salida se lee como "todo bien". Es exactamente el modo de falla que
el repo paga, y lo encontré solo porque esperaba una tabla.

## El MCP de Jumpseller: el 405 es real, con dos matices

Re-medido antes de pasarle el prompt al agente 3, porque es el número que decide
su trabajo:

    GET lamascota.cl/api/mcp          → 405
    GET biopetshop.cl/api/mcp         → 301 → www → 405
    GET todoparasumascota.cl/api/mcp  → 301 → www → 405

✅ El endpoint existe y rechaza GET en las tres.
⚠️ **Dos de las tres necesitan `www.`** — un 301 que, sin seguir, se lee como
"no existe".

Y el `robots.txt` de `lamascota.cl` volcado completo **confirma la corrección del
prompt**: el bloque `User-agent: *` **no declara `Crawl-delay`**. El 60 está bajo
`SemrushBot`, y hay otro bloque de 10 compartido por doce bots y uno de 5 para
`PetalBot`. Varios `User-agent:` seguidos comparten bloque — la trampa exacta.

🟢 **`/api/mcp` no está prohibido.** Los `Disallow` de `/api/` son
`/api/analytics/`, `/api/cart` y `/api/cart/`. Sondearlo está permitido.

## El tier `ferre` — la decisión abierta #4, confirmada

    tier_id  slug   gate_enabled  channel_id          categorías
    1        vip    True          -1003735174401      17
    2        ferre  False         (vacío)             2

Las 2 categorías del tier `ferre` (`ferre-herramientas`, `ferre-jardin`) tienen
**`topic_id` NULL**. Hoy es inocuo —gate apagado y sin canal— pero **duplica
filas en cualquier consulta que una `telegram_tier_categories` sin filtrar por
tier**, que es cómo aparecieron como `(SIN TEMA)` al medir los temas.

## Pasada en vuelo: no hay

    última corrida global   2026-11-10 06:38:56 UTC
    ahora                   2026-11-10 14:59 UTC
    corridas últimos 10 min 0

Ciclo de 12 h ⇒ la próxima cae **~18:38 UTC**. Hay ventana para desplegar sin
cortar una pasada, y es la razón por la que conviene hacerlo antes de esa hora.

## La aritmética del `--once`, resuelta — y esta vez NO corresponde

Primero corregí un error mío: tomé `max(started_at)` como el inicio de la última
pasada, y es la **última corrida** de esa pasada. Agrupando por huecos >45 min:

    pasada  inicio            última corrida   corridas  duración
    6       09-nov 04:22:55   09-nov 06:33:37       887   131 min
    7       09-nov 16:33:37   09-nov 20:50:50     1.628   257 min
    8       10-nov 04:33:37   10-nov 06:38:56       815   125 min

El ciclo se ancla al **arranque**: 16:33:37 + 12 h = 04:33:37 exacto. Entonces

    próxima pasada    10-nov ~16:33 UTC
    ahora             10-nov  15:25 UTC

🟢 **`espera_hasta_proxima` lee la última pasada de la BASE, no el arranque del
proceso** (`runner.py:472`, y su docstring lo documenta: anclarlo al proceso metía
una pasada extra por cada `up --build`). O sea **reiniciar no reinicia el reloj**.

**Conclusión: si se despliega antes de las 16:33 UTC, el `--once` NO corresponde.**
El runner duerme ~1 h y arranca su pasada en horario, ya con la imagen nueva.
Dispararlo a mano agregaría una pasada de ~2 h de tráfico sin ganancia, que es
justo el sobremuestreo que ese docstring existe para evitar.

⚠️ **Pero la ventana se cierra ~16:33.** Desplegar después es recrear encima de
una pasada en vuelo — el modo de falla que `runner.pasadas_flacas` vigila y que
cortó 79 de ~800 corridas el 9-nov. Después de las 16:33 hay que **esperar a que
termine** (~18:40) en vez de forzar.

## Qué queda para el dueño, en orden

1. 🔴 **Commitear la 57 que corre en producción** (está sin commitear en `main`).
   Sin eso, la 58, la 59 y la 60 no se pueden aplicar desde ningún árbol.
2. **Integrar y desplegar una vez**: el código de mascotas de `mercadopago` tiene
   que estar en la imagen **antes** de aplicar la 59, o sus llaves quedan
   `failed` cada pasada.
3. **Casa Royal (60) está sin commitear** en `ofertoon-bloqueadas`: hoy no
   sobrevive a un `git worktree remove`.
4. Cablear el `message_thread_id` de `mascotas` y decidir el backfill.
