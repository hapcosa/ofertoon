"""MyShop: catálogo de notebooks HTML, medido el 11 de noviembre de 2026."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from decimal import Decimal
from urllib.parse import urljoin

from selectolax.parser import HTMLParser

from scrapers.base import MAX_PLAUSIBLE_CLP, CategoryRef, RawProduct
from scrapers.http import HttpClient

BASE_URL = "https://myshop.cl"
COUNT = re.compile(r"Mostrando\s*(\d+)\s*[–-]\s*(\d+)\s*de\s*(\d+)\s*productos")
MONEY = re.compile(r"\$\s*([\d.]+)")
STOCK = re.compile(r"^(\+?\d+)\s+disponibles?$", re.IGNORECASE)


class NotAListingPage(RuntimeError):
    pass


def _text(node, selector: str) -> str:
    found = node.css_first(selector)
    return found.text(separator=" ", strip=True) if found else ""


def _clp(value: str) -> Decimal | None:
    match = MONEY.search(value)
    if not match:
        return None
    digits = match.group(1).replace(".", "")
    if not digits.isdecimal():
        return None
    price = Decimal(digits)
    return price if 0 < price <= MAX_PLAUSIBLE_CLP else None


def parse_listing(
    html: str, *, category: CategoryRef, scraped_at: datetime
) -> tuple[list[RawProduct], tuple[int, int, int], list[str]]:
    """Productos y ventana declarada; cuenta tarjetas incluso si faltan precios."""
    tree = HTMLParser(html)
    count_node = tree.css_first(".mys-listado__count")
    count = COUNT.search(count_node.text(separator=" ", strip=True)) if count_node else None
    cards = tree.css(".page_producto .single_product")
    if not count or not cards:
        raise NotAListingPage("MyShop: falta el total o las tarjetas de catálogo")
    start, end, total = (int(value) for value in count.groups())
    if not 0 < start <= end <= total:
        raise NotAListingPage("MyShop: rango de catálogo inválido")

    products = []
    skus = []
    for card in cards:
        sku_text = _text(card, ".mys-card__body .mys-card__sku")
        sku_match = re.fullmatch(r"SKU\s*(\d+)", sku_text, re.IGNORECASE)
        if not sku_match:
            raise NotAListingPage("MyShop: tarjeta sin SKU interno")
        sku = sku_match.group(1)
        skus.append(sku)
        link = card.css_first(".mys-card__body .mys-card__name a")
        name = link.text(separator=" ", strip=True) if link else ""
        href = link.attributes.get("href", "") if link else ""
        stock = STOCK.fullmatch(_text(card, ".mys-card__body .mys-card__stock"))
        if not name or not href.startswith("/producto/") or not stock:
            raise NotAListingPage(f"MyShop: tarjeta {sku} sin nombre, URL o stock")
        price = _clp(_text(card, ".mys-card__body .mys-card__price-now"))
        if price is None:
            continue
        condition = _text(card, ".mys-card__body .mys-card__price-note") or None
        # Este precio exige efectivo/transferencia; si la etiqueta desaparece,
        # hay que revisar el significado antes de construir otra baseline.
        if condition != "Transferencia / Efectivo":
            raise NotAListingPage(f"MyShop: condición de precio cambió en {sku}")
        before = _clp(_text(card, ".mys-card__body .old_price"))
        image = card.css_first(".mys-card__thumb img")
        image_url = image.attributes.get("src") if image else None
        products.append(RawProduct(
            store_slug="myshop", store_sku=sku, url=urljoin(BASE_URL, href),
            name=name, price_effective=price, scraped_at=scraped_at,
            in_stock=int(stock.group(1).lstrip("+")) > 0,
            brand=_text(card, ".mys-card__body .mys-card__brand-name") or None,
            category_path=category.store_key,
            price_normal=before if before and before > price else None,
            price_condition=condition, image_url=image_url,
        ))
    return products, (start, end, total), skus


class MyShopAdapter:
    slug = "myshop"
    rate_limit_rps = 0.5
    max_pages = 100

    def __init__(self, http: HttpClient, categories):
        self._http = http
        self._categories = tuple(categories)
        self._completeness: dict[str, tuple[int, int]] = {}

    def categories(self):
        return self._categories

    def completeness(self, category: CategoryRef) -> tuple[int, int] | None:
        return self._completeness.get(category.store_key)

    def _page_url(self, category: CategoryRef, page: int) -> str:
        return f"{BASE_URL}/{category.store_key.strip('/')}?page={page}"

    async def discover(self, category: CategoryRef):
        self._completeness.pop(category.store_key, None)
        seen: set[str] = set()
        total = None
        for page in range(1, self.max_pages + 1):
            html = await self._http.get_text(
                self._page_url(category, page), rps=self.rate_limit_rps
            )
            products, (start, end, declared), skus = parse_listing(
                html, category=category, scraped_at=datetime.now(timezone.utc)
            )
            if start != len(seen) + 1 or len(skus) != end - start + 1:
                raise NotAListingPage(f"MyShop: página {page} incompleta o repetida")
            if total is None:
                total = declared
            elif total != declared:
                raise NotAListingPage("MyShop: total cambió durante la paginación")
            if len(set(skus)) != len(skus) or set(skus) & seen:
                raise NotAListingPage("MyShop: SKU duplicado entre páginas")
            seen.update(skus)
            self._completeness[category.store_key] = (len(seen), total)
            for product in products:
                yield product
            if len(seen) == total:
                break
        else:
            raise NotAListingPage("MyShop: alcanzó el límite de páginas")
