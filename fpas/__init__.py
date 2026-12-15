"""Base comum do FPAS: coleta de dados públicos, contrato dos satélites,
avaliação fora da amostra e relatório padrão.

Os satélites (``satelites/``) e o QPM (``qpm/``) usam estes módulos para não
repetir coleta, formato de saída e métricas ([ADR 0021](../../adr/0021-satelites-como-produtos-independentes.md)).

Submódulos: `dados`, `satelite`, `avaliacao` e `relatorio`.
"""
