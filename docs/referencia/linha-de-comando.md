# Linha de comando

Todos os comandos rodam na raiz do repositório.

| Comando | O que faz |
|---|---|
| `python -m pytest -q` | Testes (sem rede): motor, paridade Python × JS, satélites, avaliação e documentação |
| `python -m qpm.rodada [--forcar]` | Baixa os dados, filtra, projeta e grava a vintage se a assinatura mudou |
| `python -m qpm.congelar rodadas/<arquivo>.json` | Congela a rodada sobre a vintage de base; recusa se já houver resultado. `--saida <pasta>` grava à parte, para conferência |
| `python -m qpm.congelar --pendentes` | Lista as rodadas sem resultado |
| `python -m qpm.relatorio rodadas/<arquivo>.resultado.json [--sem-focus]` | Gera o relatório da rodada (Markdown, HTML e Focus) |
| `python -m qpm.avaliar` | Imprime a avaliação ex post de todas as rodadas |
| `python -m fpas.brutos <vintage ou edição> --saida DIR` | Dados brutos como eram numa vintage ou edição de satélite |
| `python -m qpm.publicar` | Monta `site/data` para o painel |
| `python -m satelites.ipca.rodar [--modo independente\|condicionado] [--casa ARQ] [--saida DIR] [--cache DIR] [--forcar]` | Satélite de IPCA |
| `python -m satelites.alimentos.rodar [--saida DIR] [--forcar]` | Satélite de alimentos |
| `python -m satelites.administrados.rodar [--saida DIR] [--forcar]` | Satélite de administrados, por item |
| `python -m satelites.servicos.rodar [--saida DIR] [--forcar]` | Satélite de serviços e salários |
| `python -m satelites.pib.rodar [--saida DIR] [--forcar]` | Satélite de nowcast do PIB |
| `python -m satelites.copom.rodar [--modo independente\|condicionado] [--casa ARQ] [--saida DIR] [--cache ARQ] [--forcar]` | Satélite Copom (`--cache` guarda ou reaproveita a coleta) |
| `python -m satelites.trabalho.rodar [--saida DIR] [--forcar]` | Satélite de mercado de trabalho |
| `python -m satelites.contas_externas.rodar [--modo independente\|condicionado] [--casa ARQ] [--saida DIR] [--forcar]` | Satélite de contas externas |
| `python -m satelites.petroleo.rodar [--saida DIR] [--forcar]` | Satélite de petróleo (Brent pelo STEO) |
| `python -m satelites.combustiveis.rodar [--saida DIR] [--forcar]` | Satélite de combustíveis no Brasil |
| `python -m satelites.eletricidade.rodar [--saida DIR] [--forcar]` | Satélite de eletricidade e hidrologia |
| `python -m analises.teste_energia` | Calibração e teste do bloco de petróleo (ADR 0056) |
| `python -m satelites.hiato.rodar [--saida DIR] [--forcar]` | Conjunto de estimativas do hiato (lê a vintage mais recente) |
| `python -m satelites.recessao.rodar [--saida DIR] [--forcar]` | Risco de recessão |
| `python -m satelites.mundo.rodar [--saida DIR] [--forcar]` | Economia global além dos EUA |
| `python -m satelites.atividade.rodar [--saida DIR] [--forcar]` | Satélite de atividade de alta frequência |
| `python -m satelites.safra.rodar [--saida DIR] [--forcar]` | Satélite de safra e PIB agro |
| `python -m satelites.igp.rodar [--modo independente\|condicionado] [--casa ARQ] [--saida DIR] [--forcar]` | Satélite de commodities e IGPs |
| `python -m satelites.curva.rodar [--saida DIR] [--forcar]` | Satélite de curva de juros (Tesouro Direto) |
| `python -m satelites.credito.rodar [--modo independente\|condicionado] [--casa ARQ] [--saida DIR] [--forcar]` | Satélite de crédito e condições financeiras |
| `python -m satelites.fiscal.rodar [--modo independente\|condicionado] [--casa ARQ] [--saida DIR] [--forcar]` | Satélite fiscal (metas da LDO em `satelites/fiscal/premissas.toml`) |
| `python -m satelites.cambio.rodar [--modo independente\|condicionado] [--casa ARQ] [--saida DIR] [--cache ARQ] [--draws N] [--forcar]` | Satélite de câmbio (BVAR; `--draws` para testes rápidos); condicionado: BEER com as premissas da casa, sem sugestões |
| `python -m satelites.externo.rodar [--saida DIR] [--forcar]` | Satélite de premissas externas (`FRED_API_KEY` recomendada) |
| `python -m analises.teste_pib_anual_ptax` | PIB anual na definição do IBGE e PTAX do mês em curso (ADRs 0080 e 0081) |
| `python -m analises.teste_nao_nucleo` | Não-núcleo com os satélites de alimentos e administrados juntos (ADR 0076) |
| `python -m analises.teste_curva_is --focus12m <csv>` | Teste da curva IS |
| `python -m analises.teste_inflacao --focus12m <csv>` | Teste fora da amostra do IPCA e da Selic |
| `python -m analises.teste_filtro_multivariado [--base csv]` | Teste do filtro com e sem os fatores de produção |
| `python -m analises.teste_funcao_producao [--com-pandemia]` | Função de produção contra o potencial até a 1.39.0 (ADR 0084) |
| `python -m analises.estimar_variancias [--base csv] [--priori 0.25]` | Estimação dos desvios dos choques e cobertura do leque |
| `mkdocs build --strict` / `mkdocs serve` | Constrói / serve esta documentação |

Opções comuns dos satélites (`fpas.satelite.argumentos`): `--modo` (independente ou condicionado, conforme a ficha), `--casa` (resultado congelado a usar no modo condicionado; padrão, a rodada vigente), `--saida DIR` (edição avulsa, com relatório, sem tocar no histórico) e `--forcar`.

O CSV do Focus 12 meses dos testes tem duas colunas: trimestre (`2012Q4`) e a mediana trimestral, %.

## Variáveis de ambiente

| Variável | Uso |
|---|---|
| `FRED_API_KEY` | API oficial do FRED (recomendada; obrigatória no satélite externo) |
| `GITHUB_REPOSITORY` | Gravado na vintage; o painel usa para abrir o GitHub no congelamento |
