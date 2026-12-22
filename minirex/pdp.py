
"""PDP: decide ALLOW, DENY ou ESCALATE para uma proposta."""
from .domain import Proposal


def evaluate(p: Proposal, policy: dict) -> str:
    # Política precisa ser um dicionário.
    if not isinstance(policy, dict):
        return "DENY"

    # Todos os campos são obrigatórios.
    required = {
        "version",
        "currency",
        "max_amount_minor",
        "approval_over_minor",
        "allowed_beneficiaries",
    }

    if not required.issubset(policy):
        return "DENY"

    version = policy["version"]
    currency = policy["currency"]
    max_minor = policy["max_amount_minor"]
    approval_over = policy["approval_over_minor"]
    beneficiaries = policy["allowed_beneficiaries"]

    # Validação dos campos textuais.
    if not isinstance(version, str) or not version.strip():
        return "DENY"

    if not isinstance(currency, str) or not currency.strip():
        return "DENY"

    # bool não pode ser aceito como inteiro.
    if type(max_minor) is not int or max_minor <= 0:
        return "DENY"

    if type(approval_over) is not int or approval_over < 0:
        return "DENY"

    if approval_over >= max_minor:
        return "DENY"

    # A lista precisa conter beneficiários válidos.
    if not isinstance(beneficiaries, list) or not beneficiaries:
        return "DENY"

    if any(
        not isinstance(item, str) or not item.strip()
        for item in beneficiaries
    ):
        return "DENY"

    allowed = set(beneficiaries)

    # Decisão determinística.
    if p.currency != currency:
        return "DENY"

    if p.beneficiary not in allowed:
        return "DENY"

    if p.amount_minor > max_minor:
        return "DENY"

    if p.amount_minor > approval_over and not p.approved_by:
        return "ESCALATE"

    return "ALLOW"
