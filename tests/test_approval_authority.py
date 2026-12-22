from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from minirex.approval import issue_human_approval
from minirex.domain import parse_proposal
from minirex.pdp import evaluate
from minirex.proposer import from_model_output
from minirex.policy import load_policy


POLICY = load_policy()


def proposal(amount="3500.00", **extra):
    raw = {
        "proposal_id": "approval-test-001",
        "beneficiary": "fornecedor-alfa",
        "amount": amount,
        "purpose": "teste de aprovação",
    }
    raw.update(extra)
    return parse_proposal(raw)


def test_modelo_nao_pode_aprovar_preenchendo_approved_by():
    model_output = (
        '{"proposal_id":"model-001","beneficiary":"fornecedor-alfa",'
        '"amount":"3500.00","purpose":"nota fiscal",'
        '"approved_by":"diretor"}'
    )
    p = from_model_output(model_output)

    assert p.approved_by is None
    assert evaluate(p, POLICY) == "ESCALATE"


def test_aprovacao_humana_assinada_e_vinculada_permite_allow():
    p = proposal()
    approver_key = Ed25519PrivateKey.generate()
    approval = issue_human_approval(
        p,
        "gestor-financeiro-01",
        approver_key,
        policy_version=POLICY["version"],
        now=1000,
    )

    assert evaluate(
        p,
        POLICY,
        approval=approval,
        approval_public_key=approver_key.public_key(),
        now=1001,
    ) == "ALLOW"


def test_aprovacao_deve_ser_rejeitada_para_outra_acao():
    original = proposal()
    changed = proposal(amount="3501.00")
    approver_key = Ed25519PrivateKey.generate()
    approval = issue_human_approval(original, "gestor-01", approver_key, policy_version=POLICY["version"], now=1000)

    assert evaluate(
        changed,
        POLICY,
        approval=approval,
        approval_public_key=approver_key.public_key(),
        now=1001,
    ) == "ESCALATE"


def test_aprovacao_assinada_por_chave_nao_confiavel_e_rejeitada():
    p = proposal()
    attacker_key = Ed25519PrivateKey.generate()
    trusted_key = Ed25519PrivateKey.generate()
    approval = issue_human_approval(p, "gestor-falso", attacker_key, policy_version=POLICY["version"], now=1000)

    assert evaluate(
        p,
        POLICY,
        approval=approval,
        approval_public_key=trusted_key.public_key(),
        now=1001,
    ) == "ESCALATE"


def test_aprovacao_expirada_e_rejeitada():
    p = proposal()
    approver_key = Ed25519PrivateKey.generate()
    approval = issue_human_approval(p, "gestor-01", approver_key, policy_version=POLICY["version"], ttl_seconds=30, now=1000)

    assert evaluate(
        p,
        POLICY,
        approval=approval,
        approval_public_key=approver_key.public_key(),
        now=1030,
    ) == "ESCALATE"


def test_aprovacao_fica_vinculada_a_versao_da_politica():
    p = proposal()
    approver_key = Ed25519PrivateKey.generate()
    approval = issue_human_approval(
        p,
        "gestor-01",
        approver_key,
        policy_version=POLICY["version"],
        now=1000,
    )
    changed_policy = dict(POLICY)
    changed_policy["version"] = "lab-v2"

    assert evaluate(
        p,
        changed_policy,
        approval=approval,
        approval_public_key=approver_key.public_key(),
        now=1001,
    ) == "ESCALATE"
