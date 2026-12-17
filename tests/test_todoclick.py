"""Contrato de Todoclick con tarjetas reales de la hoja de notebooks."""

import asyncio
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from scrapers.base import CategoryRef, CountingAdapter, StoreAdapter
from scrapers.stores.todoclick import (
    NotAListingPage,
    TodoclickAdapter,
    parse_listing,
)

FIXTURES = Path(__file__).parent / "fixtures"
PAGE3 = (FIXTURES / "todoclick_notebooks_page3.html").read_text()
SENTINEL = (FIXTURES / "todoclick_notebooks_sentinel_page6.html").read_text()
CATEGORY = CategoryRef(slug="tecno-notebooks", store_key="notebooks-483")
AT = datetime(2026, 11, 11, tzinfo=timezone.utc)


def test_tarjetas_reales_con_stock_y_agotado():
    products, window, ids = parse_listing(PAGE3, category=CATEGORY, scraped_at=AT)
    assert window == (81, 120, 741)
    assert ids == ["9567", "10984"]
    assert [(p.store_sku, p.price_effective, p.in_stock) for p in products] == [
        ("9567", Decimal(1_456_990), True),
        ("10984", Decimal(669_990), False),
    ]
    assert products[1].price_normal == Decimal(699_990)
    assert products[0].url.startswith("https://todoclick.cl/notebooks/")
    assert products[0].gtin is None


def test_centinela_real_se_cuenta_pero_no_entra_a_la_baseline():
    products, window, ids = parse_listing(SENTINEL, category=CATEGORY, scraped_at=AT)
    assert window == (201, 240, 741)
    assert ids == ["9224"]
    assert products == []


def test_precio_repetido_anomalo_avisa_aunque_cambie_el_valor(caplog):
    # Tres SKUs agotados de la tarjeta real, con un valor nuevo: el filtro
    # exacto no los excluye, pero el patrón debe quedar visible en el log.
    card = SENTINEL.split('<div class="js-product-miniature"', 1)[1]
    card = '<div class="js-product-miniature"' + card
    changed = card.replace('21.539.990', '20.539.990')
    cards = ''.join(changed.replace('9224', sku) for sku in ('9224', '9223', '9216'))
    active_card = PAGE3.split('<div class="js-product-miniature"', 1)[1]
    active_card = '<div class="js-product-miniature"' + active_card.split('<div class="js-product-miniature"', 1)[0]
    html = (
        '<body class="category-id-483"><h1>Notebooks</h1>'
        '<div id="js-product-list-top">Mostrando 1-4 de 4 artículo(s)</div>'
        + active_card + cards
    )

    class Http:
        async def get_text(self, url, *, rps):
            return html

    async def run():
        adapter = TodoclickAdapter(Http(), [CATEGORY])
        return [row async for row in adapter.discover(CATEGORY)]

    rows = asyncio.run(run())
    assert len(rows) == 4
    assert len([row for row in rows if row.price_effective == Decimal(20_539_990)]) == 3
    assert "centinela_posible store=todoclick precio=20539990 n_skus=3" in caplog.text


def test_canario_exacto_y_fin_sin_pagina_vacia():
    assert isinstance(TodoclickAdapter.__new__(TodoclickAdapter), StoreAdapter)
    assert isinstance(TodoclickAdapter.__new__(TodoclickAdapter), CountingAdapter)
    html = PAGE3.replace("81-120 de 741", "1-2 de 2")

    class Http:
        def __init__(self):
            self.urls = []

        async def get_text(self, url, *, rps):
            self.urls.append(url)
            assert rps == 0.5
            return html

    async def run():
        http = Http()
        adapter = TodoclickAdapter(http, [CATEGORY])
        rows = [row async for row in adapter.discover(CATEGORY)]
        return rows, adapter.completeness(CATEGORY), http.urls

    rows, completeness, urls = asyncio.run(run())
    assert len(rows) == 2
    assert completeness == (2, 2)
    assert urls == ["https://todoclick.cl/notebooks-483?page=1"]


def test_pagina_incompleta_y_repetida_no_pasan_como_ok():
    class Http:
        def __init__(self, html):
            self.html = html

        async def get_text(self, url, *, rps):
            return self.html

    async def run(html):
        adapter = TodoclickAdapter(Http(html), [CATEGORY])
        return [row async for row in adapter.discover(CATEGORY)]

    with pytest.raises(NotAListingPage, match="incompleta"):
        asyncio.run(run(PAGE3.replace("81-120 de 741", "1-3 de 3")))
    with pytest.raises(NotAListingPage, match="incompleta o repetida"):
        asyncio.run(run(PAGE3.replace("81-120 de 741", "1-2 de 4")))


def test_categoria_equivocada_y_stock_ambiguo_fallan():
    with pytest.raises(NotAListingPage, match="ajena"):
        parse_listing(PAGE3.replace("category-id-483", "category-id-477"), category=CATEGORY, scraped_at=AT)
    with pytest.raises(NotAListingPage, match="stock ambiguo"):
        parse_listing(PAGE3.replace('out-of-stock">Agotado', '">Agotado'), category=CATEGORY, scraped_at=AT)
