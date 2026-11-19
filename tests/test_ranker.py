"""La cuota diaria. Todo puro: sin DB, sin Telegram, sin esperar a septiembre.

Esta suite es la que prueba F3 mientras el catálogo no tiene historia. El
detector va a rechazar el 100% por `history` hasta ~2026-09-02, así que
"correrlo y mirar el canal" no distingue entre "la cuota funciona" y "no había
nada que publicar". Acá sí se distingue.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from decimal import Decimal

import pytest

from curation import ranker
from curation.ranker import Candidate, PostedToday, TZ

#: Un martes cualquiera a las 12:00 de Santiago, bien dentro de la ventana.
NOW = datetime(2026, 8, 4, 12, 0, tzinfo=TZ)


def make(
    candidate_id: int,
    *,
    score: str | None = "30.0",
    store_id: int = 1,
    category_id: int | None = 1,
    detected_at: datetime | None = None,
    price: str = "100000",
    p50: str = "150000",
    name: str | None = None,
) -> Candidate:
    return Candidate(
        candidate_id=candidate_id,
        listing_id=1000 + candidate_id,
        store_id=store_id,
        store_name="Falabella",
        category_id=category_id,
        category_name="Notebooks",
        name=name or f"Producto {candidate_id}",
        url=f"https://example.cl/p/{candidate_id}",
        price=Decimal(price),
        p50=Decimal(p50),
        discount_real=Decimal("0.3333"),
        score=None if score is None else Decimal(score),
        detected_at=detected_at or NOW - timedelta(hours=1),
    )


# -----------------------------------------------------------------------------
# Ventana horaria y espaciado
# -----------------------------------------------------------------------------


# Las horas salen de las constantes y no escritas a mano: la ventana ya cambió dos
# veces (9-22 → 8-23 el 2026-10-21) y los números fijos quedaban obsoletos sin que
# el test dijera nada útil.
@pytest.mark.parametrize(
    "hour",
    [
        0,
        3,
        ranker.WINDOW_START_HOUR - 1,
        # El borde superior es exclusivo, así que esta hora ya está afuera. No se
        # prueba `END + 1` porque con END = 23 daría la hora 24, que no existe.
        ranker.WINDOW_END_HOUR,
    ],
)
def test_fuera_de_ventana_no_publica(hour: int) -> None:
    now = NOW.replace(hour=hour)
    assert ranker.select([make(1)], posted=PostedToday(), now=now) == []


@pytest.mark.parametrize(
    "hour",
    [
        ranker.WINDOW_START_HOUR,
        (ranker.WINDOW_START_HOUR + ranker.WINDOW_END_HOUR) // 2,
        ranker.WINDOW_END_HOUR - 1,
    ],
)
def test_dentro_de_ventana_publica(hour: int) -> None:
    now = NOW.replace(hour=hour)
    chosen = ranker.select(
        [make(1, detected_at=now - timedelta(hours=1))], posted=PostedToday(), now=now
    )
    assert [c.candidate_id for c in chosen] == [1]


def test_la_ventana_se_evalua_en_hora_de_santiago_no_utc() -> None:
    """Las 02:00 de Santiago son las 06:00 UTC: publicar ahí sería de madrugada.

    Si la ventana se evaluara en UTC este caso pasaría el filtro (6 < 22) y el
    canal postearía a las dos de la mañana.
    """
    madrugada_santiago = datetime(2026, 8, 4, 2, 0, tzinfo=TZ)
    assert madrugada_santiago.astimezone(tz=None).tzinfo is not None
    assert not ranker.within_window(madrugada_santiago)
    assert ranker.select([make(1)], posted=PostedToday(), now=madrugada_santiago) == []


def test_espaciado_minimo_bloquea() -> None:
    posted = PostedToday(
        total=1,
        by_store={1: 1},
        by_category={1: 1},
        last_posted_at=NOW - timedelta(minutes=ranker.MIN_MINUTES_BETWEEN - 1),
    )
    assert ranker.select([make(1)], posted=posted, now=NOW) == []


def test_espaciado_cumplido_deja_pasar() -> None:
    posted = PostedToday(
        total=1,
        by_store={9: 1},
        by_category={9: 1},
        last_posted_at=NOW - timedelta(minutes=ranker.MIN_MINUTES_BETWEEN + 1),
    )
    chosen = ranker.select([make(1)], posted=posted, now=NOW)
    assert [c.candidate_id for c in chosen] == [1]


# -----------------------------------------------------------------------------
# Topes
# -----------------------------------------------------------------------------


def test_cuota_diaria_agotada() -> None:
    posted = PostedToday(total=ranker.MAX_PER_DAY, last_posted_at=None)
    assert ranker.select([make(1)], posted=posted, now=NOW) == []


def test_tope_por_tienda() -> None:
    """El tope por tienda corta, cualquiera sea su valor.

    Se siembra `tope + 1` y no un número fijo: la versión anterior sembraba 5
    candidatos contra un tope de 5, así que pasaba por coincidencia y dejaba de
    medir el tope en cuanto el número cambiaba.
    """
    tope = ranker.MAX_PER_STORE_PER_DAY
    candidates = [make(i, store_id=1, category_id=i) for i in range(1, tope + 2)]
    chosen = ranker.select(candidates, posted=PostedToday(), now=NOW, limit=None)
    assert len(chosen) == tope


def test_tope_por_categoria() -> None:
    """Igual que el de tienda: se siembra `tope + 1` para que el tope sea lo que corta."""
    tope = ranker.MAX_PER_CATEGORY_PER_DAY
    candidates = [make(i, store_id=i, category_id=7) for i in range(1, tope + 2)]
    chosen = ranker.select(candidates, posted=PostedToday(), now=NOW, limit=None)
    assert len(chosen) == tope


def test_los_topes_arrastran_lo_ya_publicado_hoy() -> None:
    posted = PostedToday(total=1, by_store={1: ranker.MAX_PER_STORE_PER_DAY})
    candidates = [make(1, store_id=1), make(2, store_id=2)]
    chosen = ranker.select(candidates, posted=posted, now=NOW, limit=None)
    assert [c.candidate_id for c in chosen] == [2]


def test_el_tope_deja_pasar_al_siguiente_distinto() -> None:
    """La diversidad sale de los topes, no de un round-robin explícito.

    Los cuatro primeros tienen más score, pero la tienda 1 se llena en
    `MAX_PER_STORE_PER_DAY` y el quinto —peor score, otra tienda— entra igual,
    salteando al cuarto.
    """
    # `tope + 1` de la tienda 1, con score descendente, y uno de la tienda 2 al
    # final: entran los `tope` primeros y el de la otra tienda, salteando al que
    # sobra. Derivado de la constante para que no haya que recalibrarlo a mano.
    tope = ranker.MAX_PER_STORE_PER_DAY
    candidates = [
        make(i, store_id=1, category_id=i, score=str(100 - i))
        for i in range(1, tope + 2)
    ]
    ultimo = tope + 2
    candidates.append(make(ultimo, store_id=2, category_id=ultimo, score="10"))

    chosen = ranker.select(candidates, posted=PostedToday(), now=NOW, limit=None)

    esperado = list(range(1, tope + 1)) + [ultimo]
    assert [c.candidate_id for c in chosen] == esperado


def test_no_supera_la_cuota_diaria_en_una_vuelta() -> None:
    # Uno por tienda y categoría, y más que la cuota: así lo que corta es la cuota
    # y no un tope fino. Con 19 candidatos y cuota 30 el test pasaba por la razón
    # equivocada (cortaba el catálogo sembrado).
    candidates = [
        make(i, store_id=i, category_id=i) for i in range(1, ranker.MAX_PER_DAY + 10)
    ]
    chosen = ranker.select(candidates, posted=PostedToday(), now=NOW, limit=None)
    assert len(chosen) == ranker.MAX_PER_DAY


# -----------------------------------------------------------------------------
# Orden y frescura
# -----------------------------------------------------------------------------


def test_orden_por_score_descendente() -> None:
    candidates = [
        make(1, score="10", store_id=1, category_id=1),
        make(2, score="90", store_id=2, category_id=2),
        make(3, score="50", store_id=3, category_id=3),
    ]
    chosen = ranker.select(candidates, posted=PostedToday(), now=NOW, limit=None)
    assert [c.candidate_id for c in chosen] == [2, 3, 1]


def test_score_nulo_va_al_fondo_sin_reventar() -> None:
    candidates = [
        make(1, score=None, store_id=1, category_id=1),
        make(2, score="5", store_id=2, category_id=2),
    ]
    chosen = ranker.select(candidates, posted=PostedToday(), now=NOW, limit=None)
    assert [c.candidate_id for c in chosen] == [2, 1]


def test_empate_de_score_desempata_por_id_para_ser_determinista() -> None:
    candidates = [
        make(7, score="50", store_id=1, category_id=1),
        make(3, score="50", store_id=2, category_id=2),
    ]
    chosen = ranker.select(candidates, posted=PostedToday(), now=NOW, limit=None)
    assert [c.candidate_id for c in chosen] == [3, 7]


def test_candidato_vencido_no_se_publica() -> None:
    """Un aceptado de anteayer trae un precio que ya nadie verificó.

    Si la oferta sigue viva la próxima pasada la vuelve a detectar con precio
    fresco. Publicar un precio vencido es exactamente lo que el canal promete no
    hacer.
    """
    viejo = make(1, detected_at=NOW - timedelta(hours=ranker.MAX_AGE_HOURS + 1))
    assert ranker.select([viejo], posted=PostedToday(), now=NOW) == []


def test_candidato_en_el_limite_de_frescura_pasa() -> None:
    limite = make(1, detected_at=NOW - timedelta(hours=ranker.MAX_AGE_HOURS))
    assert len(ranker.select([limite], posted=PostedToday(), now=NOW)) == 1


def test_limit_uno_es_lo_que_usa_el_daemon() -> None:
    candidates = [make(i, store_id=i, category_id=i) for i in range(1, 6)]
    assert len(ranker.select(candidates, posted=PostedToday(), now=NOW, limit=1)) == 1


def test_sin_candidatos_no_hay_nada_que_elegir() -> None:
    assert ranker.select([], posted=PostedToday(), now=NOW) == []


# -----------------------------------------------------------------------------
# Día calendario
# -----------------------------------------------------------------------------


def test_el_dia_calendario_es_el_de_santiago() -> None:
    """Las 23:00 de Santiago son las 03:00 UTC del día siguiente.

    Con el corte en UTC, la cuota se reiniciaría a las 20:00 o 21:00 hora local
    —el mejor momento del día— y el canal podría publicar doce ofertas en una
    tarde sin violar ningún tope.
    """
    tarde = datetime(2026, 8, 4, 23, 0, tzinfo=TZ)
    start, end = ranker.local_day_bounds(tarde)
    assert start == datetime(2026, 8, 4, 0, 0, tzinfo=TZ)
    assert end == datetime(2026, 8, 5, 0, 0, tzinfo=TZ)
    assert start <= tarde < end


def test_el_dia_calendario_se_calcula_igual_desde_utc() -> None:
    from datetime import timezone

    tarde_utc = datetime(2026, 8, 5, 3, 0, tzinfo=timezone.utc)  # 23:00 en Santiago
    start, end = ranker.local_day_bounds(tarde_utc)
    assert start.astimezone(TZ).date().isoformat() == "2026-08-04"
    assert start <= tarde_utc < end


# -----------------------------------------------------------------------------
# Cuota por tema (migración 26). La unidad de cuota deja de ser el canal.
# -----------------------------------------------------------------------------


def test_la_cuota_del_tema_reemplaza_la_del_canal() -> None:
    """Un tema con cuota 1 publica uno, aunque el canal permita seis."""
    candidatos = [make(i, store_id=i, category_id=i) for i in range(1, 5)]

    assert len(ranker.select(candidatos, posted=PostedToday(), now=NOW)) == 4
    elegidos = ranker.select(candidatos, posted=PostedToday(), now=NOW, max_per_day=1)
    assert len(elegidos) == 1


def test_la_cuota_del_tema_cuenta_lo_ya_publicado_en_ese_tema() -> None:
    """Con cuota 2 y uno ya publicado hoy en el tema, queda lugar para uno."""
    candidatos = [make(i, store_id=i, category_id=i) for i in range(1, 5)]
    posted = PostedToday(total=1, by_store={9: 1}, by_category={9: 1})

    elegidos = ranker.select(candidatos, posted=posted, now=NOW, max_per_day=2)
    assert len(elegidos) == 1


def test_cuota_cero_apaga_el_tema_sin_apagar_el_resto() -> None:
    """`daily_quota = 0` es la forma de silenciar un tema sin borrarlo."""
    candidatos = [make(1)]
    assert ranker.select(candidatos, posted=PostedToday(), now=NOW, max_per_day=0) == []


def test_el_default_sigue_siendo_la_cuota_del_canal() -> None:
    """Sin `max_per_day` nada cambia: es el canal sin temas de antes de la 26."""
    # Uno por tienda y categoría para que ningún tope se active antes que la cuota.
    candidatos = [
        make(i, store_id=i, category_id=i) for i in range(1, ranker.MAX_PER_DAY + 6)
    ]

    elegidos = ranker.select(candidatos, posted=PostedToday(), now=NOW)
    assert len(elegidos) == ranker.MAX_PER_DAY


def test_la_cuota_alcanza_para_una_por_categoria():
    """Subida de 6 a 14 el 2026-10-19, cuando el canal pasó a catorce categorías.

    Con 6 y tope 2 por categoría, solo tres categorías aparecían por día: las
    nuevas no se veían nunca. Lo que este test fija es la propiedad —que la cuota
    deje lugar a una por categoría— y no el número.
    """
    categorias = 14
    assert ranker.MAX_PER_DAY >= categorias

    # Catorce candidatos, uno por categoría y repartidos en cinco tiendas: entran
    # todos, porque ningún tope se activa antes que la cuota.
    candidatos = [
        make(i, store_id=i % 5, category_id=i) for i in range(1, categorias + 1)
    ]
    elegidos = ranker.select(candidatos, posted=PostedToday(), now=NOW)
    assert len(elegidos) == categorias


def test_el_tope_por_tienda_no_estrangula_la_cuota():
    """Con 6 tiendas maduras y tope 2, el techo real eran 12 y la cuota 14.

    O sea el limitante habría sido el tope de tienda y no la cuota, que es
    justamente lo que el tope NO tiene que decidir.
    """
    tiendas_con_catalogo_maduro = 6
    techo_real = tiendas_con_catalogo_maduro * ranker.MAX_PER_STORE_PER_DAY
    assert techo_real >= ranker.MAX_PER_DAY


def test_una_sola_tienda_no_puede_llenar_un_tema():
    """Desde el 2026-11-19 el tope por tienda vuelve a limitar: variedad sobre volumen.

    Entre el 07-nov y el 19-nov este test afirmaba lo contrario —"los topes
    finos NO limitan, la cuota decide sola"— con once candidatos de la MISMA
    tienda entrando los once. Se midió el costo de eso (colloky 204 aceptados
    en un día de `vestuario`, andesgear llenando `deporte` solo, tottus 20/20 en
    `supermercado` con otras tres tiendas en cero) y el dueño decidió revertir:
    ver `research/2026-11-19/VARIEDAD_tope_por_tienda.md` y el comentario de
    `MAX_PER_STORE_PER_DAY` en `ranker.py`.

    Se reescribe, no se borra, por la misma razón que la vez anterior: el
    cambio de criterio conviene que quede visible. Si alguien vuelve a subir el
    tope a la cuota, este test falla — deliberado, no efecto lateral.
    """
    tope = ranker.MAX_PER_STORE_PER_DAY
    candidatos = [make(i, store_id=1, category_id=1) for i in range(1, 12)]
    candidatos.append(make(12, store_id=2, category_id=2, score="1"))

    elegidos = ranker.select(candidatos, posted=PostedToday(), now=NOW)
    assert len(elegidos) == tope + 1
    assert sum(1 for c in elegidos if c.store_id == 1) == tope
    assert {c.store_id for c in elegidos} == {1, 2}, (
        "la tienda 2 tiene que entrar aunque tenga peor score: "
        "es la variedad que el tope existe para dar"
    )


# -----------------------------------------------------------------------------
# Dedup de duplicados del mismo producto
#
# El bug que estos tests fijan, medido el 2026-11-11 sobre lo publicado: el
# cooldown del detector es por `listing` y los topes son por tienda y por
# categoría, así que una tienda que emite una fila por color o por talle
# publicaba el mismo producto N veces. El peor caso real fueron SIETE posts del
# mismo parlante en una hora.
# -----------------------------------------------------------------------------

FLIP7 = [
    "Parlante Bluetooth Flip 7 Squad",
    "Parlante Bluetooth Flip 7 Celeste",
    "Parlante Bluetooth Flip 7 Purpura",
    "Parlante Bluetooth Flip 7 Negro",
    "Parlante Bluetooth Flip 7 Rojo",
    "Parlante Bluetooth Flip 7 Rosado",
    "Parlante Bluetooth Flip 7 Azul",
]


def test_apagada_no_cambia_nada(monkeypatch):
    """El default es `False` y entonces el ranker se comporta como antes.

    Es el caso de control de todo este bloque: si este test pasara también con la
    guarda prendida, no estaría midiendo el interruptor.

    ⚠️ Desde que `MAX_PER_STORE_PER_DAY` bajó a 5 (2026-11-19), el tope por
    tienda entra en juego acá por sí solo: los siete Flip 7 son de la MISMA
    tienda (es el punto del caso real), así que con dedup apagado igual no
    pasan los siete. Se deriva de la constante — hardcodear 7 habría quedado
    pasando por casualidad hasta que alguien subiera el tope, o fallando por la
    razón equivocada si alguien lo bajara más.
    """
    assert ranker.DEDUP_ENABLED is False, "el default tiene que nacer apagado"
    monkeypatch.setattr(ranker, "DEDUP_ENABLED", False)
    cands = [make(i, name=n, price="79990") for i, n in enumerate(FLIP7, start=1)]
    esperado = min(len(FLIP7), ranker.MAX_PER_STORE_PER_DAY)
    assert (
        len(ranker.select(cands, posted=PostedToday(), now=NOW, max_per_day=20))
        == esperado
    )


def test_prendida_retiene_seis_de_los_siete_flip7(monkeypatch):
    """Los siete colores del mismo parlante al mismo precio dejan uno."""
    monkeypatch.setattr(ranker, "DEDUP_ENABLED", True)
    cands = [make(i, name=n, price="79990") for i, n in enumerate(FLIP7, start=1)]
    chosen = ranker.select(cands, posted=PostedToday(), now=NOW, max_per_day=20)
    assert [c.name for c in chosen] == ["Parlante Bluetooth Flip 7 Squad"]


def test_prendida_cruza_hombre_y_mujer_del_mismo_modelo(monkeypatch):
    """El caso Altamesa: dos modelos base en cinco colores, un solo producto."""
    monkeypatch.setattr(ranker, "DEDUP_ENABLED", True)
    cands = [
        make(1, name="Zapatillas Altamesa 500 V2 Hombre", price="132990"),
        make(2, name="Zapatillas Altamesa 500 V2 Mujer", price="132990"),
    ]
    assert len(ranker.select(cands, posted=PostedToday(), now=NOW, max_per_day=20)) == 1


def test_prendida_respeta_el_talle_en_el_nombre(monkeypatch):
    """`asics` y `volkanica` emiten por talla y la ponen en el nombre.

    Las dos estrenaron el 2026-11-11, así que el problema crece justo acá: una
    comparación por nombre EXACTO no vería ni uno de estos.
    """
    monkeypatch.setattr(ranker, "DEDUP_ENABLED", True)
    cands = [
        make(1, name="Polera ASICS Silver SS Top - Masculino - talla: 2XL", price="29990"),
        make(2, name="Polera ASICS Silver SS Top - Masculino - talla: S", price="29990"),
        make(3, name="Camisa Hombre Go to Shirt Green / S", price="34990"),
        make(4, name="Camisa Hombre Go to Shirt Green / M", price="34990"),
    ]
    chosen = ranker.select(cands, posted=PostedToday(), now=NOW, max_per_day=20)
    assert len(chosen) == 2, "una fila por producto, no por talla"


def test_el_precio_evita_el_falso_positivo_medido(monkeypatch):
    """El botín beige de $67.990 y el café de $31.990 NO son el mismo producto.

    Es uno de los 3 falsos positivos que tenía la definición sin precio, y la
    razón por la que el precio está en la clave.
    """
    monkeypatch.setattr(ranker, "DEDUP_ENABLED", True)
    cands = [
        make(1, name="Botin Solea Sole Beige", price="67990"),
        make(2, name="Botin Solea Sole Cafe", price="31990"),
    ]
    assert len(ranker.select(cands, posted=PostedToday(), now=NOW, max_per_day=20)) == 2


def test_prendida_no_junta_productos_distintos(monkeypatch):
    monkeypatch.setattr(ranker, "DEDUP_ENABLED", True)
    cands = [
        make(1, name="Redmi Note 11s", price="179990"),
        make(2, name="Redmi Note 11 Pro 5G", price="249990"),
    ]
    assert len(ranker.select(cands, posted=PostedToday(), now=NOW, max_per_day=20)) == 2


def test_cuenta_contra_lo_ya_publicado_hoy(monkeypatch):
    """Un duplicado de algo de esta mañana se retiene en la corrida de la tarde.

    Sin esto, el daemon —que llama con `limit=1`— publicaría los siete colores
    uno por corrida, que es exactamente lo que pasó el 11-nov.
    """
    monkeypatch.setattr(ranker, "DEDUP_ENABLED", True)
    ya = PostedToday(
        total=1,
        dedup_keys={
            (1, ranker.dedup_key("Parlante Bluetooth Flip 7 Squad", Decimal("79990")))
        },
    )
    cands = [make(9, name="Parlante Bluetooth Flip 7 Azul", price="79990")]
    assert ranker.select(cands, posted=ya, now=NOW, max_per_day=20, limit=1) == []


def test_un_duplicado_no_gasta_cupo_de_la_cuota(monkeypatch):
    """El duplicado se saltea ANTES de los topes, así que deja pasar al siguiente.

    Si se descontara de la cuota, retener seis Flip 7 costaría seis posts y el
    canal publicaría menos — lo contrario de lo medido (2,6% de pérdida).
    """
    monkeypatch.setattr(ranker, "DEDUP_ENABLED", True)
    cands = [make(i, name=n, price="79990") for i, n in enumerate(FLIP7, start=1)]
    cands.append(make(99, name="Notebook Lenovo Yoga", price="899990"))
    chosen = ranker.select(cands, posted=PostedToday(), now=NOW, max_per_day=2)
    assert len(chosen) == 2
    assert "Notebook Lenovo Yoga" in [c.name for c in chosen]


def test_el_mismo_producto_en_DOS_tiendas_se_publica_dos_veces(monkeypatch):
    """Corrección medida: cada comercio es una opción de compra distinta.

    Pasó dos veces entre el 4 y el 11-nov (un microondas Thomas en `easy` y
    `paris`, unos audífonos en `paris` y `falabella`, los dos al mismo precio).
    Retener uno le saca al suscriptor la opción, no el ruido.
    """
    monkeypatch.setattr(ranker, "DEDUP_ENABLED", True)
    cands = [
        make(1, name="Microondas 18 litros TH-18B05 Thomas", price="47990", store_id=1),
        make(2, name="Microondas 18 litros TH-18B05 Thomas", price="47990", store_id=2),
    ]
    assert len(ranker.select(cands, posted=PostedToday(), now=NOW, max_per_day=20)) == 2
