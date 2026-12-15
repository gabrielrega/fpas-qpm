# ADR 0006 — Meta percebida no lugar da meta do CMN

- **Status:** Aceita · registro retroativo, a revisar
- **Data da decisão:** 2026-12-14
- **Origem:** 0.3.0

## Contexto

O modelo errava a inflação para baixo de forma sistemática: com a meta do CMN como âncora, projetava convergência rápida a 3%, enquanto as expectativas de longo prazo do mercado ficavam acima da meta.

## Decisão

A âncora nominal do modelo (`D4L_CPI_TAR`) passa a ser a meta percebida: a mediana do Focus para o IPCA de três anos-calendário à frente, média do trimestre. A meta do CMN fica como referência e como reserva quando o Focus falta. Na projeção, a meta percebida volta devagar a 3% (persistência revista no [ADR 0013](0013-ancoras-pelo-teste-fora-da-amostra.md)).

## Alternativas

- **Meta do CMN**: âncora oficial, mas fazia o modelo convergir a 3% muito antes do que o mercado esperava (na vintage de 14/12/2026, IPCA de 2027 em 2,3% contra 5,3% no Focus).
- **Expectativas com credibilidade imperfeita endógena**: mais completo, adiado.
- **Focus 12 meses como âncora**: mistura o ciclo com a âncora.

## Consequências

- O modelo usa um dado de mercado na âncora de longo prazo, não no curto prazo (que segue sem Focus; [ADR 0007](0007-sem-curto-prazo-automatico.md)).
- A Selic do modelo reage ao núcleo esperado contra a meta percebida, e não contra 3%.
