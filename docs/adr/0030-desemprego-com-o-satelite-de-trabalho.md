# ADR 0030 — Desemprego a jusante: satélite de trabalho no começo, Okun depois

- **Status:** Aceita (implementada na 1.6.0); substitui em parte o [ADR 0025](0025-pib-nominal-e-desemprego-a-jusante.md), só na projeção do desemprego
- **Data da decisão:** 2026-12-15
- **Origem:** ligação entre o satélite de mercado de trabalho ([ADR 0029](0029-satelite-trabalho.md)) e o bloco a jusante

## Contexto

O bloco a jusante projetava o desemprego só pela lei de Okun, a partir do último dado da PNAD. O satélite de trabalho, com o emprego formal do Novo Caged, erra bem menos que o passeio aleatório nos primeiros meses (RMSE de 0,28 p.p. em 3 meses e 0,51 em 6, contra 0,48 e 0,93), mas não sabe do hiato projetado pela casa.

## Decisão

- Nos **dois trimestres** seguintes ao último desemprego observado (`blocos.trabalho.N_SATELITE`), inclusive os do histórico do QPM ainda sem PNAD, o bloco usa o satélite: a variação trimestral da desocupação do satélite é somada ao último desemprego da base, porque as duas dessazonalizações diferem um pouco no nível.
- Depois disso, a lei de Okun do modelo continua a partir do hiato do desemprego implícito no fim do trecho do satélite (NAIRU menos o desemprego), com o hiato projetado da base ou da casa.
- A rodada automática lê a última edição do satélite gravada no repositório (`satelites/trabalho/saida/ultima.json`) e guarda o trecho usado nos insumos da vintage (`jusante_insumos.trabalho.satelite` e `satelite_edicao`); o congelamento usa o mesmo trecho, sem rede.

## Alternativas

- **Satélite em todo o horizonte:** ignora o hiato da casa e erra mais do que o Okun depois de um ano.
- **Média ponderada entre satélite e Okun:** os pesos não teriam base empírica ainda; fica para quando houver avaliação ex post do bloco.
- **Usar o nível do satélite sem emenda:** cria um salto entre o último dado da base e o primeiro trimestre projetado.

## Consequências

- Nos dois primeiros trimestres, o desemprego da casa e o da base são iguais (o satélite não depende do hiato).
- Uma edição nova do satélite só entra no bloco na próxima vintage.
