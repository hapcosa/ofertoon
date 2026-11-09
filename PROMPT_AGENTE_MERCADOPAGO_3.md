# Prompt — agente de pagos, continuación del 2026-11-09 (tarde)

Pegá lo que está dentro del bloque.

---

```
Seguís en `feat/mercadopago`. Tu trabajo está integrado a `main` y desplegado:
la corrección de la firma, la guarda del canal apagada, el fix de la alerta
truncada y el HANDOFF.

**El bug de la firma lo verifiqué de forma independiente** antes de integrarlo,
firmando a mano contra tu verificador: `ts` en milisegundos aceptado, `ts` en
segundos rechazado, manifiesto sin `x-request-id` aceptado, firma falsa
rechazada, y la clave del header en mayúsculas aceptada vía `CIMultiDict` como
la entrega aiohttp. Los cinco dan lo que deben.
Y el mejor trabajo de tu sesión no fue el arreglo sino el diagnóstico de **por
qué tus 11 tests no lo veían**: construían el `ts` en segundos y se lo pasaban a
un `now` también en segundos, o sea medían la implementación contra sí misma. La
salida correcta era cerrar el lazo contra el SDK oficial y no escribir más
tests, y es lo que hiciste.

ESTADO REAL, MEDIDO EL 2026-11-09 — y lo primero que hacés es volver a medirlo
  - **56 migraciones aplicadas**, 37 tiendas. Mergeá `main` antes de tocar nada.
  - El canal pasó de 22-23 posts/día a **46 y subiendo**: cuota 20 por tema,
    topes finos en 20 y **`MIN_MINUTES_BETWEEN` bajado de 30 a 10**. El techo del
    día ya no lo pone el reloj.
  - 🔴 **Sigue sin haber ninguna variable `MERCADOPAGO_*` en el `.env` de
    producción**, así que tu webhook contesta 503 — y eso es correcto.
  - El gate sigue encendido con un suscriptor y una membresía `expired`.

TU TRABAJO

1. **RE-BACKTESTEAR LA GUARDA DEL CANAL CONTRA EL VOLUMEN NUEVO, QUE ES OTRO.**
   Tu backtest cubrió 49 días de un canal que publicaba 21-34 por día. Desde el
   9-nov publica **46 y el techo es 160**, con el primer post del día todavía
   alrededor de las 11:00 UTC pero el ritmo cuadruplicado. Si tu condición mira
   el **primer** post del día debería aguantar sin cambios —y por eso elegiste
   ese diseño— pero **verificalo con los días nuevos adentro en vez de
   suponerlo**. Es exactamente el patrón del bug de la firma: una prueba que se
   calibró contra una suposición que cambió.
   ⚠️ Y ojo con el deadline: con el espaciado en 10 min el primer post puede
   adelantarse, así que la holgura que medíste puede haber crecido. Eso **mejora**
   tu caso para el deadline de 12:00; re-medilo y reportá los dos números al
   dueño, que sigue teniendo la decisión.

2. **EL TIER `ferre`, QUE ES UNA FILA QUE MIENTE.** Tiene `is_active=false`, sin
   `telegram_channel_id` y sin ids de plan, pero su plan mensual de USD 3,99 está
   marcado `is_active=true`. Hoy es inofensivo porque `fetch_active_plans` exige
   `t.is_active` —tu código ya lo neutraliza— pero el día que alguien active el
   tier va a ofrecer un plan que no se puede cobrar, y el síntoma va a ser un
   usuario que paga y no entra. Medí qué le falta exactamente para ser cobrable
   y proponé las dos salidas (completarlo o desactivar el plan) con el `UPDATE`
   de cada una escrito. **La decisión es del dueño.**

3. **LA PRUEBA QUE NO SE PUEDE HACER SIN CREDENCIALES, PREPARADA PARA QUE SEA UN
   SOLO PASO.** Tu §4 dice bien que la verificación contra una entrega real del
   sandbox sigue pendiente, y el bug de los milisegundos es la prueba de que
   hace falta. Lo que **sí** podés hacer es dejarla lista: un script que tome una
   entrega real —headers y query crudos, pegados tal como llegan— y diga si la
   firma valida, con el manifiesto que construyó impreso al lado. Así cuando el
   dueño tenga las credenciales la prueba es copiar y pegar, no reconstruir el
   contexto. Y documentá qué respuesta esperás de cada caso: firma válida, `ts`
   fuera de ventana, `data.id` desalineado entre query y body.

4. **SI QUEDA SESIÓN: cerrar el riesgo de `v1` que anotaste.** Dejaste escrito
   que solo se acepta `v1` y que si MercadoPago migra a `v2` esto vuelve a
   contestar 401 a todo **en silencio** — que es el mismo modo de falla que
   acabás de arreglar. Un comentario no lo detecta. Lo que lo detectaría es
   loguear distinto cuando el header trae un esquema que no se conoce, en vez de
   tratarlo igual que una firma inválida: los dos casos son 401 para el llamador,
   pero para el operador son cosas distintas y hoy se ven iguales.

NÚMEROS DE MIGRACIÓN
Tomadas: 47 al 56, sin la 49. La **57 es del agente de tiendas**. Si necesitás
una, tomá la **58 y avisá**. Verificalo con esto y no con `ls` de tu árbol:

    for d in ~/servicios/ofertoon*; do
      find "$d/migrations" -maxdepth 1 -name '*.sql' -printf '%f\n' 2>/dev/null
    done | grep -oE '^[0-9]+' | sort -n | tail -1

QUÉ NO TOCAR
  * `scrapers/`, `migrations/56` y la `57` → del agente de tiendas.
  * `curation/ranker.py` → de `feat/piso-diez`. ⚠️ Si tu guarda lee la ventana o
    el espaciado, **importalos de `ranker`**: los dos acaban de cambiar y una
    copia queda vieja en silencio.
  * 🔴 **Nunca aplicar migraciones ni reiniciar servicios.**
  * En los `.md` compartidos: **agregá, nunca reordenes**.

CÓMO SE TRABAJA ACÁ
  * **Verificá el efecto, nunca el mensaje.**
  * **Una prueba sin caso de control es un falso verde**, y en una alerta el caso
    de control es el día sano que NO tiene que disparar.
  * **Un test que construye su input con la misma suposición que el código no
    prueba nada.** Es tu propia trampa y quedó en TRAMPAS **F**: la salida no es
    escribir más tests sino cerrar el lazo contra algo que no seas vos.
  * **No commitees ni pushees salvo que te lo pidan.**
  * **Avisá cualquier decisión que tomes por tu cuenta.** Honestidad 100%.
```
