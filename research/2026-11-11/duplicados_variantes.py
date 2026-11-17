import json, sys, collections, os, importlib.util
from datetime import datetime, timezone
S=os.path.dirname(os.path.abspath(__file__))
os.chdir(S)
spec=importlib.util.spec_from_file_location("d","duplicados_dedup.py")
m=importlib.util.module_from_spec(spec); sys.argv=["x"]; spec.loader.exec_module(m)
R=os.path.abspath(os.path.join(S, "..", ".."))  # raíz del repo
os.chdir(R); sys.path.insert(0,R)
from scrapers.base import CategoryRef
from scrapers.stores.vtex_family import parse_listing as vtex_parse
from scrapers.stores.shopify_family import parse_listing as shop_parse
NOW=datetime(2026,11,11,tzinfo=timezone.utc)
rows=vtex_parse(json.loads(open("tests/fixtures/asics_ropa.json").read()), store_slug="asics",
                category=CategoryRef(slug="deporte-vestuario", store_key="35"), scraped_at=NOW, por_item=True)
rows2=shop_parse(json.loads(open("tests/fixtures/volkanica_vestuario.json").read()), store_slug="volkanica",
                 base_url="https://www.volkanica.cl",
                 category=CategoryRef(slug="ropa-vestuario", store_key="vestuario"), scraped_at=NOW,
                 emitir_por_producto=False)
print(f"\nASICS emite {len(rows)} filas de 1 producto; VOLKANICA emite {len(rows2)} de 3 productos\n")
for r in rows2: print(f"  volkanica sku={r.store_sku:<14} {r.name}")
print("\n¿qué definición agruparía esas variantes?")
for etiqueta, rs in (("asics", rows), ("volkanica", rows2)):
    fake=[{"name_raw": r.name, "store_sku": r.store_sku, "tienda": etiqueta} for r in rs]
    print(f"\n  {etiqueta}: {len(fake)} filas")
    for nombre in ["D1 nombre exacto","D2 nombre normalizado","D5 prefijo 30 chars","D6 base del store_sku"]:
        fn=m.DEFS[nombre]
        claves=collections.Counter(fn(p) for p in fake)
        grupos={k:v for k,v in claves.items() if k is not None and v>1}
        print(f"     {nombre:<24} claves={len([k for k in claves if k is not None]):>2}  retendría={sum(v-1 for v in grupos.values())}")
