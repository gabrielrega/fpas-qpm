# Atividade de alta frequência

<span class='sub'>Edição 2026-12-15 · independente · dados até 2026-12-15 · gerada em 2026-12-17 13:59 UTC</span>

> O que os dados mensais e diários que saem antes do IBC-Br dizem da atividade?

## Destaques

- IBC-Br de 2026-11: +0,5% sobre o ano anterior (veículos e emplacamentos)
- IBC-Br do 2026Q4: −0,1% sobre o mesmo trimestre do ano anterior
- Difusão de 100% em 11/2026; carga de energia +8,4% na semana de 13/12

![IBC-Br e nowcast](grafico-1.png)

![Carga de energia semanal](grafico-2.png)

*Média de 4 semanas. A carga anda com a temperatura.*

## Resultados

**Nowcast do IBC-Br**

| Mês | Modelo | IBC-Br (%) | Faixa de 90%: de | até |
|---|---|---|---|---|
| 2026-11 | veículos e emplacamentos | 0,52 | -1,77 | 2,80 |
| 2026-12 | autorregressivo | -0,13 | -3,42 | 3,16 |

*Variação sobre o mesmo mês do ano anterior, sem ajuste sazonal. Último IBC-Br divulgado: 10/2026 (−0,7%). Faixa pelo desvio do resíduo da ponte.*

**Indicadores**

| Indicador | 06/2026 | 07/2026 | 08/2026 | 09/2026 | 10/2026 | 11/2026 |
|---|---|---|---|---|---|---|
| IBC-Br sem ajuste | 2,6 | 1,2 | 1,0 | 0,0 | -0,7 | – |
| Vendas de diesel (ANP) | 1,7 | -0,3 | 1,9 | -2,3 | -0,5 | – |
| Gasolina C e etanol hidratado (ANP) | 6,0 | 4,6 | 5,3 | 2,4 | 4,0 | – |
| Produção de veículos (Anfavea) | 17,3 | 5,9 | 9,4 | 10,2 | 2,7 | 4,8 |
| Emplacamentos (Fenabrave) | 33,8 | 17,0 | 23,7 | 21,2 | 6,9 | 20,7 |
| Carga de energia (ONS) | 1,0 | 2,7 | 7,3 | 5,9 | 6,6 | 9,3 |
| Dias úteis | 5,0 | 0,0 | 0,0 | -4,5 | -8,7 | 0,0 |

*Variação sobre o mesmo mês do ano anterior, %.*

**Índice de difusão**

| Mês | Indicadores em alta (%) |
|---|---|
| 12/2025 | 80 |
| 01/2026 | 80 |
| 02/2026 | 60 |
| 03/2026 | 80 |
| 04/2026 | 80 |
| 05/2026 | 100 |
| 06/2026 | 100 |
| 07/2026 | 80 |
| 08/2026 | 100 |
| 09/2026 | 80 |
| 10/2026 | 80 |
| 11/2026 | 100 |

*Parcela dos indicadores (diesel, ciclo Otto, veículos, emplacamentos e carga) com a média de 3 meses da variação em 12 meses positiva.*

## Avaliação

<span class='selo passa'>passa na avaliação</span> Critério: passa se a ponte com diesel e veículos erra menos que o passeio aleatório (a última variação divulgada do IBC-Br) a 1 e a 2 meses, fora da amostra

**Avaliação fora da amostra**

| Horizonte | Modelo | RMSE | RMSE passeio | p (DM) | Meses |
|---|---|---|---|---|---|
| 1 mês | diesel e veículos | 1,21 | 2,28 | 0,00 | 155,00 |
| 1 mês | veículos e emplacamentos | 1,40 | 2,28 | 0,00 | 155,00 |
| 1 mês | autorregressivo | 1,57 | 2,28 | 0,00 | 155,00 |
| 2 meses | diesel e veículos | 1,39 | 2,20 | 0,00 | 154,00 |
| 2 meses | veículos e emplacamentos | 1,54 | 2,20 | 0,00 | 154,00 |
| 2 meses | autorregressivo | 1,78 | 2,20 | 0,00 | 154,00 |

*Meses de 2012 em diante, sem 2020–21, ponte estimada até o último IBC-Br de cada origem. Os indicadores usam as séries de hoje (pouco revistas).*

## Método

Indicadores que saem antes do IBC-Br: vendas de diesel e de gasolina C mais etanol hidratado (ANP,
dados abertos), produção de veículos (Anfavea) e emplacamentos (Fenabrave), pelo SGS, e a carga
de energia diária do ONS. Tudo em variação sobre o mesmo mês do ano anterior, sem ajuste sazonal,
com a variação dos dias úteis (feriados nacionais) como controle.

Nowcast do IBC-Br sem ajuste (variação sobre o mesmo mês do ano anterior) por pontes diretas, uma
por horizonte h (meses desde o último IBC-Br): y_t = a + ρ·y_{t−h} + c·dias úteis + b'x_t, por MQO
desde 2004 sem 2020–21. Em cada mês, usa o modelo mais completo cujos indicadores já saíram: diesel
e veículos; veículos e emplacamentos; ou só o autorregressivo.

Índice de difusão: parcela dos cinco indicadores com a média de 3 meses da variação em 12 meses
positiva. A carga de energia é um monitor: anda com a temperatura e não melhora a ponte.

## Fontes

- **IBC-Br sem ajuste**: BCB SGS 24363
- **Produção de veículos (Anfavea)**: BCB SGS 1373
- **Emplacamentos (Fenabrave)**: BCB SGS 7384
- **Vendas de diesel (ANP)**: ANP, vendas das distribuidoras, cópia local até 01/10/2026 (download falhou: falha ao baixar https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/vdpb/vendas-derivados-petroleo-e-etanol/vendas-combustiveis-m3-1990-2025.csv: <urlopen error [Errno 101] Network is unreachable>)
- **Gasolina C e etanol hidratado (ANP)**: ANP, vendas das distribuidoras, cópia local até 01/10/2026 (download falhou: falha ao baixar https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/vdpb/vendas-derivados-petroleo-e-etanol/vendas-combustiveis-m3-1990-2025.csv: <urlopen error [Errno 101] Network is unreachable>)
- **Carga de energia (ONS)**: ONS, carga de energia diária

## Conjunto de informação

| Série | Último dado | Observações |
|---|---|---|
| ibc | 2026-10-01 | 286 |
| diesel | 2026-10-01 | 442 |
| otto | 2026-10-01 | 442 |
| veiculos | 2026-11-01 | 299 |
| emplacamentos | 2026-11-01 | 299 |
| carga_diaria | 2026-12-15 | 9115 |

*FPAS · satélite atividade · só dados públicos.*
