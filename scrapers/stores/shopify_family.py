"""Familia Shopify: tiendas que exponen `/products.json`.

Cualquier tienda Shopify publica su catálogo en JSON sin token:

    GET {base}/collections/{handle}/products.json?limit=250&page=N

No es una API privada adivinada: es el endpoint público que Shopify sirve por
defecto en todos sus storefronts. El `store_key` es el **handle de la colección**
(`herramientas-electricas`), el mismo que aparece en la URL de la tienda.

Lo que esta familia trae y ninguna otra del sistema tenía: **`variants[].available`
es stock real**. Paris y Falabella asumen `in_stock=True` a ciegas, así que la
guarda de stock del detector no las protege; acá sí. En la primera muestra de
Ferretería Prat, 113 de 250 variantes de `herramientas-electricas` estaban
agotadas — o sea que el 45% de ese catálogo no debería producir una oferta.

Lo que NO trae: **`products.json` no expone `barcode`** (verificado contra Prat,
Doite y Lippi: 0 de 9.773 variantes). La identidad de producto sale solo de
`vendor`, así que estas tiendas aportan señal de precio pero casi nada de
comparación cross-store. Por la regla de identidad del sistema (GTIN →
marca+modelo → nada), eso es aceptable: degrada el copy, nunca la señal.

UNA FILA POR VARIANTE O UNA POR PRODUCTO: ES POR TIENDA
-------------------------------------------------------

Qué es una variante depende del rubro, y de eso depende cuántos listings genera
la tienda:

- En **ferretería** (Prat) la variante es un SKU distinto de verdad —otro
  tamaño de broca, otro litraje— con su propio precio y su propio stock. Ahí
  corresponde **una fila por variante**.
- En **vestuario** (Lippi) la variante es el **talle**. Medido el 2026-11-04
  sobre 1.830 productos de 5 colecciones: **5,34 variantes por producto**, y de
  los 1.713 productos con más de una variante **solo 11 (0,6%)** tienen precios
  distintos entre ellas. Emitir por variante crearía ~5,3 series **idénticas**
  por producto y haría pesar al mismo producto cinco veces en cualquier agregado.

Por eso la granularidad es un atributo de la tienda (`emitir_por_producto`) y no
una decisión de la familia. Es la misma pregunta que `vtex_family` ya resolvió
—ahí los `items` son los talles y se emite uno por producto— y la regla de qué
variante representa al producto se porta de ahí: **la disponible más barata**
(ver `_elegir_variante`).

⚠️ **El default es `False`, y tiene que seguir siéndolo.** Cambiar la
granularidad de una tienda ya conectada le cambia el `store_sku` a todos sus
listings, o sea reinicia su reloj de `MIN_DAYS` y tira su histórico de precios.
Prat está en producción: el flag se prende en tiendas nuevas, nunca se le cambia
a una que ya tiene serie.
"""
from __future__ import annotations

import json
import logging
from collections.abc import AsyncIterator, Sequence
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from catalog.normalize import clean_text, normalize_brand
from scrapers.base import (
    MAX_PLAUSIBLE_CLP,
    CategoryRef,
    RawProduct,
    es_repdigit_centinela,
)
from scrapers.http import BROWSER_USER_AGENT, HttpClient

logger = logging.getLogger(__name__)

#: Tope que Shopify acepta en `limit`. Pedir más devuelve 250 igual.
PAGE_SIZE = 250


class NotAListingPage(RuntimeError):
    """La colección no devolvió productos en la página 1.

    Shopify responde **HTTP 200 con `{"products": []}` tanto para un handle
    inexistente como para una página pasada del final** (verificado en vivo:
    `/collections/no-existe-xyz/products.json` → 200 `{"products":[]}`). Los dos
    casos son indistinguibles por el payload, así que los distingue el número de
    página, igual que en Falabella y Easy:

    - **página 1 vacía** → el `store_key` está mal escrito. Error de
      configuración: tiene que ser ruidoso.
    - **página > 1 vacía** → fin normal del catálogo.
    """


def parse_price(raw: Any) -> Decimal | None:
    """Precio de Shopify a CLP entero, rechazando los que traen decimales.

    Shopify serializa el precio como **string en la unidad mayor de la moneda de
    la tienda**: en CLP (cero decimales) es `"181990"`, pero una tienda en USD
    sirve `"189.90"`. `catalog.normalize.parse_clp` borra todo lo que no sea
    dígito, así que un `"1819.90"` se convertiría en 181.990 en silencio — un
    error de 100× que nadie notaría hasta ver una oferta imposible.

    Como esta familia está pensada para crecer a varias tiendas, la guarda no
    asume que todas estén en CLP: cualquier precio con separador decimal se
    descarta y se logea en vez de adivinar la escala.
    """
    if raw is None:
        return None
    text = str(raw).strip()
    if not text:
        return None
    if "." in text or "," in text:
        logger.warning("shopify_precio_con_decimales valor=%r", text[:32])
        return None
    if not text.isdigit():
        return None
    price = Decimal(text)
    return price if price > 0 else None


def _image(product: dict[str, Any], variant: dict[str, Any]) -> str | None:
    featured = (variant.get("featured_image") or {}).get("src")
    if featured:
        return featured
    for image in product.get("images") or []:
        src = (image or {}).get("src")
        if src:
            return src
    return None


def _elegir_variante(variants: Sequence[dict[str, Any]]) -> dict[str, Any] | None:
    """Qué variante representa al producto, con `emitir_por_producto`.

    Gana la **disponible más barata**, y si ninguna está disponible, la más
    barata. Es la regla de `vtex_family._elegir_item` y el motivo es el mismo:
    el detector rechaza por stock, así que tomar el precio de un talle agotado
    publicaría un precio que nadie puede pagar.

    Devuelve `None` si ninguna variante tiene un precio usable — un producto sin
    precio no es una observación, es un hueco en la serie.
    """
    con_precio = [(v, parse_price(v.get("price"))) for v in variants if isinstance(v, dict)]
    con_precio = [(v, p) for v, p in con_precio if p is not None and v.get("id") is not None]
    if not con_precio:
        return None
    disponibles = [(v, p) for v, p in con_precio if v.get("available")]
    pool = disponibles or con_precio
    return min(pool, key=lambda par: par[1])[0]


def parse_listing(
    payload: dict[str, Any],
    *,
    store_slug: str,
    base_url: str,
    category: CategoryRef,
    scraped_at: datetime,
    non_brand_vendors: frozenset[str] = frozenset(),
    emitir_por_producto: bool = False,
) -> list[RawProduct]:
    """Convierte una página de `/products.json` en productos.

    Por defecto emite **una fila por variante**: en ferretería cada variante
    tiene su propio precio y su propio stock, y son las que la tienda vende.

    Con `emitir_por_producto=True` emite **una fila por producto**, con la
    variante que elige `_elegir_variante`. Es lo que corresponde cuando la
    variante es el talle. Ver el docstring del módulo: la decisión es por tienda
    y no se le cambia a una tienda ya conectada.
    """
    products_raw = payload.get("products")
    if not isinstance(products_raw, list):
        raise NotAListingPage(
            f"{store_slug}/{category.slug}: la respuesta no trae la lista `products`"
        )

    products: list[RawProduct] = []
    for entry in products_raw:
        if not isinstance(entry, dict):
            continue
        handle = entry.get("handle")
        title = clean_text(entry.get("title"))
        entry_id = entry.get("id")
        if not (handle and title):
            continue
        if emitir_por_producto and entry_id is None:
            logger.debug("producto_sin_id store=%s handle=%s", store_slug, handle)
            continue

        vendor = clean_text(entry.get("vendor")) or ""
        brand = (
            None
            if vendor.casefold() in non_brand_vendors
            else normalize_brand(vendor)
        )

        todas = [v for v in (entry.get("variants") or []) if isinstance(v, dict)]
        if emitir_por_producto:
            elegida = _elegir_variante(todas)
            if elegida is None:
                logger.debug(
                    "sin_variante_con_precio store=%s handle=%s", store_slug, handle
                )
                continue
            variantes = [elegida]
            # El producto es comprable si **alguna** talla lo está, aunque la que
            # da el precio no sea esa: `_elegir_variante` cae a la más barata
            # cuando ninguna está disponible, y en ese caso esto es False.
            producto_en_stock = any(v.get("available") for v in todas)
        else:
            variantes = todas
            producto_en_stock = None

        for variant in variantes:
            variant_id = variant.get("id")
            if variant_id is None:
                continue

            price = parse_price(variant.get("price"))
            if price is None:
                logger.debug(
                    "sin_precio store=%s handle=%s variante=%s",
                    store_slug,
                    handle,
                    variant_id,
                )
                continue
            if price > MAX_PLAUSIBLE_CLP:
                logger.debug(
                    "precio_centinela store=%s variante=%s valor=%s",
                    store_slug,
                    variant_id,
                    price,
                )
                continue
            if es_repdigit_centinela(price):
                # El centinela que vive DEBAJO del techo, y acá no es hipotético:
                # es el motivo por el que existe la guarda. Medido el 2026-11-19,
                # `vetera.cl` publica 2 productos en $9.999.999 y `bpets.cl` 12 en
                # $1.111.111 — las dos son Shopify y las dos siguen sin conectar.
                #
                # `RawProduct` ya lo rechaza, pero lanzando: esta función arma la
                # página COMPLETA (hasta 250 productos) antes de devolverla y
                # `discover()` es un generador asíncrono, así que un centinela se
                # llevaba la página entera y el resto de la colección. Es lo que
                # le costó ~221 observaciones a `falabella/cat720161/Smartphones`
                # el 24-nov, y con `bpets` serían 12 por pasada.
                #
                # Se logea el id que HABRÍA sido el `store_sku` —el del producto
                # con `emitir_por_producto`, el de la variante sin él— para que el
                # log se pueda cruzar con `listings`.
                logger.warning(
                    "precio_centinela_repdigit store=%s categoria=%s sku=%s valor=%s",
                    store_slug,
                    category.slug,
                    str(entry_id) if emitir_por_producto else str(variant_id),
                    price,
                )
                continue

            # El "antes" tachado. Se guarda como evidencia y NUNCA se usa para
            # calcular el descuento — en Prat vale exactamente price/0.9 en 249
            # de 250 productos (ver la nota de la clase PratAdapter).
            claimed_normal = parse_price(variant.get("compare_at_price"))
            if claimed_normal is not None and claimed_normal <= price:
                claimed_normal = None

            # El nombre de la variante se agrega solo cuando distingue algo: la
            # variante única de un producto simple se llama "Default Title". Con
            # `emitir_por_producto` no se agrega nunca: la fila representa al
            # producto entero, así que colgarle el talle de la variante que dio el
            # precio ("Polera Ulmo M") nombraría mal lo que se publica.
            variant_title = clean_text(variant.get("title"))
            name = (
                title
                if emitir_por_producto
                else (
                    f"{title} {variant_title}"
                    if variant_title and variant_title.casefold() != "default title"
                    else title
                )
            )

            products.append(
                RawProduct(
                    store_slug=store_slug,
                    # El id, no el `sku`: el id es el identificador que Shopify
                    # garantiza único y estable, mientras que el `sku` es texto
                    # libre del comerciante. Dos variantes con el mismo sku
                    # fundirían dos productos distintos en una sola serie de
                    # precios, que es el peor error posible acá; un id que cambia
                    # solo cuesta volver a esperar los 30 días de baseline.
                    #
                    # Con `emitir_por_producto` la llave es el id del PRODUCTO.
                    # No hay riesgo de colisión con ids de variante porque el
                    # flag es por tienda: dentro de una tienda todos los
                    # `store_sku` salen del mismo espacio de ids.
                    store_sku=str(entry_id) if emitir_por_producto else str(variant_id),
                    url=(
                        f"{base_url}/products/{handle}"
                        if emitir_por_producto
                        else f"{base_url}/products/{handle}?variant={variant_id}"
                    ),
                    name=name,
                    price_effective=price,
                    price_normal=claimed_normal,
                    # Shopify no tiene concepto de tarjeta de la casa.
                    price_card=None,
                    brand=brand,
                    # `products.json` no expone `barcode` ni un modelo limpio.
                    model=None,
                    gtin=None,
                    category_path=category.slug,
                    image_url=_image(entry, variant),
                    # La tienda no declara un porcentaje; el "antes" queda en
                    # `price_normal`, que es donde se puede auditar.
                    claimed_discount=None,
                    in_stock=(
                        bool(producto_en_stock)
                        if producto_en_stock is not None
                        else bool(variant.get("available"))
                    ),
                    scraped_at=scraped_at,
                    raw_payload=variant,
                )
            )

    return products


class _ShopifyFamilyAdapter:
    """Base compartida. Las subclases solo fijan slug, host y vendors basura."""

    slug: str = ""
    rate_limit_rps: float = 0.5
    base_url: str = ""
    #: Con 250 por página, 20 páginas son 5.000 productos por colección: más de
    #: lo que cualquier colección conectada tiene, y un techo si la tienda
    #: empieza a ignorar `page` y nos sirve la primera para siempre.
    max_pages: int = 20
    #: Valores de `vendor` que NO son una marca. Shopify obliga a llenar el campo
    #: y los comerciantes ponen su propio nombre o un placeholder. Se comparan en
    #: casefold. Ante la duda se descarta: una marca equivocada degrada el copy.
    non_brand_vendors: frozenset[str] = frozenset()
    #: Headers por request. `None` = los del `HttpClient`, que incluyen el token
    #: `(+ofertascl-bot)` en el User-Agent. Una tienda que bloquea por ese token
    #: lo sobreescribe con `BROWSER_USER_AGENT` (ver `PratAdapter`).
    _headers: dict[str, str] | None = None
    #: ¿Una fila por producto en vez de una por variante? Se prende cuando la
    #: variante de esta tienda es el **talle** (ver el docstring del módulo).
    #: ⚠️ No se le cambia a una tienda ya conectada: le cambia el `store_sku` a
    #: todos sus listings y reinicia su reloj de `MIN_DAYS`.
    emitir_por_producto: bool = False
    #: ¿La tienda cross-lista el mismo producto en varias colecciones? Con esto
    #: en `True` el `seen` vive en la **pasada** y no en la colección: el producto
    #: se emite una vez y gana la primera llave del orden de
    #: `db.load_store_targets`. Es la misma mecánica que
    #: `magento_html.dedupe_across_categories`, con la misma letra chica: es
    #: inocuo **solo mientras los solapamientos caigan dentro de la misma
    #: categoría interna**, porque cuál llave gana decide contra qué θ se mide el
    #: producto. Ver `LippiAdapter`.
    dedupe_across_categories: bool = False
    #: Algunas tiendas Shopify confirman fin de catálogo con una página corta.
    #: Se habilita por tienda tras medir que su API respeta `limit=250`; así se
    #: evita pedir una página vacía por cada colección pequeña.
    stop_on_short_page: bool = False
    #: ¿El 429 de esta tienda deja de ser reintentable? **Default apagado: las 53
    #: tiendas siguen reintentando como hasta hoy.** Es opt-in por tienda porque
    #: el cliente HTTP es uno solo para toda la pasada (`runner` abre un
    #: `HttpClient()` y lo comparte), así que la política viaja por request.
    #:
    #: Para qué existe, medido el 2026-11-17 sobre 12 pasadas de Lippi: con
    #: `max_retries = 3` cada llave que falla cuesta **4 requests**, y con ~70
    #: llaves fallando la pasada le manda **~305 requests** contra los ~180 de
    #: una pasada sana. **El 69% de esos requests son reintentos**, y si el
    #: rechazo es un throttle, los reintentos lo sostienen. Apagarlos deja la
    #: pasada en **~95 requests**.
    #: ⚠️ No lo prende ninguna tienda todavía: es decisión del dueño. Ver
    #: `research/2026-11-17/LIPPI_presupuesto.md`.
    skip_retry_on_429: bool = False

    def __init__(self, http: HttpClient, categories: Sequence[CategoryRef]) -> None:
        self._http = http
        self._categories = tuple(categories)
        #: Solo se usa con `dedupe_across_categories`. La instancia vive una
        #: pasada, así que el conjunto se vacía solo entre pasadas.
        self._visto_en_la_pasada: set[str] = set()

    def categories(self) -> Sequence[CategoryRef]:
        return self._categories

    def _page_url(self, category: CategoryRef, page: int) -> str:
        return (
            f"{self.base_url}/collections/{category.store_key}"
            f"/products.json?limit={PAGE_SIZE}&page={page}"
        )

    async def discover(self, category: CategoryRef) -> AsyncIterator[RawProduct]:
        seen = (
            self._visto_en_la_pasada if self.dedupe_across_categories else set()
        )
        #: Distinto de `seen`: detecta que la tienda sirvió otra vez la misma
        #: página. Confundirlos cortaría la paginación en la primera página cuyos
        #: productos ya hubieran entrado por OTRA colección — el bug que
        #: `magento_html` documenta y que en Andesgear dejó tres categorías a
        #: medias.
        locales: set[str] = set()
        page = 1

        while page <= self.max_pages:
            # El kwarg se manda **solo cuando el flag está prendido**, y no es
            # cosmética: `get_text` tiene una firma implícita que imita cada
            # stub de los tests de las 53 tiendas, así que mandarlo siempre
            # rompe a todos los que no lo conocen —pasó, y el test de página
            # corta de Lippi lo atajó—. Con el flag apagado la llamada es
            # idéntica a la de siempre, que es lo que hace que esto no pueda
            # tocar a las otras 52.
            extra = {"skip_retry_on_429": True} if self.skip_retry_on_429 else {}
            raw = await self._http.get_text(
                self._page_url(category, page),
                rps=self.rate_limit_rps,
                headers=self._headers,
                **extra,
            )
            scraped_at = datetime.now(timezone.utc)
            payload = json.loads(raw)
            products = parse_listing(
                payload,
                store_slug=self.slug,
                base_url=self.base_url,
                category=category,
                scraped_at=scraped_at,
                non_brand_vendors=self.non_brand_vendors,
                emitir_por_producto=self.emitir_por_producto,
            )

            if not payload.get("products"):
                if page == 1:
                    raise NotAListingPage(
                        f"{self.slug}/{category.slug}: store_key="
                        f"{category.store_key!r} no devolvió productos"
                    )
                logger.debug(
                    "fin_de_catalogo store=%s categoria=%s pagina=%d",
                    self.slug,
                    category.slug,
                    page,
                )
                break

            fresh = 0
            for product in products:
                if product.store_sku in locales:
                    continue
                locales.add(product.store_sku)
                fresh += 1
                if product.store_sku in seen:
                    continue
                seen.add(product.store_sku)
                yield product

            if self.stop_on_short_page and len(payload["products"]) < PAGE_SIZE:
                break

            # Sin filas nuevas no hay nada que ganar en la página siguiente: o
            # la tienda dejó de respetar `page`, o el resto son duplicados.
            if fresh == 0:
                break
            page += 1


class PratAdapter(_ShopifyFamilyAdapter):
    """Ferretería Prat. `store_key` = handle de colección, p. ej. `jardin`.

    **El `compare_at_price` de esta tienda no es un precio anterior**: en la
    muestra del 2026-09-23, 249 de los 250 productos de `herramientas-electricas`
    declaraban exactamente 10,0% de descuento —rango 10,0%..10,0%, sin una sola
    excepción— y la colección `jardin` repite el patrón. Es un margen fijo que la
    tienda aplica a todo el catálogo, no una oferta.

    Es el ejemplo más limpio de por qué el descuento se mide contra la baseline
    propia: quien confíe en el `price_normal` de Prat publica el catálogo entero
    como oferta permanente del 10%.

    `robots.txt` no declara `Crawl-delay` y permite el catálogo público, así que
    se usa el default conservador de la familia.

    **Bloquea por User-Agent, y lo hace con 429 en vez de 403.** Verificado el
    2026-10-01 aislando la variable, 4 intentos de cada uno contra la misma URL:
    con `DEFAULT_USER_AGENT` responde **HTTP 429 las 4 veces**, con
    `BROWSER_USER_AGENT` **HTTP 200 las 4 veces**. Los dos UA son idénticos salvo
    el sufijo `(+ofertascl-bot)`, así que lo que bloquea es ese token, no la tasa.

    El 429 es lo que hace esto peligroso: **parece un límite de tasa legítimo**, y
    la reacción natural —bajar `rate_limit_rps`— no lo arregla nunca. Costó tres
    pasadas completas (30-sep 15:36 → 1-oct 15:37, 6 corridas, las dos categorías,
    `FetchError: agotados 3 reintentos`) en las que la tienda quedó sin una sola
    observación. Es el mismo caso que el Varnish de Ferretek y el UA-sniffing de
    Easy, con otro código de estado.

    **No todas sus colecciones sirven como `store_key`.** Las que están filtradas
    por disponibilidad (`jardin`, `herramientas-y-maquinarias`: 100% con stock)
    son catálogo; las vitrinas curadas a mano no. `herramientas-electricas` era
    una de esas y el 2026-09-25 la tienda la reeditó: de 345 items bajó a 131, y
    240 de los 246 listings que dejó de mostrar **seguían a la venta**. Es una
    decisión editorial del comerciante que mata series sin avisar, y el canario
    solo se queja ~4 corridas —después la mediana alcanza el nivel nuevo—. Ver la
    migración 22. Ojo también con que sus colecciones **no son jerárquicas**:
    `herramientas-electricas` tenía solo 71 de sus 131 SKUs dentro del paraguas.
    """

    #: Sin esto, HTTP 429 en todas las páginas. Ver el docstring.
    _headers = {"User-Agent": BROWSER_USER_AGENT}

    slug = "prat"
    base_url = "https://ferreteriaprat.cl"
    #: `pratcl` es la propia tienda y `NO DEFINIDO` su placeholder.
    non_brand_vendors = frozenset({"pratcl", "prat", "no definido"})


class LippiAdapter(_ShopifyFamilyAdapter):
    """Lippi Outdoor. `store_key` = handle de colección, p. ej. `poleras-hombre`.

    **Es la primera tienda de la familia que emite una fila por producto**, y la
    razón está medida (2026-11-04, 1.830 productos de 5 colecciones, 9 páginas):
    **5,34 variantes por producto**, y de los 1.713 productos con más de una
    variante **solo 11 (0,6%)** tienen precios distintos entre ellas. Las
    variantes acá son talles. Ver el docstring del módulo.

    `robots.txt` es permisivo —`Allow: /` y 41 `Disallow`, todos de carrito,
    checkout, cuenta y filtros `sort_by`; nada que toque
    `/collections/*/products.json`— y **no declara `Crawl-delay`**, así que rige
    el default conservador de la familia.

    **El 429 medido el 5-nov era por HEADERS, no por tasa — el INVERSO de
    Prat.** Se aisló la variable con 4 intentos de cada juego contra la misma
    URL:

        DEFAULT_USER_AGENT      200, 200, 200, 200
        BROWSER_USER_AGENT      200, 200, 429, 200
        BROWSER_HEADERS         403, 403, 403, 403
        BROWSER_HEADERS_JSON    429, 429, 429, 429
        sin User-Agent          200, 200, 200, 200

    O sea **el UA identificable con el sufijo `(+ofertascl-bot)` es el que pasa**,
    y lo que bloquea es parecerse a un navegador. Por eso esta clase **no define
    `_headers`**: hereda el `None` de la familia, que usa el `DEFAULT_USER_AGENT`
    del `HttpClient`. No copiar el `_headers` de `PratAdapter` acá — en Prat es
    justo al revés y copiarlo trae el 429 de vuelta.

    ⚠️ **Cómo me costó esto, para que no se repita**: persiguiendo el 429 bajé el
    rps de 0,5 a 0,33 y después a 0,08 y el 429 siguió apareciendo (44 veces en
    una corrida), porque mis barridos mandaban `BROWSER_USER_AGENT`. La regla que
    `CLAUDE.md` ya tiene escrita —**ante un 429 persistente probar el UA ANTES de
    tocar el rps**— aplica en las dos direcciones, y yo la apliqué en ninguna.
    Con el UA correcto el `rate_limit_rps = 0.5` alcanzó en esa medición.

    ⚠️ **El origen cambió el 13-nov**: entre el 13 y el 17-nov hubo 597
    `failed` de 684 corridas, y una sonda el 17-nov dio HTTP 429 después de
    tres listados incluso a 0,1 rps con el mismo UA identificable. Esa prueba
    no permite atribuir la nueva regresión a headers ni a tasa; la evidencia
    está en `research/2026-11-11/LIPPI_llaves_cero.md`. El flag de página corta
    de abajo elimina peticiones vacías, pero por sí solo no resuelve el 429.

    **`compare_at_price` no es el margen fijo de Prat.** 9.745 de 9.773 variantes
    traen el campo, pero solo **1.136 (11,6%)** tienen `compare_at > price`, y su
    distribución es un abanico de tramos redondos —0,6 (32%), 0,7 (16%), 0,8
    (11%), 0,9 (9%)—, o sea 40/30/20/10% off. Son promociones reales, no un 10%
    aplicado al catálogo entero. Igual **no se usa para el descuento**: queda en
    `price_normal` como evidencia, como en toda la familia.

    **`barcode` vacío en las 9.773 variantes medidas**, consistente con Prat y
    Doite: no aporta identidad cross-store.

    **Stock real**: 7.306 de 9.773 variantes disponibles (74,8%), o sea ~25% del
    catálogo agotado. Con `emitir_por_producto`, `in_stock` del producto es
    "alguna talla disponible" y el precio sale de la **talla disponible más
    barata**.

    `non_brand_vendors` queda **vacío a propósito**: los `vendor` de esta tienda
    son marcas de verdad —`Lippi` (la propia, que también es marca), `Haka Honu`,
    `Vulcano`, `Geography`— y no placeholders como el `pratcl` / `NO DEFINIDO` de
    Prat. Descartarlos perdería identidad sin ganar nada.

    **Cross-lista fuerte, y por eso deduplica por pasada.** Medido sobre sus 76
    hojas de tipo de producto: 4.481 filas → **3.418 productos únicos (1,311×)**.
    Lo que hace seguro el dedupe acá es dónde cae ese solapamiento: de las 1.191
    coincidencias, **las 1.191 caen dentro de la misma categoría interna y CERO
    cruzan categorías**. O sea cuál llave gana no cambia el θ contra el que se
    mide el producto — la condición exacta que el precedente de Andesgear exige.
    Si alguna vez se conecta una llave que cruce dos categorías internas, esto
    deja de ser inocuo.

    **Los ejes que NO entran**: el de actividad (`trekking-hiking-*`, `nieve-*`,
    `trail-running-*`, `escalada-y-montana-*`, `lifestyle-*`) está **97,1%
    contenido** en las hojas de tipo —aporta 82 productos exclusivos y duplicaría
    2.725 series— y los paraguas (`hombre`, `top-*`, `calzado-*`) **95,4%**.
    """

    slug = "lippi"
    base_url = "https://www.lippioutdoor.com"
    emitir_por_producto = True
    dedupe_across_categories = True
    stop_on_short_page = True
    #: Prendido el 18-nov: 121 de 121 corridas falladas de Lippi en las pasadas
    #: nuevas son HTTP 429 (no timeout, no 503, no transporte). Decisión del
    #: dueño — paso 2 de `research/2026-11-17/LIPPI_presupuesto.md`. Baja la
    #: huella 3,2× (~95 requests contra ~305 con la pasada rota); si recupera
    #: alguna llave se mide sobre la serie, no sobre una pasada.
    skip_retry_on_429 = True


class VeteraAdapter(_ShopifyFamilyAdapter):
    """Vetera. `store_key` = colección **`all`**, que es su catálogo entero.

    Tercera tienda Shopify de la vertical `mascotas`, investigada el 2026-11-09
    (`INVESTIGACION_mascotas.md`) y **re-medida el 2026-11-25** antes de
    conectarla. Es una farmacia veterinaria de marca propia: 471 de los 500
    productos medidos traen `vendor` "Vetera" y el resto son laboratorios
    (Elanco, MSD, Zoetis, Boehringer). El 67% de su catálogo son fármacos, y eso
    **no** la excluye: la decisión del dueño del 2026-11-10 es que los
    medicamentos veterinarios entran al canal.

    🔴 **El throttle es el dato que decide cómo se la conecta, y es nuevo.** La
    investigación del 9-nov recorrió 539/539 dos veces sin un error. El 25-nov
    eso **no se reproduce**: ver `research/2026-11-25/VETERA_BPETS_throttle.md`.
    Con el `rate_limit_rps = 0.5` de la familia, la página 2 contesta **HTTP 429
    con `Retry-After: 60`** y el backoff de `HttpClient` (1+2+4 s) no alcanza, así
    que la llave muere con `agotados 3 reintentos`. Por eso esta tienda va a
    **una página por minuto**, que es exactamente lo que la tienda pide.

    ⚠️ **`skip_retry_on_429` queda APAGADO, y es a propósito.** La medición lo
    pide —contra un `Retry-After: 60`, tres reintentos en 7 s solo gastan
    requests dentro de la ventana que la tienda pidió esperar— pero prenderlo
    **es decisión del dueño**: cambia cuántos requests recibe una tienda y hay un
    test que lo fija (`test_solo_lippi_lo_tiene_prendido`). El costo de dejarlo
    apagado está acotado: 3 requests extra por llave y por pasada, una sola vez,
    porque el primer 429 ya corta la llave. Si se decide prenderlo es una línea
    por clase. Ver `research/2026-11-25/VETERA_BPETS_throttle.md` §3.

    ⚠️ Y eso **no garantiza el catálogo completo**: el 25-nov, incluso con 60 s
    entre páginas, la tercera dio 429 en tres intentos separados por 120 s. La decisión explícita
    es conectarla igual, porque lo que se pierde es la cola del catálogo y no la
    serie: las dos primeras páginas son las mismas 500 fichas en cada pasada —el
    orden es estable, cobertura 1,000 en dos recorridos— así que esas 500 sí
    acumulan baseline. La cola entra cuando entre.

    Medido el 2026-11-25 sobre las 500 fichas que sí se obtuvieron (de 539):

    - **1,00 variantes por producto**, las 500. `emitir_por_producto` queda en el
      default `False`: con una variante por ficha los dos modos emiten lo mismo y
      el default mantiene el `store_sku` en el id de variante, como el resto de
      la familia.
    - **Stock real**: 11 de 500 agotadas (2,2%), el mínimo de la vertical.
    - **Sin `compare_at_price` útil**: 0 de 500 variantes con `compare_at >
      price`. O sea esta tienda **no declara descuentos**, lo que la hace la más
      limpia de la vertical para el detector y a la vez inútil para fijar θ
      midiendo el "antes" declarado.
    - **Sin barcode**: 0 de 500, como toda la familia.
    - Precios entre $1.790 y $109.990 en lo medido. Los centinelas están en la
      cola que el throttle no dejó leer hoy, y hoy son **tres y no dos**:
      $9.999.999 en VETPLUS SAMYLIN **MEDIUM, SMALL y LARGE** BREED TABS, los
      tres confirmados el 25-nov por el buscador de la propia tienda (el informe
      del 19-nov contaba dos). Los filtra `parse_listing` desde `266a060`.

    **`BROWSER_HEADERS` da 403**, igual que PetVet y Lippi: esta clase no define
    `_headers` a propósito. Medido el 2026-11-25, el UA identificable
    `(+ofertascl-bot)` pasa y el juego completo de headers de navegador no.

    Su `robots.txt` no declara `Crawl-delay` para `*` y solo prohíbe variantes de
    `sort_by`, `filter` y `preview_theme_id`: nada que toque
    `/collections/all/products.json?limit=250&page=N`.
    """

    slug = "vetera"
    base_url = "https://vetera.cl"
    #: Una página por minuto, que es **exactamente lo que la tienda pide**: su 429
    #: viene con `Retry-After: 60`. A 0.5 (el default de la familia) la página 2
    #: es 429 sin excepción. Con 3 páginas, la llave cuesta ~3 min de pasada.
    rate_limit_rps = 1 / 60


class BpetsAdapter(_ShopifyFamilyAdapter):
    """B Pets. `store_key` = colección **`all`**.

    Cuarta Shopify de `mascotas` y la que trae el caso real de centinela que
    motivó la guarda de `es_repdigit_centinela`. **No confundirla con
    `biopetshop`** (Bio Pet Shop, `biopetshop.cl`, Jumpseller, migración 62):
    son dos tiendas distintas y las dos están en `mascotas`.

    🔴 **Mismo throttle que `vetera`** —429 con `Retry-After: 60` en la segunda
    página consecutiva a 0.5 rps— y por el mismo motivo el mismo rps, con
    `skip_retry_on_429` igualmente apagado esperando al dueño.
    Acá cuesta más, porque su catálogo son **6 páginas** y no 3: el 25-nov se
    leyeron **750 de 1.328** (3 páginas) y la cuarta quedó en 429 tres veces
    seguidas, así que lo que entra por pasada es la primera tajada del orden. Ver
    `research/2026-11-25/VETERA_BPETS_throttle.md`.

    Medido el 2026-11-25 sobre las 750 fichas obtenidas (de 1.328):

    - 🔴 **Los centinelas son reales y hoy siguen ahí**: `Coatex 60 Cápsulas` y
      `Cystaid 30 Cápsulas`, los dos `vendor` VetPlus, los dos en **$1.111.111**
      y los dos `available: true`. Son 2 de los 12 que el informe del 19-nov
      contó; los otros 10 (Synoquin ×4, Samylin ×3, PROMAX ×3) están en las 578
      fichas que el throttle no dejó leer. Los dos traen `compare_at_price` con
      el precio de verdad ($24.750 y $19.990): el centinela no es un producto
      caro, es "consultá precio" escrito en el campo del precio. Sin el filtro de
      `266a060`, cada uno se llevaba su página entera.
    - **1,51 variantes por producto**, y la variante es un formato real: de los
      74 productos multi-variante, **44 (59%) tienen precios distintos entre sus
      variantes**. Es el criterio que la familia usa para decidir granularidad
      (Lippi: 0,6% → por producto; acá y en Prat: por variante), así que
      `emitir_por_producto` queda en `False`.
    - **Stock real**: 488 de 1.129 variantes agotadas (43,2%).
    - `compare_at > price` en 560 de 1.129 variantes (50%). No se usa para el
      descuento (regla 1); queda en `price_normal` como evidencia.
    - **Sin barcode**: 0 de 1.129.
    - ⚠️ **Vende servicios veterinarios, no solo productos**: 21 de las 750
      fichas son consultas, exámenes y ecografías con precio real, entre $20.000
      y $79.990 (`Ecografía Abdominal para Mascotas` $55.000, `Consulta
      Veterinaria Presencial para Perros` $20.000). Entran como listings
      cualquiera y **el canal las podría publicar**. Es una decisión de producto
      abierta, distinta de la de los fármacos; queda anotada en la migración
      80 §5.
      Las que NO entran son las 9 fichas "Auxilia" de precio **$0** —entre ellas
      dos de 86 variantes cada una— porque `parse_price` descarta el cero: sin
      eso serían **227 series idénticas** de un servicio sin precio publicado.
    """

    slug = "bpets"
    base_url = "https://bpets.cl"
    #: Lo mismo que `vetera`, y acá son **6 páginas**: ~6 min de pasada para esta
    #: llave. Contra los 99-168 min que ya dura, entra; pero es el costo más alto
    #: que paga una sola llave del sistema y hay que saberlo.
    rate_limit_rps = 1 / 60


class PardoRepuestoAdapter(_ShopifyFamilyAdapter):
    """Pardo Repuesto: una llave `all` para evitar cruces por vehículo.

    Las 1.222 fichas del sitemap están en `all`; las colecciones por pieza
    cubren solo 56,4% y se solapan con las de vehículo. Cada producto tiene
    una variante. Ver `INVESTIGACION_AUTO_REPUESTOS.md`.
    """

    slug = "pardorepuesto"
    base_url = "https://pardorepuesto.cl"
    non_brand_vendors = frozenset({"generico", "pardo repuesto ltda"})


class PetvetAdapter(_ShopifyFamilyAdapter):
    """PetVet. `store_key` = handle de colección; la única es **all**.

    Segunda tienda de la vertical `mascotas`, investigada el 2026-11-09
    (`INVESTIGACION_mascotas.md`). `robots.txt` solo prohíbe `sort_by` y no
    declara `Crawl-delay`, así que rige el default de la familia.

    🔴 **BROWSER_HEADERS da 403 — es el patrón de Lippi, no el de Prat.**
    Verificado el 2026-11-09 aislando la variable, 4 intentos de cada juego
    contra `/collections/all/products.json`:

        DEFAULT_USER_AGENT   200, 200, 200, 200
        BROWSER_USER_AGENT   200, 200, 200, 200
        BROWSER_HEADERS      403, 403, 403, 403

    O sea **el UA identificable con `(+ofertascl-bot)` pasa** y lo que bloquea es
    el juego completo de headers de navegador. Por eso esta clase **no define
    `_headers`**: hereda el `None` de la familia. **No copiar el `_headers` de
    `PratAdapter` acá** — en Prat es al revés y copiarlo trae el 403.

    **Una sola llave `all`, y cubre el catálogo entero**: `/collections/all`
    devuelve los **2.390** productos, los mismos que el recorrido sin colección.
    Sus 250+ colecciones cross-listan masivamente —`alimentos-perros` **declara
    2.615**, más productos que el catálogo completo— así que cualquier conjunto
    de handles sería solapado; `all` es disjunta consigo misma y no pierde nada,
    porque todo va a la categoría interna `mascotas`.

    Medido sobre el catálogo completo:

    - **1,15 variantes por producto**, así que `emitir_por_producto` queda en el
      default `False`: acá la variante es un formato real (el kilaje del saco de
      alimento) con su precio y su stock, como en Prat y no como en Lippi.
    - **Stock real**: 17,6% de variantes agotadas (485 de 2.759).
    - **Orden estable**: dos recorridos de 1.000 productos, cobertura **1,000**.
    - **Sin barcode**: 0 de 2.759 variantes, consistente con el resto de la
      familia (0 de 9.773 en Prat/Doite/Lippi).
    - **Sin centinelas**: máximo $140.680 sobre el catálogo completo. ⚠️ Esto la
      distingue de las otras dos Shopify de la vertical, que **sí** los usan y
      por debajo del techo global: `bpets.cl` marca $1.111.111 y `vetera.cl`
      $9.999.999 — ver `INVESTIGACION_mascotas.md` §3.
    - **Costo**: 10 requests por pasada (`limit=250`).

    ⚠️ **`compare_at_price` es descuento declarado perpetuo**: 2.605 de 2.759
    variantes (**94,4%**) tienen `compare_at > price`. No es el margen fijo de
    10% de Prat ni el abanico de promociones de Lippi: es casi todo el catálogo
    "en oferta" siempre. No cambia nada operativamente —el descuento se mide
    contra la baseline propia, regla 1— pero significa que **el θ no se puede
    fijar midiendo el `price_normal` de esta tienda**.
    """

    slug = "petvet"
    base_url = "https://petvet.cl"
