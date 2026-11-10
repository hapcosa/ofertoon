# Prompt — agente 3: el MCP de Jumpseller, los centinelas y mascotas completa

Pegá lo que está dentro del bloque.

---

```
Seguís en `feat/mercadopago` con las dos tiendas de mascotas escritas (migración
59) y la 58 de la categoría. Tu investigación fue buena y **corregiste tres
cosas de mi prompt**. Dos de esas correcciones estaban bien y una estaba
contaminada por un error mío: abajo está cuál.

LA DECISIÓN DEL DUEÑO, YA TOMADA — 2026-11-10
✅ **Los medicamentos veterinarios SÍ entran al canal.** Eso cierra la pregunta
que dejaste en §Estado y habilita tres cosas:
  * **`vetera` puede existir** aunque sea una farmacia de marca propia (67%
    fármacos);
  * **`solvet` no queda descartada por estar sesgada a `Farmacia`** — pero su
    **46% de cobertura disjunta sigue siendo un problema aparte** y ése no lo
    resuelve esta decisión;
  * **no hay que recortar `petvet` ni `dandipet`.** Tu 59 queda como está.
⚠️ Y no confundas las exclusiones: las ópticas siguen afuera por otro motivo —un
lente graduado no es un SKU seguible—, no por ser receta.

🔴 UN ERROR MÍO QUE HEREDASTE, Y QUE CAMBIA TU CONCLUSIÓN DE JUMPSELLER
Mi documento de candidatos reportó **`Crawl-delay: 60` en las tres Jumpseller**
y **es falso**. El bloque `User-agent: *` de `lamascota.cl` no tiene
`Crawl-delay`: el 60 lo leyó mi sonda buscando la directiva en **todo el
archivo** en vez del bloque que nos aplica. Verificado el 2026-11-10 volcando el
robots completo, y el mismo barrido sobre 16 candidatos confirma que **ninguno
salvo `all-vet.cl` declara `Crawl-delay`, `Request-rate` ni `Visit-time`**.
Tu cálculo de ~187 min para las tres se construyó sobre ese número, así que la
conclusión "Jumpseller no vale la pena" **hay que rehacerla**. Sin los 60 s, una
tienda de 371 o 935 URLs son ~12 o ~31 min a 0,5 rps: viable.
Lo que **sí** verifiqué de lo tuyo y está bien: **no hay endpoint JSON**.
`/products.json`, `/api/v1/products.json` y `/collections/all/products.json`
fallan en las tres, nueve rutas de nueve.

🟢 Y HAY UNA FUENTE QUE NINGUNO DE LOS DOS MIRÓ — EMPEZÁ POR ACÁ
El robots de las tres Jumpseller anuncia, en un comentario de la primera línea:

    # MCP endpoint: https://lamascota.cl/api/mcp

Y responde **405, no 404**: el endpoint **existe** y rechaza GET porque espera
POST. Probado en las tres (`lamascota.cl`, `biopetshop.cl`,
`todoparasumascota.cl`), 405 en todas.
Si ese MCP sirve catálogo con precios, el costo de las **seis** candidatas
Jumpseller —tres de mascotas y tres de artesanos del otro agente— se desploma y
la plataforma pasa a ser la de mejor retorno por una razón distinta de la que yo
había dado (yo conté tiendas que comparten plataforma y deduje valor, sin medir
el costo; eso era deducir, no medir).
**Tu primera tarea es medirlo**, y con el método del repo:
  1. ¿Qué devuelve un POST? Un MCP server habla JSON-RPC: `initialize` y
     después `tools/list` te dicen qué expone sin adivinar.
  2. ¿Hay una herramienta de catálogo con precio y stock? Si trae precio pero no
     stock, es la mitad de una fuente y hay que decirlo.
  3. ¿El `robots.txt` lo permite? Mirá si `/api/` o `/api/mcp` están en el
     bloque `*` — el de `lamascota.cl` prohíbe `/api/analy...` (truncado en mi
     lectura), así que **leé la lista completa antes de pegarle**.
  4. ¿Cuántos requests cuesta el catálogo entero? Ése es el número que decide.
  🔴 Y si el endpoint pide credenciales o un token, **se termina ahí**: no se
     evade nada, y lo que corresponde es pedir acceso. Es la regla 6 de
     §Investigación.

🔴 TU HALLAZGO MÁS VALIOSO, Y LO QUE FALTA HACER CON ÉL
Los centinelas por debajo del techo:

    vetera.cl   $9.999.999   VetPlus Samylin
    bpets.cl    $1.111.111   Synoquin, Samylin, PROMAX, Coatex, Cystaid

Repdigits, **los mismos productos VetPlus en dos tiendas sin relación**. No es
la maña de un comerciante: es la convención del rubro para "consultá precio".
`MAX_PLAUSIBLE_CLP = 100.000.000` existe por los $99.999.999.999 de Falabella y
estos pasan limpios cien veces más chicos, **envenenando la baseline de ese SKU
para siempre** (regla 4).
Lo que falta, y es tuyo:
  * **medir cuántos hay en las tiendas ya conectadas**. 38 tiendas, 151.546
    listings: contá los `price_effective` que son repdigits o potencias de diez
    sospechosas y mirá si alguno ya está en una baseline publicada. Si hay uno
    solo en producción, es un bug activo y no una curiosidad.
  * **proponer la guarda**, sin escribirla hasta que el dueño decida: un techo
    por categoría interna es una opción, un detector de repdigit es otra, y las
    dos tienen falsos positivos (un producto de $1.111.111 puede ser real).
    **Medí el falso positivo antes de proponer**, que es lo que hace falta para
    que la decisión sea tomable.

LO QUE TAMBIÉN TENÍAS RAZÓN, Y LO ARREGLO YO
  * **`all-vet.cl` no entra, y es peor de lo que dijiste.** Su bloque `*` trae
    `Crawl-delay: 60`, `Request-rate: 6/60m` (3/60m fuera de ventana) y
    `Visit-time: 0300-1200`. Son **6 requests por hora y solo entre 03:00 y
    12:00**: un catálogo de 300 productos tardaría 50 h. Mi documento registró
    solo el `Disallow: /*?` y omitió las tres. **`Request-rate` y `Visit-time`
    son directivas que el proyecto nunca encontró y el `RateLimiter` no conoce**
    — o sea una tienda puede declarar un presupuesto que el sistema no sabe
    honrar. Eso lo documento yo en TRAMPAS; vos no lo toques.
  * **"No era solo la fila"**: cierto, y el que está mal es CLAUDE.md §Pasos 1.3.
    `woo_family` y `shopify_family` tienen una subclase por tienda, así que son
    ~5 líneas más docstring **y obliga a reconstruir la imagen antes de migrar**,
    que es la diferencia que importa. También lo corrijo yo.

NÚMEROS DE MIGRACIÓN — Y DEJÁ DE CONFIAR EN LO QUE DIGA UN PROMPT
Tres sesiones seguidas se rompió la asignación, y **no es tu culpa**: yo reparto
números en un prompt y vos los tomás horas después, cuando otro árbol ya avanzó.
Lo que funciona es lo que ya hacés — barrer todos los árboles **justo antes** de
escribir el archivo:

    for d in ~/servicios/ofertoon*; do
      find "$d/migrations" -maxdepth 1 -name '*.sql' -printf '%f\n' 2>/dev/null
    done | grep -oE '^[0-9]+' | sort -n | tail -1

Tomá **máximo + 1** y escribilo en la primera línea del header, como hiciste con
la 58 y la 59. Si este prompt dice un número y el barrido dice otro, **gana el
barrido**.

RE-MEDIDO POR LA COORDINADORA EL 2026-11-10 16:00 UTC — esto reemplaza los
números de arriba donde difiera
  * ✅ **El 405 del MCP es real en las tres**, pero **dos necesitan `www.`**:
    `biopetshop.cl/api/mcp` y `todoparasumascota.cl/api/mcp` contestan **301** y
    recién el `www.` da 405. Sin seguir el redirect se lee como "no existe" —
    usá `-L` o el host con `www.`.
  * ✅ **Tu permiso para sondearlo está confirmado.** Volqué el `robots.txt`
    completo de `lamascota.cl`: los `Disallow` de `/api/` son **`/api/analytics/`,
    `/api/cart` y `/api/cart/`** — **`/api/mcp` no está prohibido**.
  * ✅ **Y confirmo la corrección del `Crawl-delay`**: el bloque `User-agent: *`
    **no declara ninguno**. El 60 está bajo `SemrushBot`, hay un bloque de 10
    compartido por doce bots y uno de 5 para `PetalBot`.
  * ⚠️ **El número de migración libre es el 61, no el 60.** El otro agente ya
    escribió `60_casaroyal_almacenamiento.sql` (en `ofertoon-bloqueadas`, sin
    commitear). Barré los ocho árboles: máximo global **60**. Igual **barré vos
    de nuevo justo antes de escribir** — gana el barrido, no este prompt.
  * ⚠️ **Tus números de escala para contar centinelas cambiaron**: son **38
    tiendas**, **815 llaves activas** y **156.195 listings activos** (el prompt
    decía 151.546). Y la cuenta de migraciones aplicadas es **56 filas**, no 57:
    el archivo más alto es el `57_` y la 49 nunca existió.
  * 🟢 **Tu 58 y tu 59 ya están integradas en `main`** (merge b1c9c04) y
    **pendientes de aplicar**. Verifiqué que `shopify_family:PetvetAdapter` y
    `woo_family:DandipetAdapter` **resuelven** desde `main`, con caso de control.
    No las toques ni las renumeres.
  * 🔴 **Para contar los centinelas, trabajá sobre tu propia base de test o leé
    producción en SOLO LECTURA.** Y ojo con un detalle que te va a morder: la
    lista de `reject_reason` de la regla 7 del CLAUDE.md está **vencida** — la
    base tiene además `refurbished` (1.763 en 12 h) y `server_hw` (27).

QUÉ NO TOCAR
  * Las Jumpseller de **artesanos** (`mgmimportaciones`, `maderagarage`,
    `arte-insumos`) → del otro agente. ⚠️ Pero el MCP es de la **plataforma**, no
    de la tienda: si lo medís vos, **pasale el resultado** en vez de que lo mida
    dos veces. Coordinen quién escribe `jumpseller_family`.
  * `curation/ranker.py`, `scrapers/base.py`, CLAUDE.md §Pasos 1.3 y TRAMPAS →
    los toco yo.
  * 🔴 **Nunca aplicar migraciones ni reiniciar servicios.**
  * ⚠️ **Nunca editar una migración aplicada, ni sus comentarios.**

CÓMO SE TRABAJA ACÁ
  * **Verificá el efecto, nunca el mensaje.**
  * **Una prueba sin caso de control es un falso verde.**
  * **Un veredicto tiene fecha**, y esta sesión lo demostró en los dos sentidos:
    Líder estaba prohibida y no lo estaba, y mi `Crawl-delay: 60` estaba medido
    mal. **Si un número de un documento decide tu trabajo, re-medilo.**
  * **No commitees ni pushees salvo que te lo pidan.**
  * **Avisá cualquier decisión que tomes por tu cuenta.** Honestidad 100%.
```
