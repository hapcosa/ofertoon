"""MCP real de https://www.maderagarage.cl/api/mcp, 2026-11-11.

Se conservaron tres de los 87 productos de página 1: disponible, agotado y uno
con variantes de distinto stock/precio. De este último se podaron 13 variantes.
"""

import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path

from scrapers.base import CategoryRef
from scrapers.stores.jumpseller_family import parse_listing
from scrapers.stores.maderagarage import MaderaGarageAdapter


FIXTURE = Path(__file__).parent / "fixtures" / "maderagarage_mcp.json"
CATEGORY = CategoryRef(slug="ferre-herramientas", store_key="all")


def test_real_variant_stock_is_not_inherited_from_available_parent():
    products = parse_listing(
        json.loads(FIXTURE.read_text()), store_slug="maderagarage",
        category=CATEGORY, scraped_at=datetime(2026, 11, 11, tzinfo=timezone.utc),
    )
    by_sku = {p.store_sku: p for p in products}
    assert len(by_sku) == 4
    assert by_sku["26394121"].price_effective == 9745
    assert by_sku["26394121"].price_normal == 19490
    assert by_sku["26394121"].in_stock is True
    assert by_sku["26394123"].in_stock is False
    assert by_sku["26394134v105842466"].price_effective == 4090
    assert by_sku["26394134v105842466"].gtin == "0762083445856"
    assert by_sku["26394134v122660930"].price_effective == 5490
    assert by_sku["26394134v122660930"].in_stock is False
    assert by_sku["26394134v122660930"].gtin is None


def test_store_uses_canonical_www_host_and_single_all_key():
    fixture = json.loads(FIXTURE.read_text())

    class FakeHttp:
        def __init__(self):
            self.calls = []

        async def post_json(self, url, body, *, rps, headers):
            self.calls.append((url, body, rps))
            return json.dumps({"jsonrpc": "2.0", "id": 1, "result": {
                "content": [{"type": "text", "text": json.dumps(fixture)}],
            }})

    async def run():
        http = FakeHttp()
        adapter = MaderaGarageAdapter(http, [CATEGORY])
        products = [p async for p in adapter.discover(CATEGORY)]
        return adapter.categories(), products, http.calls

    categories, products, calls = asyncio.run(run())
    assert categories == (CATEGORY,)
    assert len(products) == 4
    assert len(calls) == 1
    assert calls[0][0] == "https://www.maderagarage.cl/api/mcp"
    assert calls[0][1]["params"]["arguments"] == {"page": 1, "limit": 100}
    assert calls[0][2] == 0.5
