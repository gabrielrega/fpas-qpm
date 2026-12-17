# ADR 0052 — Satélite de risco de recessão

- **Status:** Aceita (implementada na 1.23.0)
- **Data da decisão:** 2026-12-17
- **Origem:** Fase 5 do roadmap (satélite "Risco de recessão")

## Contexto

O roadmap pedia a chance de recessão em 4 trimestres, por probit com curva de juros, crédito e indicadores antecedentes, com a datação do Codace como referência. Desde 1999, o Codace datou cinco recessões: 2001, 2003, 2008–09, 2014–16 e 2020.

## Decisão

- **Dois alvos:** recessão no trimestre seguinte e em algum dos quatro trimestres seguintes.
- **Logits com poucos regressores:**
    - no trimestre seguinte, o crescimento do PIB em 4 trimestres e a variação em 4 trimestres da confiança do consumidor (Fecomercio-SP, SGS 4393);
    - em 4 trimestres, só a confiança.
- **Avaliação fora da amostra** desde 2012, pelo escore de Brier contra a frequência histórica. Os alvos usados em cada origem são só os que já tinham se realizado.

## Alternativas consideradas

- **Curva de juros:** o prefixado de 10 anos menos a Selic, desde 2006. Piorou o Brier em todos os horizontes (em 4 trimestres, 0,285 contra 0,261 da frequência).
- **Variação da Selic, confiança da indústria (CNI) e produção de veículos:** sozinhos ou combinados, ficaram acima da frequência histórica em 4 trimestres.
- **Probit com muitos indicadores:** com cinco recessões, sobreajusta.

## Consequências

- **Brier fora da amostra:**
    - no trimestre seguinte, 0,128 contra 0,180 da frequência histórica, em 58 origens;
    - em 4 trimestres, 0,224 contra 0,243, em 55 origens.
- **O ganho é modesto e depende de poucos episódios.** O satélite é indicador de risco, não previsão firme.
- **Com dados até o 3T26 e o 4T26:** 14% de chance de recessão no trimestre seguinte e 30% em 4 trimestres, contra frequências históricas de 18% e 33%.
- **Atualização da datação:** quando o Codace datar um novo ciclo, a lista `RECESSOES` e `ULTIMA_DATACAO` mudam à mão.
