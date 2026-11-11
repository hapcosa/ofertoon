"""Alltec: hojas de componentes PrestaShop medidas el 11 de noviembre de 2026.

Cada llave cabe en una página y declara un total. Si deja de caber, fallamos
antes de emitir una cobertura incompleta: `?p=2` hoy redirige a la página 1.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from decimal import Decimal

from selectolax.parser import HTMLParser

from scrapers.base import MAX_PLAUSIBLE_CLP, CategoryRef, RawProduct
from scrapers.http import HttpClient

BASE_URL = "https://www.alltec.cl"
COUNT = re.compile(r"Mostrando\s*1\s*-\s*(\d+)\s*de\s*(\d+)")
PRODUCT_ID = re.compile(r"^https://www\.alltec\.cl/[^/]+/(\d+)-[^/]+\.html$")
MONEY = re.compile(r"\$\s*([\d,]+)")


class NotAListingPage(RuntimeError):
    pass


def _clp(value: str) -> Decimal | None:
    match = MONEY.search(value)
    if not match:
        return None
    digits = match.group(1).replace(",", "")
    if not digits.isdecimal():
        return None
    price = Decimal(digits)
    return price if 0 < price <= MAX_PLAUSIBLE_CLP else None


def parse_listing(
    html: str, *, category: CategoryRef, scraped_at: datetime
) -> tuple[list[RawProduct], int]:
    tree = HTMLParser(html)
    body = tree.css_first("body")
    category_id = category.store_key.split("-", 1)[0]
    if not body or body.attributes.get("id") != "category" or f"category-{category_id}" not in body.attributes.get("class", "").split():
        raise NotAListingPage(f"Alltec: respuesta ajena a {category.store_key}")
    count = tree.css_first(".product-count")
    match = COUNT.search(count.text(separator=" ", strip=True)) if count else None
    cards = tree.css(".ajax_block_product")
    if not match or not cards:
        raise NotAListingPage("Alltec: faltan contador o tarjetas")
    end, total = (int(value) for value in match.groups())
    if end != total or len(cards) != total:
        raise NotAListingPage(f"Alltec: hoja parcial ({len(cards)}/{total}); paginación no medida")

    products = []
    seen = set()
    for card in cards:
        link = card.css_first("a.product-name[href]")
        url = link.attributes.get("href", "") if link else ""
        identity = PRODUCT_ID.fullmatch(url)
        if not identity:
            raise NotAListingPage("Alltec: tarjeta sin URL/ID estable")
        sku = identity.group(1)
        if sku in seen:
            raise NotAListingPage(f"Alltec: ID duplicado {sku}")
        seen.add(sku)
        name = link.attributes.get("title") or link.text(separator=" ", strip=True)
        offer = card.css_first('[itemprop="offers"]')
        price_node = offer.css_first('[itemprop="price"]') if offer else None
        availability = offer.css_first('[itemprop="availability"]') if offer else None
        stock = availability.attributes.get("href") if availability else None
        if not name or stock not in ("https://schema.org/InStock", "https://schema.org/OutOfStock"):
            raise NotAListingPage(f"Alltec: nombre o stock ambiguo en {sku}")
        price = _clp(price_node.text(strip=True)) if price_node else None
        if price is None:
            raise NotAListingPage(f"Alltec: precio ausente/inválido en {sku}")
        old_node = offer.css_first(".old-price") if offer else None
        old = _clp(old_node.text(strip=True)) if old_node else None
        image = card.css_first("a.product_img_link img")
        products.append(RawProduct(
            store_slug="alltec", store_sku=sku, url=url, name=name,
            price_effective=price, scraped_at=scraped_at,
            in_stock=stock.endswith("InStock"), category_path=category.store_key,
            price_normal=old if old and old > price else None,
            image_url=image.attributes.get("src") if image else None,
        ))
    return products, total


class AlltecAdapter:
    slug = "alltec"
    rate_limit_rps = 0.5

    def __init__(self, http: HttpClient, categories):
        self._http = http
        self._categories = tuple(categories)
        self._completeness: dict[str, tuple[int, int]] = {}

    def categories(self):
        return self._categories

    def completeness(self, category: CategoryRef) -> tuple[int, int] | None:
        return self._completeness.get(category.store_key)

    async def discover(self, category: CategoryRef):
        self._completeness.pop(category.store_key, None)
        html = await self._http.get_text(
            f"{BASE_URL}/{category.store_key}", rps=self.rate_limit_rps
        )
        products, total = parse_listing(
            html, category=category, scraped_at=datetime.now(timezone.utc)
        )
        self._completeness[category.store_key] = (len(products), total)
        for product in products:
            yield product
