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
from catalog.identity import canonical_key
from catalog.normalize import normalize_gtin
from scrapers.stores.lider import (
    INDEX_URL,
    LiderAdapter,
    gtin_desde_sku,
    product_from_page,
    sitemap_locations,
)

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
        # Lo que el SKU de Líder esconde es el EAN sin su dígito de control. Que
        # `gtin` difiera del `store_sku` no es cosmético: es lo que evita que
        # `normalize_gtin` lo descarte por su guarda de "barcode == SKU interno".
        assert raw.gtin == gtin_desde_sku(raw.store_sku)
        assert raw.gtin != raw.store_sku
        assert normalize_gtin(raw.gtin, raw.store_sku) == raw.gtin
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


#: Los cuatro largos de núcleo que Líder tiene en producción, con un valor real
#: de cada uno (medidos el 2026-11-11 sobre sus 581 listings) y el EAN que le
#: corresponde. Los tres marcados están **probados contra Unimarc**, que publica
#: el código completo para el mismo producto; el de 11 no tiene contraparte y se
#: deriva del algoritmo.
EANS_RECONSTRUIDOS = [
    ("00780465534252", "7804655342521", 506, "Sal Winkler ajo pimienta — está en Unimarc"),
    ("00062773526054", "627735260549", 43, "Ravioli de calabaza, núcleo de 11"),
    ("00003077209094", "030772090947", 30, "Downy april fresh — UPC-A 0 30772 09094 7"),
    ("00000007809815", "78098152", 2, "Sal fina Lobos — está en Unimarc como 78098152"),
]


def test_reconstruye_el_ean_en_los_cuatro_largos_de_nucleo():
    for sku, esperado, _n, que_es in EANS_RECONSTRUIDOS:
        assert gtin_desde_sku(sku) == esperado, que_es
        # El valor reconstruido tiene que sobrevivir a `normalize_gtin`, que es
        # el único consumidor: un largo no estándar lo descartaría igual.
        assert normalize_gtin(esperado, sku) == esperado, que_es


def test_el_digito_de_control_es_el_que_valida_el_ean_de_otra_tienda():
    """Unimarc publica el EAN-13 completo; el nuestro tiene que ser ese mismo.

    Es el control que importa, porque es el único que ejercita el caso donde las
    dos lecturas difieren: con el dígito corrido en uno, el EAN existe igual
    pero identifica a otro producto (o a ninguno).
    """
    assert gtin_desde_sku("00780465534252") == "7804655342521"
    assert gtin_desde_sku("00780465534252") != "7804655342520"
    # Mutación: si la reconstrucción pierde el dígito de control o deja de
    # despojar los ceros, el valor vuelve a chocar con la guarda del SKU.
    for roto in ("780465534252", "00780465534252"):
        assert normalize_gtin(roto, "00780465534252") != "7804655342521"


def test_lider_y_unimarc_caen_en_la_misma_llave_canonica():
    """El punto del fix: el EAN reconstruido agrupa con la otra tienda.

    `7804655342521` es la sal Winkler Specia ajo pimienta, que Unimarc publica
    con el EAN completo. Antes del fix el lado Líder daba `None` y el listing
    quedaba sin `product_id`: 0 de 581.
    """
    lider = canonical_key(
        gtin=gtin_desde_sku("00780465534252"), brand="Winkler", model=None, sku="00780465534252"
    )
    unimarc = canonical_key(gtin="7804655342521", brand="Winkler", model=None, sku="98191")
    assert lider == unimarc == "gtin:7804655342521"


def test_la_guarda_del_sku_interno_sigue_viva():
    """Lo que se le saca a Líder es el motivo de disparar la guarda, no la guarda.

    Un `gtin_raw` que de verdad es el SKU interno de una tienda tiene que seguir
    dando `None` — es el caso de SP Digital, que pone `NA0000086755` en los dos
    campos. Sin este control, el test de arriba pasaría igual con la guarda
    borrada.
    """
    assert normalize_gtin("NA0000086755", sku="NA0000086755") is None
    assert canonical_key(gtin="NA0000086755", brand="Lenovo", model=None, sku="NA0000086755") is None
    # Y un numérico que coincide con el SKU tampoco pasa: es el caso que Líder
    # producía antes del fix.
    assert normalize_gtin("00780465534252", sku="00780465534252") is None


def test_no_inventa_un_ean_donde_no_hay_uno():
    """Los valores que no esconden un GTIN se dejan como están, no se rellenan.

    Un núcleo más corto que un EAN-8 es un código interno. Que devuelva `None`
    y no un barcode plausible es lo que impide fusionar dos productos distintos.
    """
    assert gtin_desde_sku("00000000000123") is None  # núcleo de 3
    assert gtin_desde_sku("00000000000000") is None  # todo ceros
    assert gtin_desde_sku("0000000078021") is None   # núcleo de 5
    assert gtin_desde_sku("NA0000086755") is None    # no es numérico
    # El borde lo pone el largo del resultado, no el del núcleo: 7 dígitos más
    # su control son un EAN-8 válido; 6 más su control no son ningún estándar.
    assert gtin_desde_sku("00000007802162") == "78021624"
    assert gtin_desde_sku("00000000780216") is None
