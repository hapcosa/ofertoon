"""Space Store: primera tajada de calcetines en el catálogo Shopify público.

La colección completa tenía 632 productos el 2026-11-09. Seis sets de regalo
no identificaban su contenido en el título y sus fichas respondieron 429 al
intentar verificarlas; se emiten solo los 626 títulos que nombran la prenda.
Los talles comparten serie por producto y gana el talle disponible más barato.
No se extrapola esta regla a otras colecciones de Space Store.
"""
from __future__ import annotations

import re
import unicodedata
from collections.abc import AsyncIterator

from scrapers.base import CategoryRef, RawProduct
from scrapers.stores.shopify_family import _ShopifyFamilyAdapter


_PRENDA = re.compile(r"\b(?:calcetin(?:es)?|calceta(?:s)?|soquete(?:s)?|media(?:s)?)\b")


def _es_calcetin(title: str) -> bool:
    folded = "".join(
        char for char in unicodedata.normalize("NFKD", title.casefold())
        if not unicodedata.combining(char)
    )
    return bool(_PRENDA.search(folded))


class SpacestoreAdapter(_ShopifyFamilyAdapter):
    slug = "spacestore"
    base_url = "https://spacestore.cl"
    rate_limit_rps = 0.5
    emitir_por_producto = True
    non_brand_vendors = frozenset({"space store"})

    async def discover(self, category: CategoryRef) -> AsyncIterator[RawProduct]:
        if category.store_key != "calcetines":
            raise ValueError(f"Spacestore: llave sin taxonomía verificada: {category.store_key!r}")
        async for product in super().discover(category):
            if _es_calcetin(product.name):
                yield product
