"""Líder: sitemaps públicos y fichas /ip/ del supermercado.

Los listados /v/ permiten solo 48 productos por URL: ?page=2 y ?page=999
repiten la primera página. El sitemap de productos sí enumera el catálogo,
pero cada ficha pesa ~0,8 MB. La migración activa dos grupos disjuntos de
abarrotes y aseo; ampliar exige medir el presupuesto de red.
"""
from __future__ import annotations

import json
import logging
import re
import xml.etree.ElementTree as ET
from collections.abc import AsyncIterator, Sequence
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from urllib.parse import urlsplit

from selectolax.parser import HTMLParser

from scrapers.base import MAX_PLAUSIBLE_CLP, CategoryRef, RawProduct
from scrapers.http import BROWSER_USER_AGENT, FetchError, HttpClient

logger = logging.getLogger(__name__)
BASE_URL = "https://super.lider.cl"
INDEX_URL = f"{BASE_URL}/siteindex.xml"
GTIN_RE = re.compile(r"\d{8,14}\Z")


def sitemap_locations(xml: str) -> list[str]:
    root = ET.fromstring(xml)
    if root.tag.rsplit("}", 1)[-1] not in {"sitemapindex", "urlset"}:
        raise ValueError("Líder: sitemap con raíz inesperada")
    locations = [node.text for node in root.iter() if node.tag.rsplit("}", 1)[-1] == "loc" and node.text]
    if not locations:
        raise ValueError("Líder: sitemap sin URLs")
    return locations


def product_from_page(html: str, url: str, category: CategoryRef, scraped_at: datetime) -> RawProduct | None:
    sku = urlsplit(url).path.rstrip("/").split("/")[-1]
    if not GTIN_RE.fullmatch(sku):
        raise ValueError(f"Líder: URL sin EAN: {url}")

    page = HTMLParser(html)
    product = None
    for script in page.css('script[type="application/ld+json"]'):
        try:
            data = json.loads(script.text() or "")
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict) and data.get("@type") == "Product":
            product = data
            break
    if not isinstance(product, dict):
        raise ValueError(f"Líder: ficha sin Product JSON-LD: {url}")
    if str(product.get("sku")) != sku:
        raise ValueError(f"Líder: SKU de ficha no coincide con sitemap: {url}")

    offers = product.get("offers")
    if not isinstance(offers, list) or len(offers) != 1 or not isinstance(offers[0], dict):
        raise ValueError(f"Líder: offers inesperado: {url}")
    offer = offers[0]
    availability = offer.get("availability")
    if availability == "https://schema.org/OutOfStock":
        # Las fichas agotadas no declaran precio: no hay observación monetaria.
        return None
    if availability != "https://schema.org/InStock" or offer.get("priceCurrency") != "CLP":
        raise ValueError(f"Líder: stock o moneda inesperados: {url}")
    try:
        price = Decimal(str(offer["price"]))
    except (KeyError, InvalidOperation) as exc:
        raise ValueError(f"Líder: precio ausente o inválido: {url}") from exc
    if price != price.to_integral_value() or not 0 < price <= MAX_PLAUSIBLE_CLP:
        raise ValueError(f"Líder: precio fuera de rango: {url}")

    name = product.get("name")
    if not isinstance(name, str) or not name.strip():
        raise ValueError(f"Líder: ficha sin nombre: {url}")
    brand = product.get("brand")
    brand_name = brand.get("name") if isinstance(brand, dict) else None
    return RawProduct(
        store_slug="lider",
        store_sku=sku,
        url=url,
        name=name.strip(),
        price_effective=price,
        scraped_at=scraped_at,
        brand=brand_name if isinstance(brand_name, str) else None,
        gtin=sku,
        category_path=category.store_key,
        image_url=product.get("image") if isinstance(product.get("image"), str) else None,
        raw_payload={"product": product},
    )


class LiderAdapter:
    slug = "lider"
    rate_limit_rps = 1.0

    def __init__(self, http: HttpClient, categories: Sequence[CategoryRef]) -> None:
        self._http = http
        self._categories = categories
        self._urls: dict[str, list[str]] | None = None

    def categories(self) -> Sequence[CategoryRef]:
        return self._categories

    async def _load_urls(self) -> dict[str, list[str]]:
        if self._urls is not None:
            return self._urls
        keys = {category.store_key for category in self._categories}
        urls = {key: [] for key in keys}
        seen: set[str] = set()
        index = sitemap_locations(await self._http.get_text(INDEX_URL, rps=self.rate_limit_rps))
        maps = [u for u in index if re.fullmatch(r"https://super\.lider\.cl/productSitemap\d*\.xml", u)]
        if not maps:
            raise ValueError("Líder: siteindex sin productSitemap")
        for sitemap_url in maps:
            locations = sitemap_locations(await self._http.get_text(sitemap_url, rps=self.rate_limit_rps))
            for url in locations:
                parts = urlsplit(url)
                path = parts.path.split("/")
                if parts.scheme != "https" or parts.netloc != "super.lider.cl" or len(path) < 4 or path[1] != "ip":
                    continue
                key = path[2]
                sku = path[-1]
                if key in urls and GTIN_RE.fullmatch(sku) and sku not in seen:
                    urls[key].append(url)
                    seen.add(sku)
        for key, items in urls.items():
            if not items:
                raise ValueError(f"Líder: sitemap sin productos para {key}")
        self._urls = urls
        return urls

    async def discover(self, category: CategoryRef) -> AsyncIterator[RawProduct]:
        urls = (await self._load_urls())[category.store_key]
        for url in urls:
            try:
                # 2026-11-11: el UA identificable recibe HTTP 200 en /blocked
                # ("Robot or human?") para las fichas /ip/. El UA de navegador
                # abrió ambos controles 4/4 veces; los sitemaps siguen con el UA
                # identificable, que ya funcionaba en producción.
                html = await self._http.get_text(
                    url, rps=self.rate_limit_rps,
                    headers={"User-Agent": BROWSER_USER_AGENT},
                )
            except FetchError as exc:
                if exc.status_code == 404:
                    logger.warning("Líder: ficha ausente del sitemap: %s", url)
                    continue
                raise
            product = product_from_page(html, url, category, datetime.now(timezone.utc))
            if product is not None:
                yield product
