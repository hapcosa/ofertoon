"""Volkanica: vestuario outdoor Shopify, una serie por talla/color.

En 174/286 productos de la colección `vestuario` cambia el precio entre
variantes. Elegir la talla más barata movería el precio de la misma serie cuando
cambia el stock. El default de Shopify (una serie por variante) conserva la
identidad del precio ofrecido.
"""

from scrapers.stores.shopify_family import _ShopifyFamilyAdapter


class VolkanicaAdapter(_ShopifyFamilyAdapter):
    slug = "volkanica"
    base_url = "https://www.volkanica.cl"
    rate_limit_rps = 0.5
    emitir_por_producto = False
