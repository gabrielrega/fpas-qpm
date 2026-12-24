# Atualizar as bibliotecas

As versões estão fixadas para que a mesma vintage dê os mesmos números em qualquer dia e máquina ([ADR 0078](../adr/0078-versoes-fixas-das-bibliotecas.md)). Atualizar é uma mudança como outra qualquer: num branch, com os testes e a comparação dos números.

| Arquivo | O que é |
|---|---|
| `requirements.in`, `requirements-docs.in` | O que o projeto usa diretamente, com a versão mínima. Edite este |
| `requirements.txt`, `requirements-docs.txt` | Todas as bibliotecas, inclusive as indiretas, com a versão exata. Gerado; é o que o Actions instala |

## Incluir uma biblioteca

Acrescente-a no `.in` e gere os arquivos de novo. As versões já fixadas não mudam:

```bash
pip install uv
uv pip compile --universal --python-version 3.12 requirements.in -o requirements.txt
uv pip compile --universal --python-version 3.12 requirements-docs.in -o requirements-docs.txt
```

## Atualizar

Use os mesmos comandos, com `--upgrade` (todas) ou `--upgrade-package yfinance` (uma). Os dois arquivos, nessa ordem: o segundo segue as versões do primeiro. Depois:

1. Instale e rode `python -m pytest -q` e `mkdocs build --strict`.
2. Compare a projeção: `python -m qpm.rodada --forcar`, contra a vintage anterior. Não faça o commit dessa vintage de teste.
3. Registre no `CHANGELOG.md` o que mudou, se algum número mudou.

## Quando atualizar

- Quando uma fonte parar por causa da biblioteca. O caso mais provável é o `yfinance`, que acompanha as mudanças do Yahoo: o satélite de câmbio passa a mostrar "cópia local" nas fontes.
- Quando houver correção de segurança (`pip-audit -r requirements.txt`).
- No mais, de tempos em tempos, longe de uma rodada.
