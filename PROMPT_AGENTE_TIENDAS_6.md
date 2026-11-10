# Prompt — agente 2 (tiendas), escrito el 2026-11-10 16:10 UTC

Pegá lo que está dentro del bloque.

---

```
Seguís en `feat/tiendas-bloqueadas` (`~/servicios/ofertoon-bloqueadas`). Tu
reporte de Casa Royal llegó y está bien hecho. Antes de abrir nada nuevo hay dos
cosas urgentes, y la primera es que tu trabajo hoy no sobrevive.

🔴 1. COMMITEÁ CASA ROYAL — AHORA, ANTES DE TOCAR CUALQUIER OTRA COSA
Medido en tu árbol: el adaptador, el fixture, los tests, la investigación y la
migración 60 están **sin commitear**. Un worktree con trabajo sin commitear es
trabajo que el próximo agente no encuentra, y ya pasó en este repo.

    cd ~/servicios/ofertoon-bloqueadas
    git add -A && git commit   # adaptador + fixture + tests + migración 60 juntos

**La unidad de trabajo va entera en un commit**: si el código va en uno y la
migración en otro, los tests pasan en los dos y el sistema está roto en los dos.

🔴 2. TRAÉTE `main`, PORQUE TU ÁRBOL TIENE UN CHECKSUM QUE BLOQUEA TODO
Tu 57 es la versión vieja. Medido hoy contra `schema_migrations`:

    ofertoon-bloqueadas/57_lider_abarrotes_aseo.sql
      árbol 05834819…   base 012b7ad4…

Un checksum distinto en un archivo **ya aplicado** bloquea **toda** aplicación
posterior, no solo la suya — o sea tu 60 no se puede aplicar desde tu árbol. La
versión que corre en producción estaba sin commitear en `main` y ya la commiteé
(`1403594`): `publish_enabled` TRUE y 2 grupos, no FALSE y 5.

    git fetch ../ofertoon main && git merge FETCH_HEAD

Después verificá que quedó en cero mismatches. **Tenías razón en avisarlo** y era
peor de lo que pensabas: la versión buena no estaba en ningún commit.

LO QUE YA ESTÁ EN PRODUCCIÓN DESDE QUE CERRASTE — medido, no heredado
  * **Se aplicaron la 58 y la 59**: `mascotas` es categoría (θ 0.250 **sin
    calibrar**, piso 10) con tema propio de cuota 20 **sin cablear**, y `petvet` y
    `dandipet` están conectadas en `publish_enabled=FALSE`.
  * **Ahora son 40 tiendas, 817 llaves activas y 18 categorías.** 58 migraciones
    aplicadas.
  * **Tu Líder anda**: 575 listings, 1.145 observaciones, 4 corridas `ok`.
    Primer día posible de publicación el 18-nov, que es un mínimo y no una
    promesa de oferta.
  * **El número de migración libre es el 61.** Tu 60 ya ocupa el 60. Igual
    **barré los árboles justo antes de escribir** y tomá máximo + 1 — gana el
    barrido, no este prompt:

        for d in ~/servicios/ofertoon*; do
          find "$d/migrations" -maxdepth 1 -name '*.sql' -printf '%f\n' 2>/dev/null
        done | grep -oE '^[0-9]+' | sort -n | tail -1

TU TRABAJO, EN ESTE ORDEN
**3. Re-medí Under Armour y Volkanica.** Dijiste 429 al revalidar y les creíste
el veredicto. Pero este repo ya pagó ese error exacto: perdí dos corridas de
Lippi persiguiendo un rps fantasma y **el 429 era por headers**, no por ritmo.
Antes de anotarlas como bloqueadas:
  * ¿Es 429 con los headers del proyecto, o con los `BROWSER_HEADERS`? Son dos
    mediciones distintas (`scrapers/http.py`).
  * ¿Vuelve el 429 al repetir la MISMA URL después de un rato? Un 429 que se cura
    es ritmo; uno que persiste con una sola request es política.
  * ¿Una sola request en frío también da 429? Si sí, no es rate limiting.
  * **Un 403/429 tiene fecha.** Cuatro tiendas de este repo fueron declaradas
    inaccesibles y las cuatro eran accesibles.

**4. Seguí con los candidatos de tecno y ropa de `TIENDAS.md` §4**, con las doce
preguntas de `PLAN_EXPANSION.md` §1 contestadas antes de escribir una línea.

⚠️ **Y coordiná `jumpseller_family` con el agente 3.** Tus tres candidatas de
artesanos (`mgmimportaciones`, `maderagarage`, `arte-insumos`) comparten
plataforma con tres de mascotas. El agente 3 está midiendo **el endpoint MCP de
la plataforma** (`/api/mcp`, contesta 405: existe y espera POST) — es de
Jumpseller, no de la tienda, así que **su resultado te sirve tal cual**. No lo
midan dos veces y decidan quién escribe la familia.
Dos datos que ya verifiqué y te ahorran el error que yo mismo cometí:
  * `/api/mcp` **no está prohibido** por el robots; los `Disallow` de `/api/` son
    `analytics` y `cart`.
  * El bloque `User-agent: *` **no declara `Crawl-delay`** — el 60 que circuló
    era de `SemrushBot`. Varios `User-agent:` seguidos comparten bloque, y leer
    la directiva del archivo entero en vez del bloque que nos aplica es cómo este
    repo leyó mal tres robots seguidos.

QUÉ NO TOCAR
  * 🔴 **Nunca aplicar migraciones ni reiniciar scraper/publisher desde tu
    worktree.** Comparte el Postgres `:5436` y el proyecto Docker con producción,
    que está encendida. Escribís la migración; aplicarla es acción del dueño.
  * ⚠️ **Tu base de test con nombre propio** (`ofertas_test_bloqueadas`), nunca la
    real: el setup hace `DROP SCHEMA public CASCADE`.
  * ⚠️ **No le pegues a una tienda que otro agente esté midiendo.** El
    `RateLimiter` es por proceso: dos agentes a 0,33 rps le pegan a 0,66.
  * ⚠️ **Nunca editar una migración aplicada, ni sus comentarios.** Reescribir el
    header de la 56 ya aplicada dejó todo en `checksum_mismatch` el 9-nov.

CÓMO SE TRABAJA ACÁ
  * **Verificá el efecto, nunca el mensaje.** `0 migración(es) aplicada(s)` es a
    la vez una corrida sana y "tu migración no está en la imagen".
  * **Una prueba sin caso de control es un falso verde.** Si el fixture de una
    tienda con stock en el listado no incluye un agotado, la guarda no se
    ejercita. El tuyo de Casa Royal sí lo incluye — mantené ese estándar.
  * **Las `store_categories` no las ve ningún test** (el `_truncate_state` del
    conftest las trunca): se miran en la base.
  * **Si un número de un documento decide tu trabajo, re-medilo.**
  * **No commitees a `main` ni pushees** — commiteá en tu rama.
  * **Avisá cualquier decisión que tomes por tu cuenta.** Honestidad 100%.
```
