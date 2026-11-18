-- =============================================================================
-- MIGRATION 76 — Retirar solo llaves sin items y sin señal de temporada
-- =============================================================================
-- Medición read-only 2026-11-17: 151 mapeos activos, 3.594 corridas desde
-- 06/09-nov, cero items acumulados. Fuente: scrape_runs + store_categories;
-- contraste con scripts/llaves_muertas.py (rama feat/magento-canario).
-- El informe MAGENTO_dos_patrones.md probó tres URLs Marmot vacías en vivo;
-- no se repitieron peticiones ni se afirma prueba HTTP individual de las
-- demás llaves. Todas las elegidas tienen 18 o 24 corridas en cero.
--
-- Se retiran 55 mapeos. Permanecen 72 con
-- reposición estacional plausible y
-- 7 de Lippi + 17 rotativos/de modelo.
-- La 73 ya retiró cortavientos-kids; estas siete llaves Lippi son respaldo
-- por dedupe y se conservan. Nomades conserva Madrid/Roma por rotación.
-- Las rutas de temporada quedan activas hasta decisión del dueño.
-- Cada fila elegida y su motivo específico:
-- mammut | deporte-calzado | calzado/hombre/aproximacion: Colección aproximacion: sin indicio estacional en la ruta y 24 corridas sin items.
-- mammut | deporte-calzado | calzado/hombre/trail-running: Colección trail running: sin indicio estacional en la ruta y 24 corridas sin items.
-- mammut | deporte-calzado | calzado/mujer/aproximacion: Colección aproximacion: sin indicio estacional en la ruta y 24 corridas sin items.
-- mammut | deporte-calzado | calzado/trail-running: Colección trail running: sin indicio estacional en la ruta y 24 corridas sin items.
-- mammut | deporte-calzado | calzado/trekking: Colección trekking: sin indicio estacional en la ruta y 24 corridas sin items.
-- mammut | deporte-equipamiento | equipamiento-mammut/escalada: Colección escalada: sin indicio estacional en la ruta y 24 corridas sin items.
-- mammut | deporte-equipamiento | equipamiento-mammut/mochilas-y-bolsos/mochilas-de-uso-diario: Colección mochilas de uso diario: sin indicio estacional en la ruta y 24 corridas sin items.
-- mammut | deporte-equipamiento | equipamiento-mammut/mochilas-y-bolsos/mochilas-monta-a: Colección mochilas monta a: sin indicio estacional en la ruta y 24 corridas sin items.
-- mammut | deporte-equipamiento | equipamiento-mammut/mochilas-y-bolsos/mochilas-trail-running: Colección mochilas trail running: sin indicio estacional en la ruta y 24 corridas sin items.
-- mammut | deporte-equipamiento | equipamiento-mammut/trail-running: Colección trail running: sin indicio estacional en la ruta y 24 corridas sin items.
-- mammut | deporte-calzado | hombre/calzado/aproximacion: Colección aproximacion: sin indicio estacional en la ruta y 24 corridas sin items.
-- mammut | deporte-calzado | hombre/calzado/casuales: Colección casuales: sin indicio estacional en la ruta y 24 corridas sin items.
-- mammut | deporte-calzado | hombre/calzado/trekking: Colección trekking: sin indicio estacional en la ruta y 24 corridas sin items.
-- mammut | deporte-vestuario | hombre/vestuario/camisas: Colección camisas: sin indicio estacional en la ruta y 24 corridas sin items.
-- mammut | deporte-equipamiento | mujer/accesorios/jockeys: Colección jockeys: sin indicio estacional en la ruta y 24 corridas sin items.
-- mammut | deporte-calzado | mujer/calzado/aproximacion: Colección aproximacion: sin indicio estacional en la ruta y 24 corridas sin items.
-- mammut | deporte-calzado | mujer/calzado/casuales: Colección casuales: sin indicio estacional en la ruta y 24 corridas sin items.
-- mammut | deporte-calzado | mujer/calzado/trail-running: Colección trail running: sin indicio estacional en la ruta y 24 corridas sin items.
-- mammut | deporte-calzado | mujer/calzado/trekking: Colección trekking: sin indicio estacional en la ruta y 24 corridas sin items.
-- marmot | deporte-equipamiento | accesorios/cinturones: Colección cinturones: sin indicio estacional en la ruta y 24 corridas sin items.
-- marmot | deporte-equipamiento | accesorios/neceseres: Colección neceseres: sin indicio estacional en la ruta y 24 corridas sin items.
-- marmot | deporte-equipamiento | equipamiento/maletas-y-bolsos/duffle-bags: Colección duffle bags: sin indicio estacional en la ruta y 24 corridas sin items.
-- marmot | deporte-equipamiento | equipamiento/maletas-y-bolsos/neceseres: Colección neceseres: sin indicio estacional en la ruta y 24 corridas sin items.
-- marmot | deporte-equipamiento | equipamiento/mochilas/backpacking: Colección backpacking: sin indicio estacional en la ruta y 24 corridas sin items.
-- marmot | deporte-equipamiento | equipamiento/mochilas/trekking: Colección trekking: sin indicio estacional en la ruta y 24 corridas sin items.
-- marmot | deporte-equipamiento | equipamiento/newarrivals: Vitrina newarrivals, excluida por criterio de selección de la migración 44; nunca emitió.
-- marmot | deporte-equipamiento | hombre/accesorios/jockeys-y-sombreros: Colección jockeys y sombreros: sin indicio estacional en la ruta y 24 corridas sin items.
-- marmot | deporte-calzado | hombre/calzado: Colección calzado: sin indicio estacional en la ruta y 24 corridas sin items.
-- marmot | deporte-equipamiento | mujer/accesorios/jockeys-y-sombreros: Colección jockeys y sombreros: sin indicio estacional en la ruta y 24 corridas sin items.
-- marmot | deporte-calzado | mujer/calzado: Colección calzado: sin indicio estacional en la ruta y 24 corridas sin items.
-- newbalance | deporte-equipamiento | mujer/accesorios/accesorios-de-futbol.html: Colección accesorios de futbol: sin indicio estacional en la ruta y 24 corridas sin items.
-- newbalance | deporte-equipamiento | mujer/accesorios/mochilas-y-bolsos.html: Colección mochilas y bolsos: sin indicio estacional en la ruta y 24 corridas sin items.
-- newbalance | deporte-vestuario | ropa/ropa-urbana/pantalones.html: Colección pantalones: sin indicio estacional en la ruta y 24 corridas sin items.
-- newbalance | deporte-calzado | zapatillas/zapatillas-tenis.html: Colección zapatillas tenis: sin indicio estacional en la ruta y 24 corridas sin items.
-- newbalance | deporte-calzado | zapatillas/zapatillas-trail-running.html: Colección zapatillas trail running: sin indicio estacional en la ruta y 24 corridas sin items.
-- sparta | deporte-equipamiento | maquinas-de-ejercicios/smart-fitness/smart-bicicletas-estaticas.html: Colección smart bicicletas estaticas: sin indicio estacional en la ruta y 18 corridas sin items.
-- sparta | deporte-equipamiento | maquinas-de-ejercicios/smart-fitness/smart-bogadoras.html: Colección smart bogadoras: sin indicio estacional en la ruta y 18 corridas sin items.
-- sparta | deporte-equipamiento | maquinas-de-ejercicios/smart-fitness/smart-spinning.html: Colección smart spinning: sin indicio estacional en la ruta y 18 corridas sin items.
-- sparta | deporte-equipamiento | maquinas-de-ejercicios/smart-fitness/smart-trotadoras.html: Colección smart trotadoras: sin indicio estacional en la ruta y 18 corridas sin items.
-- thenorthface | deporte-equipamiento | hombre/accesorios/jockeys-sombreros: Colección jockeys sombreros: sin indicio estacional en la ruta y 24 corridas sin items.
-- thenorthface | deporte-vestuario | mujer/accesorios/calcetines: Colección calcetines: sin indicio estacional en la ruta y 24 corridas sin items.
-- thenorthface | deporte-calzado | zapatos/hombre/casuales: Colección casuales: sin indicio estacional en la ruta y 24 corridas sin items.
-- thenorthface | deporte-calzado | zapatos/hombre/trail-running: Colección trail running: sin indicio estacional en la ruta y 24 corridas sin items.
-- thenorthface | deporte-calzado | zapatos/hombre/trekking: Colección trekking: sin indicio estacional en la ruta y 24 corridas sin items.
-- thenorthface | deporte-calzado | zapatos/mujer/casuales: Colección casuales: sin indicio estacional en la ruta y 24 corridas sin items.
-- thenorthface | deporte-calzado | zapatos/mujer/trail-running: Colección trail running: sin indicio estacional en la ruta y 24 corridas sin items.
-- thenorthface | deporte-calzado | zapatos/mujer/trekking: Colección trekking: sin indicio estacional en la ruta y 24 corridas sin items.
-- trekbikeschile | deporte-equipamiento | bicicletas-electricas/precios-especiales-ebikes.html: Colección precios especiales ebikes: sin indicio estacional en la ruta y 24 corridas sin items.
-- trekbikeschile | deporte-equipamiento | equipamiento/componentes/tubos-de-asientos.html: Colección tubos de asientos: sin indicio estacional en la ruta y 24 corridas sin items.
-- trekbikeschile | deporte-equipamiento | equipamiento/vestuario-ciclismo/zapatos-para-mujeres.html: Colección zapatos para mujeres: sin indicio estacional en la ruta y 24 corridas sin items.
-- trekbikeschile | deporte-equipamiento | montana/por-categoria/cross-country.html: Colección cross country: sin indicio estacional en la ruta y 24 corridas sin items.
-- trekbikeschile | deporte-equipamiento | montana/por-categoria/enduro.html: Colección enduro: sin indicio estacional en la ruta y 24 corridas sin items.
-- trekbikeschile | deporte-equipamiento | montana/por-categoria/montana-electricas.html: Colección montana electricas: sin indicio estacional en la ruta y 24 corridas sin items.
-- trekbikeschile | deporte-equipamiento | montana/por-categoria/rigidas.html: Colección rigidas: sin indicio estacional en la ruta y 24 corridas sin items.
-- trekbikeschile | deporte-equipamiento | ruta/por-categoria/gravel.html: Colección gravel: sin indicio estacional en la ruta y 24 corridas sin items.
--
-- Reversible: UPDATE store_categories SET is_active=TRUE para estas mismas
-- ternas. No se toca publish_enabled ni se borran scrape_runs/listings.
-- Guarda de aplicación: una llave que haya emitido items desde esta
-- medición queda activa. No se aplicó desde este worktree.
-- =============================================================================

BEGIN;

WITH elegidas(slug, category_slug, store_key) AS (
    VALUES
        ('mammut', 'deporte-calzado', 'calzado/hombre/aproximacion'),
        ('mammut', 'deporte-calzado', 'calzado/hombre/trail-running'),
        ('mammut', 'deporte-calzado', 'calzado/mujer/aproximacion'),
        ('mammut', 'deporte-calzado', 'calzado/trail-running'),
        ('mammut', 'deporte-calzado', 'calzado/trekking'),
        ('mammut', 'deporte-equipamiento', 'equipamiento-mammut/escalada'),
        ('mammut', 'deporte-equipamiento', 'equipamiento-mammut/mochilas-y-bolsos/mochilas-de-uso-diario'),
        ('mammut', 'deporte-equipamiento', 'equipamiento-mammut/mochilas-y-bolsos/mochilas-monta-a'),
        ('mammut', 'deporte-equipamiento', 'equipamiento-mammut/mochilas-y-bolsos/mochilas-trail-running'),
        ('mammut', 'deporte-equipamiento', 'equipamiento-mammut/trail-running'),
        ('mammut', 'deporte-calzado', 'hombre/calzado/aproximacion'),
        ('mammut', 'deporte-calzado', 'hombre/calzado/casuales'),
        ('mammut', 'deporte-calzado', 'hombre/calzado/trekking'),
        ('mammut', 'deporte-vestuario', 'hombre/vestuario/camisas'),
        ('mammut', 'deporte-equipamiento', 'mujer/accesorios/jockeys'),
        ('mammut', 'deporte-calzado', 'mujer/calzado/aproximacion'),
        ('mammut', 'deporte-calzado', 'mujer/calzado/casuales'),
        ('mammut', 'deporte-calzado', 'mujer/calzado/trail-running'),
        ('mammut', 'deporte-calzado', 'mujer/calzado/trekking'),
        ('marmot', 'deporte-equipamiento', 'accesorios/cinturones'),
        ('marmot', 'deporte-equipamiento', 'accesorios/neceseres'),
        ('marmot', 'deporte-equipamiento', 'equipamiento/maletas-y-bolsos/duffle-bags'),
        ('marmot', 'deporte-equipamiento', 'equipamiento/maletas-y-bolsos/neceseres'),
        ('marmot', 'deporte-equipamiento', 'equipamiento/mochilas/backpacking'),
        ('marmot', 'deporte-equipamiento', 'equipamiento/mochilas/trekking'),
        ('marmot', 'deporte-equipamiento', 'equipamiento/newarrivals'),
        ('marmot', 'deporte-equipamiento', 'hombre/accesorios/jockeys-y-sombreros'),
        ('marmot', 'deporte-calzado', 'hombre/calzado'),
        ('marmot', 'deporte-equipamiento', 'mujer/accesorios/jockeys-y-sombreros'),
        ('marmot', 'deporte-calzado', 'mujer/calzado'),
        ('newbalance', 'deporte-equipamiento', 'mujer/accesorios/accesorios-de-futbol.html'),
        ('newbalance', 'deporte-equipamiento', 'mujer/accesorios/mochilas-y-bolsos.html'),
        ('newbalance', 'deporte-vestuario', 'ropa/ropa-urbana/pantalones.html'),
        ('newbalance', 'deporte-calzado', 'zapatillas/zapatillas-tenis.html'),
        ('newbalance', 'deporte-calzado', 'zapatillas/zapatillas-trail-running.html'),
        ('sparta', 'deporte-equipamiento', 'maquinas-de-ejercicios/smart-fitness/smart-bicicletas-estaticas.html'),
        ('sparta', 'deporte-equipamiento', 'maquinas-de-ejercicios/smart-fitness/smart-bogadoras.html'),
        ('sparta', 'deporte-equipamiento', 'maquinas-de-ejercicios/smart-fitness/smart-spinning.html'),
        ('sparta', 'deporte-equipamiento', 'maquinas-de-ejercicios/smart-fitness/smart-trotadoras.html'),
        ('thenorthface', 'deporte-equipamiento', 'hombre/accesorios/jockeys-sombreros'),
        ('thenorthface', 'deporte-vestuario', 'mujer/accesorios/calcetines'),
        ('thenorthface', 'deporte-calzado', 'zapatos/hombre/casuales'),
        ('thenorthface', 'deporte-calzado', 'zapatos/hombre/trail-running'),
        ('thenorthface', 'deporte-calzado', 'zapatos/hombre/trekking'),
        ('thenorthface', 'deporte-calzado', 'zapatos/mujer/casuales'),
        ('thenorthface', 'deporte-calzado', 'zapatos/mujer/trail-running'),
        ('thenorthface', 'deporte-calzado', 'zapatos/mujer/trekking'),
        ('trekbikeschile', 'deporte-equipamiento', 'bicicletas-electricas/precios-especiales-ebikes.html'),
        ('trekbikeschile', 'deporte-equipamiento', 'equipamiento/componentes/tubos-de-asientos.html'),
        ('trekbikeschile', 'deporte-equipamiento', 'equipamiento/vestuario-ciclismo/zapatos-para-mujeres.html'),
        ('trekbikeschile', 'deporte-equipamiento', 'montana/por-categoria/cross-country.html'),
        ('trekbikeschile', 'deporte-equipamiento', 'montana/por-categoria/enduro.html'),
        ('trekbikeschile', 'deporte-equipamiento', 'montana/por-categoria/montana-electricas.html'),
        ('trekbikeschile', 'deporte-equipamiento', 'montana/por-categoria/rigidas.html'),
        ('trekbikeschile', 'deporte-equipamiento', 'ruta/por-categoria/gravel.html')
)
UPDATE store_categories AS sc
   SET is_active = FALSE
  FROM elegidas AS e, stores AS s, categories AS c
 WHERE sc.store_id = s.id
   AND sc.category_id = c.id
   AND s.slug = e.slug
   AND c.slug = e.category_slug
   AND sc.store_key = e.store_key
   AND sc.is_active
   AND NOT EXISTS (
       SELECT 1 FROM scrape_runs AS r
        WHERE r.store_id = sc.store_id
          AND r.category_id = sc.category_id
          AND r.store_key = sc.store_key
          AND r.items_ok > 0
   );

COMMIT;
