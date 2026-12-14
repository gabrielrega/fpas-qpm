# FPAS · QPM Brasil

Modelo central do FPAS da consultoria: um QPM de economia aberta (Berg, Karam e Laxton, 2006), calibrado para o Brasil, com bloco externo dos EUA. Roda sozinho na nuvem (GitHub Actions) e tem uma interface estática (GitHub Pages) onde o analista monta a projeção da casa com tunes.

Código próprio, só dados públicos.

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
2. **Interface** (`site/`). Mostra o que mudou desde a vintage anterior, os meses já divulgados do trimestre corrente, os gráficos e a tabela anual. Na aba *Montar a projeção*, o analista fixa trajetórias (Selic, IPCA, PIB, hiato, câmbio, juro neutro, variáveis dos EUA) e o modelo refaz a projeção na hora, no próprio navegador. A tabela de choques mostra o tamanho, em desvios-padrão, do choque que cada tune exige.
3. **Congelamento** (`.github/workflows/congelar.yml`). O botão *Enviar para congelar* abre o GitHub com o arquivo da rodada pronto em `rodadas/`. O commit registra quem fez. O Actions refaz a conta em Python, sobre a vintage de base (o resultado não muda se os dados forem atualizados depois), e a rodada vira a projeção da casa vigente.

## Modelo

Equações em `qpm/modelo.py`, em texto, com `X{-1}` para defasagens e `X{+1}` para expectativas:

- **IS**: hiato depende do próprio passado, das condições monetárias reais (hiato do juro real e do câmbio real) e do hiato dos EUA.
- **Phillips**: inflação trimestral anualizada, híbrida (passado e expectativa), com custos marginais reais (hiato e câmbio real).
- **Taylor**: Selic suavizada, reage à inflação esperada 3 trimestres à frente contra a meta e ao hiato.
- **Juro real ex ante**: Selic menos a inflação esperada para os próximos 12 meses (o mesmo para os EUA).
- **UIP** em termos reais, com expectativa híbrida e prêmio de risco.
- **Tendências**: PIB potencial, juro neutro (= juro neutro dos EUA + tendência do câmbio real + prêmio), câmbio real de equilíbrio e meta percebida.
- **Meta percebida**: no lugar da meta do CMN, o modelo usa a mediana do Focus para o IPCA de 3 anos-calendário à frente (média do trimestre). Na projeção, ela converge devagar (ρ = 0,95) para a meta de 3%.
- **EUA**: hiato, CPI e Fed funds em processos simples.

Taxas estão em capitalização contínua (100·log(1+r)); a interface converte para % a.a. comum. O câmbio nominal R$/US$ sai de uma identidade a partir do câmbio real e do diferencial de inflação.

`qpm/motor.py` lê as equações (sympy), resolve as expectativas racionais (iteração da equação matricial quadrática, com checagem de Blanchard-Kahn), roda o filtro e o suavizador de Kalman e projeta com tunes. `site/motor.js` repete a conta da projeção no navegador; o teste `test_paridade_python_js` garante que as duas dão o mesmo resultado.

**Bloco de curto prazo.** A cada rodada, o pipeline monta tunes automáticos para o início da projeção (`dados.curto_prazo`):

- IPCA dessazonalizado do trimestre corrente e do seguinte: meses já divulgados pelo IBGE; meses à frente pela mediana do Focus mensal, dessazonalizada com os fatores implícitos do IBGE.
- Selic do trimestre corrente: meses realizados e, no resto, a meta vigente.
- Câmbio do trimestre corrente: PTAX dos meses realizados e, no resto, o último mês.

O cenário base da vintage já vem condicionado a eles. Na interface, o analista pode desligá-los, e um tune dele no mesmo trimestre e no mesmo choque substitui o automático. É aqui que entram choques de custos, tarifas ou guerras que a política monetária não controla.

**Tunes.** Cada tune é exato e usa o choque da própria equação (Selic → choque de política, IPCA → choque de Phillips etc.). O choque é escolhido trimestre a trimestre e não é antecipado pelos agentes. Dois tunes no mesmo trimestre não podem usar o mesmo choque (ex.: IPCA 12 meses e IPCA trimestral).

## Dados

| Variável | Fonte |
|---|---|
| PIB dessazonalizado | BCB SGS 22109 |
| IPCA dessazonalizado | IBGE SIDRA 118 (reserva: SGS 433 dessazonalizado no pipeline) |
| Selic | BCB SGS 4189 |
| Câmbio R$/US$ | BCB SGS 3698 (PTAX venda, média mensal) |
| Meta percebida | BCB Focus, IPCA 3 anos à frente (Olinda) |
| IPCA mensal esperado | BCB Focus mensal (Olinda) |
| Meta Selic vigente | BCB SGS 432 |
| Meta do CMN (referência e reserva) | em `qpm/dados.py` |
| PIB e PIB potencial dos EUA | FRED GDPC1, GDPPOT (CBO) |
| CPI dos EUA | FRED CPIAUCSL |
| Fed funds | FRED FEDFUNDS |

O câmbio real é bilateral: PTAX × CPI dos EUA / IPCA. Amostra a partir de 2004T1.

## Rodar localmente

```
pip install -r requirements.txt
python -m pytest -q              # testes do motor (sem rede; inclui paridade com o JS, se houver node)
python -m qpm.rodada --forcar    # baixa dados e grava vintage
python -m qpm.congelar rodadas/<arquivo>.json
python -m qpm.publicar && python -m http.server -d site
```

## Configuração do repositório (uma vez)

- *Settings → Pages → Source*: **GitHub Actions**.
- *Settings → Actions → General → Workflow permissions*: **Read and write**.
- Rodar *Actions → Rodada automática → Run workflow* com "forçar" para criar a primeira vintage.
- Recomendado: criar o secret `FRED_API_KEY` (chave gratuita em fred.stlouisfed.org). Sem ela, o pipeline usa o CSV público do FRED, que às vezes não responde a servidores do GitHub. Se a fonte falhar, a rodada usa a última cópia baixada em `dados/cache/` e registra isso nas fontes da vintage.

## Limites desta versão

- **Calibração, não estimação.** Os parâmetros e as variâncias dos choques (que dividem tendência e hiato) são um ponto de partida e precisam ser revistos.
- **Tunes não antecipados.** Uma trajetória de Selic imposta entra como surpresa a cada trimestre. A versão com choques antecipados (o mercado já conhece a trajetória) fica para depois.
- **Sem bloco de energia, sem leque de incerteza, sem cenários alternativos e sem decomposição por choques.** Estão no plano das próximas fases.
- **Petróleo e economia global** entram hoje só como tunes nas variáveis dos EUA.
