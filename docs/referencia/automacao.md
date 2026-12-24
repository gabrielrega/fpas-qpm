# Automação (GitHub Actions)

Horários em Brasília (os crons estão em UTC). Cada workflow que grava no repositório tem o próprio grupo de concorrência (`commits-<workflow>`), para que um não cancele a fila do outro; o commit é feito com `git pull --rebase --autostash` e até seis tentativas de push, com espera aleatória, e as cópias locais dos dados (`dados/cache`) entram no commit.

O checkout desses workflows usa a ponta do branch (`ref: ${{ github.ref_name }}`), e não o commit do disparo, que é o padrão do `actions/checkout`. Sem isso, uma execução que esperou na fila não vê a vintage ou a edição gravada pela anterior, grava outra com o mesmo nome e o push falha por conflito.

Código novo recalcula os satélites, mas só grava edição se o resultado mudar ([ADR 0075](../adr/0075-edicao-so-com-resultado-novo.md)). Por isso a data de uma edição é a do último resultado novo, e não a da última execução.

Os workflows dos satélites e o da rodada têm limite de 45 minutos, e cada download, um tempo total máximo (`fpas.dados.LIMITE`). Um site que não responde ganha, no resto da execução, uma única tentativa curta (`fpas.dados.ESPERA_FORA`).

| Workflow | Arquivo | Quando roda | O que faz |
|---|---|---|---|
| Rodada automática | `rodada.yml` | dias úteis, 10h17 e 18h17; ao fim dos satélites de trabalho, curva, contas externas, safra e combustíveis; push em `qpm/modelo.py`, `motor.py`, `dados.py`, `rodada.py` | `qpm.rodada`; commit da vintage se houver |
| Satélite IPCA | `satelite-ipca.yml` | dias úteis, 10h07; push em `satelites/ipca/` ou `fpas/`; depois de cada congelamento | edição nova quando sai um IPCA (independente) ou muda a casa (condicionada) |
| Satélite de alimentos | `satelite-alimentos.yml` | dias úteis, 11h47; depois do satélite de IPCA; push em `satelites/alimentos/`, `precos_comum.py` ou `fpas/` | edição nova a cada IPCA |
| Satélite de administrados | `satelite-administrados.yml` | dias úteis, 11h59; depois dos satélites de IPCA e de alimentos; push em `satelites/administrados/`, `precos_comum.py`, `combustiveis/`, `eletricidade/` ou `fpas/` | edição nova a cada IPCA, semana de preços da ANP, bandeira ou projeção de alimentos |
| Satélite de serviços e salários | `satelite-servicos.yml` | dias úteis, 11h57; depois do satélite de IPCA; push em `satelites/servicos/`, `precos_comum.py` ou `fpas/` | edição nova a cada IPCA |
| Satélite PIB | `satelite-pib.yml` | dias úteis, 10h37; push em `satelites/pib/` | edição nova quando muda a informação |
| Satélite Copom | `satelite-copom.yml` | dias úteis, 10h47; push em `satelites/copom/` ou `fpas/`; depois de cada congelamento | edição nova a cada semana de Focus ou reunião (independente) e a cada casa nova (condicionada) |
| Satélite trabalho | `satelite-trabalho.yml` | dias úteis, 10h57; push em `satelites/trabalho/` ou `fpas/` | edição nova a cada PNAD ou Novo Caged |
| Satélite de contas externas | `satelite-contas-externas.yml` | dias úteis, 11h43; push em `satelites/contas_externas/`, `blocos/contas_externas.py` ou `fpas/`; depois de cada congelamento | edição nova a cada trimestre do balanço de pagamentos (independente) e a cada casa nova (condicionada) |
| Satélite de petróleo | `satelite-petroleo.yml` | dias úteis, 9h41; push em `satelites/petroleo/` ou `fpas/` | edição nova a cada STEO e Brent novo |
| Satélite de combustíveis | `satelite-combustiveis.yml` | dias úteis, 10h03; push em `satelites/combustiveis/` ou `fpas/` | edição nova a cada IPCA e STEO; dispara a rodada |
| Satélite de eletricidade | `satelite-eletricidade.yml` | dias úteis, 10h11; push em `satelites/eletricidade/` ou `fpas/` | edição nova a cada dia com EAR nova |
| Satélite de hiato | `satelite-hiato.yml` | ao fim de cada rodada automática; push em `satelites/hiato/` ou `fpas/` | edição nova a cada vintage |
| Satélite de recessão | `satelite-recessao.yml` | dias úteis, 11h53; push em `satelites/recessao/` ou `fpas/` | edição nova a cada dado de confiança ou PIB |
| Satélite de economia global | `satelite-mundo.yml` | dias úteis, 11h23; push em `satelites/mundo/` ou `fpas/` | edição nova a cada WEO ou dado da área do euro |
| Satélite de atividade | `satelite-atividade.yml` | dias úteis, 9h53; push em `satelites/atividade/` ou `fpas/` | edição nova a cada indicador novo (ANP, Anfavea, Fenabrave, ONS, IBC-Br) |
| Satélite de safra | `satelite-safra.yml` | dias úteis, 10h13; push em `satelites/safra/` ou `fpas/` | edição nova a cada LSPA ou contas trimestrais |
| Satélite de commodities e IGPs | `satelite-igp.yml` | dias úteis, 11h31; push em `satelites/igp/` ou `fpas/`; depois de cada congelamento | edição nova a cada IGP-M (independente) e a cada casa nova (condicionada) |
| Satélite de curva | `satelite-curva.yml` | dias úteis, 18h07 (antes da rodada das 18h17); push em `satelites/curva/` ou `fpas/` | edição nova a cada dia com taxas novas do Tesouro Direto |
| Satélite de crédito | `satelite-credito.yml` | dias úteis, 11h19; push em `satelites/credito/` ou `fpas/`; depois de cada congelamento | edição nova a cada dado de crédito (independente) e a cada casa nova (condicionada) |
| Satélite fiscal | `satelite-fiscal.yml` | dias úteis, 11h07; push em `satelites/fiscal/` (inclusive `premissas.toml`) ou `fpas/`; depois de cada congelamento | edição nova a cada dado fiscal (independente) e a cada casa nova (condicionada) |
| Satélite câmbio | `satelite-cambio.yml` | dias úteis, 19h37; push em `satelites/cambio/` ou `fpas/`; depois de cada congelamento | edição nova a cada dia com dado (independente) e a cada casa nova (condicionada) |
| Satélite EUA | `satelite-externo.yml` | dias úteis, 11h17; push em `satelites/externo/` | edição nova quando as trajetórias mudam |
| Congelar projeção da casa | `congelar.yml` | push de arquivo novo em `rodadas/`; manual | `qpm.congelar` e `qpm.relatorio` |
| Publicar interface | `pages.yml` | push no painel, na documentação ou no código; ao fim dos workflows acima | `qpm.publicar`, `mkdocs build --strict` e deploy no Pages |
| Testes | `testes.yml` | pull request; push no código, testes ou documentação | `pytest` e `mkdocs build --strict` |
| Laboratório | `laboratorio.yml` | push em `lab/**` | testes, rodada e satélites no próprio branch |

## Configuração do repositório (uma vez)

- *Settings → Pages → Source*: **GitHub Actions**.
- *Settings → Actions → General → Workflow permissions*: **Read and write**.
- Secret `FRED_API_KEY` (recomendado).

O painel fica em `https://gabrielrega.github.io/fpas-qpm/` e esta documentação em `/docs/`.
