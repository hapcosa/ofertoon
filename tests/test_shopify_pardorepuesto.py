"""Contrato de Pardo Repuesto sobre dos productos reales del catálogo `all`.

Fixture: `tests/fixtures/pardorepuesto_all.json`, consultado el 2026-11-11 en
`/collections/all/products.json?limit=250&page=1`; se conservan un producto
disponible y otro agotado, y solo los campos que lee `shopify_family`.
"""
from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

import pytest

from scrapers.base import CategoryRef
from scrapers.stores.shopify_family import PardoRepuestoAdapter


FIXTURE = Path(__file__).parent / "fixtures" / "pardorepuesto_all.json"
CATEGORY = CategoryRef(slug="auto-repuestos", store_key="all", label="Auto repuestos")


class FakeHttp:
    def __init__(self) -> None:
        self.calls: list[tuple[str, float | None, dict | None]] = []

    async def get_text(self, url: str, *, rps=None, headers=None) -> str:
        self.calls.append((url, rps, headers))
        return FIXTURE.read_text() if len(self.calls) == 1 else json.dumps({"products": []})


@pytest.mark.asyncio
async def test_pardo_emite_una_serie_por_repuesto_con_precio_y_stock_reales():
    http = FakeHttp()
    products = [p async for p in PardoRepuestoAdapter(http, [CATEGORY]).discover(CATEGORY)]
    assert len(products) == 2
    by_sku = {p.store_sku: p for p in products}

    oil = by_sku["47449958252715"]
    assert oil.name == "ACEITE 5W-30 TOTAL QUARTZ"
    assert oil.price_effective == Decimal("75894")
    assert oil.price_normal == Decimal("89287")
    assert oil.in_stock is True
    assert oil.brand is None  # `Generico` es placeholder, no marca.
    assert oil.gtin is None
    assert oil.url == (
        "https://pardorepuesto.cl/products/aceite-5w-30-total-quartz"
        "?variant=47449958252715"
    )

    shock = by_sku["48327287308459"]
    assert shock.price_effective == Decimal("48293")
    assert shock.price_normal is None  # La fuente publica compare_at_price="0".
    assert shock.in_stock is False
    assert shock.brand is None  # El nombre de la tienda tampoco es marca.
    assert shock.gtin is None
    assert shock.category_path == "auto-repuestos"

    assert http.calls == [
        ("https://pardorepuesto.cl/collections/all/products.json?limit=250&page=1", 0.5, None),
        ("https://pardorepuesto.cl/collections/all/products.json?limit=250&page=2", 0.5, None),
    ]
