"""El presupuesto de requests: cuándo un 429 se reintenta y cuándo no.

Por qué existe, medido el 2026-11-17 sobre 12 pasadas de Lippi en producción:

    pasada sana (11-nov 18:00)   63 llaves ok   3.458 items   ~180 requests
    pasada rota (17-nov 06:00)    2 llaves ok     708 items   ~305 requests

Con `max_retries = 3` cada llave que falla cuesta **4 requests**, así que con ~70
llaves fallando el **69% de la pasada son reintentos**. Si lo que rechaza es un
throttle, los reintentos lo sostienen: el lazo se retroalimenta.

Y el diagnóstico tardó cinco días porque **el status no quedaba registrado**: las
722 corridas falladas de Lippi en 10 días decían `agotados 3 reintentos` sin
decir con qué status, y averiguarlo sondeando la tienda es lo único que no se
puede hacer con un throttle.
"""
from __future__ import annotations

import asyncio

import httpx
import pytest

from scrapers.http import FetchError, HttpClient
from scrapers.stores.shopify_family import LippiAdapter, _ShopifyFamilyAdapter

URL = "https://www.lippioutdoor.com/collections/zapatos/products.json?limit=250&page=1"


async def _sin_esperar(_delay) -> None:
    """Reemplaza `asyncio.sleep` sin llamarlo (si no, se llama a sí misma)."""
    return None


def _cliente(handler, monkeypatch, **kwargs) -> HttpClient:
    """`HttpClient` real con transporte simulado y sin esperar el backoff.

    El backoff se neutraliza a propósito: lo que estos tests miden es **cuántos
    requests** salen, no cuánto se duerme entre ellos.
    """
    http = HttpClient(**kwargs)
    http._client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    monkeypatch.setattr(asyncio, "sleep", _sin_esperar)
    return http


def _siempre(status: int, llamadas: list):
    def handler(request: httpx.Request) -> httpx.Response:
        llamadas.append(request.url.path)
        return httpx.Response(status, json={"products": []})
    return handler


@pytest.mark.asyncio
async def test_por_default_el_429_se_reintenta_como_hasta_hoy(monkeypatch):
    """El control de las otras 52 tiendas: sin el flag, nada cambia."""
    llamadas: list = []
    http = _cliente(_siempre(429, llamadas), monkeypatch)
    async with http:
        with pytest.raises(FetchError) as exc:
            await http.get_text(URL, rps=100)
    assert len(llamadas) == 4, "1 intento + 3 reintentos, el comportamiento de siempre"
    assert exc.value.status_code == 429


@pytest.mark.asyncio
async def test_con_el_flag_el_429_no_se_reintenta(monkeypatch):
    llamadas: list = []
    http = _cliente(_siempre(429, llamadas), monkeypatch)
    async with http:
        with pytest.raises(FetchError) as exc:
            await http.get_text(URL, rps=100, skip_retry_on_429=True)
    assert len(llamadas) == 1, "el 429 sale al primer intento: 4 requests pasan a 1"
    assert exc.value.status_code == 429
    assert "-> HTTP 429" in str(exc.value)


@pytest.mark.asyncio
async def test_el_flag_solo_toca_el_429_y_no_los_otros_reintentables(monkeypatch):
    """El control que ejercita el caso donde las dos lecturas difieren.

    Un test que solo probara 429 con el flag puesto no distinguiría "no
    reintenta 429" de "no reintenta nada". Un 503 con el flag puesto tiene que
    seguir reintentando: un origen caído sí merece el reintento.
    """
    for status in (503, 500, 502, 408, 425, 504):
        llamadas: list = []
        http = _cliente(_siempre(status, llamadas), monkeypatch)
        async with http:
            with pytest.raises(FetchError) as exc:
                await http.get_text(URL, rps=100, skip_retry_on_429=True)
        assert len(llamadas) == 4, f"HTTP {status} tiene que seguir reintentando"
        assert exc.value.status_code == status


@pytest.mark.asyncio
async def test_el_status_del_ultimo_intento_queda_en_el_mensaje(monkeypatch):
    """Es lo que faltaba para diagnosticar sin sondear la tienda.

    `scrape_runs.error` guarda `str(exc)`, así que el status tiene que estar en
    el mensaje y no solo en el atributo.
    """
    llamadas: list = []
    http = _cliente(_siempre(429, llamadas), monkeypatch)
    async with http:
        with pytest.raises(FetchError) as exc:
            await http.get_text(URL, rps=100)
    assert "agotados 3 reintentos" in str(exc.value)
    assert "último: HTTP 429" in str(exc.value), "sin esto, el status se pierde en la base"

    # Y un fallo de transporte se distingue de un status, que es el otro lado de
    # la pregunta "¿es throttle o es timeout?".
    def revienta(request: httpx.Request) -> httpx.Response:
        llamadas.append(request.url.path)
        raise httpx.ConnectTimeout("timeout simulado")

    http2 = _cliente(revienta, monkeypatch)
    async with http2:
        with pytest.raises(FetchError) as exc2:
            await http2.get_text(URL, rps=100)
    assert "último: transporte: ConnectTimeout" in str(exc2.value)
    assert exc2.value.status_code is None


def _subclases_de_la_familia() -> list[type]:
    """Todas las subclases de `_ShopifyFamilyAdapter`, importando el paquete.

    ⚠️ **Sin el `import_module` de todos los módulos esto devuelve de menos**:
    `__subclasses__()` solo ve lo que ya se importó, así que un test que
    recorriera la lista sin forzar la importación pasaría por no mirar nada —
    el falso verde exacto que este helper existe para no tener.
    """
    import importlib
    import pkgutil

    import scrapers.stores as paquete

    for modulo in pkgutil.iter_modules(paquete.__path__):
        importlib.import_module(f"scrapers.stores.{modulo.name}")

    def descendientes(clase: type):
        for sub in clase.__subclasses__():
            yield sub
            yield from descendientes(sub)

    return sorted(set(descendientes(_ShopifyFamilyAdapter)), key=lambda c: c.__name__)


def test_solo_lippi_lo_tiene_prendido():
    """El flag nace apagado en las 53 y **solo Lippi lo prende**: paso 2 de su
    propia recomendación, decisión del dueño del 18-nov.

    Prenderlo es una decisión de producto —cambia cuántos requests recibe una
    tienda— así que se mide, se reporta y la toma él. Ver
    `research/2026-11-17/LIPPI_presupuesto.md`. `rockford` y `prat` también
    muestran 429 en las pasadas nuevas, pero prenderlo ahí es una decisión
    aparte: no se toca en esta tanda.

    ⚠️ **La guarda recorre la familia por introspección y no una lista a mano.**
    La primera versión nombraba cuatro clases y la familia tiene **siete**: las
    de `rockford`, `spacestore` y `volkanica` viven en módulos propios, así que
    prenderles el flag no rompía ningún test. Medido el 2026-11-18, y es justo
    la decisión que el dueño tiene abierta para `rockford`.
    """
    assert _ShopifyFamilyAdapter.skip_retry_on_429 is False

    familia = _subclases_de_la_familia()
    nombres = {c.__name__ for c in familia}
    # Sin este piso el test pasa con una lista vacía, que es el modo de falla
    # que el helper de arriba documenta.
    assert len(familia) >= 7, f"la introspección encontró de menos: {sorted(nombres)}"
    assert "RockfordAdapter" in nombres, "la clase que la lista a mano se perdía"

    prendidas = {c.__name__ for c in familia if c.skip_retry_on_429}
    assert prendidas == {"LippiAdapter"}, (
        f"solo Lippi lo tiene prendido; prendidas: {sorted(prendidas)}"
    )


@pytest.mark.asyncio
async def test_la_familia_le_pasa_su_flag_al_cliente_en_cada_pagina():
    """El antes/después sobre el fixture: con el flag apagado, la llamada es la
    de siempre; con el flag puesto, viaja en cada página.

    Sin este test el flag podría quedar definido y nunca llegar al cliente —el
    modo de falla más tonto y el más fácil de no ver. Lippi ya lo tiene
    prendido (18-nov), así que el caso "apagado" se ejercita con una subclase
    que lo apaga — misma mecánica, sin tocar lo que corre en producción.
    """
    from pathlib import Path

    from scrapers.base import CategoryRef

    fixture = (Path(__file__).parent / "fixtures" / "lippi_collection_poleras.json").read_text()
    categoria = CategoryRef("deporte-vestuario", "poleras-hombre")

    class HttpStub:
        def __init__(self):
            self.flags: list[bool] = []
            self.kwargs_vistos: list[set] = []

        async def get_text(self, url, *, rps, headers=None, **kw):
            self.flags.append(kw.get("skip_retry_on_429", False))
            self.kwargs_vistos.append(set(kw))
            # La segunda página corta el recorrido.
            return fixture if len(self.flags) == 1 else '{"products": []}'

    class LippiSinFlag(LippiAdapter):
        skip_retry_on_429 = False

    http = HttpStub()
    adapter = LippiSinFlag(http, (categoria,))
    productos = [p async for p in adapter.discover(categoria)]
    assert productos, "el fixture tiene que emitir algo o el test no mide nada"
    assert http.flags == [False] * len(http.flags), "apagado: como las otras 52"
    # Y apagado el kwarg **no se manda**: la llamada es idéntica a la de siempre.
    assert http.kwargs_vistos == [set()] * len(http.flags)

    http2 = HttpStub()
    productos2 = [p async for p in LippiAdapter(http2, (categoria,)).discover(categoria)]
    assert len(productos2) == len(productos), "el flag no cambia lo que se emite"
    assert http2.flags == [True] * len(http2.flags), "prendido: viaja en cada página"
    assert http2.kwargs_vistos == [{"skip_retry_on_429"}] * len(http2.flags)
