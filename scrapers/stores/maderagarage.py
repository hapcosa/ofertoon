"""Madera Garage: catálogo completo de taller/carpintería vía MCP Jumpseller.

El host final lleva `www.`: el dominio desnudo redirige el POST con HTTP 301.
La única llave `all` evita solapar categorías y vitrinas de la tienda.
"""

from scrapers.stores.jumpseller_family import _JumpsellerFamilyAdapter


class MaderaGarageAdapter(_JumpsellerFamilyAdapter):
    slug = "maderagarage"
    base_url = "https://www.maderagarage.cl"
