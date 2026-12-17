-- =============================================================================
-- MIGRATION 87 — kupfer: de 1 llave a 23, de 25 listings a ~249
-- =============================================================================
-- Decisión del dueño del **2026-12-08**: `kupfer` **no se apaga**. La evaluación
-- vencida desde el 24-oct decía "si no deja un candidato aceptado propio,
-- apagarla", y la medición mostró que ese 0 medía **nuestra cobertura**: la
-- tienda estaba conectada a una sola categoría de 20 productos.
--
-- Esta migración **no toca código**: `scrapers.stores.magento_html:KupferAdapter`
-- ya existe y las llaves nuevas son filas de `store_categories`. Tampoco toca
-- `stores`: el `store_id` es el mismo, así que **las 25 series existentes se
-- conservan** (la llave vieja sigue conectada).
--
-- Evidencia completa en `research/2026-12-08/KUPFER_llaves.md`. Lo medido el
-- 2026-12-08 entre las 16:00 y las 17:30 UTC, recorriendo las 292 hojas de su
-- árbol con el parser del propio repo, y **re-verificado el 2026-12-17**: la
-- tienda sigue con una sola llave, 25 listings, y ya acumula **1.884 candidatos
-- con `max(discount_real) = 0.0000`** (eran 1.524 nueve días antes).
--
-- ⚠️ **Esta migración se escribió como `81` el 8-dic y se renumeró a `87` el
-- 17-dic**: otro agente tomó el 81, 82, 83, 84, 85 y 86 entre el 9 y el 10-dic
-- y las seis **ya están aplicadas**. Es exactamente la colisión que
-- §Trabajo-multi-agente 2 describe, y lo que la evitó no fue el barrido del
-- 8-dic —que era correcto ese día— sino **no haberla aplicado**. El barrido de
-- un número se vence en horas, no en días.
--
-- 1. EL CATÁLOGO REAL NO ES 12.594 NI 11.374
-- El sitemap que declara el `robots.txt` trae 12.594 URLs, de las cuales 11.374
-- son fichas de producto por su forma (`un-slug-NNNN.html`). **Pero lo que se
-- alcanza por categoría es 5.224**: es la suma de lo que declaran las 223 hojas
-- con productos (de 292 hojas; 69 están vacías). La diferencia son fichas que el
-- sitemap publica y ninguna categoría del árbol lista.
--
-- 2. 🔴 KUPFER NO PAGINA, Y ESO ES EL TECHO DE TODO
-- Su `robots.txt` prohíbe `?p=` (verificado hoy), así que `paginates = False` y
-- **cada llave rinde a lo sumo 36 productos en una request**. La regla que el
-- propio adaptador documenta es "solo se le conectan categorías que entren en una
-- página de 36", y se respeta acá:
--
--     hojas con productos                        223   declaran 5.224
--     hojas que CABEN en 36                      189   declaran 1.961
--     hojas que NO caben (34)                          declaran 3.259, veríamos 1.224
--
-- Conectar una hoja de más de 36 la deja en `partial` **para siempre** —
-- `completeness()` compara 36 contra 178— y una alarma que suena siempre es una
-- alarma apagada. Por eso las 34 quedan afuera, incluidas las seis de estas
-- mismas ramas: `abrasivos` (178), `soldaduras` (173), `accesorios-soldaduras`
-- (170), `llaves-y-dados` (128), `accesorios-de-corte` (124) y
-- `otras-herramientas-manuales` (41).
--
-- 3. 🔴 LA TRAMPA B, Y ACÁ MORDIÓ DE VERDAD
-- La llave que ya está conectada —`.../herramientas-electricas.html`— es **padre**
-- de tres hojas del árbol. Medido sobre SKUs reales, no sobre los `count`:
--
--     herramientas-electricas.html              20 SKUs
--       accesorios-herramientas-electricas.html  7
--       esmeriles.html                           9
--       taladros-y-rotomartillos.html            4
--     unión de las tres = 20, y `hijas ⊆ padre` con resto VACÍO
--     → conectar las cuatro duplicaría 2,00× las 20 series existentes
--
-- Así que **las tres hijas NO se conectan**: el padre las cubre en una sola
-- request. Las 22 llaves de abajo son disjuntas entre sí (229 SKUs, **cero**
-- repetidos) y ninguna es prefijo de otra. Sobre las 223 hojas del árbol
-- completo la duplicación medida fue de 1,001× (un SKU en dos hojas), así que el
-- árbol de kupfer es plano en ese sentido — pero el caso padre/hija prueba que la
-- disjunción hay que medirla, no suponerla.
--
-- 4. SOLO ENTRAN LAS RAMAS QUE SON FERRETERÍA
-- De las 189 hojas que caben, estas 22 son las que pertenecen a
-- `ferre-herramientas`: herramientas manuales, mantención industrial (cintas,
-- adhesivos, siliconas, lubricantes) y soldadura y corte.
--
-- ⚠️ **Las otras 164 hojas —1.712 productos— NO entran, y no por costo**: son
-- insumo industrial que **no tiene categoría en la taxonomía**. El grueso es
-- `seguridad-industrial` (90 hojas, 801 productos: cascos, guantes, chalecos,
-- calzado), y después acero estructural, barras, cañerías, amarre, izaje, pesca y
-- cultivo. Rutearlas a `ferre-herramientas` mediría una barra de acero contra el
-- θ de una herramienta eléctrica y la publicaría en el tema de herramientas: es
-- el error de Sparta. Abrir una categoría nueva es decisión del dueño —θ de
-- partida explícito, sin calibrar, y un tema que una migración no puede
-- inventar—, así que queda **abierto y medido**.
--
-- 5. COSTO DE PASADA
-- 22 requests nuevas a `rate_limit_rps = 0.5` = **44 segundos**, contra los
-- 99-168 min que la pasada ya dura con 779 corridas. Es la ampliación más barata
-- que el repo tiene medida: 10× la cobertura de la tienda por menos de un minuto.
-- Pasa de 2 corridas por pasada a 24.
--
-- 6. ⚠️ LO QUE ESTA MIGRACIÓN NO ARREGLA, Y HAY QUE DECIRLO
-- **Kupfer no mueve precios.** Medido el 2026-12-08:
--
--     24 de sus 25 listings no cambiaron de precio en 75 días; el único que
--     movió lo hizo HACIA ARRIBA ($7.645 → $8.687)
--     1.524 candidatos, los 1.524 rechazados por `threshold`, con
--     max(discount_real) = **0.0000** y media −0,0018
--     cero `price_normal` declarado en 126 productos de 5 ramas distintas
--
-- O sea el descuento no es chico: es **literalmente cero**, y bajar θ no
-- cambiaría nada. Esta ampliación **no promete ofertas**: cambia la pregunta de
-- "¿la tienda sirve?" —que con 20 SKUs no se podía contestar— a "¿alguno de sus
-- 249 SKUs se mueve en 30 días?". Si la respuesta es no, ahí sí corresponde
-- apagarla, y es del dueño con:
--     python -m scripts.aceptacion_tienda --store kupfer
-- Fecha de la medición: **2026-01-07** (ampliación + 30 días).
--
-- 7. TOPES FINOS: CONTRA QUÉ QUEDARÍA LIMITADA SI ALGÚN DÍA PUBLICA
-- `MAX_PER_STORE_PER_DAY = 5` y `MAX_PER_CATEGORY_PER_DAY = 20`
-- (`curation/ranker.py`). `ferre-herramientas` ya tiene 8.175 listings de nueve
-- tiendas, así que **el limitante de kupfer sería el tope por tienda: 5 por
-- día**, no su catálogo. Ampliar a 249 SKUs no multiplica lo publicado.
--
-- 8. `publish_enabled` NO SE TOCA (hoy TRUE) y las llaves solo tienen efecto en
-- la pasada SIGUIENTE.
-- =============================================================================

BEGIN;

INSERT INTO store_categories (store_id, category_id, store_key)
SELECT s.id, c.id, v.store_key
  FROM (VALUES
        -- herramientas manuales (la rama `herramientas-electricas` ya está
        -- conectada y cubre a sus tres hijas: ver §3)
        ('equipos-herramientas-y-maquinarias-industriales/herramientas-manuales/alicates-caimanes-napoleones-y-tijeras.html'),
        ('equipos-herramientas-y-maquinarias-industriales/herramientas-manuales/brocas.html'),
        ('equipos-herramientas-y-maquinarias-industriales/herramientas-manuales/cinceles-escofinas-y-formones.html'),
        ('equipos-herramientas-y-maquinarias-industriales/herramientas-manuales/desatornilladores.html'),
        ('equipos-herramientas-y-maquinarias-industriales/herramientas-manuales/herramientas-de-medicion.html'),
        ('equipos-herramientas-y-maquinarias-industriales/herramientas-manuales/martillos-y-combos.html'),
        -- mantención industrial
        ('mantencion-industrial/cintas-adhesivos-y-siliconas/adhesivos.html'),
        ('mantencion-industrial/cintas-adhesivos-y-siliconas/cintas-aislantes.html'),
        ('mantencion-industrial/cintas-adhesivos-y-siliconas/cintas-de-enmascarar.html'),
        ('mantencion-industrial/cintas-adhesivos-y-siliconas/siliconas.html'),
        ('mantencion-industrial/limpieza-industrial/hidrolavadoras.html'),
        ('mantencion-industrial/liquidos-y-lubricantes/limpiadores.html'),
        ('mantencion-industrial/liquidos-y-lubricantes/otros-liquidos-y-lubricantes.html'),
        -- soldadura y corte
        ('soldadura-y-corte/corte/equipos-de-corte.html'),
        ('soldadura-y-corte/proteccion-soldadura/calzado-de-seguridad-soldador.html'),
        ('soldadura-y-corte/proteccion-soldadura/proteccion-de-cabeza-soldador.html'),
        ('soldadura-y-corte/proteccion-soldadura/proteccion-de-manos-y-brazos.html'),
        ('soldadura-y-corte/proteccion-soldadura/proteccion-visual-y-rostro-soldador.html'),
        ('soldadura-y-corte/proteccion-soldadura/ropa-de-trabajo-soldadura.html'),
        ('soldadura-y-corte/soldadura/hornos-y-termos-soldadura.html'),
        ('soldadura-y-corte/soldadura/maquinas-de-soldar.html'),
        ('soldadura-y-corte/soldadura/pistolas.html')
       ) AS v(store_key)
  JOIN stores     s ON s.slug = 'kupfer'
  JOIN categories c ON c.slug = 'ferre-herramientas'
ON CONFLICT (store_id, category_id, store_key) DO NOTHING;

COMMIT;

-- Ampliada el 2026-12-08 → medir el 2026-01-07. Cobertura esperada: 249 de los
-- 5.224 productos que su árbol de categorías alcanza (4,8%), y 229 series
-- nuevas que arrancan su reloj de `min_history_days` (**20** en
-- `ferre-herramientas` desde la migración 81, que revirtió la concesión de 10)
-- desde la primera pasada.
