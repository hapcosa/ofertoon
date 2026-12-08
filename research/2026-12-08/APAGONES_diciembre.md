# Dos apagones en diez días: 25 h sin ingesta y nadie se enteró

Medido el **2026-12-08 entre las 14:04 y las 14:40 UTC** contra producción, al
volver a una sesión que había desplegado la migración 80 el 28-nov. Ninguno de
los dos apagones lo causó el código del repo ni las tiendas.

---

## 1. La foto: todas las pasadas desde el 28-nov

```
28-Nov 00:51   779 corridas  ok=554 partial=149 failed=76   obs= 92.578
28-Nov 12:59   779           ok=560 partial=135 failed=84   obs= 96.410
29-Nov 01:07   780           ok=547 partial=148 failed=85   obs= 97.138
29-Nov 14:17   779           ok=562 partial=134 failed=83   obs= 96.459
30-Nov 02:42   779           ok=570 partial=123 failed=86   obs= 93.982
                              ← 38 h sin una pasada completa
01-Dec 16:58    76           ok=74  partial=1   failed=1    obs= 22.884   truncada
02-Dec 13:08    40           ok=36  partial=3   failed=1    obs=  9.857   truncada
03-Dec 01:08   780           ok=562 partial=113 failed=105  obs= 93.817
   … seis pasadas sanas …
06-Dec 17:12   779           ok=391 partial=97  failed=291  obs= 67.416   ← arranca
07-Dec 07:29   779           ok=0   partial=0   failed=779  obs=      0   🔴
07-Dec 19:50   779           ok=0   partial=0   failed=779  obs=      0   🔴
08-Dec 08:10   779           ok=0   partial=0   failed=779  obs=      0   🔴
08-Dec 14:06   (pasada de rescate, disparada a mano)
```

⚠️ **Una pasada sana ya trae 76-105 corridas `failed` de 779 (10-13%)**, y eso
es el piso crónico: `spdigital` con HTTP 530 desde el 16-nov, más `kruuse`,
`ferretek`, `paris` y `pcfactory` con `ConnectError` intermitente. Es el dato que
hace difícil poner un umbral: "hay fallas" es el estado normal.

## 2. Apagón A — 30-nov a 2-dic: el proceso murió a mitad

No es red. Las dos pasadas de esos días están **truncadas** (76 y 40 corridas de
779) y entre sus errores aparece `corrida huérfana: el proceso murió a mitad`. Es
el reinicio del equipo: el contenedor del scraper arrancó de nuevo y el loop,
por diseño, espera a que toque la próxima pasada en vez de retomar la que se
cortó.

**Costo**: ~1,5 días de ingesta parcial y el canal mudo el 1 y 2 de diciembre.

## 3. Apagón B — 7-dic 07:29 a 8-dic 10:30: el host perdió la red

**Tres pasadas consecutivas con 779 de 779 corridas `failed`** — 2.337 corridas
en total— y **todas** con `ConnectError` de transporte contra los 50+ hosts a la
vez. Eso no es un borde que nos bloquea: es el host sin salida.

La causa quedó a la vista al medir: **la IP pública cambió**, de
`190.95.82.113` (medida el 25-nov) a `201.186.138.174` (hoy). Reconexión del
ISP. Verificado a las 14:05, con el cliente real del proyecto y desde adentro del
contenedor: `kruuse` 755 KB, `lider` 77 KB, `jumbo` 2,8 MB, todos HTTP 200. Lo
único que sigue roto es `spdigital` (HTTP 530), que es el incidente viejo del
16-nov.

**Costo medido**: dos días completos de ingesta. El sistema venía escribiendo
**165.000 a 192.000 observaciones por día** (dos pasadas) y escribió **cero** el
7 y el 8 hasta el rescate. El canal publicó por última vez el **6-dic**.

## 4. 🔴 Lo que de verdad hay que decidir: nadie avisó

El runner manda un resumen por Telegram al cerrar cada pasada
(`send_alert(format_summary(...))`), y el comentario del código ya anticipa el
problema exacto que se materializó:

> *"la alerta de esa caída no pudo salir por el mismo motivo que falló el
> scraping"*

Por eso el diseño reporta el incidente **anterior** (`dias_sin_observaciones`).
Pero eso solo funciona si **llega una pasada siguiente con red**, y acá las tres
siguientes también estaban sin red. Resultado:

- **25 horas sin ingesta y 2 días sin publicar, sin un solo aviso.** El apagón se
  descubrió porque un operador abrió la base, no porque el sistema lo dijera.
- Lo mismo vale para el apagón A: el proceso muerto no manda nada.

Lo que esto NO es: un bug del aviso. Es que **el único canal de aviso viaja por
la red que falla**, y el único disparador es el cierre de una pasada.

**No lo implemento** —es una decisión de diseño del dueño y el repo prohíbe
features especulativas—, pero el costo de cada camino está medido:

| camino | qué detecta | qué no |
|---|---|---|
| nada (hoy) | nada mientras el host esté sin red | 25 h pasaron en silencio |
| un chequeo de *liveness* desde afuera (cron en otra máquina que mire `max(observed_at)`) | las dos clases de apagón | hace falta un segundo host |
| un aviso al **arrancar** el runner, no solo al cerrar la pasada | el apagón A (proceso muerto) | no el B |
| retomar la pasada truncada en vez de esperar 12 h | acorta el apagón A | no avisa |

## 5. Lo que sí funcionó, y conviene que quede escrito

- **Nada se corrompió.** Las particiones de `price_points` de diciembre y enero
  existían (`ensure_price_partitions` corre en cada arranque del migrador).
- **Los candidatos del 6-dic se publicaron normalmente** (91 posts ese día): la
  caída fue de ingesta, no del publisher, que siguió vivo.
- **La pasada de rescate disparada a mano a las 14:06 arrancó limpia**: 42 de 45
  corridas `ok` y 4.671 observaciones en los primeros minutos, cero `failed`.
  Es el remedio de [`TRAMPAS.md`](../../TRAMPAS.md) **F** y el §Paso 4 de
  CLAUDE.md: sin el disparo manual, el loop dormía hasta las ~22:30.

## 6. De paso: los diez días de `vetera` y `bpets`

Conectadas el 25-nov (migración 80), desplegadas el 28-nov. 16 corridas de
`vetera` y 18 de `bpets`, descontando las 6 del apagón B:

| | corridas ok | partial | mejor corrida | listings acumulados |
|---|---:|---:|---:|---:|
| `vetera` | **4** | 9 | **535** | 536 |
| `bpets` | 0 | 15 | 1.371 | 1.409 |

✅ **`vetera` cierra su catálogo**, y la aritmética lo prueba: 539 fichas − 3
centinelas = 536 listings, que es exactamente lo que hay. Las 4 corridas `ok`
leyeron la página 3, que es donde viven los tres `$9.999.999`. O sea **una
página por minuto alcanza**, no siempre pero sí varias veces al día.

✅ **Y el filtro de centinelas quedó verificado con dato real de producción, no
con un fixture**: de los **once** centinelas conocidos de las dos tiendas —tres
SAMYLIN en `vetera`, ocho VetPlus en `bpets`— **ninguno existe como listing** y
**ninguno dejó una observación**. En toda la base hay un solo repdigit de 7+
dígitos: el de `falabella` del 19-nov, anterior al fix.

La serie acumula: `vetera` promedia **6,8 días** distintos con observación por
listing (máximo 7) y `bpets` **5,5** (máximo 9). ⚠️ El apagón B les costó un día
a las dos justo cuando se acercaban al piso de 10 días de `mascotas`, así que su
primer candidato posible se corre. Evaluación de aceptación: **2026-12-25**.
