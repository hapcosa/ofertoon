# Caché del índice de Líder — 2026-11-24

## Decisión previa a la implementación

Una fila por tienda guardará juntos el `Last-Modified` del `siteindex.xml` y un
JSON con las listas completas de URLs por llave. El reemplazo será un solo
`INSERT ... ON CONFLICT DO UPDATE`, después de recorrer y validar todos los
sitemaps. Así, una interrupción no puede combinar un validador nuevo con URLs
viejas. El caché incluye `limpieza-de-ropa` cuando el sondeo está pausado; el
cursor del sondeo sigue siendo independiente y no se reinicia por un 304.

Solo se envía `If-Modified-Since` cuando la fila contiene listas para **todas**
las llaves requeridas en la pasada. Si se activa una llave nueva sin snapshot,
el índice se pide sin condición y se reconstruye el catálogo completo. Si el
índice devuelve 304, se reutilizan las listas y no se pide ningún sitemap de
producto. Si devuelve 200, se recorren todos y se reemplaza la fila solo al
final. Sin `Last-Modified` se recorre de nuevo en la pasada siguiente.

El validador es del índice, no de cada sitemap. Confiar en un 304 erróneo podría
dejar URLs antiguas: algunas fichas responderían 404, caso que el adaptador ya
salta y registra. Otras fichas nuevas podrían faltar hasta que cambie el índice
o se invalide el snapshot. El riesgo se acepta porque el origen confirmó que el
índice no cambió; sigue siendo una inferencia de coherencia de sus sitemaps, y
los canarios de ingesta detectan caídas de cobertura. No se usarán snapshots
incompletos ni se reemplazará una fila tras un recorrido fallido.

## Verificación local

- Los 29 tests de `tests/test_lider.py` pasan, incluidos 304 sin petición de
  sitemaps, 200 con reemplazo y llave nueva que fuerza GET incondicional.
- La migración 79 se ejecutó dos veces en `ofertas_test_lider4`; la tabla existe
  y el adaptador insertó, leyó y reemplazó la fila. Producción no se tocó.
- Medición con `HttpClient` real, `httpx.MockTransport`, cinco sitemaps y límite
  de 1 petición/s: recorrido completo **5,008 s y 6 requests**; 304 **1,002 s y
  1 request**, cero sitemaps; ahorro observado **4,006 s**. La muestra mide el
  mecanismo y el limitador locales. Para los 1.031 sitemaps reales, la reducción
  de requests depende de que el índice devuelva 304; no se midió una pasada
  completa contra la tienda en esta verificación.
