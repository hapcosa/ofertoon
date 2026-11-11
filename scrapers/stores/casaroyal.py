"""Casa Royal: almacenamiento VTEX medido el 10 de noviembre de 2026.

La llave 3/27 contiene almacenamiento; la categoría 3/28 solapa dos productos.
Solo se conecta 3/27 para mantener una serie por SKU.
"""

from scrapers.stores.vtex_family import _VtexFamilyAdapter


class CasaRoyalAdapter(_VtexFamilyAdapter):
    slug = "casaroyal"
    base_url = "https://www.casaroyal.cl"
    rate_limit_rps = 0.5
