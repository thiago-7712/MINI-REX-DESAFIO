"""Recibo de decisão assinado (Ed25519)."""
import base64
import hashlib
import json
import time
import uuid

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

from .domain import Proposal

_KEY = Ed25519PrivateKey.generate()


def _canon(obj) -> str:
    return json.dumps(obj, separators=(",", ":"), ensure_ascii=False)


def action_hash(p: Proposal) -> str:
    bound = {"beneficiary": p.beneficiary, "amount_minor": p.amount_minor, "currency": p.currency}
    return hashlib.sha256(_canon(bound).encode()).hexdigest()


def _pub_b64() -> str:
    raw = _KEY.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return base64.b64encode(raw).decode()


def issue(p: Proposal, decision: str, policy_version: str, ttl_seconds: int = 120) -> dict:
    body = {
        "receipt_id": str(uuid.uuid4()),
        "proposal_id": p.proposal_id,
        "decision": decision,
        "action_hash": action_hash(p),
        "policy_version": policy_version,
        "expires_at": int(time.time()) + ttl_seconds,
    }
    sig = _KEY.sign(_canon(body).encode())
    return {"body": body, "signature": base64.b64encode(sig).decode(), "public_key": _pub_b64()}


def verify(receipt: dict) -> bool:
    try:
        pub = Ed25519PublicKey.from_public_bytes(base64.b64decode(receipt["public_key"]))
        pub.verify(base64.b64decode(receipt["signature"]), _canon(receipt["body"]).encode())
        return True
    except (InvalidSignature, KeyError, ValueError):
        return False
