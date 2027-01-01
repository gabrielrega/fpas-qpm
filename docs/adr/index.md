# Decisões (ADR)

Cada decisão de modelagem e de arquitetura fica registrada num ADR (*Architecture Decision Record*): contexto, decisão, alternativas consideradas e consequências. Os ADRs não são editados depois de aceitos; uma decisão nova que muda outra ganha um ADR próprio, que cita o anterior.

Os ADRs de 0001 a 0019 foram escritos retroativamente em 15/12/2026, a partir do código, do CHANGELOG e dos testes em `analises/`. Estão marcados como "a revisar" até a revisão do autor.

| ADR | Decisão | Data | Status |
|---|---|---|---|
| [0001](0001-qpm-canonico-calibrado.md) | QPM canônico de economia aberta, calibrado, em Python, só com dados públicos | 2026-11 | Aceita, a revisar |
| [0002](0002-nuvem-actions-pages-motor-duplicado.md) | Nuvem sem servidor: GitHub Actions, painel estático e motor duplicado em JavaScript | 2026-12-13 | Aceita, a revisar |
| [0003](0003-vintages-imutaveis.md) | Vintages imutáveis, gravadas só quando os dados ou o modelo mudam | 2026-12-13 | Aceita, a revisar |
| [0004](0004-taxas-em-capitalizacao-continua.md) | Taxas em capitalização contínua dentro do modelo | 2026-12-13 | Aceita, a revisar |
| [0005](0005-juro-real-ex-ante-12-meses.md) | Juro real ex ante pela inflação esperada para 12 meses | 2026-12-14 | Aceita, a revisar |
| [0006](0006-meta-percebida.md) | Meta percebida no lugar da meta do CMN | 2026-12-14 | Aceita, a revisar |
| [0007](0007-sem-curto-prazo-automatico.md) | Curto prazo por modelos próprios, sem Focus nem realizado automático | 2026-12-14 | Aceita, a revisar |
| [0008](0008-inflacao-em-dois-blocos.md) | Inflação em dois blocos: núcleo com Phillips e choque de oferta que se dissipa | 2026-12-14 | Aceita, a revisar |
| [0009](0009-inercia-em-12-meses.md) | Inércia do núcleo pela inflação de 12 meses | 2026-12-14 | Aceita, a revisar |
| [0010](0010-cambio-real-fora-da-is.md) | Câmbio real fora da curva IS; IS recalibrada pelo teste | 2026-12-14 | Aceita, a revisar |
| [0011](0011-potencial-flexivel.md) | PIB potencial mais flexível | 2026-12-14 | Substituída em parte pelo 0084 |
| [0012](0012-filtro-univariado.md) | Filtro univariado; desemprego e capacidade fora do filtro | 2026-12-14 | Substituída pelo 0084 |
| [0013](0013-ancoras-pelo-teste-fora-da-amostra.md) | Âncoras revistas pelo teste fora da amostra do IPCA e da Selic | 2026-12-14 | Aceita, a revisar |
| [0014](0014-tunes-exatos-nao-antecipados.md) | Tunes exatos, um choque por equação, não antecipados | 2026-12-13 | Substituída em parte pelo 0031 |
| [0015](0015-satelites-so-sugerem.md) | Satélites só sugerem tunes e replicam as skills | 2026-12-14 | Aceita, a revisar |
| [0016](0016-premissas-externas-so-eua.md) | Premissas externas só dos EUA, por fontes oficiais | 2026-12-14 | Aceita, a revisar |
| [0017](0017-avaliacao-ex-post-em-tres-parcelas.md) | Avaliação ex post em três parcelas, recalculada a cada vintage | 2026-12-14 | Aceita, a revisar |
| [0018](0018-cambio-real-bilateral-e-nominal-por-identidade.md) | Câmbio real bilateral com os EUA; câmbio nominal por identidade | 2026-12-13 | Aceita, a revisar |
| [0019](0019-nucleo-com-pesos-fixos.md) | Núcleo com pesos fixos e dessazonalização própria | 2026-12-14 | Aceita, a revisar |
| [0020](0020-documentacao-como-parte-do-programa.md) | Documentação como parte do programa | 2026-12-15 | Aceita |
| [0021](0021-satelites-como-produtos-independentes.md) | Satélites como produtos independentes, com ponte para o QPM | 2026-12-15 | Aceita |
| [0022](0022-blocos-a-jusante.md) | Blocos a jusante: contas sobre a projeção, sem retroalimentação | 2026-12-15 | Aceita |
| [0023](0023-leque-de-incerteza.md) | Leque de incerteza analítico, com a mesma largura na base e na casa | 2026-12-15 | Aceita |
| [0024](0024-decomposicao-por-choques.md) | Decomposição por choques em grupos, no histórico e na projeção | 2026-12-15 | Aceita |
| [0025](0025-pib-nominal-e-desemprego-a-jusante.md) | PIB nominal pelo deflator ancorado no IPCA e desemprego por Okun ancorado no último dado | 2026-12-15 | Aceita |
| [0026](0026-satelite-copom.md) | Satélite Copom: probit ordenado do ritmo das decisões, calendário pelo Focus | 2026-12-15 | Aceita |
| [0027](0027-satelite-cambio.md) | Satélite de câmbio: BVAR diário com restrições de sinal, com dados do Yahoo | 2026-12-15 | Aceita |
| [0028](0028-pib-segunda-variante-sem-skill.md) | Nowcast do PIB: IMFNow como comparação, horizonte t+1 e fim do espelhamento com a skill | 2026-12-15 | Aceita |
| [0029](0029-satelite-trabalho.md) | Satélite de mercado de trabalho: PNAD dessazonalizada e Novo Caged, sem tunes | 2026-12-15 | Aceita |
| [0030](0030-desemprego-com-o-satelite-de-trabalho.md) | Desemprego a jusante: satélite de trabalho no começo, Okun depois | 2026-12-15 | Aceita |
| [0031](0031-tunes-antecipados.md) | Tunes antecipados, resolvidos junto com as surpresas | 2026-12-15 | Aceita |
| [0032](0032-inflacao-por-grupo-e-demanda-e-oferta.md) | Inflação por grupo e demanda e oferta como blocos a jusante simples | 2026-12-15 | Aceita |
| [0033](0033-desvios-dos-choques-estimados.md) | Desvios dos choques estimados por máxima verossimilhança a posteriori | 2026-12-15 | Aceita |
| [0034](0034-bloco-fiscal-e-credibilidade.md) | Bloco fiscal, credibilidade endógena e Focus 12 meses no filtro | 2026-12-15 | Aceita |
| [0035](0035-satelite-fiscal.md) | Satélite fiscal: primário estrutural e convergência parcial às metas da LDO | 2026-12-15 | Aceita |
| [0036](0036-contas-fiscais-a-jusante.md) | Contas fiscais a jusante: juros e resultado nominal pela taxa implícita histórica | 2026-12-15 | Aceita |
| [0037](0037-spread-de-credito-no-modelo.md) | Spread de crédito no modelo central | 2026-12-15 | Aceita |
| [0038](0038-satelite-de-credito.md) | Satélite de crédito: repasse da Selic ao spread e índice de condições financeiras | 2026-12-15 | Aceita |
| [0039](0039-satelite-de-curva.md) | Satélite de curva: Nelson-Siegel no Tesouro Direto e prêmio de prazo pelo Focus | 2026-12-15 | Aceita |
| [0040](0040-juros-de-mercado-a-jusante.md) | Juros de mercado a jusante: Selic da projeção mais prêmio de prazo que volta à média | 2026-12-15 | Aceita |
| [0041](0041-satelite-de-commodities-e-igps.md) | Satélite de commodities e IGPs: IC-Br e ponte do IGP-M | 2026-12-15 | Aceita |
| [0042](0042-contas-externas.md) | Contas externas: razões ao PIB em dólares paradas, elasticidades só como sensibilidade | 2026-12-15 | Aceita |
| [0043](0043-borda-irregular.md) | Borda irregular: o trimestre em curso entra no filtro | 2026-12-16 | Aceita |
| [0044](0044-cunha-do-focus-persistente.md) | Cunha do Focus 12 meses persistente | 2026-12-16 | Aceita |
| [0045](0045-ancora-do-bc.md) | Âncora do BC: meta efetiva entre a percebida e a do CMN | 2026-12-16 | Aceita |
| [0046](0046-estimacao-conjunta.md) | Estimação conjunta do núcleo, com janela reservada | 2026-12-16 | Aceita |
| [0047](0047-fechamento-da-revisao.md) | Fechamento da revisão geral de 16/12/2026 | 2026-12-16 | Aceita |
| [0048](0048-opcoes-de-projecao-do-cambio.md) | Opções de projeção do câmbio e BEER como tendência | 2026-12-17 | Aceita |
| [0049](0049-satelite-de-safra.md) | Satélite de safra: do LSPA ao valor adicionado da agropecuária | 2026-12-17 | Aceita |
| [0050](0050-satelite-de-atividade.md) | Satélite de atividade de alta frequência | 2026-12-17 | Aceita |
| [0051](0051-satelite-de-hiato.md) | Conjunto de estimativas do hiato | 2026-12-17 | Aceita |
| [0052](0052-satelite-de-recessao.md) | Satélite de risco de recessão | 2026-12-17 | Aceita |
| [0053](0053-satelite-de-economia-global.md) | Satélite de economia global além dos EUA | 2026-12-17 | Aceita |
| [0054](0054-blocos-centrais-da-fase-5.md) | Blocos centrais da Fase 5: testados e mantidos de fora | 2026-12-17 | Substituída em parte pelo 0084 |
| [0055](0055-cenarios-para-clientes.md) | Cenários para clientes | 2026-12-17 | Aceita |
| [0056](0056-bloco-de-petroleo.md) | Bloco de petróleo no QPM | 2026-12-17 | Aceita |
| [0057](0057-satelites-de-energia.md) | Satélites de petróleo, combustíveis e eletricidade | 2026-12-17 | Aceita |
| [0058](0058-energia-a-jusante.md) | Energia a jusante | 2026-12-17 | Aceita |
| [0059](0059-fundamentos-projetados-no-beer.md) | Fundamentos projetados no BEER: só como conferência | 2026-12-23 | Aceita |
| [0060](0060-beer-multilateral.md) | BEER multilateral testado e não adotado | 2026-12-23 | Aceita |
| [0061](0061-combinacao-com-media-simples.md) | Combinação do câmbio continua a média simples | 2026-12-23 | Aceita |
| [0062](0062-risco-pais-no-cambio.md) | Risco-país: EMBI+ testado e fora do satélite | 2026-12-23 | Aceita |
| [0063](0063-beer-no-filtro.md) | BEER no filtro testado e mantido de fora | 2026-12-23 | Aceita |
| [0064](0064-interface-por-telas.md) | Interface por telas: casa, modelo base, satélites por tema e rodada | 2026-12-23 | Aceita |
| [0065](0065-r-menos-g-estimado.md) | r − g estimado: testado e mantido calibrado | 2026-12-23 | Aceita |
| [0066](0066-regra-de-taylor-calibrada.md) | Regra de Taylor: estimada no teste, calibrada no modelo | 2026-12-23 | Aceita |
| [0067](0067-satelites-de-precos-por-grupo.md) | Satélites de preços por grupo do IPCA: alimentos, administrados e serviços | 2026-12-23 | Aceita |
| [0068](0068-bandeiras-e-preco-de-produtor.md) | Bandeiras tarifárias e preço de produtor nos satélites de energia (substitui em parte o 0057) | 2026-12-23 | Aceita |
| [0069](0069-funcao-de-producao-no-hiato.md) | Função de produção no conjunto do hiato | 2026-12-23 | Aceita |
| [0070](0070-modelo-de-fatores-no-nowcast.md) | Modelo de fatores no nowcast do PIB | 2026-12-23 | Aceita |
| [0071](0071-arrecadacao-e-precos-ao-produtor.md) | Arrecadação pela elasticidade ao PIB nominal e IPP por categoria | 2026-12-23 | Aceita |
| [0072](0072-vintages-dos-dados-brutos.md) | Vintages dos dados brutos pelo histórico do git | 2026-12-23 | Aceita |
| [0073](0073-fontes-oficiais-aneel-rtn-ipea.md) | Bandeiras da Aneel, receita do RTN e capital do Ipea (substitui em parte 0068, 0069 e 0071) | 2026-12-23 | Aceita |
| [0074](0074-nowcast-da-china-nao-adotado.md) | Nowcast da China: testado e não adotado | 2026-12-23 | Aceita |
| [0075](0075-edicao-so-com-resultado-novo.md) | Edição de satélite só com resultado novo | 2026-12-23 | Aceita |
| [0076](0076-sugestao-unica-do-nao-nucleo.md) | Sugestão única do não-núcleo, com alimentos e administrados (substitui em parte o 0067) | 2026-12-23 | Aceita |
| [0077](0077-brent-na-borda.md) | Brent na borda irregular com o trimestre em curso (complementa o 0043) | 2026-12-24 | Aceita |
| [0078](0078-versoes-fixas-das-bibliotecas.md) | Versões fixas das bibliotecas | 2026-12-24 | Aceita |
| [0079](0079-dado-conhecido-na-tabela-anual.md) | O dado conhecido substitui a estimativa na tabela anual | 2026-12-24 | Aceita |
| [0080](0080-ptax-do-mes-em-curso.md) | PTAX do mês em curso na borda (complementa o 0043) | 2026-12-24 | Aceita |
| [0081](0081-pib-anual-na-definicao-do-ibge.md) | PIB anual na definição do IBGE | 2026-12-24 | Aceita |
| [0082](0082-cpi-dos-eua-sem-divulgacao.md) | CPI dos EUA de mês sem divulgação | 2026-12-31 | Aceita |
| [0083](0083-hiato-dos-eua-fecha.md) | Hiato dos EUA fecha no horizonte do FOMC | 2027-01-01 | Aceita |
| [0084](0084-potencial-pela-funcao-de-producao.md) | Potencial e hiato pela função de produção | 2027-01-01 | Aceita |
| [0085](0085-desemprego-neutro-da-casa.md) | Desemprego neutro da casa: 5,5%, como tune (complementa o 0084) | 2027-01-01 | Aceita |

## Como escrever um ADR novo

Copie o modelo abaixo para `docs/adr/NNNN-titulo-curto.md`, com o próximo número, e inclua o arquivo nesta tabela e no `nav` do `mkdocs.yml`. Os testes acusam ADR fora do índice ou sem uma das quatro seções.

```markdown
# ADR NNNN — Título da decisão

- **Status:** Proposta | Aceita | Substituída pelo ADR NNNN
- **Data da decisão:** AAAA-MM-DD
- **Origem:** versão, teste em analises/, discussão

## Contexto
## Decisão
## Alternativas
## Consequências
```
