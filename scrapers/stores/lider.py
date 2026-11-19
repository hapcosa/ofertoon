"""Líder: sitemaps públicos de www.lider.cl y fichas /ip/.

Desde el 13-nov el índice fusiona ~1.031 sitemaps de todo lider.cl: recorrerlos
para dos llaves cuesta al menos 17 min por pasada. La cobertura y el presupuesto
se miden antes de ampliar las llaves; ver research/2026-11-17/LIDER_sitemaps.md.
"""
from __future__ import annotations

import json
import logging
import re
import xml.etree.ElementTree as ET
from collections.abc import AsyncIterator, Sequence
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from urllib.parse import urlsplit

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

    def __init__(self, http: HttpClient, categories: Sequence[CategoryRef]) -> None:
        self._http = http
        self._categories = categories
        self._urls: dict[str, list[str]] | None = None

    def categories(self) -> Sequence[CategoryRef]:
        return self._categories

    async def _load_urls(self) -> dict[str, list[str]]:
        if self._urls is not None:
            return self._urls
        keys = {category.store_key for category in self._categories}
        urls = {key: [] for key in keys}
        seen: set[str] = set()
        index_body = await self._http.get_text(INDEX_URL, rps=self.rate_limit_rps)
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
        for key, items in urls.items():
            if not items:
                raise ValueError(
                    f"Líder: sitemap sin productos para {key} status=200|206 "
                    f"index_bytes={len(index_body.encode('utf-8'))} "
                    f"maps={len(maps)} urls={locations_seen} sample_url={sample_location}"
                )
        self._urls = urls
        return urls

    async def discover(self, category: CategoryRef) -> AsyncIterator[RawProduct]:
        urls = (await self._load_urls())[category.store_key]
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
