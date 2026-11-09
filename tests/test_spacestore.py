"""Contrato de Space Store con filas públicas medidas el 2026-11-09."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from scrapers.base import CategoryRef
from scrapers.stores.shopify_family import NotAListingPage, parse_listing
from scrapers.stores.spacestore import SpacestoreAdapter


FIXTURE = Path(__file__).parent / "fixtures" / "spacestore_catalog.json"
CATEGORY = CategoryRef(slug="ropa-accesorios", store_key="calcetines", label="Calcetines")
NOW = datetime(2026, 11, 9, 14, 0, tzinfo=timezone.utc)


def _fixture():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def _parse(products, category=CATEGORY):
    return parse_listing(
        {"products": products}, store_slug=SpacestoreAdapter.slug,
        base_url=SpacestoreAdapter.base_url, category=category, scraped_at=NOW,
        non_brand_vendors=SpacestoreAdapter.non_brand_vendors,
        emitir_por_producto=SpacestoreAdapter.emitir_por_producto,
    )


def test_stock_precio_y_claimed_normal_con_casos_reales():
    fixture = _fixture()
    rows = _parse(fixture["calcetines"])
    by_id = {row.store_sku: row for row in rows}
    assert len(rows) == 5
    assert by_id["8398034337858"].in_stock is True  # talla agotada y otra disponible
    assert by_id["8409380126786"].price_effective == Decimal("18990")
    assert by_id["8409380126786"].in_stock is True  # $17.990 estaba agotado
    assert by_id["8410503610434"].price_effective == Decimal("25990")
    assert by_id["8410503610434"].price_normal == Decimal("33990")
    assert all(p.brand is None and p.gtin is None for p in rows)
    assert all(p.price_card is None and p.claimed_discount is None for p in rows)
    assert all("?variant=" not in p.url for p in rows)

    control = CategoryRef(slug="control-stock", store_key="funko-pop", label="Control")
    agotado = _parse([fixture["funko_oos_control"]], control)[0]
    assert agotado.store_sku == "8452447993922"
    assert agotado.in_stock is False  # PDP: botón Agotado deshabilitado
    assert agotado.price_effective == Decimal("48990")


@pytest.mark.asyncio
async def test_paginacion_y_filtro_de_taxonomia():
    products = _fixture()["calcetines"]

    class FakeHttp:
        def __init__(self):
            self.calls = []

        async def get_text(self, url, *, rps, headers):
            self.calls.append((url, rps, headers))
            return json.dumps({"products": products if "page=1" in url else []})

    http = FakeHttp()
    adapter = SpacestoreAdapter(http, [CATEGORY])
    rows = [p async for p in adapter.discover(CATEGORY)]
    assert len(rows) == 4  # un set sin prenda identificada queda fuera
    assert "8452754178114" not in {p.store_sku for p in rows}
    assert len(http.calls) == 2
    assert all("/collections/calcetines/products.json?limit=250" in url for url, _, _ in http.calls)
    assert all(rps == 0.5 and headers is None for _, rps, headers in http.calls)


@pytest.mark.asyncio
async def test_llave_invalida_y_primera_pagina_vacia_son_errores():
    class EmptyHttp:
        async def get_text(self, url, *, rps, headers):
            return '{"products": []}'

    adapter = SpacestoreAdapter(EmptyHttp(), [CATEGORY])
    with pytest.raises(NotAListingPage):
        _ = [p async for p in adapter.discover(CATEGORY)]

    other = CategoryRef(slug="ropa-accesorios", store_key="funko-pop", label="Funko")
    with pytest.raises(ValueError, match="taxonomía"):
        _ = [p async for p in adapter.discover(other)]
