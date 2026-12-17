# ADR 0055 — Cenários para clientes

- **Status:** Aceita (implementada na 1.24.0)
- **Data da decisão:** 2026-12-17
- **Origem:** Fase 5 do roadmap (bloco a jusante "Cenários para clientes")

## Contexto

Cada cliente da consultoria quer o cenário num formato próprio: o de energia olha indústria, câmbio e administrados; o de varejo, consumo, desemprego e grupos do IPCA; o de crédito, Selic, curva, emprego e dívida. Tudo isso já existe na projeção da casa e nos blocos a jusante, espalhado.

## Decisão

- **Bloco a jusante só de montagem** (`blocos/cenarios.py`): junta, por ano, o que a casa já calcula. Entram a tabela anual do QPM, as definições de mercado, o PIB nominal, o desemprego, os grupos do IPCA, a demanda e oferta, as contas fiscais, os juros de mercado e as contas externas. Não faz conta nova.
- **Clientes e linhas num arquivo de configuração** (`blocos/cenarios.toml`). Cada linha tem rótulo, unidade, fonte e casas decimais. Para criar um cliente ou mudar uma tabela, basta editar o arquivo, sem mexer no código. Três clientes de partida: energia, varejo e crédito.
- **Saída:** `cenarios` no resultado congelado, uma seção no relatório da rodada e uma tabela por cliente no painel (casa vigente).

## Alternativas consideradas

- **Planilha por cliente gerada à parte:** duplicaria as contas e sairia de sincronia com a casa.
- **Variáveis novas para os clientes (Brent, preço de energia, inadimplência):** precisam dos blocos de energia (Fase 6) e de crédito por modalidade. Entram quando existirem.

## Consequências

- Rodadas congeladas antes da 1.24.0 não têm `cenarios`; o painel e o relatório simplesmente não mostram a seção.
- Uma fonte que falte num ano aparece como "–".
