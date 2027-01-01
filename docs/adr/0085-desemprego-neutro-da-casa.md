# ADR 0085 — Desemprego neutro da casa: 5,5%, como tune

- **Status:** Aceita (implementada na 1.41.0)
- **Data da decisão:** 2027-01-01
- **Origem:** tese do Gabriel: o desemprego neutro caiu de forma estrutural. Complementa o [ADR 0084](0084-potencial-pela-funcao-de-producao.md)

## Contexto

Desde o ADR 0084, o desemprego neutro é estimado no filtro: 6,6% no 2026T3, com desvio de 0,8 p.p., contra 5,3% observados. Ele quase não caiu desde 2022, e é ele que dá o hiato de +1,5%. A tese da casa é que a queda do desemprego é em boa parte estrutural.

## Decisão

- **Desemprego neutro da casa: 5,5%** a partir do primeiro trimestre da projeção. Fica a 1,4 desvio da estimativa do modelo.
- **Entra como tune** de `UNR_BAR`, pelo choque `SHK_UNR_BAR`, com o motivo escrito em cada rodada. O modelo base segue com a estimativa dele, e a diferença entre os dois aparece na rodada.
- Como passeio aleatório, um tune em um trimestre vale para os seguintes.

Com os tunes da rodada 2027-01-4 sobre a vintage 2027-01-01-3:

| | Sem o tune | Neutro em 5,5% |
|---|---|---|
| Hiato no 2026T4 | +1,2% | +0,5% |
| PIB 2027 / 2028 | 0,8% / 1,7% | 0,8% / 1,9% |
| IPCA 2028 | 3,0% | 2,8% |
| Selic no fim de 2028 | 11,1% | 10,7% |

## Alternativas consideradas

- **Impor 5,5% dentro do filtro:** daria o mesmo PIB, com IPCA de 3,1% e Selic de 11,0% em 2028, porque o filtro reinterpreta o passado e sobe o juro neutro. Mas levaria um julgamento para o modelo base, que deve ficar sem ele.
- **Desvio maior do desemprego neutro na estimação:** os dados pedem 0,25 p.p. por trimestre; aumentar à mão mudaria o histórico inteiro.
- **6,0% ou 5,0%:** PIB de 2028 de 1,8% e 1,9%. A conclusão não depende do número exato.

## Consequências

- O tune só age bem com o PIB do trimestre também fixado (`DLA_GDP`): aí o potencial maior reduz o hiato. Sem isso, ele eleva o PIB no mesmo trimestre.
- No histórico, o painel segue mostrando o hiato do modelo (+1,5% no 2026T3); o da casa começa na projeção.
- O PIB de 2028 segue limitado pelo potencial: o desemprego neutro explica só 0,2 p.p.
- Rever o número quando houver medida própria do desemprego neutro (ver `ROADMAP.md`).
