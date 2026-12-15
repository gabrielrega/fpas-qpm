# ADR 0027 — Satélite de câmbio: BVAR diário com restrições de sinal, com dados do Yahoo

- **Status:** Aceita (implementada na 1.5.0)
- **Data da decisão:** 2026-12-15
- **Origem:** Fase 1 do roadmap (satélites); liberação do Yahoo Finance pelo responsável pelo projeto

## Contexto

O câmbio é a variável mais volátil da projeção, e a pergunta recorrente é se o real se moveu por risco doméstico ou pelo dólar global. O projeto `brl-decomp` (em R) já reproduzia Evans e Gomez (2026, FMI WP/26/249) com dados abertos, mas parte deles vem do Yahoo Finance (S&P 500, Ibovespa e futuros de commodities), que não é fonte oficial. A regra da consultoria é usar só dados públicos; o responsável liberou o Yahoo para este satélite.

## Decisão

- **Reprodução em Python** dentro do FPAS (`satelites/cambio`), com a mesma especificação do `brl-decomp`: seis variáveis diárias em variação (juro de 10 anos do Tesouro Direto, PTAX, S&P 500, Treasury de 10 anos, Ibovespa e termos de troca por uma cesta de futuros), BVAR com priori Minnesota, 4 defasagens, 1.000 sorteios e seis choques identificados por sinais no impacto (Tabela 1 do paper).
- **Coleta comum:** o Yahoo entra em `fpas.dados.yahoo` (pelo pacote `yfinance`, que obtém os cookies que o Yahoo exige de servidores, com a API direta como reserva) e com cópia local, como as demais fontes.
- **Produto independente:** decomposição da variação do real e do juro de 10 anos no trimestre, em 90 e 365 dias e no ano, com faixas de 90% dos sorteios, e validação externa: os choques de risco global devem andar com o VIX, e os de risco doméstico com o VXEWZ além do VIX.
- **Ponte para o QPM:** (i) câmbio médio do trimestre corrente, com a PTAX observada e um passeio aleatório nos dias que faltam; (ii) juro real neutro do trimestre corrente, igual ao do último trimestre do QPM mais a contribuição do choque de risco doméstico ao juro de 10 anos desde então, como canal do prêmio de risco.

## Alternativas

- **Rodar o `brl-decomp` em R e ler a saída:** duas linguagens e um repositório privado no caminho do FPAS.
- **Trocar o Yahoo por fontes oficiais:** o FRED tem o S&P 500 só nos últimos dez anos e não tem o Ibovespa nem a maioria dos futuros da cesta.
- **Usar a decomposição para projetar o câmbio:** a decomposição explica o passado; a projeção do câmbio continua com o QPM.

## Consequências

- O satélite depende da disponibilidade do Yahoo nos servidores do GitHub; sem ele, usa a cópia local da última coleta e registra isso nas fontes.
- A identificação só por sinais dá um conjunto de modelos: as contribuições são médias de sorteios e podem dividir um mesmo movimento entre choques com sinais parecidos.
- A sugestão do juro neutro é um julgamento estrutural (um para um entre o risco doméstico no juro de 10 anos e o prêmio do QPM) e deve ser lida com a faixa.
