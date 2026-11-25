"""Contract tests de las dos tiendas de la vertical `mascotas`.

Los fixtures son respuestas de producción del **2026-11-09**, podadas a los
campos que cada parser lee:

- `dandipet_todos.json` — `/wp-json/wc/store/v1/products?per_page=100&page=1&category=20`,
  4 de 100 productos. ⚠️ **Tres salen de la página 1 y uno de la página 2**, y
  eso no es capricho: la página 1 de esa llave trae **0 de 100** productos con
  `sale_price < regular_price` contra el 12,8% del catálogo completo, así que un
  fixture recortado solo de ahí **dejaba `price_normal` sin ejercitar**. Es el
  tamiz de la página 1 de `PLAN_EXPANSION.md` §1, materializado.
- `petvet_all.json` — `/collections/all/products.json?limit=250`, 4 de 250
  productos, con `variants` podado a 2 y `images` a la primera.

Y los de las dos tiendas que se conectaron el **2026-11-25** (migración 80),
capturados ese día de `/collections/all/products.json?limit=250`:

- `vetera_all.json` — 4 de las 500 fichas que se pudieron leer: una con stock,
  **dos agotadas** y la del centinela `$9.999.999`. ⚠️ La del centinela
  (`VETPLUS SAMYLIN MEDIUM BREED TABS`) **no sale del listado**: está en la
  página 3, que el throttle de la tienda no dejó leer ese día
  (`research/2026-11-25/VETERA_BPETS_throttle.md`), así que se tomó de
  `/products/vetplus-samylin-medium-breed-tabs.json`. Ese endpoint **no trae
  `available`**, y la clave se omitió en vez de inventarla — el parser la lee
  como agotada, que es lo conservador y además da igual, porque el centinela se
  descarta antes de construir el producto.
- `bpets_all.json` — 4 de 500: una de tres variantes con tres precios y stock
  mezclado, una agotada con `compare_at > price`, la del centinela
  **$1.111.111** (`Coatex 60 Cápsulas`, VetPlus, `available: true`) y una ficha
  de **servicio veterinario en $0** (`Consulta Gatos Auxilia`, 9 variantes
  recortadas a 3) que existe para fijar que el cero se descarta.

Los dos incluyen **productos agotados** porque el camino feliz no ejercita la
guarda de stock (§Pasos 1.4), y esa guarda es justamente lo que estas dos
familias aportan y Paris/Falabella no tienen.

Toda la evidencia de las doce preguntas está en `INVESTIGACION_mascotas.md`.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from scrapers.base import MAX_PLAUSIBLE_CLP, CategoryRef
from scrapers.stores.shopify_family import BpetsAdapter, PetvetAdapter, VeteraAdapter
from scrapers.stores.shopify_family import parse_listing as parse_shopify
from scrapers.stores.woo_family import DandipetAdapter
from scrapers.stores.woo_family import parse_listing as parse_woo

FIXTURES = Path(__file__).parent / "fixtures"
NOW = datetime(2026, 11, 9, 12, 0, tzinfo=timezone.utc)
CAT = CategoryRef(slug="mascotas", store_key="20", label="todos los productos")
CAT_PETVET = CategoryRef(slug="mascotas", store_key="all", label="all")


# -----------------------------------------------------------------------------
# Dandi Pet (WooCommerce)
# -----------------------------------------------------------------------------


@pytest.fixture(scope="module")
def dandipet():
    payload = json.loads((FIXTURES / "dandipet_todos.json").read_text(encoding="utf-8"))
    return parse_woo(payload, store_slug="dandipet", category=CAT, scraped_at=NOW)


def test_dandipet_parsea_el_fixture(dandipet):
    assert len(dandipet) == 4
    assert all(p.store_slug == "dandipet" for p in dandipet)
    assert all(p.category_path == "mascotas" for p in dandipet)


def test_dandipet_el_stock_discrimina(dandipet):
    """La guarda que el camino feliz no ejercita.

    28,5% del catálogo está agotado (127 de 446), así que `is_in_stock` es señal
    y no un campo decorativo — a diferencia de Urban, que oculta lo agotado, y
    de Paris/Falabella, que inventan `in_stock=True`.
    """
    agotados = [p for p in dandipet if not p.in_stock]
    vivos = [p for p in dandipet if p.in_stock]
    assert agotados, "el fixture tiene que traer agotados o no prueba la guarda"
    assert vivos, "y vivos, o no hay caso de control"


def test_dandipet_precios_clp_enteros(dandipet):
    """Regla 3: nunca float para dinero. La Store API devuelve unidad mínima."""
    for p in dandipet:
        assert p.price_effective is None or int(p.price_effective) == p.price_effective
        assert p.price_effective is None or 0 < p.price_effective < MAX_PLAUSIBLE_CLP


def test_dandipet_trae_el_antes_cuando_existe(dandipet):
    """El producto de la página 2 es el único con `price_normal` > efectivo.

    Si este test falla con los cuatro en None, alguien recortó el fixture a la
    página 1 otra vez.
    """
    con_antes = [
        p for p in dandipet
        if p.price_normal and p.price_effective and p.price_normal > p.price_effective
    ]
    assert len(con_antes) == 1, "el fixture perdió el caso con descuento declarado"


def test_dandipet_no_aporta_gtin(dandipet):
    """Medido: ningún atributo de EAN en el catálogo completo.

    No es un defecto a arreglar — es la razón por la que esta tienda no alimenta
    el cross-store, y está afirmado acá para que un cambio silencioso se note.
    """
    assert all(not p.gtin for p in dandipet)


def test_dandipet_una_sola_llave():
    assert DandipetAdapter.slug == "dandipet"
    assert DandipetAdapter.base_url == "https://dandipet.cl"


# -----------------------------------------------------------------------------
# PetVet (Shopify)
# -----------------------------------------------------------------------------


@pytest.fixture(scope="module")
def petvet():
    payload = json.loads((FIXTURES / "petvet_all.json").read_text(encoding="utf-8"))
    return parse_shopify(
        payload,
        store_slug="petvet",
        base_url="https://petvet.cl",
        category=CAT_PETVET,
        scraped_at=NOW,
        emitir_por_producto=PetvetAdapter.emitir_por_producto,
    )


def test_petvet_parsea_el_fixture(petvet):
    assert petvet, "el fixture no produjo productos"
    assert all(p.store_slug == "petvet" for p in petvet)
    assert all(p.category_path == "mascotas" for p in petvet)


def test_petvet_el_stock_discrimina(petvet):
    """17,6% de variantes agotadas en el catálogo; el fixture trae una."""
    assert [p for p in petvet if not p.in_stock], "sin agotados no se prueba la guarda"
    assert [p for p in petvet if p.in_stock], "ni hay caso de control"


def test_petvet_emite_por_variante(petvet):
    """`emitir_por_producto` queda en False: 1,15 variantes por producto.

    Acá la variante es un formato real (el kilaje del saco), como en Prat. Si
    alguien lo cambia a True le cambia el `store_sku` a toda la tienda y le
    corta la serie — por eso está afirmado.
    """
    assert PetvetAdapter.emitir_por_producto is False
    assert len(petvet) >= 4


def test_petvet_sin_centinelas(petvet):
    """Máximo observado $140.680 sobre el catálogo completo.

    Importa porque sus dos vecinas de la vertical SÍ usan centinelas y **por
    debajo** de `MAX_PLAUSIBLE_CLP`: `bpets.cl` $1.111.111 y `vetera.cl`
    $9.999.999. Ver `INVESTIGACION_mascotas.md` §3.
    """
    for p in petvet:
        assert p.price_effective is None or p.price_effective < 1_000_000


def test_petvet_no_aporta_gtin(petvet):
    """0 de 2.759 variantes con `barcode`, como el resto de la familia."""
    assert all(not p.gtin for p in petvet)


# -----------------------------------------------------------------------------
# Vetera y B Pets (Shopify) — conectadas el 2026-11-25, migración 80
# -----------------------------------------------------------------------------

CAT_ALL = CategoryRef(slug="mascotas", store_key="all", label="all")
NOW_2511 = datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc)


def _parse_shopify(fixture: str, slug: str, base_url: str):
    payload = json.loads((FIXTURES / fixture).read_text(encoding="utf-8"))
    return parse_shopify(
        payload,
        store_slug=slug,
        base_url=base_url,
        category=CAT_ALL,
        scraped_at=NOW_2511,
    )


@pytest.fixture(scope="module")
def vetera():
    return _parse_shopify("vetera_all.json", "vetera", "https://vetera.cl")


@pytest.fixture(scope="module")
def bpets():
    return _parse_shopify("bpets_all.json", "bpets", "https://bpets.cl")


def test_vetera_parsea_el_fixture(vetera):
    """4 fichas, pero **3 productos**: el centinela no se emite."""
    assert len(vetera) == 3
    assert all(p.store_slug == "vetera" for p in vetera)
    assert all(p.category_path == "mascotas" for p in vetera)
    assert all(p.url.startswith("https://vetera.cl/products/") for p in vetera)


def test_vetera_filtra_su_centinela_real(vetera, caplog):
    """🔴 El caso que bloqueaba conectarla, con el dato de la propia tienda.

    `$9.999.999` en los tres VETPLUS SAMYLIN, medido el 2026-11-19 y confirmado
    el 2026-11-25 (el informe contaba dos; hoy el buscador de la tienda devuelve
    MEDIUM, SMALL y **LARGE**). Sin el filtro de `shopify_family` la excepción de
    `RawProduct` se llevaba la página entera.
    """
    assert all("SAMYLIN" not in p.name for p in vetera)
    assert all(p.price_effective < 1_000_000 for p in vetera)

    with caplog.at_level("WARNING"):
        _parse_shopify("vetera_all.json", "vetera", "https://vetera.cl")
    assert "precio_centinela_repdigit" in caplog.text
    assert "sku=50991511863602" in caplog.text


def test_vetera_el_stock_discrimina(vetera):
    """2,2% de agotados en el catálogo; el fixture trae dos y un caso de control."""
    assert [p for p in vetera if not p.in_stock]
    assert [p for p in vetera if p.in_stock]


def test_vetera_no_declara_descuentos(vetera):
    """0 de 500 variantes con `compare_at > price`, medido el 2026-11-25.

    Es la tienda más limpia de la vertical en esto —`petvet` declara "antes" en
    el 94,4% de su catálogo— y a la vez la que no sirve para fijar θ midiendo el
    descuento declarado, porque no declara ninguno.
    """
    assert all(p.price_normal is None for p in vetera)


def test_vetera_sin_imagen_igual_se_emite(vetera):
    """26% de su catálogo no tiene imagen (132 de 500). Degrada el copy, no la
    señal: una ficha sin foto sigue siendo una serie de precios válida."""
    assert [p for p in vetera if p.image_url is None]


def test_bpets_parsea_el_fixture(bpets):
    """8 variantes en 4 fichas → 4 filas: 3 de la multi-variante y 1 de la
    agotada. El centinela y las tres variantes en $0 quedan afuera."""
    assert len(bpets) == 4
    assert all(p.store_slug == "bpets" for p in bpets)
    assert all(p.category_path == "mascotas" for p in bpets)


def test_bpets_filtra_su_centinela_real(bpets, caplog):
    """🔴 `$1.111.111` en `Coatex 60 Cápsulas`, VetPlus, y `available: true`.

    El `compare_at_price` de esa misma variante es **$24.750**, o sea el precio
    de verdad: el centinela no es un producto caro, es "consultá precio" escrito
    en el campo del precio. Si entrara, la baseline de ese SKU quedaría
    envenenada para siempre (regla 4).
    """
    assert all("Coatex" not in p.name for p in bpets)

    with caplog.at_level("WARNING"):
        _parse_shopify("bpets_all.json", "bpets", "https://bpets.cl")
    assert "precio_centinela_repdigit" in caplog.text
    assert "valor=1111111" in caplog.text


def test_bpets_emite_por_variante(bpets):
    """`emitir_por_producto` queda en False, y acá está medido: de sus 74
    productos multi-variante, **44 (59%) tienen precios distintos entre
    variantes**. O sea la variante es un formato real (el kilaje del saco), como
    en Prat y PetVet, y no el talle de Lippi.
    """
    assert BpetsAdapter.emitir_por_producto is False
    bolsas = [p for p in bpets if p.name.startswith("Bio Bolsas")]
    assert len(bolsas) == 3, "las tres variantes tienen que emitir tres filas"
    assert len({p.price_effective for p in bolsas}) == 3
    # El nombre lleva el formato, que es lo que distingue a las tres filas.
    assert any("4 unidades" in p.name for p in bolsas)


def test_bpets_el_servicio_en_cero_no_entra(bpets):
    """Vende consultas y exámenes veterinarios, y los de precio $0 se descartan.

    No es cosmético: `Examenes Perros Auxilia` tiene **86 variantes** en $0 y su
    par felino otras 86. Entre las 9 fichas "Auxilia" suman **227 variantes**, y
    sin la guarda del cero serían 227 series idénticas de servicios sin precio
    publicado.
    """
    assert all("Consulta" not in p.name for p in bpets)


def test_bpets_el_stock_discrimina(bpets):
    """43,2% de variantes agotadas (488 de 1.129), medido el 2026-11-25."""
    assert [p for p in bpets if not p.in_stock]
    assert [p for p in bpets if p.in_stock]


def test_bpets_guarda_el_antes_declarado(bpets):
    """50% de sus variantes traen `compare_at > price` (560 de 1.129). Se
    persiste como evidencia y no alimenta el descuento (regla 1)."""
    assert [p for p in bpets if p.price_normal is not None]


def test_ninguna_de_las_dos_aporta_gtin(vetera, bpets):
    """0 de 1.629 variantes con `barcode` en el listado de las dos.

    ⚠️ Hallazgo del 2026-11-25 que vale para la familia entera: el endpoint de
    **ficha** (`/products/<handle>.json`) SÍ trae `barcode` —el del Samylin es
    `5031812507062`— pero cuesta un request por producto, así que no es una
    fuente de identidad viable. Lo que el adaptador lee es el listado, y ahí no
    está.
    """
    assert all(not p.gtin for p in vetera + bpets)


def test_las_dos_van_a_la_llave_all_con_el_throttle_declarado():
    """La configuración que la medición del 2026-11-25 obliga.

    `rate_limit_rps = 0.5` (el default de la familia) da **HTTP 429 con
    `Retry-After: 60`** en la segunda página consecutiva de las dos tiendas, y
    el backoff del cliente (1+2+4 s) no le gana: la llave muere con `agotados 3
    reintentos`. Una página por minuto es exactamente lo que la tienda pide.

    ⚠️ **`skip_retry_on_429` queda apagado a propósito**, aunque la medición lo
    pida: prenderlo es decisión del dueño y hay un test que lo fija
    (`test_solo_lippi_lo_tiene_prendido`). Este assert lo deja explícito para
    que, si alguien lo prende, sea porque lo decidió y no de rebote.
    """
    for cls, host in ((VeteraAdapter, "https://vetera.cl"), (BpetsAdapter, "https://bpets.cl")):
        assert cls.base_url == host
        assert cls.rate_limit_rps == 1 / 60, "una página por minuto"
        assert cls.skip_retry_on_429 is False, "prenderlo es del dueño"
        # `BROWSER_HEADERS` da 403 en las dos: no se les pone `_headers`, igual
        # que a PetVet y al revés que a Prat.
        assert cls._headers is None
