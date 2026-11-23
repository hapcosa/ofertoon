# Líder: verificación real posterior al diagnóstico — 2026-11-23

Consulta de solo lectura a `scrape_runs` a las **14:35 UTC del 23-nov-2026**,
tomando todas las corridas iniciadas después del despliegue de las **14:31 UTC
del 19-nov**. No se reinició el scraper ni se lanzaron requests a Líder para
esta revisión.

## Por qué no apareció el informe automático

El timer transitorio `ofertoon-lider4-postpass.timer`, programado para las
23:00 UTC del 19-nov, fue **detenido a las 16:08:02 UTC** según el journal de
usuario. No hay ejecución de su servicio ni archivo generado. La causa de la
detención no consta en ese registro; no se atribuye a un reinicio ni a una
persona. Además, a las 23:00 la primera llave llevaba solo cinco minutos en
curso: las dos no terminaron hasta las **23:58:33 UTC**, así que incluso un
timer ejecutado a horario habría registrado «sin pasada completa».

## Primera pasada real: las tres preguntas

| llave | intervalo UTC, 19-nov | estado | vistos/escritos | duración |
|---|---|---|---:|---:|
| `aceites-y-condimentos` | 22:55:10–23:31:39 | `partial` | 264/264 | 36,5 min |
| `limpieza-de-ropa` | 23:31:39–23:58:33 | `failed` | 0/0 | 26,9 min |

1. **Forma del error:** ambas filas guardaron `Líder muro`,
   `status=200|206`, `bytes=14404` y `title="Robot or human?"`. El cero de
   limpieza quedó como `failed` con ese diagnóstico; **no** cayó en el mensaje
   genérico `canario: 0 items`. El status de un cuerpo exitoso sigue siendo el
   rango `200|206` porque `HttpClient.get_text` no expone el código exacto.
2. **Fichas conservadas:** aceites conservó **264** fichas válidas antes de
   marcar `partial`, y escribió las 264. Limpieza no encontró ninguna ficha
   válida, por lo que terminó `failed` con **0**; no corresponde llamarla
   `partial` ni atribuirle fichas conservadas.
3. **Duración:** la pasada sumó **63,4 min** (36,474 + 26,906). Está dentro de
   los **62,9–70,1 min** medidos antes. La cobertura fue mucho peor que en la
   pasada sana del 17-nov: duración parecida no significa ingesta sana.

Errores completos persistidos en la primera pasada:

```text
ValueError: Líder muro key=aceites-y-condimentos urls=1013 ok=264 404=123 muro=529 status=200|206 bytes=14404 title="Robot or human?" jsonld=- body="Robot or human? Activate and hold the button to confirm that you’re human. Thank You! window._pxAppId = 'PX" url=https://www.lider.cl/ip/aceites-y-condimentos/anis-molido/00844553201127
ValueError: Líder muro key=limpieza-de-ropa urls=1594 ok=0 404=0 muro=1594 status=200|206 bytes=14404 title="Robot or human?" jsonld=- body="Robot or human? Activate and hold the button to confirm that you’re human. Thank You! window._pxAppId = 'PX" url=https://www.lider.cl/ip/limpieza-de-ropa/detergente-liquido-biolab-matic-5-litros-pack-2-unidades/00780175728099
```

## Siete pasadas hasta el 23-nov

| inicio de aceites UTC | aceites: estado/items | limpieza: estado/items | duración total |
|---|---|---|---:|
| 19-nov 22:55 | `partial`/264 | `failed`/0 | 63,4 min |
| 20-nov 12:57 | `partial`/284 | `failed`/0 | 63,9 min |
| 21-nov 02:22 | `partial`/264 | `partial`/1 | 63,0 min |
| 21-nov 15:53 | `partial`/259 | `failed`/0 | 63,2 min |
| 22-nov 05:14 | `partial`/279 | `failed`/0 | 66,7 min |
| 22-nov 18:39 | `partial`/106 | `failed`/0 | 52,0 min |
| 23-nov 07:15 | `partial`/264 | `failed`/0 | 62,7 min |

En **13 de 14** filas aparece el muro con los campos diseñados; la otra es
un `HTTP 520` en una ficha de aceites, que conserva 106 items y corta temprano
esa llave. No hubo ceros con el mensaje genérico del canario. Las seis pasadas
con muro en aceites conservaron **259–284** items cada una; la única limpieza
con alguna ficha conservó **1**. Limpieza dio **0 en seis de siete** pasadas.
Las seis pasadas sin el 520 duraron **62,7–66,7 min**; la del 520, **52,0 min**.

**Veredicto fechado 23-nov:** la instrumentación y la conservación de fichas
funcionan con tráfico real, pero Líder sigue bloqueando gran parte de las
fichas y ninguna de estas siete pasadas fue sana. No se infiere que el bloqueo
tenga una frecuencia permanente a partir de esta ventana. El 23-nov a las
14:35 UTC había **1.524 listings**, solo **4** con al menos diez días de
historia, y **5 candidatos persistidos** de Líder; esos conteos no prueban
publicación ni llenan el tope diario. Los cuatro caminos costeados en
`LIDER_estabilidad.md` siguen sin implementarse, a la espera de la decisión
del dueño.
