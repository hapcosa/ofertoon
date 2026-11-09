# Prompt — categoría `mascotas` y el ruteo a temas (agente de pagos/curación)

Pegá lo que está dentro del bloque.

---

```
Cambio de foco: tu trabajo de pagos está entregado y lo que queda ahí depende de
credenciales que no tenés. Esto es de curación y ruteo, que es la otra mitad de
tu lane (ya tocaste `publisher/daemon.py` y `guarda_canal`).

PRIMERO
Leé CLAUDE.md §Pasos 2 completo —cómo llega una oferta a un tema son tres tablas—
y mergeá `main`, que trae Spacestore (migración 56), el espaciado en 10 min y tu
propio trabajo ya integrado.

EL HALLAZGO QUE MOTIVA ESTO, MEDIDO EL 2026-11-09
**Cuatro tiendas ya traen productos de mascotas y nadie los ve como tales.**

    jumbo        llave `mascotas`              → categoría `supermercado`
    santaisabel  llave `mascotas`              → categoría `supermercado`
    tottus       llave `CATG27078/Mascotas`    → categoría `supermercado`
    unimarc      llave `mascotas`              → categoría `supermercado`

El dueño quiere un tema de mascotas y va a cablear el `message_thread_id` él
mismo. Lo que falta del lado del sistema es la categoría y el ruteo — y **el
catálogo ya está entrando**, así que es la vertical más barata que queda: no hay
tienda nueva que investigar.

TU TRABAJO — migración 57

1. **CREAR LA CATEGORÍA `mascotas`** con θ de partida **explícito y anotado como
   NO CALIBRADO** (§Pasos 1.6). No lo copies de `supermercado` sin decir por qué:
   el supuesto de que un alimento para perro descuenta como un fideo es
   exactamente lo que el backtest tendría que confirmar, y no puede todavía
   —necesita 30 días de serie más 30 de futuro—. Declaralo y fechalo.

2. ⚠️ **LA TRAMPA QUE DECIDE ESTA MIGRACIÓN, Y HAY QUE RESOLVERLA A OJOS
   ABIERTOS.** `db.upsert_listing` tiene esto, y es deliberado:

       -- La categoría NO se pisa. Las búsquedas de una tienda se solapan y si la
       -- última pasada mandara, el listing rebotaría de categoría entre corridas
       -- y con él su umbral de descuento. La primera categoría que lo vio manda.
       category_id = COALESCE(listings.category_id, EXCLUDED.category_id)

   O sea **re-apuntar la llave de `supermercado` a `mascotas` NO mueve ni un
   listing existente**: los que ya están siguen en `supermercado` para siempre y
   solo los SKUs nuevos caerían en la categoría nueva. El tema de mascotas
   arrancaría casi vacío y llenándose a goteo.
   Las dos salidas, y cada una tiene un costo que hay que escribir en el header:
     - **(a) Solo las llaves.** El tema se llena con lo que entre de ahora en
       adelante. Honesto y lento; no toca ninguna serie existente.
     - **(b) Las llaves más un `UPDATE listings SET category_id` para los
       listings de esas cuatro llaves.** El tema arranca con catálogo, pero
       **re-atribuye series que ya existen**: su historia de precios no cambia
       —eso vive en `price_points`— pero **cambia el θ que las juzga**, y los
       candidatos ya persistidos en `deal_candidates` quedan apuntando a la
       categoría vieja. Medí cuántos listings son antes de proponerlo.
   **Medí las dos y recomendá una; la elección es del dueño.**

3. **EL TEMA.** Creá la fila en `telegram_topics` con `daily_quota = 20` —igual
   que los otros ocho (migración 55)— y **`message_thread_id` en NULL**, que es
   lo correcto: una migración no puede inventar ese número, sale del link de un
   mensaje del tema y lo tiene que leer el dueño. Un tema sin thread no es un
   destino y no rompe nada mientras espera. Dejá en el header el `UPDATE` exacto
   para cablearlo.
   Y recalculá la aritmética de §Pasos 2 con nueve temas: 9 × 20 = **180/día**, y
   `MAX_PER_CATEGORY_PER_DAY = 20` con una sola categoría ruteada deja el tema
   topeado en 20, que coincide con su cuota. Verificalo, no lo supongas.

4. **VERIFICAR EL EFECTO, NO EL MENSAJE.** Las `store_categories` **no las ve
   ningún test** (el `_truncate_state` del conftest las trunca), así que esto se
   comprueba aplicando la secuencia completa sobre una base descartable propia y
   mirando las filas. Con caso de control: una llave que **no** debería moverse
   —cualquier otra de `supermercado`— tiene que seguir donde estaba.

5. **SI QUEDA SESIÓN: lo de pagos que no depende de credenciales.** El tier
   `ferre` sigue siendo una fila que miente y ya lo congelaste en un test; lo que
   falta es la propuesta con los dos `UPDATE` escritos para que el dueño elija.

NÚMEROS DE MIGRACIÓN
Tomadas: 47 al 56, sin la 49. La **57 es tuya**. El agente de tiendas tiene la
**58 en adelante**. Verificalo con esto y no con `ls` de tu árbol:

    for d in ~/servicios/ofertoon*; do
      find "$d/migrations" -maxdepth 1 -name '*.sql' -printf '%f\n' 2>/dev/null
    done | grep -oE '^[0-9]+' | sort -n | tail -1

QUÉ NO TOCAR
  * `scrapers/` entero y las migraciones 58+ → del agente de tiendas.
  * 🔴 **Nunca aplicar migraciones ni reiniciar servicios.**
  * ⚠️ **Nunca editar una migración ya aplicada, ni sus comentarios.** El
    checksum cubre el archivo completo: el 9-nov se reescribió el header de la 56
    ya aplicada y quedó en `checksum_mismatch`, que **bloquea toda aplicación
    posterior**. Está en TRAMPAS **F**.
  * En los `.md` compartidos: **agregá, nunca reordenes**.

CÓMO SE TRABAJA ACÁ
  * **Verificá el efecto, nunca el mensaje.**
  * **Una prueba sin caso de control es un falso verde.**
  * **Un cambio de θ o de cuota es decisión de producto**: se mide, se reporta y
    la toma el dueño.
  * **No commitees ni pushees salvo que te lo pidan.**
  * **Avisá cualquier decisión que tomes por tu cuenta.** Honestidad 100%.
```
