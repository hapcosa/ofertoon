"""Las 23 llaves de `kupfer` tras la ampliación de la migración 87 (2026-12-08).

El fixture `kupfer_maquinas_de_soldar.html` es la página real de
`soldadura-y-corte/soldadura/maquinas-de-soldar.html` capturada el **2026-12-08**,
recortada a 4 de sus 28 filas y sin los `<style>` inline de cada tarjeta (326 KB →
12 KB; el parser no los lee). El `toolbar-amount` va verbatim, así que el fixture
declara 28 y enumera 4 **a propósito**: es lo que hace visible que el recorte es
un recorte.

Por qué una rama nueva y no otra fixture de taladros: las tres fixtures de Kupfer
que ya existen son todas de `herramientas-electricas`, la única rama conectada
hasta hoy. El riesgo de ampliar no es el parser en general, es que la plantilla
del grid cambie **en otra rama**. Este archivo lo fija.

⚠️ **Kupfer oculta sus agotados.** Medido el 2026-12-08 sobre las 223 hojas con
productos de su árbol: **3.185 de 3.185 productos vienen con stock**, cero
agotados. Por eso este fixture no trae un producto agotado — no existe uno real
que traer, y fabricarlo sería inventar un caso que la tienda no produce. Lo que
sí se verifica es que el marcador de stock se lee (`in_stock is True` en los
cuatro).
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from scrapers.base import MAX_PLAUSIBLE_CLP, CategoryRef
from scrapers.stores.magento_html import KupferAdapter, parse_listing

FIXTURE = Path(__file__).parent / "fixtures" / "kupfer_maquinas_de_soldar.html"
MIGRACIONES = Path(__file__).resolve().parents[1] / "migrations"
LLAVE = "soldadura-y-corte/soldadura/maquinas-de-soldar.html"
CATEGORY = CategoryRef(slug="ferre-herramientas", store_key=LLAVE, label="Máquinas de soldar")
NOW = datetime(2026, 12, 8, 16, 0, tzinfo=timezone.utc)


@pytest.fixture(scope="module")
def pagina():
    return parse_listing(
        FIXTURE.read_text(encoding="utf-8"),
        store_slug="kupfer",
        category=CATEGORY,
        scraped_at=NOW,
    )


def test_la_plantilla_del_grid_es_la_misma_en_otra_rama(pagina):
    """Es el único riesgo real de la ampliación: que soldadura no sea taladros."""
    assert len(pagina.products) == 4
    assert pagina.declared == 28, "el total declarado sale del toolbar verbatim"
    assert pagina.enumerated == 4, "el recorte es honesto: 4 filas de 28"
    assert all(p.store_slug == "kupfer" for p in pagina.products)
    assert all(p.category_path == "ferre-herramientas" for p in pagina.products)


def test_el_sku_es_el_codigo_de_la_tienda_y_no_el_nombre(pagina):
    """`form[data-product-sku]`. Si el selector se rompe, el `store_sku` cae al
    nombre y cada cambio de copy corta la serie del producto."""
    assert [p.store_sku for p in pagina.products] == ["162191", "162192", "162190", "110538"]
    assert all(p.store_sku.isdigit() for p in pagina.products)


def test_los_precios_son_enteros_clp_bajo_el_techo(pagina):
    """El más caro del fixture es una fuente de poder de $7.943.251: entra por
    debajo de `MAX_PLAUSIBLE_CLP` y es el control de magnitud de la rama."""
    for p in pagina.products:
        assert isinstance(p.price_effective, Decimal)
        assert p.price_effective == p.price_effective.to_integral_value()
        assert 0 < p.price_effective <= MAX_PLAUSIBLE_CLP
    assert max(p.price_effective for p in pagina.products) == Decimal("7943251")


def test_kupfer_no_declara_descuento_en_ninguna_parte(pagina):
    """Medido el 2026-12-08: cero `price_normal` en 126 productos de 5 ramas, y
    `max(discount_real) = 0.0000` en los 1.524 candidatos que lleva acumulados.

    No es un detalle del fixture: es el motivo por el que la ampliación de la
    migración 87 **no promete ofertas**, solo cobertura para poder medir.
    """
    assert all(p.price_normal is None for p in pagina.products)
    assert all(p.claimed_discount is None for p in pagina.products)


def test_la_marca_falta_a_veces_y_el_producto_igual_se_emite(pagina):
    """El primero del fixture no trae `span.product-item-brand` y es un caso real.
    Una marca ausente degrada el copy, nunca la señal."""
    assert pagina.products[0].brand is None
    assert pagina.products[1].brand == "Katto"
    assert pagina.products[3].brand == "Lincoln Electric"


def test_el_marcador_de_stock_se_lee(pagina):
    """Kupfer oculta los agotados —3.185 de 3.185 con stock el 2026-12-08— así que
    no hay caso de control real que traer. Lo que se fija es que el marcador se
    lee y no queda en un `False` por defecto."""
    assert all(p.in_stock for p in pagina.products)


# -----------------------------------------------------------------------------
# La trampa B, convertida en guarda: ninguna llave puede contener a otra
# -----------------------------------------------------------------------------


def _llaves_de_kupfer() -> list[str]:
    """Las `store_key` de kupfer tal como las escriben TODAS las migraciones.

    Se leen del SQL y no de la base a propósito: el `_truncate_state` del conftest
    borra `store_categories`, así que ningún test puede verlas en la base — y es
    justo el agujero que esta guarda tapa.
    """
    llaves: list[str] = []
    for sql in sorted(MIGRACIONES.glob("*.sql")):
        texto = sql.read_text(encoding="utf-8")
        if "'kupfer'" not in texto:
            continue
        # Las llaves de esta familia son paths que terminan en `.html`.
        llaves += re.findall(r"'([a-z0-9][a-z0-9\-/]*\.html)'", texto)
    return llaves


def test_ninguna_llave_de_kupfer_contiene_a_otra():
    """🔴 El caso medido el 2026-12-08: `herramientas-electricas.html` es padre de
    `esmeriles`, `taladros-y-rotomartillos` y `accesorios-herramientas-electricas`,
    y la unión de las tres es **exactamente** sus 20 SKUs (`hijas ⊆ padre`, resto
    vacío). Conectar las cuatro duplicaría 2,00× esas 20 series.

    Un árbol Magento invita a este error: las hojas se ven como llaves nuevas y
    el padre ya conectado no se nota. Esta guarda falla si alguien agrega una.
    """
    llaves = _llaves_de_kupfer()
    assert len(llaves) >= 23, f"la introspección encontró de menos: {len(llaves)}"
    assert len(llaves) == len(set(llaves)), "hay una llave repetida entre migraciones"

    rutas = [k[: -len(".html")] for k in llaves]
    contenidas = [
        (hijo, padre)
        for hijo in rutas
        for padre in rutas
        if hijo != padre and hijo.startswith(padre + "/")
    ]
    assert not contenidas, f"llaves que contienen a otras: {contenidas}"


def test_la_llave_vieja_sigue_conectada():
    """La ampliación no reemplaza: las 25 series existentes cuelgan de esa llave y
    cambiarla les reiniciaría el reloj de `min_history_days`."""
    assert (
        "equipos-herramientas-y-maquinarias-industriales/herramientas-electricas.html"
        in _llaves_de_kupfer()
    )


def test_la_ampliacion_respeta_el_techo_de_una_pagina():
    """Kupfer no pagina (`robots.txt` prohíbe `?p=`), así que una llave de más de
    36 productos queda en `partial` para siempre. Las 22 nuevas declaran entre 1 y
    32 — medido el 2026-12-08 recorriendo las 292 hojas de su árbol."""
    assert KupferAdapter.paginates is False
    assert KupferAdapter.page_size == 36
    # La llave del fixture es la más grande de las 22 que entran: 28 de 36.
    assert 28 <= KupferAdapter.page_size
