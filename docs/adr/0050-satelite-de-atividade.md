# ADR 0050 — Satélite de atividade de alta frequência

- **Status:** Aceita (implementada na 1.22.0)
- **Data da decisão:** 2026-12-17
- **Origem:** Fase 4 do roadmap (satélite "Atividade de alta frequência"), o último satélite da fase

## Contexto

O IBC-Br de um mês sai perto do dia 15 do segundo mês seguinte. Até lá, o analista vê sinais soltos: vendas de combustíveis, produção de veículos, emplacamentos e a carga de energia. O roadmap previa juntar esses sinais num índice de difusão e num nowcast semanal, como insumo do nowcast do PIB.

## Decisão

- **Indicadores públicos:**
    - vendas de diesel e do ciclo Otto (gasolina C mais 0,7 do etanol hidratado), dos dados abertos da ANP;
    - produção de veículos (Anfavea, SGS 1373) e emplacamentos (Fenabrave, SGS 7384), que saem nos primeiros dias do mês seguinte;
    - carga de energia diária do ONS.
- **Unidade comum:** tudo em variação sobre o mesmo mês do ano anterior, sem ajuste sazonal, com a variação dos dias úteis (feriados nacionais) como controle.
- **Nowcast do IBC-Br sem ajuste** por pontes diretas, uma por horizonte `h` (meses desde o último IBC-Br): `y_t = a + ρ·y_{t−h} + c·du_t + b'x_t`. A estimação vai de 2004 em diante, sem 2020–21. Em cada mês, entra o modelo mais completo cujos indicadores já saíram: diesel e veículos; veículos e emplacamentos; ou só o autorregressivo com os dias úteis.
- **Índice de difusão:** parcela dos cinco indicadores com a média de 3 meses da variação em 12 meses positiva.
- **Carga semanal** como monitor, sem entrar na ponte.
- **Sem tunes e sem ligação com o satélite de PIB.** No teste, completar o IBC-Br dessazonalizado do trimestre com estes indicadores (convertendo a variação anual prevista em nível) não melhorou a variação trimestral em relação ao autorregressivo que o satélite de PIB já usa. Com 1 mês faltando, o RMSE foi de 0,26 p.p. no autorregressivo e 0,25 a 0,32 p.p. com os indicadores; com 2 meses, 0,57 contra 0,71 a 0,81 p.p. O satélite fica como produto próprio: leitura do mês, faixa de erro e difusão.

## Alternativas consideradas

- **Carga de energia na ponte:** piora o nowcast (RMSE a 1 mês de 1,44 com a carga contra 1,34 sem). A carga anda com a temperatura, e não há temperatura pública fácil de cruzar.
- **Ponte em nível dessazonalizado (variação mensal):** é o que o satélite de PIB precisaria. Os indicadores não têm ajuste sazonal oficial, e o ajuste próprio em séries curtas somaria erro. O ganho sobre o autorregressivo não apareceu em nenhuma das versões testadas (em nível, em variação da variação anual, com e sem dias úteis).
- **Mais indicadores (papelão, tráfego de pedágios, cartões):** não têm série pública aberta com histórico, ou são de entidades privadas.

## Consequências

- **Avaliação fora da amostra** (2012 em diante, sem 2020–21, ponte estimada até o último IBC-Br de cada origem). A 1 mês, o RMSE fica em 1,21 p.p. com diesel e veículos, 1,40 com veículos e emplacamentos, 1,57 só com o autorregressivo e 2,28 no passeio aleatório (a última variação divulgada). A 2 meses, 1,39, 1,54, 1,78 e 2,20. Diebold-Mariano dá p < 0,01 contra o passeio em todos.
- **Edição de 15/12/2026:** IBC-Br de novembro em +0,5% sobre novembro de 2025 (veículos e emplacamentos) e do 4º trimestre em −0,1%. Difusão em 100% em novembro, com a carga de energia em +8,4%.
- **O ganho maior vem dos dias úteis, não dos indicadores:** o autorregressivo com dias úteis já erra bem menos que o passeio. Os indicadores tiram mais uns 20% a 25% do erro.
- **Leitura da ANP:** o diesel do mês sai quase junto com o IBC-Br. Na prática, o mês pendente costuma ficar com veículos e emplacamentos.
