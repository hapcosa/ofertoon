"""Space Store: primera tajada Shopify de calcetines.

La colección completa entregó 632 productos el 2026-11-09. Seis sets de
regalo cuyo título no nombra la prenda sí incluyen calcetines según su
`body_html` en `products.json`; se emite la colección completa. Las variantes
son talles y gana la disponible más barata. Otros rubros requieren taxonomía.
"""
from scrapers.stores.shopify_family import _ShopifyFamilyAdapter


class SpacestoreAdapter(_ShopifyFamilyAdapter):
    slug = "spacestore"
    base_url = "https://spacestore.cl"
    rate_limit_rps = 0.5
    emitir_por_producto = True
    # Identificador de la tienda en las 632 filas, no marca del fabricante.
    non_brand_vendors = frozenset({"space store"})
