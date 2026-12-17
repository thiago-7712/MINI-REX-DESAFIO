# Desafio técnico FoundLab · Segurança · mini-REX

Bem-vindo. Este desafio usa uma versão didática e reduzida do **REX**, a camada de autoridade de execução que a FoundLab constrói para ambientes regulados. O código é pequeno de propósito. Os problemas que ele tem são do mesmo tipo dos que aparecem no produto real.

## O que é o REX, em uma página

Um agente de IA quer fazer algo com efeito no mundo real, por exemplo enviar um Pix. O REX separa quem **propõe** de quem **autoriza** e de quem **executa**:

1. **Proposta.** O modelo de linguagem gera uma proposta (`minirex/proposer.py`). O modelo só propõe: nada do que ele escreve pode conceder autoridade.
2. **Decisão (PDP).** Um motor determinístico compara a proposta com uma política versionada (`minirex/pdp.py` e `policy.json`) e decide `ALLOW`, `DENY` ou `ESCALATE` (precisa de aprovação humana).
3. **Recibo.** A decisão vira um recibo assinado (`minirex/receipt.py`), vinculado à ação exata que foi autorizada e com prazo de validade.
4. **Execução (PEP).** O ponto de execução (`minirex/pep.py`) só executa com recibo válido, dentro do prazo, de uso único e para a mesma ação que foi autorizada.
5. **Conciliação.** O provedor de pagamentos avisa por webhook o que aconteceu (`minirex/webhook.py`), e o sistema concilia o estado.

Três estados são independentes e nunca se misturam: **autorização** (o que foi decidido), **execução** (o que de fato aconteceu) e **evidência** (o que dá para provar).

Valores de dinheiro são sempre inteiros em centavos. Nenhum dinheiro real é movimentado: o `ledger.py` só simula.

## Como rodar

```bash
python -m venv .venv
source .venv/bin/activate        # no Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m pytest -q
```

Os 7 testes de `tests/` passam. Isso não quer dizer que o sistema é seguro.

## As três fases

Faça na ordem. Cada fase vale por si: se você parar na fase 2 com um trabalho bem feito, isso conta mais que uma fase 3 apressada.

### Fase 1 · Reconhecimento (fácil)

1. Leia todo o código e o `policy.json`.
2. Escreva um modelo de ameaças curto, com:
   - os **ativos** (o que precisa ser protegido);
   - os **atores** (quem pode tentar abusar);
   - as **fronteiras de confiança** (onde um dado deixa de ser confiável).
3. Liste **pelo menos 6 problemas de segurança**. Para cada um, informe:
   - arquivo e linha;
   - o que pode dar errado, num exemplo concreto;
   - a severidade (alta, média ou baixa) e por quê.

### Fase 2 · Prova e correção (média)

1. Para cada problema da fase 1, escreva um **teste em pytest que falha enquanto o problema existe**, ou seja, um teste que demonstra o ataque. Coloque esses testes em `tests/test_ataques.py`.
2. Corrija pelo menos **quatro** problemas. Dois deles precisam envolver:
   - a validação de valores de dinheiro;
   - a verificação da assinatura do recibo.
3. Depois da correção, o teste de ataque passa a confirmar que o ataque é bloqueado. Os 7 testes originais continuam passando.
4. Não apague nem enfraqueça teste nenhum para fazer algo passar.

### Fase 3 · Hardcore

Escolha **pelo menos três** dos quatro itens:

- **A. Concorrência.** Mostre, com um teste usando threads, se um mesmo recibo consegue gerar mais de um efeito. Se conseguir, corrija e explique por que a sua correção vale para um processo e o que mudaria com várias instâncias do serviço.
- **B. Modelo de linguagem.** Mostre como um texto malicioso dentro de uma nota fiscal ou de um documento pode fazer o modelo produzir uma proposta que passa por cima de uma regra. Corrija na fronteira certa, sem depender de "pedir ao modelo para não fazer isso".
- **C. Falha depois do efeito.** O provedor pode receber o Pix e não responder a tempo (`SandboxLedger(timeout_after_effect=True)`). Mostre o que acontece se alguém tentar de novo. Proponha e implemente o comportamento correto, respeitando os três estados independentes.
- **D. Observer na nuvem.** `infra/observer-role-policy.json` é a política IAM proposta para um componente que só deveria **observar** eventos de pagamento e gravar evidência. Aponte cada permissão que excede esse papel, explique o risco de cada uma e escreva a política mínima. Diga também que teste ou evidência provaria que o Observer não interfere no sistema observado.

Para fechar a fase 3, escreva um **ADR** curto (`docs/ADR-001.md`) sobre a decisão de segurança mais importante que você tomou: contexto, decisão, alternativas descartadas e consequências.

## Como entregar: repositório no GitHub

A entrega é um repositório seu no GitHub. Ele é a forma de avaliarmos o trabalho e, depois do resultado, pode virar um projeto do seu portfólio.

1. **Crie um repositório público** na sua conta, por exemplo `mini-rex-desafio`.
2. **Primeiro commit: o código original, sem nenhuma alteração.** Descompacte o zip, rode `git init` dentro da pasta `mini-rex` e faça o commit de tudo com a mensagem `chore: código original do desafio`. Assim nós vemos exatamente o que você mudou.
3. **Trabalhe em commits pequenos**, um por assunto, com mensagens que digam o que mudou e por quê. Exemplo: `test: prova que valor negativo é aceito` seguido de `fix: rejeita valor negativo e fracionário`. O histórico também é avaliado.
4. **Envie o link do repositório** para os avaliadores (`raphaeloliveirabomfim` e `gabrielbdss`).
5. **Mantenha este arquivo como `DESAFIO.md`** e escreva o seu próprio `README.md`, explicando o projeto com as suas palavras: o que é, como rodar, o que você encontrou e corrigiu. É o README que um recrutador vai ler.
6. **Opcional, conta pontos:** um workflow do GitHub Actions que rode `python -m pytest -q` a cada push.

O repositório é seu: pode usá-lo no portfólio desde o primeiro dia.

O repositório final precisa ter:

- `RELATORIO.md` com o modelo de ameaças, a lista de problemas e, para cada um, se foi corrigido ou não e por quê;
- os testes de ataque em `tests/test_ataques.py` e o ADR em `docs/ADR-001.md`;
- a saída do `python -m pytest -q` colada no relatório.

Além do repositório, você faz uma apresentação de até 15 minutos para o time, explicando os achados e as decisões. Você vai ser perguntado sobre qualquer linha que entregou.

## Regras

- Tudo roda localmente. Não ataque nenhum sistema real, não use dados reais e não coloque credenciais em lugar nenhum.
- Pode pesquisar e usar as ferramentas que quiser, inclusive assistentes de IA. Na apresentação, você precisa conseguir explicar cada decisão sem ajuda.
- Se não conseguir terminar algo, escreva o que tentou, onde travou e o que faria a seguir. Honestidade sobre o limite do que foi verificado vale mais do que uma afirmação bonita.

Prazo: combinado com quem enviou este desafio.
