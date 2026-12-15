# ADR 0024 — Decomposição por choques em grupos, no histórico e na projeção

- **Status:** Aceita (implementada na 1.3.0)
- **Data da decisão:** 2026-12-15
- **Origem:** Fase 1 do roadmap (blocos centrais)

## Contexto

O analista precisa contar a história da projeção: por que a Selic está alta, quanto da inflação vem de alimentos e administrados, o que os tunes da casa mudaram em relação à base. O modelo é linear, então a trajetória é a soma exata das contribuições dos choques; faltava calcular e mostrar.

## Decisão

- **Histórico:** os choques são recuperados do estado suavizado, ``Q·e(t) = x(t) − c − P·x(t−1)``, por mínimos quadrados sem a linha do câmbio nominal (identidade fora do filtro que, no último trimestre, vem da PTAX). A trajetória é decomposta em condições iniciais e constante (a trajetória sem choques a partir do primeiro trimestre da amostra) mais a contribuição de cada choque, e a soma reproduz o estado suavizado.
- **Projeção:** a decomposição continua com os choques da projeção: zero na base, os dos tunes na casa. A parte dos tunes é, exatamente, a diferença entre a casa e a base.
- **Grupos:** os 19 choques são agrupados em 9 grupos com leitura econômica (`modelo.GRUPOS_CHOQUES`): demanda, núcleo, alimentos e administrados, política monetária, câmbio e prêmio de risco, meta percebida, EUA, potencial, trabalho e capacidade.
- **Unidades do modelo:** as contribuições ficam em unidades do modelo (taxas em % a.a. contínua, próximas de p.p.), porque só nelas a soma é exata.
- **Onde aparece:** vintage (histórico desde 2015 e estado final para continuar a conta), resultado congelado, relatório da rodada (quanto cada grupo de tunes mudou o IPCA e a Selic do 4º trimestre) e painel (gráfico de barras empilhadas na visão geral e na montagem, com o modo "casa − base"). O navegador continua a conta para a versão em montagem (`site/motor.js`, com teste de paridade).

## Alternativas

- **Decompor em relação ao estado estacionário** em vez das condições iniciais: as tendências (meta percebida, prêmio de risco) têm raiz quase unitária, e o estado estacionário fica longe da amostra; a parte das condições iniciais absorve isso sem distorcer as contribuições.
- **Mostrar os 19 choques:** ilegível num gráfico; os grupos ficam no código e podem ser revistos.
- **Contribuições na unidade exibida:** a conversão de taxas não é linear e a soma deixaria de fechar.

## Consequências

- A história do histórico depende do filtro: com a revisão dos dados, as contribuições dos trimestres recentes mudam de uma vintage para outra.
- O grupo de câmbio e prêmio junta o choque de curto prazo do câmbio com os das tendências do câmbio real e do prêmio; separar exigiria mais cores e menos leitura.
- Quando a casa é de uma vintage anterior, o painel combina o histórico da vintage atual com a projeção congelada.
