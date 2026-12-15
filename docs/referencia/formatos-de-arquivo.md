# Formatos de arquivo

## Vintage

`vintages/<nome>/`, gravada pela rodada automática e nunca editada.

| Arquivo | Conteúdo |
|---|---|
| `base.csv` | Base trimestral nas unidades do modelo (`qpm.dados.montar`), 6 casas |
| `hash.txt` | Assinatura: base + código do modelo sem documentação (`qpm.rodada.assinatura`) |
| `estado.json` | Tudo o que o painel e o congelamento usam (abaixo) |

Campos principais de `estado.json`:

| Campo | Conteúdo |
|---|---|
| `vintage`, `gerado_em`, `ultimo_trimestre` | identificação |
| `trimestres_hist`, `trimestres_proj` | trimestres (`"2026Q3"`); projeção de 16 trimestres |
| `variaveis`, `choques`, `taxas_log`, `tunaveis`, `rotulos` | definição do modelo |
| `solucao` | `c`, `P`, `Q` e `x0` (estado inicial), unidades do modelo |
| `hist`, `base` | séries exibidas do histórico filtrado e da base do modelo |
| `observado` | observáveis do filtro, na unidade exibida |
| `anual_base` | tabela anual (histórico e base) |
| `parcial` | meses já divulgados do trimestre corrente |
| `fontes` | fonte efetiva de cada série, com falhas |
| `parametros`, `desvios_choques`, `observaveis` | calibração e filtro usados |
| `mudancas` | diferenças contra a vintage anterior |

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

`valor` está na unidade exibida (% a.a. comum, %, R$/US$).

## Resultado congelado

`rodadas/<nome>.resultado.json`, gravado por `qpm.congelar`: os campos do arquivo da rodada mais `ultimo_trimestre`, `congelado_em`, `trimestres_proj`, `projecao` (séries trimestrais na unidade exibida), `anual` e `choques_usados` (por choque, os valores trimestrais na unidade do choque).

Ao lado: `<nome>.relatorio.md`, `<nome>.relatorio.html` (página imprimível) e `<nome>.focus.json` (`{"data", "valores": {ano: {ipca, pib, selic, cambio}}}`).

## Saída de satélite

`satelites/<nome>/saida/ultima.json` e uma cópia datada. Ver [Criar um satélite](../guias/criar-um-satelite.md#2-saida).

## Dados do painel

`site/data/`, montado no deploy por `qpm.publicar` e fora do repositório: `indice.json` (vintages, rodadas, satélites e casa vigente), `vintages/`, `rodadas/`, `satelites/` e `avaliacoes/`.
