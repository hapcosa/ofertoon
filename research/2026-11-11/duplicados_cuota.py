import json, collections, importlib.util, sys
spec = importlib.util.spec_from_file_location("d", "duplicados_dedup.py")
m = importlib.util.module_from_spec(spec); sys.argv=["x"]; spec.loader.exec_module(m)

CANDS = json.load(open("duplicados_cands.json"))
print(f"\ncandidatos aceptados 11-04..11-11: {len(CANDS)}  publicados: {sum(1 for c in CANDS if c['publicado'])}")

for nombre in ["D1 nombre exacto", "D2 nombre normalizado", "D5 prefijo 30 chars"]:
    fn = m.DEFS[nombre]
    pub = collections.defaultdict(set); sob = collections.defaultdict(list)
    for c in CANDS:
        k = fn(c)
        (pub if c["publicado"] else sob)[(c["dia"], c["tema"])].__class__
        if c["publicado"]: pub[(c["dia"], c["tema"])].add(k)
        else: sob[(c["dia"], c["tema"])].append((k, c))
    ret = collections.Counter()
    for g, v in m.grupos(fn, con_tienda=False).items():
        ret[(g[0], g[1])] += len(v) - 1
    print(f"\n{'='*78}\n{nombre}")
    print(f"{'día':<12}{'tema':<14}{'retenidos':>10}{'reemplazos distintos':>22}{'¿alcanza?':>11}")
    falta_total = ret_total = 0
    for (dia, tema), n in sorted(ret.items()):
        claves_pub = pub[(dia, tema)]
        # reemplazos: sobrantes cuya clave no está publicada, deduplicados entre sí
        libres = {k for k, _ in sob[(dia, tema)] if k not in claves_pub}
        alcanza = "sí" if len(libres) >= n else f"NO (faltan {n-len(libres)})"
        falta_total += max(0, n - len(libres)); ret_total += n
        print(f"{dia:<12}{tema:<14}{n:>10}{len(libres):>22}{alcanza:>11}")
    print(f"{'TOTAL':<26}{ret_total:>10}{'':>22}  posts que el canal perdería: {falta_total}")
