#: Datos: `duplicados_posts.json` son los 346 posts con tema del 2026-11-04 al
#: 11-11 y `duplicados_cands.json` los 4.260 candidatos aceptados de la misma
#: ventana, extraídos el 11-nov a las 16:20 UTC con:
#:
#:   SELECT dp.id, dp.posted_at, (dp.posted_at AT TIME ZONE 'UTC')::date AS dia,
#:          t.slug AS tema, s.slug AS tienda, l.id, l.store_sku, l.name_raw,
#:          l.brand_raw, l.product_id, c.slug AS categoria, dc.price, dc.discount_real
#:     FROM deal_posts dp
#:     JOIN deal_candidates dc ON dc.id = dp.candidate_id
#:     JOIN listings l ON l.id = dc.listing_id
#:     JOIN stores s ON s.id = l.store_id
#:     LEFT JOIN telegram_topics t ON t.id = dp.topic_id
#:     LEFT JOIN categories c ON c.id = l.category_id
#:    WHERE dp.posted_at >= '2026-11-02'
#:
#: Para los candidatos, lo mismo con `dc.verdict = 'accepted'` y el tema ruteado
#: por `telegram_tier_categories`, marcando `publicado` con un LEFT JOIN a
#: `deal_posts`. Correr desde este directorio.

import json, re, unicodedata, collections, sys

POSTS = json.load(open("duplicados_posts.json"))
POSTS = [p for p in POSTS if p["dia"] >= "2026-11-04"]   # desde que existen los temas

def plano(s):
    s = unicodedata.normalize("NFKD", s.lower())
    return "".join(c for c in s if not unicodedata.combining(c))

GENERO = r"hombre|mujer|unisex|ni[nñ]o|ni[nñ]a|infantil|junior|kids|baby|bebe|dama|varon"
COLOR = (r"negro|negra|blanco|blanca|azul|rojo|roja|verde|gris|rosado|rosa|amarillo|cafe|beige|"
         r"morado|celeste|naranja|fucsia|lila|plata|plateado|dorado|multicolor|marino|petroleo|"
         r"turquesa|coral|crudo|arena|oliva|burdeo|vino|camel|mostaza|salmon|melon|menta|marfil|"
         r"cobre|bronce|grafito|antracita|carbon|humo|perla|crema|nude")
TALLA = r"talla\s*\w+|t\.?\s*\d{1,2}(,\d)?|\b(xxs|xs|s|m|l|xl|xxl|xxxl)\b|\b\d{2}(,5)?\s*(cm|mm)?\b"

def norm_nombre(n):
    s = plano(n)
    s = re.sub(r"[^a-z0-9]+", " ", s)
    s = re.sub(rf"\b({GENERO})\b", " ", s)
    s = re.sub(rf"\b({COLOR})\b", " ", s)
    s = re.sub(TALLA, " ", s)
    return re.sub(r"\s+", " ", s).strip()

def sku_base(p):
    sku = p["store_sku"] or ""
    for sep in ("_", "-"):
        if sep in sku:
            return p["tienda"] + ":" + sku.split(sep)[0]
    return None

DEFS = {
    "D1 nombre exacto":        lambda p: plano(p["name_raw"]).strip(),
    "D2 nombre normalizado":   lambda p: norm_nombre(p["name_raw"]),
    "D3 prefijo 18 chars":     lambda p: plano(p["name_raw"]).strip()[:18],
    "D4 prefijo 24 chars":     lambda p: plano(p["name_raw"]).strip()[:24],
    "D5 prefijo 30 chars":     lambda p: plano(p["name_raw"]).strip()[:30],
    "D6 base del store_sku":   sku_base,
}

def grupos(keyfn, con_tienda):
    g = collections.defaultdict(list)
    for p in POSTS:
        k = keyfn(p)
        if k is None:
            continue
        clave = (p["dia"], p["tema"], k) + ((p["tienda"],) if con_tienda else ())
        g[clave].append(p)
    return {k: v for k, v in g.items() if len(v) > 1}

print(f"posts en la ventana 2026-11-04 .. 2026-11-11: {len(POSTS)}\n")
print(f"{'definición':<26} {'grupos':>7} {'retenidos':>10} {'% del total':>12} {'misma tienda':>13}")
for nombre, fn in DEFS.items():
    gs = grupos(fn, con_tienda=False)
    ret = sum(len(v) - 1 for v in gs.values())
    misma = sum(len(v) - 1 for v in gs.values() if len({x["tienda"] for x in v}) == 1)
    cubre = len([p for p in POSTS if fn(p) is not None])
    extra = f"  (aplica a {cubre} de {len(POSTS)})" if cubre != len(POSTS) else ""
    print(f"{nombre:<26} {len(gs):>7} {ret:>10} {100*ret/len(POSTS):>11.1f}% {misma:>13}{extra}")

def dump(nombre):
    fn = DEFS[nombre]
    gs = grupos(fn, con_tienda=False)
    print(f"\n{'='*100}\n{nombre}: {len(gs)} grupos\n")
    for k in sorted(gs, key=lambda k: (k[0], k[1], k[2])):
        v = gs[k]
        print(f"[{k[0]} {k[1]}] clave={k[2]!r}  n={len(v)}")
        for p in v:
            print(f"   {p['tienda']:<12} sku={str(p['store_sku'])[:22]:<22} ${p['precio']:<9} {int(p['dto']*100):>3}%  {p['name_raw'][:62]}")
if len(sys.argv) > 1:
    dump(sys.argv[1])
