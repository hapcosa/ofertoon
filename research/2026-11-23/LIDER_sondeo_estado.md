# Líder: estado del sondeo de `limpieza-de-ropa` — decisión previa al código, 2026-11-23

La llave completa de limpieza se pausa en `store_categories.is_active=false`.
El runner deja de crear `scrape_runs` para ella; `aceites-y-condimentos` sigue
activa y es el ancla del sondeo. En su `discover`, el adaptador reutiliza los
sitemaps que ya paga, pide hasta 100 fichas de limpieza y **no emite** esos
productos. Por eso el sondeo no crea `price_points`, candidatos, una fila de
`scrape_runs` ni una muestra del canario de limpieza. Sí agrega ~100 s a la
duración de la corrida de aceites; eso se debe leer como tiempo compartido, no
como 100 productos de aceites.

## Por qué hay una fila persistente

`floor(fecha / 12 h) mod 16` no garantiza rotación sin reemplazo: las pasadas
medidas empiezan cada 12,6–14 h, y un reinicio, falla o pasada manual puede
saltar o repetir un grupo. El estado en memoria tampoco sobrevive al reinicio
del contenedor, y el scraper no tiene un volumen durable. Una fila específica
de Líder guarda el **snapshot ordenado de URLs** y el offset siguiente. Así
cada intento completado avanza exactamente 100 posiciones, aun si entre
pasadas cambia el sitemap. El snapshot se renueva solo al terminar el ciclo;
con 1.594 URLs se cubre en 16 sondeos. URLs nuevas pueden esperar hasta el
siguiente ciclo, límite ya declarado en `LIDER_estabilidad.md`.

La fuente de verdad del modo es la fila de `store_categories`:

- `is_active=false`: se sondea la llave desde aceites; una ficha `Product` con
  precio pagable, validada por `product_from_page`, cambia la fila a `true`
  **después** de terminar el lote. El runner ya cargó los targets de esta
  pasada, así que el recorrido completo empieza recién en la siguiente.
- `is_active=true`: limpieza corre normalmente. Si un recorrido **completo**
  termina con **cero** fichas pagables, se vuelve a poner `false` antes de
  registrar el cero como fallo. Con 1 o más fichas permanece activa; cero es el
  umbral explícito de reentrada. Una excepción que interrumpa el recorrido no
  cambia el modo.

La fila de estado guarda solo `probe_urls` y `next_offset`; no duplica el modo.
Se actualiza el offset solo tras terminar el lote: si falla un request distinto
de 404, el mismo grupo se reintenta en la próxima pasada. Un muro HTTP 200 no
es señal; `ProductGroup`, `OutOfStock` sin precio, precio ilegible o inválido
tampoco. La transición de modo y el avance del offset se hacen juntos en una
transacción corta **después** de los requests, sin sostener un bloqueo de base
durante ~100 s de red.

La migración de esta tarea crea la fila de estado y pausa la llave. Es también
el interruptor de activación inicial; el código, por sí solo, deja las demás
llaves de Líder en su comportamiento actual. El despliegue coordinado debe
reconstruir imagen antes de aplicar la migración, y verificar `is_active=false`
y la fila de estado en la base antes de recrear el scraper.
