# ADR 0049 — Satélite de safra: do LSPA ao valor adicionado da agropecuária

- **Status:** Aceita (implementada na 1.21.0)
- **Data da decisão:** 2026-12-17
- **Origem:** Fase 4 do roadmap (satélite "Safra e PIB agro")

## Contexto

A agropecuária responde por 5% a 8% do PIB, conforme o trimestre, e varia muito de um ano para outro por causa da safra (de −7% a +15% sobre o mesmo trimestre do ano anterior desde 2008). O QPM não separa a agropecuária, e o bloco a jusante de demanda e oferta a projetava pela média histórica. O IBGE estima todo mês a produção do ano de cada lavoura (LSPA, tabela 6588) e guarda a estimativa de cada mês desde setembro de 2006. Isso permite medir o que se sabia em cada momento.

## Decisão

- **Lavouras em um índice de Laspeyres.** Para 23 lavouras do LSPA, a produção estimada do ano é comparada à do ano anterior (estimativa de dezembro), com o valor da produção do ano anterior na PAM (tabela 5457) como peso. As lavouras com várias safras dividem o valor do grupo pela produção de cada safra.
- **Calendário de colheita fixo** (`satelites.safra.safra_modelo.LAVOURAS`): fração da produção colhida em cada trimestre. A soja cai no 1º e no 2º, o milho de 2ª safra e o café no 2º e no 3º, a cana do 2º ao 4º e o trigo no 3º e no 4º. Assim saem quatro variações trimestrais das lavouras sobre o ano anterior.
- **Ponte para o valor adicionado** (tabela 1620): `va = a + b·lavouras`, por MQO trimestral desde 2008. Com a amostra até 2025, `a` = 0,48 p.p. e `b` = 0,68 (R² de 0,62). O `b` fica abaixo de 1 porque a pecuária e as lavouras fora do LSPA não andam com a safra.
- **Sem tunes no QPM.** O modelo não tem um bloco de agropecuária. Mexer no PIB total por um pedaço dele somaria ao nowcast do PIB, que já lê a atividade do trimestre corrente. O satélite mostra a contribuição da agropecuária ao PIB e alimenta o bloco de demanda e oferta. Nos trimestres ainda não divulgados que a edição cobre, a agropecuária do bloco passa a ser a do satélite, e não a média histórica.
- **Rodada encadeada.** O satélite entra em `qpm.rodada.SATELITES_DA_RODADA`, e a rodada dispara quando ele termina: uma edição nova grava uma vintage nova com o bloco a jusante atualizado.

## Alternativas consideradas

- **Pesos do calendário estimados por regressão** (uma variação por lavoura e trimestre): são mais de 40 coeficientes para 72 trimestres. O calendário fixo é transparente e já explica 62% da variância.
- **Conab no lugar do LSPA:** a Conab só cobre grãos, e o portal dela não tem série histórica das estimativas mês a mês com acesso simples.
- **Tune no PIB (`DLA_GDP`):** ver acima. Fica para quando o modelo tiver a oferta separada.
- **Pecuária pelas pesquisas trimestrais de abate e leite:** melhora pouco a parte de menor variância. Fica para depois.

## Consequências

- **Fora da amostra** (anos de 2010 a 2026, a estimativa do LSPA de cada mês e a ponte estimada até o ano anterior): o RMSE da variação trimestral da agropecuária cai de 7,5 p.p. (média histórica) para 5,7 p.p. com o LSPA de janeiro e 4,7 p.p. com o de novembro. Diebold-Mariano dá p < 0,01 em todos os meses. Na média do ano, o RMSE vai de 4,7 p.p. com o LSPA de janeiro a 3,2 p.p. com o de dezembro, contra 6,0 p.p. da média.
- **Edição de novembro de 2026:** agropecuária de +4,9% em 2026 e −0,4% no 4º trimestre. Soja +5,5%, cana +5,1%, café arábica +28,9% e trigo −34,5%.
- **Horizonte limitado ao ano corrente.** A tabela 6588 não traz o prognóstico do ano seguinte, e o ano seguinte continua pela média histórica.
- **Avaliação que inclui trimestres já divulgados.** A avaliação usa os quatro trimestres de cada ano, inclusive os que já tinham saído no mês da estimativa. É a medida do erro da safra, não do ganho sobre o dado divulgado.
