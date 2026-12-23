# Manter a documentação

A documentação faz parte do programa ([ADR 0020](../adr/0020-documentacao-como-parte-do-programa.md)): toda mudança no código atualiza a documentação **no mesmo commit**.

## O que atualizar

| Mudou | Atualize |
|---|---|
| Qualquer função pública | Docstring no estilo NumPy, com unidades e frequência das séries |
| Equação do modelo | Equação em LaTeX na [nota técnica](../explicacao/nota-tecnica.md) e ADR novo |
| Calibração, choque ou tunável | ADR novo; descrição em `mkdocs_hooks.py` se o parâmetro ou choque for novo (as tabelas saem do código) |
| Decisão de modelagem ou arquitetura | ADR novo em `docs/adr/`, no índice e no `nav` do `mkdocs.yml` |
| Satélite | `docs/referencia/api/satelites.md`, `ROADMAP.md`, guia se o fluxo mudou |
| Ponte, modo condicionado ou leitura de vintage por satélite | [Mapa de dependências](../referencia/mapa-de-dependencias.md) |
| Formato de arquivo, comando ou workflow | Página de referência correspondente |
| Interface | Tutorial, se o caminho do analista mudou |
| Qualquer versão | `CHANGELOG.md` |

## Como conferir

```bash
python -m pytest -q             # docstrings, descrições e ADRs
mkdocs build --strict           # links quebrados, referências e páginas fora do nav
mkdocs serve                    # pré-visualização em http://localhost:8000
```

Os testes falham quando:

- uma função, classe ou módulo público fica sem docstring, ou uma função com parâmetros fica sem a seção `Parameters` com todos eles;
- um parâmetro ou choque do modelo fica sem descrição em `mkdocs_hooks.py`;
- um ADR fica fora do índice ou sem uma das quatro seções.

## Estilo das docstrings

```python
def meta_percebida(fa: pd.DataFrame) -> pd.Series:
    """Meta percebida trimestral a partir do Focus.

    Média, no trimestre, da mediana do Focus para o IPCA de 3 anos à frente.

    Parameters
    ----------
    fa : pandas.DataFrame
        Saída de `focus_anual`.

    Returns
    -------
    pandas.Series
        Meta percebida, % a.a. comum, trimestral (índice ``PeriodIndex``).
    """
```

Diga sempre a unidade (% a.a. comum ou contínua, p.p., 100·log, R$/US$) e a frequência (mensal, trimestral, diária).

## Documentação e vintages

Mudar só docstrings ou comentários de `qpm/modelo.py` e `qpm/motor.py` não gera vintage nova: a assinatura da vintage ignora a documentação ([ADR 0003](../adr/0003-vintages-imutaveis.md)).

## Publicação

O workflow *Publicar interface* constrói a documentação com `mkdocs build --strict` e publica em `/docs/`, junto com o painel. O workflow *Testes* também roda o build, para pegar erro antes do deploy.
