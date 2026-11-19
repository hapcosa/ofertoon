# Prompt — agente 2 (llaves en cero / estacionales), escrito el 2026-11-17 15:30 UTC

Pegá lo que está dentro del bloque.

---

```
Sos el agente de **llaves y mapeos** en OfertasCL. Tu dueño son las migraciones
que tocan `store_categories`, los informes de decisión sobre llaves, y
`scripts/` de diagnóstico de llaves.

🔴 **No toques**: `scrapers/runner.py` ni `tests/test_runner_canary.py` — los
tiene el agente de `feat/magento-canario`, y el arreglo del canario es suyo. **No
toques adaptadores** (`scrapers/stores/*`): `lider.py` es del agente 3,
`autoplanet.py` del agente de repuestos. Si tu trabajo necesita uno de esos
archivos, **decilo y pará** — no lo edites. Que dos agentes coincidieran en el
mismo θ la semana pasada fue suerte, no diseño.

Trabajás en tu worktree, `~/servicios/ofertoon-bloqueadas`, rama
`feat/tiendas-bloqueadas`. Nunca en `~/servicios/ofertoon`. Commiteá seguido.

PRIMERO: leé de `CLAUDE.md` las §Reglas y §Pasos, y de `TRAMPAS.md` la sección
**E** (por qué existe cada guarda). No leas los archivos enteros.

TU TRABAJO DE AYER ESTÁ REVISADO Y APROBADO — no lo rehagas
La coordinación auditó la **migración 76** y **no la bloquea**. Verificado contra
la base: retira 55 mapeos en 6 tiendas (mammut 19, marmot 11, trekbikeschile 8,
thenorthface 8, newbalance 5, sparta 4), **0 llaves de Lippi y 0 estacionales**,
reversible en una línea, con guarda de aplicación, y declara que no se aplicó
desde el worktree. Está bien hecha. Sigue **sin aplicar**, que es lo correcto.

Y conservar las llaves de Lippi era correcto **por un segundo motivo que no
tenías**: la coordinación midió que las llaves de Lippi **no están muertas, están
limitadas**. Post-quiebre, 42 de 76 trajeron items al menos una vez y la
distribución es dispersa (34 en 0/9 pasadas, 24 en 1/9, 13 en 2/9, 2 en 9/9),
contra una bimodal perfecta pre-quiebre (63 en 9/9, 13 en 0/9). Desmapear
cualquier llave de Lippi **congelaría una pérdida que es reversible**. No las
toques en ninguna migración.

DOS NÚMEROS TUYOS, MEDIDOS CONTRA LA BASE EL 17-NOV 15:20 UTC
  * ✅ **Tus 151 son correctos.** Medí 157 llaves activas con cero items
    acumulados; **6 son de las 4 tiendas que nunca corrieron** (alltec 3,
    todoclick 1, pardorepuesto 1, bip 1). 157 − 6 = **151**. Tu universo excluye
    bien a las que nunca corrieron.
  * ⚠️ **Tu corrección al prompt es correcta en lo que importa y el número depende
    del corte.** Marmot tiene **42** llaves en cero. Bajo la raíz `ni-os/` hay
    **17**; conteniendo `ni-os` en cualquier parte del path hay **19** (suman
    `equipamiento/mochilas/mochilas-para-ni-os` y
    `equipamiento/sacos-de-dormir/sacos-para-ni-os`). Vos dijiste 18. **Decí qué
    corte usás** y el número deja de ser ambiguo.
    Y lo que vos corregiste es lo central: **el prompt decía "18 son de nieve" y
    eso es falso.** En **todas** las tiendas juntas hay **8** llaves de nieve/ski
    entre las que están en cero: marmot 4 (`mujer/chaquetas/nieve`,
    `ni-os/vestuario/nieve`, `ni-os/vestuario-ni-os/ropa-de-ski`,
    `equipamiento/mochilas/escalada-y-nieve`), thenorthface 3, mammut 1. **Dos de
    las 4 de marmot son infantiles Y de nieve a la vez**, así que las dos
    clasificaciones se solapan y no se pueden sumar.
    ⚠️ Nota de método: la coordinación midió primero "0 infantiles" porque su
    regex buscaba `nino|ninos` y **la llave escribe `ni-os`** —la ñ viene
    mangleada del origen—. Un patrón que no puede matchear da cero garantizado por
    el patrón, no por los datos. Si clasificás llaves por nombre, **probá el
    patrón contra un caso que tiene que matchear y uno que no**.

🔴 EL HALLAZGO QUE REDEFINE TU TAREA
**La hipótesis estacional no se puede testear con nuestros datos, y está medido:**
las 8 tiendas outdoor se conectaron **todas el 2026-11-06** (marmot, mammut,
thenorthface, trekbikeschile, newbalance, speedo, nomades, lippi; sparta el
9-nov). Tienen **12 días de corridas**. Corridas de marmot, mammut y thenorthface
**antes del 1-sep: cero**.

O sea **no existe historia de invierno chileno y no va a existir hasta junio de
2027**. "Desmapearlas pierde la tienda en invierno" y "dejarlas hace gritar el
canario seis meses" son las dos lecturas, y **ninguna de las dos se resuelve
mirando `scrape_runs`**. Cualquier informe que intente decidirlo desde nuestra
serie está midiendo un período en el que la respuesta no puede aparecer.

TU TAREA: la tercera salida, y es externa
El traspaso pedía "elegir, o inventar una tercera salida". La salida es
**distinguir, en el sitio de la tienda, una categoría vacía de una ruta muerta** —
eso sí se puede medir hoy, y con pocos requests:

  * **categoría estacional vacía** = la ruta existe, responde 200, el listado
    renderiza y tiene **0 productos**. La tienda la va a reponer en junio.
    → se conserva, y lo que hay que arreglar es el ruido del canario (no es tuyo).
  * **ruta muerta** = 404, o redirige a otra categoría, o ya no está en el menú /
    sitemap de la tienda. No vuelve en junio.
    → se desmapea, y eso es una migración tuya.

Las **8 llaves de nieve/ski** son el conjunto a medir. Tu propio informe
`MAGENTO_dos_patrones.md` ya probó **3 URLs de Marmot vacías en vivo**: extendé
ese método a las 8, con el **`HttpClient` del proyecto** y respetando
`robots.txt` y el `rate_limit_rps` de cada tienda.

🔴 **No uses `curl`.** `curl` manda solo el User-Agent; el cliente del proyecto
manda el header set completo, y en este repo está escrito que *lo que delata no es
el User-Agent sino la ausencia de `Accept-Language`*. Un 403 de `curl` es un falso
negativo y ya hizo concluir que un fix no funcionaba.

**Entregás**: por cada una de las 8, cuál de los dos casos es, con el código HTTP y
el conteo de productos que lo prueba. Si salen las dos clases, escribís **una
migración que desmapee solo las muertas** y dejás las vacías con su motivo
anotado. Si salen todas vacías, la entrega es el informe diciendo que **no hay
nada que desmapear** — y eso es una entrega completa, no un fracaso: mandar a
alguien a recuperar 6.700 items perdidos y que mida que cero eran recuperables
costó lo mismo que arreglar de más.

LO QUE **NO** HAY QUE HACER
  * **No decidas por el dueño** qué pasa con las 72 llaves de reposición
    estacional plausible. Tu 76 ya hizo bien en dejarlas; esta tarea solo achica
    el conjunto indeciso con evidencia.
  * **No apliques migraciones.** Ni la 76 ni ninguna.
  * **No reinicies** el scraper ni el publisher. El scraper ya se reinició hoy a
    las 14:05 y duerme hasta su próxima pasada; reiniciarlo desde un worktree
    corta una pasada a medias.
  * **No arregles el canario.** Es del agente de `feat/magento-canario`. Que tu 76
    quite 18 alarmas y el arreglo del canario también las quite es solapamiento
    conocido — hiciste bien en no atribuirlo dos veces; no lo resuelvas vos.
  * **No pegues a la misma tienda desde dos procesos**: el `RateLimiter` es por
    proceso, así que dos agentes a 0,33 rps pegan a 0,66 y la tienda contesta 429.

SI VAS A ESCRIBIR UNA MIGRACIÓN
Barré el número **justo antes de escribirla**:

    cd ~/servicios && find ./ofertoon ./ofertoon-* -maxdepth 2 -path '*/migrations/*.sql' \
      -printf '%f\n' | grep -oE '^[0-9]+' | sort -n | tail -1

🔴 **No uses `ls`** (acá sale en formato largo y el `grep -oE '^[0-9]+'` contesta
vacío, que se lee igual que "no hay migraciones"). A las 15:20 el máximo era
**76 — la tuya — → libre el 77**, y **se vence en minutos**: la coordinación
declaró libre el 76 a las 14:35 y 17 minutos después vos lo habías tomado.

Y acordate de lo que tu 76 ya hace bien y hay que mantener: cada fila con su
motivo específico, reversión en una línea en el header, guarda de aplicación que
deja activa cualquier llave que haya emitido items desde la medición, y
`store_categories` verificadas **en la base** — el `_truncate_state` del conftest
las trunca y **ningún test las ve**, así que una suite en verde no dice nada sobre
si un mapeo quedó bien.

CÓMO SE REPORTA
  * **Verificá el efecto, nunca el mensaje.**
  * **Un control tiene que ejercitar el caso donde las dos lecturas difieren.**
  * **Un veredicto tiene fecha**: este repo declaró cuatro tiendas inaccesibles y
    las cuatro eran accesibles.
  * Honestidad 100%, cero condescendencia. Si algo falla, decilo con el output; si
    te equivocaste, corregilo con el número que lo prueba. **Avisá cualquier
    decisión que tomes por tu cuenta.**
  * Español, directo, sin preámbulos.
```
