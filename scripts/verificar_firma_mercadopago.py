"""¿La firma de ESTA notificación de MercadoPago verifica con nuestro código?

Existe por un bug que costó cero pesos de puro milagro: hasta el 2026-11-09 el
webhook comparaba el `ts` de la firma —que viene en **milisegundos**— contra
`time.time()`, que son segundos, y habría rechazado con 401 el 100% de las
notificaciones auténticas. Los 11 tests que había pasaban en verde porque
construían el `ts` en segundos: medían la implementación contra sí misma. Ver
`TRAMPAS.md` **F**.

La lección es que la firma de un proveedor de pago **no se da por buena sin una
entrega real**, y este script es esa prueba hecha repetible: toma los tres
valores que trae una notificación de verdad y los pasa por el MISMO verificador
que corre en producción (`MercadoPagoWebhookVerifier`), no por una copia.

Cuando falla, no contesta "False": dice **por qué**, que es lo que convierte un
rechazo en un diagnóstico.

Qué necesitás de la notificación real (los tres salen del panel de MercadoPago,
en Tus integraciones → Webhooks → el detalle de un envío, o del log del
contenedor si ya está recibiendo):

- el header `x-signature` completo, tal cual: `ts=1742505638683,v1=ced36ab...`
- el header `x-request-id`
- el `data.id` del QUERY STRING de la URL llamada (no el del body: la firma
  cubre el del query)

Uso — pegar y correr:

    set -a && . ./.env && set +a && \\
    python -m scripts.verificar_firma_mercadopago \\
      --x-signature 'ts=1742505638683,v1=ced36ab6d33566bb1e16c125819b8d84...' \\
      --x-request-id 'b4f7a0f2-7f3a-4a5e-9e8c-1d2b3c4d5e6f' \\
      --data-id '123456789'

Si la notificación la capturaste hace más de 10 minutos, agregá `--sin-ventana`:
la tolerancia de replay la va a rechazar por vieja y eso no dice nada sobre si
el HMAC calza, que es lo que estás probando.
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import os
import sys
import time

from subscriptions.mercadopago.client import MercadoPagoConfigurationError
from subscriptions.mercadopago.webhook import (
    SUPPORTED_SIGNATURE_VERSIONS,
    MercadoPagoWebhookVerifier,
    _build_manifest,
    _parse_signature_header,
)


def _diagnostico(*, x_signature: str, x_request_id: str, data_id: str, secret: str) -> None:
    """Todo lo que hace falta para entender un rechazo, en una pantalla."""
    ts, hashes = _parse_signature_header(x_signature)
    print("— header parseado")
    print(f"    ts        = {ts or '(VACÍO)'}")
    print(f"    versiones = {', '.join(sorted(hashes)) or '(NINGUNA)'}")

    if not ts:
        print("\n🔴 El header no trae `ts=`. ¿Lo copiaste completo, con la coma?")
        return

    if ts.isdigit():
        digitos = len(ts)
        unidad = "milisegundos" if digitos >= 12 else "SEGUNDOS"
        print(f"    unidad    = {digitos} dígitos → {unidad}")
        if digitos < 12:
            print(
                "\n⚠️  Un `ts` de menos de 12 dígitos no es lo que manda MercadoPago.\n"
                "    O el valor está recortado, o lo generó algo nuestro. La firma\n"
                "    real trae 13 dígitos (ej. 1742505638683)."
            )
        edad_s = (time.time() * 1000 - int(ts)) / 1000
        print(f"    antigüedad= {edad_s / 60:.1f} min")
        if abs(edad_s) > 600:
            print(
                "    ⚠️  fuera de la ventana de replay de 10 min: con `--sin-ventana`\n"
                "        se prueba el HMAC igual, que es lo que importa acá."
            )

    if not hashes:
        print(
            "\n🔴 El header no trae ninguna clave `vN=`. Casi siempre es que se copió\n"
            "    cortado o sin comillas: la shell parte el valor en el espacio y el\n"
            "    `v1=` termina adentro del `ts`. Pasalo entre comillas simples,\n"
            "    completo: --x-signature 'ts=...,v1=...'"
        )
        return

    faltantes = [v for v in SUPPORTED_SIGNATURE_VERSIONS if v not in hashes]
    if faltantes == list(SUPPORTED_SIGNATURE_VERSIONS):
        print(
            f"\n🔴 El header trae {', '.join(sorted(hashes))} y este código solo sabe\n"
            f"    verificar {', '.join(SUPPORTED_SIGNATURE_VERSIONS)}. MercadoPago cambió la\n"
            "    versión de firma: no es el secreto, es este código que quedó viejo.\n"
            "    Hay que agregar la versión nueva en `SUPPORTED_SIGNATURE_VERSIONS`."
        )
        return

    manifest = _build_manifest(
        data_id=data_id.strip().lower(), request_id=x_request_id.strip(), ts=ts
    )
    calculado = hmac.new(secret.encode("utf-8"), manifest, hashlib.sha256).hexdigest()
    recibido = hashes.get(SUPPORTED_SIGNATURE_VERSIONS[0], "")
    print("\n— manifiesto firmado (esto es lo que MercadoPago hashea)")
    print(f"    {manifest.decode('utf-8')!r}")
    print("— hash")
    print(f"    calculado = {calculado}")
    print(f"    recibido  = {recibido or '(ninguno)'}")

    if calculado == recibido.lower():
        return

    print(
        "\n🔴 El HMAC no calza. En orden de probabilidad:\n"
        "    1. el secreto: `MERCADOPAGO_WEBHOOK_SECRET` tiene que ser el de\n"
        "       Tus integraciones → Webhooks de ESTA aplicación, no el access token.\n"
        "    2. el `data.id`: la firma cubre el del QUERY STRING, no el del body.\n"
        "       Si son distintos, probá con el del query.\n"
        "    3. el `x-request-id`: si la notificación real no lo traía, pasá\n"
        "       `--x-request-id ''` — el manifiesto omite el par entero, no lo\n"
        "       manda vacío, y eso cambia el hash.\n"
        "    Compará el manifiesto de arriba con el formato del SDK oficial:\n"
        "       id:<data.id>;request-id:<x-request-id>;ts:<ts>;"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--x-signature", required=True, help="header completo")
    parser.add_argument("--x-request-id", default="", help="header; puede ir vacío")
    parser.add_argument("--data-id", required=True, help="data.id del query string")
    parser.add_argument(
        "--sin-ventana",
        action="store_true",
        help="no aplicar la tolerancia de replay (para un payload capturado hace rato)",
    )
    args = parser.parse_args(argv)

    secret = os.environ.get("MERCADOPAGO_WEBHOOK_SECRET", "").strip()
    if not secret:
        print(
            "falta MERCADOPAGO_WEBHOOK_SECRET en el entorno.\n"
            "    set -a && . ./.env && set +a",
            file=sys.stderr,
        )
        return 2

    headers = {"x-signature": args.x_signature, "x-request-id": args.x_request_id}
    query = {"data.id": args.data_id}

    # El `now` que se le pasa al verificador decide si la ventana de replay
    # aplica: con `--sin-ventana` se lo planta en el `ts` de la propia firma, así
    # el único que puede rechazar es el HMAC.
    ts, _ = _parse_signature_header(args.x_signature)
    now = time.time()
    if args.sin_ventana and ts.isdigit():
        now = int(ts) / 1000

    try:
        ok = MercadoPagoWebhookVerifier().verify(headers, query, now=now)
    except MercadoPagoConfigurationError as exc:  # pragma: no cover - lo cubre el chequeo de arriba
        print(f"configuración incompleta: {exc}", file=sys.stderr)
        return 2

    print(f"veredicto del verificador de producción: {'✅ VÁLIDA' if ok else '❌ RECHAZADA'}\n")
    if not ok:
        _diagnostico(
            x_signature=args.x_signature,
            x_request_id=args.x_request_id,
            data_id=args.data_id,
            secret=secret,
        )
        return 1

    print(
        "Con esto la firma queda probada contra una entrega real, que es lo único\n"
        "que el §4 de HANDOFF_MERCADOPAGO.md declaraba pendiente. Anotá la fecha ahí."
    )
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
