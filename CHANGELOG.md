# Changelog

## 1.41.0 — 2027-01-01

- **Desemprego neutro tunável** (`UNR_BAR`, ADR 0085). A premissa da casa é 5,5%, contra 6,6% estimados pelo modelo base, que não muda. Com o PIB do trimestre fixado, um desemprego neutro menor reduz o hiato.

## 1.40.0 — 2027-01-01

- **Potencial e hiato pela função de produção** (ADR 0084): o crescimento potencial passa a ser a soma de produtividade, capital e força de trabalho, e o desemprego neutro entra no nível. Desocupação, utilização da capacidade, capital e força de trabalho entram no filtro. A revisão do hiato na ponta cai de 1,73 para 0,53 p.p. O erro do PIB em 4 trimestres cai desde 2012 (3,13 para 2,60 p.p.) e sobe em 2022–25 (0,93 para 1,36).
- **Parâmetros reestimados sem a pandemia**: o peso do hiato dos EUA cai de 0,216 para 0,062, e a persistência do hiato sobe de 0,75 para 0,92.
- **Muda a leitura de hoje:** hiato do 3º trimestre de 2026 de +0,4% para +1,5%; PIB da base em 2027 e 2028 de 1,3% e 2,1% para 0,8% e 1,5%.
- **Painel:** produtividade, capital, força de trabalho e desemprego neutro na tela da rodada.
- **Satélite de hiato:** "QPM sem os fatores" no lugar do multivariado.

## 1.39.0 — 2027-01-01

- **Hiato dos EUA fecha no satélite de premissas externas** (ADR 0083): em linha reta, até o 1º trimestre seguinte ao último ano do FOMC. Antes, acumulava a diferença entre o crescimento do FOMC e o potencial do CBO e só crescia (2,0% no fim de 2026, 2,8% em 2030), o que levava o PIB da casa a 3,2% em 2028.

## 1.38.0 — 2026-12-31

- **CPI dos EUA de mês sem divulgação** (ADR 0082): o mês que falta recebe a média dos dois anteriores. Sem outubro de 2025, o 1º trimestre de 2026 era comparado com o 3º de 2025 e anualizado como um trimestre só (6,0% no lugar de 3,9%). O juro neutro estimado sobe 0,05 p.p., e a Selic projetada muda até 0,03 p.p. Vale também para o satélite EUA.
- **Variação trimestral do CPI dos EUA** não atravessa mais um trimestre sem dado.

## 1.37.1 — 2026-12-29

- **SGS em janelas não perde mais um pedaço em silêncio**: quando o BCB devolvia página de erro numa das janelas de 5 anos, `sgs_janelas` seguia sem ela. Agora pede de novo e, se não vier, falha, e a coleta usa a cópia local. Vale para a meta Selic (Copom) e a PTAX diária (câmbio).
- **Série do SGS sem o começo** conta como download incompleto, como já contava a que perdia o fim.
- **Satélite Copom**: se a amostra não começa em 2006, para e diz onde começa cada série, em vez de estimar com menos reuniões ou quebrar dentro do probit.

## 1.37.0 — 2026-12-24

- **PIB anual na definição do IBGE** (ADR 0081): encadeia a série sem ajuste sazonal e soma o efeito do dia a mais dos anos bissextos. O erro da conversão para o ano seguinte cai de 0,22 para 0,07 p.p. Muda a tabela anual, sobretudo 2028 e 2029; a trajetória trimestral não muda.
- **PTAX do mês em curso na borda** (ADR 0080): o câmbio do trimestre usa os dias já publicados e a última cotação nos que faltam. O erro da média do trimestre cai de 2,9% para 1,6% no segundo mês e de 1,6% para 0,5% no terceiro. A base passa a acompanhar o dólar do dia.

## 1.36.0 — 2026-12-24

Segunda parte da revisão com a lente do analista: o dia a dia na montagem.

- **O ano sempre à vista:** a barra fixa da montagem mostra IPCA, PIB, Selic e câmbio dos três primeiros anos, com a diferença contra a base.
- **De onde vem a sua versão:** tunes e efeito de cada satélite sobre o IPCA e a Selic, com botão para retirar, aviso de edição mais nova e a lista dos satélites não usados no trimestre corrente. O resultado congelado grava o efeito por origem (`origens`, `qpm.decomposicao.por_origem`) e o relatório traz a tabela.
- **Erro de digitação:** um tune que exige mais de 6 desvios-padrão avisa na hora e, sem motivo escrito, não deixa fechar a rodada.
- **Nomes:** o painel sugere um nome livre para a rodada (`2026-12-7`) e avisa se já existir; as listas mostram a nota e o número de tunes. A lista de vintages diz o que cada uma mudou na base e esconde as que não mudaram nada.
- **Rascunho:** o texto diz se ele está salvo, se foi recuperado ou se o navegador não deixou salvar.
- Um tune de satélite editado à mão perde o motivo automático, que não valia mais.

## 1.35.0 — 2026-12-24

Primeira parte da revisão com a lente do analista: números defensáveis.

- **O dado conhecido entra na tabela anual** (ADR 0079): meta Selic depois do último Copom do ano, PTAX de dezembro e, nos anos fechados, PIB do IBGE. O "realizado" passa a ser o realizado. A projeção trimestral não muda.
- **IPCA do ano corrente:** o painel e o relatório mostram quanto a projeção exige dos meses que faltam e avisam quando é improvável.
- **Aviso "Vale revisar":** compara a base de hoje com a da época do congelamento, e a casa com o que já se sabe. Antes media o efeito dos tunes e aparecia quase sempre.
- **Arredondamento:** relatórios e cenários arredondam como o painel (`fpas.formato`); o mesmo número não aparece mais com valores diferentes.

## 1.34.2 — 2026-12-24

- **Resultado congelado não é sobrescrito**: `qpm.congelar` recusa uma rodada que já tem resultado. Para conferir uma mudança, `--saida <pasta>` grava à parte.
- **IBGE**: o erro 403 do SIDRA passa a ter nova tentativa.
- Testes para o relatório da rodada e a publicação do painel.
- Removidas duas funções sem uso (`leque.condicionar` e `ajusta_eventos`, no satélite de IPCA). Os números não mudam.

## 1.34.1 — 2026-12-24

- **Versões fixas das bibliotecas** (ADR 0078): `requirements.txt` e `requirements-docs.txt` passam a trazer a versão exata de todas, inclusive as indiretas, gerados de `requirements*.in`. São as versões que o Actions já usava: nenhum número muda.

## 1.34.0 — 2026-12-24

Correções da revisão geral de código.

- **Chave de API fora das mensagens de erro**: a falha de um download do FRED levava o endereço com a chave para as fontes da vintage, que são públicas. Agora a chave sai mascarada. O histórico foi conferido e nenhuma chave foi publicada.
- **Congelamento**: com vários envios seguidos, o GitHub descarta a execução do meio e a rodada ficava sem resultado. O workflow agora congela também as pendentes (`python -m qpm.congelar --pendentes`).
- **Cópias locais**: um download vazio ou menor que a cópia conta como falha e não a substitui mais.
- **Brent na borda** (ADR 0077): entra com o trimestre em curso, pela média dos meses já disponíveis. Antes só entrava no primeiro dia do terceiro mês, como se o trimestre tivesse fechado.
- **Assinatura da vintage**: inclui o filtro e as contas de `qpm/rodada.py`. Antes, uma mudança neles não gerava vintage.
- **Congelar sobre vintage antiga**: usa as variáveis, os choques e as unidades da própria vintage, como o painel.

## 1.33.0 — 2026-12-23

- **Sugestão única do não-núcleo** (ADR 0076): alimentos e administrados saem juntos, pelo satélite de administrados. Antes, cada um sugeria a mesma variável, e aplicar os dois deixava só o último. O satélite de alimentos deixa de sugerir sozinho.
- `python -m analises.teste_nao_nucleo`: a combinação erra menos que cada satélite sozinho, mas não supera um AR(1) do não-núcleo inteiro.
- `ROADMAP.md` e `CLAUDE.md` atualizados: itens já feitos deixam de aparecer como pendentes, com uma seção do que está em aberto.

## 1.32.2 — 2026-12-23

- **Focus**: nova tentativa quando a API do Banco Central devolve uma página de erro no lugar dos dados.
- **Hiato**: a nota da tabela citava o nome da vintage e fazia gravar uma edição por vintage.

## 1.32.1 — 2026-12-23

- Um site que deixa de responder, ou volta, não gera edição nova se o resultado for o mesmo.
- **Cópias locais do SGS**: satélites que pedem a mesma série com inícios diferentes encurtavam e alongavam a mesma cópia. Agora ela guarda o início mais antigo, e quem usa recebe só o período que pediu.

## 1.32.0 — 2026-12-23

- **Satélites só gravam edição com resultado novo** (ADR 0075): mudança de código com os mesmos números não regrava relatórios e gráficos. O hiato deixa de gravar uma edição por vintage quando a base é a mesma.
- **Nowcast do PIB, correção**: o modelo de fatores dava resultados um pouco diferentes a cada máquina, porque o filtro de Kalman multivariado perdia precisão e a estimação parava em pontos distintos. Passa a usar o filtro univariado.

## 1.31.3 — 2026-12-23

- **Dados brutos**: num clone raso, `fpas.brutos` devolvia os dados do commit mais antigo do clone para as vintages sem manifesto, sem avisar. Agora recusa e pede `git fetch --unshallow`.
- **Correção ao ADR 0072**: a conferência citada lá, de 151 arquivos na vintage 2026-12-14-8, foi feita num clone raso e está errada. Essa vintage tem 17 arquivos. A cobertura cresce com o projeto: nenhum em 13/12/2026, 9 a 21 em 14/12, 32 a 100 em 15/12, 151 desde 17/12 e 180 desde 23/12.

## 1.31.2 — 2026-12-23

A rodada automática levou 28 minutos quando o executor do GitHub não alcançou o gov.br.

- Site que não responde ganha uma única tentativa curta no resto da execução.
- Arrecadação federal: só procura o mês anterior quando o arquivo do mês não existe, e não em qualquer falha.
- Limite de 45 minutos também na rodada.

## 1.31.1 — 2026-12-23

Coleta mais rápida quando um site não responde. O satélite de administrados chegou a levar 36 minutos no Actions por isso.

- Falha de um arquivo da ANP vale para os dois produtos, com duas tentativas de 60 segundos em vez de quatro de 120.
- Recusa do site (401, 403, 404 e 410) não é repetida: vai direto para a cópia local.
- Tabelas encerradas do IPCA no SIDRA (2938 e 1419) são lidas da cópia.

## 1.31.0 — 2026-12-23

Fase 7 concluída, com as fontes liberadas depois da 1.30.0. O modelo e a base não mudam.

- **Bandeiras** (ADR 0073): dados abertos da Aneel no lugar da tabela digitada. RMSE da energia elétrica de 2,95 p.p., contra 3,13.
- **Receita líquida do governo central** (ADR 0073): Resultado do Tesouro Nacional, ao lado da arrecadação federal, nas contas fiscais.
- **Função de produção** (ADR 0073): estoque de capital do Ipea.
- **China** (ADR 0074): nowcast do PIB testado e não adotado; dados recentes da OCDE no satélite de economia global.
- **Ipeadata** por https.
- **Workflows**: seis tentativas de push, com espera aleatória. Com muitos satélites gravando juntos, três não bastavam.

## 1.30.0 — 2026-12-23

Fase 7D concluída, menos o nowcast da China (itens 7.18 e 7.19). O modelo e a base não mudam.

- **Hiato** (ADR 0069): função de produção como sexta medida, com capital por inventário perpétuo.
- **Nowcast do PIB** (ADR 0070): modelo de fatores de frequência mista, que concorre à preferência. Com 1 mês de informação, RMSE de 0,64 contra 0,69 da melhor bridge; passa a ser o preferido no 2026T4.
- **Contas fiscais** (ADR 0071): arrecadação federal pela elasticidade ao PIB nominal (1,11), em R$ bilhões e % do PIB, sem efeito no primário.
- **Commodities e IGPs** (ADR 0071): preços ao produtor do IBGE por categoria, no lugar do IPA por estágio.
- **Coleta**: limite de tempo total por download em `fpas.dados`, porque o anterior só valia por leitura e um servidor lento prendia o satélite. Os workflows dos satélites param em 45 minutos.
- **Dados brutos** (ADR 0072): `brutos.json` em cada vintage e `python -m fpas.brutos` para recuperar as séries como eram.

## 1.29.0 — 2026-12-23

Fase 7D, preços e energia (itens 7.13 a 7.17). O modelo e a base não mudam.

- **Três satélites de preços** (ADR 0067), sobre a base comum `satelites/precos_comum.py`: alimentos, administrados (por item) e serviços e salários. Cada um troca o próprio grupo na projeção do satélite de IPCA e sugere `DLA_CPIN` ou `DLA_CPIX` por quatro trimestres. Os três erram menos que o AR(1) e que o satélite de IPCA em 1 e 2 trimestres; nos administrados, a diferença não é estatisticamente significativa.
- **Eletricidade** (ADR 0068): bandeira tarifária da Aneel e devolução do bônus de Itaipu no lugar da hidrologia. RMSE de 3,13 p.p. contra 3,94 da média do mês.
- **Combustíveis** (ADR 0068): mês em curso pelo preço semanal de produtor da ANP e defasagem contra a paridade de importação.
- **Premissas digitadas**, a atualizar: bandeiras e bônus em `satelites/eletricidade/premissas.toml`; tributos e subvenções em `satelites/combustiveis/premissas.toml`.
- `tests/test_precos.py`.

## 1.28.0 — 2026-12-23

Fase 7C concluída: r − g e regra de Taylor testados e mantidos calibrados. O modelo e a base não mudam.

- **r − g** (ADR 0065): prêmio e crescimento de longo prazo e reação do primário à dívida estimados juntos. Os dados quase não os identificam; o primário melhora, a Selic piora. Testado também um ajuste médio da dívida, que não se distingue de zero.
- **Regra de Taylor** (ADR 0066): a estimada descreve melhor o passado, mas não prevê melhor.
- `analises/teste_nucleo_7c.py`: avaliação recursiva, com reestimação a cada dois anos.
- `analises/rapido.py`: solução e verossimilhança cerca de seis vezes mais rápidas, só para as estimações, com teste de igualdade com a produção.
- `analises/estimacao_conjunta.py`: aceita estados estacionários e parâmetros derivados e calcula a incerteza. As prioris voltam a ser centradas na calibração anterior à 1.18.0: rodar de novo o teste contava os dados duas vezes. Os parâmetros em uso não são afetados.

## 1.27.1 — 2026-12-23

Correção da leitura dos arquivos Excel da EIA no Actions.

- Faltava no `requirements.txt` um leitor de Excel: o Brent diário (`RBRTEd.xls`) e o STEO (`STEO_m.xlsx`, satélite de petróleo) caíam sempre na cópia local. Entra o `python-calamine`, que lê os dois formatos, agora pedido explicitamente nas duas leituras.
- `tests/test_leitura_excel.py`: o leitor está instalado e declarado, e toda leitura de Excel o usa.

## 1.27.0 — 2026-12-23

Fase 7B concluída: interface por telas (ADR 0064). O modelo e as projeções não mudam.

- **Projeção da casa** é a tela inicial, só com a rodada congelada. A base e o Focus aparecem quando escolhidos; rodadas antigas abrem no mesmo formato.
- **Modelo base**, aba nova: a vintage pura, atual ou antiga, com hiatos, tendências, equilíbrios, decomposição e o que mudou.
- **Satélites por tema**, em sete sub-abas (`fpas.satelite.TEMAS`), separando os que sugerem tunes dos que monitoram. Endereço direto por `#sat-<chave>`.
- **Sugestões na grade de tunes**, sob cada variável, por fonte e trimestre, com banda; aplica e retira por célula, linha ou grupo.
- **Tela da rodada**: todas as variáveis por trimestre, 4º trimestre e média do ano; tunes com a origem; comparação com a base da rodada, a base de hoje, a rodada anterior e o Focus; CSV com tudo o que o resultado guarda.
- Correção: nos gráficos da casa, a meta percebida, o núcleo e o juro neutro projetados vinham da base do modelo; agora são os da própria rodada.
- `tests/test_interface.py`: estrutura das telas e médias por ano.

## 1.26.0 — 2026-12-23

Fase 7A concluída: câmbio (ADRs 0059 a 0063). Cinco testes fora da amostra; nenhum muda as sugestões nem o modelo.

- **Modo condicionado no satélite de câmbio** (`satelites/cambio/condicionado.py`): câmbio real de equilíbrio (BEER) com a Selic, a inflação, o PIB e os EUA da casa, contribuição de cada fundamento e comparação com o câmbio da casa. É conferência, sem sugestão de tune. Roda depois de cada congelamento.
- **Fundamentos projetados** (ADR 0059): não melhoram o BEER fora da amostra; a produtividade projetada piora (RMSE de 15,7% contra 14,6% em 4 trimestres).
- **BEER multilateral** (ADR 0060): cointegração mais fraca (ADF −3,95 contra −4,18) e erro sem diferença significativa.
- **Combinação com pesos** (ADR 0061): não bate a média simples (p de 0,12 ou mais).
- **Risco-país** (ADR 0062): o EMBI+ acabou em jul/2024; explica o câmbio no mesmo trimestre, mas não ajuda a prever.
- **BEER no filtro** (ADR 0063): piora a revisão do hiato do câmbio e o PIB de 1 trimestre.
- `analises/teste_cambio_7a.py`: os cinco testes, reproduzíveis. A edição diária do câmbio registra a vintage usada (`dados.vintage`).

## 1.25.3 — 2026-12-23

- **Correção na automação:** o workflow do satélite de trabalho executava o satélite de PIB desde a 1.5.0, e a edição de trabalho só mudava quando gravada fora da agenda. Agora executa `satelites.trabalho.rodar`. Um teste novo confere que cada workflow de satélite roda o satélite cuja saída grava. O modelo não muda.

## 1.25.2 — 2026-12-23

- **Documentação:** mapa de dependências entre satélites e QPM (`docs/referencia/mapa-de-dependencias.md`): insumos da rodada, tunes, variáveis da casa lidas no modo condicionado, ligações de código e calibração, e ciclos possíveis (IPCA, Copom, crédito e fiscal, sempre pela casa). O modelo não muda.

## 1.25.1 — 2026-12-23

- **Correção na automação:** rodada, satélites e congelamento fazem checkout da ponta do branch, e não do commit do disparo. Quando dois gatilhos vinham juntos (satélite e agenda), a segunda execução não via a vintage da primeira, gravava outra com o mesmo nome e o push falhava por conflito. O modelo não muda.

## 1.25.0 — 2026-12-17

Fase 6 concluída: energia no QPM, nos satélites e a jusante (ADRs 0056 a 0058). Com ela, o roadmap original está completo.

- **Bloco de petróleo no QPM:** Brent (`L_POIL`, observável e tunável em US$/barril) com a variação real em AR(1); a variação real do Brent em reais entra no não-núcleo com `a_oil` = 0,023, calibrado pelos repasses de gasolina, diesel e gás de botijão desde mai/2023 e pelos pesos no IPCA. Pseudo-OOS: IPCA em 4 trimestres de 1,41 para 1,38 p.p. (p = 0,07). Mudança de modelo: vintage nova.
- **Satélite de petróleo:** Brent pelo STEO da EIA com cenários; sugere `L_POIL`.
- **Satélite de combustíveis:** repasse do Brent em reais aos combustíveis do IPCA e contribuição ao IPCA até dezembro do ano seguinte.
- **Satélite de eletricidade:** reservatórios do SIN e energia elétrica no IPCA nos próximos 3 meses (monitor; não bate a média do mês).
- **Energia a jusante:** demanda de diesel, ciclo Otto e carga de energia pelas elasticidades ao PIB e preços de combustíveis do satélite; no relatório, no painel e no cenário do cliente de energia.
- Coleta: `qpm.dados.brent_diario` (EIA, com cópia local); a base da rodada ganha `BRENT` e `L_POIL`. `qpm.modelo.NIVEIS_LOG` e `niveis_log` no estado, para o painel tratar o Brent como o câmbio.

## 1.24.0 — 2026-12-17

Fase 5 concluída: blocos centrais testados (ADR 0054) e cenários para clientes (ADR 0055).

- **Bateria de variantes do núcleo** (`analises/teste_fase5.py`): mercado de trabalho no filtro, primário de equilíbrio mais baixo ou mais persistente, prêmio mais alto e juro real pela expectativa de mercado, em pseudo-OOS 2012T4–2025T3. Nenhuma entra: trabalho no filtro piora o PIB; primário de equilíbrio mais baixo prevê melhor o primário, mas a dívida da base deixa de estabilizar com o r − g do modelo; o prêmio mais alto só reduz em parte o viés da Selic de 2023–26 e piora PIB e primário; a expectativa de mercado quase não muda nada. O modelo não muda.
- **Cenários para clientes** (`blocos/cenarios.py`, `blocos/cenarios.toml`): tabelas anuais de energia, varejo e crédito montadas da casa e dos blocos a jusante; no resultado congelado (`cenarios`), no relatório e no painel.

## 1.23.0 — 2026-12-17

Fase 5: satélites de hiato, recessão e economia global (ADRs 0051 a 0053).

- **Conjunto de estimativas do hiato** (`satelites/hiato`): cinco medidas (QPM, multivariado, HP, NUCI, desemprego), faixa, revisão na ponta e teste na previsão do núcleo. Nenhuma bate a média histórica na previsão da variação do núcleo em 4 trimestres; a NUCI é a que menos revisa (0,99 p.p. contra 1,46 do QPM).
- **Risco de recessão** (`satelites/recessao`): logits com as recessões do Codace; Brier fora da amostra de 0,128 contra 0,180 da frequência no trimestre seguinte e 0,224 contra 0,243 em 4 trimestres.
- **Economia global além dos EUA** (`satelites/mundo`): WEO do FMI para China, área do euro, mundo e EUA, e dados recentes da área do euro pelo FRED; premissa.

## 1.22.0 — 2026-12-17

Fase 4 concluída: satélite de atividade de alta frequência (ADR 0050).

- **Satélite de atividade** (`satelites/atividade`): nowcast mensal do IBC-Br sem ajuste (variação anual) por pontes diretas com vendas de diesel (ANP), produção de veículos (Anfavea) e emplacamentos (Fenabrave), mais os dias úteis; o mês pendente usa o modelo mais completo com dado. Índice de difusão de cinco indicadores e carga de energia semanal do ONS.
- **Avaliação fora da amostra** desde 2012: RMSE a 1 mês de 1,21 p.p. (diesel e veículos) contra 2,28 do passeio aleatório; a 2 meses, 1,39 contra 2,20.
- **Sem ligação com o satélite de PIB:** completar o IBC-Br dessazonalizado com estes indicadores não melhorou o trimestre em relação ao autorregressivo atual.
- `atividade_modelo.dias_uteis`: dias úteis com os feriados nacionais (inclusive carnaval, Sexta-Feira Santa e Corpus Christi).

## 1.21.0 — 2026-12-17

Fase 4: satélite de safra e PIB agro (ADR 0049).

- **Satélite de safra** (`satelites/safra`): estimativa mensal do LSPA para 23 lavouras, pesos do valor da produção da PAM e calendário de colheita fixo, que dão a variação das lavouras em cada trimestre; ponte para o valor adicionado da agropecuária (`va = 0,48 + 0,68·lavouras`, R² de 0,62) e contribuição ao PIB.
- **Avaliação fora da amostra** com a estimativa de cada mês do LSPA desde 2010: RMSE trimestral de 5,7 p.p. com o LSPA de janeiro e 4,7 p.p. com o de novembro, contra 7,5 p.p. da média histórica (DM com p < 0,01).
- **Demanda e oferta:** a agropecuária dos trimestres que o satélite cobre vem da última edição dele (`demanda_oferta.ler_safra`); o resto, pela média histórica.
- **Rodada:** o satélite entra na assinatura (`SATELITES_DA_RODADA`) e dispara a rodada ao terminar.
- Coleta: `fpas.dados.sidra` e `tabela_sidra` (API do SIDRA, com cópia local da tabela).

## 1.20.0 — 2026-12-17

Satélite de câmbio com opções de projeção (ADR 0048).

- **Quatro opções** para o câmbio médio dos oito trimestres depois do corrente (`satelites/cambio/projecao.py`): passeio aleatório; a termo, pela paridade coberta com a curva prefixada do Tesouro e os Treasuries; **BEER**, câmbio real de equilíbrio por MQO dinâmico sobre termos de troca, produtividade relativa, ativos externos líquidos e diferencial de juro real, com correção de erros; e a combinação das três.
- **Avaliação fora da amostra** na edição (origens desde 2012T4, Diebold-Mariano contra o passeio). Em 4 trimestres: passeio 15,0%, a termo 14,7%, BEER 14,6%, combinação 14,3%; nada significativo a 5%.
- **`L_Z_BAR` tunável** (choque `SHK_L_Z_BAR`): a opção BEER sugere o câmbio real de equilíbrio no primeiro trimestre da projeção. `L_Z` e `L_Z_BAR` entram nas séries do painel.
- **Sugestões por opção:** campo `opcao` em `fpas.satelite.sugestao`; o painel agrupa por satélite e opção.
- Coleta: `fpas.dados.ipeadata` e `serie_ipeadata` (API OData do Ipeadata, com cópia local).

## 1.19.1 — 2026-12-17

- **Correção:** com muitos tunes, **Enviar para congelar no GitHub** falhava porque o conteúdo ia no endereço (erro "URI too long"). Acima de 6.000 caracteres, o painel copia o conteúdo e abre o editor só com o nome do arquivo; se não der para copiar, baixa o arquivo para envio pelo **Upload files**. O arquivo da rodada passou a ter um tune por linha (mais curto e com diff legível).

## 1.19.0 — 2026-12-16

Fechamento da revisão geral de 16/12/2026 (ADR 0047).

- **Rodada encadeada nos satélites:** o workflow da rodada dispara também quando terminam os satélites de trabalho, de curva e de contas externas (`workflow_run`), além dos horários; as últimas edições deles entram na assinatura da vintage (`rodada.SATELITES_DA_RODADA`).
- **Motivo da vintage:** `assinaturas.json` com o hash de cada componente (`dados`, `satelites`, `codigo`) e `motivo` no estado (`rodada.partes_da_assinatura`, `rodada.motivo`).
- **Vereditos dos 19 ADRs "a revisar"** (0001–0019) e pontos em aberto (primário de equilíbrio, viés da Selic, opção B da cunha, repositório público) no ADR 0047 e no ROADMAP.
- Análises: rótulos da variante em uso lidos da calibração (`teste_inflacao`, `teste_curva_is`).
- Demanda e oferta a jusante: R² indefinido (`None`) para série constante, sem aviso de divisão por zero.

## 1.18.0 — 2026-12-16

Revisão geral de 16/12/2026, item 3: estimação conjunta do núcleo, com janela reservada.

- **Estimação conjunta** (ADR 0046, `analises/estimacao_conjunta.py`): máximo a posteriori de 17 parâmetros estruturais e dos desvios dos choques, com prioris centradas na calibração anterior; regra de Taylor e estados estacionários fixos. Verossimilhança de −1.718,1 para −1.579,4.
- **Janela reservada** (`analises/teste_estimacao.py`): estimado até 2022T4, avaliado nas origens 2022T4–2025T3 com Diebold-Mariano. IPCA em 4 trimestres de 1,12 para 0,96 p.p.; PIB de 1,04 para 0,93; Selic de 1,20 para 1,30; nada significativo com 12 origens.
- Principais mudanças: a4 0,25 → 0,04; ρn 0,60 → 0,19; a3 0,75 → 0,49; b2 0,15 → 0,09; b3 0,05 → 0,22; e1 0,40 → 0,24; c_cred 0,02 → 0,008; ρe12 0,50 → 0,64; inovação da cunha do Focus 1,34 → 0,47.
- Na base de 16/12: IPCA de 2027 de 4,14% para 4,52%; Selic no fim de 2027 de 12,50% para 13,04%; hiato do 3T26 de −0,7% para +0,4%.

## 1.17.0 — 2026-12-16

Revisão geral de 16/12/2026, item 4: âncora do BC.

- **Meta efetiva do BC** (ADR 0045): a regra de Taylor reage ao núcleo esperado contra `(1 − k_meta)·meta percebida + k_meta·meta do CMN`, com `k_meta` = 0,5 (até a 1.16.0, só a meta percebida). Com a meta percebida acima da do CMN, o BC do modelo aperta mais, sem ignorar as expectativas.
- **Meta do CMN no modelo**: `D4L_CPI_META`, observável em passeio aleatório (choque calibrado de 0,10 p.p.), tunável. A meta percebida volta à meta do CMN do momento, não mais a 3% fixos; sai `pi_ss`.
- Os dados não escolhem `k_meta` (verossimilhança e erros fora da amostra praticamente iguais de 0 a 1, `analises/teste_ancora.py`): o Focus de 3 anos ficou quase sempre perto da meta. Escolha do coordenador.
- Na base de 16/12: IPCA de 2027 de 4,31% para 4,14% e de 2028 de 4,11% para 3,79%; Selic no fim de 2027 de 12,58% para 12,50%; hiato de 2027 de −0,80% para −0,97%.

## 1.16.0 — 2026-12-16

Revisão geral de 16/12/2026, item 5 (opção A): cunha do Focus 12 meses persistente.

- **Cunha persistente** (ADR 0044): `E12 = D4L_CPI{+4} + W_E12`, com `W_E12 = rho_e12·W_E12{-1} + SHK_E12`. A cunha só descreve o Focus (não entra no juro real nem na meta percebida). Na projeção, a distância entre o Focus e o modelo fecha aos poucos, em vez de sumir no primeiro trimestre.
- `rho_e12` = 0,5 pela verossimilhança (perfil com os desvios reestimados: −1.826,5 com ρ = 0, −1.815,6 com 0,5); desvio da inovação reestimado de 1,52 para 1,34. Os demais desvios ficam como estavam.
- Teste fora da amostra (`analises/teste_cunha.py`): o Focus projetado erra bem menos no trimestre seguinte (1,82 para 0,85 p.p.); IPCA, Selic e PIB praticamente iguais.
- Na base de 16/12: o Focus 12 meses projetado vai de 5,1% no 4T26 a 4,6% no 1T27 (antes, 4,3%); IPCA de 2027 de 4,4% para 4,3%.

## 1.15.1 — 2026-12-16

- **Correção:** o congelamento (`qpm.congelar`) quebrava em vintages anteriores à 1.10.0, que não têm as variáveis e os choques do bloco fiscal, do Focus 12 meses e do spread: `rodada.series_exibidas` e `decomposicao.grupos_indices` usavam a lista do modelo atual. Agora usam só o que existe na vintage, como o painel. As rodadas de 14 e 15/12 se refazem igual ao gravado (teste novo em `tests/test_motor.py`).

## 1.15.0 — 2026-12-16

Revisão geral de 16/12/2026, item 1: o trimestre em curso entra no filtro.

- **Borda irregular** (ADR 0043): os trimestres depois do último com PIB entram no filtro com o que já saiu deles (`qpm.dados.borda`). Com o trimestre fechado, toda observável, como no histórico; incompleto, só Selic, câmbio nominal, Focus 12 meses e meta percebida, pela média do que já saiu. O PIB e os meses avulsos do IPCA continuam com os satélites. A base passa pelos dados da borda (`motor.projetar(..., borda=...)`, `rodada.filtrar`); os trimestres da borda continuam tunáveis.
- Câmbio nominal (`L_S`) observado no filtro a partir do último trimestre com câmbio real, no lugar da troca pela PTAX depois do filtro; sem borda, o resultado é o mesmo.
- Leque com a covariância suavizada nos trimestres da borda; choques da borda nas contribuições da decomposição; congelamento e avaliação ex post refazem a conta com a borda da vintage da rodada; `site/motor.js` com paridade (`tests/test_borda.py`).
- Vintage grava `borda.csv`, `borda` e `solucao.borda`/`cov_borda`; a assinatura inclui a borda (vintage nova a cada dia útil com dado novo).
- Teste fora da amostra (`analises/teste_borda.py`): melhora IPCA, Selic e PIB em todos os horizontes (IPCA em 4 trimestres de 2,68 para 1,93 p.p. na situação típica; Selic, de 2,28 para 1,35); com a mesma informação, empata com o AR(1) no IPCA em 4 trimestres e perde em 8. Na vintage de 16/12, o IPCA de 2027 na base sobe de 3,8% para 4,4%.
- Painel: o cartão do trimestre corrente diz o que já entrou na base.

## 1.14.0 — 2026-12-15

Fase 4 do roadmap, quarta entrega: contas externas.

- **Satélite de contas externas** (`satelites/contas_externas`, ADR 0042): balanço de pagamentos por trimestre; projeção com as razões ao PIB em dólares do ano anterior e o PIB em dólares do câmbio e do PIB nominal (Focus ou casa); sensibilidade a câmbio, PIB e commodities pelas elasticidades de exportações e importações. As razões paradas batem o passeio aleatório fora da amostra (1,06 contra 1,12 p.p. do PIB em 4 trimestres); as elasticidades não (1,78) e ficam só na sensibilidade. Sem tunes. Workflow `satelite-contas-externas.yml`, também no laboratório (antes da rodada).
- **Contas externas a jusante** (`blocos.contas_externas`): balança de bens, transações correntes, investimento direto e necessidade de financiamento em % do PIB e transações correntes em US$ bilhões, no cartão Contas derivadas e no relatório.

## 1.13.0 — 2026-12-15

Fase 4 do roadmap, terceira entrega: preços (commodities e IGPs).

- **Satélite de commodities e IGPs** (`satelites/igp`, ADR 0041): IC-Br total e por grupo em reais e em dólares; IGP-M projetado até dezembro do ano seguinte por uma ponte mensal com o IC-Br em reais e o IPCA, com câmbio e IPCA do Focus ou da casa. Bate o passeio aleatório em 12 meses fora da amostra (5,5 contra 7,6 p.p.), mas não o Focus (4,7). Sem tunes: o IGP-M não está no QPM. Workflow `satelite-igp.yml`, também no laboratório.
- Satélite de curva passa a rodar às 18h07, antes da rodada das 18h17, para o bloco de juros de mercado usar a curva do dia.

## 1.12.0 — 2026-12-15

Fase 4 do roadmap, segunda entrega: curva e juros de mercado.

- **Satélite de curva** (`satelites/curva`, ADR 0039): curvas prefixada e real do Tesouro Direto (dados abertos; `fpas.dados.tesouro_direto`, último dia útil de cada mês) pelo Nelson-Siegel; prêmio de prazo em relação à Selic esperada no Focus; inflação implícita. Mede, não projeta: o Nelson-Siegel dinâmico e o prêmio como previsor perderam para o passeio aleatório. Workflow `satelite-curva.yml`, também no laboratório (antes da rodada).
- **Juros de mercado a jusante** (`blocos.juros_mercado`, ADR 0040): prefixados de 1, 2 e 5 anos no fim de cada ano, pela Selic média projetada mais o prêmio de prazo voltando à média; no cartão Contas derivadas e no relatório.

## 1.11.0 — 2026-12-15

Fase 4 do roadmap, primeira entrega: crédito e condições financeiras.

- **Spread de crédito no modelo central** (ADR 0037): spread médio (SGS 20783) observado no filtro, com tendência e hiato; o hiato anda com o juro real (`c_spr`) e entra nas condições monetárias da IS (`b6` = 0,10). Projeção da Selic melhor fora da amostra (4 e 8 trimestres: 1,97 e 3,39 p.p., contra 2,06 e 3,62); IPCA e PIB iguais. Spread tunável; grupo Crédito na decomposição.
- **Satélite de crédito** (`satelites/credito`, ADR 0038): índice de condições financeiras (spread, inadimplência, concessões reais e crédito/PIB) e a parte além da Selic; spread projetado pelo repasse da Selic (Focus ou casa), que bate o passeio aleatório fora da amostra em todos os horizontes. Sugere `SPR` para 8 trimestres. Workflow `satelite-credito.yml`, também no laboratório.

## 1.10.0 — 2026-12-15

Fase 3 do roadmap (Fiscal e expectativas) concluída: blocos centrais, satélite e bloco a jusante.

- **Bloco fiscal** (ADR 0034): primário estrutural persistente que reage devagar à dívida, primário observado (NFSP primária do setor público consolidado em 12 meses, SGS 5793), impulso fiscal na curva IS (`b5`), dívida bruta (DBGG, SGS 13762) pela dinâmica de r − g e prêmio de risco ligado à dívida e ao primário abaixo do que estabiliza a dívida (3,6% do PIB). Primário e dívida no filtro e tunáveis.
- **Credibilidade endógena:** a meta percebida sobe quando a inflação de 12 meses fica acima dela (`c_cred`), e passa a ser tunável.
- **Focus 12 meses no filtro** (`E12`, Olinda), com uma cunha em relação à expectativa do modelo.
- Desvios dos choques reestimados com as observáveis novas (método do ADR 0033). Precisão fora da amostra praticamente igual (IPCA, Selic e PIB a 4 trimestres: 2,34, 2,06 e 3,16 p.p., contra 2,30, 2,02 e 3,26); na vintage de 15/12, o prêmio filtrado sobe para 6,5 p.p., a Selic de longo prazo fica perto de 1 p.p. acima e a dívida bruta vai a cerca de 98% do PIB em quatro anos.
- Decomposição por choques com os grupos Fiscal e Expectativas de mercado; painel com primário, dívida e meta percebida na grade de tunes e o bloco fiscal na calibração.
- **Satélite fiscal** (`satelites/fiscal`, ADR 0035): primário estrutural (elasticidade ao hiato do IBC-Br de 0,42), impulso fiscal, trajetória do primário com convergência parcial (15% por trimestre) ao resultado efetivo projetado na LDO, cenários de inércia e de metas, dívida bruta por r − g com o ajuste histórico, comparação com a LDO e o Focus. Sugere `PRIM_T` para 8 trimestres; modos independente e condicionado à casa. Metas em `satelites/fiscal/premissas.toml`. Workflow `satelite-fiscal.yml`, também no laboratório.
- **Contas fiscais a jusante** (`blocos.contas_fiscais`, ADR 0036): juros nominais pela razão histórica em relação a dívida × Selic, resultado nominal, primário em reais e meta do governo central, no cartão Contas derivadas e no relatório.

## 1.9.0 — 2026-12-15

- **Desvios dos choques estimados** (ADR 0033): máxima verossimilhança a posteriori pelo filtro de Kalman, com os parâmetros fixos e priori log-normal em torno da calibração anterior (`analises/estimar_variancias.py`). A log-verossimilhança sobe de −1.877 para −1.287 e o leque, antes estreito demais, passa a cobrir perto do nominal no passado (faixa de 70%: IPCA 77%, Selic 72%, PIB 68%, contra 57%, 53% e 55%). O hiato e a projeção central quase não mudam; as faixas ficam mais largas e os tunes parecem menores em desvios-padrão.
- Roadmap: satélites de administrados, alimentos e serviços adiados, com o resultado da avaliação inicial.

## 1.8.0 — 2026-12-15

Fase 2 do roadmap, blocos a jusante.

- **Inflação por grupo** (`blocos.inflacao_grupos`, ADR 0032): alimentação no domicílio, industriais, serviços, administrados e livres, tri anualizados e dezembro sobre dezembro, coerentes com o núcleo e o não-núcleo da projeção (as diferenças entre grupos seguem um AR(1) até a média histórica).
- **Demanda e oferta** (`blocos.demanda_oferta`): consumo das famílias e do governo, investimento, exportações, importações, agropecuária, indústria e serviços, por elasticidades ao PIB, ao câmbio real e ao hiato dos EUA (índices dessazonalizados do SGS).
- Os dois entram nos insumos e nos resultados da vintage e do congelamento (`blocos.jusante`), no cartão *Contas derivadas* e no relatório, e o código deles entra na assinatura da vintage.

## 1.7.0 — 2026-12-15

Fase 2 do roadmap, primeiro item.

- **Tunes antecipados** (ADR 0031): um tune pode ser conhecido pelos agentes desde o início da projeção (`"antecipado": true`; caixa na lista de tunes do painel). A solução ganha a matriz `J = −(A·P + B)⁻¹·A`, gravada na vintage, e todos os tunes passam a ser resolvidos juntos num sistema linear (`motor.resposta`, `motor.projetar`); só com surpresas, o resultado é o mesmo de antes. Decomposição por choques, congelamento, relatório e `site/motor.js` (com paridade) tratam os antecipados.

## 1.6.0 — 2026-12-15

- **Desemprego a jusante com o satélite de trabalho** (ADR 0030): nos dois trimestres seguintes ao último dado da PNAD, o bloco `blocos.trabalho` usa a projeção do satélite (emendada no nível da base); depois, a lei de Okun continua do hiato do desemprego implícito. A rodada lê a última edição do satélite (`blocos.jusante.ler_satelite_trabalho`) e guarda o trecho usado na vintage. Notas do painel e do relatório indicam a edição usada.

## 1.5.1 — 2026-12-15

- **Automação:** grupo de concorrência por workflow (antes, um grupo único fazia o GitHub cancelar as execuções pendentes quando vários satélites disparavam juntos), push com `--autostash` e até três tentativas, e o satélite de IPCA passa a gravar `dados/cache` (o commit falhava por causa da cópia local alterada).

## 1.5.0 — 2026-12-15

Fase 1 do roadmap concluída: os três satélites que faltavam.

- **Satélite de câmbio** (`satelites/cambio`, ADR 0027): reprodução em Python do `brl-decomp` (BVAR diário com restrições de sinal, Evans e Gomez, 2026). Decomposição da variação do real e do juro de 10 anos em seis choques, em janelas do trimestre, 90 e 365 dias e do ano, com faixas de 90% e validação externa com VIX e VXEWZ. Sugere o câmbio médio do trimestre corrente e o juro neutro ajustado pelo risco doméstico. Workflow diário `satelite-cambio.yml`.
- **Yahoo Finance na coleta comum** (`fpas.dados.yahoo` e `serie_yahoo`, pelo pacote `yfinance`), liberado para o satélite de câmbio.
- **Nowcast do PIB, 2ª variante** (ADR 0028): IMFNow lido do repositório `imfnow-teste` como comparação no nowcast e na avaliação, e horizonte t+1 por AR(1) sobre o nowcast, com sugestão ao QPM. O satélite deixa de espelhar a skill `nowcast-pib-trimestral`.
- **Satélite de mercado de trabalho** (`satelites/trabalho`, ADR 0029): desocupação, ocupação, rendimento e massa salarial em 12 meses com o Novo Caged; sem tunes. Workflow `satelite-trabalho.yml`.
- Os workflows do Copom e do câmbio gravam também a cópia local dos dados (`dados/cache`).

## 1.4.0 — 2026-12-15

Fase 1 do roadmap, primeiro satélite novo.

- **Satélite Copom** (`satelites/copom`, ADR 0026): probit ordenado da mudança de ritmo das decisões desde 2006, com o calendário das reuniões tirado do Focus. Probabilidades da próxima decisão, trajetória simulada da meta nas próximas oito reuniões (mediana, média e faixa de 90%) e sugestão de Selic efetiva média para os quatro próximos trimestres. Modo condicionado à expectativa de inflação e à atividade da casa. Na avaliação pseudo-fora da amostra desde 2014, erra menos que repetir a última decisão de uma a quatro reuniões à frente. Workflow `satelite-copom.yml`, também no laboratório e nos gatilhos do Pages.
- **Assinatura da vintage** passa a incluir o código do leque, da decomposição e dos blocos a jusante (`rodada.ARQUIVOS_MODELO`), e a rodada automática dispara com mudanças neles.

## 1.3.0 — 2026-12-15

Fase 1 do roadmap, blocos centrais: a projeção ganha incerteza e história.

- **Leque de incerteza** (`qpm.leque`, também em `site/motor.js` com paridade): covariância do erro de projeção a partir da covariância filtrada do estado no último trimestre (agora devolvida por `motor.kalman` com `cov_final=True` e gravada em `solucao.P0`) e das variâncias dos choques. Faixas de 50, 70 e 90% por trimestre e desvio-padrão das contas anuais pelo método delta. Mesma largura na base e na casa (ADR 0023).
- **Decomposição por choques** (`qpm.decomposicao`, também em `site/motor.js`): choques recuperados do estado suavizado, contribuições por grupo (`modelo.GRUPOS_CHOQUES`) no histórico e na projeção; a parte dos tunes é a diferença entre a casa e a base (ADR 0024).
- **Vintage e resultado**: `solucao.P0`, `leque_base`, `decomposicao`, `decomposicao_base` e `grupos_choques` na vintage; `leque` e `decomposicao` no resultado congelado (`congelar.historia`).
- **Painel**: faixas de 70% e 90% nos gráficos (visão geral e montagem, com chave para esconder), faixa de 70% nos números de destaque e cartão *História da projeção* (contribuições ou casa − base, por variável).
- **Relatório da rodada**: seções *Incerteza do modelo* (faixas de 70% das contas anuais) e *Por que a casa difere da base* (contribuição de cada grupo de tunes para o IPCA e a Selic do 4º trimestre).
- **Avaliação ex post**: cobertura das faixas (quantos realizados caíram dentro das de 70% e 90%).
- **Blocos a jusante** (ADR 0025): PIB nominal e deflator (`blocos.pib_nominal`: deflator = IPCA médio + mediana de 10 anos da diferença deflator − IPCA médio, encadeado a partir do PIB nominal publicado) e desemprego pela lei de Okun do modelo, ancorado no último dado (`blocos.trabalho`). Rodam na rodada (base) e no congelamento (casa) a partir de insumos gravados na vintage (`blocos.jusante`); cartão *Contas derivadas* na visão geral e seção no relatório.
- Correção: o satélite de IPCA cria a pasta do cache antes de gravar (o workflow falhava com `--cache /tmp/ipca`).
- Mudança no código do modelo: a primeira rodada automática depois do merge grava uma vintage nova com os campos novos.

## 1.2.0 — 2026-12-15

Fase 0 do roadmap: satélites como produtos independentes e primeiro bloco a jusante.

- **Base comum `fpas/`**: coleta de dados públicos com cópia local (`fpas.dados`, que o `qpm.dados` passa a usar), contrato dos satélites (`fpas.satelite`: ficha, modos, edição padrão, gravação com histórico), avaliação fora da amostra no formato comum (`fpas.avaliacao`) e relatório padrão em Markdown, HTML, PNG e CSV (`fpas.relatorio`).
- **Satélites no contrato**: IPCA, PIB e EUA ganham `ficha.toml`, `ponte.py` (sugestões de tune, com banda de 90% no IPCA e no PIB), relatório próprio e `--saida DIR` para edições avulsas. O IPCA ganha o **modo condicionado**: refeito com o câmbio da projeção da casa vigente, a cada congelamento.
- **Painel**: aba *Satélites* gerada das fichas e edições (destaques, gráficos, tabelas, avaliação, uso na casa, método, fontes, histórico e relatório), com seletor de modo; sugestões com banda e origem.
- **Registro de uso**: o tune aplicado de um satélite guarda `origem` (satélite, edição, modo); a avaliação ex post compara o erro das sugestões aplicadas com o da base do modelo (`qpm.avaliar.uso_satelites`).
- **Bloco a jusante de definições de mercado** (`blocos.mercado`, também em `site/motor.js` com paridade): meta Selic no fim do ano, câmbio média de dezembro e médias anuais, para comparar com o Focus no mesmo conceito. Seletor *Definição do mercado / Do modelo* no painel; o relatório da rodada passa a usar as definições do Focus.
- **Correção de rótulo**: o IPCA anual do modelo já é dezembro sobre dezembro (dessazonalizado), e não 4º tri sobre 4º tri; rótulos e documentação corrigidos.
- ADRs 0021 e 0022 aceitos. Roadmap: energia movida para a Fase 6.

## 1.1.0 — 2026-12-15

Documentação completa. Nada muda nas contas do modelo nem nos números das vintages.

- `docs/` no Diátaxis: tutorial (primeira projeção da casa), guias (rodar localmente, congelar, testar uma mudança no modelo, criar um satélite, fonte fora do ar, manter a documentação), referência (variáveis e unidades, formatos de arquivo, linha de comando, automação e API) e explicação (nota técnica do modelo com equações e calibração, arquitetura, julgamento e avaliação).
- `docs/adr/` com 20 ADRs: 19 escritos retroativamente a partir do código, do CHANGELOG e dos testes em `analises/` (marcados para revisão) e o da própria documentação.
- Docstrings no estilo NumPy em todas as funções, classes e módulos públicos de `qpm/`, `satelites/` e `analises/`, com unidades e frequência das séries; docstrings de atributo nas listas e na calibração de `qpm/modelo.py`.
- Site em MkDocs + Material + mkdocstrings, publicado em `/docs/` junto com o painel; tabelas de calibração, choques, equações, tunáveis e séries geradas do código no build (`mkdocs_hooks.py`). Link para a documentação no painel.
- Testes de documentação (`tests/test_documentacao.py`): docstring e seção `Parameters` completas, descrição de cada parâmetro e choque, ADRs no índice com as quatro seções. O workflow *Testes* roda também o `mkdocs build --strict`.
- Assinatura da vintage passa a ignorar docstrings e comentários de `qpm/modelo.py` e `qpm/motor.py` (`qpm.rodada.assinatura`). A troca gera uma única vintage nova, com os mesmos números.
- Regra no `CLAUDE.md`: toda mudança no programa atualiza a documentação no mesmo commit.

## 1.0.0 — 2026-12-15

Revisão completa da interface. O modelo, a conta da projeção (`site/motor.js`) e o formato dos arquivos de rodada não mudam; rascunhos salvos no navegador continuam valendo.

- **Visão geral** no lugar da *Rodada automática*: a projeção da casa vem primeiro, em quadros por ano (IPCA, PIB, Selic, câmbio) com casa, base do modelo de hoje e Focus do congelamento. Um alerta avisa quando a base com dados novos se afasta da casa além de limites (IPCA e PIB 0,3 p.p.; Selic 0,5 p.p.; câmbio R$ 0,15) e leva direto a uma nova rodada a partir da casa.
- **Grade de tunes** na montagem: variáveis × trimestres, como planilha. Clique e digite para fixar; Enter, Tab, setas, Delete e Esc pelo teclado. Tunes em laranja, efeito dos tunes sombreado. Dois tunes com o mesmo choque no trimestre: o novo substitui o anterior, com aviso, em vez de travar a conta.
- Desfazer (botão e Ctrl+Z) para tunes, sugestões, limpar e carregar a casa.
- Tunes ativos com base, diferença, choque em desvios-padrão e motivo na mesma tabela; motivo vazio fica marcado.
- Sugestões dos satélites com o valor atual da sua versão e a diferença.
- Fechar a rodada com lista de conferência (autor, motivos, choques acima de 2 dp, nota).
- Gráficos com legenda própria, área de projeção sombreada, marcação dos trimestres com tune e escolha do início (2010, 2016, 2021); casa vigente opcional na montagem.
- Tabela anual com modos (casa, base, base − casa) e comparação da sua versão com base, casa ou Focus. Números no Padrão Macro: uma casa decimal, câmbio com duas.
- Abas novas: *Satélites* (os três quadros, com selo de avaliação e atalho para as sugestões) e *Método e fontes* (situação de cada fonte, calibração por bloco com descrição, desvios dos choques, convenções e vintages).
- Rodadas em lista lateral; o detalhe traz casa × Focus × base de hoje, tunes com a base da vintage de origem e o choque em dp, e o botão *Usar como ponto de partida*.
- Endereços por aba (`#montar`, `#rodadas`…), navegação por teclado, tema escuro automático, layout para celular e impressão.
- `qpm/publicar.py` publica o Focus guardado no congelamento (`.focus.json`) para a interface.

## 0.12.0 — 2026-12-14

- Relatório da rodada (`qpm/relatorio.py`): Markdown e página imprimível gerados no congelamento, com projeção anual da casa × base × Focus, nota, tunes, ponto de partida, trajetória trimestral, método e fontes. Gerado também para a rodada 2026-12.

## 0.11.0 — 2026-12-14

- Satélite de premissas externas dos EUA: fed funds, CPI e hiato a partir das medianas do FOMC e do potencial do CBO (FRED), com quadro no painel e sugestões de tune para 12 trimestres.
- Sugestões agrupadas por satélite, com "Aplicar todas" por grupo.

## 0.10.0 — 2026-12-14

- Avaliação ex post das projeções da casa (`qpm/avaliar.py`): erro por trimestre e variável (IPCA, PIB, Selic, câmbio) decomposto em julgamento, revisão de dados e modelo e choques; recalculada a cada publicação e mostrada no detalhe da rodada.
- Vintages passam a gravar a lista de observáveis do filtro, para refazer o filtro de vintages antigas.
- Correção: ordem das vintages com sufixo ("2026-12-14-10" vinha antes de "-2" na ordem alfabética, e a décima vintage do dia não seria a última).

## 0.9.0 — 2026-12-14

- Âncoras revistas pelo teste fora da amostra do IPCA e da Selic (`analises/teste_inflacao.py`): neutro de longo prazo 6,5% (era 5%), meta percebida quase sem volta a 3% (ρ 0,995; era 0,95), choque de oferta mais persistente (ρn 0,6; era 0,3) e com mais repasse ao núcleo (a4 0,25; era 0,10). Viés do IPCA em 4/8 trimestres de −0,9/−1,7 p.p. para −0,3/−0,9; da Selic de −1,1/−2,4 para −0,2/−0,9; RMSE praticamente igual.

## 0.8.0 — 2026-12-14

- Satélite de nowcast do PIB (pipeline da skill `nowcast-pib-trimestral`), com edição a cada indicador novo, quadro no painel (modelos, banda de 90%, RMSE por meses de informação, DM contra AR(1), Focus) e sugestão de tune do PIB tri anualizado.
- Sugestões de todos os satélites reunidas na aba *Montar a projeção*.

## 0.7.0 — 2026-12-14

- PIB potencial mais flexível: desvio dos choques de nível e de crescimento do potencial de 0,20/0,15 para 0,30/0,30. No pseudo-OOS, o erro do PIB em 4 trimestres cai de 3,91 para 3,32 p.p. e a revisão do hiato (na hora × amostra toda) de 2,06 para 1,32 p.p.
- Bloco de desemprego (Okun, NAIRU) e utilização da capacidade no modelo, com coleta em toda vintage, mas fora do filtro por decisão de projeção (teste em `analises/teste_filtro_multivariado.py`).
- Coleta mais robusta: desemprego pelo SIDRA, séries do filtro opcionais, cópias locais e menos tentativas no SGS.

## 0.6.0 — 2026-12-14

- Curva IS revista a partir do teste em `analises/teste_curva_is.py` (IS estimada com hiato HP e juro real de mercado; pseudo-OOS do PIB contra AR(1)): câmbio real fora da IS (b4 = 1), peso do juro real 0,15 (era 0,14 via b2·b4) e hiato dos EUA 0,05 (era 0,20). O erro do PIB em 4 trimestres cai de 4,65 para 3,91 p.p.; o modelo passa a bater o AR(1) a 6–8 trimestres, mas não até 4.

## 0.5.0 — 2026-12-14

- Curva de Phillips do núcleo: inércia e repasse do choque de oferta pela inflação de 12 meses (antes, pelo último trimestre), como na indexação brasileira. A transição do histórico para a projeção deixa de herdar o trimestre atípico: na vintage de 14/12, o núcleo vai de 4,8% (3T26) para 4,5% no 4T26, em vez de 3,9%.

## 0.4.0 — 2026-12-14

- Inflação em dois blocos: núcleo (industriais + serviços) com curva de Phillips e não-núcleo (alimentação no domicílio + administrados) como choque de oferta que se dissipa. A regra de Taylor passa a olhar o núcleo.
- Núcleo observado no filtro (grupos do IPCA, SGS 27863, 10844, 27864, 4449).
- Satélite de IPCA bottom-up (pipeline da skill `ipca-mensal`), com edição mensal, avaliação pseudo-OOS e sugestões de tune na interface.
- Workflow de laboratório: branches `lab/*` rodam rodada e satélites sem tocar no main.

## 0.3.0 — 2026-12-14

- Meta percebida no lugar da meta do CMN: mediana do Focus para o IPCA de 3 anos-calendário à frente; converge à meta de 3% com ρ = 0,95.
- Retirado o bloco de curto prazo automático (Focus mensal e dados realizados como tunes), que tinha entrado por engano no mesmo commit. A vintage 2026-12-14-3 foi gerada com ele e fica como registro. O bloco de curto prazo virá de modelos próprios.

## 0.2.0 — 2026-12-14

- Juro real ex ante passa a usar a inflação esperada para os próximos 12 meses, e não a do trimestre seguinte (Brasil e EUA). Na vintage de 14/12, a série do juro real fica menos volátil (desvio-padrão da variação trimestral de 4,0 para 3,2 p.p. desde 2010), e a projeção quase não muda (IPCA 2027 de 2,29% para 2,33%).
- Vintage nova no mesmo dia recebe sufixo em vez de sobrescrever a anterior.
- FRED pela API oficial (secret FRED_API_KEY); cópia local de todas as fontes quando o download falha; aviso no painel.

## 0.1.0 — 2026-12-13

- QPM de economia aberta canônico, calibrado para o Brasil, com bloco dos EUA.
- Solver de expectativas racionais, filtro e suavizador de Kalman, projeção com tunes exatos.
- Coleta de dados públicos (BCB, IBGE, FRED) e vintages com a base e a solução.
- Rodada automática agendada no GitHub Actions; grava vintage só quando os dados mudam.
- Interface estática: painel da rodada, montagem da projeção com tunes no navegador, choques em desvios-padrão, envio da rodada para congelar e histórico de rodadas.
- Congelamento pelo Actions sobre a vintage de base.
