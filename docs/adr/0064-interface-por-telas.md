# ADR 0064 — Interface por telas: casa, modelo base, satélites por tema e rodada

- **Status:** Aceita (1.27.0)
- **Data da decisão:** 2026-12-23
- **Origem:** Fase 7B do roadmap, itens 7.6 a 7.10

## Contexto

A aba inicial misturava a projeção da casa, a base do modelo e o Focus. Os 19 satélites apareciam numa lista só, e as sugestões, numa lista corrida por satélite, longe da variável que mudam. A aba Rodadas mostrava só a tabela anual e os tunes; o resto do resultado congelado ficava no relatório.

## Decisão

- **Projeção da casa** (tela inicial): só a rodada congelada. A base e o Focus aparecem quando o usuário escolhe comparar. Se a base de hoje se afastou da casa, um aviso de uma linha, sem números, oferece a comparação. Rodadas antigas abrem no mesmo formato, com o histórico da vintage em que foram congeladas.
- **Modelo base:** a vintage pura, atual ou antiga, com hiatos, tendências, equilíbrios, decomposição e o que mudou.
- **Satélites por tema:** sete temas padronizados em `fpas.satelite.TEMAS`, conferidos pelo teste das fichas. Dentro do tema, dois grupos, que saem da ponte: com variáveis, sugere tunes; sem variáveis, monitora ou alimenta contas derivadas.
- **Sugestões na grade de tunes:** uma linha por fonte (satélite, modo e opção) sob cada variável, alinhada aos trimestres. Aplica-se e retira-se por célula, por linha ou pelo grupo inteiro.
- **Tela da rodada:** todas as variáveis por trimestre e por ano, definições do mercado e do modelo, contas derivadas, cenários, tunes com a origem, comparação com a base da rodada, a base de hoje, a rodada anterior ou o Focus, e CSV com tudo o que o resultado guarda.

A interface continua só exibindo. As médias por ano ficam em `site/motor.js` (`porAnoSerie`).

## Alternativas consideradas

- **Manter a base ao lado da casa na tela inicial:** facilita ver o afastamento, mas repete a mistura que motivou a revisão. O aviso de uma linha guarda o alerta.
- **Lista de sugestões por satélite, além da grade:** duas formas de fazer o mesmo. O grupo inteiro se aplica a partir de qualquer linha dele.
- **Grupo declarado na ficha:** poderia contradizer a ponte.

## Consequências

- Aplicar um grupo dá os mesmos tunes e a mesma projeção da interface anterior (conferido nos 16 grupos de 23/12/2026).
- Um satélite novo entra na tela certa só pela ficha.
- Um bloco novo no resultado congelado entra sozinho no CSV; para aparecer na tela, entra em `BLOCOS_J` ou `GRUPOS_VAR` de `site/app.js`.
