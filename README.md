# FPAS · QPM Brasil

Modelo central do FPAS da consultoria: um QPM de economia aberta (Berg, Karam e Laxton, 2006), calibrado para o Brasil, com bloco externo dos EUA. Roda sozinho na nuvem (GitHub Actions) e tem uma interface estática (GitHub Pages) onde o analista monta a projeção da casa com tunes.

Código próprio, só dados públicos.

**Documentação:** <https://gabrielrega.github.io/fpas-qpm/docs/> — tutorial, guias, referência (com a API gerada das docstrings), nota técnica do modelo e decisões (ADRs). Fonte em `docs/`.

## Como funciona

```
          cron (dias úteis, 10h17 e 18h17)
                     │
   BCB SGS · IBGE SIDRA · FRED ──► qpm.rodada ──► vintages/AAAA-MM-DD/
                     (filtro de Kalman + base do modelo)     │
                                                             ▼
                                                    GitHub Pages (site/)
                                                             │
                       analista aplica tunes no navegador ◄──┘
                                     │  "Enviar para congelar"
                                     ▼
                         rodadas/<rodada>.json (commit do analista)
                                     │
                       qpm.congelar ──► rodadas/<rodada>.resultado.json
                                     │
                                     ▼
                        projeção da casa no painel
```

1. **Rodada automática** (`.github/workflows/rodada.yml`). Baixa os dados, monta a base trimestral, filtra hiatos e tendências e projeta o cenário base do modelo, sem julgamento. Só grava uma vintage nova quando os dados mudaram, então na prática roda a cada divulgação. Cada vintage guarda a base usada (`base.csv`) e a solução do modelo, para a avaliação ex post. Vintages nunca são sobrescritas: uma segunda no mesmo dia recebe sufixo (`2026-12-14-2`).
2. **Interface** (`site/`). Seis abas (ADR 0064):
   - *Projeção da casa*: a rodada vigente (ou uma antiga) por ano, com trajetórias, história da projeção, tabela anual, cenários para clientes e contas derivadas. A base do modelo e o Focus só aparecem quando escolhidos; um aviso aponta quando a base de hoje se afastou da casa.
   - *Montar a projeção*: grade de tunes (variáveis × trimestres) onde o analista fixa trajetórias e o modelo refaz a projeção na hora, no próprio navegador. Sob cada variável, as sugestões dos satélites por fonte e trimestre, com banda, aplicadas por célula, linha ou grupo. A lista de tunes mostra o tamanho, em desvios-padrão, do choque que cada um exige; tudo se desfaz com Ctrl+Z.
   - *Modelo base*: a vintage pura, sem tunes, atual ou antiga: trajetórias, hiatos e tendências, equilíbrios, decomposição por choques e o que mudou.
   - *Satélites*: por tema, separando os que sugerem tunes dos que monitoram ou alimentam contas derivadas.
   - *Rodadas*: tudo o que cada rodada projeta, por trimestre e por ano, com a origem dos tunes, comparações, avaliação ex post, relatório e CSV. E *Método e fontes*.
3. **Congelamento** (`.github/workflows/congelar.yml`). O botão *Enviar para congelar* abre o GitHub com o arquivo da rodada pronto em `rodadas/`. O commit registra quem fez. O Actions refaz a conta em Python, sobre a vintage de base (o resultado não muda se os dados forem atualizados depois), e a rodada vira a projeção da casa vigente.

## Relatório da rodada

Ao congelar uma rodada, o Actions gera o relatório (`qpm/relatorio.py`) ao lado do resultado: `rodadas/<rodada>.relatorio.md` e uma página imprimível `.relatorio.html`, aberta pelo detalhe da rodada no painel. Ele traz a síntese, a projeção anual da casa contra a base do modelo e o Focus (guardado no momento do congelamento em `.focus.json`), as faixas de 70% do modelo, a contribuição de cada grupo de tunes para a diferença entre casa e base, a nota do analista, os tunes com a diferença para a base, o ponto de partida, a trajetória trimestral, método e fontes, no Padrão Macro.

## Incerteza e história da projeção

Desde a 1.3.0, cada projeção tem um leque de incerteza calculado pelo próprio modelo (incerteza do ponto de partida no filtro de Kalman mais a dos choques futuros; `qpm/leque.py`) e uma decomposição por choques (`qpm/decomposicao.py`): no painel, faixas de 70% e 90% nos gráficos e o cartão *História da projeção*, que mostra de onde vem cada trajetória e o que os tunes mudaram em relação à base.

O cartão *Contas derivadas* traz os blocos a jusante: PIB nominal e deflator; desemprego, que nos dois primeiros trimestres segue o satélite de trabalho e depois a lei de Okun do modelo sobre o hiato da casa ou da base; IPCA por grupo e livres, coerentes com o núcleo e o não-núcleo; e os componentes da demanda e da oferta.

## Avaliação ex post

A cada publicação, `qpm/avaliar.py` compara cada projeção da casa com os trimestres que já têm dado e decompõe o erro (realizado − casa) em três parcelas que somam o erro:

- **Julgamento:** base do modelo − casa, o efeito dos tunes.
- **Revisão de dados:** o mesmo modelo da rodada, refeito com o histórico revisto até o último trimestre da rodada, menos a base original.
- **Modelo e choques:** realizado − base com dados revistos, o que o modelo não previu.

O resultado aparece no detalhe de cada rodada congelada. Nada é gravado no repositório: é recalculado a cada vintage nova.

## Modelo

Equações em `qpm/modelo.py`, em texto, com `X{-1}` para defasagens e `X{+1}` para expectativas:

- **IS**: hiato depende do próprio passado, do hiato do juro real, do hiato do spread de crédito (pouco), do impulso fiscal e, pouco, do hiato dos EUA. O spread anda com o juro real (1.11.0, ADR 0037). O câmbio real ficou fora da IS: no teste de 14/12/26 (`analises/teste_curva_is.py`), o sinal estimado foi contrário ao do canal expansionista, e a projeção do PIB fora da amostra melhorou sem ele. O câmbio continua afetando a inflação pela curva de Phillips.
- **Inflação em dois blocos.** O IPCA cheio é a média ponderada do **núcleo** (bens industriais + serviços, 58,6%) e do **não-núcleo** (alimentação no domicílio + administrados).
  - Núcleo: curva de Phillips híbrida (passado e expectativa), com custos marginais reais (hiato e câmbio real) e um repasse (a4 = 0,25) do choque de oferta. Inércia e repasse usam a inflação de 12 meses do trimestre anterior, como na indexação brasileira, para um trimestre atípico não passar direto para a projeção.
  - Não-núcleo: choque de oferta que se dissipa (ρ = 0,60), voltando ao ritmo do núcleo. É aqui que entram custos, tarifas, clima e guerras.
  - O QPM observa o IPCA cheio dessazonalizado (IBGE) e o núcleo (pipeline); o não-núcleo sai por diferença.
- **Taylor**: Selic suavizada, reage ao **núcleo** esperado 3 trimestres à frente contra a meta percebida e ao hiato. O BC do modelo não reage diretamente a choques de oferta.
- **Juro neutro de longo prazo**: 6,5% (juro neutro dos EUA 0,75% + prêmio 5,75%), revisto de 5% no teste de inflação de 14/12/26.
- **Juro real ex ante**: Selic menos a inflação esperada para os próximos 12 meses (o mesmo para os EUA).
- **UIP** em termos reais, com expectativa híbrida e prêmio de risco.
- **Tendências**: PIB potencial, juro neutro (= juro neutro dos EUA + tendência do câmbio real + prêmio), câmbio real de equilíbrio e meta percebida.
- **Meta percebida**: no lugar da meta do CMN, o modelo usa a mediana do Focus para o IPCA de 3 anos-calendário à frente (média do trimestre). Na projeção, ela quase não volta a 3% (ρ = 0,995): o modelo trata a descrença do mercado como persistente. Desde a 1.10.0, a credibilidade é endógena: inflação acima da meta percebida a empurra para cima.
- **Focus 12 meses** observado no filtro, igual à inflação esperada pelo modelo mais uma cunha; desde a 1.16.0, a cunha é persistente (ρ = 0,5, ADR 0044) e, na projeção, fecha aos poucos.
- **Fiscal** (1.10.0, ADR 0034): primário estrutural persistente que reage devagar à dívida, impulso fiscal na IS, dívida bruta pela dinâmica de r − g e prêmio de risco ligado à dívida e ao primário abaixo do que estabiliza a dívida (3,6% do PIB com DBGG de 80%).
- **EUA**: hiato, CPI e Fed funds em processos simples.

Taxas estão em capitalização contínua (100·log(1+r)); a interface converte para % a.a. comum. O câmbio nominal R$/US$ sai de uma identidade a partir do câmbio real e do diferencial de inflação.

`qpm/motor.py` lê as equações (sympy), resolve as expectativas racionais (iteração da equação matricial quadrática, com checagem de Blanchard-Kahn), roda o filtro e o suavizador de Kalman e projeta com tunes. `site/motor.js` repete a conta da projeção no navegador; o teste `test_paridade_python_js` garante que as duas dão o mesmo resultado.

**Âncora.** A Selic reage ao núcleo esperado contra uma meta efetiva, metade meta percebida (Focus de 3 anos) e metade meta do CMN (ADR 0045).

**Filtro e hiato.** O hiato sai do filtro de Kalman com PIB, inflação cheia e núcleo, meta percebida, Focus 12 meses, Selic, câmbio, primário, dívida bruta e spread de crédito. Desde a 1.15.0, os trimestres depois do último com PIB também entram (borda irregular, ADR 0043): com o trimestre fechado, todas as observáveis; com o trimestre em curso, só Selic, câmbio (com a última PTAX nos dias que faltam), Brent e as expectativas do Focus. A base passa por esses dados, e os trimestres continuam tunáveis. Desde a 0.7.0, os choques do PIB potencial (nível e crescimento) têm desvio de 0,30, para o potencial absorver mais das recessões. O modelo já tem um bloco de desemprego (lei de Okun, PNAD Contínua com a PME emendada antes de 2012) e de utilização da capacidade, e as séries são coletadas em toda vintage, mas o bloco está fora do filtro: no teste de 14/12/26 (`analises/teste_filtro_multivariado.py`), o filtro multivariado deu um hiato mais coerente com o mercado de trabalho e mais estável na ponta, mas projetou pior o PIB (erro em 4 trimestres de 3,87 contra 3,32 p.p.). A escolha foi priorizar a projeção por ora.

**Satélites.** Modelos próprios que funcionam sozinhos, com relatório e página próprios (`python -m satelites.<chave>.rodar --saida DIR` gera uma edição avulsa), e publicam sugestões de tune para o QPM; nada entra sozinho na base, o analista aplica o que fizer sentido na aba *Montar a projeção*. Todos seguem o contrato comum de `fpas/` (ficha, modos independente e condicionado à casa, edição padrão, avaliação e relatório); ver `docs/guias/criar-um-satelite.md`.

- **IPCA bottom-up** (`satelites/ipca`): a pipeline da skill `ipca-mensal` (alimentação no domicílio, industriais, serviços e administrados, com pesos, âncora no Focus 12 meses, eventos e pseudo-OOS). Edição mensal, quando sai o IPCA (`.github/workflows/satelite-ipca.yml`). Sugere o IPCA cheio e o núcleo, tri anualizados e dessazonalizados, para os trimestres com meses projetados; o painel mostra a avaliação contra sazonal ingênuo, modelo direto e Focus.

- **Alimentos, administrados e serviços e salários** (`satelites/alimentos`, `satelites/administrados`, `satelites/servicos`): um modelo por grupo do IPCA. Alimentos pelas commodities agrícolas em reais; administrados pela soma dos itens com reajuste conhecido (bandeira tarifária, preço de produtor da ANP, planos de saúde); serviços pela média de uma curva de Phillips com o satélite de IPCA. Cada um troca só o próprio grupo na projeção do satélite de IPCA (ADR 0067). Alimentos e administrados saem numa sugestão só para o não-núcleo (`DLA_CPIN`, ADR 0076); serviços sugere o núcleo (`DLA_CPIX`).

- **Nowcast do PIB** (`satelites/pib`): nascido da pipeline da skill `nowcast-pib-trimestral`, hoje evolui só no FPAS (bridge equations com IBC-Br, PIM e PMC dessazonalizados, ragged edge por AR mensal, pseudo-OOS por meses de informação e Diebold-Mariano contra AR(1)), com um modelo de fatores de frequência mista desde a 1.30.0 (ADR 0070). Edição nova quando sai um indicador do trimestre-alvo (`.github/workflows/satelite-pib.yml`). Sugere o PIB tri anualizado do primeiro trimestre sem PIB divulgado, pelo modelo de menor RMSE ex-COVID no conjunto de informação atual.

- **Copom** (`satelites/copom`): probit ordenado da mudança de ritmo das decisões do Copom desde 2006 (expectativa de inflação menos a meta, juro real ex ante, IBC-Br e a decisão anterior), com o calendário tirado do Focus. Dá a probabilidade de cada decisão na próxima reunião, a trajetória simulada da meta nas oito seguintes e sugere a Selic efetiva média dos quatro próximos trimestres, com banda de 90%. Tem modo condicionado à expectativa de inflação e à atividade da casa. Avaliação pseudo-fora da amostra contra repetir a última decisão, manter a Selic e o Focus. Edição semanal (`.github/workflows/satelite-copom.yml`).

- **Câmbio: global × doméstico** (`satelites/cambio`): reprodução em Python do `brl-decomp` (Evans e Gomez, 2026, FMI WP/26/249), um BVAR diário com restrições de sinal que divide a variação do real e do juro de 10 anos entre risco doméstico, política monetária doméstica, política monetária e notícias dos EUA, risco global e termos de troca. Usa dados do Yahoo Finance (liberados para este satélite), do FRED, do Tesouro Direto e do BCB. Sugere o câmbio médio do trimestre corrente e o juro neutro ajustado pelo risco doméstico. Desde a 1.20.0 (ADR 0048), oferece quatro opções de projeção para os oito trimestres seguintes (passeio aleatório, a termo pela paridade coberta, BEER e a combinação), com avaliação fora da amostra; o BEER, pelos termos de troca, produtividade relativa, ativos externos líquidos e diferencial de juro real, sugere também o câmbio real de equilíbrio (`L_Z_BAR`). Edição diária (`.github/workflows/satelite-cambio.yml`). Desde a 1.26.0, o modo condicionado confere o câmbio da casa contra o BEER com as premissas dela, sem sugerir tunes (ADR 0059).

- **Mercado de trabalho** (`satelites/trabalho`): desocupação, ocupação, rendimento e massa salarial da PNAD Contínua para 12 meses, com o emprego formal do Novo Caged como indicador antecedente; avaliação contra o passeio aleatório e o modelo sem o Caged. Não sugere tunes (`.github/workflows/satelite-trabalho.yml`).

- **Contas externas** (`satelites/contas_externas`): balanço de pagamentos por trimestre; transações correntes, balança de bens, investimento direto e necessidade de financiamento externo até o 4º trimestre de dois anos à frente, com câmbio e PIB nominal do Focus ou da casa, e sensibilidade a câmbio, PIB e commodities. Sem tunes; alimenta o bloco a jusante de contas externas (`.github/workflows/satelite-contas-externas.yml`).

- **Petróleo** (`satelites/petroleo`): Brent pelo STEO da EIA, com cenários pela volatilidade histórica; sugere o Brent (`L_POIL`) de cada trimestre (`.github/workflows/satelite-petroleo.yml`).
- **Combustíveis no Brasil** (`satelites/combustiveis`): repasse do Brent em reais à gasolina, ao diesel e ao gás de botijão no IPCA, mês em curso pelo preço semanal de produtor da ANP, defasagem contra a paridade de importação (ADR 0068), projeção até dezembro do ano seguinte e contribuição ao IPCA; alimenta a energia a jusante (`.github/workflows/satelite-combustiveis.yml`).
- **Eletricidade e hidrologia** (`satelites/eletricidade`): energia elétrica no IPCA nos próximos 3 meses pela bandeira tarifária da Aneel (ADR 0068), com os reservatórios do SIN (ONS) como contexto (`.github/workflows/satelite-eletricidade.yml`).
- **Conjunto de estimativas do hiato** (`satelites/hiato`): QPM, QPM multivariado, HP, utilização da capacidade, desemprego e função de produção (ADR 0069), com a faixa entre eles, a revisão na ponta e o teste de cada medida na previsão do núcleo. Roda depois de cada rodada (`.github/workflows/satelite-hiato.yml`).
- **Risco de recessão** (`satelites/recessao`): chance de recessão no trimestre seguinte e em 4 trimestres por logits com PIB e confiança do consumidor, com as recessões do Codace e escore de Brier fora da amostra (`.github/workflows/satelite-recessao.yml`).
- **Economia global além dos EUA** (`satelites/mundo`): PIB e inflação de China, área do euro e mundo pelo WEO do FMI e dados recentes da área do euro (FRED) e da China (OCDE); premissa, sem tunes (`.github/workflows/satelite-mundo.yml`).
- **Atividade de alta frequência** (`satelites/atividade`): nowcast mensal do IBC-Br por vendas de diesel (ANP), produção de veículos e emplacamentos, com os dias úteis; índice de difusão e carga semanal de energia (ONS). Sem tunes (`.github/workflows/satelite-atividade.yml`).
- **Safra e PIB agro** (`satelites/safra`): agropecuária dos quatro trimestres do ano pela estimativa mensal do LSPA (23 lavouras, pesos da PAM, calendário de colheita) e uma ponte com o valor adicionado; contribuição ao PIB. Sem tunes; alimenta a agropecuária do bloco a jusante de demanda e oferta (`.github/workflows/satelite-safra.yml`).
- **Commodities e IGPs** (`satelites/igp`): IC-Br total e por grupo em reais e em dólares; IGP-M até dezembro do ano seguinte por uma ponte com o IC-Br em reais e o IPCA, com câmbio e IPCA do Focus ou da casa. Sem tunes (`.github/workflows/satelite-igp.yml`).

- **Curva de juros** (`satelites/curva`): curvas prefixada e real do Tesouro Direto pelo Nelson-Siegel, prêmio de prazo em relação à Selic esperada no Focus e inflação implícita. Mede, não sugere tunes; o prêmio alimenta os juros de mercado a jusante (`.github/workflows/satelite-curva.yml`).

- **Crédito e condições financeiras** (`satelites/credito`): índice de condições financeiras (spread, inadimplência, concessões reais, crédito/PIB) e a parte dele além da Selic; spread médio projetado pelo repasse da Selic (Focus ou casa). Sugere o spread (`SPR`) dos oito próximos trimestres (`.github/workflows/satelite-credito.yml`).

- **Fiscal** (`satelites/fiscal`): primário estrutural (elasticidade ao hiato do IBC-Br), impulso fiscal e trajetória do primário do setor público consolidado com convergência parcial ao resultado efetivo projetado na LDO (`satelites/fiscal/premissas.toml`), entre os cenários de inércia e de metas; dívida bruta por r − g. Sugere o primário (`PRIM_T`) dos oito próximos trimestres; modo condicionado ao hiato, à Selic, ao IPCA e ao PIB da casa. Compara com a LDO e o Focus (`.github/workflows/satelite-fiscal.yml`).

- **Premissas externas — EUA** (`satelites/externo`): trajetórias para fed funds, CPI e hiato dos EUA a partir das medianas do FOMC (Summary of Economic Projections) e do PIB potencial do CBO, via FRED. Fed funds interpolado até as medianas de fim de ano e de longo prazo; CPI = inflação PCE do FOMC + diferença média CPI − PCE dos últimos 10 anos; hiato a partir do último observado (PIB sobre o potencial do CBO), fechando em linha reta até o 1º tri seguinte ao último ano do FOMC (ADR 0083); no ano corrente, o trimestre que falta fecha o ano dado o realizado. Sem avaliação fora da amostra: são premissas de fontes oficiais. Edição nova quando as trajetórias mudam (`.github/workflows/satelite-externo.yml`).

**Tunes.** Cada tune é exato e usa o choque da própria equação (Selic → choque de política, IPCA → choque de Phillips etc.). O choque é escolhido trimestre a trimestre e não é antecipado pelos agentes. Dois tunes no mesmo trimestre não podem usar o mesmo choque (ex.: IPCA 12 meses e IPCA trimestral).

## Dados

| Variável | Fonte |
|---|---|
| PIB dessazonalizado | BCB SGS 22109 |
| IPCA dessazonalizado | IBGE SIDRA 118 (reserva: SGS 433 dessazonalizado no pipeline) |
| Desemprego e capacidade (coletados, fora do filtro) | IBGE SIDRA 6381 (PNAD Contínua; reserva SGS 24369), BCB SGS 10777 (PME), BCB SGS 28561 (utilização da capacidade, dessaz.) |
| Grupos do IPCA (núcleo) | BCB SGS 27863 (industriais), 10844 (serviços), 27864 (alimentação no domicílio), 4449 (administrados) |
| Selic | BCB SGS 4189 |
| Câmbio R$/US$ | BCB SGS 3698 (PTAX venda, média mensal) |
| Fim do ano já conhecido (só na tabela anual) | BCB SGS 432 (meta Selic) e 1 (PTAX diária); IBGE SIDRA 5932 (PIB no ano) |
| PIB sem ajuste sazonal (tabela anual) | IBGE SIDRA 1620 |
| Meta percebida | BCB Focus, IPCA 3 anos à frente (Olinda) |
| Focus 12 meses | BCB Focus, IPCA 12 meses à frente, suavizada (Olinda) |
| Spread médio do crédito | BCB SGS 20783 (total, média do trimestre) |
| Curva de juros (satélite e juros de mercado) | Tesouro Direto, preços e taxas (Tesouro Transparente, dados abertos) |
| Primário do setor público consolidado | BCB SGS 5793 (NFSP primária em 12 meses, % do PIB, sinal trocado) |
| Dívida bruta do governo geral | BCB SGS 13762 (DBGG, % do PIB) |
| Meta do CMN (referência e reserva) | em `qpm/dados.py` |
| PIB e PIB potencial dos EUA | FRED GDPC1, GDPPOT (CBO) |
| CPI dos EUA | FRED CPIAUCSL |
| Fed funds | FRED FEDFUNDS |

O câmbio real é bilateral: PTAX × CPI dos EUA / IPCA. Amostra a partir de 2004T1.

## Rodar localmente

```
pip install -r requirements.txt
python -m pytest -q              # testes (sem rede; paridade com o JS, se houver node, e documentação)
python -m qpm.rodada --forcar    # baixa dados e grava vintage
python -m qpm.congelar rodadas/<arquivo>.json
python -m qpm.publicar && python -m http.server -d site
```

## Documentação

`docs/` segue o Diátaxis (tutorial, guias, referência e explicação) e tem os ADRs em `docs/adr/`. O site é feito com MkDocs + mkdocstrings e publicado em `/docs/`, junto com o painel. As tabelas de calibração, choques, equações e tunáveis são geradas do código (`mkdocs_hooks.py`). Toda mudança no programa atualiza a documentação no mesmo commit; os testes e o `mkdocs build --strict` acusam o que faltar.

```
pip install -r requirements-docs.txt
mkdocs serve
```

## Configuração do repositório (uma vez)

- *Settings → Pages → Source*: **GitHub Actions**.
- *Settings → Actions → General → Workflow permissions*: **Read and write**.
- Rodar *Actions → Rodada automática → Run workflow* com "forçar" para criar a primeira vintage.
- Recomendado: criar o secret `FRED_API_KEY` (chave gratuita em fred.stlouisfed.org). Sem ela, o pipeline usa o CSV público do FRED, que às vezes não responde a servidores do GitHub. Se a fonte falhar, a rodada usa a última cópia baixada em `dados/cache/` e registra isso nas fontes da vintage.

## Cenários para clientes

Desde a 1.24.0, cada rodada congelada traz tabelas anuais no formato de cada cliente (energia, varejo, crédito), montadas da casa e dos blocos a jusante e configuradas em `blocos/cenarios.toml` (ADR 0055). Aparecem no relatório da rodada e no painel.

## Limites desta versão

- **Parâmetros e desvios estimados juntos.** Desde a 1.18.0, 17 parâmetros estruturais e os desvios dos choques são estimados juntos por máximo a posteriori, com a calibração anterior como priori e uma janela reservada (2023–2026) para o teste fora da amostra (ADR 0046); a regra de Taylor e os estados estacionários seguem calibrados, depois de testados na 1.28.0 (ADRs 0065 e 0066). Antes, os desvios eram estimados à parte desde a 1.9.0 (ADR 0033). O teste da IS mostrou viés de ~1,5 p.p. para cima no PIB a 4 trimestres: o modelo fechava o hiato rápido demais depois de recessões (2017–19). Na 0.7.0, o potencial ficou mais flexível (ver Filtro), o que reduziu o viés; um modelo mais robusto do hiato é o próximo passo.
- **Antecipação total ou nenhuma.** Um tune é surpresa ou conhecido desde o início da projeção (1.7.0); ainda não há antecipação parcial.
- **Petróleo fora do modelo.** O satélite externo cobre só os EUA; Brent e o bloco de energia ficam para a próxima fase.
- **Núcleo com pesos fixos.** Industriais e serviços são agregados com os pesos de ago/26 em toda a amostra, e o núcleo é dessazonalizado pelo pipeline, não pelo IBGE.
- **Sem bloco de energia e sem cenários alternativos.** Estão no plano das próximas fases. O leque de incerteza (1.3.0) usa os desvios estimados dos choques desde a 1.9.0, mas não inclui a incerteza dos parâmetros.

O plano está em [`ROADMAP.md`](ROADMAP.md): satélites usáveis de forma independente em sete temas (preços, atividade, monetário, externo, fiscal, energia, hiato e riscos), blocos centrais novos (leque de incerteza, decomposição por choques, choques antecipados, energia, fiscal, expectativas) e blocos a jusante (definições de mercado, PIB nominal, trabalho, fiscal, energia, contas externas).

