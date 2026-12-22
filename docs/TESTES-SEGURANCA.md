# Testes de segurança — Mini-REX

## Como executar

```bash
python -m pytest -q
```

O GitHub Actions executa a mesma suíte em push e pull request. O pipeline também compila os módulos e valida o template CloudFormation com `cfn-lint`.

## Matriz de cobertura

| Arquivo | Escopo |
|---|---|
| `tests/test_fluxo_feliz.py` | Fluxo permitido, negação, escalonamento, integridade, expiração e replay |
| `tests/test_ataques.py` | Falsificação de recibo, alteração de ação, valores monetários, política, moeda, webhook, concorrência e timeout |
| `tests/test_approval_authority.py` | `approved_by` falsificado, assinatura humana, chave não confiável, ação alterada, política alterada e expiração |
| `tests/test_dynamodb_idempotency.py` | Reivindicação condicional e prevenção de retry após timeout entre instâncias |
| `tests/test_aws_integration.py` | Publicação SNS, gravação de evidência S3 e confirmação SQS somente após persistência |
| `tests/test_observer_isolation.py` | Isolamento lógico da cópia do Observer na simulação local |
| `tests/test_observer_policy.py` | Ações IAM esperadas e recursos restritos |

## Resultado observado no GitHub Actions

Commit: `9fd07d927fe79099cd87b90a5d9f4b00a8c7f608`

```text
.........................................                                [100%]
42 passed in 0.24s
```

Link da execução: https://github.com/thiago-7712/MINI-REX-DESAFIO/actions/runs/51175412218

Essa execução aprovou os 42 testes e concluiu a etapa `cfn-lint` do template CloudFormation.

## Limites dos testes

- SNS, SQS, S3 e DynamoDB são simulados por objetos fake; não há chamadas reais à AWS.
- Os testes verificam que campos de autoridade não confiáveis não substituem uma aprovação assinada. O laboratório não executa um LLM real nem avalia prompt injection ponta a ponta; a mitigação coberta é a separação arquitetural entre a proposta do modelo e a decisão de autorização.
- O estado UNKNOWN bloqueia repetição cega, mas não prova se o provedor aplicou o efeito.
- Exactly-once depende de idempotência e consulta de resultado oferecidas pelo provedor.
- A política IAM testada é a política declarativa do repositório; não substitui validação de permissões efetivas na conta AWS.
