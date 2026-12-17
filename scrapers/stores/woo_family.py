"""Familia WooCommerce: tiendas con la Store API pública.

WooCommerce expone su catálogo sin token ni clave en la Store API v1, que está
pensada para el front del propio carrito:

    GET {base}/wp-json/wc/store/v1/products?per_page=100&page=N&category={id}

El `store_key` es el **id numérico de la categoría** (no el slug), el mismo que
devuelve `/wp-json/wc/store/v1/products/categories`.

Lo que trae y no todas las familias tienen:

- **`is_in_stock` es stock real**, igual que Shopify.
- **`attributes` puede traer EAN y Marca**, así que estas tiendas sí aportan
  identidad de producto. No siempre: en Urban Comercial, 15 de 100 productos
  traían EAN y 32 de 100 traían Marca.

La trampa de la familia es `currency_minor_unit`: la Store API devuelve el
precio como entero **en la unidad mínima de la moneda**. En CLP (cero decimales)
`"6490"` son $6.490, pero la misma API en una tienda en USD devolvería `"649000"`
para $6.490,00. Ver `parse_price`.
"""
from __future__ import annotations

import html
import json
import logging
from collections.abc import AsyncIterator, Sequence
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Any

from catalog.normalize import clean_text, normalize_brand, normalize_gtin
from scrapers.base import MAX_PLAUSIBLE_CLP, CategoryRef, RawProduct
from scrapers.http import HttpClient

logger = logging.getLogger(__name__)

#: Tope que la Store API acepta en `per_page`.
PAGE_SIZE = 100

#: Nombres de atributo de los que sale la identidad. WooCommerce los deja
#: definir al comerciante, así que son por-tienda en la práctica; estos dos son
#: los que usa Urban Comercial y la convención más común en Woo chileno.
ATTR_BRAND = "marca"
ATTR_GTIN = "ean"


class NotAListingPage(RuntimeError):
    """La categoría no devolvió productos en la página 1.

    La Store API responde **HTTP 200 con `[]` tanto para una categoría
    inexistente como para una página pasada del final** (verificado en vivo:
    `category=99999999` → 200 `[]`). Se distinguen por el número de página, igual
    que en la familia Shopify.
    """


def parse_price(raw: Any, minor_unit: int) -> Decimal | None:
    """Precio de la Store API a CLP entero.

    El valor viene en la **unidad mínima** de la moneda y `currency_minor_unit`
    dice cuántos decimales tiene: con 0 (el caso de CLP) el entero ya es el
    precio; con 2, hay que dividir por 100.

    Un resultado no entero se descarta en vez de redondearse: el sistema guarda
    CLP enteros en todas sus capas, y redondear acá inventaría un precio que la
    tienda no publica.
    """
    if raw is None:
        return None
    text = str(raw).strip()
    if not text:
        return None
    try:
        value = Decimal(text)
    except InvalidOperation:
        return None
    if minor_unit:
        value = value / (Decimal(10) ** minor_unit)
    if value != value.to_integral_value():
        logger.warning(
            "woo_precio_no_entero valor=%r minor_unit=%d", text[:32], minor_unit
        )
        return None
    value = value.to_integral_value()
    return value if value > 0 else None


def _attribute(entry: dict[str, Any], name: str) -> str | None:
    """Primer término de un atributo, buscado sin distinguir mayúsculas."""
    for attribute in entry.get("attributes") or []:
        if not isinstance(attribute, dict):
            continue
        if (attribute.get("name") or "").strip().casefold() != name:
            continue
        for term in attribute.get("terms") or []:
            value = clean_text((term or {}).get("name"))
            if value:
                return value
    return None


def _image(entry: dict[str, Any]) -> str | None:
    for image in entry.get("images") or []:
        src = (image or {}).get("src")
        if src:
            return src
    return None


def parse_listing(
    payload: Any,
    *,
    store_slug: str,
    category: CategoryRef,
    scraped_at: datetime,
) -> list[RawProduct]:
    """Convierte una página de la Store API en productos."""
    if not isinstance(payload, list):
        raise NotAListingPage(
            f"{store_slug}/{category.slug}: la respuesta no es una lista de productos"
        )

    products: list[RawProduct] = []
    for entry in payload:
        if not isinstance(entry, dict):
            continue
        product_id = entry.get("id")
        # El nombre viene con entidades HTML: 39 de 100 productos de Urban traen
        # `&#8211;` (guión largo) en el título. Sin desescapar, el copy del canal
        # publicaría la entidad cruda.
        name = clean_text(html.unescape(entry.get("name") or ""))
        permalink = entry.get("permalink")
        if not (product_id and name and permalink):
            continue

        prices = entry.get("prices") or {}
        minor_unit = prices.get("currency_minor_unit")
        minor_unit = int(minor_unit) if isinstance(minor_unit, int) else 0

        price = parse_price(prices.get("price"), minor_unit)
        if price is None:
            logger.debug("sin_precio store=%s id=%s", store_slug, product_id)
            continue
        if price > MAX_PLAUSIBLE_CLP:
            logger.debug(
                "precio_centinela store=%s id=%s valor=%s", store_slug, product_id, price
            )
            continue

        # El "antes" tachado. En Urban, 94 de 100 productos lo traen por encima
        # del precio de venta; se guarda como evidencia y no alimenta el detector.
        claimed_normal = parse_price(prices.get("regular_price"), minor_unit)
        if claimed_normal is not None and claimed_normal <= price:
            claimed_normal = None

        sku = clean_text(entry.get("sku"))
        products.append(
            RawProduct(
                store_slug=store_slug,
                # El id del producto, no el `sku`: mismo criterio que la familia
                # Shopify. El `sku` es texto libre del comerciante.
                store_sku=str(product_id),
                url=permalink,
                name=name,
                price_effective=price,
                price_normal=claimed_normal,
                # WooCommerce no tiene concepto de tarjeta de la casa.
                price_card=None,
                brand=normalize_brand(_attribute(entry, ATTR_BRAND)),
                model=None,
                gtin=normalize_gtin(_attribute(entry, ATTR_GTIN), sku),
                category_path=category.slug,
                image_url=_image(entry),
                claimed_discount=None,
                in_stock=bool(entry.get("is_in_stock")),
                scraped_at=scraped_at,
                raw_payload=entry,
            )
        )

    return products


class _WooFamilyAdapter:
    """Base compartida. Las subclases solo fijan slug y host."""

    slug: str = ""
    rate_limit_rps: float = 0.5
    base_url: str = ""
    #: 100 por página × 20 = 2.000 productos por categoría, más de lo que
    #: cualquier categoría conectada tiene, y un techo si la tienda deja de
    #: respetar `page` y sirve la primera para siempre.
    max_pages: int = 20

    def __init__(self, http: HttpClient, categories: Sequence[CategoryRef]) -> None:
        self._http = http
        self._categories = tuple(categories)

    def categories(self) -> Sequence[CategoryRef]:
        return self._categories

    def _page_url(self, category: CategoryRef, page: int) -> str:
        return (
            f"{self.base_url}/wp-json/wc/store/v1/products"
            f"?per_page={PAGE_SIZE}&page={page}&category={category.store_key}"
        )

    async def discover(self, category: CategoryRef) -> AsyncIterator[RawProduct]:
        seen: set[str] = set()
        page = 1

        while page <= self.max_pages:
            raw = await self._http.get_text(
                self._page_url(category, page), rps=self.rate_limit_rps
            )
            scraped_at = datetime.now(timezone.utc)
            payload = json.loads(raw)
            products = parse_listing(
                payload,
                store_slug=self.slug,
                category=category,
                scraped_at=scraped_at,
            )

            if not payload:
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
                if product.store_sku in seen:
                    continue
                seen.add(product.store_sku)
                fresh += 1
                yield product

            if fresh == 0:
                break
            page += 1


class UrbanAdapter(_WooFamilyAdapter):
    """Urban Comercial. `store_key` = id numérico de categoría, p. ej. `27`.

    `robots.txt` no declara `Crawl-delay`, así que se usa el default conservador
    de la familia.
    """

    slug = "urban"
    base_url = "https://urbancomercial.cl"
    #: **Esta tienda no lista sus productos agotados.** Las 223 filas de la
    #: categoría 27 vinieron con `is_in_stock: true` el 2026-09-23, en las tres
    #: páginas. O sea que el campo es real pero no discrimina: Woo está
    #: configurado para ocultar lo que no tiene stock.
    #:
    #: El efecto se parece a la ceguera de `in_stock` de Paris y Falabella, pero
    #: es mejor y conviene no confundirlos: acá un producto que se agota
    #: **desaparece del listado**, así que su serie queda con un hueco. Allá se
    #: sigue registrando un precio con `in_stock=True` inventado, que es lo que
    #: de verdad envenena la baseline.


class MegabytesAdapter(_WooFamilyAdapter):
    """MegaBytes. `store_key` = el **id numérico** de la categoría de Woo.

    ⚠️ **Solo responde al User-Agent identificable, y es el patrón INVERSO al de
    Prat y al de Easy.** Verificado el 2026-11-04 aislando la variable, 4 intentos
    de cada juego contra su home:

        DEFAULT_USER_AGENT   200, 200, 200, 200
        BROWSER_USER_AGENT   RemoteProtocolError ×4
        BROWSER_HEADERS      RemoteProtocolError ×4

    O sea lo que rompe es **parecerse a un navegador** —el servidor corta la
    conexión—, no el token `(+ofertascl-bot)`. La familia manda el UA del
    `HttpClient`, que es el correcto, así que no hay nada que configurar: **no le
    agreguen un `_headers` de navegador "para que funcione mejor"**, lo rompe.
    Regla general que deja: ante un fallo de **transporte** (y no un 403/429),
    probar también el UA identificable.

    **Orden estable**: dos recorridos completos de `Componentes PC` (153
    productos) dieron **Jaccard 1,0000**. Es lo que esta vertical necesita — su
    catálogo es chico (327 productos) y eso no es un defecto: un catálogo chico y
    estable produce baselines, uno grande que rota no.

    ⚠️ **No sostiene el canario exacto.** 8 de sus 28 categorías no calzan con su
    `count` declarado, y **5 declaran productos y devuelven cero** (`Gabinetes`
    count=18, `Más accesorios` count=28, `Monitores` count=6, `MegaDays` count=1,
    `Memorias Ram` count=1). Eso explica también por qué la unión de su catálogo
    da 327 cuando `X-WP-Total` declara **336**: los 9 que faltan solo cuelgan de
    esas categorías huérfanas. No es un bug del adaptador —la Store API contesta
    200 con lista vacía— sino `count` viejo del lado de la tienda. Con el canario
    exacto encendido serían 5 llaves en `partial` permanente: la alarma que suena
    siempre.
    """

    slug = "megabytes"
    base_url = "https://www.megabytes.cl"


class InforIngenAdapter(_WooFamilyAdapter):
    """Infor-Ingen. `store_key` = el **id numérico** de la categoría de Woo.

    La más limpia de las tres candidatas de `woo_family`:

    - **Orden estable**: dos recorridos completos de `Placas Madres` (320
      productos) dieron **Jaccard 1,0000**.
    - 🟢 **Sostiene el canario exacto**: su `count` declarado coincide con lo
      enumerado en **las 58** categorías.
    - **Stock real**: 70 de 100 productos de la muestra disponibles, igual que el
      resto de la familia.
    - Declara un "antes" en **100 de 100** de la muestra ⇒ θ se puede fijar
      midiendo cuando se calibre.

    **Las llaves son los paraguas y no las hojas**: sus 58 categorías suman 3.431
    productos sobre una unión de **1.615** (2,12×), y las 60 contenciones medidas
    dan **100% exacto** — `Gabinetes s/Fuente` ⊂ `Gabinetes`, `AM5` ⊂ `Placas
    Madres`, `Memorias Ram Pc` ⊂ `Memorias`, `Discos Duros SSD` ⊂
    `Almacenamiento`. Con los 14 paraguas se cubre el 100% del catálogo con
    **1,048×** de solapamiento residual.

    ⚠️ De esos 14 solo **7 entran** (ver la migración 40): el sistema no tiene
    categoría para periféricos, monitores ni redes, y `Varios` (154 productos) y
    `Sin categoría` (4) son catch-all que no pueden llevar un θ. Quedan 1.325 de
    1.615 SKUs (82%).
    """

    slug = "inforingen"
    base_url = "https://store.infor-ingen.com"


class DandipetAdapter(_WooFamilyAdapter):
    """Dandi Pet. `store_key` = id numérico de categoría; la única es **20**.

    Primera tienda de la vertical `mascotas`, investigada el 2026-11-09
    (`INVESTIGACION_mascotas.md`). `robots.txt` no declara `Crawl-delay` y solo
    prohíbe `add-to-cart`, así que rige el default conservador de la familia.

    **Pasa con los tres juegos de headers**, verificado aislando la variable con
    4 intentos de cada uno contra la URL de la llave 20:

        DEFAULT_USER_AGENT   200, 200, 200, 200
        BROWSER_USER_AGENT   200, 200, 200, 200
        BROWSER_HEADERS      200, 200, 200, 200

    O sea no hay nada que configurar — y a diferencia de `MegabytesAdapter` y de
    `PetvetAdapter`, tampoco hay un juego que la rompa.

    **Una sola llave, y es una decisión, no una limitación.** Sus 60 categorías
    declaran 1.871 productos sobre un catálogo real de **446** (4,2×): una
    petshop cross-lista por especie × tipo × etapa de vida, tres ejes sobre el
    mismo catálogo. Cruzado sobre ids reales, las top-6 dan 2,59× y
    `todos los productos` contiene a `PERRO` (272) y a `GATO` (138) enteras.
    La categoría **20 (`todos los productos`) trae 439 de 446 = 98,4%** del
    catálogo, así que una llave sola es trivialmente disjunta consigo misma y
    cubre casi todo. Acá eso no pierde nada: **todas sus ofertas van a la misma
    categoría interna** (`mascotas`), así que no hay dos θ en juego — que es lo
    que hacía distinto al caso Sparta.

    ⚠️ **Y hay dos llaves que parecen categorías y son vitrinas**: `BLACK FRIDAY`
    (139) y `SALE` (104). Una vitrina curada a mano se ve igual que un catálogo
    hasta que el comerciante la reedita — Prat perdió 240 series así. No se usan.

    Lo demás, medido sobre el catálogo **completo** y no sobre la página 1:

    - 🟢 **Sostiene el canario exacto**: `X-WP-Total` en el header, 446.
    - **Stock real**: 28,5% agotados (127 de 446), así que `is_in_stock`
      discrimina de verdad — no es el caso de Urban, que oculta lo agotado.
    - **Orden estable**: dos recorridos completos de 400 productos dieron
      cobertura **1,000** y cero duplicados intra-recorrido.
    - Declara un "antes" en solo **12,8%** del catálogo ⇒ el θ de `mascotas`
      **no** se puede fijar midiendo acá; se hereda y se anota como herencia.
    - **Sin GTIN**: ningún atributo de EAN. Sus atributos son `colores`, `tipo`,
      `macho o hembra`, `talla capas`, `sabores:`. No aporta identidad.
    - **Sin centinelas**: precio máximo observado $89.990 sobre el catálogo
      completo, lejísimos de `MAX_PLAUSIBLE_CLP`.
    - **Costo**: 5 requests por pasada (446 productos a `per_page=100`).

    ⚠️ **El tamiz de la página 1, materializado acá**: la página 1 de la llave 20
    trae **0 de 100** productos con `sale_price < regular_price`, contra el 12,8%
    del catálogo completo. Si el fixture se hubiera recortado solo de ahí, el
    campo `price_normal` habría quedado sin ejercitar — por eso
    `tests/fixtures/dandipet_todos.json` incluye un producto de la página 2.
    """

    slug = "dandipet"
    base_url = "https://dandipet.cl"
