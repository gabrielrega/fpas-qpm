# ADR 0003 — Vintages imutáveis, gravadas só quando os dados ou o modelo mudam

- **Status:** Aceita · registro retroativo, a revisar
- **Data da decisão:** 2026-12-13
- **Origem:** 0.1.0, 0.2.0, 0.10.0, 1.1.0

## Contexto

A avaliação ex post precisa saber exatamente com que dados e com que modelo cada projeção foi feita. As fontes públicas revisam o histórico, e o modelo muda.

## Decisão

Cada rodada automática grava uma vintage em `vintages/AAAA-MM-DD/` com a base usada (`base.csv`), a solução do modelo e o estado (`estado.json`) e uma assinatura (`hash.txt`). Só grava quando a assinatura muda. Vintages nunca são sobrescritas nem editadas: uma segunda no mesmo dia recebe sufixo (`-2`, `-3`...), ordenado numericamente. A assinatura cobre a base e o código do modelo sem documentação (docstrings e comentários), para que mudar só a documentação não gere vintage.

## Alternativas

- **Gravar a cada execução**: muitas vintages idênticas, ruído no painel e no histórico.
- **Sobrescrever a vintage do dia**: perde o registro de rodadas congeladas sobre ela.
- **Assinatura pelo texto bruto dos arquivos** (até a 1.0.0): qualquer mudança de comentário gerava vintage nova.

## Consequências

- O repositório cresce com o tempo (uma pasta por mudança de dados).
- O congelamento usa sempre a vintage de base da rodada, e não a mais recente.
- A troca da assinatura para o código sem documentação gera uma única vintage nova, com os mesmos números.
