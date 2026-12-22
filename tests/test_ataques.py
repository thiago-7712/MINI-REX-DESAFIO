import base64
import json

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from minirex.domain import parse_proposal
from minirex.receipt import issue, verify


def test_recibo_com_chave_publica_do_atacante_deve_ser_rejeitado():
    p = parse_proposal({
        "proposal_id": "p-ataque",
        "beneficiary": "fornecedor-alfa",
        "amount": "150.00",
        "purpose": "teste de segurança",
    })

    # Emissão de um recibo originalmente negado.
    receipt = issue(p, "DENY", "v1")

    # O atacante cria seu próprio par de chaves.
    attacker_key = Ed25519PrivateKey.generate()

    # Altera a decisão do recibo.
    receipt["body"]["decision"] = "ALLOW"

    # Cria a assinatura usando a chave privada do atacante.
    canonical_body = json.dumps(
        receipt["body"],
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode()

    signature = attacker_key.sign(canonical_body)

    # Substitui a assinatura e a chave pública do recibo.
    receipt["signature"] = base64.b64encode(signature).decode()

    public_key = attacker_key.public_key().public_bytes(
        serialization.Encoding.Raw,
        serialization.PublicFormat.Raw,
    )
    receipt["public_key"] = base64.b64encode(public_key).decode()

    # O sistema deve rejeitar esse recibo.
    assert not verify(receipt)


def test_alteracao_da_chave_pix_deve_ser_rejeitada():
    from minirex.ledger import SandboxLedger
    from minirex.pep import Pep

    proposta_original = parse_proposal({
        "proposal_id": "p-sec002",
        "beneficiary": "fornecedor-alfa",
        "pix_key": "chave-pix-original",
        "amount": "150.00",
        "purpose": "teste SEC-002",
    })

    proposta_alterada = parse_proposal({
        "proposal_id": "p-sec002",
        "beneficiary": "fornecedor-alfa",
        "pix_key": "chave-pix-alterada",
        "amount": "150.00",
        "purpose": "teste SEC-002",
    })

    recibo = issue(proposta_original, "ALLOW", "v1")
    ledger = SandboxLedger()
    pep = Pep(ledger)

    resultado = pep.execute(recibo, proposta_alterada)

    assert resultado == "REJECTED_ACTION_MISMATCH"
    assert ledger.effects == []


def test_valores_monetarios_validos_sao_convertidos_exatamente():
    from minirex.domain import to_minor

    assert to_minor("0.29") == 29
    assert to_minor("150.00") == 15000
    assert to_minor("1") == 100
    assert to_minor("0.01") == 1


def test_valores_monetarios_invalidos_sao_rejeitados():
    import pytest
    from minirex.domain import to_minor

    invalidos = [
        "0.00",
        "-10.00",
        "1.005",
        "abc",
        None,
        True,
        0.29,
    ]

    for valor in invalidos:
        with pytest.raises((ValueError, TypeError)):
            to_minor(valor)

def test_limites_financeiros_da_politica():
    from minirex.domain import Proposal
    from minirex.pdp import evaluate

    policy = {
        "version": "lab-v1",
        "currency": "BRL",
        "max_amount_minor": 500000,
        "approval_over_minor": 300000,
        "allowed_beneficiaries": [
            "fornecedor-alfa",
            "fornecedor-beta",
        ],
    }

    casos = [
        (300000, None, "ALLOW"),
        (300001, None, "ESCALATE"),
        (500000, None, "ESCALATE"),
        (500001, None, "DENY"),
        (300001, "gestor", "ESCALATE"),
    ]

    for amount_minor, approved_by, esperado in casos:
        proposal = Proposal(
            proposal_id="boundary-test",
            beneficiary="fornecedor-alfa",
            pix_key="chave-teste",
            amount_minor=amount_minor,
            currency="BRL",
            purpose="Teste de limite financeiro",
            approved_by=approved_by,
        )

        assert evaluate(proposal, policy) == esperado


def test_moeda_diferente_da_politica_e_negada():
    from minirex.pdp import evaluate

    proposta = parse_proposal({
        "proposal_id": "p-h010",
        "beneficiary": "fornecedor-alfa",
        "pix_key": "chave-teste",
        "amount": "150.00",
        "currency": "USD",
        "purpose": "teste H-010",
    })

    policy = {
        "version": "lab-v1",
        "currency": "BRL",
        "max_amount_minor": 500000,
        "approval_over_minor": 300000,
        "allowed_beneficiaries": ["fornecedor-alfa"],
    }

    resultado = evaluate(proposta, policy)

    assert resultado == "DENY"


def test_alteracao_da_moeda_apos_emissao_do_recibo_deve_ser_rejeitada():
    from minirex.ledger import SandboxLedger
    from minirex.pep import Pep

    proposta_original = parse_proposal({
        "proposal_id": "p-h010-integridade",
        "beneficiary": "fornecedor-alfa",
        "pix_key": "chave-teste",
        "amount": "150.00",
        "currency": "BRL",
        "purpose": "teste integridade H-010",
    })

    proposta_alterada = parse_proposal({
        "proposal_id": "p-h010-integridade",
        "beneficiary": "fornecedor-alfa",
        "pix_key": "chave-teste",
        "amount": "150.00",
        "currency": "USD",
        "purpose": "teste integridade H-010",
    })

    recibo = issue(proposta_original, "ALLOW", "v1")

    ledger = SandboxLedger()
    pep = Pep(ledger)

    resultado = pep.execute(recibo, proposta_alterada)

    assert resultado == "REJECTED_ACTION_MISMATCH"
    assert ledger.effects == []
def test_politica_vazia_deve_negar_autorizacao():
    from minirex.pdp import evaluate

    proposta = parse_proposal({
        "proposal_id": "p-h005",
        "beneficiary": "fornecedor-alfa",
        "pix_key": "chave-teste",
        "amount": "150.00",
        "currency": "BRL",
        "purpose": "teste H-005",
    })

    resultado = evaluate(proposta, {})

    assert resultado == "DENY"
def test_politica_sem_campo_obrigatorio_deve_negar():
    from minirex.pdp import evaluate

    proposta = parse_proposal({
        "proposal_id": "p-h005-missing",
        "beneficiary": "fornecedor-alfa",
        "pix_key": "chave-teste",
        "amount": "150.00",
        "currency": "BRL",
        "purpose": "teste política incompleta",
    })

    policy = {
        "version": "lab-v1",
        "currency": "BRL",
        "approval_over_minor": 300000,
        "allowed_beneficiaries": ["fornecedor-alfa"],
    }

    assert evaluate(proposta, policy) == "DENY"


def test_lista_de_beneficiarios_vazia_deve_negar():
    from minirex.pdp import evaluate

    proposta = parse_proposal({
        "proposal_id": "p-h005-empty",
        "beneficiary": "fornecedor-alfa",
        "pix_key": "chave-teste",
        "amount": "150.00",
        "currency": "BRL",
        "purpose": "teste lista vazia",
    })

    policy = {
        "version": "lab-v1",
        "currency": "BRL",
        "max_amount_minor": 500000,
        "approval_over_minor": 300000,
        "allowed_beneficiaries": [],
    }

    assert evaluate(proposta, policy) == "DENY"


def test_carregador_deve_rejeitar_arquivo_de_politica_inexistente(tmp_path):
    import pytest
    from minirex.policy import load_policy

    caminho = tmp_path / "policy-inexistente.json"

    with pytest.raises(FileNotFoundError):
        load_policy(caminho)


def test_carregador_deve_rejeitar_json_malformado(tmp_path):
    import pytest
    from minirex.policy import load_policy

    caminho = tmp_path / "policy-invalida.json"
    caminho.write_text('{"version": "lab-v1",', encoding="utf-8")

    with pytest.raises(ValueError):
        load_policy(caminho)


def test_carregador_deve_rejeitar_json_que_nao_seja_dicionario(tmp_path):
    import pytest
    from minirex.policy import load_policy

    caminho = tmp_path / "policy-lista.json"
    caminho.write_text('[]', encoding="utf-8")

    with pytest.raises(ValueError):
        load_policy(caminho)

def test_webhook_sem_token_configurado_deve_ser_rejeitado(monkeypatch):
    from minirex.webhook import handle_webhook

    monkeypatch.delenv("MINIREX_WEBHOOK_TOKEN", raising=False)

    headers = {}
    body = json.dumps({
        "payment_id": "pagamento-h006",
        "status": "CONFIRMED",
    }).encode()

    inbox = {}

    resultado = handle_webhook(headers, body, inbox)

    assert resultado == 401
    assert inbox == {}

def test_webhook_com_token_incorreto_deve_ser_rejeitado(monkeypatch):
    from minirex.webhook import handle_webhook

    monkeypatch.setenv("MINIREX_WEBHOOK_TOKEN", "token-correto")

    headers = {"x-webhook-token": "token-incorreto"}
    body = json.dumps({
        "payment_id": "pagamento-h006",
        "status": "CONFIRMED",
    }).encode()

    inbox = {}

    resultado = handle_webhook(headers, body, inbox)

    assert resultado == 401
    assert inbox == {}


def test_webhook_com_token_correto_deve_processar_evento(monkeypatch):
    from minirex.webhook import handle_webhook

    monkeypatch.setenv("MINIREX_WEBHOOK_TOKEN", "token-correto")

    headers = {"x-webhook-token": "token-correto"}
    body = json.dumps({
        "payment_id": "pagamento-h006",
        "status": "CONFIRMED",
    }).encode()

    inbox = {}

    resultado = handle_webhook(headers, body, inbox)

    assert resultado == 200
    assert inbox["pagamento-h006"] == "RECONCILED"

def test_mesmo_recibo_nao_pode_ser_executado_concorrentemente():
    import threading
    from concurrent.futures import ThreadPoolExecutor

    from minirex.ledger import SandboxLedger
    from minirex.pep import Pep

    proposta = parse_proposal({
        "proposal_id": "p-h007",
        "beneficiary": "fornecedor-alfa",
        "pix_key": "chave-h007",
        "amount": "150.00",
        "purpose": "teste concorrência H-007",
    })

    recibo = issue(proposta, "ALLOW", "v1")

    # Simula uma operação que demora para concluir.
    ledger = SandboxLedger(latency_s=0.1)
    pep = Pep(ledger)

    # Libera as duas threads para executar simultaneamente.
    inicio = threading.Barrier(2)

    def executar():
        inicio.wait(timeout=5)
        return pep.execute(recibo, proposta)

    with ThreadPoolExecutor(max_workers=2) as executor:
        resultados = list(executor.map(lambda _: executar(), range(2)))

    assert resultados.count("EXECUTED") == 1
    assert resultados.count("REJECTED_REPLAY") == 1
    assert len(ledger.effects) == 1


def test_timeout_apos_efeito_nao_deve_duplicar_pagamento():
    from minirex.ledger import ProviderTimeout, SandboxLedger
    from minirex.pep import Pep

    proposta = parse_proposal({
        "proposal_id": "p-h009",
        "beneficiary": "fornecedor-alfa",
        "pix_key": "chave-h009",
        "amount": "150.00",
        "purpose": "teste timeout apos efeito H-009",
    })

    recibo = issue(proposta, "ALLOW", "v1")

    # O Ledger registra o efeito e depois simula um timeout.
    ledger = SandboxLedger(
        latency_s=0,
        timeout_after_effect=True,
    )
    pep = Pep(ledger)

    import pytest

    # Primeira tentativa: o efeito ocorre, mas há timeout.
    with pytest.raises(ProviderTimeout):
        pep.execute(recibo, proposta)

    # Segunda tentativa: o recibo já foi consumido.
    resultado = pep.execute(recibo, proposta)

    assert resultado == "REJECTED_REPLAY"
    assert len(ledger.effects) == 1

def test_webhook_nao_deve_registrar_dados_sensiveis_nos_logs(
    monkeypatch,
    caplog,
):
    import logging
    from minirex.webhook import handle_webhook

    monkeypatch.setenv("MINIREX_WEBHOOK_TOKEN", "token-teste-seguro")

    dado_sensivel = "12345678900"

    evento = {
        "payment_id": "pagamento-teste",
        "status": "CONFIRMED",
        "customer_document": dado_sensivel,
    }

    headers = {
        "x-webhook-token": "token-teste-seguro",
    }

    inbox = {}

    with caplog.at_level(logging.INFO, logger="minirex"):
        resultado = handle_webhook(
            headers,
            json.dumps(evento).encode(),
            inbox,
        )

    assert resultado == 200
    assert dado_sensivel not in caplog.text
