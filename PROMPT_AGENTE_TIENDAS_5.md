# Prompt — agente de tiendas: expansión por verticales

Pegá lo que está dentro del bloque.

---

```
Seguís en `feat/tiendas-bloqueadas`. Spacestore está integrado y desplegado
(migración 56, 632 productos). Tu trabajo de ayer pasó la revisión y además
**corregiste una medición mía** —los 130,8 min que yo reporté del 9-nov eran un
intento interrumpido más uno completo de 99,3, porque agrupé por huecos de 2 h y
eso fusionó la pasada que corté con el `--once`—. Buen catch.

⚠️ **Y una cosa que te costó el deploy y conviene que sepas por qué.** Reescribiste
el header de la 56 para corregir 626 → 632 **después de que ya estaba aplicada**.
El SQL no cambió ni una línea, pero `migrate.checksum` es
`sha256(path.read_bytes())`, así que **cubre los comentarios**: la 56 quedó en
`checksum_mismatch` y eso **bloquea toda aplicación posterior**, no solo la suya.
Lo encontró el chequeo pre-deploy antes de que frenara el despliegue. Restauré el
archivo byte a byte y los números corregidos viven ahora en
`research/2026-11-09/spacestore.md`. Está en TRAMPAS **F**: una migración
aplicada está congelada **entera**, y el header es la última cosa que se toca
antes de aplicar, no la primera que se mejora después.

ESTADO REAL, MEDIDO EL 2026-11-09 — y lo primero que hacés es volver a medirlo
  - **56 migraciones aplicadas. 37 tiendas**, 15 maduras (10+ días con stock) y
    solo **8 alimentando el canal**: falabella, tottus, andesgear, ferretek,
    sodimac, paris, easy, nike.
  - El canal publica **72 de 160** y los huecos están donde falta catálogo:
    **Viajes 0 de 20** y **Belleza 0 de 20**, Hogar 6, Vestuario 8.
  - El 15-nov maduran **catorce tiendas de golpe** (las de deporte y ropa) y el
    18 entran unimarc, rockford, sparta y abc.

LA PRIORIDAD DEL DUEÑO, EN ORDEN: **tecnología, ropa, supermercado y mascotas.**

TU TRABAJO

1. **LOS CANDIDATOS QUE YA ESTÁN MEDIDOS Y ESPERAN LAS DOCE PREGUNTAS.** Están en
   `TIENDAS.md` §4 con lo que les falta, y varios caen justo en la prioridad.
   **Empezá por acá y no por una búsqueda nueva**: su borde ya está medido, así
   que el costo de llevarlos a "adaptador probado" es mucho menor.
     - **tecnología**: `maconline`, `winpy`, `myshop`, `bip`, `pchardware`,
       `mercadodigital` (plataforma sin determinar; Winpy declara
       `generator: Winpy.cl`, hecho en casa, y su `Crawl-delay` real es **5, no
       10**), más `tecnoplaza` (`woo_family`, su endpoint de categorías agotó
       **3 reintentos con ReadTimeout** en dos corridas) y
       `alltec`/`todoclick`/`compuchile`/`globalmac` (solo firma de PrestaShop —
       si una entra, `presta_family` es una familia nueva que cubre cuatro).
     - **ropa**: `asics` y `casaroyal` (`vtex_family`, su `category/tree`
       responde), `volkanica`, `stanley1913`, `underarmour` (`shopify_family`, el
       endpoint responde y falta todo lo demás). La familia ya existe en los dos
       casos, así que **si pasan las doce preguntas no se escribe código: solo la
       fila**.
     - **supermercado**: no hay candidato medido pendiente. Lider está prohibido
       por su propio `robots.txt` (`/search*`). Si vas a buscar uno nuevo, es acá
       donde hace falta.

2. **MASCOTAS: NO HAY NINGUNA TIENDA ESPECIALIZADA Y EL DUEÑO QUIERE EL TEMA.**
   Hoy lo único que entra son las llaves `mascotas` de jumbo, santaisabel, tottus
   y unimarc, que caen en `supermercado` — el agente de curación está creando la
   categoría y el ruteo (migración 57), así que **el tema va a existir y le va a
   faltar catálogo**. Una o dos tiendas especializadas lo llenan.
   Las doce preguntas completas, como siempre. Y la pregunta 11 pesa más que de
   costumbre: una petshop suele cross-listar por especie **y** por marca **y** por
   tipo de alimento, que son tres ejes sobre el mismo catálogo — el caso Sparta.

3. **LAS VERTICALES NUEVAS DE `AREAS.md`, con un criterio para elegir.** El dueño
   agregó muchas y no todas sirven igual; ordenalas vos con esta regla, que sale
   de lo que el repo ya aprendió:
     - ✅ **sirve** lo que tiene **SKU estable y precio comparable en el tiempo**:
       gimnasio y máquinas de ejercicio, utensilios de hogar (loza, cuchillos,
       ollas), estufas y calefacción a gas/parafina, juguetes, instrumentos
       musicales, repuestos de autos, herramientas gráficas (impresoras, plotter),
       cosas para bebés, pesca, deportes de raqueta y equipo.
     - 🔴 **no sirve** lo que **no tiene un SKU que se pueda seguir**: servicios
       clínicos, ópticas (receta), talleres, eventos y conciertos. El p50 de 60
       días necesita que mañana sea el mismo producto; una consulta médica o una
       entrada no lo son. Igual que las categorías de precio estacional que ya se
       excluyeron de Tottus y Unimarc.
     - ⚠️ **a mirar con cuidado**: mayoristas y el mayorista de fruta. Precio por
       volumen y a veces con login — si el precio exige sesión, es el caso
       Construmart y hay que fijar el canal explícito o descartar.
   **Elegí dos o tres verticales y justificá la elección con el criterio**, en vez
   de barrer todas. Y priorizá las que mapeen a categorías internas que hoy
   publican poco: Hogar (6 de 20) y Vestuario (8 de 20).

4. **🔴 NO INVENTES NOMBRES DE TIENDAS.** Si una vertical no tiene candidato
   documentado, el primer paso es encontrarlo y **medirlo**, no listarlo de
   memoria. Este repo declaró inaccesibles siete tiendas que eran accesibles,
   siempre por medir el host o la ruta equivocados; el error simétrico —afirmar
   que una tienda existe y sirve sin haberla tocado— cuesta igual. Un nombre sin
   medición no entra ni en el documento.

5. **ANTES DE SUMAR LLAVES, EL PRESUPUESTO.** Tu propia medición: `PASS_WINDOW`
   son 120 min, el 7-nov una pasada degradada duró **167,8**, y **no hay medición
   de una pasada con la 54 y la 56 adentro**. Si una tienda nueva suma muchas
   llaves, medí primero cuánto dura la pasada hoy. Una pasada de más de 2 h hace
   que las guardas de `db.py` lean **una** pasada como **dos**.

NÚMEROS DE MIGRACIÓN
Tomadas: 47 al 56, sin la 49. La **57 es del agente de curación** (categoría
`mascotas`). La **58 en adelante son tuyas**. Verificalo con esto:

    for d in ~/servicios/ofertoon*; do
      find "$d/migrations" -maxdepth 1 -name '*.sql' -printf '%f\n' 2>/dev/null
    done | grep -oE '^[0-9]+' | sort -n | tail -1

QUÉ NO TOCAR
  * `subscriptions/`, `alerts.py`, `publisher/` y la migración 57 → del agente de
    curación/pagos. ⚠️ Si tu tienda trae productos de mascotas, **la categoría la
    crea la 57**: coordiná el nombre del slug antes de mapear una llave a ella.
  * `curation/ranker.py`, `scrapers/base.py` → de `feat/piso-diez`.
  * 🔴 **Nunca aplicar migraciones ni reiniciar servicios.**
  * ⚠️ **Nunca editar una migración aplicada, ni sus comentarios.**
  * En los `.md` compartidos: **agregá, nunca reordenes**.

CÓMO SE TRABAJA ACÁ
  * **Las doce preguntas antes de una línea de código** (PLAN_EXPANSION.md §1).
    Saltearse la investigación es el error más caro del repo.
  * **Un veredicto de acceso tiene fecha.** El robots de Tricot cambió entre el 5
    y el 7 de noviembre.
  * **Verificá el efecto, nunca el mensaje.** Una prueba sin caso de control es
    un falso verde — y el agotado de ABC fue el mejor control de tus sesiones.
  * **Excluir lo que no se pudo verificar es correcto**; lo que no vale es
    excluirlo sin decir por qué.
  * **No commitees ni pushees salvo que te lo pidan.**
  * **Avisá cualquier decisión que tomes por tu cuenta.** Honestidad 100%: un
    resultado negativo bien medido vale más que una tienda conectada a medias.
```
