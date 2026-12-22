# Implantação da infraestrutura AWS

## Escopo

O template `infra/aws-observer.yaml` provisiona:

- tópico SNS para publicação de eventos de ciclo de vida;
- duas filas SQS independentes: processamento principal e Observer;
- uma DLQ para cada fila, com redrive após cinco entregas;
- assinaturas SNS para ambas as filas, sem compartilhar o consumo;
- criptografia gerenciada nas filas e no tópico;
- bucket S3 privado, com bloqueio de acesso público, criptografia, versionamento e política que exige TLS;
- papel IAM do Observer limitado à fila exclusiva e ao prefixo de evidências;
- papel de publicação limitado a `sns:Publish` no tópico do projeto;
- tabela DynamoDB com chave de recibo, TTL e point-in-time recovery para idempotência durável;
- papel do executor limitado às operações necessárias nessa tabela.

O código de integração está em `minirex/aws_event_fanout.py`, `minirex/aws_observer.py` e `minirex/dynamodb_idempotency.py`. Os clientes AWS são injetados pelo chamador; o repositório não contém credenciais.

## Arquitetura

```mermaid
flowchart LR
    APP["Serviço de pagamentos"] -->|SNS Publish| TOPIC["SNS: payment events"]
    TOPIC -->|fan-out| PRIMARY["SQS: primary"]
    TOPIC -->|fan-out| OBS["SQS: observer"]
    PRIMARY --> MAIN["Consumidor principal"]
    OBS --> WORKER["Worker Observer"]
    WORKER -->|PutObject| S3["S3: observer-evidencias/"]
    PRIMARY -. redrive .-> DLQ1["DLQ principal"]
    OBS -. redrive .-> DLQ2["DLQ Observer"]
    PEP["PEP / Executor"] -->|PutItem condicional / UpdateItem| DDB["DynamoDB: receipt idempotency"]
```

A fila do Observer é independente. O Observer não recebe permissão na fila principal. A distribuição SNS é assíncrona e cada assinatura tem sua própria fila e DLQ.

## Implantação manual

Pré-requisitos: conta AWS autorizada, AWS CLI v2 configurada por SSO ou role, região `sa-east-1`, e permissão para criar os recursos descritos no template.

Validar o template:

```bash
aws cloudformation validate-template --template-body file://infra/aws-observer.yaml
```

Implantar:

```bash
aws cloudformation deploy \
  --template-file infra/aws-observer.yaml \
  --stack-name minirex-observer-lab \
  --parameter-overrides ProjectPrefix=minirex \
  --capabilities CAPABILITY_NAMED_IAM
```

Consultar outputs:

```bash
aws cloudformation describe-stacks \
  --stack-name minirex-observer-lab \
  --query 'Stacks[0].Outputs'
```

Remover o laboratório quando terminar:

```bash
aws cloudformation delete-stack --stack-name minirex-observer-lab
aws cloudformation wait stack-delete-complete --stack-name minirex-observer-lab
```

**Atenção:** não execute a implantação em conta de produção. Revise custos, região, nomes e permissões antes de aprovar o change set. A implantação cria recursos faturáveis e papéis IAM nomeados.

## Deploy por GitHub Actions com OIDC

O workflow manual `.github/workflows/deploy-aws.yml` só executa quando acionado na branch `main`. Ele não usa access key estática. Configure:

1. Em IAM > Identity providers, crie o provedor OIDC `token.actions.githubusercontent.com` com audience `sts.amazonaws.com`.
2. Crie uma role de deploy e use o exemplo `infra/github-actions-oidc-trust.example.json` como trust policy. Substitua `ACCOUNT_ID` pelo ID da conta. A condição limita o token a este repositório e à branch `main`.
3. A role precisa de permissões para validar/criar/atualizar o stack CloudFormation e os recursos SNS, SQS, S3, DynamoDB e IAM nomeados pelo template. Restrinja os recursos por stack e prefixo `minirex-`; não mantenha permissões administrativas amplas como acesso permanente.
4. Cadastre a secret do repositório `AWS_DEPLOY_ROLE_ARN` com o ARN da role de deploy.
5. Cadastre a variável de repositório `AWS_REGION` com `sa-east-1`.
6. Em Actions, execute manualmente **Deploy AWS lab infrastructure** selecionando a branch `main`.

A role de deploy é diferente dos papéis de runtime `minirex-observer`, `minirex-event-publisher` e `minirex-executor`.

## Limitações e semântica de entrega

- O template e os adapters são infraestrutura como código e integração preparada. Eles só passam a existir na conta depois de uma implantação autenticada e validada.
- SNS/SQS trabalham com entrega pelo menos uma vez; consumidores devem tolerar duplicatas.
- O Worker grava a evidência antes de excluir a mensagem. Se S3 falhar, a mensagem não é removida e poderá ser tentada novamente ou enviada à DLQ.
- Versionamento do S3 preserva versões, mas não equivale a S3 Object Lock/WORM. Retenção imutável exigiria configuração adicional e governança.
- A tabela DynamoDB impede duas instâncias de reivindicarem o mesmo recibo por meio de escrita condicional. Em timeout, o estado fica `UNKNOWN`; não se deve reenviar cegamente.
- **Exactly-once não é prometido.** Para fechar a ambiguidade do efeito externo, o provedor financeiro precisa aceitar uma chave de idempotência estável (o `receipt_id`) e oferecer consulta/conciliação. Sem esse contrato do provedor, o sistema consegue impedir retries cegos, mas não provar sozinho se o efeito externo aconteceu.
- A role do Observer foi desenhada para um worker em EC2. Se o runtime for migrado para Lambda, ECS ou EKS, a trust policy deve ser alterada para o principal e as condições específicas desse serviço.
