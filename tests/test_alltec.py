"""Contrato de Alltec con tarjetas reales de SSD y tarjetas de video."""

import asyncio
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from scrapers.base import CategoryRef, CountingAdapter, StoreAdapter
from scrapers.stores.alltec import AlltecAdapter, NotAListingPage, parse_listing

FIXTURES = Path(__file__).parent / "fixtures"
AT = datetime(2026, 11, 11, tzinfo=timezone.utc)
PAGES = {
    "34-ssd": (FIXTURES / "alltec_ssd.html").read_text(),
    "63-amd": (FIXTURES / "alltec_amd.html").read_text(),
    "64-nvidia": (FIXTURES / "alltec_nvidia.html").read_text(),
}


def category(key):
    return CategoryRef(slug="tecno-componentes", store_key=key)


def test_tarjetas_reales_precio_stock_y_precio_tachado():
    expected = {
        "34-ssd": [("2437", Decimal(56_900), True, Decimal(69_900)), ("688", Decimal(39_900), False, None)],
        "63-amd": [("2258", Decimal(439_900), True, None), ("1780", Decimal(799_900), False, Decimal(1_449_900))],
        "64-nvidia": [("1702", Decimal(314_900), True, Decimal(579_900)), ("1824", Decimal(299_900), False, Decimal(450_000))],
    }
    for key, html in PAGES.items():
        products, total = parse_listing(html, category=category(key), scraped_at=AT)
        assert total == 2
        assert [(p.store_sku, p.price_effective, p.in_stock, p.price_normal) for p in products] == expected[key]
        assert all(p.gtin is None and p.url.startswith("https://www.alltec.cl/") for p in products)


def test_canario_exacto_y_una_sola_request_por_hoja():
    assert isinstance(AlltecAdapter.__new__(AlltecAdapter), StoreAdapter)
    assert isinstance(AlltecAdapter.__new__(AlltecAdapter), CountingAdapter)

    class Http:
        def __init__(self):
            self.urls = []

        async def get_text(self, url, *, rps):
            self.urls.append(url)
            assert rps == 0.5
            return PAGES[url.rsplit("/", 1)[-1]]

    async def run():
        http = Http()
        adapter = AlltecAdapter(http, [category(k) for k in PAGES])
        rows = [row async for row in adapter.discover(category("34-ssd"))]
        return rows, adapter.completeness(category("34-ssd")), http.urls

    rows, completeness, urls = asyncio.run(run())
    assert len(rows) == 2
    assert completeness == (2, 2)
    assert urls == ["https://www.alltec.cl/34-ssd"]


def test_respuesta_ajena_incompleta_duplicada_o_sin_stock_falla():
    html = PAGES["34-ssd"]
    with pytest.raises(NotAListingPage, match="ajena"):
        parse_listing(html, category=category("63-amd"), scraped_at=AT)
    with pytest.raises(NotAListingPage, match="hoja parcial"):
        parse_listing(html.replace("1 - 2 de 2", "1 - 2 de 3"), category=category("34-ssd"), scraped_at=AT)
    with pytest.raises(NotAListingPage, match="duplicado"):
        parse_listing(html.replace("/688-", "/2437-"), category=category("34-ssd"), scraped_at=AT)
    with pytest.raises(NotAListingPage, match="stock ambiguo"):
        parse_listing(html.replace("https://schema.org/OutOfStock", "https://schema.org/Unknown"), category=category("34-ssd"), scraped_at=AT)
