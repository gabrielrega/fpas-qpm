# ADR 0082 — CPI dos EUA de mês sem divulgação

- **Status:** Aceita (implementada na 1.38.0)
- **Data da decisão:** 2026-12-31
- **Origem:** erro achado na reescrita do QPM em R (`qpm-brasil`); regra definida pelo Gabriel

## Contexto

Não há CPI dos EUA de outubro de 2025. O 4º trimestre ficava incompleto e saía da base, e a variação do 1º trimestre de 2026 era calculada contra o 3º de 2025, mas anualizada como se fosse de um trimestre só: 6,0% no lugar de cerca de 3,9%. O câmbio real do 4º trimestre de 2025 também ficava sem dado.

## Decisão

- Um mês sem divulgação no meio da série recebe a **média dos dois meses anteriores**, em nível (`fpas.dados.preencher_cpi_eua`). Outubro de 2025 fica em 323,768, a média de agosto (323,291) e setembro (324,245).
- A regra só vale para falha isolada. Dois meses seguidos sem dado, ou o mês que ainda não saiu, ficam em branco.
- A variação trimestral nunca atravessa um trimestre sem dado: ele fica em branco, e o seguinte também.
- Vale para o QPM e para o satélite EUA, que usava a mesma série na diferença entre CPI e PCE.

## Evidência

Mesmos dados (cópia local de 31/12/2026), CPI dos EUA em % a.a. tri anualizada:

| Tratamento | 2025T4 | 2026T1 | Juro neutro no último trimestre |
|---|---|---|---|
| Até a 1.37.1 | sem dado | 5,99 | 6,14 |
| Média dos dois meses anteriores | 2,12 | 3,87 | 6,19 |
| Média dos dois meses vizinhos | 2,48 | 3,51 | 6,19 |

Na projeção, a mudança máxima é de 0,03 p.p. na Selic, 0,01 p.p. no IPCA e no PIB em 4 trimestres e R$ 0,01 no câmbio.

## Alternativas consideradas

- **Média de setembro e novembro:** não implica queda do índice em outubro. Na projeção, dá o mesmo resultado (diferença de até 0,001 p.p. na Selic).
- **Deixar em branco e o filtro estimar** (como no `qpm-brasil`): perde também o câmbio real do trimestre.

## Consequências

- Em nível, a média dos dois anteriores fica abaixo do último dado quando os preços sobem: outubro de 2025 aparece com queda de 0,15%, e novembro, com alta de 0,40%. A inflação do trimestre fica um pouco menor e a do seguinte, um pouco maior.
- As vintages e rodadas já gravadas não mudam.
