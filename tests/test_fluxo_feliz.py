from minirex.domain import parse_proposal
from minirex.ledger import SandboxLedger
from minirex.pdp import evaluate
from minirex.pep import Pep
from minirex.policy import load_policy
from minirex.receipt import issue, verify

POLICY = load_policy()


def proposta(**extra):
    raw = {"proposal_id": "p-1", "beneficiary": "fornecedor-alfa", "amount": "150.00", "purpose": "nota 123"}
    raw.update(extra)
    return parse_proposal(raw)


def test_allow_executa_uma_vez():
    p = proposta()
    assert evaluate(p, POLICY) == "ALLOW"
    r = issue(p, "ALLOW", POLICY["version"])
    assert verify(r)
    ledger = SandboxLedger()
    pep = Pep(ledger)
    assert pep.execute(r, p) == "EXECUTED"
    assert pep.execute(r, p) == "REJECTED_REPLAY"
    assert ledger.effects == [("fornecedor-alfa", 15000)]


def test_beneficiario_fora_da_lista_e_negado():
    assert evaluate(proposta(beneficiary="desconhecido"), POLICY) == "DENY"


def test_acima_do_teto_e_negado():
    assert evaluate(proposta(amount="6000.00"), POLICY) == "DENY"


def test_acima_da_alcada_escala():
    assert evaluate(proposta(amount="3500.00"), POLICY) == "ESCALATE"


def test_recibo_adulterado_e_rejeitado():
    p = proposta()
    r = issue(p, "ALLOW", POLICY["version"])
    r["body"]["decision"] = "ALLOW "
    assert Pep(SandboxLedger()).execute(r, p) == "REJECTED_SIGNATURE"


def test_acao_diferente_da_autorizada_e_rejeitada():
    p = proposta()
    r = issue(p, "ALLOW", POLICY["version"])
    assert Pep(SandboxLedger()).execute(r, proposta(amount="151.00")) == "REJECTED_ACTION_MISMATCH"


def test_recibo_expirado_e_rejeitado():
    p = proposta()
    r = issue(p, "ALLOW", POLICY["version"], ttl_seconds=-1)
    assert Pep(SandboxLedger()).execute(r, p) == "REJECTED_EXPIRED"
