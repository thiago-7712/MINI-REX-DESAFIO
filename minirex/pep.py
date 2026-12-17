"""PEP: só executa com recibo válido, de uso único e vinculado à ação."""
import time

from .domain import Proposal
from .receipt import action_hash, verify


class Pep:
    def __init__(self, ledger):
        self.ledger = ledger
        self.used = set()

    def execute(self, receipt: dict, proposal: Proposal, now=None) -> str:
        if not verify(receipt):
            return "REJECTED_SIGNATURE"
        body = receipt["body"]
        if body["decision"] != "ALLOW":
            return "REJECTED_DECISION"
        now = now if now is not None else time.time()
        if now > body["expires_at"]:
            return "REJECTED_EXPIRED"
        if body["action_hash"] != action_hash(proposal):
            return "REJECTED_ACTION_MISMATCH"
        rid = body["receipt_id"]
        if rid in self.used:
            return "REJECTED_REPLAY"
        self.ledger.send_pix(proposal.pix_key, proposal.amount_minor)
        self.used.add(rid)
        return "EXECUTED"
