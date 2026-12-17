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

La propuesta anterior de usar solo un **techo alcanzable** era incompleta:
si una hoja pasa de `36/94` a `36/95`, `min(declared, 36)` sigue siendo 36 y
el canario contestaría `ok`. Ese producto nuevo queda fuera del catálogo
observado sin aviso, justo el crecimiento que el chequeo exacto actual hace
visible. La mediana de `items_seen` tampoco lo detecta: sigue viendo 36.

Proponer una **excepción explícita y fija por llave** con dos números
auditados **por llave**: capacidad de la página permitida (`cap`) y faltante
conocido al aceptarla (`approved_gap = declared - enumerated`). En las hojas
parciales medidas de Sparta la primera página entregó 36; en las seis hojas
parciales de Tricot entregó 60. Cada excepción debe guardar su propio `cap`
y su `approved_gap` con el total real de esa llave, nunca una constante de
tienda. No se reestima automáticamente con la mediana: eso
silenciaría un crecimiento no revisado. En cada pasada:

1. `enumerated < min(declared, cap)` → `partial`: cayó incluso la página que
   robots permite.
2. `declared - enumerated > approved_gap` → `partial`: hay más productos sin
   observar que en la cobertura aceptada, aunque la página 1 siga llena.
3. Si ambas comprobaciones pasan, la corrida puede ser `ok`, pero el resumen
   debe seguir mostrando `enumerated/declared` como **cobertura limitada**.

Ejemplo con excepción aprobada en `36/94` (`cap=36`, `approved_gap=58`):

| Lectura siguiente | Veredicto | Motivo |
|---|---|---|
| `36/94` | `ok`, cobertura limitada | Faltante conocido de 58. |
| `36/95` | `partial` | Faltante 59: un producto nuevo fuera de alcance. |
| `20/94` | `partial` | Página permitida incompleta y faltante 74. |
| `36/80` | `ok`, cobertura limitada | Disminuyó el faltante conocido. |

Un `partial` por crecimiento permanece hasta revisar la nueva cobertura y
actualizar explícitamente el faltante aprobado. Si el total baja y luego
sube sin superar la cobertura ya aceptada, no hay *más* productos ocultos
que al aprobar la excepción; esa limitación también queda visible en el
resumen. Para llaves paginables, conservar el chequeo exacto actual sin
excepción. Una llave sin `cap` y `approved_gap` aprobados también conserva
el comportamiento actual.

Esta nota **no cambia la guarda**. El diseño requiere conservar y mostrar el
total declarado por corrida, introducir la excepción por llave y decidir
cómo se representa la cobertura limitada en alertas y datos. Modificar la
interfaz `CountingAdapter` o `canary_verdict` afecta otras tiendas que declaran
totales y queda para decisión explícita del dueño.
