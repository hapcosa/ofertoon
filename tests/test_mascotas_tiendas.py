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
from scrapers.stores.shopify_family import PetvetAdapter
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
