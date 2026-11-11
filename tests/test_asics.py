"""ASICS Ropas: fixture real de `C:/35/`, 10-nov-2026, 1 producto recortado.

La primera página se midió en dos barridos completos de 165 productos. El
fixture conserva el producto 5780 y sus seis tallas; se podaron los otros 49
productos de la página. Tiene una talla más barata agotada y otras comprables.
"""

import json
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

from scrapers.base import CategoryRef
from scrapers.stores.asics import AsicsAdapter
from scrapers.stores.vtex_family import parse_listing


FIXTURE = Path(__file__).parent / "fixtures" / "asics_ropa.json"
CATEGORY = CategoryRef(slug="deporte-vestuario", store_key="35")
NOW = datetime(2026, 11, 10, tzinfo=timezone.utc)


def _rows(payload):
    return parse_listing(payload, store_slug="asics", category=CATEGORY, scraped_at=NOW, por_item=True)


def test_asics_usa_una_serie_por_talla_y_stock_real():
    rows = _rows(json.loads(FIXTURE.read_text()))
    assert len(rows) == 6
    assert len({row.store_sku for row in rows}) == 6
    by_sku = {row.store_sku: row for row in rows}
    assert by_sku["53042"].price_effective == 20393
    assert by_sku["53042"].in_stock is False
    assert by_sku["53043"].price_effective == 23992
    assert by_sku["53043"].in_stock is True
    assert by_sku["53043"].url == "https://www.asics.cl/2011d244-800/p?skuId=53043"
    assert by_sku["53043"].gtin == "4571633310584"
    assert "talla: S" in by_sku["53043"].name


def test_precio_ausente_omite_solo_esa_talla():
    payload = deepcopy(json.loads(FIXTURE.read_text()))
    item = next(i for i in payload[0]["items"] if i["itemId"] == "53043")
    item["sellers"][0]["commertialOffer"]["Price"] = None
    rows = _rows(payload)
    assert len(rows) == 5
    assert "53043" not in {row.store_sku for row in rows}
    assert "53044" in {row.store_sku for row in rows}


def test_otros_vtex_conservan_modo_por_producto():
    payload = json.loads(FIXTURE.read_text())
    rows = parse_listing(payload, store_slug="nike", category=CATEGORY, scraped_at=NOW)
    assert len(rows) == 1
    assert rows[0].in_stock is True


def test_llave_y_url_exactas():
    adapter = AsicsAdapter(None, [CATEGORY])
    assert adapter.categories() == (CATEGORY,)
    assert adapter.emitir_por_item is True
    assert adapter._page_url(CATEGORY, 50) == (
        "https://www.asics.cl/api/catalog_system/pub/products/search"
        "?fq=C:/35/&_from=50&_to=99"
    )
