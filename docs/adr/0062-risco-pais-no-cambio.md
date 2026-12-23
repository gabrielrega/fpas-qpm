# ADR 0062 — Risco-país: EMBI+ testado e fora do satélite

- **Status:** Aceita (1.26.0)
- **Data da decisão:** 2026-12-23
- **Origem:** Fase 7A do roadmap, item 7.4

## Contexto

O item 7.4 pedia levar o EMBI+ Brasil (Ipeadata) à decomposição e à correção de erros do BEER, e compará-lo com o risco doméstico do BVAR, que já sugere `RR_BAR`.

**A série acabou:** o último EMBI+ no Ipeadata é de 30/07/2024. O teste vai até 2024T2.

- **Explica, mas não prevê.** A variação do EMBI+ no mesmo trimestre leva o R² ajustado da equação do câmbio real de 0,12 para 0,60 (t = 7,8). A variação defasada não acrescenta nada (t = −0,1).
- **Fora da amostra, piora.** RMSE do câmbio real em 4 trimestres: 14,40 no BEER, 14,60 com o EMBI+ na correção de erros e 15,75 com ele entre os fundamentos (p de 0,26 ou mais).
- **O BVAR já traz a informação.** O choque de risco doméstico tem correlação diária de 0,42 com a variação do EMBI+ e o de risco global, de 0,66. Por trimestre, a contribuição do risco doméstico ao juro de 10 anos tem correlação de 0,67 com o EMBI+, e as duas medidas têm a mesma relação com a variação do prêmio do QPM (0,31 e 0,32).

## Decisão

- O EMBI+ não entra no satélite: não há série viva e não melhora a previsão.
- A sugestão de `RR_BAR` continua saindo do risco doméstico do BVAR.

## Alternativas consideradas

- **CDS do Brasil:** sem série pública com licença de uso.
- **Índices de spread de emergentes no FRED (ICE BofA):** regionais, não do Brasil.
- **Calcular o spread dos títulos soberanos em dólar:** pede preços diários de bônus, sem fonte pública estável.

## Consequências

- O EMBI+ serve de validação externa do BVAR: os choques de risco sobem com ele, como com o VIX e o VXEWZ.
- A cópia local da série fica em `dados/cache`, só para o teste.
