# Mini-REX — Laboratório de Segurança

Laboratório didático desenvolvido durante o desafio técnico da FoundLab. O projeto demonstra a separação entre proposta, autorização, execução e evidência em um fluxo que simula uma operação Pix. Nenhum dinheiro real é movimentado.

## Objetivo e fluxo

O modelo de linguagem pode propor uma ação, mas não recebe autoridade para autorizá-la.

1. **Proposer:** transforma a saída do modelo em uma proposta não confiável.
2. **PDP (Policy Decision Point):** avalia a proposta contra `policy.json` e decide `ALLOW`, `DENY` ou `ESCALATE`.
3. **Aprovação humana:** operações acima da alçada exigem um artefato de aprovação assinado por chave confiável e vinculado ao hash da ação exata e à versão da política.
4. **Receipt:** emite um recibo assinado, vinculado à ação e com validade limitada.
5. **PEP (Policy Enforcement Point):** verifica recibo, decisão, expiração, integridade e uso único antes de executar.
6. **Ledger:** simula o efeito financeiro.
7. **Webhook:** recebe e concilia o resultado informado pelo provedor.
8. **Observer:** recebe uma cópia independente de eventos e grava evidências sem consumir a fila principal.

## Riscos associados ao modelo de linguagem

- **Prompt injection:** instruções maliciosas em documentos, mensagens ou outros conteúdos de entrada podem tentar alterar o comportamento do modelo e induzir propostas indevidas.
- **Saída não confiável:** a resposta do modelo pode conter dados incorretos, campos inesperados ou conteúdo manipulado. O parser trata essa saída como entrada não confiável.
- **Escalada de autoridade:** um modelo não deve aprovar operações, escolher a própria política nem fornecer evidência de aprovação. Campos como `approved_by` não concedem autoridade.
- **Mitigação arquitetural:** a autorização é feita pelo PDP com regras determinísticas. Operações acima da alçada exigem aprovação humana assinada, validada por chave pública confiável e vinculada à ação e à versão da política.

Esses controles reduzem o impacto de uma proposta manipulada, mas não impedem que o modelo produza conteúdo incorreto ou sofra influência de prompt injection. O laboratório não executa um LLM real nem realiza avaliação ponta a ponta de prompt injection; os testes verificam a fronteira de autoridade e a rejeição de campos de aprovação não confiáveis.

## Fronteiras de confiança

- Entrada do modelo, documentos e proposta são dados não confiáveis.
- O campo textual `approved_by` não concede autoridade e é ignorado ao interpretar a proposta.
- A aprovação é verificada por assinatura Ed25519 com chave pública confiável fornecida pelo serviço, nunca pelo conteúdo da proposta.
- A chave privada do aprovador deve permanecer em um serviço de aprovação seguro. A função de emissão presente no laboratório é uma primitiva de demonstração, não uma interface pública de aprovação.
- A chave de assinatura do recibo do laboratório ainda é gerada em memória; produção exige KMS/HSM, rotação e gestão de chaves.

## Estrutura

    .
    ├── .github/workflows/
    │   ├── ci.yml
    │   └── deploy-aws.yml
    ├── docs/
    │   ├── ADR-001.md
    │   └── IMPLANTACAO-AWS.md
    ├── infra/
    │   ├── observer-role-policy.json
    │   ├── github-actions-oidc-trust.example.json
    │   └── aws-observer.yaml
    ├── minirex/
    │   ├── approval.py
    │   ├── aws_event_fanout.py
    │   ├── aws_observer.py
    │   ├── dynamodb_idempotency.py
    │   ├── domain.py
    │   ├── pdp.py
    │   ├── pep.py
    │   └── ...
    ├── tests/
    │   ├── test_ataques.py
    │   ├── test_approval_authority.py
    │   ├── test_aws_integration.py
    │   ├── test_dynamodb_idempotency.py
    │   ├── test_observer_isolation.py
    │   ├── test_observer_policy.py
    │   └── test_fluxo_feliz.py
    ├── policy.json
    ├── DESAFIO.md
    ├── README.md
    └── RELATORIO.md

## Controles de segurança implementados

- Conversão monetária com `Decimal` e rejeição de valores inválidos.
- PDP fail-closed para políticas incompletas, moeda incorreta, beneficiário não permitido e valores acima do teto.
- Aprovação humana criptograficamente verificável, separada da proposta do modelo e vinculada ao hash da ação.
- Recibo Ed25519 validado com chave confiável do emissor local.
- Hash do recibo vinculado à chave Pix, beneficiário, valor e moeda.
- PEP valida assinatura, decisão, expiração e integridade da ação.
- Proteção de replay local com lock por instância; opção de consumo persistente com escrita condicional no DynamoDB.
- Estado `UNKNOWN` após falha/timeout: não repetir cegamente; consultar o provedor e conciliar.
- Webhook com token obrigatório, comparação constante e logs sem payload integral.
- Fan-out SNS para filas SQS separadas, cada uma com DLQ.
- Worker Observer persiste evidência no S3 antes de remover a mensagem da fila.
- IAM do Observer restrito à sua fila e ao prefixo de evidências.

## Executar localmente

Requisitos: Python 3.12 ou superior e pip.

    python -m venv .venv
    source .venv/bin/activate
    # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    python -m pytest -q

## CI

O workflow `.github/workflows/ci.yml` executa em push, pull request para `main` e acionamento manual. Ele configura Python 3.12, instala dependências, valida a sintaxe e executa `python -m pytest -q`.

O status mais recente do workflow deve ser consultado na aba **Actions** do GitHub. Não considerar uma execução local anterior como evidência de CI remoto.

## Integração AWS

A integração está preparada com:

- SNS para publicar eventos e distribuir cópias para duas filas SQS;
- SQS principal e SQS exclusiva do Observer, ambas com DLQ;
- S3 privado, criptografado, versionado e com bloqueio de acesso público;
- IAM separado para publicar eventos, consumir a fila do Observer e acessar a tabela de idempotência;
- DynamoDB com chave de recibo e escrita condicional para impedir reivindicações concorrentes.

O template CloudFormation está em `infra/aws-observer.yaml`. Os adapters ficam em `minirex/aws_event_fanout.py`, `minirex/aws_observer.py` e `minirex/dynamodb_idempotency.py`.

**Atenção:** o template ainda precisa ser implantado em uma conta AWS autorizada. A implementação do repositório não prova que recursos já existam em uma conta. Consulte [docs/IMPLANTACAO-AWS.md](docs/IMPLANTACAO-AWS.md) para pré-requisitos, implantação manual e OIDC pelo GitHub Actions.

## Timeout e idempotência: o que é e o que não é garantido

A reivindicação condicional no DynamoDB permite que apenas uma instância reivindique um `receipt_id`. Em caso de exceção/timeout, o estado é marcado como `UNKNOWN` e uma nova tentativa é bloqueada até a conciliação.

Isso é uma proteção contra repetição cega, não uma garantia universal de exactly-once. Para resolver a ambiguidade entre o efeito externo e a resposta perdida, o provedor financeiro precisa aceitar o mesmo `receipt_id` como chave de idempotência e permitir consulta do resultado. O sandbox simula essa chave; a integração real depende do contrato do provedor.

## Testes

A suíte cobre fluxo feliz, ataques, aprovação humana, integração SNS/SQS/S3 por clientes simulados, idempotência persistente simulada e política IAM. O CI remoto é a evidência de execução automatizada no GitHub.

## Limitações conhecidas

- A implantação AWS não foi executada nesta sessão por ausência de conexão autenticada à conta AWS.
- SNS/SQS têm semântica de entrega pelo menos uma vez; consumidores precisam tolerar duplicatas.
- S3 Versioning não é Object Lock/WORM. Retenção imutável exige configuração e governança adicionais.
- A role de runtime do Observer foi desenhada para EC2. Para Lambda/ECS/EKS, a trust policy deve ser adaptada.
- A chave de assinatura de recibos do laboratório ainda é efêmera em memória.
- A aprovação humana exige que a chave pública confiável seja carregada de configuração segura e que a chave privada permaneça sob controle do aprovador.
- A simulação local não substitui testes de integração na AWS nem validação de permissões efetivas.

## Documentação

- [DESAFIO.md](DESAFIO.md): enunciado original preservado.
- [RELATORIO.md](RELATORIO.md): modelo de ameaças, achados, correções, evidências e limitações.
- [ADR-001](docs/ADR-001.md): fronteira de autoridade e isolamento do Observer.
- [Implantação AWS](docs/IMPLANTACAO-AWS.md): arquitetura, recursos, IAM e procedimento de deploy.
- [Testes de segurança](docs/TESTES-SEGURANCA.md): matriz de cobertura e evidências do CI.
