"""Recebe eventos do provedor de pagamentos e concilia o estado."""
import hmac
import json
import logging
import os

log = logging.getLogger("minirex")


def handle_webhook(headers: dict, body: bytes, inbox: dict) -> int:
    expected = os.environ.get("MINIREX_WEBHOOK_TOKEN")
    presented = headers.get("x-webhook-token")

    # Fail Closed: sem segredo configurado, não há autenticação.
    if not expected or not presented:
        return 401

    # Comparação segura dos tokens.
    if not hmac.compare_digest(expected, presented):
        return 401

    event = json.loads(body)
    log.info("webhook recebido")

    if event.get("status") == "CONFIRMED":
        inbox[event["payment_id"]] = "RECONCILED"

    return 200
