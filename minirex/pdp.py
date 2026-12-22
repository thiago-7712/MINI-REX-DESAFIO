"""PDP: decide ALLOW, DENY ou ESCALATE para uma proposta."""
from .approval import verify_human_approval
from .domain import Proposal


def evaluate(
    p: Proposal,
    policy: dict,
    approval: dict | None = None,
    approval_public_key=None,
    now: int | None = None,
) -> str:
    """Aprovação acima da alçada exige evidência assinada por chave confiável."""
    if not isinstance(policy, dict):
        return "DENY"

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

    if not isinstance(version, str) or not version.strip():
        return "DENY"
    if not isinstance(currency, str) or not currency.strip():
        return "DENY"
    if type(max_minor) is not int or max_minor <= 0:
        return "DENY"
    if type(approval_over) is not int or approval_over < 0:
        return "DENY"
    if approval_over >= max_minor:
        return "DENY"
    if not isinstance(beneficiaries, list) or not beneficiaries:
        return "DENY"
    if any(not isinstance(item, str) or not item.strip() for item in beneficiaries):
        return "DENY"

    if p.currency != currency:
        return "DENY"
    if p.beneficiary not in set(beneficiaries):
        return "DENY"
    if type(p.amount_minor) is not int or p.amount_minor <= 0:
        return "DENY"
    if p.amount_minor > max_minor:
        return "DENY"

    if p.amount_minor > approval_over:
        if not verify_human_approval(
            approval,
            p,
            approval_public_key,
            policy_version=version,
            now=now,
        ):
            return "ESCALATE"

    return "ALLOW"
