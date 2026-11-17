-- Abrir al canal las catorce tiendas que ya ingieren. Decisión del dueño del
-- 2026-11-17. Número 74: barrido de los nueve árboles a las 13:20 UTC dio
-- máximo 73 (`73_lippi_cortavientos_kids_inactiva`, sin aplicar).
--
-- POR QUÉ ESTO NO PUBLICA NADA HOY, Y ESTÁ MEDIDO ANTES DE APLICARLO
-- El flag de la tienda no es el que decide cuándo sale una oferta: el piso lo
-- pone `categories.min_history_days` = 10, y se cuenta **por listing y en días
-- distintos CON STOCK**. Medido el 2026-11-17:
--
--     tienda              listings   mejor_dias   listings ya en 9 días
--     abc                      887            9                     728
--     spacestore               633            9                     586
--     tricot                   490            9                     448
--     petvet                 2.769            8                       0
--     dandipet                 441            8                       0
--     biopetshop             2.999            7                       0
--     volkanica              2.351            7                       0
--     asics                  1.001            7                       0
--     todoparasumascota        865            7                       0
--     lamascota                151            7                       0
--     tecnoplaza               150            7                       0
--     casaroyal                146            7                       0
--     maderagarage             122            7                       0
--     myshop                    65            7                       0
--
-- **Ninguna tiene un solo listing con 10 días**, así que al aplicar esto el
-- detector las sigue rechazando por `history`. Las tres de 9 días cruzan el
-- 2026-11-18 y las once de 7-8 entre el 19 y el 20. Abrirlas hoy es correcto
-- justamente por eso: el gate real ya está puesto más abajo y no hay que acordarse
-- de volver.
--
-- ⚠️ ESTO SE APARTA DEL §PASOS 1.6, Y ES A PROPÓSITO
-- El proceso del repo dice que una tienda nace `publish_enabled = FALSE` y que el
-- dueño la abre **después de su aceptación a los 30 días**
-- (`scripts/aceptacion_tienda`). Estas catorce tienen 7 a 9 días de serie, no 30.
-- El dueño decidió abrirlas contra el piso de 10 días en vez de contra la
-- aceptación, con el canal **sin suscriptores**, que es la misma concesión de
-- período de prueba que justifica el piso de 10 (regla 5). Lo que se pierde es la
-- evaluación formal antes de publicar; lo que se gana es que el canal deje de
-- salir de cuatro tiendas — tottus, andesgear, falabella y paris son 399 de ~470
-- posts de los últimos 7 días.
--
-- 🔴 CUATRO TIENDAS QUEDAN AFUERA Y NO ES CAUTELA, ES FALTA DE EVIDENCIA
-- `todoclick`, `alltec`, `bip` y `pardorepuesto` se conectaron hoy (migraciones
-- 67, 69, 70 y 72, aplicadas a las 13:18 UTC) y tienen **0 listings y 0 corridas**:
-- su adaptador **nunca corrió en producción**. Abrirlas sería afirmar que
-- funcionan sin un solo dato. Su primera pasada es la de las ~17:48 de hoy; si
-- sale `ok`, se abren con una línea:
--
--     UPDATE stores SET publish_enabled = TRUE
--      WHERE slug IN ('todoclick','alltec','bip','pardorepuesto');
--
-- `lider` tampoco está acá: ya tiene `publish_enabled = TRUE` desde la 57 y su
-- problema es otro — está en 0 items desde el 13-nov porque movió sus sitemaps a
-- `www.lider.cl` y el adaptador sigue exigiendo `super.lider.cl`.
--
-- Revertir es una línea:
--     UPDATE stores SET publish_enabled = FALSE WHERE slug IN (...los catorce...);

BEGIN;

UPDATE stores
   SET publish_enabled = TRUE
 WHERE slug IN (
        'abc', 'spacestore', 'tricot',
        'petvet', 'dandipet',
        'biopetshop', 'todoparasumascota', 'lamascota',
        'volkanica', 'asics',
        'tecnoplaza', 'casaroyal', 'maderagarage', 'myshop'
       )
   AND NOT publish_enabled;

COMMIT;
