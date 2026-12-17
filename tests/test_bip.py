"""Contrato de BIP con cuatro páginas y dos fichas reales de notebooks."""

import asyncio
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from scrapers.base import CategoryRef, StoreAdapter
from scrapers.stores.bip import (
    BipAdapter,
    NotAListingPage,
    parse_listing,
    verify_price_condition,
)

FIXTURES = Path(__file__).parent / "fixtures"
PAGES = {
    page: (FIXTURES / f"bip_notebooks_page{page}.html").read_text()
    for page in range(1, 5)
}
AVAILABLE = (FIXTURES / "bip_notebooks_available_detail.html").read_text()
UNAVAILABLE = (FIXTURES / "bip_notebooks_unavailable_detail.html").read_text()
CATEGORY = CategoryRef(slug="tecno-notebooks", store_key="932")
AT = datetime(2026, 11, 11, tzinfo=timezone.utc)


def test_tarjetas_reales_y_paginacion():
    ids = set()
    for page, html in PAGES.items():
        products, next_url = parse_listing(
            html, category=CATEGORY, scraped_at=AT, page=page
        )
        assert len(products) == (20 if page < 4 else 6)
        assert next_url == (f"https://bip.cl/categoria/932/{page * 20}" if page < 4 else None)
        assert all(p.in_stock and p.price_condition == "Efectivo / Transferencia" for p in products)
        assert all(p.price_normal is None and p.gtin is None for p in products)
        assert not (ids & {p.store_sku for p in products})
        ids.update(p.store_sku for p in products)
    assert len(ids) == 66
    assert "36508" not in ids  # ficha agotada real, ausente del listado actual


def test_ficha_control_discrimina_medio_de_pago_y_agotado():
    verify_price_condition(AVAILABLE, Decimal(265_990))
    with pytest.raises(NotAListingPage, match="condición"):
        verify_price_condition(AVAILABLE, Decimal(274_990))
    with pytest.raises(NotAListingPage, match="condición"):
        verify_price_condition(UNAVAILABLE, Decimal(863_990))
    with pytest.raises(NotAListingPage, match="condición"):
        verify_price_condition(AVAILABLE.replace("Precio Efectivo / Transferencia", "Precio Tarjeta"), Decimal(265_990))


def test_stock_ambiguo_o_paginacion_repetida_fallan():
    with pytest.raises(NotAListingPage, match="precio/stock/nombre"):
        parse_listing(PAGES[1].replace(">Disponible<", ">Desconocido<", 1), category=CATEGORY, scraped_at=AT, page=1)
    changed = PAGES[1].replace(">Disponible<", ">Agotado<", 1)
    products, _ = parse_listing(changed, category=CATEGORY, scraped_at=AT, page=1)
    assert products[0].in_stock is False
    with pytest.raises(NotAListingPage, match="paginación"):
        parse_listing(PAGES[1].replace("/932/20", "/932/40"), category=CATEGORY, scraped_at=AT, page=1)
    with pytest.raises(NotAListingPage, match="ajena"):
        parse_listing(PAGES[1].replace("<title>Notebooks</title>", "<title>Accesorios</title>"), category=CATEGORY, scraped_at=AT, page=1)


def test_adapter_completo_usa_ficha_antes_de_emitir():
    assert isinstance(BipAdapter.__new__(BipAdapter), StoreAdapter)

    class Http:
        def __init__(self):
            self.urls = []

        async def get_text(self, url, *, rps):
            self.urls.append(url)
            assert rps == 0.5
            if "/categoria/932" in url:
                offset = 0 if url.endswith("/932") else int(url.rsplit("/", 1)[-1])
                return PAGES[offset // 20 + 1]
            return AVAILABLE

    async def run():
        http = Http()
        adapter = BipAdapter(http, [CATEGORY])
        rows = [row async for row in adapter.discover(CATEGORY)]
        return rows, http.urls

    rows, urls = asyncio.run(run())
    assert len(rows) == 66
    assert len(urls) == 5
    assert urls[1] == rows[0].url  # la ficha se verificó antes de continuar
    assert urls[-1] == "https://bip.cl/categoria/932/60"
