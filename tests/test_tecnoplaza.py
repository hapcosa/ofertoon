"""Fixture real del API de TecnoPlaza, 2026-11-10.

Fuente: https://tecnoplaza.cl/wp-json/wc/store/v1/products?per_page=100&page=1&category=58
Se conservaron dos audios y un presentador de la primera página; se podaron
los otros 97. El control agotado es sintético: el API no expuso ninguno hoy.
"""

import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path

from scrapers.base import CategoryRef
from scrapers.stores.tecnoplaza import TecnoPlazaAdapter
from scrapers.stores.woo_family import parse_listing


FIXTURE=Path(__file__).parent/'fixtures'/'tecnoplaza_audio.json'
CATEGORY=CategoryRef(slug='tecno-audio',store_key='58')


def test_tecnoplaza_real_payload_and_synthetic_stock_control():
    payload=json.loads(FIXTURE.read_text())
    products=parse_listing(payload,store_slug='tecnoplaza',category=CATEGORY,scraped_at=datetime(2026,11,10,tzinfo=timezone.utc))
    by_sku={p.store_sku:p for p in products}
    assert len(products)==3
    assert by_sku['630'].price_effective==155587
    assert by_sku['630'].in_stock is True
    assert by_sku['620'].name.startswith('KNS PRESENTADOR')
    payload[0]['is_in_stock']=False
    control=parse_listing(payload,store_slug='tecnoplaza',category=CATEGORY,scraped_at=datetime(2026,11,10,tzinfo=timezone.utc))
    assert {p.store_sku:p.in_stock for p in control}['630'] is False


def test_tecnoplaza_filters_only_presenters_and_finishes_pagination():
    class FakeHttp:
        async def get_text(self,url,*,rps):
            if '&page=1&' in url:
                return FIXTURE.read_text()
            assert '&page=2&' in url
            return '[]'

    async def run():
        adapter=TecnoPlazaAdapter(FakeHttp(),[CATEGORY])
        return [p async for p in adapter.discover(CATEGORY)]

    products=asyncio.run(run())
    assert {p.store_sku for p in products}=={'630','613'}
    assert all('presentador' not in p.name.casefold() for p in products)


def test_tecnoplaza_exact_category_key():
    adapter=TecnoPlazaAdapter(None,[CATEGORY])
    assert adapter.categories()==(CATEGORY,)
    assert adapter._page_url(CATEGORY,2)==(
        'https://tecnoplaza.cl/wp-json/wc/store/v1/products?per_page=100&page=2&category=58'
    )
