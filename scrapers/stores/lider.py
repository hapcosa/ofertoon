"""Líder: sitemaps públicos de www.lider.cl y fichas /ip/.

Desde el 13-nov el índice fusiona ~1.031 sitemaps de todo lider.cl: recorrerlos
para dos llaves cuesta al menos 17 min por pasada. La cobertura y el presupuesto
se miden antes de ampliar las llaves; ver research/2026-11-17/LIDER_sitemaps.md.
"""
from __future__ import annotations

import json
import logging
import os
import re
import sys
import xml.etree.ElementTree as ET
from collections.abc import AsyncIterator, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from urllib.parse import urlsplit

import asyncpg
from selectolax.parser import HTMLParser

from scrapers.base import MAX_PLAUSIBLE_CLP, CategoryRef, RawProduct
from scrapers.http import BROWSER_USER_AGENT, FetchError, HttpClient

logger = logging.getLogger(__name__)

#: 🔴 El 2026-11-13 Líder movió sus sitemaps de `super.lider.cl` a
#: `www.lider.cl` y la tienda quedó en **cero items durante cinco días**, con
#: `ValueError: Líder: siteindex sin productSitemap` en las 4 llaves de cada
#: pasada. El `siteindex.xml` seguía respondiendo 200 en el host viejo —y sigue—
#: pero sus 1.033 entradas apuntan todas al host nuevo, así que el `fullmatch`
#: que exigía `super\.lider\.cl` no matcheaba ninguna.
#:
#: El host vivía en TRES lugares que tenían que coincidir (la URL base, el
#: `fullmatch` del sitemap y el chequeo de `netloc`), y por eso ahora se deriva
#: de uno: `HOST` y `PRODUCT_SITEMAP_RE` salen de `BASE_URL`. La próxima mudanza
#: es una línea, no tres que pueden quedar desfasadas.
BASE_URL = "https://www.lider.cl"
HOST = urlsplit(BASE_URL).netloc
INDEX_URL = f"{BASE_URL}/siteindex.xml"

#: Los sitemaps de producto del índice. Medido el 2026-11-17: **1.031 de las
#: 1.033 entradas**, y los otros dos son `categorySitemap.xml` y
#: `browseshelfSitemap.xml`, que no traen fichas.
PRODUCT_SITEMAP_RE = re.compile(rf"{re.escape(BASE_URL)}/productSitemap\d*\.xml")

GTIN_RE = re.compile(r"\d{8,14}\Z")

#: Largos que `catalog.normalize.normalize_gtin` acepta como GTIN. Reconstruir a
#: un largo que no esté acá no sirve: el valor se descarta igual más adelante.
_GTIN_LENGTHS = frozenset({8, 12, 13, 14})
PROBE_KEY = "limpieza-de-ropa"
PROBE_ANCHOR = "aceites-y-condimentos"
PROBE_SIZE = 100
_AUTO_PROBE = object()

#: Fracción mínima de fichas pagables en un recorrido **completo** para que la
#: llave sondeada se quede activa. Debajo de esto vuelve al sondeo.
#:
#: 🔴 **Por qué no alcanza "cero", que era el criterio original.** El sondeo
#: encontró señal el 2026-11-24 de madrugada y reactivó `limpieza-de-ropa`
#: correctamente; la pasada completa que siguió recorrió las 1.630 URLs y trajo
#: **1 ítem** (`ok=1 muro=1629`). Con la condición `not found` —exactamente
#: cero— la llave se quedaba activa y habría seguido pagando los ~27 min por
#: pasada indefinidamente mientras encontrara una sola ficha, que es el ahorro
#: entero de la vía 5 perdido por un hit aislado.
#:
#: El número separa dos cosas medidas, no estimadas:
#:
#:     aceites-y-condimentos   259-284 de 1.013 URLs   25,6-28%   (pasada a pasada)
#:     limpieza-de-ropa, 24-nov      1 de 1.630 URLs      0,06%   (el hit aislado)
#:
#: 5% deja 5× de margen contra el rendimiento sostenido de `aceites` —si
#: limpieza se recupera de verdad, se queda activa con holgura— y 80× contra el
#: hit medido. En costo por ficha: 1.630 URLs son ~27 min, así que al 5% (82
#: fichas) sale ~20 s por ficha, del orden de los ~8 s de `aceites`; con 1 ficha
#: salía 27 min por ficha.
PROBE_MIN_YIELD = 0.05


@dataclass(frozen=True)
class _ProbeState:
    paused: bool
    urls: tuple[str, ...]
    next_offset: int


class _DbProbeState:
    """Estado durable del sondeo; el modo vive en `store_categories.is_active`."""

    def __init__(self, dsn: str) -> None:
        self._dsn = dsn

    async def load(self) -> _ProbeState | None:
        conn = await asyncpg.connect(self._dsn)
        try:
            row = await conn.fetchrow(
                """SELECT NOT sc.is_active AS paused, p.probe_urls, p.next_offset
                     FROM lider_probe_state p
                     JOIN stores s ON s.id = p.store_id
                     JOIN store_categories sc ON sc.store_id = p.store_id
                       AND sc.store_key = p.store_key
                    WHERE s.slug = 'lider' AND p.store_key = $1""",
                PROBE_KEY,
            )
            if row is None:
                return None
            return _ProbeState(row["paused"], tuple(row["probe_urls"]), row["next_offset"])
        finally:
            await conn.close()

    async def finish(self, urls: tuple[str, ...], next_offset: int, signal: bool) -> None:
        conn = await asyncpg.connect(self._dsn)
        try:
            async with conn.transaction():
                changed = await conn.execute(
                    """UPDATE lider_probe_state p
                          SET probe_urls = $1, next_offset = $2
                         FROM stores s, store_categories sc
                        WHERE s.id = p.store_id AND s.slug = 'lider'
                          AND p.store_key = $3 AND sc.store_id = p.store_id
                          AND sc.store_key = p.store_key AND NOT sc.is_active""",
                    [] if signal else list(urls), 0 if signal else next_offset, PROBE_KEY,
                )
                if changed != "UPDATE 1":
                    raise RuntimeError("Líder: estado de sondeo dejó de estar pausado")
                if signal:
                    activated = await conn.execute(
                        """UPDATE store_categories sc SET is_active = TRUE
                             FROM stores s
                            WHERE s.id = sc.store_id AND s.slug = 'lider'
                              AND sc.store_key = $1 AND NOT sc.is_active""",
                        PROBE_KEY,
                    )
                    if activated != "UPDATE 1":
                        raise RuntimeError("Líder: no se pudo reactivar limpieza")
        finally:
            await conn.close()

    async def pause_after_low_yield(self) -> None:
        conn = await asyncpg.connect(self._dsn)
        try:
            await conn.execute(
                """UPDATE store_categories sc SET is_active = FALSE
                     FROM stores s, lider_probe_state p
                    WHERE s.id = sc.store_id AND s.slug = 'lider'
                      AND sc.store_key = $1 AND sc.is_active
                      AND p.store_id = s.id AND p.store_key = sc.store_key""",
                PROBE_KEY,
            )
        finally:
            await conn.close()


@dataclass(frozen=True)
class _DiscoverySnapshot:
    last_modified: str | None
    urls_by_key: dict[str, list[str]]


class _DbDiscoveryCache:
    """El validador del índice y todas las llaves se reemplazan juntos."""

    def __init__(self, dsn: str) -> None:
        self._dsn = dsn

    async def load(self) -> _DiscoverySnapshot | None:
        conn = await asyncpg.connect(self._dsn)
        try:
            row = await conn.fetchrow(
                """SELECT c.index_last_modified, c.urls_by_key
                     FROM lider_discovery_cache c JOIN stores s ON s.id = c.store_id
                    WHERE s.slug = 'lider'"""
            )
            if row is None:
                return None
            return _DiscoverySnapshot(row["index_last_modified"], json.loads(row["urls_by_key"]))
        finally:
            await conn.close()

    async def save(self, snapshot: _DiscoverySnapshot) -> None:
        conn = await asyncpg.connect(self._dsn)
        try:
            result = await conn.execute(
                """INSERT INTO lider_discovery_cache (store_id, index_last_modified, urls_by_key)
                   SELECT id, $1, $2::jsonb FROM stores WHERE slug = 'lider'
                   ON CONFLICT (store_id) DO UPDATE SET
                       index_last_modified = EXCLUDED.index_last_modified,
                       urls_by_key = EXCLUDED.urls_by_key""",
                snapshot.last_modified, json.dumps(snapshot.urls_by_key),
            )
            if result != "INSERT 0 1":
                raise RuntimeError("Líder: no existe fila de tienda para caché")
        finally:
            await conn.close()


def _digito_control(digitos: str) -> str:
    """Dígito de control GS1: pesos 3 y 1 alternados desde la derecha.

    El mismo algoritmo para EAN-8, UPC-12, EAN-13 y GTIN-14, y por eso los ceros
    a la izquierda son irrelevantes: aportan 0 a la suma.

    >>> _digito_control("780465534252")
    '1'
    >>> _digito_control("7809815")
    '2'
    """
    total = sum(int(d) * (3 if i % 2 == 0 else 1) for i, d in enumerate(reversed(digitos)))
    return str(-total % 10)


def gtin_desde_sku(sku: str) -> str | None:
    """El EAN verdadero detrás del identificador de Líder, o None.

    Líder publica en `sku` —y en el slug de la URL, y en su propio campo
    `gtin13`— el GTIN **sin su dígito de control**, rellenado con ceros a la
    izquierda hasta 14 caracteres. Medido el 2026-11-11 en la ficha de la sal:

        JSON-LD de Líder   "gtin13":"00780465534252"   ← 14 chars, no es EAN-13
        EAN-13 verdadero    7804655342521              ← no aparece en la página

    Pasarlo crudo tenía dos consecuencias, las dos medidas en producción. Entraba
    a `gtin_raw` **idéntico a `store_sku`**, así que `normalize_gtin` lo
    descartaba por su guarda de "la tienda rellenó el barcode con su SKU
    interno" —la guarda estaba bien, lo falso era la premisa— y con `model_raw`
    NULL no quedaba fallback: **0 de 581 listings de Líder vinculados a
    `products`**, contra 7.985 de 8.177 en Unimarc. Y el lote de
    `assign_products` se rescaneaba dos veces por día sin avanzar nunca.

    La reconstrucción está verificada **contra Unimarc**, que publica el EAN
    completo: de los 211 códigos que las dos tiendas comparten, los 211 tienen
    como último dígito exactamente el que calcula `_digito_control`. Control
    negativo con el dígito equivocado: 0. Y sobre los 7.707 EAN-13 de Unimarc el
    algoritmo valida 7.697 (99,87%), que es el control inverso.

    Los cuatro largos de núcleo que Líder tiene hoy, medidos sobre sus 581:

        núcleo  n     reconstruido      estándar
          12   506    13 dígitos        EAN-13     ← probado contra Unimarc
          11    43    12 dígitos        UPC-A
          10    30    12 dígitos        UPC-A      ← probado contra Unimarc
           7     2     8 dígitos        EAN-8      ← probado contra Unimarc

    >>> gtin_desde_sku("00780465534252")
    '7804655342521'
    >>> gtin_desde_sku("00003077209094")
    '030772090947'
    >>> gtin_desde_sku("00000007809815")
    '78098152'
    >>> gtin_desde_sku("00000000000123")
    """
    if not sku.isdigit():
        return None
    core = sku.lstrip("0")
    code = core + _digito_control(core)
    if len(code) == 11:
        # UPC-A al que Líder le comió también el cero inicial: la marca es
        # estadounidense (Downy 030772…, Badia 033844…, Ariel 020800…) y el
        # código real tiene 12 dígitos. Rellenar no toca el dígito de control.
        code = code.zfill(12)
    return code if len(code) in _GTIN_LENGTHS else None


def sitemap_locations(xml: str) -> list[str]:
    root = ET.fromstring(xml)
    if root.tag.rsplit("}", 1)[-1] not in {"sitemapindex", "urlset"}:
        raise ValueError("Líder: sitemap con raíz inesperada")
    locations = [node.text for node in root.iter() if node.tag.rsplit("}", 1)[-1] == "loc" and node.text]
    if not locations:
        raise ValueError("Líder: sitemap sin URLs")
    return locations


def _page_evidence(html: str) -> str:
    """Muestra acotada para que el cero quede legible en scrape_runs.error."""
    page = HTMLParser(html)
    title = page.css_first("title")
    types: set[str] = set()
    for script in page.css('script[type="application/ld+json"]'):
        try:
            value = json.loads(script.text() or "")
        except json.JSONDecodeError:
            continue
        items = value if isinstance(value, list) else [value]
        if items and isinstance(items[0], list):
            items = [nested for group in items for nested in group]
        for item in items:
            if isinstance(item, dict) and isinstance(item.get("@type"), str):
                types.add(item["@type"])
    body = page.css_first("body")
    sample = (body.text(separator=" ", strip=True) if body else html)[:120]
    sample = " ".join(sample.split())
    return (
        f"status=200|206 bytes={len(html.encode('utf-8'))} "
        f"title={json.dumps(title.text(strip=True)[:80] if title else None, ensure_ascii=False)} "
        f"jsonld={','.join(sorted(types)) or '-'} "
        f"body={json.dumps(sample, ensure_ascii=False)}"
    )


def product_from_page(html: str, url: str, category: CategoryRef, scraped_at: datetime) -> RawProduct | None:
    sku = urlsplit(url).path.rstrip("/").split("/")[-1]
    if not GTIN_RE.fullmatch(sku):
        raise ValueError(f"Líder: URL sin EAN: {url}")

    page = HTMLParser(html)
    product = None
    for script in page.css('script[type="application/ld+json"]'):
        try:
            data = json.loads(script.text() or "")
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict) and data.get("@type") == "Product":
            product = data
            break
    if not isinstance(product, dict):
        # Una ficha sin bloque `Product` se SALTEA en vez de tirar la llave, y es
        # la misma decisión que ya se tomó con el 404 de más abajo. Medido el
        # 2026-11-17 sobre las 26 URLs que el sitemap da para las dos llaves:
        # **21 traen `Product`, 4 dan HTTP 404 y 1 trae `ProductGroup`** —una
        # ficha de variantes, con su `@type` dentro de una lista—.
        #
        # Y esa ficha es **intermitente**, que es lo que vuelve esta decisión
        # obligatoria: sobre la misma URL dio 3 de 3 `ProductGroup`, después una
        # vez `Product`, después 5 de 5 `ProductGroup`. Ocho de nueve. Con un
        # `raise` la llave fallaría en ~9 de cada 10 pasadas y sin patrón.
        #
        # Si levantara `ValueError`, esa única ficha dejaría la llave entera en
        # `failed` y la tienda otra vez en cero: el 11-nov pasó exactamente eso,
        # 2 corridas perdidas por este mensaje. Y el caso que de verdad importa
        # —que Líder migre TODO a `ProductGroup`— no queda sin red: los items
        # caerían a ~0 y el canario lo marca contra la historia de la llave, que
        # es su trabajo. El adaptador tolera una ficha; la pasada entera la
        # vigila el canario.
        logger.warning("Líder: ficha sin Product JSON-LD, se saltea: %s", url)
        return None
    if str(product.get("sku")) != sku:
        raise ValueError(f"Líder: SKU de ficha no coincide con sitemap: {url}")

    offers = product.get("offers")
    if not isinstance(offers, list) or len(offers) != 1 or not isinstance(offers[0], dict):
        raise ValueError(f"Líder: offers inesperado: {url}")
    offer = offers[0]
    availability = offer.get("availability")
    if availability == "https://schema.org/OutOfStock":
        # Las fichas agotadas no declaran precio: no hay observación monetaria.
        return None
    if availability != "https://schema.org/InStock" or offer.get("priceCurrency") != "CLP":
        raise ValueError(f"Líder: stock o moneda inesperados: {url}")
    try:
        price = Decimal(str(offer["price"]))
    except (KeyError, InvalidOperation) as exc:
        raise ValueError(f"Líder: precio ausente o inválido: {url}") from exc
    if price != price.to_integral_value() or not 0 < price <= MAX_PLAUSIBLE_CLP:
        raise ValueError(f"Líder: precio fuera de rango: {url}")

    name = product.get("name")
    if not isinstance(name, str) or not name.strip():
        raise ValueError(f"Líder: ficha sin nombre: {url}")
    brand = product.get("brand")
    brand_name = brand.get("name") if isinstance(brand, dict) else None
    return RawProduct(
        store_slug="lider",
        store_sku=sku,
        url=url,
        name=name.strip(),
        price_effective=price,
        scraped_at=scraped_at,
        brand=brand_name if isinstance(brand_name, str) else None,
        gtin=gtin_desde_sku(sku),
        category_path=category.store_key,
        image_url=product.get("image") if isinstance(product.get("image"), str) else None,
        raw_payload={"product": product},
    )


class LiderAdapter:
    slug = "lider"
    rate_limit_rps = 1.0

    def __init__(
        self, http: HttpClient, categories: Sequence[CategoryRef], probe_state: object = _AUTO_PROBE,
        cache_state: object = _AUTO_PROBE,
    ) -> None:
        self._http = http
        self._categories = categories
        self._urls: dict[str, list[str]] | None = None
        self._probe_key_needed = False
        self._probe_loaded = False
        self._probe_state: _ProbeState | None = None
        # El runner solo pasa (http, categories). Los tests con HTTP simulado
        # no abren una conexión por accidente; --dry-run no muta el estado.
        dsn = os.environ.get("TEST_DATABASE_URL") or os.environ.get("DATABASE_URL")
        persistent = isinstance(http, HttpClient) and dsn and "--dry-run" not in sys.argv
        if probe_state is _AUTO_PROBE:
            self._probe = (
                _DbProbeState(dsn) if persistent else None
            )
        else:
            self._probe = probe_state
        self._cache = (_DbDiscoveryCache(dsn) if persistent else None) if cache_state is _AUTO_PROBE else cache_state

    def categories(self) -> Sequence[CategoryRef]:
        return self._categories

    async def _load_urls(self) -> dict[str, list[str]]:
        if self._urls is not None:
            return self._urls
        active_keys = {category.store_key for category in self._categories}
        keys = active_keys | ({PROBE_KEY} if self._probe_key_needed else set())
        urls = {key: [] for key in keys}
        seen: set[str] = set()
        snapshot = None
        if self._cache is not None:
            try:
                snapshot = await self._cache.load()
            except Exception:
                logger.exception("Líder: no se pudo leer caché de descubrimiento; recorrido completo")
        complete = bool(snapshot and all(
            key in snapshot.urls_by_key and (key not in active_keys or snapshot.urls_by_key[key])
            for key in keys
        ))
        conditional = snapshot.last_modified if complete else None
        request_headers = {"If-Modified-Since": conditional} if conditional else None
        response_headers: dict[str, str] = {}
        try:
            if self._cache is not None:
                index_body, response_headers = await self._http.get_with_headers(
                    INDEX_URL, rps=self.rate_limit_rps, headers=request_headers
                )
            else:
                index_body = await self._http.get_text(INDEX_URL, rps=self.rate_limit_rps)
        except FetchError as exc:
            if exc.status_code != 304 or not conditional or snapshot is None:
                raise
            self._urls = {key: list(snapshot.urls_by_key[key]) for key in keys}
            logger.info("Líder: siteindex 304; se reutilizan %d llaves", len(keys))
            return self._urls
        try:
            index = sitemap_locations(index_body)
        except (ValueError, ET.ParseError) as exc:
            raise ValueError(f"Líder: siteindex inválido {_page_evidence(index_body)}") from exc
        maps = [u for u in index if PRODUCT_SITEMAP_RE.fullmatch(u)]
        if not maps:
            raise ValueError(
                f"Líder: siteindex sin productSitemap {_page_evidence(index_body)}"
            )
        locations_seen = 0
        sample_location = ""
        for sitemap_url in maps:
            sitemap_body = await self._http.get_text(sitemap_url, rps=self.rate_limit_rps)
            try:
                locations = sitemap_locations(sitemap_body)
            except (ValueError, ET.ParseError) as exc:
                raise ValueError(
                    f"Líder: sitemap inválido {_page_evidence(sitemap_body)} url={sitemap_url}"
                ) from exc
            locations_seen += len(locations)
            if not sample_location:
                sample_location = locations[0][:120]
            for url in locations:
                parts = urlsplit(url)
                path = parts.path.split("/")
                if parts.scheme != "https" or parts.netloc != HOST or len(path) < 4 or path[1] != "ip":
                    continue
                key = path[2]
                sku = path[-1]
                if key in urls and GTIN_RE.fullmatch(sku) and sku not in seen:
                    urls[key].append(url)
                    seen.add(sku)
        for key in active_keys:
            items = urls[key]
            if not items:
                raise ValueError(
                    f"Líder: sitemap sin productos para {key} status=200|206 "
                    f"index_bytes={len(index_body.encode('utf-8'))} "
                    f"maps={len(maps)} urls={locations_seen} sample_url={sample_location}"
                )
        if self._cache is not None:
            last_modified = next(
                (value for name, value in response_headers.items() if name.lower() == "last-modified"),
                None,
            )
            try:
                await self._cache.save(_DiscoverySnapshot(last_modified, urls))
            except Exception:
                # El recorrido ya terminó: perder la caché no pierde los precios.
                logger.exception("Líder: no se pudo guardar caché de descubrimiento")
        self._urls = urls
        return urls

    async def _run_probe(self, state: _ProbeState, current_urls: list[str]) -> None:
        # El snapshot se congela durante el ciclo: cambiar el sitemap entre
        # pasadas no puede hacer saltar un grupo de 100 ni repetirlo.
        snapshot = state.urls if state.next_offset < len(state.urls) else tuple(sorted(current_urls))
        offset = state.next_offset if snapshot == state.urls else 0
        batch = snapshot[offset:offset + PROBE_SIZE]
        if not batch:
            logger.warning("Líder: sondeo sin URLs de %s", PROBE_KEY)
            return
        category = CategoryRef("supermercado", PROBE_KEY)
        signal = False
        for url in batch:
            try:
                html = await self._http.get_text(
                    url, rps=self.rate_limit_rps,
                    headers={"User-Agent": BROWSER_USER_AGENT},
                )
            except FetchError as exc:
                if exc.status_code == 404:
                    continue
                raise
            if re.search(r"<title[^>]*>\s*Robot or human\?", html[:10000], re.I):
                continue
            try:
                product = product_from_page(html, url, category, datetime.now(timezone.utc))
            except ValueError as exc:
                logger.warning("Líder: ficha inválida en sondeo %s: %s", url, exc)
                continue
            if product is not None:
                signal = True
        if self._probe is not None:
            await self._probe.finish(snapshot, offset + len(batch), signal)
        logger.info(
            "Líder sondeo key=%s offset=%d total=%d pedidas=%d señal=%s",
            PROBE_KEY, offset, len(snapshot), len(batch), signal,
        )

    async def discover(self, category: CategoryRef) -> AsyncIterator[RawProduct]:
        if not self._probe_loaded and self._probe is not None:
            self._probe_loaded = True
            try:
                self._probe_state = await self._probe.load()
            except Exception:
                # Fallar el estado del sondeo no debe perder precios de aceites.
                logger.exception("Líder: no se pudo leer el estado del sondeo")
            self._probe_key_needed = bool(self._probe_state and self._probe_state.paused)
        urls = (await self._load_urls())[category.store_key]
        if category.store_key == PROBE_ANCHOR and self._probe_state and self._probe_state.paused:
            try:
                await self._run_probe(self._probe_state, (self._urls or {}).get(PROBE_KEY, []))
            except Exception:
                # El cursor no avanza en un lote incompleto; el siguiente turno
                # reintenta el grupo. Aceites conserva su propia ingesta.
                logger.exception("Líder: sondeo interrumpido; se reintentará")
        found = 0
        missing = 0
        without_price = 0
        blocked = 0
        blocked_sample = ""
        sample = ""
        for url in urls:
            try:
                # 2026-11-11: el UA identificable recibe HTTP 200 en /blocked
                # ("Robot or human?") para las fichas /ip/. El UA de navegador
                # abrió ambos controles 4/4 veces; los sitemaps siguen con el UA
                # identificable, que ya funcionaba en producción.
                html = await self._http.get_text(
                    url, rps=self.rate_limit_rps,
                    headers={"User-Agent": BROWSER_USER_AGENT},
                )
            except FetchError as exc:
                if exc.status_code == 404:
                    logger.warning("Líder: ficha ausente del sitemap: %s", url)
                    missing += 1
                    continue
                raise
            if re.search(r"<title[^>]*>\s*Robot or human\?", html[:10000], re.I):
                # El muro devuelve HTTP exitoso y puede alternar con una ficha
                # real en la misma URL. Conservamos las otras fichas y al final
                # marcamos la llave partial, nunca ok con cobertura incompleta.
                blocked += 1
                if not blocked_sample:
                    blocked_sample = f"{_page_evidence(html)} url={url}"
                continue
            product = product_from_page(html, url, category, datetime.now(timezone.utc))
            if product is not None:
                found += 1
                yield product
            else:
                without_price += 1
                if not sample or "Robot or human?" in html[:10000]:
                    sample = f"{_page_evidence(html)} url={url}"
        if category.store_key == PROBE_KEY and self._probe is not None:
            # Un recorrido completo que rinde menos que `PROBE_MIN_YIELD` vuelve
            # al sondeo: lo que decide no es si encontró algo, es si encontró lo
            # suficiente para justificar los ~27 min que cuesta recorrerlo. Un
            # error que cortó el loop antes de aquí deja la llave activa, igual
            # que antes. Sin URLs cuenta como cero y no divide.
            rendimiento = found / len(urls) if urls else 0.0
            if rendimiento < PROBE_MIN_YIELD:
                await self._probe.pause_after_low_yield()
        if blocked:
            raise ValueError(
                f"Líder muro key={category.store_key} urls={len(urls)} "
                f"ok={found} 404={missing} muro={blocked} {blocked_sample}"
            )
        if not found:
            # El canario marca cero, pero su mensaje genérico no guarda por qué.
            # Una excepción corta y acotada persiste en scrape_runs.error, aun
            # cuando el HTML válido era un muro HTTP 200 o cambió de estructura.
            raise ValueError(
                f"Líder cero key={category.store_key} urls={len(urls)} "
                f"404={missing} sin_precio={without_price} {sample or 'sin cuerpo HTTP exitoso'}"
            )
