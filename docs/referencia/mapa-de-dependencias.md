# Mapa de dependências entre satélites e QPM

Quem alimenta quem no FPAS, inclusive por tune. Levantado do código na 1.25.1 e atualizado na 1.29.0; mude esta página junto com qualquer `ponte.py`, campo `[condicionado]` de ficha ou leitura de `vintages/` e `rodadas/`.

**Em resumo:** a rodada automática não lê a casa nem a saída de um satélite que leia a vintage, então a base do modelo não tem ciclo. Os ciclos possíveis passam pela projeção da casa e envolvem quatro satélites: IPCA, Copom, crédito e fiscal. Nenhum fecha sozinho, porque os tunes são aplicados pelo analista ([ADR 0015](../adr/0015-satelites-so-sugerem.md)).

## Rodada e vintage

```mermaid
flowchart LR
  tra[Trabalho] --> des[Desemprego]
  cur[Curva] --> jur[Juros de mercado]
  cex[Contas externas] --> bce[Contas externas a jusante]
  saf[Safra] --> dem[Demanda e oferta]
  com[Combustíveis] --> ene[Energia]
  ati[Atividade] -.->|cache| ene
  des & jur & bce & dem & ene --> V[(Vintage)]
  V -->|RR_BAR, base, último trimestre| cam[Câmbio]
  V -->|último trimestre| pet[Petróleo]
  V -->|base e modelo| hia[Hiato]
  V --> casa[Projeção da casa]
```

Os cinco primeiros satélites entram só nos blocos a jusante e não mudam a projeção central ([ADR 0022](../adr/0022-blocos-a-jusante.md)). A atividade não dispara a rodada nem entra na assinatura da vintage: a energia a jusante usa a cópia local das séries que ela baixa.

## Tunes e projeção da casa

```mermaid
flowchart LR
  pib[PIB] -->|DLA_GDP| casa[Projeção da casa]
  eua[EUA] -->|RS_RW, DLA_CPI_RW, L_GDP_RW_GAP| casa
  cam[Câmbio] -->|S, RR_BAR, L_Z_BAR| casa
  pet[Petróleo] -->|L_POIL| casa
  ipca[IPCA] -->|DLA_CPI, DLA_CPIX| casa
  ipca -->|outros grupos| ali[Alimentos] & adm[Administrados] & ser[Serviços e salários]
  ali -->|alimentação| adm
  adm -->|DLA_CPIN| casa
  ser -->|DLA_CPIX| casa
  copom[Copom] -->|RS| casa
  cred[Crédito] -->|SPR| casa
  fis[Fiscal] -->|PRIM_T| casa
  casa -->|S| ipca
  casa -->|D4L_CPI, D4L_GDP| copom
  casa -->|RS| cred
  casa -->|L_GDP_GAP, RS, D4L_CPI, D4L_GDP| fis
  casa -->|D4L_GDP, D4L_CPI, S| cex[Contas externas]
  casa -->|S, DLA_CPI| igp[IGP]
  casa -->|RS, D4L_CPI, DLA_GDP, RS_RW, DLA_CPI_RW, S| camc[Câmbio condicionado<br/>sem tunes]
  classDef ciclo stroke:#d85a30,stroke-width:3px
  class ipca,copom,cred,fis ciclo
```

Em laranja, os satélites que leem a casa no modo condicionado e também sugerem tunes.

## Ciclos possíveis

Nenhum satélite sugere a variável que recebe ([ADR 0021](../adr/0021-satelites-como-produtos-independentes.md)), mas o ciclo fecha por dentro do modelo: o tune move as variáveis que o próprio satélite lê. Teste na vintage 2026-12-23, com +0,5 em todos os trimestres sugeridos (maior desvio em 12 trimestres):

| Satélite | Lê da casa | Sugere | Efeito do teste |
|---|---|---|---|
| IPCA | `S` | `DLA_CPI`, `DLA_CPIX` (2 trimestres) | câmbio −R$ 0,04; Selic +0,37 p.p. |
| Copom | `D4L_CPI`, `D4L_GDP` | `RS` (4 trimestres) | IPCA −0,10 p.p.; PIB −0,13 p.p. |
| Crédito | `RS` | `SPR` (8 trimestres) | Selic −0,004 p.p. |
| Fiscal | `L_GDP_GAP`, `RS`, `D4L_CPI`, `D4L_GDP` | `PRIM_T` (8 trimestres) | hiato −0,11 p.p.; Selic −0,07 p.p.; IPCA −0,01 p.p.; PIB −0,11 p.p. |

Há também ciclos cruzados, como IPCA → Copom → crédito e fiscal → casa. A edição condicionada lê a casa já congelada: o ciclo aparece como iteração entre rodadas, e não como simultaneidade.

O câmbio condicionado também lê a casa, mas não sugere tunes, e por isso não fecha ciclo. Ele lê as transações correntes da edição **independente** de contas externas: a condicionada usa o câmbio da casa ([ADR 0059](../adr/0059-fundamentos-projetados-no-beer.md)).

Alimentos, administrados e serviços leem a edição **independente** do satélite de IPCA, que não usa a casa, e trocam só o próprio grupo na projeção dele. O de administrados lê também o de alimentos e sugere o não-núcleo com os dois ([ADR 0076](../adr/0076-sugestao-unica-do-nao-nucleo.md)). Não há volta para o satélite de IPCA, e por isso não fecham ciclo ([ADR 0067](../adr/0067-satelites-de-precos-por-grupo.md)).

## Código, cache e calibração

| Origem | O que passa | Destino |
|---|---|---|
| Curva | código do ajuste da curva de juros | Câmbio (opção a termo) |
| Petróleo | código de leitura do STEO | Combustíveis |
| Combustíveis e eletricidade | código e premissas: preço de produtor da ANP, bandeiras | Administrados |
| Safra | código de leitura do LSPA | Alimentos |
| QPM | peso do núcleo, funções de dessazonalização e IPCA dessazonalizado em cache | IPCA |
| IPCA | pesos dos grupos (`PESOS_GRUPOS`, origem ago/26) | QPM |
| Combustíveis | repasse calibrado `a_oil` ([ADR 0056](../adr/0056-bloco-de-petroleo.md)) | QPM |

A troca entre IPCA e QPM é um ciclo de calibração, com os pesos fixos no código. O BEER usa câmbio real, PIB, juros e Focus da base do QPM: a sugestão de `L_Z_BAR` não é evidência independente do modelo.

## Sem ligação de resultado com o QPM

Eletricidade, economia global e recessão.

## O que criaria um ciclo na base

Pôr na rodada a saída de câmbio, petróleo ou hiato, que leem a vintage. O BEER no filtro seria esse caso; foi testado e ficou de fora ([ADR 0063](../adr/0063-beer-no-filtro.md)).
