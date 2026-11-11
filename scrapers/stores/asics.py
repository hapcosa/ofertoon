"""ASICS Chile: vestuario VTEX, una serie de precio por talla (SKU)."""

from scrapers.stores.vtex_family import _VtexFamilyAdapter


class AsicsAdapter(_VtexFamilyAdapter):
    slug = "asics"
    base_url = "https://www.asics.cl"
    rate_limit_rps = 0.5
    emitir_por_item = True
