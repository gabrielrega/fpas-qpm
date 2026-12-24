# Eletricidade e hidrologia

<span class='sub'>Edição 2026-12-22 · independente · EAR até 22/12/2026 · gerada em 2026-12-24 13:08 UTC</span>

> Como estão os reservatórios e quanto a energia elétrica deve pesar no IPCA nos próximos meses?

## Destaques

- Reservatórios do SIN em 61,7% em 22/12/2026: média de 37,3% no mesmo dia dos dez anos anteriores (percentil 100)
- Energia elétrica no IPCA: 2026-12 +0,2%; 2027-01 −0,0%; 2027-02 −0,8%

![Energia armazenada no SIN](grafico-1.png)

## Resultados

**Energia elétrica residencial no IPCA**

| Mês | Variação (%) | Faixa de 90%: de | até | Contribuição (p.p.) | Bandeira |
|---|---|---|---|---|---|
| 2026-12 | 0,16 | -3,84 | 4,15 | 0,01 | verde |
| 2027-01 | -0,02 | -4,02 | 3,98 | -0,00 | verde (hipótese) |
| 2027-02 | -0,76 | -4,76 | 3,24 | -0,03 | verde (hipótese) |

*Peso no IPCA de 4,18%. Cada R$ 1 por 100 kWh de bandeira: 1,40 p.p. na conta. Sem bandeira publicada, a última fica parada.*

**Reservatórios do SIN**

| Data | EAR (%) | Média dos 10 anos (%) | Mínimo (%) | Máximo (%) | Percentil |
|---|---|---|---|---|---|
| 2026-12-22 | 61,7 | 37,3 | 21,2 | 61,4 | 100,0 |

*Mesmo dia do ano nos dez anos anteriores.*

## Avaliação

<span class='selo passa'>passa na avaliação</span> Critério: passa se a regressão com a bandeira tarifária erra menos que a média do mesmo mês na energia elétrica do IPCA, fora da amostra

**Avaliação fora da amostra**

| Previsão | RMSE modelo | RMSE média do mês | p (DM) | Meses |
|---|---|---|---|---|
| Energia elétrica, 1 mês | 2,95 | 3,94 | 0,02 | 131,00 |

*Com a bandeira do mês, que a Aneel publica antes; ICMS e contas de compensação explicam boa parte do erro.*

## Método

Reservatórios: energia armazenada (EAR) do Sistema Interligado Nacional, soma dos subsistemas do
ONS (% da capacidade), comparada ao mesmo dia dos dez anos anteriores.

Energia elétrica residencial no IPCA (SIDRA 1419 e 7060): regressão mensal em dummies de mês (os
reajustes das distribuidoras se concentram em certos meses) e na variação do adicional de bandeira
tarifária, que a Aneel publica antes de cada mês. O bônus de Itaipu derruba a conta num mês e a queda
volta no seguinte. As bandeiras vêm dos dados abertos da Aneel; os
meses de bônus, e a bandeira que ela ainda não publicou, de premissas.toml. Projeção de 3
meses com a última bandeira parada. Avaliação fora da amostra desde 2016 contra a média do mesmo mês
(ADR 0068, que substitui a regressão na hidrologia do ADR 0057).

## Fontes

- **EAR**: ONS, EAR diária por subsistema
- **IPCA 1419 v63**: IBGE SIDRA 1419 (tabela encerrada)
- **IPCA 7060 v63**: IBGE SIDRA 7060
- **IPCA 1419 v66**: IBGE SIDRA 1419 (tabela encerrada)
- **IPCA 7060 v66**: IBGE SIDRA 7060
- **Bandeiras**: Aneel, dados abertos (acionamento das bandeiras), cópia local até 01/12/2026 (download falhou: falha ao baixar https://dadosabertos.aneel.gov.br/dataset/7f43a020-6dc5-44b8-80b4-d97eaa94436c/resource/0591b8f6-fe54-437b-b72b-1aa2efd46e42/download/bandeira-tarifaria-acionamento.csv: <urlopen error [SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1011)>)

## Conjunto de informação

| Série | Último dado | Observações |
|---|---|---|
| ear | 2026-12-22 | 9122 |
| energia | 2026-11-01 | 179 |

*FPAS · satélite eletricidade · só dados públicos.*
