# ADR 0029 — Satélite de mercado de trabalho: PNAD dessazonalizada e Novo Caged, sem tunes

- **Status:** Aceita (implementada na 1.5.0)
- **Data da decisão:** 2026-12-15
- **Origem:** Fase 1 do roadmap (satélites)

## Contexto

O desemprego e a massa salarial interessam a clientes e ao bloco a jusante de trabalho, mas o desemprego está fora do filtro do QPM ([ADR 0012](0012-filtro-univariado.md)) e não é tunável. O emprego formal do Novo Caged sai todo mês e antecipa a PNAD.

## Decisão

- Séries mensais da PNAD Contínua (trimestre móvel) do SGS, dessazonalizadas por fatores mensais aditivos nas variações (sem 2020–21), e o estoque de emprego formal dessazonalizado do Novo Caged.
- Equações simples: a variação da desocupação depende das duas anteriores e do crescimento de 3 meses do emprego formal; a da ocupação, da anterior e do emprego formal; o rendimento real segue um AR(1) da variação; a massa é ocupação vezes rendimento. O Caged futuro segue um AR(1).
- Avaliação pseudo-fora da amostra desde 2016 contra o passeio aleatório e o mesmo modelo sem o Caged.
- **Sem tunes:** o satélite é produto independente e insumo do bloco a jusante de trabalho.

## Alternativas

- **Dessazonalização pelo X-13:** mais padrão, mas dependeria de binário externo; os fatores aditivos são estáveis o suficiente para a desocupação.
- **Seguro-desemprego como indicador:** não está no SGS; pode entrar com outra coleta.

## Consequências

- Na avaliação inicial, o modelo com o Caged erra bem menos que o passeio aleatório e que o modelo sem o Caged de 1 a 12 meses.
- O bloco a jusante ainda usa só o último dado observado; ligar a projeção do satélite ao bloco fica para a próxima versão.
