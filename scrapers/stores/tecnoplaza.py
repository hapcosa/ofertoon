"""TecnoPlaza: audio WooCommerce, sin presentadores mal categorizados.

El 10 de noviembre de 2026 la categoría 58 incluyó cuatro presentadores de
diapositivas que no pertenecen a `tecno-audio`. No existe subcategoría para
separarlos; se omiten al leer la única llave conectada.
"""

from collections.abc import AsyncIterator

from scrapers.base import CategoryRef, RawProduct
from scrapers.stores.woo_family import _WooFamilyAdapter


class TecnoPlazaAdapter(_WooFamilyAdapter):
    slug = "tecnoplaza"
    base_url = "https://tecnoplaza.cl"
    rate_limit_rps = 0.5

    async def discover(self, category: CategoryRef) -> AsyncIterator[RawProduct]:
        async for product in super().discover(category):
            if "presentador" in product.name.casefold():
                continue
            yield product
