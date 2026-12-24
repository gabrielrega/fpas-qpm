# Formatos de arquivo

## Vintage

`vintages/<nome>/`, gravada pela rodada automática e nunca editada.

| Arquivo | Conteúdo |
|---|---|
| `base.csv` | Base trimestral nas unidades do modelo (`qpm.dados.montar`), 6 casas; desde a 1.17.0, com a meta do CMN em taxa contínua (`D4L_CPI_META`) |
| `borda.csv` | Desde a 1.15.0, quando há: borda irregular, os trimestres depois do último com PIB com o que já saiu deles (`qpm.dados.borda`), nas unidades do modelo, 6 casas |
| `hash.txt` | Assinatura: base, borda, satélites lidos pela rodada (desde a 1.19.0) e código do modelo sem documentação, com o filtro desde a 1.34.0 (`qpm.rodada.assinatura`) |
| `assinaturas.json` | Desde a 1.19.0: hash de cada componente da assinatura, `dados`, `satelites` e `codigo` (`qpm.rodada.partes_da_assinatura`) |
| `brutos.json` | Desde a 1.30.0: identificador git de cada arquivo de `dados/cache` na hora da vintage; `python -m fpas.brutos <vintage> --saida DIR` devolve os dados (`fpas.brutos`) |
| `estado.json` | Tudo o que o painel e o congelamento usam (abaixo) |

Campos principais de `estado.json`:

| Campo | Conteúdo |
|---|---|
| `vintage`, `gerado_em`, `ultimo_trimestre` | identificação |
| `trimestres_hist`, `trimestres_proj` | trimestres (`"2026Q3"`); projeção de 16 trimestres |
| `variaveis`, `choques`, `taxas_log`, `tunaveis`, `rotulos` | definição do modelo |
| `solucao` | `c`, `P`, `Q`, `x0` (estado inicial), desde a 1.3.0 `P0` (covariância do estado inicial) e, desde a 1.7.0, `J` (matriz dos choques antecipados) e, desde a 1.15.0, `borda` (choques dos trimestres da borda irregular, k × m) e `cov_borda` (covariâncias suavizadas deles, k × n × n), unidades do modelo |
| `hist`, `base` | séries exibidas do histórico filtrado e da base do modelo |
| `observado` | observáveis do filtro, na unidade exibida |
| `anual_base` | tabela anual (histórico e base) |
| `parcial` | meses já divulgados do trimestre corrente |
| `pib_ibge` | desde a 1.37.0: `nsa` (índice de volume do PIB sem ajuste sazonal, por trimestre) e `bissexto` (efeito do dia a mais, 100·log), ver [ADR 0081](../adr/0081-pib-anual-na-definicao-do-ibge.md) |
| `mercado_conhecido` | desde a 1.35.0: `anos` (por ano, `selic_fim`, `cambio_dez`, `cambio_ate` e `pib` já conhecidos) e `ipca_ano` (acumulado, meses que faltam e a média histórica deles), ver [ADR 0079](../adr/0079-dado-conhecido-na-tabela-anual.md) |
| `borda` | desde a 1.15.0, quando há: `trimestres`, `observado` (observáveis da borda nas unidades do modelo, por variável) e `meses` (meses usados de cada série parcial e as observáveis com o trimestre fechado), ver [ADR 0043](../adr/0043-borda-irregular.md) |
| `fontes` | fonte efetiva de cada série, com falhas |
| `parametros`, `desvios_choques`, `observaveis`, `grupos_choques` | calibração, filtro e grupos de choques usados |
| `leque_base` | faixas de 50, 70 e 90% da base por variável (`bandas`) e desvio-padrão das contas anuais (`anual_dp`); desde a 1.3.0 |
| `decomposicao` | decomposição por choques do histórico desde 2015 (`grupos`, `trimestres`, `variaveis`, `inicial`, `contrib`) e o estado final de cada parte (`x0_final`, `z_final`), nas unidades do modelo; desde a 1.3.0 |
| `decomposicao_base` | a mesma decomposição continuada na base (`inicial`, `contrib`, `tunes`) |
| `jusante_insumos` | insumos dos blocos a jusante baixados na rodada: `pib_nominal` (histórico anual, `spread`, `janela`, `ultimo_ano`) e `trabalho` (desemprego observado recente, `nairu`, `gap_final`, `tau1`, `tau2` e, desde a 1.6.0, `satelite` e `satelite_edicao`: o trecho tirado do satélite de trabalho); desde a 1.3.0 |
| `jusante_base` | blocos a jusante sobre a base: `pib_nominal` (anual: `real`, `ipca_medio`, `deflator`, `nominal`, `pib_nominal` em R$ bilhões), `trabalho` (`trimestral` e `anual` com `media` e `t4`, %) e, desde a 1.8.0, `inflacao_grupos` (`alim`, `ind`, `serv`, `adm`, `livres`: tri anualizado e dezembro sobre dezembro, %) e `demanda_oferta` (componentes: crescimento em 4 trimestres e da média anual, %); os insumos deles também vão em `jusante_insumos` |
| `mudancas` | diferenças contra a vintage anterior |
| `motivo` | desde a 1.19.0: o que mudou desde a vintage anterior, `dados`, `satelites` e/ou `codigo` (`["desconhecido"]` quando a anterior não tem `assinaturas.json`; `["forcada"]` numa rodada forçada sem mudança), ver [ADR 0047](../adr/0047-fechamento-da-revisao.md) |

## Arquivo da rodada

`rodadas/<rodada>-<autor>-<AAAAMMDDhhmm>.json`, gerado pelo painel.

```json
{
 "rodada": "2026-12",
 "base_vintage": "2026-12-14-8",
 "autor": "Gabriel Rega",
 "nota": "texto livre",
 "tunes": [
  {"var": "DLA_CPI", "trimestre": "2026Q4", "valor": 3.391, "motivo": "satélite IPCA bottom-up, origem 2026-11"}
 ]
}
```

`valor` está na unidade exibida (% a.a. comum, %, R$/US$). Um tune que veio de um satélite leva também `origem`: `{"satelite": "ipca", "edicao": "2026-11", "modo": "independente"}`, usado na avaliação ex post das sugestões. Um tune conhecido pelos agentes desde o início da projeção leva `"antecipado": true` (desde a 1.7.0).

## Resultado congelado

`rodadas/<nome>.resultado.json`, gravado por `qpm.congelar`: os campos do arquivo da rodada mais `ultimo_trimestre`, `congelado_em`, `trimestres_proj`, `projecao` (séries trimestrais na unidade exibida), `anual`, `origens` (desde a 1.36.0: efeito dos tunes de cada satélite sobre IPCA, Selic e hiato), `anual_mercado` (definições do Focus, `blocos.mercado`; desde a 1.2.0) `choques_usados` (por choque, os valores trimestrais na unidade do choque) e, desde a 1.3.0, `leque` (faixas e desvios anuais em torno da casa) `decomposicao` (condições iniciais, contribuições por grupo e a parte dos tunes, `qpm.congelar.historia`) e `jusante` (os blocos a jusante sobre a casa, `qpm.congelar.jusante`); desde a 1.24.0, `cenarios` (tabelas por cliente, `blocos.cenarios`: por cliente, `nome`, `descricao`, `anos` e `linhas` com `rotulo`, `unidade`, `fonte`, `decimais` e `valores`).

Ao lado: `<nome>.relatorio.md`, `<nome>.relatorio.html` (página imprimível) e `<nome>.focus.json` (`{"data", "valores": {ano: {ipca, pib, selic, cambio}}}`).

## Satélite

`satelites/<chave>/ficha.toml` descreve o satélite ([guia](../guias/criar-um-satelite.md#2-ficha)). As edições ficam em `saida/` (modo independente) e `saida/condicionado/`:

| Arquivo | Conteúdo |
|---|---|
| `ultima.json` | última edição |
| `<edição>.json` | cada edição, pelo identificador |
| `edicoes.json` | histórico, a mais recente primeiro |
| `relatorio.md`, `relatorio.html` | relatório da última edição (HTML imprimível, com gráficos) |
| `grafico-<n>.png`, `tabela-<n>.csv` | gráficos e tabelas do relatório |

Campos de uma edição (`fpas.satelite.edicao`):

| Campo | Conteúdo |
|---|---|
| `satelite`, `nome`, `edicao`, `modo`, `casa`, `origem`, `gerado_em` | identificação; `casa` é o resultado usado no modo condicionado |
| `chave` | o que define informação nova |
| `resumo` | destaques, em frases |
| `tabelas`, `graficos` | `{titulo, colunas, linhas, nota, decimais}` e `{titulo, x, series, unidade, nota}` |
| `avaliacao` | `{status: passa \| nao_passa \| premissa, criterio, tabela}` |
| `sugestoes` | `{var, trimestre, valor, fonte, detalhe, banda}` para o QPM |
| `informacao`, `fontes`, `avisos` | conjunto de informação (último dado e hash por série), fonte efetiva e avisos |
| `dados` | conteúdo próprio do satélite |

## Dados do painel

`site/data/`, montado no deploy por `qpm.publicar` e fora do repositório: `indice.json` (vintages, rodadas, satélites, ordem dos temas e casa vigente), `vintages/`, `rodadas/`, `satelites/<chave>/` (ficha e, por modo, última edição, histórico e relatório) e `avaliacoes/` (por rodada e `satelites.json`, o uso das sugestões).
