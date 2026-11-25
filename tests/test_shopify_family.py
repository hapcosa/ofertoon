"""Contract test de la familia Shopify contra un fixture real de Ferretería Prat.

El fixture es la respuesta de producción (2026-09-23) de
`/collections/herramientas-electricas/products.json?limit=250&page=1`, podada a 4
de los 250 productos y a los campos que el parser lee (`handle`, `title`,
`vendor`, la primera imagen y, por variante, `id`/`title`/`sku`/`price`/
`compare_at_price`/`available`).

Los 4 no son los primeros del archivo: se eligieron para cubrir los casos que
distinguen a esta familia —una variante **agotada**, un `vendor` que es la propia
tienda y un producto **sin** `compare_at_price`—. La página 1 tal cual venía los
escondía: de sus 250 variantes, 249 traían `compare_at_price` y las agotadas
aparecen mezcladas más abajo. Es el engaño de fixture que documenta
`PLAN_TIENDAS.md` §5.3.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from scrapers.base import CategoryRef
from scrapers.stores.shopify_family import (
    NotAListingPage,
    PratAdapter,
    parse_listing,
    parse_price,
)

FIXTURE = Path(__file__).parent / "fixtures" / "prat_collection_herramientas.json"
CATEGORY = CategoryRef(
    slug="ferre-herramientas",
    store_key="herramientas-electricas",
    label="Herramientas Eléctricas",
)
NOW = datetime(2026, 9, 23, 12, 0, tzinfo=timezone.utc)
BASE = "https://ferreteriaprat.cl"


@pytest.fixture(scope="module")
def productos():
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    return parse_listing(
        payload,
        store_slug="prat",
        base_url=BASE,
        category=CATEGORY,
        scraped_at=NOW,
        non_brand_vendors=PratAdapter.non_brand_vendors,
    )


def test_parsea_las_cuatro_variantes(productos):
    assert len(productos) == 4
    assert all(p.store_slug == "prat" for p in productos)
    assert all(p.category_path == "ferre-herramientas" for p in productos)


def test_precios_son_enteros_clp(productos):
    for p in productos:
        assert isinstance(p.price_effective, Decimal)
        assert p.price_effective == p.price_effective.to_integral_value()
    assert productos[0].price_effective == Decimal("95076")


def test_el_stock_no_es_ciego(productos):
    """El regalo de esta familia: `available` es stock real, no un True asumido."""
    agotado = [p for p in productos if not p.in_stock]
    assert len(agotado) == 1
    assert agotado[0].price_effective == Decimal("188838")


def test_compare_at_se_guarda_como_normal_declarado(productos):
    """Se persiste como evidencia; el detector no lo mira."""
    assert productos[0].price_normal == Decimal("105640")
    # El que no trae `compare_at_price` queda en None, no en 0 ni en el precio.
    sin_compare = [p for p in productos if p.price_normal is None]
    assert len(sin_compare) == 1
    assert sin_compare[0].brand == "Bosch"


def test_el_descuento_declarado_de_prat_es_un_margen_fijo(productos):
    """Justifica la regla 1 del dominio con el dato de la propia tienda.

    249 de los 250 productos de la página declaraban 10,0% exacto. Si alguna vez
    este test falla, es que Prat cambió de política de precios — no que el parser
    se rompió.
    """
    declarados = [
        (p.price_normal - p.price_effective) / p.price_normal
        for p in productos
        if p.price_normal is not None
    ]
    assert declarados, "el fixture tiene que traer al menos un compare_at_price"
    assert all(abs(d - Decimal("0.10")) < Decimal("0.005") for d in declarados)


def test_el_vendor_basura_no_se_toma_como_marca(productos):
    """`pratcl` es la propia tienda; una marca equivocada degrada el copy."""
    por_marca = {p.brand for p in productos}
    assert "Pratcl" not in por_marca
    assert None in por_marca
    assert "Einhell" in por_marca


def test_no_inventa_identidad(productos):
    """`products.json` no expone `barcode`: GTIN y modelo quedan vacíos."""
    assert all(p.gtin is None and p.model is None for p in productos)


def test_url_apunta_a_la_variante(productos):
    assert productos[0].url.startswith(f"{BASE}/products/")
    assert "?variant=" in productos[0].url


def test_store_sku_es_el_id_de_variante(productos):
    """No el `sku` del comerciante: ver la nota en `parse_listing`."""
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    ids = {str(v["id"]) for p in payload["products"] for v in p["variants"]}
    assert {p.store_sku for p in productos} == ids


@pytest.mark.parametrize(
    "crudo, esperado",
    [
        ("181990", Decimal("181990")),
        (181990, Decimal("181990")),
        ("  95076 ", Decimal("95076")),
        ("0", None),
        ("", None),
        (None, None),
        # El caso que justifica el parser propio: `parse_clp` devolvería 18199000.
        ("181990.00", None),
        ("1819,90", None),
        ("gratis", None),
    ],
)
def test_parse_price_rechaza_decimales(crudo, esperado):
    """Una tienda Shopify en otra moneda sirve `"189.90"`; multiplicar por 100 en
    silencio publicaría una oferta imposible."""
    assert parse_price(crudo) == esperado


def test_payload_sin_lista_products_es_error():
    with pytest.raises(NotAListingPage):
        parse_listing(
            {"errors": "nope"},
            store_slug="prat",
            base_url=BASE,
            category=CATEGORY,
            scraped_at=NOW,
        )


class _Http:
    """Cliente falso: devuelve el fixture en la página 1 y vacío después."""

    def __init__(self, paginas):
        self.paginas = paginas
        self.urls = []

    async def get_text(self, url, **kw):
        self.urls.append(url)
        return self.paginas[len(self.urls) - 1]


VACIA = json.dumps({"products": []})


@pytest.mark.asyncio
async def test_pagina_vacia_despues_de_la_1_es_fin_de_catalogo():
    http = _Http([FIXTURE.read_text(encoding="utf-8"), VACIA])
    productos = [p async for p in PratAdapter(http, []).discover(CATEGORY)]
    assert len(productos) == 4
    assert len(http.urls) == 2  # cortó en la vacía, no siguió hasta max_pages
    assert "limit=250&page=1" in http.urls[0]


@pytest.mark.asyncio
async def test_pagina_1_vacia_es_error_de_configuracion():
    """Shopify devuelve 200 `{"products": []}` también para un handle que no
    existe, así que la página 1 vacía no puede pasar como catálogo agotado."""
    http = _Http([VACIA])
    with pytest.raises(NotAListingPage):
        async for _ in PratAdapter(http, []).discover(CATEGORY):
            pass


# -----------------------------------------------------------------------------
# Prat bloquea por User-Agent, y lo hace con 429
# -----------------------------------------------------------------------------
# Verificado el 2026-10-01 aislando la variable, 4 intentos de cada uno contra la
# misma URL: con `DEFAULT_USER_AGENT` responde HTTP 429 las 4 veces, con
# `BROWSER_USER_AGENT` HTTP 200 las 4 veces. Los dos UA son idénticos salvo el
# sufijo `(+ofertascl-bot)`, así que lo que bloquea es ese token y no la tasa.
#
# El 429 es lo que hace esto caro: parece límite de tasa legítimo, y bajar
# `rate_limit_rps` —la reacción natural— no lo arregla nunca. Costó tres pasadas
# completas (30-sep 15:36 → 1-oct 15:37, 6 corridas, las dos categorías) en las
# que Prat no dejó una sola observación, justo cuando su reloj de MIN_DAYS había
# arrancado de cero con la llave nueva de la migración 22.


def test_prat_manda_user_agent_de_navegador():
    """Sin esto son 429 en todas las páginas. Mismo caso que Easy y Ferretek."""
    from scrapers.http import BROWSER_USER_AGENT

    assert PratAdapter._headers is not None
    assert PratAdapter._headers["User-Agent"] == BROWSER_USER_AGENT
    # Lo que la tienda bloquea es el token, no el UA entero.
    assert "ofertascl-bot" not in PratAdapter._headers["User-Agent"]


def test_la_familia_shopify_no_fuerza_ua_de_navegador_por_defecto():
    """Solo las tiendas que lo necesitan lo piden.

    El `DEFAULT_USER_AGENT` se identifica como bot a propósito; sacárselo a toda
    la familia porque una tienda lo bloquea sería perder esa honestidad en las
    que no hace falta.
    """
    from scrapers.stores.shopify_family import _ShopifyFamilyAdapter

    assert _ShopifyFamilyAdapter._headers is None


async def test_los_headers_del_adaptador_llegan_al_fetch(monkeypatch):
    """La cadena completa: si `_headers` no se pasa al `get_text`, el fix no sirve."""
    from scrapers.http import BROWSER_USER_AGENT

    vistos = []

    class FakeHttp:
        async def get_text(self, url, *, rps=None, headers=None):
            vistos.append(headers)
            return '{"products": []}'

    cat = CategoryRef(slug="ferre-jardin", store_key="jardin", label="Jardín")
    ad = PratAdapter(FakeHttp(), [cat])
    with pytest.raises(NotAListingPage):
        async for _ in ad.discover(cat):
            pass

    assert vistos == [{"User-Agent": BROWSER_USER_AGENT}]


# -----------------------------------------------------------------------------
# El centinela repdigit: acá SÍ hay casos reales, y son el bloqueo de
# `vetera`/`bpets` (2026-11-25)
# -----------------------------------------------------------------------------
#
# Medido el 2026-11-19: `vetera.cl` publica 2 productos en $9.999.999 y
# `bpets.cl` 12 en $1.111.111 (`research/2026-11-19/CENTINELA_REPDIGIT.md`). Las
# dos son Shopify y siguen sin conectar. En las 7 tiendas Shopify YA conectadas
# no hay un solo repdigit de 7+ dígitos en 60 días —medido el 2026-11-25; la
# única que llega a siete dígitos es Prat, con 263 observaciones y un máximo de
# $2.908.341— así que esto no corrige una pérdida observada: desbloquea las dos
# que faltan.
#
# El fixture del camino feliz es el de Prat (tienda conectada, una variante por
# producto); los valores del centinela son los dos reales.

LIPPI_FIXTURE = Path(__file__).parent / "fixtures" / "lippi_collection_poleras.json"


def _pagina_con_centinela(valor: str) -> str:
    """La página 1 de Prat con el TERCERO de sus cuatro productos envenenado.

    En el medio a propósito: con el centinela al final, "perdí el centinela" y
    "perdí la página" se ven igual.
    """
    texto = FIXTURE.read_text(encoding="utf-8")
    envenenado = texto.replace('"price": "301356"', f'"price": "{valor}"', 1)
    assert envenenado != texto, "el fixture cambió: revisar el precio que se sustituye"
    return envenenado


def _pagina_2() -> str:
    """Otra página de Prat con ids distintos.

    Los ids se corren a mano porque el adaptador corta la paginación cuando una
    página no aporta un `store_sku` nuevo: con el fixture repetido tal cual, el
    test pasaría sin haber probado que se siguió paginando.
    """
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    for producto in payload["products"]:
        producto["handle"] += "-p2"
        for variante in producto["variants"]:
            variante["id"] += 1
    return json.dumps(payload)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "valor, de_donde",
    [("9999999", "vetera.cl, 2 productos"), ("1111111", "bpets.cl, 12 productos")],
)
async def test_el_centinela_repdigit_no_se_lleva_el_resto_de_la_pagina(
    valor, de_donde, caplog
):
    http = _Http([_pagina_con_centinela(valor), _pagina_2(), VACIA])

    with caplog.at_level("WARNING"):
        productos = [p async for p in PratAdapter(http, []).discover(CATEGORY)]

    skus = [p.store_sku for p in productos]
    # 3 de la página 1 (el tercero es el centinela) + los 4 de la página 2.
    assert len(skus) == 3 + 4, de_donde
    assert "59518453186846" not in skus, "el centinela no se emite"
    # El producto POSTERIOR al centinela, en su misma página, sí sale.
    assert "60036142760222" in skus
    # Y la paginación siguió: página 1, página 2 y la vacía que cierra.
    assert len(http.urls) == 3
    assert "precio_centinela_repdigit" in caplog.text
    assert "sku=59518453186846" in caplog.text
    assert f"valor={valor}" in caplog.text


def test_con_emitir_por_producto_el_log_lleva_el_id_del_producto(caplog):
    """`store_sku` cambia de significado según la tienda, y el log tiene que
    seguirlo: con `emitir_por_producto` la llave es el id del PRODUCTO, así que
    logear el de la variante dejaría un sku que no existe en `listings`.

    Es también el caso de `vetera`, donde el centinela es el precio de todas las
    variantes del producto y no de una talla suelta.
    """
    payload = json.loads(LIPPI_FIXTURE.read_text(encoding="utf-8"))
    primero = payload["products"][0]
    for v in primero["variants"]:
        v["price"] = "9999999"

    with caplog.at_level("WARNING"):
        productos = parse_listing(
            payload,
            store_slug="lippi",
            base_url="https://lippi.cl",
            category=CATEGORY,
            scraped_at=NOW,
            emitir_por_producto=True,
        )

    # El producto envenenado desaparece; el otro del fixture sobrevive.
    assert [p.store_sku for p in productos] == ["10042817773889"]
    assert f"sku={primero['id']}" in caplog.text


def test_un_repdigit_de_6_digitos_sigue_siendo_un_precio():
    """Caso de control del piso de 7. Prat llega a $2.908.341 real, así que acá
    el falso positivo sería catálogo propio perdido, no teoría."""
    payload = json.loads(_pagina_con_centinela("999999"))
    productos = parse_listing(
        payload,
        store_slug="prat",
        base_url=BASE,
        category=CATEGORY,
        scraped_at=NOW,
        non_brand_vendors=PratAdapter.non_brand_vendors,
    )

    assert len(productos) == 4
    makita = next(p for p in productos if p.store_sku == "59518453186846")
    assert makita.price_effective == Decimal("999999")
