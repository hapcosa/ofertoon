# Kupfer: el 0 medía nuestra cobertura, pero ampliarla no va a producir ofertas

Medido el **2026-12-08 entre las 16:00 y las 17:40 UTC**. Recorrido completo de
las **292 hojas** del árbol de categorías de `kupfer.cl` con el parser del propio
repo (`magento_html.parse_listing`), 0 errores. La migración **81** queda escrita
y **sin aplicar**.

---

## 1. Confirmo el diagnóstico del encargo, con medición propia

| | |
|---|---|
| llaves conectadas | **1** (`.../herramientas-electricas.html`) |
| listings | **25**, los 25 activos, desde el 24-sep |
| observaciones | 2.893 |
| listings que **nunca** cambiaron de precio | **24 de 25** |
| el único que movió | SKU `30511`, $7.645 → $8.687 (**hacia arriba**) |
| candidatos | **1.524**, los 1.524 por `threshold` |
| `max(discount_real)` | **0.0000** · media **−0,0018** |

La tienda está sana: su home y la URL exacta de su llave contestan 200 hoy, y sus
corridas `failed` del 7 y 8-dic son del apagón de infraestructura
([`APAGONES_diciembre.md`](APAGONES_diciembre.md)), no suyas.

⚠️ **`CLAUDE.md` dice "kupfer sigue en 0/919"**. Ese 919 no se corresponde con
nada medible: la base tiene **25** listings. Corregir cuando se toque la doc.

## 2. El catálogo real no es 12.594 ni 11.374

El `robots.txt` declara `https://kupfer.cl/media/sitemap/sitemap.xml` (el
`/sitemap.xml` de la raíz contesta 200 con **0 `<loc>`**, así que usar ése se lee
como "no hay sitemap"). Ese índice trae dos archivos, 12.594 URLs en total:

```
11.374  fichas de producto   (un solo segmento, termina en -NNNN.html)
   372  categorías            (16 raíces, 292 de ellas hojas)
   431  catalog/category/view/id/NNN  (las mismas categorías por id)
   417  otras (raíz, CMS)
```

**Pero lo alcanzable por categoría es 5.224**: la suma de lo que declaran las
223 hojas que tienen productos (69 hojas están vacías). La diferencia son fichas
que el sitemap publica y ninguna hoja del árbol lista. El número que importa para
elegir llaves es 5.224, no 12.594.

## 3. 🔴 Kupfer no pagina, y eso es el techo de todo

Su `robots.txt` prohíbe `?p=` — verificado hoy — así que `paginates = False` y
**cada llave rinde a lo sumo 36 productos en una sola request**. La regla que el
adaptador ya documenta es "solo se le conectan categorías que entren en una
página de 36", y acá se respeta:

```
hojas con productos          223   declaran 5.224
hojas que CABEN en 36        189   declaran 1.961   ← el universo elegible
hojas que NO caben            34   declaran 3.259, veríamos 1.224
```

Conectar una hoja de más de 36 la deja en `partial` **permanente**:
`completeness()` compara 36 contra 178 y el runner marca `partial` en cada
pasada. Una alarma que suena siempre es una alarma apagada, así que las 34 quedan
afuera — entre ellas seis de las ramas que sí entran: `abrasivos` (178),
`soldaduras` (173), `accesorios-soldaduras` (170), `llaves-y-dados` (128),
`accesorios-de-corte` (124), `otras-herramientas-manuales` (41).

## 4. 🔴 La trampa B mordió, y en el lugar menos visible

**La llave que ya está conectada es padre de tres hojas del árbol.** Medido sobre
SKUs reales, no sobre los `count` declarados:

```
herramientas-electricas.html                20 SKUs   (declara 20)
  accesorios-herramientas-electricas.html    7
  esmeriles.html                             9
  taladros-y-rotomartillos.html              4
unión de las tres = 20 · hijas ⊆ padre = True · padre − hijas = ∅
→ conectar las cuatro duplicaría 2,00× las 20 series que ya existen
```

Así que **las tres hijas no se conectan**: el padre las cubre en una request en
vez de tres. Esto quedó convertido en guarda (`test_ninguna_llave_de_kupfer_
contiene_a_otra`), que lee las llaves del SQL de **todas** las migraciones —
ningún test puede verlas en la base, porque el `_truncate_state` del conftest
borra `store_categories`— y falla si alguien agrega una hija más adelante.
Mutación de control hecha: agregando `esmeriles.html` al SQL, la guarda falla
nombrando el par exacto.

Sobre las 223 hojas del árbol completo la duplicación medida es **1,001×** (un
solo SKU en dos hojas), así que el árbol es plano en general. El caso padre/hija
es la excepción, y es justo la que importaba.

## 5. Las 22 llaves que entran, y por qué no son 189

De las 189 hojas elegibles, **22** pertenecen a `ferre-herramientas`:
herramientas manuales (6), mantención industrial (7) y soldadura y corte (9).
**229 productos, 229 SKUs únicos, cero repetidos, ninguna llave prefijo de otra.**
Con la llave vieja: **249 productos contra 25 de hoy, 10×**.

⚠️ **Las otras 164 hojas —1.712 productos— no entran, y no por costo: no tienen
categoría en la taxonomía.**

| rama | hojas que caben | productos |
|---|---:|---:|
| `seguridad-industrial` (cascos, guantes, chalecos, calzado) | 90 | **801** |
| `barras-de-acero` | 14 | 172 |
| `amarre` | 13 | 133 |
| `izaje-y-traccion` | 7 | 111 |
| `aceros-inoxidables-y-aluminio` | 6 | 99 |
| `canerias` | 5 | 99 |
| `pesca-y-cultivo` | 4 | 84 |
| `aceros-estructurales` | 4 | 70 |
| `mangueras-y-conexiones` | 5 | 60 |
| resto (filtración, oleohidráulica, fluido, energía) | 16 | 83 |

Las 19 categorías de la taxonomía no tienen dónde poner acero estructural ni
elementos de protección personal. Rutearlos a `ferre-herramientas` mediría una
barra SAE 1045 contra el θ de una herramienta eléctrica y la publicaría en el tema
de herramientas: **es el error de Sparta**. Abrir una categoría nueva es decisión
del dueño —θ de partida explícito y sin calibrar, más un `message_thread_id` que
una migración no puede inventar—, así que queda abierto y medido.

## 6. Costo: 44 segundos

22 requests nuevas a `rate_limit_rps = 0.5`. La pasada ya dura 99-168 min con 779
corridas; kupfer pasa de 2 corridas a 24. **Es la ampliación más barata que el
repo tiene medida**: 10× la cobertura de una tienda por menos de un minuto.

**Y contra qué tope quedaría limitada si algún día publica**: `ferre-herramientas`
ya tiene 8.175 listings de nueve tiendas, así que el limitante de kupfer sería
`MAX_PER_STORE_PER_DAY = 5`, no su catálogo. Ampliar a 249 SKUs **no multiplica lo
publicado**; habilita que exista un candidato.

## 7. 🔴 Lo que la ampliación NO arregla

**Kupfer no mueve precios, y eso no lo cambia ninguna llave.** Tres mediciones
independientes:

1. 24 de sus 25 listings sin un cambio de precio en **75 días**.
2. 1.524 candidatos con `max(discount_real) = 0.0000`. No es que θ sea exigente:
   el descuento es **literalmente cero**, y ni θ = 0,01 aceptaría algo.
3. **Cero `price_normal` declarado en 126 productos de 5 ramas distintas**
   (herramientas eléctricas, mantención, amarre, barras de acero, soldadura). La
   tienda no publica un "antes" en ninguna parte.

Es el perfil de una **lista de precios industrial**, no de un retailer que
descuenta. Así que esta ampliación **no promete ofertas**: cambia la pregunta de
*"¿la tienda sirve?"* —que con 20 SKUs de una sola categoría no se podía
contestar— a *"¿alguno de sus 249 SKUs se mueve en 30 días?"*.

**Mi recomendación**: aplicarla igual, porque cuesta 44 segundos y es la única
forma de contestar con evidencia; y si el **2026-01-07** sigue dando 0, ahí sí
apagarla con `python -m scripts.aceptacion_tienda --store kupfer`. La decisión es
del dueño.

## 7 bis. Re-verificado el 2026-12-17, y el veredicto se refuerza

Nueve días después, sin tocar nada:

```
kupfer: 1 llave, 25 listings, publish_enabled = TRUE
candidatos: 1.884 (eran 1.524)   max(discount_real) = 0.0000   ← sin cambio
```

**360 candidatos nuevos y el máximo sigue siendo exactamente cero.** La hipótesis
de que la tienda no mueve precios no se debilitó con más datos: se reforzó.

⚠️ **Y la migración cambió de número: era la 81, ahora es la 87.** Entre el 9 y
el 10-dic otro agente escribió las migraciones 81 a 86 y **las seis ya están
aplicadas** (84 aplicadas en total al 17-dic, la última `86_tier_self_serve`).
El barrido del 8-dic era correcto ese día; lo que evitó el `checksum_mismatch`
no fue el barrido sino **no haber aplicado**. Para el próximo: el número libre
se vence en horas, y una migración escrita y no aplicada hay que re-barrerla
antes de aplicarla, no solo antes de escribirla.

Un efecto lateral del renumerado que sí importa: `ferre-herramientas` ya no
tiene `min_history_days = 10` sino **20**, porque la migración 81 —la del otro
agente— revirtió la concesión al abrir el canal. Las 229 series nuevas de kupfer
arrancan su reloj contra ese piso.

## 8. Lo que NO hice

- **No apliqué la migración (hoy la 87)** ni reinicié nada. Probada sobre una base
  descartable propia (`ofertas_mig81`, secuencia completa 01→81 más dos
  reejecuciones): 23 llaves, todas en `ferre-herramientas`, ninguna contiene a
  otra, `publish_enabled` sigue en TRUE.
- **No toqué `stores`**: mismo `store_id`, las 25 series se conservan.
- **No abrí categoría nueva** ni toqué `telegram_topics`.
- **No toqué el adaptador**: la ampliación es filas, no código. Igual verifiqué
  que `resolve_adapter` lo resuelve, con caso de control.
