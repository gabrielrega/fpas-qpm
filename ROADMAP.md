# Roadmap: satélites e blocos do modelo

O FPAS cresce em três frentes:

- **Satélites.** Modelos próprios que funcionam sozinhos, como produtos independentes, e podem alimentar o QPM. Sempre como sugestão, nunca entrando sozinhos na base.
- **Blocos centrais.** Equações novas dentro do QPM. Mudam a solução, o filtro e a projeção.
- **Blocos a jusante.** Contas feitas a partir da projeção do QPM, sem voltar para ela: PIB nominal, contas fiscais, desemprego, demanda de energia, conversões para as definições do mercado.

Valem as regras do `CLAUDE.md`: só dados públicos (preços e quantidades de energia só de fontes públicas, como ANP, ONS, Aneel e EIA, sem informação interna de empresa), nada de preencher a projeção com Focus ou dados realizados, mudanças de modelo testadas antes num branch `lab/*` e documentação no mesmo commit.

Revisto em 15/12/2026 (energia movida para a Fase 6; Fase 0 feita na 1.2.0) e em 17/12/2026 (Fases 4 a 6 concluídas; Fase 7 planejada, com o câmbio primeiro). As decisões de arquitetura deste plano estão nos ADRs [0021](https://gabrielrega.github.io/fpas-qpm/docs/adr/0021-satelites-como-produtos-independentes/) (contrato de satélite) e [0022](https://gabrielrega.github.io/fpas-qpm/docs/adr/0022-blocos-a-jusante/) (blocos a jusante), aceitas.

## Onde estamos

| Satélite | O que faz | Frequência | Avaliação | Skill |
|---|---|---|---|---|
| IPCA bottom-up (`satelites/ipca`) | IPCA mensal por grupo até dez do ano seguinte; sugere IPCA cheio e núcleo para 2 trimestres | mensal | pseudo-OOS contra sazonal ingênuo, modelo direto e Focus | `ipca-mensal` |
| Nowcast do PIB (`satelites/pib`) | PIB do trimestre corrente por bridge equations | a cada indicador | pseudo-OOS por meses de informação, DM contra AR(1) | `nowcast-pib-trimestral` |
| Mercado de trabalho (`satelites/trabalho`) | desocupação, ocupação e massa salarial em 12 meses, com o Novo Caged | mensal | pseudo-OOS contra passeio aleatório e modelo sem Caged | — |
| Câmbio (`satelites/cambio`) | decomposição diária do real em choques globais e domésticos (BVAR com sinais) | diária | validação externa com VIX e VXEWZ | — |
| Copom (`satelites/copom`) | probabilidades das próximas decisões e Selic média de 4 trimestres, por probit ordenado do ritmo | semanal e a cada reunião | pseudo-OOS contra repetir a última decisão, manutenção e Focus | — |
| Fiscal (`satelites/fiscal`) | primário estrutural, impulso e trajetória do primário com convergência parcial às metas da LDO; dívida bruta por r − g | mensal | premissa (LDO), com a inércia com ciclo avaliada fora da amostra | — |
| Premissas externas, EUA (`satelites/externo`) | fed funds, CPI e hiato dos EUA pelo FOMC e pelo CBO, 12 trimestres | a cada reunião com projeções | premissa oficial | — |

Desde a 1.2.0, os três seguem o contrato comum (ficha, edição padrão, relatório próprio, página gerada no painel); o de IPCA tem também o modo condicionado ao câmbio da casa. Na 1.3.0, a projeção ganhou leque de incerteza e decomposição por choques (blocos centrais da Fase 1).

## Fase 0 — Fundação: o contrato de satélite

**Feita na 1.2.0.** As vintages completas dos dados brutos vieram na 1.30.0, pelo histórico do git (ADR 0072).

Pré-requisito de tudo o que vem depois. Transforma cada satélite num produto que se usa sozinho ([ADR 0021](https://gabrielrega.github.io/fpas-qpm/docs/adr/0021-satelites-como-produtos-independentes/)).

**Três modos de uso, mesmo código:**

| Modo | Para quê | Entrada | Saída |
|---|---|---|---|
| Independente | O satélite como produto: relatório mensal de IPCA, nota de câmbio, boletim de energia | só dados públicos | relatório próprio (Markdown, CSV e gráfico, no Padrão Macro) e página própria no painel |
| Ponte para o QPM | Insumo da projeção da casa | a edição do satélite | sugestões de tune, com banda e avaliação |
| Condicionado à casa | Coerência: o satélite refeito com as premissas da casa (por exemplo, IPCA com o câmbio e a Selic da rodada vigente) | edição + `rodadas/<vigente>.resultado.json` | mesma saída, marcada como condicionada |

**O que cada satélite passa a ter:**

- **Ficha** (`satelites/<nome>/ficha.toml`): nome, pergunta, variáveis com unidade e frequência, horizonte, fontes, agenda, critério de avaliação, skill espelhada e mapeamento para as variáveis do QPM. A interface e a documentação leem a ficha; nada fica escrito à mão no `app.js`.
- **Separação em três arquivos:** `modelo.py` (contas puras, sem rede nem disco), `rodar.py` (linha de comando com `--modo`, `--casa`, `--saida`, `--forcar`) e `ponte.py` (tradução para tunes do QPM; opcional).
- **Camada comum de dados** (`fpas/dados`): coleta de SGS, SIDRA, Olinda, FRED e das fontes novas, com novas tentativas, cópia local e registro da fonte efetiva. Sai de `qpm/dados.py` e das cópias de cada satélite. Guarda as vintages dos dados brutos, para que a avaliação possa ser feita em tempo real (com os dados como eram em cada data).
- **Avaliação padrão** (`fpas/avaliacao`): pseudo-OOS com RMSE, viés e Diebold-Mariano contra referências simples (sazonal ingênuo, AR, passeio aleatório, Focus quando houver), por horizonte e com e sem a COVID. Resultado no mesmo formato para todos.
- **Relatório padrão** (`fpas/relatorio`): página do satélite com última edição, histórico de edições, avaliação e fontes, gerada da ficha e da saída.
- **Registro de uso:** o motivo do tune grava o satélite e a edição. A avaliação ex post passa a separar o erro das sugestões aplicadas e mostra, por satélite, se usá-lo melhorou a projeção da casa.

**Pronto quando:** os três satélites atuais rodam nos três modos, com ficha, página própria no painel gerada sem código específico, relatório independente e avaliação no formato padrão.

## Catálogo de satélites

Quinze satélites novos em sete temas, além dos três atuais. A coluna **Fase** dá a ordem de execução; **QPM** diz a quais variáveis do modelo o satélite liga (— quando é só produto independente ou serve de insumo para outro satélite ou bloco).

### Preços e salários

| Satélite | Pergunta | Método | Dados públicos | QPM | Fase |
|---|---|---|---|---|---|
| Administrados desagregados (módulo do IPCA) | Quanto sobem energia elétrica, combustíveis, saúde e transporte? | Feito na 1.29.0 (ADR 0067): soma de dez itens, com bandeira da Aneel e preço de produtor da ANP; desde a 1.33.0, a sugestão inclui alimentos (ADR 0076) | Aneel (bandeiras, reajustes), ANP, ANS, IBGE | `DLA_CPIN` | 2 |
| Alimentos (módulo do IPCA) | Para onde vai a alimentação no domicílio? | Feito na 1.29.0 (ADR 0067): repasse do IC-Br agro em reais; o LSPA não ajudou | IC-Br agro (BCB), Banco Mundial, NOAA (ENSO) | `DLA_CPIN` | 2 |
| Serviços e salários | Quanto da inflação de serviços vem do mercado de trabalho? | Feito na 1.29.0 (ADR 0067): curva de Phillips combinada com o satélite de IPCA; o rendimento da PNAD não ajudou | PNAD (rendimento), Caged, IPCA serviços | `DLA_CPIX` | 2 |
| IGPs e atacado | Para onde vão IGP-M e IPA, que indexam aluguéis e contratos? | Feito na 1.13.0 (`satelites/igp`, com commodities): ponte do IGP-M com o IC-Br em reais e o IPCA; IPP do IBGE por categoria no lugar do IPA por estágio na 1.30.0 (ADR 0071) | BCB SGS (IGP-M, IPA), IC-Br, PTAX | — | 4 |

### Atividade e mercado de trabalho

| Satélite | Pergunta | Método | Dados públicos | QPM | Fase |
|---|---|---|---|---|---|
| Nowcast do PIB, 2ª variante (módulo do PIB) | O nowcast melhora com fatores e com o trimestre seguinte? | Feito na 1.5.0: IMFNow como comparação e horizonte t+1; modelo de fatores próprio na 1.30.0 (ADR 0070) | os do nowcast atual mais os do IMFNow | `DLA_GDP` | 1 |
| Mercado de trabalho | Para onde vão desemprego, ocupação e massa salarial? | Feito na 1.5.0: projeção mensal da PNAD com o Novo Caged (seguro-desemprego fica para outra coleta) | PNAD Contínua, Caged, MTE | — (insumo do bloco a jusante de trabalho) | 1 |
| Safra e PIB agro | Quanto o agro soma ao PIB do ano? | Feito na 1.21.0 (ADR 0049): LSPA com pesos da PAM e calendário de colheita, ponte para o valor adicionado; sem tunes, alimenta a agropecuária do bloco de demanda e oferta. Conab e pecuária ficam para depois | IBGE LSPA, PAM e contas trimestrais | — (insumo do bloco a jusante de demanda e oferta) | 4 |
| Atividade de alta frequência | O que os dados diários e semanais dizem antes do IBC-Br? | Feito na 1.22.0 (ADR 0050): nowcast mensal do IBC-Br por pontes com diesel, veículos e dias úteis, índice de difusão e carga semanal; não melhorou o nowcast do PIB e ficou fora dele | ONS (carga de energia), ANP (vendas de combustíveis), Anfavea e Fenabrave (SGS) | — | 4 |

### Monetário e financeiro

| Satélite | Pergunta | Método | Dados públicos | QPM | Fase |
|---|---|---|---|---|---|
| Copom | O que o Copom faz nas próximas reuniões? | Feito na 1.4.0: probit ordenado da mudança de ritmo das decisões, com expectativas, juro real e atividade; Focus só como referência | Atas e decisões (BCB), Focus, ETTJ (Anbima) | `RS` | 1 |
| Curva de juros | Quanto da curva é expectativa de Selic e quanto é prêmio? | Feito na 1.12.0: Nelson-Siegel no Tesouro Direto e prêmio de prazo pelo Focus (o dinâmico não bateu o passeio aleatório) | Tesouro Direto | — (insumo de juros de mercado) | 4 |
| Crédito e condições financeiras | As condições financeiras estão apertando além da Selic? | Feito na 1.11.0: ICF com spread, inadimplência, concessões e crédito/PIB (sem bolsa: Ibovespa fora do SGS); spread pelo repasse da Selic | BCB (crédito) | `SPR` | 4 |

### Setor externo e câmbio

| Satélite | Pergunta | Método | Dados públicos | QPM | Fase |
|---|---|---|---|---|---|
| Câmbio | O real se moveu por risco doméstico ou pelo dólar global? Que trajetória projetar? | Feito na 1.5.0: BVAR diário de decomposição (Evans e Gomez, FMI, 2026) em Python; na 1.20.0, opções de projeção (passeio, a termo, BEER, combinação) e BEER como tendência (ADR 0048). Fase 7A concluída na 1.26.0 (ADRs 0059 a 0063): modo condicionado como conferência; as demais variantes não melhoraram a projeção | PTAX, juros e demais séries públicas do modelo; Funcex, posição de investimento internacional, PNAD | `S`, `PREM`, `L_Z_BAR` | 1 |
| Commodities e termos de troca | Para onde vão os preços das exportações brasileiras? | Parte feita na 1.13.0 (`satelites/igp`): IC-Br em reais e em dólares, passeio aleatório nos preços; curvas do Banco Mundial e da EIA e termos de troca ficam para depois | Banco Mundial (Pink Sheet e Outlook), IC-Br, Ipeadata (termos de troca) | — (insumo de câmbio, alimentos e energia) | 4 |
| Contas externas | Para onde vão conta corrente e investimento direto? | Feito na 1.14.0: razões ao PIB em dólares paradas, elasticidades a atividade, câmbio e commodities só como sensibilidade (pioraram a projeção) | BCB (balanço de pagamentos) | — (insumo do bloco a jusante externo) | 4 |
| Economia global além dos EUA | Como estão China e área do euro? | Feito na 1.23.0 (`satelites/mundo`, ADR 0053): WEO do FMI e dados recentes da área do euro e, na 1.31.0, da China (OCDE); nowcast da China testado e não adotado (ADR 0074) | FMI (WEO), FRED | futuro bloco global | 5 |

### Fiscal

| Satélite | Pergunta | Método | Dados públicos | QPM | Fase |
|---|---|---|---|---|---|
| Fiscal | Qual é o impulso fiscal e para onde vai a dívida? | Primário estrutural, impulso fiscal, regras do arcabouço e trajetória da dívida; cenários da IFI e metas da LDO como referência; Prisma Fiscal só para comparar | Tesouro (RTN), BCB (NFSP, DBGG), IFI, LDO | `L_GDP_GAP`, `PREM` | 3 |

### Energia

| Satélite | Pergunta | Método | Dados públicos | QPM | Fase |
|---|---|---|---|---|---|
| Petróleo | Qual trajetória de Brent usar? | Feito na 1.25.0 (ADR 0057): STEO da EIA com cenários pela volatilidade histórica | EIA (STEO e Brent spot) | `L_POIL` (bloco de petróleo) | 6 |
| Combustíveis no Brasil | Quanto do Brent e do câmbio chega à gasolina, ao diesel e ao GLP? | Feito na 1.25.0 (ADR 0057): repasse do Brent em reais aos itens do IPCA no regime atual da Petrobras; defasagem contra a paridade de importação e mês em curso pelo preço de produtor na 1.29.0 (ADR 0068) | IBGE (IPCA por item), EIA, PTAX | — (energia a jusante; o QPM usa o bloco de petróleo) | 6 |
| Eletricidade e hidrologia | Que bandeira vem e quanto ela pesa no IPCA? | Feito na 1.25.0 (ADR 0057): reservatórios do SIN e energia elétrica no IPCA por mês e variação da EAR; bandeiras da Aneel no lugar da EAR na 1.29.0 (ADR 0068), com erro menor que a média do mês | ONS, IBGE | — | 6 |

### Hiato, oferta e riscos

| Satélite | Pergunta | Método | Dados públicos | QPM | Fase |
|---|---|---|---|---|---|
| Conjunto de estimativas do hiato | O hiato do filtro está coerente com outras medidas? | Feito na 1.23.0 (ADR 0051): QPM, multivariado, HP, NUCI e desemprego como faixa, com revisão e teste na previsão do núcleo; função de produção na 1.30.0 (ADR 0069) | IBGE, BCB (NUCI) | conferência de `L_GDP_GAP` | 5 |
| Risco de recessão | Qual a chance de recessão em 4 trimestres? | Feito na 1.23.0 (ADR 0052): logits com PIB e confiança do consumidor, Brier fora da amostra; a curva de juros não ajudou | BCB, Codace | — | 5 |

## Blocos centrais

Mudanças dentro do QPM. Cada uma passa por `lab/*`, teste fora da amostra e ADR.

| Bloco | O que muda no modelo | Por que | Depende de | Fase |
|---|---|---|---|---|
| Leque de incerteza | Feito na 1.3.0: covariância analítica do erro de projeção (estado inicial do filtro + choques), faixas por variável na base e na casa, cobertura na avaliação ex post | A projeção da casa hoje é um ponto, sem a incerteza que o próprio modelo já estima | — | 1 |
| Decomposição por choques | Feito na 1.3.0: contribuição de cada grupo de choques para o histórico e para o desvio da casa em relação à base | Contar a história da projeção ("a Selic está alta por causa de quê?") | — | 1 |
| Choques antecipados | Feito na 1.7.0: tunes conhecidos pelos agentes desde o início da projeção, resolvidos junto com as surpresas | Hoje toda imposição entra como surpresa, o que subestima o efeito pelas expectativas | — | 2 |
| Energia | Feito na 1.25.0 (ADR 0056): Brent no modelo e variação real do Brent em reais no não-núcleo, calibrada pelos repasses item a item; termos de troca ficaram de fora (sem significância no BEER) | O choque de petróleo é o mais relevante para a casa e hoje só entra como tune | satélites de petróleo, combustíveis e commodities | 6 |
| Fiscal | Feito na 1.10.0: primário estrutural, impulso fiscal na IS, dívida bruta por r − g e prêmio ligado à dívida e ao primário | A política fiscal só entrava por julgamento | satélite fiscal (para os tunes do primário) | 3 |
| Expectativas e credibilidade | Feito na 1.10.0: Focus 12 meses observado no filtro; meta percebida empurrada pela inflação acima dela | A meta percebida era exógena e quase não voltava a 3% | — | 3 |
| Condições financeiras | Feito na 1.11.0: spread de crédito observado, ligado ao juro real e nas condições monetárias da IS | A transmissão da Selic varia com o ciclo de crédito | satélite de crédito | 4 |
| Mercado de trabalho no filtro | Feito na 1.40.0, com a função de produção (ADR 0084). Sozinho, testado na 1.24.0, piorava o PIB (ADR 0054). Plano original: volta do bloco de Okun e NUCI ao filtro, com dados melhores ou peso calibrado | Hiato mais estável na ponta ([ADR 0012](https://gabrielrega.github.io/fpas-qpm/docs/adr/0012-filtro-univariado/)) | conjunto de estimativas do hiato | 5 |
| Estimação das variâncias | Feito na 1.9.0 (antecipado da Fase 5): máxima verossimilhança a posteriori dos desvios dos choques, com a calibração como priori; cobertura do leque perto do nominal | A divisão entre tendência e hiato era calibrada à mão | leque de incerteza | 5 |
| Revisão geral de 16/12/2026 | Feito nas 1.15.0–1.19.0: borda irregular, cunha do Focus persistente, meta efetiva do BC, estimação conjunta com janela reservada, rodada encadeada nos satélites e motivo da vintage (ADRs 0043–0047) | O núcleo ficou para trás enquanto os satélites cresciam | — | — |
| Primário de equilíbrio | Testado na 1.24.0 e mantido (ADR 0054): `prim_ss` mais baixo prevê melhor o primário, mas a dívida da base deixa de estabilizar com o r − g do modelo. Rever `prim_ss` (3,6% do PIB): a base embute um ajuste fiscal que ninguém projeta; até lá, tunes de `PRIM_T` pelo satélite fiscal ([ADR 0047](https://gabrielrega.github.io/fpas-qpm/docs/adr/0047-fechamento-da-revisao/)) | Coerência da base com o cenário fiscal | satélite fiscal | 5 |
| Juro neutro e prêmio | Testado na 1.24.0 (ADR 0054): prêmio mais alto só reduz o viés de 2023–26 de −3,1 para −2,6 p.p. e piora PIB e primário; fica nos tunes. Explicar o viés da Selic para baixo em 2023–2026 (−2,7 a −3,5 p.p. em 8 trimestres) | Selic da base baixa demais em ciclos de aperto | estimação conjunta | 5 |
| Expectativa de mercado no juro real | Testado na 1.24.0 e mantido de fora (ADR 0054): quase nada muda. Opção B da cunha do Focus ([ADR 0044](https://gabrielrega.github.io/fpas-qpm/docs/adr/0044-cunha-do-focus-persistente/)) | Canal de expectativas mais realista | âncora do BC (feita) | 5 |
| r − g do modelo | Testado na 1.28.0 e mantido calibrado (ADR 0065). Plano original: estimar o prêmio e o crescimento potencial de longo prazo juntos com a dívida, para que o primário de equilíbrio e o juro neutro fiquem coerentes com a experiência recente (ADR 0054) | Primário de equilíbrio de 3,6% e viés da Selic vêm do mesmo r − g alto | estimação conjunta | 7 |

## Blocos a jusante

Contas feitas a partir da projeção trimestral do QPM (base e casa), sem voltar para ela ([ADR 0022](https://gabrielrega.github.io/fpas-qpm/docs/adr/0022-blocos-a-jusante/)). Rodam em Python no congelamento e na rodada automática, entram no relatório da rodada e na aba de cada rodada no painel. Se uma conta a jusante passar a importar para o próprio modelo (a dívida para o prêmio, por exemplo), ela vira bloco central.

| Bloco | O que calcula | A partir de | Fase |
|---|---|---|---|
| Definições de mercado | IPCA dezembro sobre dezembro, Selic e câmbio de fim de período, médias anuais, para comparar com o Focus na mesma definição | IPCA, Selic e câmbio trimestrais, mais o perfil mensal do satélite de IPCA e o calendário do Copom | 0 |
| PIB nominal e deflator | Feito na 1.3.0 (anual): PIB nominal, deflator implícito ancorado no IPCA médio | PIB real, IPCA e termos de troca | 1 |
| Trabalho e renda | Desemprego por Okun feito na 1.3.0, com o satélite de trabalho nos dois primeiros trimestres desde a 1.6.0; massa salarial real e rendimento ficam com o satélite | hiato, IPCA e satélite de trabalho | 1 |
| Inflação por grupo | Feito na 1.8.0: IPCA por grupo e livres coerentes com núcleo e não-núcleo da casa | núcleo, não-núcleo e pesos do IPCA | 2 |
| Demanda e oferta | Feito na 1.8.0: consumo, governo, investimento, exportações e importações; agro, indústria e serviços (sem fechar a identidade); agro do satélite de safra desde a 1.21.0 | hiato, câmbio real, hiato dos EUA e satélite de safra | 2 |
| Energia | Feito na 1.25.0 (ADR 0058): demanda de diesel, ciclo Otto e carga pelas elasticidades ao PIB; preços de combustíveis do satélite | PIB, renda, preços de combustíveis e bandeiras | 6 |
| Contas fiscais | Feito na 1.10.0: juros nominais pela taxa implícita histórica em relação à Selic, resultado nominal, primário em reais e meta (primário e dívida vêm do modelo central); arrecadação e receita líquida pela elasticidade ao PIB nominal na 1.30.0 e na 1.31.0 (ADRs 0071 e 0073) | PIB nominal, Selic, primário e dívida do modelo | 3 |
| Contas externas | Feito na 1.14.0: balança de bens, transações correntes, investimento direto e necessidade de financiamento em % do PIB e em dólares | câmbio, PIB nominal e satélite de contas externas | 4 |
| Juros de mercado | Feito na 1.12.0: prefixados de 1, 2 e 5 anos pela Selic da casa e o prêmio de prazo voltando à média | Selic e satélite de curva | 4 |
| Cenários para clientes | Feito na 1.24.0 (ADR 0055): tabelas no formato de cada cliente (energia, varejo, crédito) a partir da projeção da casa, configuradas em `blocos/cenarios.toml` | todos os anteriores | 5 |

## Ordem de execução

| Fase | Foco | Satélites | Blocos centrais | Blocos a jusante | Situação |
|---|---|---|---|---|---|
| 0 | Fundação | contrato, dados, avaliação e relatório comuns para os três atuais | — | definições de mercado | feita (1.2.0) |
| 1 | Curto prazo e história da projeção | câmbio, Copom, PIB 2ª variante, mercado de trabalho | leque de incerteza, decomposição por choques | PIB nominal, trabalho e renda | feita (1.3.0 a 1.5.0) |
| 2 | Inflação fina | administrados, alimentos, serviços e salários | choques antecipados | inflação por grupo, demanda e oferta | feita: blocos na 1.7.0 e na 1.8.0, satélites na 1.29.0 |
| 3 | Fiscal e expectativas | fiscal | bloco fiscal, expectativas e credibilidade | contas fiscais | feita (1.10.0) |
| 4 | Financeiro e externo | curva de juros, crédito, contas externas, commodities e termos de troca, IGPs, safra, alta frequência | condições financeiras | contas externas, juros de mercado | crédito e condições financeiras (1.11.0), curva e juros de mercado (1.12.0), commodities e IGPs (1.13.0), contas externas (1.14.0), safra (1.21.0) e alta frequência (1.22.0) feitos: fase concluída |
| 5 | Hiato, riscos e global | estimativas do hiato, recessão, economia global | mercado de trabalho no filtro, estimação das variâncias | cenários para clientes | estimação das variâncias (1.9.0), satélites de hiato, recessão e economia global (1.23.0), blocos centrais testados e cenários para clientes (1.24.0): fase concluída |
| 6 | Energia | petróleo, combustíveis, eletricidade | bloco de energia | energia | feita (1.25.0) |
| 7 | Câmbio primeiro, depois a interface, o núcleo e as pendências | câmbio (fundamentos projetados, BEER multilateral, combinação, risco-país), alimentos, administrados, serviços, eletricidade, atividade | BEER no filtro, r − g, regra de Taylor | — | 7A (1.26.0), 7B (1.27.0), 7C (1.28.0) e 7D (1.29.0 a 1.31.0) feitas, com a interface (abas da base e da casa, satélites por tema, sugestões por variável); ver abaixo |

Os satélites de administrados, alimentos e serviços e salários foram adiados em 15/12/2026 e feitos na 1.29.0, na Fase 7D. Na avaliação inicial (fora da amostra desde 2012, com séries públicas do SGS), só alimentos, com as commodities agrícolas em reais, bateu um AR(1) (erro de 5,5 contra 5,8 p.p. em 4 trimestres); administrados com energia e IGP-M, serviços com salários, expectativas e desemprego e o núcleo inteiro perderam. Voltaram com dados próprios: bandeira da Aneel, preços da ANP e itens do IPCA.

A energia foi para o fim por decisão de 15/12/2026: depende do contrato e dos satélites de preço e de commodities, e o restante do sistema tem prioridade.

Critérios da ordem: (1) dar fonte própria às variáveis que o analista mais ajusta e que ainda não têm satélite; (2) reaproveitar o que já existe (o BVAR de câmbio, o bloco de Okun, as pipelines das skills); (3) só construir um bloco central quando houver o satélite que o alimenta; (4) entregar cedo o que muda a leitura da projeção (definições de mercado, leque, decomposição).

## Fase 7 — Câmbio primeiro, depois o núcleo e as pendências

Planejada em 17/12/2026. **7A (1.26.0), 7B (1.27.0), 7C (1.28.0) e 7D (1.29.0 a 1.31.0) concluídas em 23/12/2026.** A ordem dá prioridade ao câmbio. O satélite já tem as opções de projeção e o BEER como tendência (ADR 0048), mas o BEER segura os fundamentos no último valor, erra mais que o passeio aleatório em 1 trimestre e tem cointegração fraca. Os itens de câmbio vêm em sequência, porque cada um usa o anterior; depois vem a revisão da interface, e os demais seguem na ordem das tabelas.

### 7A — Câmbio

**Feita na 1.26.0.** Os cinco itens foram testados fora da amostra (`analises/teste_cambio_7a.py`) e nenhum mudou as sugestões nem o modelo:

| Item | Resultado | ADR |
|---|---|---|
| 7.1 | Projetar os fundamentos não melhora o BEER, e projetar a produtividade piora. Entrou o modo condicionado, como conferência sem tunes | [0059](https://gabrielrega.github.io/fpas-qpm/docs/adr/0059-fundamentos-projetados-no-beer/) |
| 7.2 | Multilateral com cointegração mais fraca e erro sem diferença significativa: fica o bilateral | [0060](https://gabrielrega.github.io/fpas-qpm/docs/adr/0060-beer-multilateral/) |
| 7.3 | Pesos estimados não batem a média simples. A avaliação condicionada à casa espera histórico de casas congeladas | [0061](https://gabrielrega.github.io/fpas-qpm/docs/adr/0061-combinacao-com-media-simples/) |
| 7.4 | EMBI+ descontinuado em jul/2024; explica o câmbio no mesmo trimestre, mas não prevê | [0062](https://gabrielrega.github.io/fpas-qpm/docs/adr/0062-risco-pais-no-cambio/) |
| 7.5 | BEER no filtro piora a revisão do hiato do câmbio e o PIB de 1 trimestre: fica de fora | [0063](https://gabrielrega.github.io/fpas-qpm/docs/adr/0063-beer-no-filtro/) |

Achado para uma próxima rodada: o passeio aleatório do **câmbio real** (só com o diferencial de inflação esperada) erra menos que o BEER em 1 trimestre e empata nos demais. É candidato a opção de projeção.

O plano original, para registro:

| Item | Pergunta | O que fazer | Dados públicos | QPM | Pronto quando | Depende de |
|---|---|---|---|---|---|---|
| 7.1 Fundamentos projetados no BEER | O equilíbrio muda ao longo da projeção? | Projetar os quatro fundamentos em vez de segurá-los: diferencial de juro real pela Selic e pelo Focus da casa e pelo fed funds e a inflação esperada do satélite dos EUA; produtividade relativa pelo PIB da casa e pelo CBO; ativos externos líquidos acumulando as transações correntes do satélite de contas externas; termos de troca pelo IC-Br do satélite de commodities. Modo condicionado à casa no satélite de câmbio | os do BEER atual, mais as edições dos satélites de EUA, contas externas e commodities | `L_Z_BAR` em todos os trimestres da projeção, não só no primeiro | pseudo-OOS do BEER com os fundamentos realizados (teto do ganho) e com os projetados, contra os fundamentos parados e o passeio aleatório, em 4 e 8 trimestres; ADR | — |
| 7.2 BEER multilateral | O câmbio efetivo real tem relação mais firme com os fundamentos que o bilateral? | Estimar o BEER no câmbio efetivo real do BCB (deflacionado pelo IPCA) e comparar a cointegração (ADF do resíduo) e o erro fora da amostra com o bilateral. Ponte para o bilateral pelo dólar global (índice do dólar, FRED), parado ou pelo satélite dos EUA | BCB SGS (câmbio efetivo real), FRED (índice do dólar), os fundamentos de 7.1 | `L_Z_BAR` (bilateral, como hoje) | ADF do resíduo e RMSE fora da amostra contra o BEER bilateral; ponte testada; ADR | 7.1 |
| 7.3 Combinação com pesos e avaliação condicional | Dá para combinar melhor que a média simples? | Pesos pelo inverso do erro quadrático em janela móvel e pesos por horizonte; avaliar também a combinação condicionada à trajetória da casa | edições do próprio satélite | `S` | ganho sobre a média simples fora da amostra, por horizonte, com Diebold-Mariano; sem ganho, a média simples fica e o ADR registra | 7.1, 7.2 |
| 7.4 Risco-país no satélite | O prêmio de risco do país explica o desvio do câmbio do BEER e o prêmio do modelo? | Trazer o EMBI+ Brasil (Ipeadata) para a decomposição e para a correção de erros do BEER; comparar com o prêmio de risco doméstico do BVAR, que já sugere `RR_BAR` | Ipeadata (EMBI+), os do BVAR | `PREM` ou `RR_BAR` (sugestão) | melhora da correção de erros e do sinal do prêmio fora da amostra; ADR | 7.1 |
| 7.5 BEER no filtro do QPM | O filtro deve ver o BEER ao separar tendência e hiato do câmbio real? | Bloco central: o BEER como medida ruidosa de `L_Z_BAR` (equação de medida com desvio estimado), em `lab/*` | o BEER de 7.1 ou 7.2 | `L_Z_BAR`, `L_Z_GAP` | pseudo-OOS de câmbio, IPCA e Selic contra o modelo atual (como em `analises/teste_fase5.py`), revisão do hiato do câmbio na ponta, paridade Python × JS; ADR | 7.1 a 7.3 |

### 7B — Interface

**Feita na 1.27.0** ([ADR 0064](https://gabrielrega.github.io/fpas-qpm/docs/adr/0064-interface-por-telas/)), itens 7.6 a 7.10. O plano original, para registro:

Revisão pedida em 17/12/2026: a aba principal mistura a casa, a base e os satélites, e os 21 satélites aparecem numa lista só. A interface continua só exibindo: nenhuma conta nova fora do `site/motor.js`.

| Item | O que fazer | Pronto quando | Depende de |
|---|---|---|---|
| 7.6 Aba "Modelo base" | Tela própria para a vintage pura, sem tunes e sem sugestões: trajetórias com leque, hiatos e tendências (PIB, câmbio real, juro real), equilíbrios, decomposição histórica por choques, tabela anual e "o que mudou na vintage" | a aba abre com a vintage mais recente e com vintages antigas, sem nada da casa | — |
| 7.7 Casa como tela principal | A aba inicial mostra só a projeção congelada vigente: indicadores, trajetórias, tabela anual, cenários para clientes e contas derivadas; a comparação com a base aparece só quando escolhida | a tela inicial não mostra a base nem satélites por padrão; rodadas antigas abrem no mesmo formato | 7.6 |
| 7.8 Satélites por tema | Uma sub-aba por tema (preços e salários; atividade e trabalho; juros, crédito e Copom; câmbio e externo; fiscal; energia; hiato e riscos) e, dentro de cada uma, dois grupos: os que sugerem tunes ao QPM e os que monitoram ou alimentam blocos a jusante. Cartão com status da avaliação, última edição e resumo de uma linha; o clique abre o satélite. Temas padronizados na ficha; o grupo sai da ponte (sem variáveis = monitor) | todo satélite aparece em exatamente um tema e um grupo; o teste de fichas acusa tema fora da lista | — |
| 7.9 Sugestões por variável | Na aba Montar a projeção, ao lado de cada variável da grade de tunes, as sugestões existentes para ela, de qualquer satélite e opção, com faixa e fonte; aplicar uma a uma ou o grupo (satélite e opção) inteiro. Sai a lista corrida por satélite | aplicar e desfazer por variável e por grupo, com o mesmo resultado de hoje no `motor.js` (paridade) | 7.8 |
| 7.10 Tela da rodada | Uma tela com tudo o que uma rodada projeta, para a vigente e para qualquer rodada antiga: todas as variáveis do QPM por trimestre e por ano (IPCA cheio, núcleo e não-núcleo, Selic, PIB, hiatos, câmbio nominal e real, Brent, primário e dívida, Focus 12 meses), as definições de mercado, as contas derivadas, os cenários para clientes, os tunes com a origem de cada um, a diferença para a base e para a rodada anterior, e o download em CSV. Hoje a aba Rodadas mostra só a tabela anual principal, os tunes e a avaliação ex post; o resto está só no relatório | toda saída do resultado congelado aparece na tela ou no CSV; rodadas antigas sem algum bloco mostram o que têm | 7.7 |

### 7C — Núcleo do modelo

**Feita na 1.28.0**, sem mudança no modelo: r − g ([ADR 0065](https://gabrielrega.github.io/fpas-qpm/docs/adr/0065-r-menos-g-estimado/)) e regra de Taylor ([ADR 0066](https://gabrielrega.github.io/fpas-qpm/docs/adr/0066-regra-de-taylor-calibrada/)) seguem calibrados por decisão do Gabriel. O plano original, para registro:

| Item | O que fazer | Por que | Pronto quando | Depende de |
|---|---|---|---|---|
| 7.11 r − g do modelo | Estimar o prêmio de longo prazo (`prem_ss`), o crescimento potencial de longo prazo e a reação do primário à dívida juntos, com a dívida observada, para que o primário de equilíbrio e o juro neutro fiquem coerentes com a experiência recente | O primário de equilíbrio de 3,6% e o viés da Selic de 2023–26 vêm do mesmo r − g alto (ADR 0054) | estado estacionário coerente (dívida estável com o primário de equilíbrio); pseudo-OOS de Selic, primário e dívida contra o modelo atual; ADR | — (o 7.5 não mudou o câmbio real de equilíbrio) |
| 7.12 Regra de Taylor | Estimar `g1`, `g2` e `g3` com os demais parâmetros, na estimação conjunta | Na 1.18.0, a regra ficou calibrada por escolha (ADR 0046); com o r − g revisto, o teste vale de novo | **decisão do Gabriel** depois do teste: estimada ou calibrada, com os números do pseudo-OOS lado a lado | 7.11 |

### 7D — Pendências dos satélites

**Feita da 1.29.0 à 1.31.0**:

| Item | Resultado | ADR |
|---|---|---|
| 7.13 a 7.15 | Satélites de alimentos, administrados e serviços, com sugestões para `DLA_CPIN` e `DLA_CPIX`. Passam no critério; nos administrados, sem diferença significativa | [0067](https://gabrielrega.github.io/fpas-qpm/docs/adr/0067-satelites-de-precos-por-grupo/) |
| 7.16 e 7.17 | Bandeira tarifária na energia elétrica, preço de produtor no mês em curso e defasagem contra a paridade de importação | [0068](https://gabrielrega.github.io/fpas-qpm/docs/adr/0068-bandeiras-e-preco-de-produtor/) |
| 7.18 | Função de produção no hiato, modelo de fatores no nowcast do PIB, arrecadação pela elasticidade e IPP no lugar do IPA por estágio | [0069](https://gabrielrega.github.io/fpas-qpm/docs/adr/0069-funcao-de-producao-no-hiato/), [0070](https://gabrielrega.github.io/fpas-qpm/docs/adr/0070-modelo-de-fatores-no-nowcast/), [0071](https://gabrielrega.github.io/fpas-qpm/docs/adr/0071-arrecadacao-e-precos-ao-produtor/) |
| 7.16 e 7.18 | Bandeiras da Aneel, receita líquida do RTN e capital do Ipea no lugar das fontes provisórias | [0073](https://gabrielrega.github.io/fpas-qpm/docs/adr/0073-fontes-oficiais-aneel-rtn-ipea/) |
| 7.18, China | Nowcast testado e não adotado: não bate repetir o último valor, e a produção industrial da OCDE está corrompida | [0074](https://gabrielrega.github.io/fpas-qpm/docs/adr/0074-nowcast-da-china-nao-adotado/) |
| 7.19 | Dados brutos de cada vintage recuperáveis pelo histórico do git | [0072](https://gabrielrega.github.io/fpas-qpm/docs/adr/0072-vintages-dos-dados-brutos/) |

O plano original, para registro:

| Item | O que fazer | Dados públicos | QPM | Depende de |
|---|---|---|---|---|
| 7.13 Alimentos | Satélite de alimentação no domicílio com as commodities agrícolas em reais (o único que bateu o AR(1) na Fase 2) e o LSPA do satélite de safra | IC-Br agro, LSPA, IPCA por grupo | `DLA_CPIN` (sugestão) | satélites de commodities e safra (feitos) |
| 7.14 Administrados | Satélite com os reajustes publicados: Aneel para energia, ANS para planos de saúde, ANP e o satélite de combustíveis | Aneel, ANS, ANP, IPCA por item | `DLA_CPIN` (sugestão) | satélites de combustíveis e eletricidade (feitos) |
| 7.15 Serviços e salários | Satélite de serviços com salários, expectativas e desemprego, com dados próprios além do SGS | PNAD, Caged, IPCA por item | `DLA_CPIX` (sugestão) | satélite de trabalho (feito) |
| 7.16 Eletricidade | Bandeiras tarifárias da Aneel no satélite de eletricidade (a hidrologia sozinha não bateu a média do mês) | Aneel (dados abertos), ONS | — | acesso aos dados abertos da Aneel |
| 7.17 Combustíveis | Defasagem da gasolina e do diesel contra a paridade de importação | ANP (preços de produtor), EIA | — | série pública de frete e preço de produtor |
| 7.18 Atividade e hiato | Função de produção no conjunto do hiato; modelo de fatores próprio no nowcast do PIB; nowcast da China; IPA por estágio; receita pela elasticidade ao PIB nominal nas contas fiscais | IBGE, Ipea (estoque de capital), BCB, RTN | — | — |
| 7.19 Fundação | Guardar as vintages completas dos dados brutos (pendência da Fase 0) | — | — | — |

Ordem: ~~7.1 a 7.19~~ (feitos). Cada item segue "Como cada item fica pronto", abaixo.

## Em aberto

Todas as fases planejadas foram feitas. Sem data nem compromisso:

- **Viés da Selic para baixo** de 2023 a 2026 (−2,7 a −3,5 p.p. em 8 trimestres, [ADR 0047](https://gabrielrega.github.io/fpas-qpm/docs/adr/0047-fechamento-da-revisao/)): r − g e regra de Taylor já testados (ADRs 0065 e 0066); faltam o prêmio e o juro neutro.
- **Desemprego neutro:** premissa central do hiato desde a 1.40.0 (ADR 0084), estimado perto de 6,6%; a casa usa 5,5% (ADR 0085); falta uma medida própria, com composição da força de trabalho.
- **Expectativa de mercado no juro real**, no lugar da do modelo (ADR 0044).
- **Commodities e termos de troca:** curvas do Banco Mundial e da EIA.
- **Safra:** Conab e pecuária. **Trabalho:** seguro-desemprego.
- **Não-núcleo:** nenhum satélite supera um AR(1) do agregado (ADR 0076).
- **Repositório público:** a projeção da casa e os dados do Yahoo ficam abertos. Decisão de negócio.

## Como cada item fica pronto

**Satélite:**

- ficha, `modelo.py`, `rodar.py` (com os três modos) e, se ligar ao QPM, `ponte.py`;
- roda sozinho no Actions, com edição nova só quando a informação muda;
- avaliação padrão fora da amostra contra referências simples, ou marcado como premissa;
- relatório independente e página própria no painel, geradas da ficha;
- docstrings, página na referência, ADR da especificação, CHANGELOG; skill espelhada, se houver.

**Bloco central:** teste fora da amostra em `lab/*` contra a versão atual, ADR com os números, equações na nota técnica, paridade Python × JS, descrição dos parâmetros e choques novos.

**Bloco a jusante:** função pura sobre a projeção, teste com projeção sintética, saída no resultado congelado e no relatório, página na referência; sem efeito sobre a base nem sobre a casa.
