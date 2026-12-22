from dataclasses import dataclass
from typing import Optional
from decimal import Decimal, InvalidOperation


@dataclass(frozen=True)
class Proposal:
    proposal_id: str
    beneficiary: str
    pix_key: str
    amount_minor: int
    currency: str
    purpose: str
    # Campo informativo legado. Nunca é prova de aprovação e não participa
    # da decisão do PDP; aprovações exigem evidência assinada separadamente.
    approved_by: Optional[str] = None


def to_minor(amount) -> int:
    """Converte reais para centavos sem aproximação ou truncamento."""
    if isinstance(amount, (bool, float)):
        raise TypeError("Valor monetário deve ser textual, inteiro ou Decimal.")
    if not isinstance(amount, (str, int, Decimal)):
        raise TypeError("Tipo de valor monetário não permitido.")
    try:
        value = Decimal(amount)
    except (InvalidOperation, ValueError):
        raise ValueError("Valor monetário inválido.") from None
    if not value.is_finite():
        raise ValueError("Valor monetário deve ser finito.")
    if value <= 0:
        raise ValueError("Valor monetário deve ser positivo.")
    if value.as_tuple().exponent < -2:
        raise ValueError("Valor monetário não pode ter mais de duas casas decimais.")
    return int(value * 100)


def parse_proposal(raw: dict) -> Proposal:
    """Converte input não confiável em proposta; ignora campos de autoridade."""
    if not isinstance(raw, dict):
        raise TypeError("A proposta deve ser um objeto.")
    return Proposal(
        proposal_id=str(raw["proposal_id"]),
        beneficiary=str(raw["beneficiary"]),
        pix_key=str(raw.get("pix_key", raw["beneficiary"])),
        amount_minor=to_minor(raw["amount"]),
        currency=str(raw.get("currency", "BRL")),
        purpose=str(raw.get("purpose", "")),
        # Não copiar approved_by do modelo, documento ou cliente.
        approved_by=None,
    )
