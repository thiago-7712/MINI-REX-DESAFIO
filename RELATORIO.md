# Relatório Técnico — Desafio mini-REX | FoundLab

## 1. Objetivo

Este relatório apresenta a análise de segurança realizada no laboratório mini-REX, os problemas identificados, os testes desenvolvidos, as correções implementadas e as limitações que permaneceram.

O trabalho foi desenvolvido localmente. O Ledger é uma simulação e nenhuma transação financeira real foi realizada.

## 2. Modelo de ameaças

### Ativos a proteger

- Propostas de operações financeiras.
- Política de autorização e seus limites.
- Recibos assinados e chave privada do emissor.
- Chaves Pix, valores e moedas das operações.
- Integridade dos efeitos registrados no Ledger.
- Token de autenticação do webhook.
- Estado de conciliação dos pagamentos.
- Eventos e evidências produzidos pelo Observer.
- Permissões e recursos de infraestrutura.

### Atores e ameaças

- Usuário ou agente que envia uma proposta maliciosa.
- Atacante que tenta adulterar ou falsificar um recibo.
- Atacante que tenta reutilizar uma autorização.
- Pessoa ou processo que envia webhooks não autorizados.
- Atacante que obtém acesso a credenciais ou permissões excessivas.
- Documento externo contendo instruções maliciosas para a IA.
- Falhas do provedor ou da comunicação durante uma operação.
- Pessoa com acesso administrativo que possa alterar evidências ou configurações.

### Fronteiras de confiança

1. Entrada de dados externos para o Proposer.
2. Proposta recebida pelo PDP para decisão.
3. Emissão e verificação do recibo entre PDP e PEP.
4. PEP e Ledger/provedor de pagamentos.
5. Provedor externo e endpoint de webhook.
6. Observer e recursos de mensageria e armazenamento.
7. Configurações, políticas e permissões de infraestrutura.

## 3. Problemas de segurança identificados

As linhas indicadas como originais referem-se à versão inicial registrada no Git. As linhas de correção referem-se à versão atual analisada.

### F-01 — Conversão monetária usando float

- **Arquivo original:** `minirex/domain.py`, linhas 16–18.
- **Severidade:** Alta.
- **Problema:** a conversão utilizava `int(float(amount) * 100)`.
- **Risco:** números de ponto flutuante podem sofrer imprecisão. Por exemplo, `19.999` pode resultar em truncamento para 1999 centavos. Valores como `1e309` podem resultar em infinito e causar erro durante a conversão.
- **Correção:** utilização de `Decimal`, validação de tipo, valor finito, positividade e limite de duas casas decimais.
- **Local da correção:** `minirex/domain.py`, linhas 15–42.
- **Teste:** `test_valores_monetarios_validos_sao_convertidos_exatamente` e `test_valores_monetarios_invalidos_sao_rejeitados`.

**Status: corrigido.**

### F-02 — Confiança na chave pública fornecida pelo próprio recibo

- **Arquivo original:** `minirex/receipt.py`, linhas 44–50.
- **Severidade:** Crítica.
- **Problema:** a verificação utilizava a chave pública recebida dentro do próprio recibo.
- **Risco:** um atacante poderia alterar uma decisão DENY para ALLOW, criar seu próprio par de chaves, assinar o conteúdo adulterado e substituir também a chave pública. A assinatura seria válida para a chave do atacante.
- **Correção:** a verificação passou a utilizar a chave pública correspondente à chave privada confiável do emissor local.
- **Local da correção:** `minirex/receipt.py`, linhas 43–52.
- **Teste:** `test_recibo_com_chave_publica_do_atacante_deve_ser_rejeitado`.

**Status: corrigido no laboratório.**

Limitação: a chave é gerada em memória pelo módulo. Uma implantação real precisaria de gerenciamento seguro, persistência e distribuição confiável das chaves.

### F-03 — Chave Pix ausente do hash da ação

- **Arquivo original:** `minirex/receipt.py`, linhas 21–23.
- **Severidade:** Alta.
- **Problema:** o hash da ação vinculava beneficiário, valor e moeda, mas não incluía a chave Pix.
- **Risco:** uma proposta poderia ter sua chave Pix alterada depois da autorização sem que o hash identificasse essa mudança.
- **Correção:** inclusão de `pix_key` nos dados utilizados para calcular o hash.
- **Local da correção:** `minirex/receipt.py`, linhas 20–27.
- **Teste:** `test_alteracao_da_chave_pix_deve_ser_rejeitada`.

**Status: corrigido.**

### F-04 — Política incompleta podia resultar em ALLOW

- **Arquivo original:** `minirex/pdp.py`, linhas 5–16.
- **Severidade:** Crítica.
- **Problema:** o PDP utilizava valores padrão permissivos para campos ausentes. Uma lista vazia de beneficiários e limites inexistentes podiam fazer as verificações serem ignoradas.
- **Risco:** uma proposta poderia receber ALLOW sem uma política completa e válida.
- **Correção:** validação obrigatória dos campos, dos tipos e dos limites. Configurações inválidas resultam em DENY.
- **Local da correção:** `minirex/pdp.py`, linhas 6–71.
- **Testes:** `test_politica_vazia_deve_negar_autorizacao`, `test_politica_sem_campo_obrigatorio_deve_negar` e `test_lista_de_beneficiarios_vazia_deve_negar`.

**Status: corrigido.**

### F-05 — Ausência de validação da moeda no PDP

- **Arquivo original:** `minirex/pdp.py`, linhas 5–16.
- **Severidade:** Alta.
- **Problema:** a decisão não verificava se a moeda da proposta correspondia à moeda permitida pela política.
- **Risco:** uma operação em moeda diferente da autorizada poderia receber ALLOW.
- **Correção:** comparação explícita entre a moeda da proposta e a moeda da política.
- **Local da correção:** `minirex/pdp.py`, linhas 59–60.
- **Testes:** `test_moeda_diferente_da_politica_e_negada` e `test_alteracao_da_moeda_apos_emissao_do_recibo_deve_ser_rejeitada`.

**Status: corrigido.**

### F-06 — Carregador de política com comportamento permissivo

- **Arquivo original:** `minirex/policy.py`, linhas 7–11.
- **Severidade:** Alta.
- **Problema:** o carregador retornava um dicionário vazio quando o arquivo não existia ou o JSON estava malformado.
- **Risco:** a aplicação poderia continuar com uma configuração inválida e depender de um PDP que anteriormente aceitava campos ausentes.
- **Correção:** o carregador passou a propagar o erro de arquivo ausente, rejeitar JSON inválido e verificar se a estrutura carregada é um objeto.
- **Local da correção:** `minirex/policy.py`, linhas 7–15.
- **Testes:** `test_carregador_deve_rejeitar_arquivo_de_politica_inexistente`, `test_carregador_deve_rejeitar_json_malformado` e `test_carregador_deve_rejeitar_json_que_nao_seja_dicionario`.

**Status: corrigido.**

### F-07 — Webhook podia ser aceito sem token configurado

- **Arquivo original:** `minirex/webhook.py`, linhas 9–18.
- **Severidade:** Alta.
- **Problema:** a verificação dependia da existência do token esperado. Se a variável de ambiente não estivesse configurada, a condição de autenticação não bloqueava a requisição.
- **Risco:** eventos não autenticados poderiam alterar o estado de conciliação.
- **Correção:** aplicação de Fail Closed, rejeitando token ausente ou incorreto e utilizando `hmac.compare_digest` para comparar os valores.
- **Local da correção:** `minirex/webhook.py`, linhas 10–27.
- **Testes:** `test_webhook_sem_token_configurado_deve_ser_rejeitado`, `test_webhook_com_token_incorreto_deve_ser_rejeitado` e `test_webhook_com_token_correto_deve_processar_evento`.

**Status: corrigido para o mecanismo de token implementado.**

Limitação: o modelo local não implementa, por si só, assinatura criptográfica do provedor, timestamp ou proteção completa contra repetição de eventos.

### F-08 — Registro integral do corpo do webhook nos logs

- **Arquivo original:** `minirex/webhook.py`, linha 15.
- **Severidade:** Média.
- **Problema:** o evento inteiro era enviado ao log.
- **Risco:** caso o evento contenha nome, CPF ou outros dados pessoais, essas informações podem ficar expostas a pessoas com acesso aos logs.
- **Situação corrigida:** o webhook agora registra somente a mensagem fixa `webhook recebido`, sem incluir o objeto `event`.
- **Correção aplicada:** remoção do payload integral da chamada de log em `minirex/webhook.py`.
- **Teste específico:** `test_webhook_nao_deve_registrar_dados_sensiveis_nos_logs`, que verifica se um documento fictício aparece nos registros capturados.
- **Evidência:** o teste demonstrou a exposição antes da correção e passou após a alteração.

**Status: corrigido e validado localmente.**

### F-09 — Condição de corrida no uso único do recibo

- **Arquivo original:** `minirex/pep.py`, linhas 13–28.
- **Severidade:** Alta.
- **Problema:** a verificação do recibo usado, a execução e a marcação de uso não eram atômicas.
- **Risco:** duas threads poderiam verificar simultaneamente que o mesmo recibo ainda não foi usado e executar a operação mais de uma vez.
- **Correção:** utilização de `threading.Lock`, com verificação, marcação e chamada ao Ledger protegidas pelo mesmo bloqueio.
- **Local da correção:** `minirex/pep.py`, linhas 34–43.
- **Teste:** `test_mesmo_recibo_nao_pode_ser_executado_concorrentemente`.

**Status: corrigido para threads que compartilham a mesma instância do PEP.**

Limitação: `used` e `_lock` pertencem a cada instância de `Pep`, não ao processo inteiro. Assim, threads que compartilham a mesma instância são coordenadas; instâncias independentes, inclusive no mesmo processo, mantêm conjuntos e bloqueios separados. Processos distintos também não compartilham esse estado. Uma garantia distribuída exigiria armazenamento compartilhado e uma operação atômica e persistente de consumo do recibo, como uma transação com restrição de unicidade ou uma atualização condicional.

### F-10 — Possibilidade de duplicidade após timeout do provedor

- **Arquivo original:** `minirex/pep.py`, linhas 27–28.
- **Severidade:** Alta.
- **Problema:** o recibo era marcado como utilizado somente depois do envio ao Ledger.
- **Risco:** o provedor poderia registrar o efeito e depois ocorrer timeout. Como o recibo não teria sido marcado, uma nova tentativa poderia repetir o efeito.
- **Correção:** o PEP marca o recibo como utilizado antes de chamar o Ledger, evitando a reutilização na simulação.
- **Local da correção:** `minirex/pep.py`, linhas 40–43.
- **Teste:** `test_timeout_apos_efeito_nao_deve_duplicar_pagamento`.
- **Evidência fortalecida:** o teste confirma que a primeira tentativa lança `ProviderTimeout`, a segunda retorna `REJECTED_REPLAY` e o Ledger registra somente um efeito.

**Status: mitigado no laboratório (at-most-once dentro da mesma instância do PEP).**

Limitações: o conjunto `used` é mantido em memória e pertence à instância do PEP. Uma nova instância ou reinicialização não recupera os recibos consumidos anteriormente, podendo permitir nova tentativa de um recibo ainda válido. Além disso, marcar o recibo antes do efeito pode consumir a autorização mesmo quando o efeito não acontece. O controle não garante exactly-once. Uma solução de produção exigiria idempotência persistente no provedor, armazenamento durável do estado e rotina de consulta e conciliação.

### F-11 — Privilégios excessivos na política IAM do Observer

- **Arquivo original:** `infra/observer-role-policy.json`, declarações `ReadEvents`, `Evidence`, `SignEvidence`, `Logs` e `Ops`.
- **Severidade:** Alta.
- **Problema:** o Observer possuía permissões superiores à função de observar eventos e registrar evidências.
- **Riscos identificados:**
  - `sqs:DeleteMessage` na fila principal poderia interferir no processamento de pagamentos.
  - `s3:*` com `Resource: "*"` concedia acesso excessivamente amplo.
  - `kms:Decrypt` e `kms:CreateGrant` permitiam operações não justificadas pela função descrita.
  - `logs:DeleteLogGroup` permitia excluir registros.
  - `iam:PassRole` permitia repassar funções IAM.
  - `lambda:UpdateFunctionConfiguration` permitia alterar configurações de execução.
- **Correção:** política local revisada para permitir `sqs:ReceiveMessage` e `sqs:DeleteMessage` somente na fila exclusiva do Observer e `s3:PutObject` no prefixo de evidências.
- **Testes:** quatro testes em `tests/test_observer_policy.py`.

**Status: revisado e testado localmente.**

Limitação: a política ainda contém os marcadores `ACCOUNT_ID` e `BUCKET_NAME`. Não foi implantada nem validada em uma conta AWS. A distribuição independente foi demonstrada em simulação local com filas em memória. A integração real com SQS continua pendente.

## 4. Fase 3 — Itens Hardcore

### A. Concorrência

Foi criado um teste com duas threads tentando executar o mesmo recibo simultaneamente.

O resultado esperado é uma execução aceita, uma rejeitada por replay e apenas um efeito no Ledger.

A correção utiliza bloqueio por instância do PEP. Ela resolve a concorrência entre threads que compartilham essa instância, mas não entre processos ou instâncias independentes.

Para várias instâncias, seria necessário um controle compartilhado, com consumo atômico do identificador do recibo.

### C. Falha depois do efeito

Foi simulado um cenário em que o Ledger registra o efeito e depois lança `ProviderTimeout`.

A correção marca o recibo como utilizado antes da chamada externa. O teste confirma que a segunda tentativa não duplica o efeito.

Em produção, seria necessário registrar o estado de forma durável, consultar o provedor e conciliar o resultado antes de decidir qualquer nova tentativa.

### D. Observer: privilégio mínimo e isolamento

Foi revisada a política IAM para reduzir privilégios e restringir o Observer a uma fila exclusiva e ao prefixo destinado às evidências. A decisão arquitetural está registrada em `docs/ADR-001.md`.

Também foi implementada uma simulação local em `minirex/event_fanout.py`, utilizando filas em memória do Python. A função distribui cópias profundas do evento para a fila principal e para a fila do Observer.

O teste `tests/test_observer_isolation.py` consome e modifica a cópia do Observer e verifica que a mensagem da fila principal permanece intacta.

**Status:** simulação local implementada e validada. Ela demonstra isolamento lógico entre as cópias, mas não comprova entrega, durabilidade ou processamento em SQS. A integração real de fan-out e a validação das permissões efetivas continuam pendentes na AWS.

## 5. Evidências dos testes

Arquivos de teste:

- `tests/test_fluxo_feliz.py`: sete testes de funcionamento.
- `tests/test_ataques.py`: dezenove testes relacionados a ataques e controles de segurança.
- `tests/test_observer_isolation.py`: um teste de isolamento das cópias do evento nas filas locais.
- `tests/test_observer_policy.py`: quatro testes da estrutura da política IAM do Observer.

Comando executado:

    python -m pytest -q

Saída registrada em 22/12/2026:

    ............................... [100%]
    31 passed in 0.51s

Também foram executados os quatro testes direcionados ao webhook:

    python -m pytest -v tests/test_ataques.py -k webhook

Resultado: `4 passed, 15 deselected`.

O comando `git diff --check` também foi executado, sem apontamentos.

Observação metodológica: a execução registrada comprova a aprovação da suíte após as correções. Não foi preservada uma saída de execução RED de todos os testes contra a versão vulnerável original. A comparação entre o código original e o corrigido foi utilizada para identificar os problemas.

## 6. Documentação produzida

- `DESAFIO.md`: enunciado original preservado.
- `README.md`: apresentação própria do projeto e instruções de execução.
- `docs/ADR-001.md`: decisão arquitetural sobre isolamento e privilégio mínimo do Observer.
- `RELATORIO.md`: modelo de ameaças, achados, correções, evidências e limitações.

## 7. Limitações gerais e próximos passos

1. Definir e validar controles operacionais de acesso e retenção dos logs. A correção local evita que novos eventos tenham seu payload integral registrado.
2. Implementar armazenamento compartilhado e atômico para uso único do recibo em múltiplas instâncias.
3. Implementar reconciliação durável de operações que sofreram timeout após o efeito.
4. Implementar e validar o fan-out real com SQS, incluindo entrega independente, tratamento de falhas e garantias de processamento em ambiente AWS isolado. A simulação local em memória já foi implementada e testada.
5. Substituir os marcadores da política IAM por ARNs reais somente em ambiente autorizado.
6. Validar a política em ambiente AWS isolado, sem utilizar recursos ou credenciais reais fora do escopo autorizado.
7. Registrar uma execução RED dos testes contra a versão original, caso seja necessário complementar a evidência da fase de prova.

## 8. Conclusão

O laboratório permitiu identificar e corrigir problemas relacionados à conversão monetária, integridade e autenticidade de recibos, validação de políticas, autorização por moeda, autenticação do webhook, proteção dos logs e reutilização de recibos.

Também foram analisados cenários de concorrência, timeout após efeito e excesso de privilégios IAM.

A suíte completa registrou 31 testes aprovados em 22/12/2026, incluindo a simulação local de isolamento do Observer. As limitações relacionadas à infraestrutura distribuída, à implantação na AWS e aos controles operacionais de acesso e retenção dos logs permanecem pendentes, sem afirmar que foram validadas em produção.
