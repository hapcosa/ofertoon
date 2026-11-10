"""Contrato de Casa Royal con productos reales del API VTEX, 2026-11-10."""

import json
from datetime import datetime, timezone
from pathlib import Path

from scrapers.base import CategoryRef
from scrapers.stores.casaroyal import CasaRoyalAdapter
from scrapers.stores.vtex_family import parse_listing


FIXTURE = Path(__file__).parent / "fixtures" / "casaroyal_storage.json"
CATEGORY = CategoryRef(slug="tecno-componentes", store_key="3/27")


def test_casaroyal_real_in_stock_and_out_of_stock():
    payload = json.loads(FIXTURE.read_text())
    products = parse_listing(
        payload,
        store_slug="casaroyal",
        category=CATEGORY,
        scraped_at=datetime(2026, 11, 10, tzinfo=timezone.utc),
    )
    assert len(products) == 2
    by_sku = {p.store_sku: p for p in products}
    assert by_sku["111680"].in_stock is True
    assert by_sku["111680"].price_effective == 129990
    assert by_sku["114287"].in_stock is False
    assert by_sku["114287"].price_effective == 449990
    assert all(p.store_slug == "casaroyal" for p in products)


def test_casaroyal_category_url_is_exact_navigation_key():
    adapter = CasaRoyalAdapter(None, [CATEGORY])
    assert adapter.categories() == (CATEGORY,)
    assert adapter._page_url(CATEGORY, 50) == (
        "https://www.casaroyal.cl/api/catalog_system/pub/products/search"
        "?fq=C:/3/27/&_from=50&_to=99"
    )
