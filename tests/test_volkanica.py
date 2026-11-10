"""Fixture real de Volkanica, 2026-11-10.

Fuente: https://www.volkanica.cl/collections/vestuario/products.json?limit=250&page=1
Se conservaron tres productos completos: uno con stock, uno totalmente
agotado y uno con precios distintos entre tallas; se podaron los otros 247.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

from scrapers.base import CategoryRef
from scrapers.stores.shopify_family import parse_listing
from scrapers.stores.volkanica import VolkanicaAdapter


FIXTURE = Path(__file__).parent / "fixtures" / "volkanica_vestuario.json"
CATEGORY = CategoryRef(slug="deporte-vestuario", store_key="vestuario")


def _products():
    return parse_listing(
        json.loads(FIXTURE.read_text()),
        store_slug="volkanica",
        base_url="https://www.volkanica.cl",
        category=CATEGORY,
        scraped_at=datetime(2026, 11, 10, tzinfo=timezone.utc),
        emitir_por_producto=VolkanicaAdapter.emitir_por_producto,
    )


def test_volkanica_real_stock_and_variant_identity():
    products = _products()
    assert len(products) == 10
    assert len({p.store_sku for p in products}) == 10
    by_sku = {p.store_sku: p for p in products}
    assert by_sku["68856743690483"].in_stock is True
    assert by_sku["48432983539955"].in_stock is False
    assert by_sku["48432983572723"].in_stock is False
    assert by_sku["48432983605491"].in_stock is False
    assert by_sku["68856743690483"].url.endswith("?variant=68856743690483")
    assert "Green / S" in by_sku["68856743690483"].name


def test_volkanica_price_is_of_exact_size():
    by_sku = {p.store_sku: p for p in _products()}
    assert by_sku["49954171388147"].price_effective == 487200
    assert by_sku["49954171453683"].price_effective == 609000
    assert by_sku["49954171388147"].in_stock is True
    assert by_sku["49954171453683"].in_stock is False


def test_volkanica_navigation_key_and_granularity():
    adapter = VolkanicaAdapter(None, [CATEGORY])
    assert adapter.categories() == (CATEGORY,)
    assert adapter.emitir_por_producto is False
    assert adapter._page_url(CATEGORY, 2) == (
        "https://www.volkanica.cl/collections/vestuario/products.json?limit=250&page=2"
    )
