# ADR 0068 — Bandeiras tarifárias e preço de produtor nos satélites de energia

- **Status:** Aceita (implementada na 1.29.0)
- **Data da decisão:** 2026-12-23
- **Origem:** itens 7.16 e 7.17 do roadmap
- **Substitui em parte:** [ADR 0057](0057-satelites-de-energia.md), na regressão da energia elétrica

## Contexto

O [ADR 0057](0057-satelites-de-energia.md) deixou três pendências. A regressão da energia elétrica na hidrologia não batia a média do mês. As bandeiras da Aneel e a defasagem dos combustíveis contra a paridade ficaram sem fonte.

## Decisão

- **Eletricidade:** a energia elétrica no IPCA passa a depender do mês do ano e da variação do adicional de bandeira, que a Aneel publica antes do mês. O bônus de Itaipu derruba a conta num mês, e a queda volta no seguinte. Bandeiras desde 2015 e meses de bônus digitados em `satelites/eletricidade/premissas.toml`. Os reservatórios ficam como contexto.
- **Combustíveis, mês em curso:** gasolina e diesel pelo preço semanal de produtor da ANP, na média do mês e no carrego do mês anterior. Os meses seguintes continuam pelo Brent.
- **Combustíveis, defasagem:** preço de produtor, sem tributo federal e com a subvenção, contra a paridade de importação que a própria ANP publica. Tributos e subvenções desde 2024 digitados em `satelites/combustiveis/premissas.toml`. É só acompanhamento.

## Resultados

Previsão de 1 mês fora da amostra, RMSE em p.p.:

| Item | Modelo | Referência | p (DM) | Meses |
|---|---|---|---|---|
| Energia elétrica | 3,13 | 3,94 (média do mês) | 0,06 | 131 |
| Gasolina | 2,34 | 3,04 (Brent) | 0,10 | 110 |
| Diesel | 2,23 | 3,06 (Brent) | 0,00 | 110 |

- **Energia elétrica:** parte do ganho vem da devolução do bônus. Com a mesma devolução, a média do mês erra 3,37, e a diferença para o modelo deixa de ser significativa (p = 0,17).
- **Combustíveis:** a comparação supõe o mês inteiro de preços da ANP. No começo do mês, com uma ou duas semanas, o erro é maior: 2,4 na gasolina e entre 2,4 e 2,6 no diesel.

## Alternativas consideradas

- **Defasagem contra a paridade como previsor:** não melhorou a previsão do IPCA.
- **Bandeiras pelos dados abertos da Aneel:** o portal continua inacessível no ambiente de trabalho. São doze números por ano, conferidos nos comunicados da agência.
- **Frete e prêmio próprios para a paridade:** a ANP já publica a paridade por porto.

## Consequências

- **Manutenção mensal:** a bandeira precisa ser digitada no fim de cada mês, e a tabela de tributos, a cada decreto ou portaria. Sem isso, a última bandeira fica parada, e a tabela do painel a marca como hipótese.
- **Diesel em 2026:** a subvenção é grande perto da defasagem. Ela muda de sinal conforme se conta a subvenção ou não; os valores de tributo e subvenção são aproximados.
- **Quebra no preço do diesel:** de abril a agosto de 2026, o preço de produtor da ANP alterna entre cerca de R$ 5,3 e R$ 3,8, o que sugere semanas informadas sem o desconto da subvenção. Somar a subvenção nessas semanas a conta duas vezes: a defasagem do diesel no período não é confiável. Desde meados de agosto a série é estável.
- Os dois módulos alimentam o satélite de administrados ([ADR 0067](0067-satelites-de-precos-por-grupo.md)).
