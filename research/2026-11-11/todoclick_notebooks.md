# Todoclick / Notebooks — investigación del 11 de noviembre de 2026

**Decisión de implementación:** conectar solo la llave de navegación
`notebooks-483` a `tecno-notebooks`, con publicación inicial apagada. Se excluye
el precio anómalo exacto de $21.539.990 observado en tres notebooks agotados;
los demás productos con precio siguen entrando, incluso agotados. El detector
medirá la rebaja solo contra la baseline propia. La aceptación será 30 días
después de la **primera ingesta real**.

## Las doce preguntas

1. **Plataforma:** PrestaShop real. La portada y el HTML de la categoría
   contienen `prestashop`, y las tarjetas usan `data-id-product` y
   `.js-product-miniature`. La URL sale del sitemap y de la navegación de la
   tienda: <https://todoclick.cl/notebooks-483>.
2. **Robots:** `https://todoclick.cl/robots.txt` respondió 200. El bloque
   `User-agent: *` permite tanto `/notebooks-483` como `?page=2` con el UA del
   proyecto (`RobotFileParser.can_fetch`); no declara `Crawl-delay`. Prohíbe
   consultas de orden `?order=`, `?n=` y búsquedas, que no se usan. Se fija
   0,5 rps conservador.
3. **Acceso y headers:** dos barridos completos de 19 páginas cada uno dieron
   200 con el juego default de `HttpClient`: UA identificable
   `(+ofertascl-bot)`, `Accept-Language: es-CL,es;q=0.9`, más los defaults de
   `httpx`. No se necesitó UA de navegador ni se hicieron sondas con un cliente
   distinto.
4. **Paginación y fin:** `?page=N` entrega 40 tarjetas en las páginas 1–18 y
   21 en la 19. La 20 responde 200 **sin tarjetas ni total**; no hay que
   pedirla para terminar porque la 19 ya satisface el total declarado.
5. **Orden:** los dos barridos devolvieron los mismos 741 `data-id-product` en
   el mismo orden, sin duplicados: cobertura 1,0000. El HTML difería en 12
   bytes entre barridos (13.082.114 contra 13.082.126 bytes), sin cambiar IDs.
6. **Total:** el HTML declara `Mostrando 1-40 de 741 artículo(s)` en la primera
   página y el mismo 741 en las 19. Permite canario **exacto**, contando IDs
   antes de descartar tarjetas sin precio.
7. **Identidad:** ninguna de las 741 tarjetas contiene `ean13`, `gtin` o
   `barcode`. Dos fichas contrastadas tampoco mostraron esos campos. Se
   conserva `data-id-product` como `store_sku`; **GTIN del listado: 0/741**.
   No se promete identidad entre tiendas. La marca y referencia de fabricante
   aparecen en la ficha, pero pedir 741 fichas por pasada costaría demasiado;
   el adaptador no las abre.
8. **Precio tachado:** 6/741 tarjetas tienen `.regular-price` y en las seis es
   mayor al precio vigente. Tres están disponibles y tres agotadas. Solo se
   guarda como evidencia; no calibra θ ni alimenta el descuento real.
9. **Stock:** 660/741 tarjetas muestran `.out-of-stock` con «Agotado» y enlazan
   a «+ Info» en vez de tener botón de compra; las otras 81 traen botón
   `button.add-to-cart` y no muestran esa etiqueta. Caso de control vivo:
   producto 10978 mostró «Disponible 104 unidades» y botón habilitado en la
   ficha; producto 10984 mostró «Sin stock» y botón principal deshabilitado.
   No se infiere disponibilidad de una etiqueta de marketing.
10. **Centinelas y CLP:** hay 738 precios legibles como CLP enteros y tres
    tarjetas sin precio. El máximo disponible es $3.873.990; el segundo valor
    distinto más alto del catálogo es $6.932.990. Tres notebooks Lenovo
    agotados (IDs 9224, 9223 y 9216) muestran exactamente **$21.539.990**,
    cifra anómala para sus especificaciones y repetida en modelos distintos.
    Está debajo de `MAX_PLAUSIBLE_CLP`, así que el adaptador la excluye por
    valor exacto. Ningún otro precio se excluye por esta regla.
11. **Llave y taxonomía:** `notebooks-483` es una hoja de la navegación
    `Computación → Notebooks y Accesorios → Notebooks`, no una vitrina de
    ofertas. Su 89% de agotados también muestra que no está filtrada por
    disponibilidad. `notebook-477` es el padre y solapa con la hoja; se evita.
    `notebooks-gamer-667` es una hoja hermana de 31 IDs, sin solape con los
    741 y con solo uno disponible; se deja fuera de esta conexión. La llave
    única propuesta no puede duplicar observaciones entre llaves.
12. **Costo por pasada:** 19 GET, **13.082.114 bytes** HTML descomprimidos en
    el primer barrido; 741 IDs enumerados, 735 `RawProduct` con precio después
    de descartar tres sin precio y los tres valores anómalos, de los cuales
    81 tienen stock. A 0,5 rps son por lo menos 38 segundos más latencia y
    parseo. Es una tajada del catálogo, no se declara estado 5 de catálogo
    completo para Todoclick.

## Guardas que debe probar el adaptador

- Primera página sin tarjetas o sin total: `NotAListingPage`, no corrida `ok`
  vacía.
- Contar `data-id-product` antes del filtro de precio; si faltan filas o se
  repite una página, el canario exacto debe delatarlo.
- Conservar agotados en la serie y usar el stock del propio listado; el fixture
  real incluye uno disponible, uno agotado y uno con precio anómalo.
- `price_normal` solo si supera el vigente; ambos en CLP enteros.

## Alerta de cambio del centinela (11-nov, continuación)

Sobre los mismos 741 artículos, el patrón «un precio compartido por tres o más
SKUs distintos y todos agotados» dio **29 precios**. Solo uno era el centinela
conocido: los otros **28 son precios plausibles**, compartidos por notebooks
distintos; incluso $699.990 aparece en 13 agotados. Subir `n_skus` hasta 10
dejaría un falso positivo y perdería el centinela de tres. La condición «todos
agotados» ya estaba aplicada y tampoco basta.

La alerta queda limitada al patrón repetido entre al menos tres agotados **y**
precio superior al mayor precio comprable del mismo barrido. Ese máximo fue
$3.873.990: solo $21.539.990 cumple en esta muestra, por lo que el falso
positivo observado es 0/28. El límite es explícito: un nuevo placeholder que
caiga dentro del rango de precios comprables no activará la alerta. El valor
exacto conocido sigue excluido; los valores nuevos solo se avisan, no se
rechazan. Un test cambia el precio a $20.539.990 y verifica el warning; al
quitar la llamada de logging **en el archivo del adaptador**, el test falla.
