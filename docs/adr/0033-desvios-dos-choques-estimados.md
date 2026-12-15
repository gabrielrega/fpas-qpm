# ADR 0033 — Desvios dos choques estimados por máxima verossimilhança a posteriori

- **Status:** Aceita (implementada na 1.9.0); muda os números do [ADR 0011](0011-potencial-flexivel.md) e as larguras do [ADR 0023](0023-leque-de-incerteza.md)
- **Data da decisão:** 2026-12-15
- **Origem:** roadmap (bloco central "estimação das variâncias", antecipado da Fase 5)

## Contexto

Os desvios-padrão dos choques eram calibrados à mão. Eles dividem tendência e hiato no filtro, medem o tamanho dos tunes e, desde a 1.3.0, dão a largura do leque. Uma checagem de cobertura (origens de 2012 em diante, projeções de 4 trimestres a partir do estado filtrado na hora, sem alvos em 2020–21) mostrou que as faixas calibradas eram **estreitas demais**: só 57% dos IPCA realizados caíam na faixa de 70% (79% na de 90%), 53% para a Selic e 55% para o PIB.

## Decisão

- Os desvios dos 15 choques que movem as observáveis do filtro univariado são estimados por **máxima verossimilhança a posteriori**: verossimilhança gaussiana pela decomposição dos erros de previsão do filtro de Kalman (sem os 8 primeiros trimestres, por causa da priori difusa), com os parâmetros estruturais fixos e uma **priori log-normal** centrada na calibração anterior, com desvio de 0,25 no log.
- Os quatro choques de desemprego e de utilização da capacidade não movem as observáveis e ficam calibrados.
- A estimação fica em `analises/estimar_variancias.py`, que também mede a cobertura; o resultado entra em `qpm/modelo.py` com a calibração anterior comentada ao lado. A priori fica centrada sempre na calibração até a 1.8.0 (`CALIBRACAO`), para a reestimação não andar sozinha a cada vintage.
- A reestimação é deliberada (uma mudança de modelo, pelo laboratório), não automática a cada vintage.

## Resultado

| | Calibrado | Estimado |
|---|---|---|
| Log-verossimilhança | −1.877 | −1.287 |
| Cobertura da faixa de 70% (IPCA / Selic / PIB) | 57% / 53% / 55% | 77% / 72% / 68% |
| Cobertura da faixa de 90% (IPCA / Selic / PIB) | 79% / 81% / 66% | 94% / 91% / 85% |

Os choques que mais mudam: hiato do produto (0,70 → 1,37), núcleo (0,80 → 1,58), não-núcleo (4,0 → 5,7), tendência do câmbio real (2,0 → 6,8) e os do bloco dos EUA. O hiato filtrado quase não muda (correlação de 0,98 com o anterior), nem a projeção central; as faixas ficam mais largas (desvio do IPCA a 4 trimestres de 1,8 para 2,7 p.p.), e os tunes passam a parecer menores em desvios-padrão.

## Alternativas

- **Máxima verossimilhança pura** (sem priori): verossimilhança um pouco maior (−1.262), mas a tendência do câmbio real vai a 11,7 e o juro neutro dos EUA a 0,89, valores que tiram quase toda a variação do câmbio do hiato.
- **Priori mais frouxa (0,5 no log):** mesma cobertura, com os mesmos excessos da máxima verossimilhança pura, só menores.
- **Estimar também os parâmetros estruturais:** muda o modelo inteiro; fica para depois, com o conjunto de estimativas do hiato.
- **Inflar o leque à mão:** resolveria a cobertura sem mexer no filtro, mas sem base na verossimilhança.

## Consequências

- O leque fica mais largo e passa a cobrir perto do nominal no passado. A cobertura das rodadas reais continua sendo medida na avaliação ex post.
- O hiato da faixa de 70% fica largo demais (cobertura de 89–94%), porque o "realizado" do hiato é o próprio estado suavizado.
- A vintage muda (o código do modelo entra na assinatura); a primeira rodada depois do merge grava uma vintage nova.
