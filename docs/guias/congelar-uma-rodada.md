# Congelar uma rodada

A rodada congelada vira a projeção da casa vigente. Há dois caminhos; os dois terminam com o mesmo arquivo em `rodadas/`.

## Pelo painel

1. Monte a projeção na aba **Montar a projeção** (ver o [tutorial](../tutorial/primeira-projecao.md)). Os gráficos mostram as faixas de 70% e 90% em torno da sua versão, e o cartão **História da projeção**, no modo *Sua versão − base*, mostra o que cada grupo de tunes mudou.
2. Em **Fechar a rodada**, preencha rodada, autor e nota.
3. Clique em **Enviar para congelar no GitHub** e confirme o commit no `main`.

Com muitos tunes, a rodada não cabe no endereço do GitHub (erro "URI too long"). Nesse caso, o painel copia o conteúdo e abre o editor do GitHub só com o nome do arquivo: cole (Ctrl+V, ou tocar e colar no celular) e confirme o commit. Se o navegador não deixar copiar, o arquivo é baixado; envie-o em `rodadas/` pelo GitHub (**Add file → Upload files**).

O workflow *Congelar projeção da casa* roda sozinho quando um arquivo novo chega em `rodadas/`. Ele também congela as rodadas anteriores que tenham ficado sem resultado, por exemplo com vários envios seguidos.

Sem acesso de escrita, use **Baixar o arquivo** e envie para quem tem.

## Pela linha de comando

Escreva o arquivo da rodada ([formato](../referencia/formatos-de-arquivo.md#arquivo-da-rodada)):

```json
{
 "rodada": "2026-12",
 "base_vintage": "2026-12-14-10",
 "autor": "Gabriel Rega",
 "nota": "Selic estável até março; IPCA do satélite.",
 "tunes": [
  {"var": "RS", "trimestre": "2027Q1", "valor": 13.5, "motivo": "comunicação do Copom"}
 ]
}
```

Congele e gere o relatório:

```bash
python -m qpm.congelar rodadas/2026-12-gabriel.json
python -m qpm.relatorio rodadas/2026-12-gabriel.resultado.json
```

O congelamento refaz a conta sobre a vintage de base: o resultado não muda se os dados forem atualizados depois. Erros de validação (variável não tunável, trimestre fora do horizonte, dois tunes com o mesmo choque) param o congelamento com a lista dos problemas.

## Desfazer uma rodada

Não edite nem apague resultados congelados: eles são o registro da avaliação ex post. Para corrigir, congele uma rodada nova; a mais recente é a vigente. O `qpm.congelar` recusa uma rodada que já tem resultado.
