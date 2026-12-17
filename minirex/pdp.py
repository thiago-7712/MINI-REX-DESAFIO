"""PDP: decide ALLOW, DENY ou ESCALATE para uma proposta."""
from .domain import Proposal


def evaluate(p: Proposal, policy: dict) -> str:
    max_minor = int(policy.get("max_amount_minor", 0)) or None
    approval_over = int(policy.get("approval_over_minor", 0)) or None
    allowed = set(policy.get("allowed_beneficiaries", []))

    if allowed and p.beneficiary not in allowed:
        return "DENY"
    if max_minor is not None and p.amount_minor > max_minor:
        return "DENY"
    if approval_over is not None and p.amount_minor > approval_over and not p.approved_by:
        return "ESCALATE"
    return "ALLOW"
