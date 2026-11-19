"""La cuota diaria por canal: cuáles de los aceptados se publican hoy.

Vive acá y no en `pricing/detector.py` por la frontera que ese módulo declara en
su docstring: el detector decide **si esto es una oferta real**, la curación
decide **cuántas de las reales entran hoy**. Que un candidato no entre en la
cuota no lo vuelve una oferta falsa — sigue aceptado en `deal_candidates` y
sigue contando para calibrar θ.

Los números de abajo son producto, no ingeniería. El criterio: un canal que se
lee vs. uno que se silencia. Seis mensajes al día se leen; treinta son un feed y
el suscriptor lo mutea. El piso lo fija el gate de F1, que pide ≥3 ofertas por
día y canal para considerar el sistema lanzable.

La cuota arrancó en 6 por ese criterio, subió a 14 el 2026-10-19 —con 6 y un tope
de 2 por categoría solo tres categorías aparecían por día— y a **30 el 2026-10-21**,
por decisión del dueño del producto y junto con bajar el espaciado a 30 min y
ampliar la ventana a 15 h.

⚠️ Con 30 el canal **cruza el umbral que este docstring llama "un feed"**. Se tomó
con el canal sin usuarios y es el primer número a revisar cuando los haya. Y los
tres números quedan atados: 15 h × 2 por hora = 30, o sea la cuota está en el techo
físico y no hay holgura.

Todo el ordenamiento es una función pura (`select`) sobre dataclasses; la única
parte con I/O es la query que la alimenta. Es lo que permite testear la cuota sin
base de datos y sin esperar a que el catálogo tenga historia.
"""
from __future__ import annotations

import logging
import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

import asyncpg

logger = logging.getLogger("curation.ranker")

#: El canal es chileno: el día calendario y la ventana horaria son de Santiago,
#: no UTC. Con UTC la cuota diaria se cortaría a las 20:00 o 21:00 hora local
#: según el horario de verano, justo en el mejor momento para publicar.
TZ = ZoneInfo("America/Santiago")

#: Techo diario por destino. Es el default y el techo del canal sin temas; un
#: grupo-foro lo reemplaza por `telegram_topics.daily_quota`, porque con siete
#: temas un techo global hace que el tema con volumen se coma los lugares de los
#: demás (medido: Tecnología ~8,8 señales/día contra ~1,5 de Ferretería). El
#: criterio del docstring se aplica entonces por tema, que es la unidad que el
#: suscriptor lee —y mutea— por separado.
#:
#: Historia: 6 hasta el 2026-10-19 (con 6 y el tope de 2 por categoría, solo tres
#: de las catorce categorías aparecían por día), 14 ese día, y **30 desde el
#: 2026-10-21 por decisión del dueño del producto**, junto con bajar el espaciado a
#: 30 min y ampliar la ventana a 15 h.
#:
#: Los tres números son el mismo número: **15 h × 2 posts/hora = 30**. La cuota
#: está exactamente en el techo físico, así que ya no hay holgura — bajar la ventana
#: o subir el espaciado la vuelve inalcanzable.
#:
#: ⚠️ Esto cruza el umbral que el docstring del módulo llama "un feed que el
#: suscriptor mutea". Es una decisión de producto tomada con el canal sin usuarios;
#: cuando los haya, es el primer número a revisar.
MAX_PER_DAY = 30
#: Que no sea toda la cuota de la misma tienda ni de la misma categoría. Los dos
#: se recalculan cada vez que cambia la cuota, porque si quedan bajos **el
#: limitante pasa a ser el tope y no la cuota**, que es justo lo que un tope no
#: tiene que decidir.
#:
#: Al pasar la cuota a 30 (2026-10-21), con los valores anteriores:
#:     6 tiendas maduras × 3 = 18  < 30   ← estrangulaba
#:     14 categorías      × 2 = 28  < 30   ← estrangulaba
#:
#: **Decisión del dueño del 2026-11-07: los dos topes a 20, igual que la cuota de
#: cada tema, para que ningún tope fino decida nada.** El pedido fue explícito —
#: "no importa el spam, lo que importa son las ofertas" — y el motivo medido es
#: que los topes estaban estrangulando de verdad: el 6 y el 7-nov el canal publicó
#: 22 y 23 de 33, y los 10-11 lugares que sobraban no los limitaba el detector
#: sino estos dos números y los temas sin candidatos maduros. Con 8 tiendas
#: produciendo aceptados, el tope de 5 por tienda ponía el techo real en 40 — muy
#: por debajo de los 160 que dan ocho temas a 20.
#:
#: ⚠️ Eso se abandonó a propósito el 2026-11-07 y se midió que el resultado
#: probable, no el extremo, ocurrió: el 16-nov colloky publicó **204** aceptados
#: de un día en `vestuario` contra 1-6 del resto; el 14-nov andesgear se llevó
#: los 20 lugares de `deporte` solo; tottus se llevó 20 de 20 en `supermercado`
#: cuatro de los seis días previos al cambio de abajo, con jumbo, santaisabel y
#: unimarc en cero esos días a pesar de tener aceptados ese mismo día (ver
#: `research/2026-11-19/VARIEDAD_tope_por_tienda.md`).
#:
#: **Decisión del dueño del 2026-11-19: volver a limitar, `MAX_PER_STORE_PER_DAY`
#: a 5.** Reversión parcial de la del 07-nov — la variedad importa más que llenar
#: la cuota, incluso sin suscriptores todavía. `MAX_PER_CATEGORY_PER_DAY` queda en
#: 20: ningún tema tiene el problema por categoría, todos menos uno tienen 3+
#: categorías propias, así que ese tope nunca fue el que se llenaba solo.
#:
#: El costo medido, no solo el beneficio: con 5, un tema donde un solo pico
#: domina un día (colloky el 16-nov, andesgear el 14-nov) pasa de llenar sus 20
#: lugares a llenar 5 — la cuota queda sin usar el resto si ninguna otra tienda
#: tiene aceptados ese día. Es la contrapartida explícita de priorizar variedad:
#: en los días con pocas tiendas produciendo, el tema publica menos que antes, no
#: más repartido. `test_una_sola_tienda_puede_llenar_un_tema` documentaba el
#: comportamiento viejo y se reescribió para el nuevo, no se borró.
#: **Es el primer número a revisar si el canal necesita volumen y no variedad.**
MAX_PER_STORE_PER_DAY = 5
MAX_PER_CATEGORY_PER_DAY = 20

#: ¿Se retiene un segundo post del mismo producto en el mismo destino y día?
#:
#: 🔴 **Nace apagada a propósito.** Prenderla cambia qué publica el canal, y eso
#: es decisión del dueño: se mide, se reporta y la toma él. Acá está el código y
#: su medición; el interruptor no.
#:
#: El problema que resuelve, medido el 2026-11-11 sobre los 337 posts del 4 al
#: 11-nov: una tienda que emite una fila por color o por talle publica el mismo
#: producto N veces, y **ninguna capa lo veía**. El cooldown de `detector` es por
#: `listing`, y los topes de arriba son por tienda y por categoría. Los dos peores
#: casos medidos:
#:
#:     11-11 tecnologia   7 posts del Parlante Flip 7 de Paris, uno cada 10 min
#:                        durante una hora, los siete a $79.990 y −20%
#:     11-11 deporte      5 posts de las Zapatillas Altamesa de andesgear, dos
#:                        modelos base en cinco colores, los cinco a $132.990
#:
#: Retención medida por día: de 0% a 16%, con el 8-nov en cero. Y seis de las
#: nueve tiendas que publican lo tienen, así que no es el adaptador de una.
DEDUP_ENABLED = False

#: Lo que se le quita al nombre antes de comparar. Son las tres dimensiones que
#: una tienda varía sobre el MISMO producto, verificadas contra lo publicado.
#:
#: ⚠️ El talle está acá por un hallazgo que cambia la elección: `asics` y
#: `volkanica` emiten una fila por talla **y la ponen en el nombre**
#: (`… - talla: 2XL`, `Camisa Hombre Go to Shirt Green / S`). Las dos estrenaron
#: el 2026-11-11, así que el problema crece justo en la dirección que una
#: comparación por nombre exacto no cubre.
_RUIDO = re.compile(
    r"\btalla\s*:?\s*\S+"
    r"|\b(?:xxs|xs|s|m|l|xl|xxl|xxxl|[2-5]xl)\b"
    r"|\b(?:squad|celeste|p[úu]rpura|negro|negra|rojo|roja|rosado|rosada"
    r"|azul|beige|caf[eé]|verde|gris|blanco|blanca|naranjo|naranja"
    r"|plata|plateado|dorado|morado|amarillo|turquesa|fucsia)\b"
    r"|\b(?:hombre|mujer|men|women|man|woman|masculino|femenino|unisex"
    r"|ni[ñn]o|ni[ñn]a|kids|junior)\b",
    re.IGNORECASE,
)


def dedup_key(name: str, price: Decimal) -> str:
    """Clave de "mismo producto" para retener un segundo post en el mismo día.

    **El precio es parte de la clave, y eso es el hallazgo central de la
    medición, no una cautela.** Con solo el nombre normalizado, 3 de 33 retenidos
    eran productos distintos —la clave se degeneraba y juntaba un botín beige de
    $67.990 con uno café de $31.990—. Agregando el precio, los falsos positivos
    medidos sobre los veredictos a mano pasan a **cero**, y lo que se pierde es
    casi nada: un producto real con el mismo nombre normalizado a dos precios es
    el caso raro, y cuando aparece conviene publicar los dos.

    ⚠️ Esto **no es identidad de producto** y no contradice la regla 6. Agrupar
    dos nombres en un `product` afirma que son el mismo producto y una afirmación
    falsa ahí contamina series para siempre; retener un post no afirma nada y su
    costo máximo es publicar una oferta menos. Son riesgos asimétricos y por eso
    acá sí se puede normalizar el nombre, mientras en `catalog/identity.py` sigue
    prohibido.
    """
    limpio = _RUIDO.sub(" ", name.lower())
    limpio = re.sub(r"[^0-9a-záéíóúñü]+", " ", limpio).strip()
    return limpio + "|" + str(price)

#: Espaciado mínimo entre posts. El pipeline produce en dos ráfagas de 12 h; sin
#: esto el canal escupiría la cuota entera en cuatro minutos y quedaría mudo el
#: resto del día.
#:
#: **10 min desde el 2026-11-09**, bajado de 30 por decisión del dueño. Pasó por
#: 45 y por 30; a 30 era `MAX_PER_DAY` mirado de otra manera (30 posts en 15 h es
#: exactamente uno cada media hora), y eso ya no vale: con la cuota de cada tema
#: en 20 (migración 55) **el espaciado se había vuelto el limitante real**.
#:
#: Medido el 2026-11-09, el primer día con cuota 20: el canal publicó **29 de
#: 160**, y los cinco por tema no eran casualidad — la ventana abrió a las 11:00
#: UTC y a uno cada 30 min, en dos horas y media, cinco es todo lo que cabe. El
#: techo del día no lo ponía la cuota ni el detector sino el reloj.
#:
#: La aritmética nueva, que es la que hay que recalcular cada vez que esto se
#: toca:
#:
#:     ventana 08:00-23:00 de Santiago = 15 h = 900 min
#:     900 / 10 = 90 posts posibles por destino  ≫  cuota 20   ⇒ la cuota decide
#:     900 / 30 = 30 posibles, pero los candidatos vencen a las 13 h
#:                (`MAX_AGE_HOURS`), así que el techo real eran ~17   ⇒ el reloj
#:                decidía
#:
#: Con 10 min un tema llena sus 20 en 200 min, muy dentro de la vida de un
#: candidato. ⚠️ Y el chat pasa a poder recibir hasta **48 mensajes/hora** con los
#: ocho temas; se acepta por lo mismo que los topes finos en 20 — el canal no
#: tiene suscriptores y lo que importa hoy es el volumen de ofertas. Es el tercer
#: número a revisar cuando los haya, después de los dos topes.
#:
#: `MAX_PER_DAY` queda en 30 y **ya no es la misma decisión**: solo rige para un
#: canal sin temas, que no es el caso de producción.
MIN_MINUTES_BETWEEN = 10

#: Ventana de publicación, hora de Santiago. `END` es exclusiva.
#:
#: 15 h desde el 2026-10-21 (eran 9-22, o sea 13 h). El pedido fue "15 horas
#: disponibles" sin fijar el horario, así que se corrió una hora hacia cada lado:
#: **8-23**. Se eligió así y no 9-24 porque publicar a medianoche contradice el
#: criterio que ya estaba escrito acá —nadie compra un taladro de madrugada— y las
#: 23:00 todavía es horario de mirar el teléfono.
WINDOW_START_HOUR = 8
WINDOW_END_HOUR = 23

#: Vencimiento del candidato. Un aceptado que no entró en la cuota de ayer no se
#: publica hoy: su precio tiene más de un ciclo de scraping de antigüedad y no
#: está verificado. Si la oferta sigue viva, la pasada siguiente la vuelve a
#: detectar con precio fresco. Es preferible perder una oferta a publicar un
#: precio que ya no existe — eso es exactamente lo que el canal promete no hacer.
MAX_AGE_HOURS = 13


@dataclass(frozen=True)
class Candidate:
    """Un aceptado listo para evaluar contra la cuota, con lo que el mensaje pide."""

    candidate_id: int
    listing_id: int
    store_id: int
    store_name: str
    category_id: int | None
    category_name: str | None
    name: str
    url: str
    price: Decimal
    p50: Decimal
    discount_real: Decimal
    score: Decimal | None
    detected_at: datetime
    #: p10 de la baseline vigente: el "piso habitual" de los últimos 60 días.
    p10: Decimal | None = None
    #: Slug de la tienda. Lo usa `publisher.stock` para decidir si sabe leer su
    #: ficha. Con default porque los tests puros del ranker construyen `Candidate`
    #: a mano y la tienda no les importa.
    store_slug: str | None = None
    #: Mínimo con stock de los 60 días PREVIOS a esta observación — excluyéndola.
    #: No se puede usar `listing_baselines.min_60d` para esto: las baselines se
    #: recomputan antes de correr el detector, así que ese mínimo ya incluye el
    #: precio de la oferta y `price <= min_60d` sería cierto para todo aceptado
    #: que sea mínimo. La afirmación "el más barato en 60 días" quedaría vacía.
    min_prior: Decimal | None = None
    #: Slug de la categoría. Lo usa `publisher.formatter` para decidir si el copy
    #: lleva precio por unidad de medida, que solo significa algo en supermercado:
    #: el precio por kilo de un notebook no le dice nada a nadie.
    category_slug: str | None = None
    #: Precio por unidad de medida de ESTA observación y su base, tal como los
    #: declaró la tienda (ver la migración 34). Van juntos o no van: `10GR` y
    #: `100UN` son bases legítimas y el número no significa nada sin la etiqueta.
    #: Opcional de verdad — lo trae el 95% del supermercado y ~nada del resto, y
    #: que falte no puede frenar una oferta.
    pum_price: Decimal | None = None
    pum_label: str | None = None
    #: Promoción de multicompra de ESA observación. Los tres juntos o ninguno (lo
    #: hace cumplir el CHECK de la migración 46). ⚠️ Cuando vienen, el
    #: `discount_real` del candidato se midió contra el precio unitario **bajo la
    #: condición**, así que el copy **tiene** que declararla: ver
    #: `pricing.detector.evaluate` y `publisher.formatter.promo_line`.
    promo_qty: int | None = None
    promo_total: Decimal | None = None
    promo_label: str | None = None
    #: Condición del precio de ESA observación, verbatim de la tienda
    #: ("Club Unimarc"). Es independiente de la promo de multicompra: califica el
    #: precio unitario, no el total por N. Cuando viene, el copy la declara — un
    #: descuento con letra chica escondida es una oferta falsa (migración 47).
    price_condition: str | None = None


@dataclass(frozen=True)
class PostedToday:
    """Lo ya publicado hoy en el canal. Es el estado contra el que corre la cuota."""

    total: int = 0
    by_store: dict[int, int] = field(default_factory=dict)
    by_category: dict[int | None, int] = field(default_factory=dict)
    last_posted_at: datetime | None = None
    #: `(store_id, dedup_key)` de lo ya publicado hoy en ESTE destino.
    #:
    #: ⚠️ La tienda es parte de la clave a propósito, y es una corrección medida:
    #: sin ella, el mismo producto en dos tiendas colapsaba. Pasó dos veces entre
    #: el 4 y el 11-nov —un microondas Thomas en `easy` y `paris`, unos audífonos
    #: en `paris` y `falabella`, los dos al mismo precio— y **cada comercio es una
    #: opción de compra distinta**: despacho, garantía y medios de pago no son los
    #: mismos. Retener uno le saca al suscriptor la opción, no el ruido. Cuesta 2
    #: retenciones de 31 sobre lo publicado.
    dedup_keys: set[tuple[int, str]] = field(default_factory=set)


def local_day_bounds(now: datetime) -> tuple[datetime, datetime]:
    """Comienzo y fin del día calendario de Santiago que contiene a `now`."""
    local = now.astimezone(TZ)
    start = local.replace(hour=0, minute=0, second=0, microsecond=0)
    return start, start + timedelta(days=1)


def within_window(now: datetime) -> bool:
    """¿Es horario de publicar? Nadie compra un taladro a las 4 de la mañana."""
    return WINDOW_START_HOUR <= now.astimezone(TZ).hour < WINDOW_END_HOUR


def is_fresh(candidate: Candidate, now: datetime) -> bool:
    return now - candidate.detected_at <= timedelta(hours=MAX_AGE_HOURS)


def select(
    candidates: Sequence[Candidate],
    *,
    posted: PostedToday,
    now: datetime,
    limit: int | None = None,
    max_per_day: int = MAX_PER_DAY,
) -> list[Candidate]:
    """Los candidatos que pueden publicarse ahora, en orden de publicación.

    Greedy por `score` descendente con los topes aplicados sobre la marcha. No
    hace falta nada más sofisticado: los topes por tienda y por categoría YA
    fuerzan la mezcla, porque en cuanto se llenan dejan pasar al siguiente
    candidato distinto aunque tenga menos score. Un round-robin explícito
    ordenaría distinto los mismos seis mensajes.

    Devuelve `[]` cuando no toca publicar — fuera de ventana, cuota agotada o
    demasiado pronto desde el último post. El daemon llama con `limit=1`.

    `max_per_day` es la cuota del destino: `MAX_PER_DAY` para un canal sin temas,
    `telegram_topics.daily_quota` para un tema de grupo-foro. `posted` tiene que
    venir del MISMO destino que la cuota, o el tope se aplica contra la cuenta
    equivocada.
    """
    if not within_window(now):
        return []

    if posted.last_posted_at is not None:
        if now - posted.last_posted_at < timedelta(minutes=MIN_MINUTES_BETWEEN):
            return []

    remaining = max_per_day - posted.total
    if remaining <= 0:
        return []

    by_store = dict(posted.by_store)
    by_category = dict(posted.by_category)
    # Las claves arrancan con lo YA publicado hoy en este destino y se acumulan
    # dentro del loop: sin lo segundo, una sola corrida con `limit=None` elegiría
    # los siete Flip 7 de una vez, porque ninguno estaría "ya publicado".
    vistos = set(posted.dedup_keys) if DEDUP_ENABLED else set()

    # `score` puede ser None solo por un bug (el detector siempre lo calcula al
    # aceptar); esos van al fondo en vez de reventar la comparación.
    ordered = sorted(
        (c for c in candidates if is_fresh(c, now)),
        key=lambda c: (c.score is None, -(c.score or Decimal(0)), c.candidate_id),
    )

    chosen: list[Candidate] = []
    for candidate in ordered:
        if len(chosen) >= remaining:
            break
        if limit is not None and len(chosen) >= limit:
            break
        clave = (
            (candidate.store_id, dedup_key(candidate.name, candidate.price))
            if DEDUP_ENABLED
            else None
        )
        if clave is not None and clave in vistos:
            logger.info(
                "dedup store=%s candidato=%s clave=%r",
                candidate.store_slug or candidate.store_id,
                candidate.candidate_id,
                clave,
            )
            continue
        if by_store.get(candidate.store_id, 0) >= MAX_PER_STORE_PER_DAY:
            continue
        if by_category.get(candidate.category_id, 0) >= MAX_PER_CATEGORY_PER_DAY:
            continue
        chosen.append(candidate)
        if clave is not None:
            vistos.add(clave)
        by_store[candidate.store_id] = by_store.get(candidate.store_id, 0) + 1
        by_category[candidate.category_id] = (
            by_category.get(candidate.category_id, 0) + 1
        )
    return chosen


# -----------------------------------------------------------------------------
# Carga de datos
# -----------------------------------------------------------------------------

#: La query vive acá y no en `detector.accepted_since` a propósito: el dueño de
#: una consulta es quien la consume. El detector no sabe ni tiene por qué saber
#: qué campos necesita el mensaje del canal.
_CANDIDATES_SQL = """
    SELECT dc.id AS candidate_id,
           dc.listing_id,
           dc.price,
           dc.p50_60d      AS p50,
           dc.discount_real,
           dc.score,
           dc.detected_at,
           l.store_id,
           l.category_id,
           l.name_raw      AS name,
           l.url,
           s.name          AS store_name,
           s.slug          AS store_slug,
           c.name          AS category_name,
           c.slug          AS category_slug,
           b.p10_60d       AS p10,
           pum.pum_price,
           pum.pum_label,
           -- La promo de multicompra sale del MISMO join que el pum: es la misma
           -- fila de `price_points` (la observación que se publica), así que no
           -- hace falta otro join. Ver la migración 46.
           pum.promo_qty,
           pum.promo_total,
           pum.promo_label,
           pum.price_condition,
           (SELECT MIN(pp.price_effective)
              FROM price_points AS pp
             WHERE pp.listing_id = l.id
               AND pp.in_stock
               AND pp.observed_at >= dc.detected_at - INTERVAL '60 days'
               AND pp.observed_at <  dc.detected_at) AS min_prior
      FROM deal_candidates AS dc
      JOIN listings        AS l ON l.id = dc.listing_id
      JOIN stores          AS s ON s.id = l.store_id
      -- El ruteo canal↔categoría. El INNER JOIN es la guarda: un candidato de
      -- una categoría que no está ruteada a este tier simplemente no existe
      -- para él.
      --
      -- `$3` es el tema: cuando viene, el candidato además tiene que pertenecer a
      -- una categoría mapeada A ESE tema. Una categoría del tier con `topic_id`
      -- NULL no entra en ningún tema — queda muda, y de avisarlo se encarga
      -- `publisher.poster`, porque desde acá es indistinguible de no tener
      -- ofertas. Con `$3` NULL la query es la de siempre: el canal sin temas.
      JOIN telegram_tier_categories AS tc
             ON tc.category_id = l.category_id
            AND tc.tier_id = $1
            AND ($3::int IS NULL OR tc.topic_id = $3)
      LEFT JOIN categories        AS c ON c.id = l.category_id
      LEFT JOIN listing_baselines AS b ON b.listing_id = l.id
      -- El precio por unidad de medida de LA observación que se publica, no el
      -- último conocido: `detected_at` ES el `observed_at` de esa observación
      -- (lo fija `detector._load_candidates`), así que el join cae sobre la PK de
      -- `price_points` y trae a lo sumo una fila. Un MAX(observed_at) traería el
      -- pum de un precio distinto del que dice el mensaje.
      LEFT JOIN price_points      AS pum ON pum.listing_id  = l.id
                                        AND pum.observed_at = dc.detected_at
     WHERE dc.verdict = 'accepted'
       -- También protege candidatos ya aceptados si se cierra la publicación
       -- después de detectarlos: la ingesta y sus series siguen intactas.
       AND s.publish_enabled
       -- Agotado en la ficha: no se publica. `NULL` (no se verificó, tienda sin
       -- verificador, o la ficha no respondió) sí pasa — la duda no bloquea.
       -- Ver `publisher/stock.py` y la migración 30.
       AND dc.stock_ok IS NOT FALSE
       AND dc.detected_at >= $2
       AND NOT EXISTS (
           SELECT 1 FROM deal_posts AS dp
            WHERE dp.candidate_id = dc.id AND dp.tier_id = $1
       )
     ORDER BY dc.score DESC NULLS LAST, dc.id
"""


async def load_candidates(
    conn: asyncpg.Connection,
    *,
    tier_id: int,
    now: datetime,
    topic_id: int | None = None,
) -> list[Candidate]:
    """Aceptados frescos y sin publicar en este canal (o en este tema)."""
    rows = await conn.fetch(
        _CANDIDATES_SQL, tier_id, now - timedelta(hours=MAX_AGE_HOURS), topic_id
    )
    return [Candidate(**dict(row)) for row in rows]


async def load_posted_today(
    conn: asyncpg.Connection,
    *,
    tier_id: int,
    now: datetime,
    topic_id: int | None = None,
) -> PostedToday:
    """Cuánto se publicó hoy en este canal, en día calendario de Santiago.

    Cuenta TODA fila de `deal_posts`, incluidas las que quedaron con
    `telegram_message_id` NULL. Esa fila significa "se reservó y el envío pudo
    haber salido": contarla es el lado seguro de la duda — como mucho se publica
    una oferta menos hoy.

    Con `topic_id` cuenta solo lo publicado en ese tema, que es la unidad de
    cuota del grupo-foro. Las filas anteriores a la migración 26 tienen
    `topic_id` NULL y por eso no cuentan para ningún tema: son del canal sin
    temas, y mezclarlas haría que los temas nacieran con la cuota ya gastada.
    """
    day_start, day_end = local_day_bounds(now)
    rows = await conn.fetch(
        """
        SELECT l.store_id, l.category_id, dp.posted_at,
               l.name_raw, dc.price
          FROM deal_posts      AS dp
          JOIN deal_candidates AS dc ON dc.id = dp.candidate_id
          JOIN listings        AS l  ON l.id  = dc.listing_id
         WHERE dp.tier_id = $1
           AND dp.posted_at >= $2
           AND dp.posted_at <  $3
           AND ($4::int IS NULL OR dp.topic_id = $4)
        """,
        tier_id,
        day_start,
        day_end,
        topic_id,
    )

    by_store: dict[int, int] = {}
    by_category: dict[int | None, int] = {}
    last: datetime | None = None
    for row in rows:
        by_store[row["store_id"]] = by_store.get(row["store_id"], 0) + 1
        by_category[row["category_id"]] = by_category.get(row["category_id"], 0) + 1
        if last is None or row["posted_at"] > last:
            last = row["posted_at"]

    # Se computan siempre, aunque `DEDUP_ENABLED` esté apagada: las filas ya
    # están en memoria y así prender el flag no necesita redesplegar la query.
    claves = {
        (row["store_id"], dedup_key(row["name_raw"], row["price"]))
        for row in rows
        if row["name_raw"] is not None and row["price"] is not None
    }
    return PostedToday(len(rows), by_store, by_category, last, claves)


async def next_batch(
    conn: asyncpg.Connection,
    *,
    tier_id: int,
    now: datetime,
    limit: int | None = 1,
    topic_id: int | None = None,
    max_per_day: int = MAX_PER_DAY,
) -> list[Candidate]:
    """Qué publicar ahora mismo en este destino. `[]` es la respuesta normal.

    El destino es el canal (`topic_id=None`, cuota `MAX_PER_DAY`) o un tema del
    grupo (`topic_id` + su `daily_quota`). Los dos argumentos van juntos siempre:
    contar los posts de un tema contra la cuota del canal entero dejaría a cada
    tema publicando seis.
    """
    posted = await load_posted_today(
        conn, tier_id=tier_id, now=now, topic_id=topic_id
    )
    candidates = await load_candidates(
        conn, tier_id=tier_id, now=now, topic_id=topic_id
    )
    chosen = select(
        candidates, posted=posted, now=now, limit=limit, max_per_day=max_per_day
    )
    logger.debug(
        "ranker tier=%s topic=%s: %d candidatos, %d publicados hoy, %d elegidos",
        tier_id,
        topic_id,
        len(candidates),
        posted.total,
        len(chosen),
    )
    return chosen
