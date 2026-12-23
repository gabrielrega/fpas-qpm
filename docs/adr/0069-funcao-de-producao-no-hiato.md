# ADR 0069 — Função de produção no conjunto do hiato

- **Status:** Aceita (implementada na 1.30.0)
- **Data da decisão:** 2026-12-23
- **Origem:** item 7.18 do roadmap; pendência do [ADR 0051](0051-satelite-de-hiato.md)

## Contexto

O [ADR 0051](0051-satelite-de-hiato.md) deixou a função de produção para depois, por falta do estoque de capital. A série do Ipea não foi acessível no ambiente de trabalho.

## Decisão

Sexta medida no satélite de hiato, \(Y = A\,(K\cdot NUCI)^{0{,}4}\,[PEA\,(1-u)]^{0{,}6}\):

- **Capital:** inventário perpétuo da FBCF em volume (SGS 22113), com depreciação de 5% ao ano e capital inicial de 2,7 PIBs em 1996.
- **Trabalho:** ocupados da PNAD Contínua. Antes de 2012, a força de trabalho recua pelo crescimento médio observado.
- **Potencial:** produtividade, força de trabalho e desocupação nas tendências HP; utilização da capacidade na média.

É conferência, sem sugestão de tune, como as demais.

## Alternativas consideradas

- **Estoque de capital do Ipea:** preferível, se ficar acessível. No hiato, o nível do capital pesa pouco: ele é suave, e a tendência da produtividade o absorve.
- **Outra participação do capital:** 0,35 e 0,45 dão erro e revisão praticamente iguais.

## Consequências

- **Leitura:** 0,4% no 2026T3, perto do QPM (0,5%) e da mediana.
- **Previsão do núcleo:** RMSE de 2,04 contra 1,84 da média histórica (p = 0,52). Como as outras cinco, não ajuda a prever a inflação.
- **Revisão:** 2,08 p.p. entre a medida na hora e a final, tão alta quanto a do filtro HP, porque a tendência da produtividade também é HP.
- **Correlação de 0,92 com a utilização da capacidade:** não é evidência independente dela.
