"""Comprueba seis sets ambiguos desde el JSON público de `calcetines`.

Ejecutar con `PYTHONPATH=. python research/2026-11-09/spacestore_descriptions.py`.
Usa TLS verificado, el User-Agent identificable y dos segundos entre páginas.
Se detiene ante el primer HTTP distinto de 200; no reintenta ni abre fichas.
"""
from __future__ import annotations

import json
import re
import time

import httpx
from selectolax.parser import HTMLParser

from scrapers.http import DEFAULT_USER_AGENT


IDS = {8452754178114, 8452749885506, 8452746674242,
       8452554358850, 8452554260546, 8452370989122}
BASE = "https://spacestore.cl/collections/calcetines/products.json?limit=250&page="


def main() -> None:
    found = set()
    with httpx.Client(headers={"User-Agent": DEFAULT_USER_AGENT},
                      follow_redirects=True, timeout=30, verify=True) as client:
        for page in (1, 2):
            time.sleep(2)
            response = client.get(BASE + str(page))
            print(json.dumps({"page": page, "status": response.status_code,
                              "bytes": len(response.content)}), flush=True)
            if response.status_code != 200:
                return
            for product in response.json().get("products", []):
                product_id = product.get("id")
                if product_id not in IDS:
                    continue
                description = HTMLParser(product.get("body_html") or "")
                body = description.text(separator=" ")
                has_socks = bool(re.search(r"calcet[ií]n", body, re.I))
                found.add(product_id)
                print(json.dumps({"id": product_id, "page": page,
                                  "title": product.get("title"),
                                  "description_mentions_socks": has_socks},
                                 ensure_ascii=False), flush=True)
    if found != IDS:
        raise RuntimeError(f"Faltan {len(IDS - found)} sets en las dos páginas")


if __name__ == "__main__":
    main()
