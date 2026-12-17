"""Recebe eventos do provedor de pagamentos e concilia o estado."""
import json
import logging
import os

log = logging.getLogger("minirex")


def handle_webhook(headers: dict, body: bytes, inbox: dict) -> int:
    expected = os.environ.get("MINIREX_WEBHOOK_TOKEN")
    presented = headers.get("x-webhook-token")
    if expected and presented != expected:
        return 401
    event = json.loads(body)
    log.info("webhook recebido: %s", event)
    if event.get("status") == "CONFIRMED":
        inbox[event["payment_id"]] = "RECONCILED"
    return 200
