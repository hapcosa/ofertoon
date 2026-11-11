"""Contrato de Líder con JSON-LD real de 15 fichas /ip/ del 2026-11-09.

Fuente: las URLs `source_url` del fixture. Se podó el HTML de ~0,8 MB por
ficha y se conservó íntegro el bloque schema.org Product, incluidos seis
agotados sin precio. La lista de URLs del sitemap se representa en el test.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from scrapers.base import CategoryRef, StoreAdapter
from scrapers.http import BROWSER_USER_AGENT
from scrapers.stores.lider import INDEX_URL, LiderAdapter, product_from_page, sitemap_locations

PRODUCTS = json.loads((Path(__file__).parent / "fixtures" / "lider_products.json").read_text())
NOW = datetime(2026, 11, 9, tzinfo=timezone.utc)
ACEITES = CategoryRef("supermercado", "aceites-y-aderezos", "Supermercado")
ARROZ = CategoryRef("supermercado", "arroz-y-legumbres", "Supermercado")


def html_for(item: dict) -> str:
    return '<script type="application/ld+json">' + json.dumps(item["product"]) + "</script>"


def test_contrato_y_precios_reales():
    assert isinstance(LiderAdapter(None, [ACEITES]), StoreAdapter)
    assert len(PRODUCTS) == 15
    for item in PRODUCTS:
        category = CategoryRef("supermercado", item["source_url"].split("/ip/")[1].split("/")[0])
        raw = product_from_page(html_for(item), item["source_url"], category, NOW)
        offer = item["product"]["offers"][0]
        if offer["availability"].endswith("OutOfStock"):
            assert "price" not in offer
            assert raw is None
            continue
        assert raw is not None
        assert raw.store_slug == "lider"
        assert raw.store_sku == item["product"]["sku"]
        assert raw.gtin == raw.store_sku
        assert raw.price_effective == Decimal(offer["price"])
        assert raw.price_card is None
        assert raw.price_normal is None
        assert raw.in_stock


def test_ficha_invalida_falla_y_no_ingresa_precio_falso():
    item = PRODUCTS[0]
    with pytest.raises(ValueError, match="sin Product"):
        product_from_page("<html>error</html>", item["source_url"], ACEITES, NOW)
    altered = json.loads(json.dumps(item))
    altered["product"]["offers"][0]["price"] = 100000001
    with pytest.raises(ValueError, match="fuera de rango"):
        product_from_page(html_for(altered), item["source_url"], ACEITES, NOW)
    altered = json.loads(json.dumps(item))
    altered["product"]["sku"] = "otro"
    with pytest.raises(ValueError, match="no coincide"):
        product_from_page(html_for(altered), item["source_url"], ACEITES, NOW)


def test_sitemap_rechaza_respuesta_vacia():
    with pytest.raises(ValueError, match="sin URLs"):
        sitemap_locations("<urlset/>")


@pytest.mark.asyncio
async def test_sitemap_carga_una_vez_y_solo_las_llaves_elegidas():
    first, second = PRODUCTS[0], next(x for x in PRODUCTS if "/arroz-y-legumbres/" in x["source_url"] and x["product"]["offers"][0].get("price"))
    map_url = "https://super.lider.cl/productSitemap.xml"
    index = f"<sitemapindex><sitemap><loc>{map_url}</loc></sitemap></sitemapindex>"
    sitemap = "<urlset>" + "".join(
        f"<url><loc>{u}</loc></url>"
        for u in (first["source_url"], second["source_url"], first["source_url"], "https://super.lider.cl/ip/vinos/vino/00780445400187")
    ) + "</urlset>"

    class HttpStub:
        def __init__(self):
            self.calls = []

        async def get_text(self, url, *, rps, headers=None):
            self.calls.append(url)
            if url.startswith("https://super.lider.cl/ip/"):
                # El UA por defecto empezó a recibir /blocked con HTTP 200.
                assert headers == {"User-Agent": BROWSER_USER_AGENT}
            else:
                assert headers is None
            return {INDEX_URL: index, map_url: sitemap, first["source_url"]: html_for(first), second["source_url"]: html_for(second)}[url]

    http = HttpStub()
    adapter = LiderAdapter(http, [ACEITES, ARROZ])
    products = [p async for p in adapter.discover(ACEITES)] + [p async for p in adapter.discover(ARROZ)]
    assert {p.store_sku for p in products} == {first["product"]["sku"], second["product"]["sku"]}
    assert http.calls.count(INDEX_URL) == 1
    assert http.calls.count(map_url) == 1
    assert http.calls.count(first["source_url"]) == 1
