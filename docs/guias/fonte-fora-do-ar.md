# Quando uma fonte sai do ar

As APIs do BCB, do IBGE e do FRED às vezes falham ou devolvem página de erro.

## O que o pipeline já faz

- Tenta de novo (o SGS alterna a consulta com e sem data inicial). Uma recusa (erros 401, 403, 404 e 410) não é repetida, salvo o 403 do IBGE, que costuma ser passageiro.
- Se a fonte falhar, usa a última cópia baixada em `dados/cache/` e registra isso na vintage. O painel mostra um aviso no topo (menos nas telas da casa e das rodadas, que são projeções já congeladas) e o selo "cópia local" em *Método e fontes*.
- As séries diárias do SGS vêm em janelas de 5 anos: se uma delas não vier, a série toda conta como falha.
- Um download vazio, ou que perde dados que a cópia já tinha (no começo ou no fim), conta como falha: a cópia fica (`fpas.dados.conferir`). Se a fonte encurtou a série de propósito, apague o arquivo dela em `dados/cache/`.
- Desemprego, PME, utilização da capacidade, capital e ocupados são opcionais: sem eles o modelo roda, mas o hiato perde informação.
- No FRED, se a primeira série falhar, não insiste nas outras.

## O que fazer

1. Confira em *Método e fontes* quais séries vieram da cópia local e até quando vão.
2. Se for só atraso da fonte, espere a próxima rodada automática (dias úteis, 10h17 e 18h17).
3. Para o FRED, crie o secret `FRED_API_KEY` no repositório (chave gratuita em fred.stlouisfed.org): a API oficial é mais estável que o CSV público.
4. Para forçar uma rodada quando a fonte voltar: *Actions → Rodada automática → Run workflow*.

Uma vintage feita com cópia local continua válida como registro; a próxima, com a fonte de volta, mostra as revisões em *O que mudou*.
