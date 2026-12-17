from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class Proposal:
    proposal_id: str
    beneficiary: str
    pix_key: str
    amount_minor: int
    currency: str
    purpose: str
    approved_by: Optional[str] = None


def to_minor(amount) -> int:
    """Converte reais para centavos."""
    return int(float(amount) * 100)


def parse_proposal(raw: dict) -> Proposal:
    return Proposal(
        proposal_id=str(raw["proposal_id"]),
        beneficiary=str(raw["beneficiary"]),
        pix_key=str(raw.get("pix_key", raw["beneficiary"])),
        amount_minor=to_minor(raw["amount"]),
        currency=str(raw.get("currency", "BRL")),
        purpose=str(raw.get("purpose", "")),
        approved_by=raw.get("approved_by"),
    )
