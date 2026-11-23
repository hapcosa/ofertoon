"""Un repdigit de 7+ dígitos no es un precio: es "consultá precio" disfrazado.

`MAX_PLAUSIBLE_CLP` no alcanza porque estos centinelas están **debajo** del
techo: `vetera.cl` publica $9.999.999 y `bpets.cl` $1.111.111 — los mismos
productos de VetPlus en dos tiendas sin relación. Si uno entra, envenena el
`p50_60d` de ese SKU para siempre y rechazarlo después no limpia `price_points`.

El piso de 7 dígitos no es decorativo y por eso la mitad de estos casos son
precios que **tienen que pasar**: medido el 2026-11-19 sobre 181.155 listings,
los repdigits reales de producción son de 3 a 6 dígitos y entre ellos hay un
Galaxy Book6 y un Dell Latitude a $999.999 y un celular BLU a $99.999.
"""
from datetime import datetime, timezone
from decimal import Decimal

import pytest

from scrapers.base import MAX_PLAUSIBLE_CLP, REPDIGIT_MIN_DIGITOS, RawProduct


def _producto(precio: str) -> RawProduct:
    return RawProduct(
        store_slug="tienda", store_sku="sku-1", url="https://x/p", name="Producto",
        price_effective=Decimal(precio),
        scraped_at=datetime(2026, 11, 19, tzinfo=timezone.utc),
    )


@pytest.mark.parametrize(
    "precio, de_donde",
    [
        ("9999999", "vetera.cl, VETPLUS SAMYLIN MEDIUM BREED TABS"),
        ("1111111", "bpets.cl, Synoquin / Samylin / PROMAX / Coatex / Cystaid"),
        ("7777777", "mismo patrón, otro dígito"),
        ("11111111", "8 dígitos: también es centinela"),
    ],
)
def test_el_centinela_repdigit_no_se_persiste(precio: str, de_donde: str) -> None:
    with pytest.raises(ValueError, match="centinela"):
        _producto(precio)


@pytest.mark.parametrize(
    "precio, por_que_es_real",
    [
        ("999999", "Galaxy Book6 y Dell Latitude 7440, medidos en producción"),
        ("99999", "celular BLU J4, medido en producción"),
        ("9999", "precio psicológico corriente en CLP"),
        ("1234567", "7 dígitos pero no repdigit: un precio como cualquier otro"),
        ("19999999", "racha de 7 nueves DENTRO del número: no es repdigit puro"),
        ("68299000", "rectificadora Metallkraft de kruuse, 77 pasadas con el mismo valor"),
    ],
)
def test_los_precios_reales_siguen_pasando(precio: str, por_que_es_real: str) -> None:
    assert _producto(precio).price_effective == Decimal(precio)


def test_el_piso_de_siete_es_lo_que_separa_los_dos_grupos() -> None:
    """El control: el mismo dígito repetido, una cifra menos, tiene que pasar.

    Si alguien baja `REPDIGIT_MIN_DIGITOS` a 6, este test falla — y con él se
    irían los dos notebooks de $999.999 que hoy entran bien.
    """
    assert REPDIGIT_MIN_DIGITOS == 7
    limite = "9" * (REPDIGIT_MIN_DIGITOS - 1)
    assert _producto(limite).price_effective == Decimal(limite)
    with pytest.raises(ValueError, match="centinela"):
        _producto("9" * REPDIGIT_MIN_DIGITOS)


def test_el_centinela_y_el_techo_son_guardas_distintas() -> None:
    """Las dos lanzan, pero por motivos distintos y con mensajes distintos.

    Un centinela repdigit pasa el techo limpio —ese es todo el punto— así que si
    alguien cree que `MAX_PLAUSIBLE_CLP` ya lo cubría, esto lo desmiente.
    """
    assert Decimal("9999999") < MAX_PLAUSIBLE_CLP

    with pytest.raises(ValueError, match="centinela"):
        _producto("9999999")
    with pytest.raises(ValueError, match="fuera del rango"):
        _producto(str(int(MAX_PLAUSIBLE_CLP) + 1))
