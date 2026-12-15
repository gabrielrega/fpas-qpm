# ADR 0001 — QPM canônico de economia aberta, calibrado, em Python, só com dados públicos

- **Status:** Aceita · registro retroativo, a revisar
- **Data da decisão:** 2026-11
- **Origem:** 0.1.0; memória do projeto

## Contexto

A consultoria precisava de um modelo central para o FPAS: uma estrutura comum em que hiato, inflação, juros, câmbio e PIB conversem, onde o julgamento do analista entre de forma explícita e que possa rodar sozinho. A regra da consultoria é usar só dados públicos. O bloco de energia, que é o diferencial da casa, exige mais desenho e dados.

## Decisão

Adotar como núcleo um QPM de economia aberta na linha de Berg, Karam e Laxton (2006), com bloco externo dos EUA. Parâmetros calibrados (e revistos por testes fora da amostra), hiatos e tendências estimados por filtro de Kalman. Implementação própria em Python. A primeira versão é a canônica; o bloco de energia fica para uma segunda fase.

## Alternativas

- **DSGE estimado** (bayesiano): mais rigor formal, mas caro de manter, opaco para o julgamento e frágil com amostra curta e quebras do Brasil.
- **VAR/BVAR como núcleo**: bom para previsão de curto prazo, ruim para contar a história e para condicionar trajetórias de política.
- **Estimar o QPM por máxima verossimilhança desde o início**: adiado; a calibração com testes pontuais (IS, inflação, filtro) deu ganhos rápidos.
- **Usar Dynare/IRIS**: dependência de MATLAB/Octave, que não roda bem no GitHub Actions nem no navegador.

## Consequências

- O modelo é pequeno (uma forma reduzida de algumas dezenas de variáveis), o que permite refazer a projeção no navegador ([ADR 0002](0002-nuvem-actions-pages-motor-duplicado.md)).
- A calibração fica sob revisão contínua; cada mudança precisa de teste e de ADR.
- Energia, fiscal e expectativas com credibilidade imperfeita ficam fora da primeira versão (ver o roadmap).
