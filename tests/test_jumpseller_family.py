"""Contract test de `jumpseller_family` contra un payload real del MCP.

El fixture `jumpseller_mcp.json` son **7 de 100** productos de respuestas reales
de `tools/call` → `list_products` del **2026-11-10**, podadas a los campos que el
parser lee y a 3 variantes por producto. Vienen de dos tiendas a propósito,
porque **ningún payload de una sola las tenía todas**:

- `www.biopetshop.cl` (págs. 1-3 y 12) aporta los **agotados** —sus primeras tres
  páginas no tienen ni uno, los agotados viven desde la pág. 12— y las
  **variantes con precio distinto**.
- `www.todoparasumascota.cl` (pág. 1) aporta los **barcode**, porque biopetshop
  trae 2 en 2.324 (0,1%).

Los casos que cubre, y por qué cada uno:

1. agotado sin variantes → la guarda de stock (§Pasos 1.4: el camino feliz no la
   ejercita)
2. agotado **con** variante → que el stock se lea de la variante y no del padre
3. variantes con **precio distinto** del producto → la razón por la que esta
   familia emite por variante
4. `compare_at_price` por encima del precio → `price_normal`
5. barcode **EAN-13 válido** → el GTIN que esta familia aporta y ninguna otra
6. barcode **sucio de verdad**: empieza con apóstrofo (`'742832770620`), tal
   como lo publica la tienda → que `normalize_gtin` lo descarte en vez de
   inventar una identidad
7. barcode de 12 dígitos (`52742462806`) → que el largo 12 **sí** se acepte,
   porque `normalize_gtin` admite 12, 13 y 14

⚠️ El caso 5 se eligió mal la primera vez y **el test lo atrapó**: filtré por
`len(barcode) == 13` y me quedé con `'742832770620`, que son 12 dígitos **más el
apóstrofo**. O sea elegí el sucio creyendo que era el limpio. El EAN-13 válido
de verdad (`8022967049030`) se agregó después.

Evidencia de las doce preguntas en `research/2026-11-10/MCP_JUMPSELLER.md`.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from scrapers.base import CategoryRef
from catalog.normalize import normalize_gtin
from scrapers.stores.jumpseller_family import (
    PAGE_SIZE,
    BiopetshopAdapter,
    LamascotaAdapter,
    MCPError,
    TodoparasumascotaAdapter,
    barcode_limpio,
    _desempaquetar,
    parse_listing,
    parse_price,
)

FIXTURE = Path(__file__).parent / "fixtures" / "jumpseller_mcp.json"
CAT = CategoryRef(slug="mascotas", store_key="all", label="todo el catálogo")
NOW = datetime(2026, 11, 10, 12, 0, tzinfo=timezone.utc)


@pytest.fixture(scope="module")
def payload():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def productos(payload):
    return parse_listing(
        payload, store_slug="biopetshop", category=CAT, scraped_at=NOW
    )


# -----------------------------------------------------------------------------
# El precio
# -----------------------------------------------------------------------------


def test_el_precio_llega_entero_en_clp(productos):
    """Regla 3: nunca float para dinero. El MCP manda `19990.0`."""
    assert productos
    for p in productos:
        assert isinstance(p.price_effective, Decimal)
        assert p.price_effective == p.price_effective.to_integral_value()
        assert p.price_effective > 0


def test_un_precio_no_entero_se_descarta_no_se_redondea():
    """Medido: 3.294 de 3.294 precios son enteros, así que esta rama no debería
    activarse nunca. Está afirmada porque si se activa es que la plataforma
    cambió, y redondear inventaría un precio que la tienda no publica."""
    assert parse_price(19990.0) == Decimal(19990)
    assert parse_price(19990.5) is None
    assert parse_price(0) is None
    assert parse_price(-100) is None
    assert parse_price(None) is None
    assert parse_price("no-es-un-precio") is None


def test_el_antes_solo_cuenta_si_esta_por_encima(productos):
    con_antes = [p for p in productos if p.price_normal is not None]
    assert con_antes, "el fixture perdió el caso de compare_at_price"
    for p in con_antes:
        assert p.price_normal > p.price_effective


# -----------------------------------------------------------------------------
# El stock: la guarda que el camino feliz no ejercita
# -----------------------------------------------------------------------------


def test_el_stock_discrimina(productos):
    """52,3% de `biopetshop` está agotado; el fixture trae los dos lados."""
    agotados = [p for p in productos if not p.in_stock]
    vivos = [p for p in productos if p.in_stock]
    assert agotados, "sin agotados el fixture no prueba la guarda de stock"
    assert vivos, "y sin vivos no hay caso de control"


def test_el_stock_de_una_variante_no_lo_hereda_del_padre(payload):
    """El caso 2 del fixture: producto agotado CON variante.

    ⚠️ **Este test NO discrimina el bug de herencia, y conviene que lo diga.**
    El único padre `False` del fixture tiene su variante también en `False`, así
    que leer el padre o la variante da **el mismo resultado** y esto pasa igual
    con el parser roto — verificado mutando
    `variante.get("stock_available")` por `entry.get(...)`.

    Lo que sí verifica es que una variante de un padre agotado **no se pierde ni
    se marca disponible por accidente**, que es una dirección real del dato. El
    caso que discrimina de verdad es el de abajo
    (`test_una_variante_agotada_de_un_padre_DISPONIBLE_queda_agotada`), y es el
    que hay que mirar si se toca la lectura del stock.
    """
    crudos = [i["product"] for i in payload]
    padre = next(
        p for p in crudos if p.get("stock_available") is False and p.get("variants")
    )
    esperado = bool(padre["variants"][0].get("stock_available"))
    filas = parse_listing(
        [{"product": padre}], store_slug="biopetshop", category=CAT, scraped_at=NOW
    )
    assert filas, "el producto con variantes no produjo filas"
    assert filas[0].in_stock == esperado


def test_una_variante_agotada_de_un_padre_DISPONIBLE_queda_agotada(payload):
    """La dirección que de verdad publica algo incomprable, y la que falta.

    El test de arriba elige un padre con `stock_available: False`, y el único
    del fixture tiene su variante también en `False`: padre y variante
    **coinciden**, así que leer uno o el otro da lo mismo y el test pasa con el
    parser correcto y con el roto. Verificado mutando
    `variante.get("stock_available")` por `entry.get(...)`: **los 15 tests
    seguían pasando.**

    El caso que discrimina es el inverso, y es justo el bug medido en
    `lamascota`: un padre `True` con una variante `False`. Si el parser hereda
    del padre, esa variante sale `in_stock=True` y el detector publica un
    producto agotado.
    """
    crudos = [i["product"] for i in payload]
    padre = next(
        p
        for p in crudos
        if p.get("stock_available") is True
        and any(v.get("stock_available") is False for v in (p.get("variants") or []))
    )
    filas = parse_listing(
        [{"product": padre}], store_slug="biopetshop", category=CAT, scraped_at=NOW
    )
    esperado = [bool(v.get("stock_available")) for v in padre["variants"]]
    assert [f.in_stock for f in filas] == esperado
    assert False in esperado, "el fixture dejó de tener el caso que discrimina"


# -----------------------------------------------------------------------------
# La granularidad: una fila por variante cuando hay variantes
# -----------------------------------------------------------------------------


def test_emite_una_fila_por_variante_y_el_sku_lleva_prefijo(payload):
    """De 1.248 variantes de biopetshop, 378 (30,3%) tienen precio distinto.

    El prefijo `v` separa las dos secuencias de GID de Jumpseller
    (`Product/…` y `ProductVariant/…`), que podrían coincidir numéricamente y
    hacer que dos listings se peleen la misma serie.
    """
    crudos = [i["product"] for i in payload]
    con_var = next(p for p in crudos if len(p.get("variants") or []) >= 2)
    filas = parse_listing(
        [{"product": con_var}], store_slug="biopetshop", category=CAT, scraped_at=NOW
    )
    assert len(filas) == len(con_var["variants"])
    assert all("v" in f.store_sku for f in filas)
    assert len({f.store_sku for f in filas}) == len(filas), "store_sku duplicado"


def test_cada_variante_lleva_su_PROPIO_precio(payload):
    """El agujero gemelo del de stock, encontrado mutando y no leyendo.

    `test_emite_una_fila_por_variante_…` contaba filas y afirmaba que los
    `store_sku` no se repiten, pero **no miraba un solo precio**. Verificado
    mutando `parse_price(variante.get("price"))` por `entry.get(...)`: **los 16
    tests seguían pasando.**

    Y es el caso que decide más series que el de stock: de las 1.248 variantes de
    `biopetshop`, **378 (30,3%) tienen un precio distinto del producto**. Si el
    parser heredara el del padre, esas 378 series registrarían un precio que la
    tienda no cobra por ese formato — y el detector compararía peras con
    manzanas dentro del mismo SKU.

    El fixture trae un producto con **tres precios distintos** (25.990 / 26.990 /
    29.990), así que acá las dos lecturas difieren de verdad.
    """
    crudos = [i["product"] for i in payload]
    padre = next(
        p for p in crudos
        if len({v.get("price") for v in (p.get("variants") or [])}) >= 2
    )
    filas = parse_listing(
        [{"product": padre}], store_slug="biopetshop", category=CAT, scraped_at=NOW
    )
    esperado = [Decimal(str(int(v["price"]))) for v in padre["variants"]]
    assert [f.price_effective for f in filas] == esperado
    assert len(set(esperado)) >= 2, "el fixture dejó de tener precios que difieran"
    # Y que NO sea el del padre, que es el error concreto que se muta.
    assert any(f.price_effective != Decimal(str(int(padre["price"]))) for f in filas)


def test_un_antes_por_debajo_del_precio_de_la_variante_se_descarta():
    """El `compare_at_price` de una variante también se filtra.

    Mismo agujero que el anterior y encontrado igual: el filtro
    `antes <= precio` existía en las dos ramas del parser, pero solo la de
    producto estaba afirmada. Mutando la de variante, los 16 tests pasaban.

    El fixture no tiene el caso —ninguna variante real trae un "antes" por
    debajo— así que el payload es sintético, que es lo correcto para una
    afirmación sobre el parser puro: lo que se prueba es la regla, no el dato.
    Un `price_normal` por debajo del efectivo quedaría guardado como evidencia
    de un descuento que no existe.
    """
    crudo = {
        "id": "gid://jumpseller/Product/1",
        "name": "X",
        "price": 10000.0,
        "url": "https://x.cl/p",
        "stock_available": True,
        "variants": [
            # antes POR DEBAJO del precio: no es un "antes", se descarta
            {"id": "gid://jumpseller/ProductVariant/11", "price": 10000.0,
             "compare_at_price": 9000.0, "stock_available": True},
            # antes IGUAL al precio: tampoco
            {"id": "gid://jumpseller/ProductVariant/12", "price": 10000.0,
             "compare_at_price": 10000.0, "stock_available": True},
            # antes POR ENCIMA: éste sí, y es el caso de control
            {"id": "gid://jumpseller/ProductVariant/13", "price": 10000.0,
             "compare_at_price": 12000.0, "stock_available": True},
        ],
    }
    filas = parse_listing([crudo], store_slug="x", category=CAT, scraped_at=NOW)
    assert [f.price_normal for f in filas] == [None, None, Decimal(12000)]


def test_un_producto_sin_variantes_emite_una_fila_con_el_id_pelado(payload):
    crudos = [i["product"] for i in payload]
    simple = next(p for p in crudos if not p.get("variants"))
    filas = parse_listing(
        [{"product": simple}], store_slug="biopetshop", category=CAT, scraped_at=NOW
    )
    assert len(filas) == 1
    assert filas[0].store_sku.isdigit(), "sin variantes el sku es el id del producto"


# -----------------------------------------------------------------------------
# El GTIN, que es lo que esta familia aporta y ninguna otra en esta vertical
# -----------------------------------------------------------------------------


def test_expone_el_gtin_valido(productos):
    """`todoparasumascota` trae barcode en el 89,6%. Acá va el EAN-13 válido."""
    con_gtin = [p for p in productos if p.gtin]
    assert con_gtin, "el fixture perdió el caso del barcode válido"
    assert all(g.gtin.isdigit() for g in con_gtin)
    assert all(len(g.gtin) in (12, 13, 14) for g in con_gtin)


def test_el_apostrofo_de_planilla_se_despoja_y_recupera_el_gtin(payload):
    """El caso que gana 36 puntos de cobertura, con su control al lado.

    `todoparasumascota` exporta 313 de sus 865 barcodes con un apóstrofo
    adelante —el prefijo de "tratar como texto" de una planilla— y
    `normalize_gtin` los descartaba, correctamente, porque no puede saber que es
    un artefacto. Despojarlo en el adaptador lleva el GTIN usable de **448
    (51,8%) a 760 (87,9%)**, medido sobre el catálogo completo el 2026-11-11.

    ⚠️ **Y acá una corrección al encargo**: me pidieron afirmar que el barcode
    "de 12 dígitos más apóstrofo tiene que seguir dando `None`". **No es así, y
    está bien que no lo sea**: `'742832770620` despojado son 12 dígitos, y 12 es
    un largo de GTIN válido (UPC-A) que `normalize_gtin` acepta. O sea ese caso
    **sí** se recupera. El que sigue descartado —y es el control de este test— es
    el de **11** dígitos, que no es GTIN de ninguna forma.
    """
    crudos = [i["product"] for i in payload]

    # El lado que GANA: apóstrofo + 12 dígitos → GTIN válido.
    con_apostrofo = next(
        p for p in crudos if (p.get("barcode") or "").strip().startswith("'")
    )
    filas = parse_listing(
        [{"product": con_apostrofo}], store_slug="x", category=CAT, scraped_at=NOW
    )
    assert filas[0].gtin is not None, "el apóstrofo no se despojó"
    assert filas[0].gtin.isdigit()
    assert "'" not in filas[0].gtin

    # El lado de CONTROL: un largo que no es GTIN sigue descartado.
    largo_invalido = next(
        p for p in crudos
        if (p.get("barcode") or "").strip()
        and not (p.get("barcode") or "").strip().startswith("'")
        and len((p.get("barcode") or "").strip().strip("'").strip()) not in (8, 12, 13, 14)
    )
    filas2 = parse_listing(
        [{"product": largo_invalido}], store_slug="x", category=CAT, scraped_at=NOW
    )
    assert filas2[0].gtin is None, "un largo que no es GTIN no puede pasar"


def test_barcode_limpio_no_inventa_nada():
    """La función aislada, con los casos medidos y los bordes.

    Lo que NO hace es tan importante como lo que hace: un barcode con espacios
    internos (`'7 66501 00021 4'`, el EAN impreso con separadores de grupo)
    **sigue descartado**. Son 11 filas más que se podrían recuperar y es una
    transformación distinta — quitar espacios internos de un campo numérico
    podría unir dos números que no eran uno. Queda medido, no hecho.
    """
    assert barcode_limpio("'7428327000123") == "7428327000123"
    assert barcode_limpio("  8022967049030 ") == "8022967049030"
    # apóstrofo en los dos extremos: hay un caso real así
    assert barcode_limpio("'7 66501 00021 4'") == "7 66501 00021 4"
    # y lo que queda con espacios internos NO es un GTIN
    assert normalize_gtin(barcode_limpio("'7 66501 00021 4'"), None) is None
    # bordes
    assert barcode_limpio("'") is None
    assert barcode_limpio("") is None
    assert barcode_limpio(None) is None
    assert barcode_limpio("   ") is None


def test_un_barcode_que_el_adaptador_NO_limpia_sigue_descartado(payload):
    """Regla 6: ante la duda no se agrupa — y la duda la define qué se limpia.

    ⚠️ **Este test afirmaba lo contrario hasta el 2026-11-11 y falló a
    propósito** cuando se agregó el despojo del apóstrofo: decía que
    `'742832770620` tenía que dar `None`, y ahora da un GTIN de 12 dígitos
    porque despojar el apóstrofo lo vuelve un UPC-A legítimo. **Que un test
    falle al cambiar el comportamiento a propósito es lo correcto**; lo que no
    corresponde es dejarlo afirmando una verdad vencida.

    Lo que sí sigue en pie, y es lo que este test cuida ahora: el adaptador
    limpia **un** artefacto conocido y nada más. Un barcode con espacios
    internos o con un largo que no es GTIN **se descarta**, porque un GTIN
    faltante degrada el copy pero uno equivocado **publica el producto que no
    es** y puede fusionar dos productos de dos tiendas distintas.
    """
    crudos = [i["product"] for i in payload]
    sucio = next(
        p for p in crudos
        if (p.get("barcode") or "").strip()
        and normalize_gtin(barcode_limpio(p.get("barcode")), p.get("sku")) is None
    )
    filas = parse_listing(
        [{"product": sucio}], store_slug="x", category=CAT, scraped_at=NOW
    )
    assert filas[0].gtin is None
    # Y el control: en el mismo fixture hay uno que SÍ pasa, así que el None de
    # arriba no es "el parser nunca produce GTIN".
    limpios = [
        p for p in crudos
        if normalize_gtin(barcode_limpio(p.get("barcode")), p.get("sku"))
    ]
    assert limpios, "sin un barcode válido en el fixture, el None no dice nada"


# -----------------------------------------------------------------------------
# El transporte JSON-RPC
# -----------------------------------------------------------------------------


def test_desempaqueta_json_plano_y_sse():
    """El Streamable HTTP puede contestar de las dos formas, y se vieron las dos."""
    plano = '{"jsonrpc":"2.0","id":1,"result":{"ok":true}}'
    assert _desempaquetar(plano)["result"] == {"ok": True}
    sse = 'event: message\ndata: {"jsonrpc":"2.0","id":1,"result":{"ok":true}}\n\n'
    assert _desempaquetar(sse)["result"] == {"ok": True}


def test_un_error_jsonrpc_no_se_confunde_con_catalogo_vacio():
    """El falso verde que importa: un `error` tragado como "cero productos"
    dejaría la llave en `ok` con cero items, y el canario no lo ve."""
    with pytest.raises(MCPError):
        _desempaquetar('{"jsonrpc":"2.0","id":1,"error":{"code":-32601,"message":"x"}}')
    with pytest.raises(MCPError):
        _desempaquetar("<html>503</html>")


def test_parse_listing_tolera_las_dos_envolturas():
    """Se vieron las dos en vivo: lista de `{"product":…}` y lista pelada."""
    crudo = {
        "id": "gid://jumpseller/Product/123", "name": "X", "price": 1000.0,
        "url": "https://x.cl/p", "stock_available": True, "variants": [],
    }
    a = parse_listing([{"product": crudo}], store_slug="x", category=CAT, scraped_at=NOW)
    b = parse_listing([crudo], store_slug="x", category=CAT, scraped_at=NOW)
    c = parse_listing({"products": [crudo]}, store_slug="x", category=CAT, scraped_at=NOW)
    assert len(a) == len(b) == len(c) == 1
    assert a[0].store_sku == b[0].store_sku == c[0].store_sku == "123"


def test_descarta_lo_que_no_tiene_identidad_o_precio():
    """Sin id, sin nombre, sin url o sin precio no hay serie que seguir."""
    base = {"id": "gid://jumpseller/Product/1", "name": "X", "price": 1000.0,
            "url": "https://x.cl/p", "stock_available": True}
    for falta in ("id", "name", "price", "url"):
        roto = dict(base); roto.pop(falta)
        assert parse_listing([roto], store_slug="x", category=CAT, scraped_at=NOW) == []
    # control: con los cuatro, sí entra
    assert len(parse_listing([base], store_slug="x", category=CAT, scraped_at=NOW)) == 1


# -----------------------------------------------------------------------------
# Las subclases
# -----------------------------------------------------------------------------


def test_las_tres_subclases_declaran_host_final_con_www():
    """Dos de los tres hosts contestan 301 sin `www.` y un 301 en POST puede
    degradarse a GET según el cliente. El `base_url` lleva el host final."""
    assert BiopetshopAdapter.base_url == "https://www.biopetshop.cl"
    assert TodoparasumascotaAdapter.base_url == "https://www.todoparasumascota.cl"
    assert LamascotaAdapter.base_url == "https://lamascota.cl"
    for cls in (BiopetshopAdapter, TodoparasumascotaAdapter, LamascotaAdapter):
        assert cls.slug
        assert cls.rate_limit_rps == 0.5
        assert cls(None, ()).\
            _endpoint == f"{cls.base_url}/api/mcp"


def test_el_tope_de_pagina_es_el_que_declara_el_schema():
    """`list_products` declara `limit` máx 100 en su propio inputSchema."""
    assert PAGE_SIZE == 100
