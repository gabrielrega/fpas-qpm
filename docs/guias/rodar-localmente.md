# Rodar localmente

Para desenvolver, testar uma mudança ou rodar o modelo sem o GitHub Actions.

## Instalar

Python 3.12 e, para o teste de paridade com o painel, Node.js.

```bash
git clone https://github.com/gabrielrega/fpas-qpm
cd fpas-qpm
pip install -r requirements.txt          # modelo, satélites e testes
pip install -r requirements-docs.txt     # só para a documentação
```

As versões são as mesmas do Actions; para mudá-las, ver [Atualizar as bibliotecas](atualizar-bibliotecas.md).

## Rodar os testes

```bash
python -m pytest -q
```

Os testes rodam sem rede. Incluem a paridade Python × JavaScript (pulada sem Node) e a cobertura da documentação.

## Gravar uma vintage

```bash
export FRED_API_KEY=...          # opcional, recomendado
python -m qpm.rodada --forcar
```

Sem `--forcar`, a rodada só grava quando a assinatura (dados + código do modelo) mudou. A vintage vai para `vintages/AAAA-MM-DD/`.

!!! warning "Não faça commit de vintages locais no main"
    As vintages do `main` são o registro oficial. Para experimentar, use um branch `lab/*` ([guia](testar-mudanca-no-modelo.md)).

## Ver o painel

```bash
python -m qpm.publicar
python -m http.server -d site
```

Abra <http://localhost:8000>. A documentação local fica em `mkdocs serve` (<http://localhost:8000> também; rode um de cada vez).
