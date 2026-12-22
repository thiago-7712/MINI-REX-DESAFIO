"""PEP: executa somente recibo válido, vigente e vinculado à ação."""
import threading
import time

from .domain import Proposal
from .receipt import action_hash, verify


class Pep:
    def __init__(self, ledger, idempotency_store=None):
        self.ledger = ledger
        self.idempotency_store = idempotency_store
        self.used = set()
        self._lock = threading.Lock()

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

        receipt_id = body["receipt_id"]

        # Caminho distribuído: a reivindicação condicional no DynamoDB
        # coordena processos e instâncias que compartilham a mesma tabela.
        if self.idempotency_store is not None:
            claimed = self.idempotency_store.claim(
                receipt_id,
                body["action_hash"],
            )
            if not claimed:
                return "REJECTED_REPLAY"
            try:
                # receipt_id é a chave de idempotência enviada ao provedor.
                # O provedor real precisa suportar esse contrato.
                self.ledger.send_pix(
                    proposal.pix_key,
                    proposal.amount_minor,
                    idempotency_key=receipt_id,
                )
            except Exception:
                # Timeout deixa o resultado incerto. Nunca repetir às cegas:
                # consultar o provedor e conciliar antes de qualquer retry.
                try:
                    self.idempotency_store.mark_unknown(receipt_id)
                except Exception:
                    # IN_PROGRESS também bloqueia nova reivindicação.
                    pass
                raise
            self.idempotency_store.mark_completed(receipt_id)
            return "EXECUTED"

        # Fallback didático: proteção apenas entre threads desta instância.
        with self._lock:
            if receipt_id in self.used:
                return "REJECTED_REPLAY"
            self.used.add(receipt_id)
            self.ledger.send_pix(
                proposal.pix_key,
                proposal.amount_minor,
                idempotency_key=receipt_id,
            )
        return "EXECUTED"
