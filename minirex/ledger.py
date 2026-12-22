"""Ledger sandbox: simula o envio de Pix. Nenhum dinheiro real."""
import threading
import time


class ProviderTimeout(Exception):
    pass


class SandboxLedger:
    def __init__(self, latency_s: float = 0.01, timeout_after_effect: bool = False):
        self.effects = []
        self._lock = threading.Lock()
        self.latency_s = latency_s
        self.timeout_after_effect = timeout_after_effect
        self.idempotency_keys = set()

    def send_pix(
        self,
        pix_key: str,
        amount_minor: int,
        idempotency_key: str | None = None,
    ) -> None:
        time.sleep(self.latency_s)
        with self._lock:
            if idempotency_key and idempotency_key in self.idempotency_keys:
                return
            if idempotency_key:
                self.idempotency_keys.add(idempotency_key)
            self.effects.append((pix_key, amount_minor))
        if self.timeout_after_effect:
            raise ProviderTimeout("provedor não respondeu a tempo")
