# Canario de completitud cuando robots limita a la primera página

**Revisión read-only: 2026-11-09 13:57 UTC.** Producción registraba 29
`partial` de 63 llaves Sparta en las últimas 24 h, sin corridas `failed`. El
mensaje de una hoja era `canario: 36 de 94 que declara la tienda (paginación
incompleta)`. La migración 52 declara que robots prohíbe cualquier query
string y que 36 es el techo de la primera página. Tricot tiene el mismo modo
de acceso para seis de sus nueve hojas; la migración 54 ya figuraba aplicada
en `schema_migrations`, pero aún no había `scrape_runs` de Tricot en la
consulta de las 13:57 UTC.

El código confirma el diagnóstico: `scrapers/runner.py:canary_verdict`
recibe `(enumerated, declared)` de `CountingAdapter`. Si `enumerated <
declared`, devuelve `partial` **siempre**. No recibe ninguna señal de que la
página 2 sea inaccesible por robots, así que no distingue un corte inesperado
de una limitación conocida. En `runner.ingest_category`, el veredicto se
registra después de persistir las observaciones. No es un error del adaptador
Sparta ni razón para intentar paginar contra robots.

**Corrección sobre el impacto:** `runner.pasadas_flacas` no suma estados.
`db.volumen_por_pasada` agrega `items_ok` de `scrape_runs`, sin filtrar por
`status`, y luego `pasadas_flacas` compara el volumen con su mediana. Por eso
estos `partial` **no contaminan directamente** esa guarda de volumen. Sí
generan ruido permanente en el canario por llave y en el resumen/alerta de
corridas parciales; hacen más difícil ver una caída real de Sparta o Tricot.

## Propuesta para decisión del dueño

Declarar por llave un **techo alcanzable de primera página** separado del
total comercial declarado. Para Sparta el techo medido es 36; para Tricot,
60 en sus hojas sin paginación. El canario compararía `enumerated` contra
`min(declared, reachable_cap)` y también contra su mediana histórica cuando
existe; mantendría el total comercial como dato de cobertura (p. ej. 36/94),
sin llamarlo falla de paginación. Así, una caída de 36 a 20 seguiría dando
`partial`, mientras 36/94 sería `ok` dentro del techo permitido. En hojas
realmente paginables, conservar la comparación exacta actual contra
`declared`.

Esta nota **no cambia la guarda**. Modificar la interfaz `CountingAdapter`,
la lógica de `canary_verdict` o los umbrales afecta todas las tiendas que
declaran totales y queda para decisión explícita del dueño.
