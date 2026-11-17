# Ocho llaves de nieve: comprobación HTTP del 17-nov-2026

Medición entre las 14:53 y 14:55 UTC. Las ocho ternas seguían activas en
`store_categories`; cada una tenía 24 `scrape_runs` y cero `items_seen` y
`items_ok` acumulados. La última corrida de estas rutas empezó entre las 06:49
y las 07:25 UTC del mismo día. No había corridas `running` recientes.

Se consultó secuencialmente con `scrapers.http.HttpClient`, los headers normales
del adaptador Magento y `max_retries=0`. Primero se leyó `robots.txt` de cada
host: los tres respondieron 200, permiten las ocho rutas y declaran
`Crawl-delay: 3`. Cada petición al mismo host pasó por `rps=0.33`; no se
ejecutaron otros procesos de prueba contra esas tiendas. El código HTTP y las
redirecciones se capturaron con un hook de respuesta del cliente; los conteos
salen del grid y de `magento_html.parse_listing`.

| Tienda | Llave (`store_key`) | HTTP | Grid / parser | Evidencia del listado | Decisión |
|---|---|---:|---:|---|---|
| Marmot | [`equipamiento/mochilas/escalada-y-nieve`](https://www.marmot.cl/equipamiento/mochilas/escalada-y-nieve) | 200 | 0 / 0 | H1 «Escalada & Nieve»; mensaje Magento de categoría vacía | Conservar: vacía válida |
| Marmot | [`mujer/chaquetas/nieve`](https://www.marmot.cl/mujer/chaquetas/nieve) | 200 | 0 / 0 | H1 «Nieve»; mensaje Magento de categoría vacía | Conservar: vacía válida |
| Marmot | [`ni-os/vestuario-ni-os/ropa-de-ski`](https://www.marmot.cl/ni-os/vestuario-ni-os/ropa-de-ski) | 200 | 0 / 0 | H1 «Ropa de Ski»; mensaje Magento de categoría vacía | Conservar: vacía válida |
| Marmot | [`ni-os/vestuario/nieve`](https://www.marmot.cl/ni-os/vestuario/nieve) | 200 | 0 / 0 | H1 «Nieve»; mensaje Magento de categoría vacía | Conservar: vacía válida |
| The North Face | [`equipamiento/mochilas-tecnicas/ski-snowboard`](https://www.thenorthface.cl/equipamiento/mochilas-tecnicas/ski-snowboard) | 200 | 1 / 1 | H1 «SKI & SNOWBOARD»; declara 1 producto | Conservar: muestra productos |
| The North Face | [`hombre/chaquetas/ski-snowboard`](https://www.thenorthface.cl/hombre/chaquetas/ski-snowboard) | 200 | 3 / 3 | H1 «Ski & Snowboard»; declara 3 productos | Conservar: muestra productos |
| The North Face | [`ni-os/chaquetas/ski-snowboard`](https://www.thenorthface.cl/ni-os/chaquetas/ski-snowboard) | 200 | 0 / 0 | H1 «Ski & Snowboard»; mensaje Magento de categoría vacía | Conservar: vacía válida |
| Mammut | [`equipamiento-mammut/ski`](https://www.mammut.cl/equipamiento-mammut/ski) | 200 | 2 / 2 | H1 «Ski»; declara 2 productos | Conservar: muestra productos |

Las ocho terminaron en su propia URL, sin redirecciones. **Cinco son categorías
vacías válidas; tres muestran productos hoy. Ninguna es una ruta muerta, así que
no hay nada que desmapear ni se prepara otra migración.** Los 1, 3 y 2 productos
de las rutas con grid no aparecen en la serie hasta la última corrida; esta
medición no establece cuándo aparecieron ni cuánto aportarán tras la
deduplicación entre categorías.

El sitio confirma que las cinco categorías vacías siguen existiendo. No tenemos
datos de invierno: las tiendas outdoor se conectaron el 6-nov-2026. Por eso el
HTTP 200 vacío es compatible con reposición futura, pero **no demuestra** que la
tienda las vaya a rellenar en junio de 2027. Se mantienen activas para poder
detectar esa posibilidad; el ruido del canario se trata en otra rama.

Control de clasificación infantil usado al corregir el informe anterior:
`ni-os/vestuario/nieve`.startswith(`ni-os/`) es verdadero;
`mujer/chaquetas/nieve`.startswith(`ni-os/`) es falso. Entre las 42 llaves
históricamente vacías de Marmot, 17 tienen ese prefijo y 19 contienen `ni-os`
en cualquier lugar de la ruta; las dos adicionales están bajo `equipamiento/`.
