"""Familia Jumpseller: el catálogo por el **MCP server** de la tienda.

Jumpseller expone un MCP server de storefront en `{base}/api/mcp`, y lo anuncia
él mismo en un comentario de la primera línea de su `robots.txt`:

    # MCP endpoint: https://www.todoparasumascota.cl/api/mcp

No es una API privada adivinada: es un endpoint público, **sin credenciales**,
que habla **JSON-RPC 2.0 sobre POST**. `initialize` devuelve
`jumpseller_storefront 0.1.0` y `tools/list` expone siete herramientas, de las
que esta familia usa una: **`list_products`**, con `page` y `limit` (máx 100).

**Por qué esta familia existe y no un adaptador por tienda**: seis candidatas
medidas comparten la plataforma —tres de mascotas y tres de artesanos— y el
endpoint es idéntico en todas. Investigación en
`research/2026-11-10/MCP_JUMPSELLER.md`.

Lo que trae y pocas familias del repo tienen juntas:

- **`price` es entero en CLP en el 100% de los casos** (3.294 de 3.294 medidos),
  así que no tiene la trampa de `currency_minor_unit` de la Store API de Woo.
  Igual se valida: llega como `float` de JSON y un no entero se descarta en vez
  de redondearse (regla 3).
- **`stock_available` es stock real**, y la prueba de que la herramienta no lo
  filtra es que devuelve `false`: 1.216 de 2.324 en `biopetshop` y 669 de 865 en
  `todoparasumascota`. ⚠️ Ojo con la descripción de `list_products`, que dice
  "List **available** products": ese "available" es *publicado*, no *con stock*.
- 🟢 **`barcode`, o sea GTIN** — y hay que distinguir dos números, porque yo
  los confundí primero. **Cobertura cruda del campo**: 89,6% en
  `todoparasumascota`, 73,3% en `lamascota`, 0,1% en `biopetshop`.
  **GTIN usable después de `barcode_limpio` + `normalize_gtin`**, medido sobre
  las filas que la familia emite de verdad: **87,9%**, **61,2%** y **0,3%**. Ninguna otra familia
  del repo aporta nada en esta vertical (Shopify: 0 de 9.773 variantes; Woo:
  ningún atributo de EAN), así que incluso el 51,8% es todo lo que hay.

  ✅ **La brecha era un apóstrofo, y está despojado** (`barcode_limpio`, ver su
  docstring). De los 775 barcodes de `todoparasumascota`, 313 venían con el
  prefijo de planilla `'742832770620` y `normalize_gtin` los descartaba. Medido
  con el adaptador real antes y después: **448 → 760 GTIN usables, +312**.
  Lo que queda descartado son 15 (1,9%): 11 con **espacios internos** y 4 con
  largos 7, 11 y 15 — ver `barcode_limpio` para por qué los espacios no se
  tocan acá.

  **Pero es por tienda y no por plataforma**: `biopetshop` trae 10 GTIN usables
  en 2.959 filas, así que hay que medirlo en cada una.

UNA FILA POR VARIANTE CUANDO HAY VARIANTES, Y ESO SE MIDIÓ
----------------------------------------------------------

Es la misma pregunta que `shopify_family` resolvió con un flag por tienda, pero
acá **el dato la contesta solo** y por eso no hay flag:

- Las variantes traen **`price`, `stock_available`, `sku` y `barcode` propios**.
- Y los precios **difieren de verdad**: de 1.248 variantes de `biopetshop`,
  **378 (30,3%)** tienen un precio distinto del producto. No es el caso de Lippi
  —donde la variante es el talle y solo 0,6% difería—: acá la variante es el
  formato (el kilaje del saco), como en Prat.
- La mayoría de los productos **no tiene variantes**: 1.711 de 2.324 en
  `biopetshop`, y **865 de 865** en `todoparasumascota`. Esos emiten una fila.

⚠️ **El `store_sku` de una variante lleva prefijo `v`** porque los GID de
Jumpseller vienen de **dos secuencias distintas** (`gid://jumpseller/Product/…`
y `gid://jumpseller/ProductVariant/…`) y un id de producto podría coincidir
numéricamente con uno de variante. Sin el prefijo, dos listings distintos
podrían pelearse la misma serie. Es una decisión de esta familia y no un
descuido: `shopify_family` no lo necesita porque ahí se emite por variante o por
producto, nunca mezclado en la misma tienda.
"""
from __future__ import annotations

import json
import logging
from collections.abc import AsyncIterator, Sequence
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Any

from catalog.normalize import clean_text, normalize_brand, normalize_gtin
from scrapers.base import CategoryRef, RawProduct
from scrapers.http import HttpClient

logger = logging.getLogger(__name__)

#: Tope que `list_products` acepta en `limit` (lo declara su propio inputSchema).
PAGE_SIZE = 100

#: El transporte Streamable HTTP puede contestar JSON plano o SSE. Se piden los
#: dos y `_desempaquetar` resuelve cuál vino.
RPC_HEADERS = {
    "Accept": "application/json, text/event-stream",
    "Content-Type": "application/json",
}

#: Versión del protocolo que el server declara en `initialize`. Se manda la
#: misma: un MCP server puede negociar hacia abajo, pero mandar algo que no
#: conoce es pedirle que adivine.
PROTOCOL_VERSION = "2024-11-05"


class NotAListingPage(RuntimeError):
    """La tienda no devolvió productos en la página 1.

    Igual que en las familias Woo y Shopify, una lista vacía es ambigua —fin de
    catálogo o llave inexistente— y se distingue por el número de página.
    """


class MCPError(RuntimeError):
    """El MCP contestó un error JSON-RPC, o algo que no es JSON-RPC.

    Es distinto de `NotAListingPage`: acá la herramienta falló, no devolvió
    cero productos. Un `isError` que se tragara como "catálogo vacío" dejaría la
    llave en `ok` con cero items, que es el falso verde que el canario no ve.
    """


def _desempaquetar(raw: str) -> dict[str, Any]:
    """El cuerpo de una respuesta JSON-RPC, venga en JSON plano o en SSE."""
    texto = raw.strip()
    if texto.startswith("event:") or texto.startswith("data:"):
        for linea in texto.splitlines():
            if linea.startswith("data:"):
                texto = linea[5:].strip()
                break
    try:
        payload = json.loads(texto)
    except json.JSONDecodeError as exc:
        raise MCPError(f"la respuesta no es JSON: {raw[:120]!r}") from exc
    if not isinstance(payload, dict):
        raise MCPError(f"la respuesta no es un objeto JSON-RPC: {raw[:120]!r}")
    if payload.get("error"):
        raise MCPError(f"error JSON-RPC: {payload['error']}")
    return payload


def _contenido(payload: dict[str, Any]) -> Any:
    """El resultado de un `tools/call`, que viaja como texto dentro de `content`."""
    result = payload.get("result") or {}
    if result.get("isError"):
        raise MCPError(f"la herramienta falló: {str(result)[:200]}")
    for bloque in result.get("content") or []:
        if bloque.get("type") == "text":
            try:
                return json.loads(bloque["text"])
            except json.JSONDecodeError:
                return bloque["text"]
    return result.get("structuredContent")


def parse_price(raw: Any) -> Decimal | None:
    """Precio a CLP entero.

    Llega como `float` de JSON (`19990.0`). Un valor no entero se **descarta** en
    vez de redondearse: el sistema guarda CLP enteros en todas sus capas y
    redondear inventaría un precio que la tienda no publica (regla 3). Medido:
    3.294 de 3.294 precios son enteros, así que esta rama no debería activarse —
    y si se activa, es una señal de que la plataforma cambió.
    """
    if raw is None:
        return None
    try:
        valor = Decimal(str(raw))
    except (InvalidOperation, ValueError):
        return None
    if valor != valor.to_integral_value():
        logger.warning("precio_no_entero valor=%r", raw)
        return None
    entero = valor.to_integral_value()
    return entero if entero > 0 else None


def _id_numerico(gid: Any) -> str | None:
    """`gid://jumpseller/Product/18211087` → `18211087`."""
    texto = clean_text(gid)
    if not texto:
        return None
    cola = texto.rsplit("/", 1)[-1]
    return cola if cola.isdigit() else None


def barcode_limpio(raw: Any) -> str | None:
    """Despoja el apóstrofo con que una planilla prefija los códigos.

    **Esto no toca la identidad del producto**: no cambia qué es un GTIN ni qué
    largos se aceptan —eso vive en `normalize_gtin` y sigue intacto— sino que
    limpia un artefacto de exportación de la plataforma, que es exactamente lo
    que un adaptador hace con un campo crudo.

    Medido el 2026-11-11 sobre el catálogo completo de las tres tiendas:

    - El apóstrofo aparece **solo en `barcode`** y **solo en
      `todoparasumascota`** (313 de 865 productos). No está en `sku`, `name`,
      `brand`, `price`, `compare_at_price` ni `weight`, ni en el nivel de
      variante, ni en las otras dos tiendas.
    - De esos 313, **312 son GTIN válidos en cuanto se les quita el apóstrofo**:
      el campo pasa de **448 (51,8%) a 760 (87,9%)** de GTIN usable.

    Es el prefijo clásico de "tratar como texto" de una planilla, puesto para que
    no reformatee el número — y **ningún GTIN legítimo contiene un apóstrofo**,
    así que despojarlo no tiene falso positivo posible. Se despoja de los **dos
    extremos** porque hay al menos un caso medido que lo trae en los dos
    (`'7 66501 00021 4'`), y por la misma razón: un apóstrofo no pertenece al
    campo en ninguna posición.

    ⚠️ **Lo que NO hace, y queda medido para que se decida aparte**: quedan 15
    barcodes que `normalize_gtin` sigue descartando, y 11 de ellos traen
    **espacios internos** (`'7 66501 00021 4'`, el EAN impreso con los
    separadores de grupo). Limpiar eso recuperaría un 1,4% más. No se hace acá
    porque el encargo era el apóstrofo y porque quitar espacios internos de un
    campo numérico es una transformación distinta — en otra tienda podría unir
    dos números que no eran uno. Los otros 4 son largos 7, 11 y 15, que no son
    GTIN de ninguna forma.
    """
    if raw is None:
        return None
    texto = str(raw).strip().strip("'").strip()
    return texto or None


def _imagen(entry: dict[str, Any]) -> str | None:
    imagenes = entry.get("images")
    if isinstance(imagenes, list) and imagenes:
        primera = imagenes[0]
        if isinstance(primera, dict):
            return clean_text(primera.get("url") or primera.get("src"))
        return clean_text(primera)
    return None


def _fila(
    *,
    store_slug: str,
    category: CategoryRef,
    scraped_at: datetime,
    producto: dict[str, Any],
    store_sku: str,
    url: str,
    nombre: str,
    precio: Decimal,
    antes: Decimal | None,
    sku: str | None,
    barcode: Any,
    en_stock: bool,
    imagen: str | None,
    payload: dict[str, Any],
) -> RawProduct:
    return RawProduct(
        store_slug=store_slug,
        store_sku=store_sku,
        url=url,
        name=nombre,
        price_effective=precio,
        price_normal=antes,
        # Jumpseller no tiene concepto de tarjeta de la casa.
        price_card=None,
        brand=normalize_brand(clean_text(producto.get("brand"))),
        model=None,
        # `barcode_limpio` despoja el apóstrofo de planilla; `normalize_gtin`
        # decide si lo que queda es un GTIN y descarta el caso de la tienda que
        # rellena el campo con su propio SKU interno.
        gtin=normalize_gtin(barcode_limpio(barcode), sku),
        category_path=category.slug,
        image_url=imagen,
        claimed_discount=None,
        in_stock=en_stock,
        scraped_at=scraped_at,
        raw_payload=payload,
    )


def parse_listing(
    payload: Any,
    *,
    store_slug: str,
    category: CategoryRef,
    scraped_at: datetime,
) -> list[RawProduct]:
    """Convierte la respuesta de `list_products` en productos.

    Acepta las dos formas en que el MCP envuelve el catálogo: una lista de
    `{"product": {...}}` y una lista de productos pelados. Las dos se vieron en
    vivo, así que soportar una sola sería frágil.
    """
    if isinstance(payload, dict):
        crudos = payload.get("products") or payload.get("items") or []
    elif isinstance(payload, list):
        crudos = payload
    else:
        return []

    productos: list[RawProduct] = []
    for item in crudos:
        if not isinstance(item, dict):
            continue
        entry = item.get("product") if isinstance(item.get("product"), dict) else item

        producto_id = _id_numerico(entry.get("id"))
        nombre = clean_text(entry.get("name"))
        url = clean_text(entry.get("url") or entry.get("permalink"))
        if not producto_id or not nombre or not url:
            continue

        imagen = _imagen(entry)
        variantes = entry.get("variants")
        variantes = variantes if isinstance(variantes, list) else []

        if variantes:
            # Una fila por variante: traen precio y stock propios, y 30,3% de
            # los precios difieren del producto. Ver el docstring del módulo.
            for variante in variantes:
                if not isinstance(variante, dict):
                    continue
                variante_id = _id_numerico(variante.get("id"))
                precio = parse_price(variante.get("price"))
                if not variante_id or precio is None:
                    continue
                antes = parse_price(variante.get("compare_at_price"))
                if antes is not None and antes <= precio:
                    antes = None
                sku = clean_text(variante.get("sku"))
                productos.append(
                    _fila(
                        store_slug=store_slug,
                        category=category,
                        scraped_at=scraped_at,
                        producto=entry,
                        # El prefijo `v` separa las dos secuencias de GID. Ver el
                        # docstring del módulo.
                        store_sku=f"{producto_id}v{variante_id}",
                        url=url,
                        nombre=nombre,
                        precio=precio,
                        antes=antes,
                        sku=sku,
                        barcode=variante.get("barcode"),
                        en_stock=bool(variante.get("stock_available")),
                        imagen=clean_text(variante.get("image")) or imagen,
                        payload=variante,
                    )
                )
            continue

        precio = parse_price(entry.get("price"))
        if precio is None:
            continue
        antes = parse_price(entry.get("compare_at_price"))
        if antes is not None and antes <= precio:
            antes = None
        productos.append(
            _fila(
                store_slug=store_slug,
                category=category,
                scraped_at=scraped_at,
                producto=entry,
                store_sku=producto_id,
                url=url,
                nombre=nombre,
                precio=precio,
                antes=antes,
                sku=clean_text(entry.get("sku")),
                barcode=entry.get("barcode"),
                en_stock=bool(entry.get("stock_available")),
                imagen=imagen,
                payload=entry,
            )
        )

    return productos


class _JumpsellerFamilyAdapter:
    """Base compartida. Las subclases solo fijan slug y host.

    ⚠️ **El host importa**: `biopetshop.cl` y `todoparasumascota.cl` contestan
    **301** en `/api/mcp` y recién el `www.` da el endpoint. El `HttpClient`
    sigue redirects, pero un 301 en un POST puede degradarse a GET según el
    cliente, así que **el `base_url` de cada subclase lleva el host final** y no
    se confía en la redirección.
    """

    slug: str = ""
    #: Ninguna de las seis declara `Crawl-delay` en su bloque `User-agent: *`
    #: (re-medido el 2026-11-10, volcando el robots completo), así que rige el
    #: default conservador de la familia.
    rate_limit_rps: float = 0.5
    base_url: str = ""
    #: 100 por página × 40 = 4.000 productos, más del doble del catálogo más
    #: grande medido (2.324 en biopetshop), y un techo si la tienda deja de
    #: respetar `page` y sirve la primera para siempre.
    max_pages: int = 40

    def __init__(self, http: HttpClient, categories: Sequence[CategoryRef]) -> None:
        self._http = http
        self._categories = tuple(categories)

    def categories(self) -> Sequence[CategoryRef]:
        return self._categories

    @property
    def _endpoint(self) -> str:
        return f"{self.base_url}/api/mcp"

    async def _rpc(self, metodo: str, params: dict[str, Any]) -> dict[str, Any]:
        cuerpo = {"jsonrpc": "2.0", "id": 1, "method": metodo, "params": params}
        raw = await self._http.post_json(
            self._endpoint, cuerpo, rps=self.rate_limit_rps, headers=RPC_HEADERS
        )
        return _desempaquetar(raw)

    async def _pagina(self, category: CategoryRef, page: int) -> Any:
        """Una página de `list_products`.

        `store_key` es el **permalink de categoría** cuando filtra, o la cadena
        vacía / `all` para el catálogo entero — que es lo que las tres tiendas de
        mascotas usan, porque sus llaves cross-listan por especie × tipo × marca
        y la única disjunta consigo misma es el catálogo completo.
        """
        argumentos: dict[str, Any] = {"page": page, "limit": PAGE_SIZE}
        clave = (category.store_key or "").strip()
        if clave and clave.lower() != "all":
            argumentos["category"] = clave
        payload = await self._rpc("tools/call", {
            "name": "list_products",
            "arguments": argumentos,
        })
        return _contenido(payload)

    async def discover(self, category: CategoryRef) -> AsyncIterator[RawProduct]:
        seen: set[str] = set()
        page = 1

        while page <= self.max_pages:
            contenido = await self._pagina(category, page)
            scraped_at = datetime.now(timezone.utc)
            productos = parse_listing(
                contenido,
                store_slug=self.slug,
                category=category,
                scraped_at=scraped_at,
            )

            crudos = contenido if isinstance(contenido, list) else (
                (contenido or {}).get("products") or []
            )
            if not crudos:
                if page == 1:
                    raise NotAListingPage(
                        f"{self.slug}/{category.slug}: store_key="
                        f"{category.store_key!r} no devolvió productos"
                    )
                logger.debug(
                    "fin_de_catalogo store=%s categoria=%s pagina=%d",
                    self.slug, category.slug, page,
                )
                break

            fresh = 0
            for product in productos:
                if product.store_sku in seen:
                    continue
                seen.add(product.store_sku)
                fresh += 1
                yield product

            if fresh == 0:
                break
            # La última página viene incompleta: no hace falta pedir la siguiente
            # para descubrir que está vacía.
            if len(crudos) < PAGE_SIZE:
                break
            page += 1


class BiopetshopAdapter(_JumpsellerFamilyAdapter):
    """Bio Pet Shop. `store_key` = `all` (el catálogo entero).

    La más grande de las tres de mascotas: **2.324 productos en 24 requests**.

    - **Stock real y discrimina**: 1.216 agotados de 2.324 (**52,3%**).
    - 🔴 **Casi sin GTIN: 2 de 2.324 (0,1%).** Es la prueba de que el `barcode`
      es por tienda y no por plataforma — sus dos hermanas traen 73% y 90%.
    - **613 productos con variantes** (hasta 17), y es la única de las tres donde
      la granularidad por variante importa: de sus 1.248 variantes, **378
      (30,3%) tienen precio distinto del producto**.
    - **Orden estable**: dos recorridos de 300 productos, cobertura **1,0000**,
      cero duplicados y **el mismo orden**.
    - Sin centinelas: precio máximo observado $99.000 sobre el catálogo completo.
    - `compare_at_price` en 0,1%: el θ **no** se puede fijar midiendo acá.

    ⚠️ El host lleva `www.`: sin él, `/api/mcp` contesta 301.
    """

    slug = "biopetshop"
    base_url = "https://www.biopetshop.cl"


class TodoparasumascotaAdapter(_JumpsellerFamilyAdapter):
    """Todo Para Su Mascota. `store_key` = `all`.

    **865 productos en 9 requests**, y la que más GTIN aporta de todo el repo en
    esta vertical.

    - 🟢 **GTIN: 760 usables de 865 filas (87,9%)** — el mayor aporte de
      identidad del repo en esta vertical, por lejos. El campo crudo trae 775
      (89,6%) y la diferencia eran **313 barcodes con un apóstrofo de planilla**,
      que `barcode_limpio` ahora despoja: **448 → 760, +312 medido con el
      adaptador real**. Los 15 que quedan afuera son 11 con espacios internos y
      4 de largos 7, 11 y 15.
    - **Stock real**: 669 agotados de 865 (**77,3%**) — la tasa más alta de las
      tres, y conviene saberlo antes de calcular volumen de ofertas.
    - **Cero variantes** en los 865: todas sus filas son por producto.
    - **Orden estable**: cobertura 1,0000 en dos recorridos, mismo orden.
    - `compare_at_price` en 62,9%; precio máximo $300.000, sin centinelas.

    ⚠️ El host lleva `www.`: sin él, 301.
    """

    slug = "todoparasumascota"
    base_url = "https://www.todoparasumascota.cl"


class LamascotaAdapter(_JumpsellerFamilyAdapter):
    """La Mascota. `store_key` = `all`.

    La más chica: **105 productos en 2 requests**.

    🔴 **El stock de esta tienda hay que leerlo en la VARIANTE, no en el
    producto — y yo me equivoqué primero.** Mirando solo el nivel de producto,
    los 105 vienen con `stock_available: true` y escribí que la tienda "no lista
    sus agotados, patrón Urban Comercial". **Es falso**, y lo descubrió la
    corrida real de `discover()` contra el endpoint vivo, no el fixture: de sus
    **49 variantes, 20 están agotadas**. La tienda sí reporta lo que no tiene;
    lo reporta un nivel más abajo.

    Y el campo del producto se comporta como un **OR sobre las variantes**: no
    hay ni un producto con todas sus variantes agotadas, así que ninguno puede
    decir `false`. Con cero contraejemplos no puedo *probar* la regla de
    agregación, pero sí lo que importa: **leer solo el nivel de producto
    marcaría 20 variantes agotadas como disponibles**, y el detector publicaría
    algo que no se puede comprar. La familia lee la variante cuando hay
    variantes, y hay un test que lo afirma.

    La lección, y es la del repo: **el fixture pasaba en verde**. Lo que corrigió
    la conclusión fue correr el adaptador de verdad.

    - **GTIN: 85 usables de 139 filas (61,2%)**; el campo crudo trae 73,3% de
      los productos y las variantes aportan los suyos. **Sus barcodes no traen
      apóstrofo**, así que el despojo no la cambia — es un artefacto de
      `todoparasumascota`, no de la plataforma.
    - **23 productos con variantes** de 105.
    - **Orden estable**: cobertura 1,0000, mismo orden.
    - Precio máximo $109.990, sin centinelas. `compare_at_price` en 25,7%.
    - ⚠️ Su sitemap declara 371 URLs contra 105 productos: la diferencia son
      páginas y categorías, no catálogo faltante.
    """

    slug = "lamascota"
    base_url = "https://lamascota.cl"
