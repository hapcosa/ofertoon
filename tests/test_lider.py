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
from scrapers.http import BROWSER_USER_AGENT, FetchError
from catalog.identity import canonical_key
from catalog.normalize import normalize_gtin
from urllib.parse import urlsplit

from scrapers.stores.lider import (
    BASE_URL,
    HOST,
    INDEX_URL,
    PRODUCT_SITEMAP_RE,
    LiderAdapter,
    PROBE_KEY,
    _DiscoverySnapshot,
    _ProbeState,
    gtin_desde_sku,
    product_from_page,
    sitemap_locations,
)

PRODUCTS = json.loads((Path(__file__).parent / "fixtures" / "lider_products.json").read_text())
#: Fichas del host nuevo (`www.lider.cl`) y de los slugs nuevos. Ver su `_fixture`.
_WWW = json.loads((Path(__file__).parent / "fixtures" / "lider_www_fichas.json").read_text())
WWW = _WWW["fichas"]
SIN_PRODUCT = _WWW["sin_product"]
AMPLIACION = json.loads(
    (Path(__file__).parent / "fixtures" / "lider_ampliacion_20261123.json").read_text()
)["fichas"]
_OOS = json.loads(json.dumps(WWW[0]))
_OOS["product"]["offers"][0]["availability"] = "https://schema.org/OutOfStock"
_OOS["product"]["offers"][0].pop("price", None)
NOW = datetime(2026, 11, 9, tzinfo=timezone.utc)
ACEITES = CategoryRef("supermercado", "aceites-y-aderezos", "Supermercado")
ARROZ = CategoryRef("supermercado", "arroz-y-legumbres", "Supermercado")


def html_for(item: dict) -> str:
    return '<script type="application/ld+json">' + json.dumps(item["product"]) + "</script>"


class DiscoveryCacheStub:
    def __init__(self, snapshot=None):
        self.snapshot = snapshot
        self.saved = []

    async def load(self):
        return self.snapshot

    async def save(self, snapshot):
        self.snapshot = snapshot
        self.saved.append(snapshot)


@pytest.mark.asyncio
async def test_304_reutiliza_snapshot_sin_pedir_sitemaps():
    key = "aceites-y-condimentos"
    url = WWW[0]["source_url"]
    cache = DiscoveryCacheStub(_DiscoverySnapshot("Tue, 17 Nov 2026 10:00:00 GMT", {key: [url]}))

    class HttpStub:
        def __init__(self):
            self.calls = []

        async def get_with_headers(self, request_url, *, rps, headers):
            self.calls.append((request_url, headers))
            raise FetchError("HTTP 304", status_code=304)

    http = HttpStub()
    adapter = LiderAdapter(http, [CategoryRef("supermercado", key)], cache_state=cache)
    assert await adapter._load_urls() == {key: [url]}
    assert http.calls == [(INDEX_URL, {"If-Modified-Since": cache.snapshot.last_modified})]
    assert cache.saved == []


@pytest.mark.asyncio
@pytest.mark.parametrize("has_previous", [False, True], ids=["primera_vez", "indice_cambiado"])
async def test_200_recorre_y_reemplaza_snapshot_solo_al_completar(has_previous):
    key = "aceites-y-condimentos"
    old = "https://www.lider.cl/ip/aceites-y-condimentos/viejo/00780445400187"
    fresh = WWW[0]["source_url"]
    map_url = f"{BASE_URL}/productSitemap.xml"
    previous = _DiscoverySnapshot("Tue, 17 Nov 2026 10:00:00 GMT", {key: [old]}) if has_previous else None
    cache = DiscoveryCacheStub(previous)

    class HttpStub:
        def __init__(self):
            self.calls = []

        async def get_with_headers(self, request_url, *, rps, headers):
            self.calls.append((request_url, headers))
            return (
                f"<sitemapindex><sitemap><loc>{map_url}</loc></sitemap></sitemapindex>",
                {"Last-Modified": "Thu, 19 Nov 2026 10:00:00 GMT"},
            )

        async def get_text(self, request_url, *, rps):
            self.calls.append((request_url, None))
            return f"<urlset><url><loc>{fresh}</loc></url></urlset>"

    http = HttpStub()
    adapter = LiderAdapter(http, [CategoryRef("supermercado", key)], cache_state=cache)
    assert await adapter._load_urls() == {key: [fresh]}
    assert http.calls == [
        (INDEX_URL, {"If-Modified-Since": previous.last_modified} if previous else None),
        (map_url, None),
    ]
    assert cache.saved == [_DiscoverySnapshot("Thu, 19 Nov 2026 10:00:00 GMT", {key: [fresh]})]


@pytest.mark.asyncio
async def test_llave_nueva_fuerza_indice_incondicional():
    key = "cereales"
    fresh = next(x["source_url"] for x in AMPLIACION if "/ip/cereales/" in x["source_url"])
    map_url = f"{BASE_URL}/productSitemap.xml"
    cache = DiscoveryCacheStub(_DiscoverySnapshot("Tue, 17 Nov 2026 10:00:00 GMT", {
        "aceites-y-condimentos": [WWW[0]["source_url"]]
    }))

    class HttpStub:
        async def get_with_headers(self, request_url, *, rps, headers):
            assert request_url == INDEX_URL and headers is None
            return f"<sitemapindex><sitemap><loc>{map_url}</loc></sitemap></sitemapindex>", {}

        async def get_text(self, request_url, *, rps):
            assert request_url == map_url
            return f"<urlset><url><loc>{fresh}</loc></url></urlset>"

    adapter = LiderAdapter(HttpStub(), [CategoryRef("supermercado", key)], cache_state=cache)
    assert await adapter._load_urls() == {key: [fresh]}
    assert cache.snapshot.last_modified is None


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
    # Una ficha SIN bloque Product ya no levanta: se saltea. Ver
    # `test_una_ficha_sin_product_se_saltea_y_no_tira_la_llave`, que es donde
    # está el porqué con la medición.
    assert product_from_page("<html>error</html>", item["source_url"], ACEITES, NOW) is None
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
async def test_indice_sin_sitemaps_guarda_muestra_en_error():
    body = (
        "<sitemapindex><sitemap><loc>https://www.lider.cl/categorySitemap.xml"
        "</loc></sitemap></sitemapindex>"
    )

    class HttpStub:
        async def get_text(self, url, *, rps):
            assert url == INDEX_URL
            return body

    adapter = LiderAdapter(HttpStub(), [CategoryRef("supermercado", "aceites-y-condimentos")])
    with pytest.raises(ValueError, match="siteindex sin productSitemap") as caught:
        await adapter._load_urls()
    error = f"ValueError: {caught.value}"
    assert "status=200|206" in error
    assert f"bytes={len(body.encode('utf-8'))}" in error
    assert "categorySitemap" in error
    assert len(error) < 500


@pytest.mark.asyncio
async def test_sitemap_carga_una_vez_y_solo_las_llaves_elegidas():
    """Sobre el host y las llaves que Líder tiene de verdad desde el 13-nov.

    Este test traía `super.lider.cl` y las llaves `aceites-y-aderezos` y
    `arroz-y-legumbres`, y pasaba en verde mientras la tienda llevaba cinco días
    en cero: el host se movió a `www.lider.cl` y los slugs de categoría
    cambiaron. Ahora corre sobre `lider_www_fichas.json`, que son fichas reales
    del host nuevo con los slugs nuevos.
    """
    first, second = WWW[0], WWW[1]
    key_first = first["source_url"].split("/ip/")[1].split("/")[0]
    key_second = next(
        x for x in WWW if x["source_url"].split("/ip/")[1].split("/")[0] != key_first
    )
    key_second_slug = key_second["source_url"].split("/ip/")[1].split("/")[0]
    cat_a = CategoryRef("supermercado", key_first)
    cat_b = CategoryRef("supermercado", key_second_slug)

    map_url = "https://www.lider.cl/productSitemap.xml"
    index = (
        "<sitemapindex>"
        f"<sitemap><loc>{map_url}</loc></sitemap>"
        # Las dos entradas que el índice real trae y que NO son fichas.
        "<sitemap><loc>https://www.lider.cl/categorySitemap.xml</loc></sitemap>"
        "<sitemap><loc>https://www.lider.cl/browseshelfSitemap.xml</loc></sitemap>"
        "</sitemapindex>"
    )
    sitemap = "<urlset>" + "".join(
        f"<url><loc>{u}</loc></url>"
        for u in (
            first["source_url"],
            key_second["source_url"],
            first["source_url"],                      # repetido: no se duplica
            "https://www.lider.cl/ip/vinos/vino/00780445400187",   # llave ajena
            "https://super.lider.cl/ip/" + key_first + "/algo/00780445400188",  # host viejo
        )
    ) + "</urlset>"

    class HttpStub:
        def __init__(self):
            self.calls = []

        async def get_text(self, url, *, rps, headers=None):
            self.calls.append(url)
            if url.startswith("https://www.lider.cl/ip/"):
                # El UA identificable recibe /blocked también en el host nuevo:
                # medido 0/4 contra 4/4 del de navegador el 2026-11-17.
                assert headers == {"User-Agent": BROWSER_USER_AGENT}
            else:
                assert headers is None
            return {
                INDEX_URL: index,
                map_url: sitemap,
                first["source_url"]: html_for(first),
                key_second["source_url"]: html_for(key_second),
            }[url]

    http = HttpStub()
    adapter = LiderAdapter(http, [cat_a, cat_b])
    products = [p async for p in adapter.discover(cat_a)] + [
        p async for p in adapter.discover(cat_b)
    ]
    assert {p.store_sku for p in products} == {
        first["product"]["sku"],
        key_second["product"]["sku"],
    }
    # El índice y el sitemap se piden una sola vez para las dos llaves.
    assert http.calls.count(INDEX_URL) == 1
    assert http.calls.count(map_url) == 1
    # Y las dos entradas que no son productSitemap no se piden nunca.
    assert not [c for c in http.calls if "categorySitemap" in c or "browseshelf" in c]
    # La URL del host viejo se descarta: el filtro de netloc sigue vivo.
    assert not [c for c in http.calls if c.startswith("https://super.lider.cl/")]


@pytest.mark.asyncio
async def test_llaves_nuevas_usan_adaptador_generico_y_saltan_agotados():
    """Fichas Product reales del host actual: una con precio y una agotada por llave."""
    keys = {"pastas-y-salsas", "cereales"}
    assert {item["source_url"].split("/ip/")[1].split("/")[0] for item in AMPLIACION} == keys
    assert len(AMPLIACION) == 4
    map_url = f"{BASE_URL}/productSitemap.xml"
    index = f"<sitemapindex><sitemap><loc>{map_url}</loc></sitemap></sitemapindex>"
    sitemap = "<urlset>" + "".join(
        f'<url><loc>{item["source_url"]}</loc></url>' for item in AMPLIACION
    ) + "</urlset>"
    pages = {item["source_url"]: html_for(item) for item in AMPLIACION}

    class HttpStub:
        def __init__(self):
            self.calls = []

        async def get_text(self, url, *, rps, headers=None):
            self.calls.append(url)
            if url in pages:
                assert headers == {"User-Agent": BROWSER_USER_AGENT}
                return pages[url]
            assert headers is None
            return {INDEX_URL: index, map_url: sitemap}[url]

    http = HttpStub()
    categories = [CategoryRef("supermercado", key) for key in sorted(keys)]
    adapter = LiderAdapter(http, categories)
    found = []
    for category in categories:
        found.extend([item async for item in adapter.discover(category)])
    expected = {
        item["product"]["sku"]
        for item in AMPLIACION
        if item["product"]["offers"][0]["availability"].endswith("InStock")
    }
    assert {item.store_sku for item in found} == expected
    assert {item.category_path for item in found} == keys
    assert all(item.price_effective > 0 for item in found)
    assert http.calls.count(INDEX_URL) == http.calls.count(map_url) == 1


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


# -----------------------------------------------------------------------------
# La mudanza de host del 2026-11-13 y lo que dejó
# -----------------------------------------------------------------------------


def test_el_host_vive_en_un_solo_lugar():
    """El host se derivó de `BASE_URL` porque vivía en tres lugares.

    El 13-nov Líder movió sus sitemaps a `www.lider.cl` y la tienda quedó
    **cinco días en cero** (`siteindex sin productSitemap`, 4 llaves por pasada)
    porque el `fullmatch` exigía el host viejo. Había que cambiar tres cosas que
    tenían que coincidir: la URL base, ese `fullmatch` y el chequeo de `netloc`.
    Ahora las tres salen de una, y este test falla si alguien las desacopla.
    """
    assert HOST == urlsplit(BASE_URL).netloc
    assert INDEX_URL == f"{BASE_URL}/siteindex.xml"
    assert PRODUCT_SITEMAP_RE.fullmatch(f"{BASE_URL}/productSitemap.xml")
    assert PRODUCT_SITEMAP_RE.fullmatch(f"{BASE_URL}/productSitemap1031.xml")
    # Y no matchea lo que el índice real trae y no son fichas.
    assert not PRODUCT_SITEMAP_RE.fullmatch(f"{BASE_URL}/categorySitemap.xml")
    assert not PRODUCT_SITEMAP_RE.fullmatch(f"{BASE_URL}/browseshelfSitemap.xml")
    # El control: el host viejo ya no pasa por ninguna de las dos puertas.
    assert not PRODUCT_SITEMAP_RE.fullmatch("https://super.lider.cl/productSitemap.xml")
    assert HOST != "super.lider.cl"


def test_las_fichas_del_host_nuevo_parsean_con_el_parser_de_siempre():
    """La ficha se arma desde la URL del sitemap, así que no debería cambiar nada.

    Se verifica en vez de asumirlo: son las 8 fichas reales de `www.lider.cl` de
    las dos llaves nuevas, con el SKU de 14 caracteres y su EAN reconstruido.
    """
    assert len(WWW) == 8
    for item in WWW:
        category = CategoryRef("supermercado", item["source_url"].split("/ip/")[1].split("/")[0])
        raw = product_from_page(html_for(item), item["source_url"], category, NOW)
        assert raw is not None
        assert raw.store_slug == "lider"
        assert raw.store_sku == item["product"]["sku"]
        assert raw.url.startswith(f"{BASE_URL}/ip/")
        assert raw.price_effective > 0
        # El SKU de Líder son 14 caracteres y el GTIN sale reconstruido de ahí.
        assert len(raw.store_sku) == 14
        assert raw.gtin == gtin_desde_sku(raw.store_sku)
        assert raw.gtin != raw.store_sku
    assert {x["source_url"].split("/ip/")[1].split("/")[0] for x in WWW} == {
        "aceites-y-condimentos",
        "limpieza-de-ropa",
    }


def test_una_ficha_sin_product_se_saltea_y_no_tira_la_llave():
    """`ProductGroup` en vez de `Product`, y es intermitente.

    Medido el 2026-11-17 sobre las 26 URLs que el sitemap da para las dos
    llaves: 21 `Product`, 4 HTTP 404 y **1 `ProductGroup`**. Y esa ficha flipea:
    3 de 3 `ProductGroup`, después una vez `Product`, después 5 de 5
    `ProductGroup`. Con el `raise` que había antes, esa sola URL dejaría la llave
    en `failed` en ~9 de cada 10 pasadas y sin patrón — que es justo lo que pasó
    el 11-nov, 2 corridas perdidas por este mensaje.

    La red para el caso que sí importa —que Líder migre TODO a `ProductGroup`—
    no es el `raise`: es el canario, que compara los items de la llave contra su
    propia historia.
    """
    html = "".join(
        '<script type="application/ld+json">' + json.dumps(b) + "</script>"
        for b in SIN_PRODUCT["jsonld"]
    )
    tipos = [
        x.get("@type")
        for b in SIN_PRODUCT["jsonld"]
        for x in (b if isinstance(b, list) else [b])
        if isinstance(x, dict)
    ]
    assert "Product" not in tipos and "ProductGroup" in tipos, "el fixture perdió el control"

    category = CategoryRef("supermercado", "limpieza-de-ropa")
    assert product_from_page(html, SIN_PRODUCT["source_url"], category, NOW) is None

    # Y el control que separa las dos lecturas: una ficha que SÍ trae Product
    # pero con el precio roto sigue levantando. Saltear no es aflojar.
    roto = json.loads(json.dumps(WWW[0]))
    roto["product"]["offers"][0]["price"] = 100000001
    with pytest.raises(ValueError, match="fuera de rango"):
        product_from_page(html_for(roto), roto["source_url"], category, NOW)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("html", "expected"),
    [
        ("<script type='application/ld+json'>" + json.dumps(SIN_PRODUCT["jsonld"]) + "</script>", "jsonld=ProductGroup"),
        (html_for(_OOS), "jsonld=Product"),
    ],
    ids=["productgroup", "agotado"],
)
async def test_cero_guarda_diagnostico_acotado_en_error(html, expected):
    url = WWW[0]["source_url"]
    category = CategoryRef("supermercado", "aceites-y-condimentos")

    class HttpStub:
        async def get_text(self, requested, *, rps, headers):
            assert requested == url
            assert headers == {"User-Agent": BROWSER_USER_AGENT}
            return html

    adapter = LiderAdapter(HttpStub(), [category])
    adapter._urls = {category.store_key: [url]}
    with pytest.raises(ValueError, match="Líder cero") as caught:
        _ = [item async for item in adapter.discover(category)]
    error = f"ValueError: {caught.value}"
    assert "status=200|206" in error
    assert f"bytes={len(html.encode('utf-8'))}" in error
    assert expected in error
    assert len(error) < 500  # runner persiste solo los primeros 500 caracteres
    assert "x" * 200 not in error


@pytest.mark.asyncio
async def test_muro_200_intermitente_marca_partial_y_conserva_ficha_real():
    first, second = WWW[0], WWW[1]
    url_first, url_second = first["source_url"], second["source_url"]
    category = CategoryRef("supermercado", "aceites-y-condimentos")
    wall = "<html><title>Robot or human?</title><body>/blocked muro " + "x" * 2000 + "</body></html>"

    class HttpStub:
        async def get_text(self, requested, *, rps, headers):
            assert headers == {"User-Agent": BROWSER_USER_AGENT}
            return {url_first: html_for(first), url_second: wall}[requested]

    adapter = LiderAdapter(HttpStub(), [category])
    adapter._urls = {category.store_key: [url_first, url_second]}
    results = []
    with pytest.raises(ValueError, match="Líder muro") as caught:
        async for item in adapter.discover(category):
            results.append(item)
    assert len(results) == 1
    error = f"ValueError: {caught.value}"
    assert "ok=1" in error and "muro=1" in error
    assert "status=200|206" in error and "Robot or human?" in error
    assert f"bytes={len(wall.encode('utf-8'))}" in error
    assert len(error) < 500
    assert "x" * 200 not in error


@pytest.mark.asyncio
async def test_cero_por_404_guarda_status_y_cantidad():
    url = WWW[0]["source_url"]
    category = CategoryRef("supermercado", "aceites-y-condimentos")

    class HttpStub:
        async def get_text(self, requested, *, rps, headers):
            raise FetchError(f"{requested} -> HTTP 404", status_code=404)

    adapter = LiderAdapter(HttpStub(), [category])
    adapter._urls = {category.store_key: [url]}
    with pytest.raises(ValueError, match="404=1 sin_precio=0"):
        _ = [item async for item in adapter.discover(category)]


class ProbeMemory:
    def __init__(self, urls):
        self.state = _ProbeState(True, tuple(urls), 0)
        self.pauses = 0

    async def load(self):
        return self.state

    async def finish(self, urls, next_offset, signal):
        self.state = _ProbeState(
            not signal, () if signal else urls, 0 if signal else next_offset
        )

    async def pause_after_low_yield(self):
        self.pauses += 1
        self.state = _ProbeState(True, (), 0)


@pytest.mark.asyncio
async def test_sondeo_rotativo_solo_ficha_con_precio_restaura_llave():
    aceite = WWW[0]
    limpieza = next(x for x in WWW if "/ip/limpieza-de-ropa/" in x["source_url"])
    aceite_url = aceite["source_url"]
    limpieza_url = limpieza["source_url"]
    urls = [f"https://www.lider.cl/ip/{PROBE_KEY}/prueba/{i:014d}" for i in range(205)]
    urls[100] = limpieza_url
    wall = "<html><title>Robot or human?</title><body>/blocked</body></html>"
    anchor = CategoryRef("supermercado", "aceites-y-condimentos")
    target = CategoryRef("supermercado", PROBE_KEY)
    state = ProbeMemory(urls)

    class HttpStub:
        def __init__(self):
            self.calls = []

        async def get_text(self, url, *, rps, headers):
            self.calls.append(url)
            assert headers == {"User-Agent": BROWSER_USER_AGENT}
            if url == aceite_url:
                return html_for(aceite)
            if url == limpieza_url:
                return html_for(limpieza)
            if url == urls[0]:
                # HTTP 200 con JSON-LD pero sin Product pagable tampoco es señal.
                return "<script type='application/ld+json'>" + json.dumps(SIN_PRODUCT["jsonld"]) + "</script>"
            return wall

    first_http = HttpStub()
    first = LiderAdapter(first_http, [anchor], probe_state=state)
    first._urls = {anchor.store_key: [aceite_url], PROBE_KEY: urls}
    assert len([p async for p in first.discover(anchor)]) == 1
    assert state.state.paused and state.state.next_offset == 100
    assert first_http.calls[:100] == urls[:100]
    assert limpieza_url not in first_http.calls

    second_http = HttpStub()
    second = LiderAdapter(second_http, [anchor], probe_state=state)
    second._urls = {anchor.store_key: [aceite_url], PROBE_KEY: urls}
    assert len([p async for p in second.discover(anchor)]) == 1
    assert second_http.calls[:100] == urls[100:200]
    assert not state.state.paused  # La señal es Product + precio, no HTTP 200.

    # La fila activa entra solo al cargar targets de la siguiente pasada.
    full_http = HttpStub()
    full = LiderAdapter(full_http, [anchor, target], probe_state=state)
    full._urls = {anchor.store_key: [aceite_url], PROBE_KEY: urls}
    products = []
    with pytest.raises(ValueError, match="Líder muro"):
        async for product in full.discover(target):
            products.append(product)
    assert len(products) == 1
    assert full_http.calls == urls
    # 1 de 205 es 0,49%: el recorrido emite su ficha, pero no alcanza el piso,
    # así que vuelve al sondeo en vez de quedarse activo. Con el criterio viejo
    # (`not found`) acá se afirmaba `pauses == 0`, y es justo el bug que se
    # materializó en producción el 24-nov.
    assert state.pauses == 1


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "fichas, total, vuelve_a_pausar, caso",
    [
        (1, 1630, True, "el caso real del 24-nov en producción: ok=1 muro=1629, 0,06%"),
        (0, 1630, True, "cero, que ya pausaba antes y tiene que seguir pausando"),
        (81, 1630, True, "4,97%: justo debajo del piso"),
        (82, 1630, False, "5,03%: justo encima del piso, se queda activa"),
        (424, 1630, False, "26%, el rendimiento sostenido de aceites-y-condimentos"),
    ],
)
async def test_el_recorrido_completo_se_queda_activo_solo_si_rinde(
    fichas, total, vuelve_a_pausar, caso
):
    """El umbral de re-pausa es el rendimiento, no "¿encontró algo?".

    Nació de producción: el 2026-11-24 el sondeo reactivó `limpieza-de-ropa`
    bien, y el recorrido completo que siguió trajo **1 ficha de 1.630 URLs**.
    Con el criterio anterior (`not found`) la llave se quedaba activa y seguía
    pagando ~27 min por pasada por ese único ítem.
    """
    ficha = next(x for x in WWW if "/ip/limpieza-de-ropa/" in x["source_url"])
    urls = [f"https://www.lider.cl/ip/{PROBE_KEY}/p/{i:014d}" for i in range(total)]
    con_ficha = set(urls[:fichas])
    target = CategoryRef("supermercado", PROBE_KEY)
    state = ProbeMemory(urls)
    state.state = _ProbeState(False, (), 0)  # activa, como la dejó el sondeo

    def html_con_sku(url: str) -> str:
        # El adaptador exige que `product.sku` coincida con el SKU de la URL del
        # sitemap, así que la ficha se reetiqueta por URL en vez de repetir una
        # sola: si no, el recorrido muere con "SKU de ficha no coincide".
        producto = dict(ficha["product"], sku=url.rsplit("/", 1)[-1])
        return '<script type="application/ld+json">' + json.dumps(producto) + "</script>"

    class HttpStub:
        async def get_text(self, url, *, rps, headers):
            if url in con_ficha:
                return html_con_sku(url)
            # 404 en vez de muro: así la corrida no termina en "Líder muro" y
            # el test mide el umbral, no el camino de la excepción.
            raise FetchError("ausente", status_code=404)

    adapter = LiderAdapter(HttpStub(), [target], probe_state=state)
    adapter._urls = {PROBE_KEY: urls}

    emitidos = []
    try:
        async for product in adapter.discover(target):
            emitidos.append(product)
    except ValueError as exc:
        # Con cero fichas el recorrido cierra con el error de diagnóstico; con
        # una o más no levanta nada. Las dos ramas son válidas acá.
        assert fichas == 0 and "Líder cero" in str(exc)

    assert len(emitidos) == fichas, "las fichas que pasan se emiten igual"
    assert state.pauses == (1 if vuelve_a_pausar else 0), caso
    assert state.state.paused is vuelve_a_pausar, caso


@pytest.mark.asyncio
async def test_sondeo_sin_senal_rota_y_cero_completo_vuelve_a_pausar():
    aceite = WWW[0]
    aceite_url = aceite["source_url"]
    urls = [f"https://www.lider.cl/ip/{PROBE_KEY}/prueba/{i:014d}" for i in range(205)]
    wall = "<html><title>Robot or human?</title></html>"
    anchor = CategoryRef("supermercado", "aceites-y-condimentos")
    target = CategoryRef("supermercado", PROBE_KEY)
    state = ProbeMemory(urls)

    class HttpStub:
        def __init__(self):
            self.calls = []

        async def get_text(self, url, *, rps, headers):
            self.calls.append(url)
            return html_for(aceite) if url == aceite_url else wall

    for start, size in ((0, 100), (100, 100), (200, 5)):
        http = HttpStub()
        adapter = LiderAdapter(http, [anchor], probe_state=state)
        adapter._urls = {anchor.store_key: [aceite_url], PROBE_KEY: urls}
        assert len([p async for p in adapter.discover(anchor)]) == 1
        assert http.calls[:size] == urls[start:start + size]
        assert state.state.paused and state.state.next_offset == start + size

    # Si el recorrido entero vuelve a cero, reentra al modo sondeo.
    state.state = _ProbeState(False, (), 0)
    http = HttpStub()
    adapter = LiderAdapter(http, [anchor, target], probe_state=state)
    adapter._urls = {anchor.store_key: [aceite_url], PROBE_KEY: urls}
    with pytest.raises(ValueError, match="Líder muro"):
        _ = [p async for p in adapter.discover(target)]
    assert http.calls == urls
    assert state.state.paused and state.pauses == 1
