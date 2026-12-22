# Mini-REX — Laboratório de Segurança

Laboratório didático desenvolvido durante o desafio técnico de segurança da FoundLab.

O projeto demonstra como separar a proposta de uma ação, sua autorização e sua execução, utilizando controles determinísticos de segurança.

O objetivo deste trabalho foi analisar vulnerabilidades, demonstrar possíveis ataques com testes automatizados, implementar correções e documentar decisões de segurança.

## 1. Como funciona o Mini-REX

O REX é representado neste laboratório por cinco etapas:

1. **Proposta:** o componente Proposer apresenta uma ação que deseja executar.
2. **Decisão (PDP):** o Policy Decision Point avalia a proposta conforme as regras definidas em `policy.json`. Pode retornar `ALLOW`, `DENY` ou `ESCALATE`.
3. **Recibo:** a decisão autorizada gera um recibo criptograficamente assinado, vinculado à ação permitida e com prazo de validade.
4. **Execução (PEP):** o Policy Enforcement Point verifica o recibo antes de permitir a execução.
5. **Conciliação:** o webhook recebe informações sobre o resultado da operação.

O projeto mantém separados três conceitos:

- **Autorização:** o que o sistema permitiu.
- **Execução:** o que realmente aconteceu.
- **Evidência:** o que permite comprovar o ocorrido.

O `ledger.py` funciona como um simulador. Nenhum dinheiro real é movimentado.

## 2. Estrutura do projeto

    mini-rex/
    ├── docs/
    │   └── ADR-001.md
    ├── infra/
    │   └── observer-role-policy.json
    ├── minirex/
    │   ├── domain.py
    │   ├── proposer.py
    │   ├── pdp.py
    │   ├── policy.py
    │   ├── receipt.py
    │   ├── pep.py
    │   ├── ledger.py
    │   ├── event_fanout.py
    │   └── webhook.py
    ├── tests/
    │   ├── test_fluxo_feliz.py
    │   ├── test_ataques.py
    │   ├── test_observer_isolation.py
    │   └── test_observer_policy.py
    ├── policy.json
    ├── requirements.txt
    ├── DESAFIO.md
    └── README.md

## 3. Análises e melhorias de segurança

### Validação de valores monetários

Foram implementadas validações para rejeitar valores monetários inválidos, incluindo valores negativos, zero e precisão decimal inadequada. O tratamento utiliza precisão decimal para evitar erros de representação monetária.

### Integridade e autenticidade dos recibos

Foram reforçadas as verificações criptográficas e a vinculação do recibo à ação autorizada. Alterações nos dados da operação devem ser rejeitadas.

### Política de autorização

Foram adicionadas verificações para impedir autorizações indevidas diante de políticas inválidas, incompletas ou incompatíveis com a operação solicitada.

### Concorrência e reutilização de recibos

Foi criado um teste com duas threads que compartilham a mesma instância do PEP, verificando que somente uma consegue executar o recibo. O conjunto de recibos usados (`used`) e o `threading.Lock` são locais a cada instância. Instâncias independentes ou processos distintos não compartilham esse estado; uma garantia distribuída exigiria armazenamento compartilhado e consumo atômico persistente.

### Falha após o efeito

No cenário H-009, o PEP marca o recibo como utilizado antes de chamar o provedor simulado. O teste verifica que a primeira tentativa gera `ProviderTimeout`, a segunda retorna `REJECTED_REPLAY` e apenas um efeito é registrado. Essa proteção é at-most-once dentro da mesma instância do PEP. O estado fica em memória e pode ser perdido em uma reinicialização; uma garantia de produção exigiria idempotência persistente no provedor, armazenamento durável e conciliação.

### Autenticação do webhook

Foram adicionadas verificações do token de autenticação, incluindo cenários de token ausente ou incorreto.

### Proteção de dados nos logs do webhook

O webhook deixou de registrar o payload integral do evento. O log registra apenas uma mensagem fixa, evitando expor dados pessoais ou financeiros presentes no corpo recebido. Um teste automatizado verifica que um documento fictício não aparece nos logs.

### Política IAM do Observer

A política original concedia permissões superiores às necessárias para um componente responsável por observar eventos e gravar evidências.

Foi proposta uma política com privilégios reduzidos, limitada ao recebimento de eventos de uma fila exclusiva do Observer e à gravação no caminho destinado às evidências.

Essa decisão está documentada em `docs/ADR-001.md`.

Também foi implementada uma simulação local em `minirex/event_fanout.py`, que distribui cópias independentes do evento para a fila principal e a fila do Observer. O teste `test_observer_isolation.py` verifica que o Observer pode consumir e modificar sua cópia sem alterar a mensagem principal.

A simulação utiliza filas em memória do Python. Ela não implementa nem valida a integração real com SQS. A política IAM também não foi implantada na AWS; os identificadores de conta e bucket são marcadores ilustrativos.

## 4. Como executar localmente

### Pré-requisitos

- Python 3
- Git
- pip

### Criar ambiente virtual

Linux / Kali:

    python -m venv .venv
    source .venv/bin/activate

Windows:

    python -m venv .venv
    .venv\Scripts\activate

### Instalar dependências

    pip install -r requirements.txt

### Executar os testes

    python -m pytest -v

Para executar em formato resumido:

    python -m pytest -q

## 5. Testes automatizados

Os testes estão organizados em quatro arquivos:

- `test_fluxo_feliz.py`: verifica os cenários esperados de funcionamento.
- `test_ataques.py`: demonstra tentativas de exploração e verifica se os controles bloqueiam os ataques.
- `test_observer_isolation.py`: verifica o isolamento entre as cópias do evento nas filas locais.
- `test_observer_policy.py`: verifica as permissões declaradas na política IAM do Observer.

Último resultado registrado em 22/12/2026:

    ............................... [100%]
    31 passed in 0.61s

Ambiente utilizado: Python 3.14.10 e pytest 9.1.1.

## 6. Documentação técnica

- `DESAFIO.md`: enunciado original do desafio.
- `docs/ADR-001.md`: registro da decisão arquitetural sobre isolamento e privilégio mínimo do Observer.
- `RELATORIO.md`: relatório técnico com o modelo de ameaças, vulnerabilidades identificadas, correções e evidências dos testes.

## 7. Limitações

Este projeto possui finalidade exclusivamente didática.

- O processamento financeiro é simulado localmente.
- Não são utilizadas contas bancárias ou dados financeiros reais.
- A política IAM do Observer não foi implantada em uma conta AWS.
- A distribuição independente foi demonstrada em simulação local com filas em memória. A integração real de fan-out com SQS e sua validação na AWS continuam pendentes.
- Os testes locais verificam o comportamento implementado e a estrutura declarada da política, mas não substituem uma validação de permissões em ambiente AWS.

## 8. Objetivo do aprendizado

O desenvolvimento deste laboratório permitiu praticar análise de vulnerabilidades, modelagem de ameaças, testes de segurança, validação de entradas, controles criptográficos, autorização determinística, tratamento de falhas e aplicação do princípio do menor privilégio.

O foco foi compreender não apenas como corrigir vulnerabilidades, mas também como demonstrar o problema, validar a correção e documentar as decisões técnicas.
