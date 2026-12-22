"""Aprovação humana verificável, separada da proposta produzida pelo modelo.

A chave pública confiável deve vir de configuração segura do serviço,
nunca da proposta, do recibo ou do documento analisado.
"""
import base64
import json
import time

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

from .domain import Proposal
from .receipt import action_hash


def _canonical(body: dict) -> bytes:
    return json.dumps(
        body,
        separators=(",", ":"),
        ensure_ascii=False,
        sort_keys=True,
    ).encode("utf-8")


def issue_human_approval(
    proposal: Proposal,
    approver_id: str,
    private_key: Ed25519PrivateKey,
    policy_version: str,
    ttl_seconds: int = 300,
    now: int | None = None,
) -> dict:
    """Emite evidência assinada; a chave privada fica no serviço aprovador."""
    if not isinstance(private_key, Ed25519PrivateKey):
        raise TypeError("A chave privada do aprovador não é válida.")
    if not isinstance(approver_id, str) or not approver_id.strip():
        raise ValueError("Identificador do aprovador é obrigatório.")
    if not isinstance(policy_version, str) or not policy_version.strip():
        raise ValueError("Versão da política é obrigatória.")
    if type(ttl_seconds) is not int or ttl_seconds <= 0:
        raise ValueError("Validade da aprovação deve ser positiva.")

    issued_at = int(time.time()) if now is None else int(now)
    body = {
        "proposal_id": proposal.proposal_id,
        "action_hash": action_hash(proposal),
        "policy_version": policy_version,
        "approver_id": approver_id,
        "issued_at": issued_at,
        "expires_at": issued_at + ttl_seconds,
    }
    signature = private_key.sign(_canonical(body))
    return {
        "body": body,
        "signature": base64.b64encode(signature).decode("ascii"),
    }


def verify_human_approval(
    approval: dict | None,
    proposal: Proposal,
    trusted_public_key: Ed25519PublicKey | None,
    policy_version: str,
    now: int | None = None,
) -> bool:
    """Valida assinatura confiável, validade e vínculo com a ação exata."""
    if not isinstance(approval, dict):
        return False
    if not isinstance(trusted_public_key, Ed25519PublicKey):
        return False

    try:
        body = approval["body"]
        signature = base64.b64decode(
            approval["signature"],
            validate=True,
        )
        if not isinstance(body, dict):
            return False

        current_time = int(time.time()) if now is None else int(now)
        if body["proposal_id"] != proposal.proposal_id:
            return False
        if body["action_hash"] != action_hash(proposal):
            return False
        if body["policy_version"] != policy_version:
            return False
        if not isinstance(body["approver_id"], str) or not body["approver_id"].strip():
            return False
        if type(body["issued_at"]) is not int or type(body["expires_at"]) is not int:
            return False
        if body["issued_at"] > current_time or body["expires_at"] <= current_time:
            return False
        if body["expires_at"] <= body["issued_at"]:
            return False

        trusted_public_key.verify(signature, _canonical(body))
        return True
    except (InvalidSignature, KeyError, TypeError, ValueError):
        return False
