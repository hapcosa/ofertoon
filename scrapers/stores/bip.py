"""BIP: hoja pública de notebooks, medida el 11 de noviembre de 2026.

El grid muestra precios de efectivo/transferencia sin decir la condición. Una
ficha por pasada confirma esa etiqueta y el mismo precio antes de emitir filas.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from decimal import Decimal

from selectolax.parser import HTMLParser

from scrapers.base import MAX_PLAUSIBLE_CLP, CategoryRef, RawProduct
from scrapers.http import HttpClient

BASE_URL = "https://bip.cl"
PAGE_SIZE = 20
MAX_PAGES = 20
CONDITION = "Efectivo / Transferencia"
PRODUCT_ID = re.compile(r"^https://bip\.cl/[^/]+_(\d+)$")
MONEY = re.compile(r"^\$\s*(\d{1,3}(?:\.\d{3})+|\d+)$")


class NotAListingPage(RuntimeError):
    pass


def _clp(text: str) -> Decimal | None:
    match = MONEY.fullmatch(text.strip())
    if not match:
        return None
    value = Decimal(match.group(1).replace(".", ""))
    return value if 0 < value <= MAX_PLAUSIBLE_CLP else None


def parse_listing(
    html: str, *, category: CategoryRef, scraped_at: datetime, page: int
) -> tuple[list[RawProduct], str | None]:
    tree = HTMLParser(html)
    title = tree.css_first("title")
    canonical = tree.css_first('link[rel="canonical"]')
    expected = f"{BASE_URL}/categoria/{category.store_key}"
    if (
        category.store_key != "932"
        or not title or title.text(strip=True) != "Notebooks"
        or not canonical or canonical.attributes.get("href") != expected
    ):
        raise NotAListingPage("BIP: respuesta ajena a la hoja Notebooks")

    cards = tree.css(".product-box")
    if not cards or len(cards) > PAGE_SIZE:
        raise NotAListingPage(f"BIP: página {page} vacía o con tamaño inesperado")
    next_link = tree.css_first('.pagination a[rel="next"]')
    next_url = next_link.attributes.get("href") if next_link else None
    if next_url:
        expected_next = f"{expected}/{page * PAGE_SIZE}"
        if next_url != expected_next or len(cards) != PAGE_SIZE:
            raise NotAListingPage(f"BIP: paginación incoherente en página {page}")

    products = []
    seen = set()
    for card in cards:
        link = card.css_first(".main-price a.font-default[href]")
        url = link.attributes.get("href", "") if link else ""
        identity = PRODUCT_ID.fullmatch(url)
        shown_id = card.css_first(".rating-details p")
        sku = identity.group(1) if identity else ""
        if not sku or not shown_id or shown_id.text(strip=True) != sku:
            raise NotAListingPage("BIP: tarjeta sin ID estable o ID discrepante")
        if sku in seen:
            raise NotAListingPage(f"BIP: ID duplicado {sku}")
        seen.add(sku)
        name = link.text(separator=" ", strip=True)
        price_node = card.css_first(".main-price h3.theme-color")
        price = _clp(price_node.text(strip=True)) if price_node else None
        availability = card.css_first(".main-price span.grid-content")
        state = availability.text(strip=True) if availability else ""
        if not name or price is None or state not in ("Disponible", "Agotado"):
            raise NotAListingPage(f"BIP: precio/stock/nombre ambiguo en {sku}")
        brand_node = card.css_first(".rating-details span.grid-content")
        image = card.css_first(".img-wrapper .front img")
        products.append(RawProduct(
            store_slug="bip", store_sku=sku, url=url, name=name,
            price_effective=price, scraped_at=scraped_at,
            in_stock=state == "Disponible", category_path=category.store_key,
            brand=brand_node.text(strip=True) if brand_node else None,
            price_condition=CONDITION,
            image_url=image.attributes.get("src") if image else None,
        ))
    return products, next_url


def verify_price_condition(html: str, expected_price: Decimal) -> None:
    """Fail closed si el grid dejó de representar efectivo/transferencia."""
    tree = HTMLParser(html)
    labels = tree.css("h6.product-title.size-text")
    prices = tree.css("h3.price-detail")
    if (
        len(labels) < 2 or len(prices) < 2
        or labels[0].text(strip=True) != "Precio Efectivo / Transferencia"
        or labels[1].text(strip=True) != "Otros Medio Pago"
        or _clp(prices[0].text(strip=True)) != expected_price
        or "Producto no Disponible" in tree.text(separator=" ")
    ):
        raise NotAListingPage("BIP: cambió la condición, precio o stock de la ficha de control")


class BipAdapter:
    slug = "bip"
    rate_limit_rps = 0.5

    def __init__(self, http: HttpClient, categories):
        self._http = http
        self._categories = tuple(categories)

    def categories(self):
        return self._categories

    async def discover(self, category: CategoryRef):
        seen: set[str] = set()
        for page in range(1, MAX_PAGES + 1):
            url = f"{BASE_URL}/categoria/{category.store_key}"
            if page > 1:
                url += f"/{(page - 1) * PAGE_SIZE}"
            html = await self._http.get_text(url, rps=self.rate_limit_rps)
            products, next_url = parse_listing(
                html, category=category, scraped_at=datetime.now(timezone.utc),
                page=page,
            )
            ids = {product.store_sku for product in products}
            if ids & seen:
                raise NotAListingPage("BIP: ID repetido entre páginas")
            seen.update(ids)
            if page == 1:
                detail = await self._http.get_text(
                    products[0].url, rps=self.rate_limit_rps
                )
                verify_price_condition(detail, products[0].price_effective)
            for product in products:
                yield product
            if not next_url:
                break
        else:
            raise NotAListingPage("BIP: alcanzó el límite de páginas")
