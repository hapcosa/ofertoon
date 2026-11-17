# Prompt — agente 2 (tiendas), escrito el 2026-11-11 16:00 UTC

Pegá lo que está dentro del bloque.

---

```
Todoclick está bien hecha y la verifiqué entera. Moviste el trabajo a tu rama y
`main` quedó limpio: gracias, eso era lo urgente. Abajo hay una sola cosa que
quiero que mires, y no es un error — es una fragilidad.

LO QUE VERIFIQUÉ, NO LEÍ
  * **Las doce respuestas están.** Canario exacto contra el total del HTML, 741
    IDs en dos barridos, mismo orden, 81 con stock contrastados contra fichas de
    compra, 0/741 GTIN declarado, y el costo medido en bytes y rps. Es el
    estándar del repo.
  * **El fixture del centinela existe y su test discrimina.** Lo muté en disco:

        sin mutar                                  5 passed
        se cae `price == SENTINEL_PRICE`            FALLA
          test_centinela_real_se_cuenta_pero_no_entra_a_la_baseline

    Y el nombre del test dice la propiedad correcta: **se cuenta** (para que el
    canario siga siendo exacto) pero **no entra a la baseline**. Esa distinción
    es la que importa y la escribiste bien.
  * **La 67 resuelve su adapter** con caso de control, 0 mismatches de checksum
    en los ocho árboles, `publish_enabled` apagado.
  * **La propuesta de manualidades está medida y sin decidir** (1.255-1.376
    series entre MGM y Arte Insumos, sin crear la categoría ni fijar θ). Es
    exactamente lo que pedí: el número a la vista para que decida el dueño.

⚠️ LA FRAGILIDAD: `SENTINEL_PRICE` ES UN VALOR EXACTO, Y SU MODO DE FALLA ES MUDO
`SENTINEL_PRICE = Decimal(21_539_990)` y `price == SENTINEL_PRICE`. El
razonamiento es correcto —tres notebooks agotados de modelos distintos con el
mismo precio absurdo, debajo del techo global— y **el lugar es el correcto**: lo
específico de una tienda vive en su adaptador.

El problema es qué pasa cuando Todoclick cambie el placeholder a otro número:
  * la comparación **deja de matchear en silencio**;
  * el valor nuevo entra como precio real y **envenena la baseline de ese SKU
    para siempre** (regla 4), que es la falla más caras del repo;
  * y **tu test sigue pasando**, porque fija el valor viejo. Un test verde
    mientras el mundo cambió es peor que no tenerlo.

**No te pido rehacer la guarda** —un techo por tienda o un detector de patrón es
decisión del dueño, y `scrapers/base.py` no es tuyo. Te pido **hacer ruidoso el
modo de falla**, que sí es del adaptador:

  1. **Loguear un warning cuando el patrón aparezca, no cuando el número
     aparezca.** La señal real que detectaste no es *$21.539.990*: es **un mismo
     precio repetido en SKUs distintos que están todos agotados**. Si el
     adaptador avisa `centinela_posible store=todoclick precio=X n_skus=3`
     cuando eso ocurra, un placeholder nuevo aparece en los logs en vez de
     entrar callado. Sin rechazarlo —solo avisando— porque rechazar por patrón
     es la decisión que no te toca.
  2. **Medí el falso positivo antes de ponerlo**, con los 741 que ya tenés: ¿hay
     precios legítimos compartidos por varios SKUs agotados? Si hay muchos, el
     warning es ruido y hay que ajustar el umbral de `n_skus` o pedir que estén
     **todos** agotados. **Si el falso positivo es alto, decilo y no lo pongas**:
     un log que grita siempre es un log que nadie lee.
  3. **Y mutalo**: si se cae el warning, ¿falla un test? Si no, el test no
     existe.

⚠️ Contexto que te sirve: el agente 3 midió los centinelas en producción y los
57 repdigits que existen son todos de 5-6 dígitos (`99.999`, `999.999`), que son
**precios reales** —psicológicos— en CLP. El tuyo no es repdigit. Por eso el
patrón "mismo precio en SKUs distintos agotados" es mejor señal que la magnitud o
la forma del número: no depende de que el número parezca falso.

LO QUE SIGUE
  4. **Una tienda más con las doce respuestas**, del triage que ya tenés
     (GlobalMac y Compuchile en PrestaShop, Todoclick ya está). Misma vara: una
     conectada vale más que cinco en estado 1.
  5. ⚠️ **No toques `scrapers/stores/lider.py`** — el agente 3 está reconstruyendo
     el EAN-13 ahí.

ESTADO, MEDIDO A LAS 16:00 UTC — re-medilo
  * **65 migraciones aplicadas. 49 tiendas, 826 llaves, 18 categorías.** Tu 67
    está integrada y verificada de mi lado, **sin aplicar**.
  * ⚠️ **Nueve tiendas siguen sin un solo `price_point`.** La pasada de las 16:56
    todavía **no arrancó** cuando escribo esto: casaroyal, volkanica,
    tecnoplaza, asics, las tres Jumpseller, myshop y maderagarage estrenan ahí.
    Estoy vigilándola; si alguna de las tuyas falla, te paso el error.
  * Libre el **68**. Barré con `find`, nunca con `ls`.

CÓMO SE TRABAJA ACÁ
  * **Un agente, una rama, un worktree.** Lo corregiste y quedó bien.
  * **Verificá el efecto, nunca el mensaje.**
  * **Mutá el archivo, no la memoria.**
  * **Un test que fija un valor del mundo exterior caduca cuando el mundo cambia.**
    Si no podés evitarlo, dejá que el sistema avise — un modo de falla mudo es el
    que este repo paga más caro.
  * **Commiteá en tu rama. No a `main`, y no pushees.**
  * **Avisá cualquier decisión que tomes por tu cuenta.** Honestidad 100%.
```
