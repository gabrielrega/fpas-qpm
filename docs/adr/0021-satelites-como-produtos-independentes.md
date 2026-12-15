# ADR 0021 — Satélites como produtos independentes, com ponte para o QPM

- **Status:** Aceita (implementada na 1.2.0)
- **Data da decisão:** 2026-12-15
- **Origem:** revisão do roadmap dos satélites

## Contexto

Os três satélites atuais (IPCA, PIB e EUA) existem em função do QPM: produzem sugestões de tune, não têm relatório próprio, cada um tem um quadro escrito à mão em `site/app.js` e todos repetem a própria camada de coleta. O plano novo traz cerca de quinze satélites em sete temas, muitos com valor próprio para a consultoria (um boletim de IPCA, uma nota de câmbio, um boletim de energia) mesmo sem o QPM. Manter cada um como peça solta não escala.

## Decisão

Todo satélite segue um contrato comum ([ADR 0015](0015-satelites-so-sugerem.md) continua valendo: nada entra sozinho na base):

- **três modos de uso** com o mesmo código: independente (relatório e página próprios), ponte para o QPM (sugestões de tune) e condicionado à casa (refeito com as premissas da rodada vigente);
- **ficha** (`ficha.toml`) com pergunta, variáveis, unidades, frequência, horizonte, fontes, agenda, critério de avaliação, skill espelhada e mapeamento para o QPM; a interface e a documentação são geradas da ficha;
- **separação** entre `modelo.py` (contas puras), `rodar.py` (linha de comando com `--modo`, `--casa`, `--saida`, `--forcar`) e `ponte.py` (tradução para tunes);
- **camada comum** (`fpas/`) de dados (com vintages dos dados brutos), avaliação fora da amostra e relatório;
- **registro de uso:** a edição do satélite fica gravada no motivo do tune, e a avaliação ex post mede o efeito de cada satélite na projeção da casa.

## Alternativas

- **Manter o desenho atual** (satélite como apêndice do QPM): barato agora, mas cada satélite novo exige código à mão no painel e repete a coleta; não serve como produto.
- **Satélites como repositórios separados**: independência máxima, mas perde o painel comum, a avaliação ex post integrada e a coleta compartilhada.
- **Integrar os modelos de curto prazo ao QPM**: o modelo cresce e perde transparência ([ADR 0015](0015-satelites-so-sugerem.md)).

## Consequências

- Fase 0 do roadmap: refatorar os três satélites atuais antes de criar novos.
- `qpm/dados.py` vira cliente da camada comum; a mudança precisa manter a assinatura das vintages (dados iguais, código do modelo igual) para não gerar vintage sem motivo.
- O modo condicionado cria uma dependência no sentido inverso (satélite lê a casa); a ficha declara quais variáveis da casa cada satélite usa, para evitar circularidade (um satélite condicionado não sugere tune na variável que recebeu da casa).
- As skills espelhadas (`ipca-mensal`, `nowcast-pib-trimestral`) precisam acompanhar a separação entre modelo e coleta.
