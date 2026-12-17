"""Todoclick: hoja de notebooks PrestaShop, medida el 11 de noviembre de 2026.

La llave `notebooks-483` declara total y ventana en el HTML. Se cuentan los IDs
antes de filtrar precios para que el canario exacto mida cobertura de catálogo.
"""

from __future__ import annotations

import re
import logging
from datetime import datetime, timezone
from decimal import Decimal
from urllib.parse import urljoin

from selectolax.parser import HTMLParser

from scrapers.base import MAX_PLAUSIBLE_CLP, CategoryRef, RawProduct
from scrapers.http import HttpClient

BASE_URL = "https://todoclick.cl"
COUNT = re.compile(r"Mostrando\s*(\d+)\s*[–-]\s*(\d+)\s*de\s*(\d+)\s*artículo")
MONEY = re.compile(r"\$\s*([\d.]+)")
# Tres notebooks agotados, de modelos distintos, compartían este precio absurdo.
# Está debajo del techo global y debe excluirse antes de crear una baseline.
SENTINEL_PRICE = Decimal(21_539_990)
logger = logging.getLogger(__name__)


class NotAListingPage(RuntimeError):
    pass


def _clp(text: str) -> Decimal | None:
    match = MONEY.search(text)
    if not match:
        return None
    digits = match.group(1).replace(".", "")
    if not digits.isdecimal():
        return None
    value = Decimal(digits)
    return value if 0 < value <= MAX_PLAUSIBLE_CLP else None


def parse_listing(
    html: str, *, category: CategoryRef, scraped_at: datetime,
    price_observations: dict[Decimal, dict[str, bool]] | None = None,
) -> tuple[list[RawProduct], tuple[int, int, int], list[str]]:
    tree = HTMLParser(html)
    body = tree.css_first("body")
    if not body or "category-id-483" not in body.attributes.get("class", "").split():
        raise NotAListingPage("Todoclick: página ajena a la hoja Notebooks")
    heading = tree.css_first("h1")
    if not heading or heading.text(strip=True) != "Notebooks":
        raise NotAListingPage("Todoclick: título de categoría inesperado")
    top = tree.css_first("#js-product-list-top")
    count = COUNT.search(top.text(separator=" ", strip=True)) if top else None
    cards = tree.css(".js-product-miniature")
    if not count or not cards:
        raise NotAListingPage("Todoclick: faltan total o tarjetas")
    start, end, total = (int(value) for value in count.groups())
    if not 0 < start <= end <= total:
        raise NotAListingPage("Todoclick: ventana de catálogo inválida")

    products = []
    ids = []
    for card in cards:
        sku = card.attributes.get("data-id-product", "")
        if not sku.isdecimal():
            raise NotAListingPage("Todoclick: tarjeta sin ID de producto")
        ids.append(sku)
        link = card.css_first(".product_name a[href]")
        name = link.text(separator=" ", strip=True) if link else ""
        href = link.attributes.get("href", "") if link else ""
        if not name or not href.startswith(f"{BASE_URL}/"):
            raise NotAListingPage(f"Todoclick: tarjeta {sku} sin nombre o URL")
        out_of_stock = bool(card.css(".out-of-stock"))
        buy_button = card.css_first("button.add-to-cart")
        if out_of_stock == bool(buy_button):
            raise NotAListingPage(f"Todoclick: stock ambiguo en {sku}")
        price_node = card.css_first(".product-price-and-shipping .price")
        price = _clp(price_node.text(strip=True)) if price_node else None
        if price is not None and price_observations is not None:
            price_observations.setdefault(price, {})[sku] = not out_of_stock
        if price is None or price == SENTINEL_PRICE:
            continue
        old_node = card.css_first(".product-price-and-shipping .regular-price")
        old = _clp(old_node.text(strip=True)) if old_node else None
        image = card.css_first(".element-top img")
        image_url = image.attributes.get("src") if image else None
        products.append(RawProduct(
            store_slug="todoclick", store_sku=sku, url=urljoin(BASE_URL, href),
            name=name, price_effective=price, scraped_at=scraped_at,
            in_stock=not out_of_stock, category_path=category.store_key,
            price_normal=old if old and old > price else None,
            image_url=image_url,
        ))
    return products, (start, end, total), ids


class TodoclickAdapter:
    slug = "todoclick"
    rate_limit_rps = 0.5
    max_pages = 30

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
        price_observations: dict[Decimal, dict[str, bool]] = {}
        total = None
        for page in range(1, self.max_pages + 1):
            html = await self._http.get_text(
                self._page_url(category, page), rps=self.rate_limit_rps
            )
            products, (start, end, declared), ids = parse_listing(
                html, category=category, scraped_at=datetime.now(timezone.utc),
                price_observations=price_observations,
            )
            if start != len(seen) + 1 or len(ids) != end - start + 1:
                raise NotAListingPage(f"Todoclick: página {page} incompleta o repetida")
            if total is None:
                total = declared
            elif total != declared:
                raise NotAListingPage("Todoclick: total cambió durante la paginación")
            if len(set(ids)) != len(ids) or set(ids) & seen:
                raise NotAListingPage("Todoclick: ID duplicado entre páginas")
            seen.update(ids)
            self._completeness[category.store_key] = (len(seen), total)
            for product in products:
                yield product
            if len(seen) == total:
                break
        else:
            raise NotAListingPage("Todoclick: alcanzó el límite de páginas")

        # Un precio compartido entre agotados es común en notebooks. En los 741
        # artículos medidos hubo 28 precios legítimos con >=3 agotados. El
        # valor sospechoso fue el único que superó todo precio comprable.
        active_prices = [
            price for price, stock_by_sku in price_observations.items()
            if any(stock_by_sku.values())
        ]
        if active_prices:
            active_max = max(active_prices)
            for price, stock_by_sku in price_observations.items():
                if price > active_max and len(stock_by_sku) >= 3 and not any(stock_by_sku.values()):
                    logger.warning(
                        "centinela_posible store=todoclick precio=%s n_skus=%s",
                        int(price), len(stock_by_sku),
                    )
