# -*- coding: utf-8 -*-
"""Veredicto a mano de cada grupo: de los retenidos, cuántos son OTRO producto.

Regla de conteo: el dedup conserva el PRIMER post del grupo y retiene el resto.
Un retenido es **falso positivo** si no es el mismo producto que el conservado.
`genero` cuenta aparte los casos en que es el mismo modelo en su línea de
hombre/mujer: es el mismo producto comercial con otro SKU, y si cuenta como
duplicado o no es una decisión de producto, no una medición.
"""
import collections, importlib.util, sys
spec = importlib.util.spec_from_file_location("d", "duplicados_dedup.py")
m = importlib.util.module_from_spec(spec); sys.argv = ["x"]; spec.loader.exec_module(m)

# (dia, tema, clave) -> (falsos_positivos, genero, nota)
V = {
"D1 nombre exacto": {
 ("2026-11-04","vestuario","botin mujer cuero"): (1,0,"nombre genérico de Falabella; $29.990 vs $35.990 son dos botines"),
 ("2026-11-05","deporte","pantufla unisex teva reember terrain low"): (0,0,"mismo base 1129596, dos colores"),
 ("2026-11-05","tecnologia","hp203057-mov audif kids my little pony alambrico"): (0,0,"mismo producto en paris y falabella"),
 ("2026-11-06","hogar","microondas 18 litros th-18b05 blanco thomas"): (0,0,"mismo TH-18B05 en easy y paris"),
 ("2026-11-07","deporte","calcetin unisex hiking light crew"): (0,0,"mismo base AGHLC"),
 ("2026-11-09","deporte","polar hombre marmot drop line jacket"): (0,0,"mismo base BWM16223"),
 ("2026-11-09","deporte","traje de bano gerry lopez edition 18 in"): (0,0,"mismo base 86670"),
 ("2026-11-09","deporte","zapato hombre mammut sertig iii mid gtx"): (0,0,"mismo base 3030-05570"),
 ("2026-11-09","ferreteria","kit 20v taladro atornillador foco led brocas 2 bat"): (0,0,"EL MISMO listing 3549512 dos veces: falla de cooldown, no variante"),
 ("2026-11-09","supermercado","arena sanitaria gatos"): (1,0,"nombre truncado por Tottus; $3.354 vs $5.394 son dos formatos"),
 ("2026-11-09","vestuario","botin mujer solea sole beige"): (0,0,"mismo modelo, skus consecutivos"),
 ("2026-11-09","vestuario","botin mujer solea sole camel"): (0,0,"mismo modelo"),
 ("2026-11-10","deporte","camisa colico ss men"): (0,0,"mismo base CAAGS23-M21"),
 ("2026-11-10","deporte","camisa rupanco ls men"): (0,0,"mismo base CAAGS23-M20"),
 ("2026-11-10","deporte","mochila trekking ducan 32"): (0,0,"mismo base 2530-01300"),
 ("2026-11-10","deporte","polar hombre upward pullover"): (0,0,"mismo base BWM16226"),
 ("2026-11-11","deporte","zapatillas altamesa 500 v2 hombre"): (0,0,"mismo base NF0A8DAJ"),
 ("2026-11-11","deporte","zapatillas altamesa 500 v2 mujer"): (0,0,"mismo base NF0A8DB3"),
},
"D2 nombre normalizado": {
 ("2026-11-04","deporte","polar drop line jacket"): (0,1,"BWM16250 mujer contra BWM16223 hombre"),
 ("2026-11-04","vestuario","botin cuero"): (1,0,"dos botines distintos"),
 ("2026-11-05","deporte","pantufla teva reember terrain low"): (0,0,""),
 ("2026-11-05","tecnologia","hp203057 mov audif my little pony alambrico"): (0,0,"dos tiendas"),
 ("2026-11-05","vestuario","botin"): (1,0,"la clave quedó en una palabra genérica: Beige $67.990 contra Café $31.990"),
 ("2026-11-06","hogar","microondas litros th 18b05 thomas"): (0,0,"dos tiendas"),
 ("2026-11-07","deporte","calcetin hiking light crew"): (0,0,""),
 ("2026-11-09","deporte","polar marmot drop line jacket"): (0,0,""),
 ("2026-11-09","deporte","traje de bano gerry lopez edition in"): (0,0,""),
 ("2026-11-09","deporte","zapato mammut sertig iii mid gtx"): (0,1,"dos del base de hombre y uno del de mujer"),
 ("2026-11-09","ferreteria","ki v taladro atornillador foco led brocas 2 bat"): (0,0,"el mismo listing dos veces"),
 ("2026-11-09","supermercado","sanitaria gatos"): (1,0,"dos formatos"),
 ("2026-11-09","tecnologia","audifonos inalambrico orejas gato led wireless bluetooth"): (0,0,"blanco y negro del mismo modelo"),
 ("2026-11-09","vestuario","botin solea sole"): (0,0,"un modelo en beige, negro y camel"),
 ("2026-11-10","deporte","camisa colico ss men"): (0,0,""),
 ("2026-11-10","deporte","camisa rupanco ls men"): (0,0,""),
 ("2026-11-10","deporte","mochila trekking ducan"): (0,0,""),
 ("2026-11-10","deporte","polar upward pullover"): (0,1,"dos del base de hombre y uno del de mujer"),
 ("2026-11-10","tecnologia","parlante inalambrico illum motomo papob rgb color"): (0,0,"mismo PAPOBT23 en rojo y azul; las URLs lo confirman"),
 ("2026-11-11","deporte","zapatillas altamesa 500 v2"): (0,1,"tres del base de mujer y dos del de hombre"),
 ("2026-11-11","tecnologia","parlante bluetooth flip 7"): (0,0,"cinco colores del mismo Flip 7"),
},
"D3 prefijo 18 chars": {
 ("2026-11-04","vestuario","botin mujer cuero"): (1,0,"dos botines distintos"),
 ("2026-11-05","deporte","pantufla unisex te"): (0,0,""),
 ("2026-11-05","tecnologia",'55" neo qled qn75h'): (0,0,"mismo QN75H en dos tiendas"),
 ("2026-11-05","tecnologia","hp203057-mov audif"): (0,0,"dos tiendas"),
 ("2026-11-06","deporte","linterna usb multi"): (1,0,"250 contra 500 lúmenes, $39.990 contra $49.990"),
 ("2026-11-06","hogar","microondas 18 litr"): (0,0,"dos tiendas"),
 ("2026-11-06","supermercado","juguete pelota fos"): (1,0,"Cuerda contra Trenzas"),
 ("2026-11-06","tecnologia","xiaomi redmi note "): (1,0,"Note 11s contra Note 11 Pro 5G"),
 ("2026-11-07","deporte","calcetin unisex hi"): (0,0,""),
 ("2026-11-08","supermercado","endulzante liquido"): (2,0,"tres endulzantes distintos: Sucralosa 350 ml, Stevia 90 ml, Alulosa"),
 ("2026-11-09","deporte","polar hombre marmo"): (0,0,""),
 ("2026-11-09","deporte","traje de bano gerr"): (0,0,""),
 ("2026-11-09","deporte","zapato hombre mamm"): (0,0,""),
 ("2026-11-09","ferreteria","kit 20v taladro at"): (0,0,"el mismo listing dos veces"),
 ("2026-11-09","ferreteria","taladro percutor 1"): (2,0,"tres taladros distintos de dos tiendas"),
 ("2026-11-09","hogar","refrigerador frenc"): (2,0,"852 L contra dos de 516 L; los de 516 sí son el mismo RFD77825SS entre sí"),
 ("2026-11-09","hogar","refrigerador top f"): (1,0,"204 L contra 325 L"),
 ("2026-11-09","supermercado","aceite de oliva ex"): (1,0,"1 L contra 500 ml"),
 ("2026-11-09","supermercado","arena sanitaria ga"): (1,0,"dos formatos"),
 ("2026-11-09","supermercado","endulzante liquido"): (1,0,"Alulosa recarga contra Agave"),
 ("2026-11-09","tecnologia","audifonos bluetoot"): (1,0,"GAMEX contra Evo Blue Sky"),
 ("2026-11-09","tecnologia","audifonos inalambr"): (2,0,"Orejas Gato blanco y negro son uno; los dos Motomo son otros dos"),
 ("2026-11-09","tecnologia","earbuds2-s audifon"): (0,0,"WHITE, BLUE y RED del mismo EARBUDS2-S"),
 ("2026-11-09","vestuario","botin mujer solea "): (1,0,"Solea Paros no es Solea Sole"),
 ("2026-11-10","deporte","camisa colico ss m"): (0,0,""),
 ("2026-11-10","deporte","camisa rupanco ls "): (0,0,""),
 ("2026-11-10","deporte","mochila trekking d"): (0,0,""),
 ("2026-11-10","deporte","polar hombre upwar"): (0,0,""),
 ("2026-11-10","supermercado","limpiador de bano "): (1,0,"crema lavanda 450 ml contra líquido gatillo 500 ml"),
 ("2026-11-10","supermercado","limpiador mr muscu"): (0,0,"Floral y Citrus del mismo Platinum Crema"),
 ("2026-11-10","tecnologia","audifonos inalambr"): (2,0,"Air Pro 2, AUEARP63 y un Philips TAH4209: tres productos"),
 ("2026-11-10","tecnologia","memoria ram para n"): (1,0,"DDR5 4800 contra DDR4 3200"),
 ("2026-11-10","tecnologia","parlante inalambri"): (0,0,"mismo PAPOBT23"),
 ("2026-11-10","vestuario","botin mujer solea "): (1,0,"Paros contra Sole"),
 ("2026-11-11","deporte","zapatillas altames"): (0,1,"los dos bases, hombre y mujer"),
 ("2026-11-11","supermercado","acondicionador sed"): (1,0,"Colágeno contra Luminous UV"),
 ("2026-11-11","supermercado","helado de agua sab"): (1,0,"2,5 L contra 1 L"),
 ("2026-11-11","tecnologia","audifonos sense li"): (0,0,"Azul y Púrpura del mismo Sense Lite"),
 ("2026-11-11","tecnologia","parlante bluetooth"): (10,0,"conserva el PartyBox Ultimate y retiene 10 parlantes distintos, entre ellos los 7 Flip 7 que sí eran duplicados entre sí"),
 ("2026-11-11","tecnologia","procesador intel c"): (1,0,"i7-12700 contra i3-14100"),
},
"D5 prefijo 30 chars": {
 ("2026-11-04","vestuario","botin mujer cuero"): (1,0,"dos botines distintos"),
 ("2026-11-05","deporte","pantufla unisex teva reember t"): (0,0,""),
 ("2026-11-05","tecnologia",'55" neo qled qn75h 4k vision a'): (0,0,"mismo QN75H en falabella y paris"),
 ("2026-11-05","tecnologia","hp203057-mov audif kids my lit"): (0,0,"dos tiendas"),
 ("2026-11-06","hogar","microondas 18 litros th-18b05 "): (0,0,"dos tiendas"),
 ("2026-11-06","supermercado","juguete pelota fosforecente co"): (1,0,"con Cuerda contra con Trenzas, $1.196 contra $1.996"),
 ("2026-11-07","deporte","calcetin unisex hiking light c"): (0,0,""),
 ("2026-11-09","deporte","polar hombre marmot drop line "): (0,0,""),
 ("2026-11-09","deporte","traje de bano gerry lopez edit"): (0,0,""),
 ("2026-11-09","deporte","zapato hombre mammut sertig ii"): (0,0,""),
 ("2026-11-09","ferreteria","kit 20v taladro atornillador f"): (0,0,"el mismo listing dos veces"),
 ("2026-11-09","supermercado","aceite de oliva extra virgen s"): (1,0,"1 L contra 500 ml"),
 ("2026-11-09","supermercado","arena sanitaria gatos"): (1,0,"dos formatos"),
 ("2026-11-09","tecnologia","audifonos inalambrico orejas g"): (0,0,"blanco y negro"),
 ("2026-11-09","tecnologia","audifonos inalambricos bluetoo"): (1,0,"Motomo MICROBUDS contra Produx YB048"),
 ("2026-11-09","tecnologia","earbuds2-s audifono moto m/lib"): (0,0,"WHITE y RED del mismo EARBUDS2-S"),
 ("2026-11-09","vestuario","botin mujer solea sole beige"): (0,0,""),
 ("2026-11-09","vestuario","botin mujer solea sole camel"): (0,0,""),
 ("2026-11-10","deporte","camisa colico ss men"): (0,0,""),
 ("2026-11-10","deporte","camisa rupanco ls men"): (0,0,""),
 ("2026-11-10","deporte","mochila trekking ducan 32"): (0,0,""),
 ("2026-11-10","deporte","polar hombre upward pullover"): (0,0,""),
 ("2026-11-10","supermercado","limpiador mr musculo platinum "): (0,0,"Floral y Citrus del mismo Platinum Crema 450 ml, mismo precio"),
 ("2026-11-10","tecnologia","audifonos inalambricos bluetoo"): (1,0,"Motomo Air Pro 2 contra AUEARP63"),
 ("2026-11-10","tecnologia","parlante inalambrico illum mot"): (0,0,"mismo PAPOBT23"),
 ("2026-11-11","deporte","zapatillas altamesa 500 v2 hom"): (0,0,""),
 ("2026-11-11","deporte","zapatillas altamesa 500 v2 muj"): (0,0,""),
},
}

print(f"{'definición':<24}{'retenidos':>10}{'falsos +':>10}{'tasa FP':>9}{'género':>8}{'verdaderos':>12}")
for nombre, ver in V.items():
    gs = m.grupos(m.DEFS[nombre], con_tienda=False)
    claves = {(k[0], k[1], k[2]) for k in gs}
    faltan = claves - set(ver)
    sobran = set(ver) - claves
    assert not faltan, f"{nombre}: grupos sin veredicto {faltan}"
    assert not sobran, f"{nombre}: veredictos de grupos que no existen {sobran}"
    ret = sum(len(v) - 1 for v in gs.values())
    fp = sum(v[0] for v in ver.values()); gen = sum(v[1] for v in ver.values())
    for k, v in gs.items():
        assert ver[(k[0],k[1],k[2])][0] + ver[(k[0],k[1],k[2])][1] <= len(v) - 1, k
    print(f"{nombre:<24}{ret:>10}{fp:>10}{100*fp/ret:>8.0f}%{gen:>8}{ret-fp-gen:>12}")
