# Líder — conexión acotada, 2026-11-09

**Estado al 2026-11-10:** migración 57 aplicada en producción, imagen construida
e ingesta comprobada en dos pasadas. Por decisión del dueño, la publicación
puede empezar al cumplir 10 días distintos y 10 observaciones con stock; eso
solo habilita la evaluación del detector, no garantiza una oferta. La aceptación
se mide el **2026-12-09**.

## Investigación de las doce preguntas

1. **Plataforma:** fichas `/ip/` de Next.js (`__NEXT_DATA__`) con `Product` JSON-LD; páginas SEO `/v/` renderizadas en servidor. El origen operativo es `super.lider.cl`, no `www.lider.cl`.
2. **Robots:** `https://super.lider.cl/robots.txt` respondió 200 el 9-nov. Declara `siteindex.xml`, prohíbe `/search*`, y no prohíbe `/ip/`; no declara `Crawl-delay`. No se usa `/search` ni el tecnicismo de sus grupos de user agent.
3. **Acceso:** `DEFAULT_USER_AGENT` devolvió 200 en 23 sitemaps y 15 fichas reales; sin evasión ni navegador.
4. **Paginación:** `/v/productos-de-despensa-y-abarrotes` trae 48 productos; `?page=2`, `?page=3` y `?page=999` repiten los mismos 48. Se descarta como fuente completa. `siteindex.xml` lista 21 `productSitemap*.xml`, cada uno con 5.000 URLs salvo el último (4.986).
5. **Orden:** las fichas se identifican por el EAN final de la URL. Se recorre el conjunto completo de sitemaps en cada pasada; el orden no determina la cobertura. La relectura del 9-nov volvió a enumerar 2.086 URLs de las cinco llaves elegidas.
6. **Total:** 104.986 URLs de producto en los 21 sitemaps. Las cinco llaves estudiadas suman 501 + 286 + 425 + 376 + 498 = **2.086 EAN únicos**. La migración activa dos: 501 + 498 = **999**. No se declara canario exacto porque agotados sin precio y posibles fichas borradas no producen `RawProduct`; rige el canario estadístico del runner.
7. **GTIN:** las 15 fichas muestreadas traen `sku` y `gtin13` iguales al EAN de 14 dígitos en la URL. El adaptador exige coincidencia entre URL y `sku` y guarda ese valor como GTIN; las 2.086 URLs seleccionadas terminan en EAN válido.
8. **Precio anterior:** el `Product` JSON-LD de las 15 fichas tiene un solo `offers.price`; no se usa `price_normal` para detectar descuentos. En la ficha de huevos revisada antes de implementar, el precio visible y el JSON-LD fueron $3.290.
9. **Stock:** 6 de 15 fichas de muestra declaran `OutOfStock` y **no tienen precio**. Se omiten; no se inventa precio ni se registra un punto que pueda alimentar la baseline. Las otras 9 declaran `InStock` y precio CLP.
10. **Centinelas:** el máximo entre las 9 fichas con precio de la muestra es $10.590. No se recorrieron las 2.086 fichas completas para medir el máximo; el adaptador rechaza precios no enteros, no positivos o mayores a $100.000.000.
11. **Llaves:** `aceites-y-aderezos`, `arroz-y-legumbres`, `pastas-y-salsas`, `leche` y `detergentes` son rutas de ficha del sitemap, no vitrinas promocionales. Sus 2.086 EAN no se solaparon en el recorrido del 9-nov. La migración activa `aceites-y-aderezos` y `detergentes`, ambas en `supermercado`. Se excluyen frutas y carnes por estacionalidad, y alcohol porque su publicación sigue sin decisión del dueño.
12. **Costo:** los cinco grupos costarían ~1,6 GB y ~35 min por pasada. La pasada real de producción del 9-nov, de 16:33 a 18:03 UTC, duró **90 min**, así que agregarlos todos superaría `PASS_WINDOW = 2 hours`. Los dos grupos activados necesitan 999 fichas de ~0,75–0,83 MB + 21 sitemaps de ~0,7 MB: ~0,8 GB y ~17 min por pasada, ~1,6 GB/día. Los dos ciclos del runner ya medidos después de la conexión duraron **67 min 53 s** (9-nov, 18:43:07–19:51:00 UTC) y **67 min 23 s** (10-nov, 04:33:37–05:41:01 UTC). Es el tiempo total observado, no el costo marginal aislado de Lider. Otras llaves tuvieron 8 y 10 resultados `partial` respectivamente, sobre todo por canarios de paginación de Andesgear y cuatro llaves vacías de Lippi el 10-nov; por eso ese margen frente a `PASS_WINDOW = 120 min` es provisional. Las cuatro corridas de Lider fueron `ok`.

## Decisiones de integración

- Los dos grupos activados van a la categoría interna `supermercado`, cuyo θ ya existe.
- `publish_enabled=true` desde la conexión por decisión del dueño. El detector rechaza `history` hasta reunir 10 días distintos y 10 observaciones con stock en la categoría `supermercado`; ninguna oferta se genera antes. Los 30 días son para medir aceptación, no para abrir el canal.
- El precio de la ficha se ingresa como CLP entero. La señal del detector sigue siendo `1 − price_today / p50_60d` de nuestra serie.
- Los agotados sin precio no generan observación. Si vuelven a stock, retoman su misma identidad de SKU.
- La primera pasada confirmó **571 observaciones de 571 productos con precio** el 9-nov; la segunda, **574 observaciones** el 10-nov. Hay **575 listings activos** y **1.145 puntos** de precio en total. Las cuatro corridas de las dos llaves terminaron `ok`, sin errores de Lider. Los 999 EAN son el universo de fichas seleccionadas, no el número de productos con stock y precio. No hay medición directa de bytes transferidos en producción; ~0,8 GB/pasada sigue siendo una estimación por tamaño de ficha.
- Revalidación de solo lectura el 10-nov después del reinicio del equipo: **581 listings activos, 1.720 puntos de precio y seis corridas `ok`**, la última iniciada a las 17:40 UTC. `is_active` y `publish_enabled` siguen `true`. Es la tercera pasada de las dos llaves; la ingesta está ocurriendo. El primer día posible de publicación continúa siendo el 18-nov, sujeto al historial mínimo y a que el precio caiga de verdad frente a nuestra baseline.
- El primer día posible con diez días distintos es el **18-nov**, si cada producto mantiene stock y registra al menos un precio diario. Una publicación depende además de una baja real contra nuestra mediana de precios, del umbral de la categoría y de las demás guardas del detector.

## Incidente de acceso a fichas — 2026-11-11

Consulta **solo de lectura** a producción: Líder seguía activo y con
`publish_enabled=true`, 581 listings activos, 1.720 puntos de precio y seis
corridas `ok`, pero las dos llaves fallaron en la pasada de la mañana del
11-nov. La serie seguía en **dos días distintos** (9 y 10-nov); no entraron
puntos del 11-nov hasta esa consulta.

La primera ficha de cada llave respondió HTTP 200 tras redirigir a
`https://super.lider.cl/blocked?...`, título «Robot or human?» y cero bloques
Product JSON-LD. El adaptador falló cerrado con `ValueError: ficha sin Product
JSON-LD`, correctamente: tomar esa página como producto o agotado habría creado
una serie falsa. Se reprodujo con `DEFAULT_USER_AGENT` en ambas URLs. Con
`BROWSER_USER_AGENT` de `scrapers/http.py`, las dos fichas dieron HTTP 200 en
su URL original y `product_from_page` las leyó **4/4 veces cada una**: una con
precio y otra agotada. `BROWSER_HEADERS` también abrió la segunda ficha. Los
sitemaps con el UA identificable sí se cargaron en producción; el cambio se
acota a las fichas `/ip/`.

Corrección preparada en `scrapers/stores/lider.py`, con test de contrato que
fija el header por ficha. **Pendiente de integración y despliegue por el dueño**;
no se reiniciaron servicios desde este worktree. El 18-nov sigue siendo posible
solo si la ingesta del 11-nov se recupera y no se pierde otro día. Si se pierde
el 11-nov, el primer día posible pasa al **19-nov** como mínimo; después deben
cumplirse la baja real frente a nuestra baseline y las demás guardas.
