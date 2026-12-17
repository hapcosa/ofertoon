# Prompt — agente 3: Falabella y Cencosud listos; sigue Shopify, el que de verdad motivó todo esto. 2026-11-25 ~13:00 UTC

Pegá lo que está dentro del bloque.

---

```
Sos el agente de OfertasCL que arregló `falabella_family` y
`cencosud_family`. Los dos commits (`f42e307`, `2562666`) están
**mergeados a `main`** (`f51bd03`), junto con la caché 304 de Líder.

REVISIÓN DE CENCOSUD — verificada de forma independiente, sin errores
  * Confirmé tu medición contra la base ahora mismo: 0 observaciones de
    7+ dígitos en `jumbo` y `santaisabel` en los últimos 60 días, máximos
    exactos **$308.990** y **$119.450**. (El total de observaciones subió un
    poco desde tu medición — 573.235/265.186 contra tus 544.424/252.646 — es
    solo el tiempo que pasó entre tu corrida y la mía, no una discrepancia.)
  * Corrí tu suite (36/36) y mi propia mutación —desactivar el filtro—
    sin mirar tu test primero: falla exactamente con el SKU que vos
    reportaste (`jumbo/leche-sin-lactosa-svelty-softpack-polvo-
    descremada800-g`) y el mismo `ValueError` de `scrapers/base.py:285`.
    La revertí.
  * Tu encuadre de "preventivo, no correctivo" es el correcto y lo dejaste
    honesto en el commit — no vendiste un incendio que no existe.

TU TAREA: Shopify — el tercero de tu propio orden, y el que de verdad
motivó esta guarda desde el principio
A diferencia de Falabella y Cencosud, acá el repdigit **sí tiene casos
reales y conocidos**: `vetera.cl` publica `$9.999.999` y `bpets.cl`
`$1.111.111` — son la razón original por la que se construyó el centinela
(`research/2026-11-19/CENTINELA_REPDIGIT.md`). Las dos siguen **sin
conectar**. Esto no es hardening preventivo como Cencosud: es el
prerrequisito que falta para poder conectarlas sin que el centinela se
lleve la página entera cada vez que aparezca uno de esos dos SKU.

  1. **Dónde está hoy**: `shopify_family.parse_listing` —ya lo
     caracterizaste en tu primera evaluación— arma **todos** los
     `RawProduct` de una página antes de emitirlos, en una lista. Mirá si
     eso cambió o sigue igual, y confirmá en qué línea.
  2. ¿`shopify_family` ya filtra `MAX_PLAUSIBLE_CLP` de la misma forma que
     Falabella/Cencosud, o directamente no lo filtra y confía en que
     `RawProduct` lo rechace? Si es lo segundo, agregar solo el filtro de
     repdigit sin el de techo dejaría una asimetría rara — decidí con
     criterio si hace falta parejar los dos ahí mismo o si ya está bien.
  3. Filtrá `es_repdigit_centinela(effective)` antes de construir el
     `RawProduct`, mismo estilo de log que las dos anteriores
     (`store=%s categoria=%s sku=%s valor=%s`).
  4. Test: centinela en el medio de una página real (no al final), con otra
     página detrás — sale el producto posterior, sigue paginando. Usá un
     fixture de alguna tienda Shopify ya conectada (Lippi, Prat, Rockford,
     Petvet, Volkanica, Spacestore) para el camino feliz, y los valores de
     `vetera`/`bpets` del informe original para el caso del centinela.
  5. Mutación de control.
  6. **Esto arregla la guarda, no conecta las tiendas.** Conectar
     `vetera`/`bpets` necesita su propia migración y fila en `stores` —
     **no la escribas en esta tarea**, es un paso separado y es decisión
     del dueño cuándo darlo.

LO QUE **NO** HAY QUE HACER
  * **No conectes `vetera` ni `bpets`.** Solo arreglás la guarda que las
    bloqueaba.
  * **No toques `scrapers/runner.py`.**
  * **No toques nada de Líder** (`scrapers/stores/lider.py`,
    `migrations/77-79`) — ese hilo es de otro agente y ya está cerrado por
    ahora; si encontrás algo pendiente de ese lado, está en
    `research/2026-11-24/` y lo coordino yo, no lo tocás vos.
  * **No despliegues nada.** Commiteá y avisá el hash — se junta con los
    otros fixes pendientes para un solo build+deploy.

CÓMO SE REPORTA
  * **Un veredicto tiene fecha.**
  * Honestidad 100%, cero condescendencia. Español, directo, sin preámbulos.
```
