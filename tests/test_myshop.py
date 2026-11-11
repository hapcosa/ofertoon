"""Payload real de https://myshop.cl/portabilidad-notebooks?page=1, 2026-11-11.

Se conservaron el total declarado y las dos primeras tarjetas (una con stock y
otra agotada); se podaron las otras diez, scripts, navegación y estilos.
"""

import asyncio
from datetime import datetime, timezone
from pathlib import Path

import pytest

from scrapers.base import CategoryRef
from scrapers.stores.myshop import MyShopAdapter, NotAListingPage, parse_listing


FIXTURE = Path(__file__).parent / "fixtures" / "myshop_notebooks.html"
CATEGORY = CategoryRef(slug="tecno-notebooks", store_key="portabilidad-notebooks")


def test_real_cards_keep_payable_price_condition_and_negative_stock():
    products, window, skus = parse_listing(
        FIXTURE.read_text(), category=CATEGORY,
        scraped_at=datetime(2026, 11, 11, tzinfo=timezone.utc),
    )
    assert window == (1, 12, 60)
    assert skus == ["46762", "44420"]
    by_sku = {item.store_sku: item for item in products}
    assert by_sku["46762"].price_effective == 369990
    assert by_sku["46762"].price_normal == 449990
    assert by_sku["46762"].price_condition == "Transferencia / Efectivo"
    assert by_sku["46762"].price_card is None
    assert by_sku["46762"].in_stock is True
    assert by_sku["46762"].url == "https://myshop.cl/producto/hp-laptop-14-em0002wm-p46762"
    assert by_sku["44420"].price_effective == 379990
    assert by_sku["44420"].price_normal is None
    assert by_sku["44420"].in_stock is False


def test_exact_count_completes_without_requesting_empty_page():
    html = FIXTURE.read_text().replace("1–12 de 60", "1–2 de 2")

    class FakeHttp:
        def __init__(self):
            self.urls = []

        async def get_text(self, url, *, rps):
            self.urls.append(url)
            assert rps == 0.5
            return html

    async def run():
        http = FakeHttp()
        adapter = MyShopAdapter(http, [CATEGORY])
        products = [item async for item in adapter.discover(CATEGORY)]
        return products, adapter.completeness(CATEGORY), http.urls

    products, completeness, urls = asyncio.run(run())
    assert len(products) == 2
    assert completeness == (2, 2)
    assert urls == ["https://myshop.cl/portabilidad-notebooks?page=1"]


def test_missing_card_fails_before_claiming_complete_catalog():
    html = FIXTURE.read_text().replace("1–12 de 60", "1–3 de 3")

    class FakeHttp:
        async def get_text(self, url, *, rps):
            return html

    async def run():
        adapter = MyShopAdapter(FakeHttp(), [CATEGORY])
        return [item async for item in adapter.discover(CATEGORY)]

    with pytest.raises(NotAListingPage, match="incompleta"):
        asyncio.run(run())


def test_price_condition_change_fails_closed():
    html = FIXTURE.read_text().replace("Transferencia / Efectivo", "Solo tarjeta", 1)
    with pytest.raises(NotAListingPage, match="condición"):
        parse_listing(html, category=CATEGORY, scraped_at=datetime.now(timezone.utc))
