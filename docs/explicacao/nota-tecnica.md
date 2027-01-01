# Nota técnica do modelo

O núcleo do FPAS é um *Quarterly Projection Model* (QPM) de economia aberta, na linha de Berg, Karam e Laxton (2006), calibrado para o Brasil e com um bloco externo dos EUA ([ADR 0001](../adr/0001-qpm-canonico-calibrado.md)). É um modelo semiestrutural: cada equação tem leitura econômica clara, as expectativas são racionais e o modelo se divide em tendências e hiatos. Ele não é estimado de uma vez: os parâmetros são calibrados e revistos por testes fora da amostra (`analises/`).

Esta nota descreve as equações, as unidades, a calibração vigente, o filtro que estima o ponto de partida e a forma como a projeção é condicionada pelo julgamento do analista.

!!! info "O que é gerado do código"
    As tabelas de calibração, de choques e de variáveis tunáveis e a lista das equações em texto são montadas a partir de `qpm/modelo.py` na hora do build. Elas estão sempre iguais ao código. As equações em notação matemática, abaixo, são escritas à mão e precisam ser atualizadas junto com o código ([guia](../guias/manter-a-documentacao.md)).

## Unidades e notação

Todas as séries são **trimestrais**.

- **Níveis** (PIB, câmbio real, câmbio nominal) estão em 100·log. A diferença entre dois níveis é, portanto, uma variação percentual em log.
- **Taxas** (inflação, juros, crescimento) estão em % a.a. com capitalização contínua: \(x = 100\,\log(1 + r/100)\), em que \(r\) é a taxa comum em % a.a. Com isso a equação de Fisher e as anualizações ficam exatas ([ADR 0004](../adr/0004-taxas-em-capitalizacao-continua.md)). A interface converte de volta para % a.a. comum.
- **Variações trimestrais anualizadas** (prefixo `DLA_`) são \(400\,\Delta\log\); **variações em 4 trimestres** (`D4L_`) são a média das últimas quatro taxas anualizadas.
- **Hiatos** (`_GAP`) são desvios percentuais em relação à tendência (`_BAR`).

| Símbolo | Variável no código | Significado |
|---|---|---|
| \(\hat y_t\) | `L_GDP_GAP` | hiato do produto, % |
| \(\bar y_t\), \(\Delta\bar y_t\) | `L_GDP_BAR`, `DLA_GDP_BAR` | PIB potencial (100·log) e seu crescimento (% a.a.) |
| \(g^A_t\), \(\Delta k_t\), \(\Delta\bar\ell_t\), \(\bar u_t\) | `DLA_PTF_BAR`, `DLA_CAP`, `DLA_FT_BAR`, `UNR_BAR` | produtividade, capital e força de trabalho de tendência (% a.a.) e desemprego neutro (%) |
| \(\pi^x_t\), \(\pi^n_t\), \(\pi_t\) | `DLA_CPIX`, `DLA_CPIN`, `DLA_CPI` | núcleo, não-núcleo e IPCA cheio, tri anualizados |
| \(\pi^{4}_t\) | `D4L_CPI` (e `D4L_CPIX`, `D4L_CPIN`) | inflação em 4 trimestres |
| \(\pi^{tar}_t\) | `D4L_CPI_TAR` | meta percebida |
| \(\pi^{cmn}_t\) | `D4L_CPI_META` | meta do CMN |
| \(i_t\) | `RS` | Selic, média do trimestre |
| \(r_t\), \(\bar r_t\), \(\hat r_t\) | `RR`, `RR_BAR`, `RR_GAP` | juro real ex ante, neutro e hiato do juro |
| \(z_t\), \(\bar z_t\), \(\hat z_t\) | `L_Z`, `L_Z_BAR`, `L_Z_GAP` | câmbio real (alta = depreciação), equilíbrio e hiato |
| \(s_t\) | `L_S` | câmbio nominal R$/US$ |
| \(prem_t\) | `PREM` | prêmio de risco |
| \(mci_t\), \(rmc_t\) | `MCI`, `RMC` | condições monetárias e custos marginais reais |
| \(\hat y^*_t\), \(\pi^*_t\), \(i^*_t\), \(\bar r^*_t\) | `L_GDP_RW_GAP`, `DLA_CPI_RW`, `RS_RW`, `RR_RW_BAR` | hiato, CPI, fed funds e neutro dos EUA |

Os \(\varepsilon\) são os choques (`SHK_*`), independentes e com média zero. \(E_t\) é a expectativa racional.

## Equações

### Demanda agregada (curva IS)

$$
\hat y_t = b_1\,\hat y_{t-1} - b_2\,mci_t + b_3\,\hat y^*_t + b_5\,imp_t + \varepsilon^{y}_t
$$

$$
mci_t = b_4\,\hat r_t + (1 - b_4)\,(-\hat z_t) + b_6\,\hat s_t
$$

Desde a 1.11.0, o hiato do spread de crédito \(\hat s_t\) entra nas condições monetárias ([ADR 0037](../adr/0037-spread-de-credito-no-modelo.md)). O spread médio observado é tendência mais hiato, e o hiato anda com o juro real:

$$
s_t = \bar s_t + \hat s_t, \qquad \bar s_t = \bar s_{t-1} + \varepsilon^{\bar s}_t, \qquad
\hat s_t = \rho_{spr}\,\hat s_{t-1} + c_{spr}\,\hat r_t + \varepsilon^{\hat s}_t
$$

O peso \(b_6\) é pequeno (0,10): o ganho medido vem da informação do spread sobre o hiato do juro real, que melhora a projeção da Selic.

O impulso fiscal \(imp_t\) vem do bloco fiscal (abaixo). Com \(b_4 = 1\), o câmbio real sai da IS: no teste de 14/12/2026, o sinal estimado do câmbio foi o contrário do canal expansionista, e a projeção do PIB melhorou sem ele ([ADR 0010](../adr/0010-cambio-real-fora-da-is.md)). O câmbio continua afetando a inflação pela curva de Phillips.

O PIB se divide em potencial e hiato. Desde a 1.40.0, o potencial sai de uma função de produção ([ADR 0084](../adr/0084-potencial-pela-funcao-de-producao.md)): cresce com a produtividade \(g^A\), o capital \(\Delta k\) e a força de trabalho de tendência \(\Delta\bar\ell\), e a queda do desemprego neutro \(\bar u\) eleva o nível:

$$
y_t = \bar y_t + \hat y_t, \qquad
\bar y_t = \bar y_{t-1} + \tfrac14\,\Delta\bar y_t - (1-\alpha)\,\lambda\,(\bar u_t - \bar u_{t-1}) + \varepsilon^{\bar y}_t
$$

$$
\Delta\bar y_t = g^A_t + \alpha\,\Delta k_t + (1-\alpha)\,\Delta\bar\ell_t, \qquad
g^A_t = \rho_g\,g^A_{t-1} + (1-\rho_g)(1-\alpha)(g^{ss} - \ell^{ss}) + \varepsilon^{g}_t
$$

$$
\Delta k_t = \rho_k\,\Delta k_{t-1} + (1-\rho_k)\,g^{ss} + c_k\,\hat y_{t-1} + \varepsilon^{k}_t, \qquad
\Delta\bar\ell_t = \rho_\ell\,\Delta\bar\ell_{t-1} + (1-\rho_\ell)\,\ell^{ss} + \varepsilon^{\bar\ell}_t
$$

A força de trabalho observada é a tendência mais um desvio passageiro, \(\ell_t = \bar\ell_t + \hat\ell_t\), com \(\hat\ell_t = \rho_{\hat\ell}\,\hat\ell_{t-1} + \varepsilon^{\hat\ell}_t\). \(\lambda = 1/(1-u)\) converte pontos de desemprego em emprego. No longo prazo, o capital cresce com o produto, e a soma dá \(g^{ss}\).

### Inflação em dois blocos

O IPCA é a média ponderada do **núcleo** (bens industriais e serviços, peso \(w_x\)) e do **não-núcleo** (alimentação no domicílio e administrados) ([ADR 0008](../adr/0008-inflacao-em-dois-blocos.md)).

Núcleo: curva de Phillips híbrida, com inércia pela inflação de 12 meses do trimestre anterior, como na indexação brasileira ([ADR 0009](../adr/0009-inercia-em-12-meses.md)), custos marginais reais e um repasse do choque de oferta passado:

$$
\pi^x_t = a_1\,\pi^{x,4}_{t-1} + (1-a_1)\,E_t\,\pi^x_{t+1} + a_2\,rmc_t + a_4\,\big(\pi^{n,4}_{t-1} - \pi^{x,4}_{t-1}\big) + \varepsilon^{x}_t
$$

$$
rmc_t = a_3\,\hat y_t + (1-a_3)\,\hat z_t
$$

Não-núcleo: choque de oferta que se dissipa, voltando ao ritmo do núcleo. É aqui que entram custos, tarifas, clima e guerras:

$$
\pi^n_t = \rho_n\,\pi^n_{t-1} + (1-\rho_n)\,\pi^x_t + a_{oil}\,\big(\pi^{oil,r}_t + 4\,\Delta z_t\big) + \varepsilon^{n}_t,
\qquad
\pi_t = w_x\,\pi^x_t + (1-w_x)\,\pi^n_t
$$

Desde a 1.25.0 ([ADR 0056](../adr/0056-bloco-de-petroleo.md)), o petróleo entra no não-núcleo pela variação real do Brent em reais: a variação real em dólares \(\pi^{oil,r}_t\) (descontado o CPI dos EUA) mais a variação do câmbio real \(z\). O Brent (`L_POIL`, \(100\log\) do Brent em US$) segue

$$
\pi^{oil,r}_t = \rho_{oil}\,\pi^{oil,r}_{t-1} + \varepsilon^{oil}_t,
\qquad
\pi^{oil}_t = \pi^{rw}_t + \pi^{oil,r}_t,
\qquad
l^{oil}_t = l^{oil}_{t-1} + \pi^{oil}_t/4,
$$

com \(a_{oil}\) calibrado pelos repasses de gasolina, diesel e gás de botijão no IPCA desde maio de 2023 e pelos pesos dos itens, e \(\rho_{oil}\) e o desvio de \(\varepsilon^{oil}\) pelo AR(1) trimestral do Brent real desde 2004.

As inflações em 4 trimestres são médias móveis: \(\pi^4_t = \tfrac14(\pi_t + \pi_{t-1} + \pi_{t-2} + \pi_{t-3})\), e o mesmo para o núcleo e o não-núcleo.

### Metas: a do CMN e a percebida

A meta do CMN entra como observável, em passeio aleatório (5,5% em 2004, 4,5% de 2005 a 2018, depois 4,25%, 4%, 3,75%, 3,5%, 3,25% e 3% contínua desde 2025); na projeção, fica onde está, a não ser por tune ([ADR 0045](../adr/0045-ancora-do-bc.md)):

$$
\pi^{cmn}_t = \pi^{cmn}_{t-1} + \varepsilon^{cmn}_t
$$

A meta percebida é a mediana do Focus para o IPCA de três anos-calendário à frente ([ADR 0006](../adr/0006-meta-percebida.md)). Na projeção ela quase não volta à meta do CMN (\(\rho_{tar} = 0{,}995\)): o modelo trata a descrença do mercado como persistente ([ADR 0013](../adr/0013-ancoras-pelo-teste-fora-da-amostra.md)). Até a 1.16.0, voltava a 3% fixos; desde a 1.17.0, volta à meta do CMN de cada momento.

$$
\pi^{tar}_t = \rho_{tar}\,\pi^{tar}_{t-1} + (1-\rho_{tar})\,\pi^{cmn}_t + c_{cred}\,\big(\pi^4_{t-1} - \pi^{tar}_{t-1}\big) + \varepsilon^{tar}_t
$$

Desde a 1.10.0, a credibilidade é endógena: inflação de 12 meses acima da meta percebida a empurra para cima (\(c_{cred}\)), e só volta a cair quando a inflação fica abaixo dela ([ADR 0034](../adr/0034-bloco-fiscal-e-credibilidade.md)).

### Expectativas de mercado (Focus 12 meses)

A mediana do Focus para o IPCA dos próximos 12 meses entra no filtro como observável, igual à expectativa do modelo mais uma cunha persistente ([ADR 0044](../adr/0044-cunha-do-focus-persistente.md)):

$$
e^{12}_t = E_t\,\pi^4_{t+4} + w_t, \qquad w_t = \rho_{e12}\,w_{t-1} + \varepsilon^{e12}_t
$$

A cunha \(w\) é a distância entre o mercado e o modelo. Ela só descreve o Focus: não entra no juro real nem na meta percebida. O Focus informa o filtro sobre o estado da economia, sem obrigar o modelo a reproduzi-lo na projeção; ali, a distância de hoje fecha à taxa \(\rho_{e12}\) por trimestre, em vez de sumir de uma vez (até a 1.15.1, \(\rho_{e12} = 0\)).

### Política monetária

A Selic segue uma regra de Taylor suavizada que reage ao **núcleo** esperado três trimestres à frente contra a meta efetiva do BC e ao hiato. O Banco Central do modelo não reage diretamente a choques de oferta:

$$
i_t = g_1\,i_{t-1} + (1-g_1)\Big[\bar r_t + E_t\,\pi^{x,4}_{t+1} + g_2\big(E_t\,\pi^{x,4}_{t+3} - E_t\,\pi^{bc}_{t+3}\big) + g_3\,\hat y_t\Big] + \varepsilon^{i}_t
$$

A meta efetiva mistura a percebida e a do CMN ([ADR 0045](../adr/0045-ancora-do-bc.md)):

$$
\pi^{bc}_t = (1-k_{meta})\,\pi^{tar}_t + k_{meta}\,\pi^{cmn}_t
$$

Com \(k_{meta} = 0\) (até a 1.16.0), o BC do modelo perseguia a meta percebida e acomodava a desancoragem; com \(k_{meta} = 1\), perseguiria só a meta oficial. Desde a 1.17.0, \(k_{meta} = 0{,}5\): com a meta percebida acima da do CMN, o BC aperta mais do que apertaria só pela meta percebida, sem ignorar as expectativas.

O juro real ex ante usa a inflação esperada para os próximos 12 meses ([ADR 0005](../adr/0005-juro-real-ex-ante-12-meses.md)):

$$
r_t = i_t - E_t\,\pi^4_{t+4}, \qquad \hat r_t = r_t - \bar r_t
$$

O juro neutro é o neutro dos EUA mais a tendência do câmbio real e o prêmio de risco:

$$
\bar r_t = \bar r^*_t + \Delta\bar z_t + prem_t
$$

$$
prem_t = \rho_{prem}\,prem_{t-1} + (1-\rho_{prem})\Big[prem^{ss} + f_{prem}\,(d_t - d^{ss}) + f_{prim}\,(p^{ss} - p_t)\Big] + \varepsilon^{prem}_t
$$

O prêmio sobe com a dívida acima da de longo prazo e com o primário estrutural abaixo do que a estabiliza (bloco fiscal, abaixo).

No longo prazo, \(\bar r = r^{*ss} + dz^{ss} + prem^{ss} = 0{,}75 + 0 + 5{,}75 = 6{,}5\%\) a.a. (contínua).

### Bloco fiscal

Em % do PIB, desde a 1.10.0 ([ADR 0034](../adr/0034-bloco-fiscal-e-credibilidade.md)). O primário estrutural \(p_t\) é persistente e reage devagar à dívida; o observado soma um componente cíclico (hoje zerado, \(f_{cic} = 0\)); o impulso é a queda do estrutural em quatro trimestres:

$$
p_t = \rho_{prim}\,p_{t-1} + (1-\rho_{prim})\Big[p^{ss} + f_{div}\,(d_{t-1} - d^{ss})\Big] + \varepsilon^{p}_t,
\qquad
p^{obs}_t = p_t + f_{cic}\,\hat y_t,
\qquad
imp_t = p_{t-4} - p_t
$$

A dívida bruta do governo geral segue a dinâmica de r − g, com os ajustes patrimoniais no choque:

$$
d_t = d_{t-1} + \frac{d^{ss}}{400}\,\big(i_t - \pi_t - \Delta y_t\big) - \frac{p^{obs}_t}{4} + \varepsilon^{d}_t
$$

O primário de equilíbrio é o que estabiliza a dívida em \(d^{ss}\) com o juro real neutro e o crescimento de longo prazo:

$$
p^{ss} = \frac{d^{ss}}{100}\,\big(r^{*ss} + dz^{ss} + prem^{ss} - g^{ss}\big)
$$

Com \(d^{ss} = 80\%\) e \(\bar r - g = 4{,}5\) p.p., \(p^{ss} = 3{,}6\%\) do PIB. A dívida volta devagar ao longo prazo (autovalor de cerca de 0,996): na prática, o primário projetado decide a trajetória da dívida no horizonte da projeção. A estimação do r − g foi testada e não adotada ([ADR 0065](../adr/0065-r-menos-g-estimado.md)).

### Câmbio

Paridade descoberta de juros em termos reais, com expectativa híbrida (parte racional, parte adaptativa) e prêmio de risco:

$$
z_t = (1-e_1)\,E_t z_{t+1} + e_1\Big(z_{t-1} + \tfrac{2}{4}\,\Delta\bar z_t\Big) - \tfrac14\big(r_t - r^*_t - prem_t\big) + \varepsilon^{z}_t
$$

$$
\bar z_t = \bar z_{t-1} + \tfrac14\,\Delta\bar z_t + \varepsilon^{\bar z}_t, \qquad
\Delta\bar z_t = \rho_{dz}\,\Delta\bar z_{t-1} + (1-\rho_{dz})\,dz^{ss} + \varepsilon^{dz}_t, \qquad
\hat z_t = z_t - \bar z_t
$$

O câmbio nominal é uma identidade, sem efeito sobre o resto do modelo ([ADR 0018](../adr/0018-cambio-real-bilateral-e-nominal-por-identidade.md)):

$$
s_t = s_{t-1} + (z_t - z_{t-1}) + \tfrac14\,(\pi_t - \pi^*_t)
$$

### Desemprego e utilização da capacidade

Observados no filtro desde a 1.40.0 ([ADR 0084](../adr/0084-potencial-pela-funcao-de-producao.md)). A lei de Okun e a utilização da capacidade informam o hiato, e o desemprego neutro entra no potencial:

$$
u_t = \bar u_t - \hat u_t, \qquad \hat u_t = \tau_1\,\hat u_{t-1} + \tau_2\,\hat y_t + \varepsilon^{\hat u}_t, \qquad \bar u_t = \bar u_{t-1} + \varepsilon^{\bar u}_t
$$

$$
nuci_t = \overline{nuci}_t + \kappa\,\hat y_t + \varepsilon^{nuci}_t, \qquad
\overline{nuci}_t = \rho_{nuci}\,\overline{nuci}_{t-1} + (1-\rho_{nuci})\,nuci^{ss} + \varepsilon^{\overline{nuci}}_t
$$

### Bloco externo (EUA)

Processos simples, que o [satélite de premissas externas](../referencia/api/satelites.md) condiciona com as medianas do FOMC e o potencial do CBO ([ADR 0016](../adr/0016-premissas-externas-so-eua.md)); o hiato fecha em linha reta ([ADR 0083](../adr/0083-hiato-dos-eua-fecha.md)):

$$
\hat y^*_t = \rho_{yrw}\,\hat y^*_{t-1} + \varepsilon^{y*}_t, \qquad
\pi^*_t = \rho_{pirw}\,\pi^*_{t-1} + (1-\rho_{pirw})\,\pi^{*ss} + \varepsilon^{\pi*}_t
$$

$$
i^*_t = \rho_{rsrw}\,i^*_{t-1} + (1-\rho_{rsrw})\Big[\bar r^*_t + \pi^*_t + 0{,}5\,(\pi^*_t - \pi^{*ss}) + 0{,}5\,\hat y^*_t\Big] + \varepsilon^{i*}_t
$$

$$
r^*_t = i^*_t - E_t\,\pi^{*,4}_{t+4}, \qquad
\bar r^*_t = \rho_{rrrw}\,\bar r^*_{t-1} + (1-\rho_{rrrw})\,r^{*ss} + \varepsilon^{\bar r*}_t
$$

### As equações no código

O modelo lê exatamente estas linhas de `qpm/modelo.py` (`X{-1}` é a defasagem; `X{+1}`, a expectativa um trimestre à frente):

<!-- gerado:equacoes -->

## Calibração

Valores vigentes no código. Cada mudança relevante tem um ADR com o teste que a sustentou.

<!-- gerado:calibracao -->

### Choques

Os desvios-padrão dividem tendência e hiato no filtro de Kalman e medem, em desvios-padrão, o tamanho dos tunes do analista.

<!-- gerado:choques -->

## Solução

O motor (`qpm/motor.py`) lê as equações com sympy e monta a forma estrutural

$$
A\,E_t\,x_{t+1} + B\,x_t + C\,x_{t-1} + D\,\varepsilon_t + k = 0 .
$$

Defasagens e avanços maiores que um viram variáveis auxiliares. A solução de expectativas racionais tem a forma

$$
x_t = c + P\,x_{t-1} + Q\,\varepsilon_t ,
$$

em que \(P\) resolve \(A P^2 + B P + C = 0\). O motor itera \(P \leftarrow -(B + A P)^{-1} C\) até convergir, confere o resíduo, exige raízes de \(P\) dentro do círculo unitário (as tendências têm raiz unitária) e verifica a condição de Blanchard-Kahn pela decomposição QZ. Depois, \(Q = -(AP + B)^{-1} D\) e \(c = -(AP + A + B)^{-1} k\).

É essa forma reduzida (\(c\), \(P\), \(Q\) e o estado inicial) que cada vintage grava e que a interface usa para refazer a projeção no navegador ([ADR 0002](../adr/0002-nuvem-actions-pages-motor-duplicado.md)).

## Filtro e ponto de partida

O hiato, o potencial, o juro neutro e o câmbio real de equilíbrio não são observados. O filtro e o suavizador de Kalman os estimam a partir das observáveis:

<!-- gerado:observaveis -->

A equação de medida é \(y_t = H x_t + u_t\), com \(H\) selecionando as observáveis e erro de medida pequeno (variância \(10^{-4}\)). O estado começa em zero com variância grande (inicialização quase difusa), e os trimestres com dado faltante são tratados um a um. O suavizador é o de Rauch-Tung-Striebel. O último estado suavizado do histórico é o ponto de partida da projeção. O câmbio nominal \(L\_S\) (100·log da PTAX) é observado a partir do último trimestre com câmbio real observado; antes dele seria redundante com \(L\_Z\) e a inflação.

### Borda irregular

O histórico termina no último trimestre com PIB, \(T\). Os trimestres seguintes entram no filtro com o que já saiu deles ([ADR 0043](../adr/0043-borda-irregular.md)): toda observável com o trimestre fechado, como no histórico, e, com o trimestre incompleto, só Selic, câmbio nominal, Focus 12 meses, meta percebida e Brent ([ADR 0077](../adr/0077-brent-na-borda.md)), pela média do que já saiu; no câmbio, os dias que faltam no trimestre repetem a última PTAX ([ADR 0080](../adr/0080-ptax-do-mes-em-curso.md)). O PIB e os meses avulsos do IPCA ficam com os satélites. Os \(k\) trimestres da borda continuam sendo os primeiros da projeção; a base passa por eles com os choques implícitos no estado suavizado,

$$
\hat\varepsilon_{T+p} = \arg\min_{\varepsilon}\big\lVert \hat x_{T+p} - c - P\,\hat x_{T+p-1} - Q\,\varepsilon \big\rVert, \qquad p = 1, \dots, k,
$$

(mínimos quadrados sem a linha de \(L\_S\), que é identidade), e os tunes se somam por cima.

Os desvios dos choques do PIB potencial fazem o potencial absorver parte das recessões, o que reduziu o viés da projeção do PIB ([ADR 0011](../adr/0011-potencial-flexivel.md)).

### Estimação dos desvios dos choques

Desde a 1.9.0 (reestimados na 1.10.0, com o bloco fiscal e o Focus 12 meses), os desvios \(\sigma\) dos choques que movem as observáveis são estimados por máxima verossimilhança a posteriori ([ADR 0033](../adr/0033-desvios-dos-choques-estimados.md)), com os parâmetros estruturais fixos:

$$
\hat\sigma = \arg\max_{\sigma}\; \sum_{t > 8} -\tfrac12\left(\log\lvert S_t\rvert + v_t' S_t^{-1} v_t\right) \;-\; \sum_j \frac{(\log\sigma_j - \log\sigma^{cal}_j)^2}{2 \cdot 0{,}25^2},
$$

com \(v_t\) e \(S_t\) o erro de previsão do filtro e a variância dele, e \(\sigma^{cal}\) a calibração até a 1.8.0 (para os choques do primário, da dívida e do Focus 12 meses, a calibração inicial da 1.10.0). Desde a 1.40.0, os choques do desemprego, da capacidade, do capital e da força de trabalho também são estimados, e a amostra exclui o produto e os fatores de 2020T1 a 2021T2 ([ADR 0084](../adr/0084-potencial-pela-funcao-de-producao.md)).

## Projeção e tunes

Sem julgamento, a projeção é \(x_{t+h} = c + P\,x_{t+h-1}\), mais \(Q\,\hat\varepsilon_{t+h}\) nos trimestres da borda irregular: o cenário base do modelo, gravado em cada vintage.

O analista condiciona a projeção com **tunes**: fixa o valor de uma variável num trimestre. Cada variável tunável tem um choque associado. No trimestre do tune, o motor escolhe o choque que leva a variável exatamente ao valor pedido:

$$
x_{t+h} = c + P\,x_{t+h-1} + Q_{\cdot,j}\,\varepsilon_j, \qquad
\varepsilon_j \text{ tal que } x^{(i)}_{t+h} = \text{valor do tune}.
$$

Todos os tunes são resolvidos juntos, num sistema linear com um choque por tune; dois tunes não podem usar o mesmo choque no mesmo trimestre. O tamanho do choque, em desvios-padrão, mostra quão improvável é o tune para o modelo.

Por padrão, o choque é uma **surpresa** no trimestre do tune ([ADR 0014](../adr/0014-tunes-exatos-nao-antecipados.md)). Um tune **antecipado** é conhecido pelos agentes desde o início da projeção ([ADR 0031](../adr/0031-tunes-antecipados.md)). Para a forma estrutural \(A\,E_t x_{t+1} + B\,x_t + C\,x_{t-1} + D\,\varepsilon_t + k = 0\), a solução com choques conhecidos é

$$
x_t = c + P\,x_{t-1} + \sum_{j \ge 0} J^{j} Q\,\varepsilon_{t+j}, \qquad J = -(A P + B)^{-1} A,
$$

de modo que um choque antecipado no trimestre \(s\) entra em cada trimestre \(p \le s\) da projeção como \(J^{s-p} Q\,\varepsilon_s\) e se propaga por \(P\). Como a trajetória é linear nos choques, surpresas e antecipados são resolvidos no mesmo sistema.

<!-- gerado:tunaveis -->

## Leque de incerteza

A projeção vem com faixas de probabilidade calculadas pelo próprio modelo ([ADR 0023](../adr/0023-leque-de-incerteza.md)). O filtro dá a covariância suavizada do estado no último trimestre do histórico, \(P_0\), já com o câmbio nominal observado. Nos \(k\) trimestres da borda irregular, \(\Sigma_p\) é a covariância suavizada do filtro ([ADR 0043](../adr/0043-borda-irregular.md)); depois, o erro de projeção acumula a incerteza do ponto de partida e a dos choques futuros:

$$
\Sigma_h = P\,\Sigma_{h-1}\,P' + Q\,\mathrm{diag}(\sigma^2)\,Q' \;\; (h > k), \qquad \Sigma_0 = P_0,
\qquad \mathrm{Cov}(x_{t+a}, x_{t+b}) = P^{a-b}\,\Sigma_b \;\; (a \ge b).
$$

A faixa de um trimestre é \(g(x_{t+h} \pm z\,\sqrt{\Sigma_h^{(ii)}})\), com \(g\) a conversão para a unidade exibida e \(z\) o quantil normal (0,674 para 50%, 1,036 para 70%, 1,645 para 90%). As contas anuais \(f\) (PIB médio, IPCA dezembro sobre dezembro, Selic no fim do ano, câmbio de dezembro) usam o método delta, \(\mathrm{dp}(f) = \sqrt{\nabla f'\,C\,\nabla f}\), com \(C\) a covariância entre horizontes das variáveis que entram em \(f\). As derivadas usam \(\partial g/\partial x = 1 + v/100\) para as taxas em log, \(S/100\) para o câmbio e, no PIB médio, \(\partial f/\partial L\_GDP_q = N_q/B\) para os trimestres do ano e \(-A\,N_q/B^2\) para os do ano anterior (\(N\) o nível, \(A\) e \(B\) as somas dos níveis dos dois anos).

As faixas têm a mesma largura em torno da base e da casa: os tunes entram como choques fixos e o modelo é linear.

## Decomposição por choques

Como o modelo é linear, cada trajetória é a soma exata das condições iniciais com a contribuição de cada choque ([ADR 0024](../adr/0024-decomposicao-por-choques.md)):

$$
x_t = x^0_t + \sum_j z^{(j)}_t, \qquad x^0_t = c + P\,x^0_{t-1}, \qquad z^{(j)}_t = P\,z^{(j)}_{t-1} + Q_{\cdot j}\,\varepsilon_{j,t}.
$$

No histórico, \(x^0\) parte do primeiro trimestre da amostra e os choques são os do estado suavizado, \(Q\,\hat\varepsilon_t = \hat x_t - c - P\,\hat x_{t-1}\) (mínimos quadrados, sem a linha do câmbio nominal). Na projeção, os choques são os da borda irregular na base (zero depois dela) e, na casa, esses mais os dos tunes; a soma das contribuições dos tunes é exatamente a diferença entre a casa e a base. Os choques são agrupados assim:

<!-- gerado:grupos_choques -->

## Blocos a jusante de inflação por grupo e de demanda

O IPCA por grupo divide o núcleo \(x\) (industriais \(a\) e serviços \(b\)) e o não-núcleo (alimentação no domicílio e administrados) pela diferença \(d = b - a\), que segue um AR(1) com média \(\mu\) ([ADR 0032](../adr/0032-inflacao-por-grupo-e-demanda-e-oferta.md)):

$$
d_t = \mu + \rho\,(d_{t-1} - \mu), \qquad a_t = x_t - w_b\,d_t, \qquad b_t = x_t + w_a\,d_t,
$$

com \(w_a\) e \(w_b\) os pesos relativos dos grupos no bloco; \(w_a a_t + w_b b_t = x_t\). Os componentes do PIB crescem em 4 trimestres segundo

$$
g_{k,t} = \alpha_k + \beta_k\,g^{PIB}_t + \gamma_k\,\Delta_4 z_t + \delta_k\,y^*_t,
$$

com \(\Delta_4 z\) a variação do hiato do câmbio real em 4 trimestres e \(y^*\) o hiato dos EUA (só nas exportações).

## Contas fiscais a jusante

Desde a 1.10.0 ([ADR 0036](../adr/0036-contas-fiscais-a-jusante.md)), os juros nominais em 12 meses saem da dívida e da Selic da projeção, com a razão \(k\) média dos últimos 8 trimestres:

$$
j_t = k\;\bar d_{t-4,t-1}\;\bar i_{t-3,t}\,/\,100, \qquad
nom_t = p^{obs}_t - j_t,
$$

com \(\bar d\) e \(\bar i\) médias de quatro trimestres da dívida bruta e da Selic. O primário em reais usa o PIB nominal do bloco de PIB nominal.

Desde a 1.30.0 ([ADR 0071](../adr/0071-arrecadacao-e-precos-ao-produtor.md)), a arrecadação federal \(R\) cresce com o PIB nominal \(Y\), com elasticidade \(\varepsilon\) estimada por ano desde 2001. No ano em curso, com o acumulado \(R^{ac}\) divulgado até o mês \(m\):

$$
R_a = R_{a-1}\left(\frac{Y_a}{Y_{a-1}}\right)^{\varepsilon}, \qquad
R_a = R^{ac}_{a,m} + \big(R_{a-1} - R^{ac}_{a-1,m}\big)\left(\frac{Y_a}{Y_{a-1}}\right)^{\varepsilon}.
$$

A receita líquida do governo central (Resultado do Tesouro Nacional) usa a mesma conta, com elasticidade própria ([ADR 0073](../adr/0073-fontes-oficiais-aneel-rtn-ipea.md)). O primário do modelo não muda com elas.

## Contas externas a jusante

Desde a 1.14.0 ([ADR 0042](../adr/0042-contas-externas.md)), cada fluxo do balanço de pagamentos \(f\) (exportações, importações, serviços, rendas, investimento direto) repete a razão ao PIB de 12 meses em dólares do mesmo trimestre do ano anterior:

$$
f_t = f_{t-4}\,\frac{Y^{\$}_t}{Y^{\$}_{t-4}}, \qquad
Y^{\$}_t = \frac{Y_t}{\tfrac14\sum_{k=0}^{3} e_{t-k}},
$$

com \(Y\) o PIB nominal de 12 meses em reais, que cresce pelo PIB e pelo IPCA da projeção, e \(e\) o câmbio. As transações correntes somam bens, serviços e rendas; a necessidade de financiamento externo é \(-(TC + IDP)\) em % do PIB.

## Juros de mercado a jusante

Desde a 1.12.0 ([ADR 0040](../adr/0040-juros-de-mercado-a-jusante.md)), a taxa prefixada de prazo \(h\) anos no fim de cada ano da projeção é a Selic média projetada no prazo mais o prêmio de prazo do satélite de curva, que volta à média histórica:

$$
i_t(h) = \frac{1}{4h}\sum_{k=1}^{4h} i_{t+k} + \bar\pi(h) + \rho^{\,t}\,\big(\pi_0(h) - \bar\pi(h)\big),
$$

com \(\pi_0(h)\) o último prêmio medido, \(\bar\pi(h)\) a média desde 2010, \(\rho = 0{,}8\) e \(t\) em trimestres desde o início da projeção.

## Energia a jusante

Desde a 1.25.0 ([ADR 0058](../adr/0058-energia-a-jusante.md)), a demanda de diesel, do ciclo Otto e de eletricidade cresce com o PIB da projeção: \(g^k_a = \alpha_k + \beta_k\,g^{PIB}_a\), estimada por ano de 2004 em diante sem 2020–21. Os preços de energia (gasolina, diesel e gás de botijão no IPCA) vêm da última edição do satélite de combustíveis.

## Tabela anual

A tabela anual da interface, do relatório e do congelamento usa as mesmas convenções em Python (`qpm.rodada.tabela_anual`) e no navegador (`site/motor.js`):

- **PIB**: crescimento da média anual sem ajuste sazonal, como no IBGE ([ADR 0081](../adr/0081-pib-anual-na-definicao-do-ibge.md)). Com \(N_t\) o índice sem ajuste e \(Y_t\) o nível dessazonalizado, os trimestres por sair são \(N_t = N_{t-4}\,(Y_t / Y_{t-4})\,e^{\lambda b_t / 100}\), com \(b_t = 1\) no 1º trimestre de ano bissexto, \(-1\) no do ano seguinte e 0 no resto, e \(\lambda \approx 1\) estimado desde 1999;
- **IPCA**: dezembro sobre dezembro, dessazonalizado. Como o IPCA tri anualizado é a soma das variações mensais, a variação em 4 trimestres do 4º tri soma os 12 meses do ano;
- **Selic e câmbio**: média do 4º trimestre. O bloco a jusante `blocos.mercado` converte para as definições do Focus (meta no fim do ano e média de dezembro);
- **Hiato**: média do ano.

## Limites desta versão

- Calibração, não estimação conjunta; as variâncias dos choques são um ponto de partida.
- Tunes antecipados são conhecidos desde o início da projeção; ainda não há antecipação parcial (conhecida só alguns trimestres antes).
- Sem bloco de energia (ver o [roadmap](../roadmap.md)). O bloco fiscal não tem regra fiscal explícita nem receita e despesa separadas; essas contas ficam a jusante e no satélite fiscal.
- O leque de incerteza usa as variâncias calibradas dos choques e não inclui a incerteza dos parâmetros nem a do julgamento.
- Núcleo com pesos fixos de ago/26 ([ADR 0019](../adr/0019-nucleo-com-pesos-fixos.md)).

## Referência

Berg, A., Karam, P. e Laxton, D. (2006). *A Practical Model-Based Approach to Monetary Policy Analysis — Overview*. IMF Working Paper 06/80.
