# Roadmap dos satélites

Satélites são modelos de curto prazo e de premissas que rodam à parte do QPM e só **sugerem** tunes: nada entra sozinho na base, o analista aplica na aba *Montar a projeção*. Valem as regras do `CLAUDE.md`: só dados públicos, sem preencher a projeção com Focus ou dados realizados, e mudanças de modelo testadas antes num branch `lab/*`.

A ordem dá uma fonte própria às variáveis que o analista mais ajusta e que ainda não têm satélite, começando pelo que reaproveita trabalho já feito.

Revisto em 15/12/2026 (versão 1.0.0 da interface).

## Onde estamos

| Satélite | Sugere | Horizonte | Avaliação | Skill |
|---|---|---|---|---|
| IPCA bottom-up (`satelites/ipca`) | IPCA cheio e núcleo, tri anualizados | 2 trimestres | pseudo-OOS contra sazonal ingênuo, modelo direto e Focus | `ipca-mensal` |
| Nowcast do PIB (`satelites/pib`) | PIB tri anualizado | trimestre corrente | pseudo-OOS por meses de informação, DM contra AR(1) | `nowcast-pib-trimestral` |
| Premissas externas, EUA (`satelites/externo`) | fed funds, CPI e hiato dos EUA | 12 trimestres | premissa oficial (FOMC, CBO), sem teste | — |

Sem satélite hoje: Selic, câmbio, administrados e alimentos (o choque de oferta), petróleo, hiato e fiscal.

## Fase 0 — Base comum

Pequena, antes dos satélites novos.

- **Formato único de saída.** Cada satélite publica as sugestões com variável, trimestre, valor, banda, fonte e data da informação, mais a situação da avaliação (passa, não passa ou premissa). A interface passa a ler qualquer satélite novo sem código específico.
- **Valor dos satélites na avaliação ex post.** O motivo do tune já registra a fonte; a avaliação ex post (`qpm/avaliar.py`) passa a separar o erro das sugestões aplicadas, para medir se cada satélite melhora a projeção da casa.

## Fase 1 — Curto prazo de câmbio, Selic e PIB

1. **Câmbio.** O BVAR diário de decomposição do BRL/USD (Evans e Gomez, FMI, 2026), já reproduzido.
   - Sugere o câmbio (`S`) do trimestre corrente e do seguinte.
   - Diz se o movimento recente veio de prêmio de risco doméstico ou dos EUA, o que indica o choque do tune: prêmio (`SHK_PREM`) ou câmbio (`SHK_L_Z`).
2. **Selic.** Função de reação do Copom: probit ordenado das decisões, com inflação, expectativas, hiato e câmbio.
   - Dá a distribuição das próximas reuniões e sugere a Selic (`RS`) para 2 a 3 trimestres.
   - A curva de DI (ETTJ da Anbima, pública) aparece só como referência no quadro, sem virar sugestão.
3. **PIB.** Segunda variante do nowcast com o IMFNow (FMI, WP/26/240), com a seleção de indicadores própria e a do FMI, e extensão do nowcast para o trimestre seguinte.

## Fase 2 — Inflação mais fina

Módulos do satélite de IPCA. A mesma mudança vale para a skill `ipca-mensal`.

4. **Administrados desagregados.** Energia elétrica (bandeiras e reajustes da Aneel), combustíveis (preços da ANP), planos de saúde (ANS) e transporte público. Hoje entram como um agregado, e é por eles que passa boa parte dos choques de oferta (`DLA_CPIN`).
5. **Alimentos.** IC-Br agropecuário (BCB), câmbio e clima, para a alimentação no domicílio.

## Fase 3 — Energia

Junto com o bloco de energia no QPM, testado em `lab/*`.

6. **Premissas de petróleo.** Trajetória do Brent pela EIA (Short-Term Energy Outlook) e pelo Banco Mundial (Commodity Markets Outlook), só fontes públicas.
7. **Bloco de energia no modelo.** O Brent passa a chegar aos combustíveis, aos administrados e ao câmbio real; o satélite sugere a trajetória e o modelo leva o repasse.

## Fase 4 — Hiato

Serve para conferência do ponto de partida, não para sugerir tunes.

8. **Conjunto de estimativas do hiato.** Função de produção, filtro multivariado (já testado em `analises/teste_filtro_multivariado.py`), utilização da capacidade e mercado de trabalho, mostrados como faixa no painel ao lado do hiato do filtro. É o caminho para o modelo mais robusto do hiato previsto no README.

## Fase 5 — Bloco fiscal

Hoje o QPM não tem canal fiscal: a política fiscal só entra pelo julgamento, como choque de demanda ou de prêmio. O bloco tem uma parte no satélite e outra no modelo.

9. **Satélite fiscal.**
   - **Dados públicos:** resultado primário do governo central (Tesouro, RTN), NFSP e dívida (BCB: DLSP e DBGG), receitas e despesas, e o resultado estrutural (Tesouro e IFI).
   - **Impulso fiscal:** variação do primário estrutural, com e sem itens não recorrentes.
   - **Trajetória:** projeções da IFI e metas da LDO como cenários de referência; o Prisma Fiscal (expectativa de mercado) só como comparação, sem virar sugestão.
   - **Sugestões:** demanda (`SHK_L_GDP_GAP`) pelo impulso dos próximos trimestres e prêmio de risco (`SHK_PREM`) pela trajetória da dívida.
10. **Canal fiscal no modelo** (em `lab/*`).
    - Impulso fiscal na curva IS, com multiplicador calibrado e testado fora da amostra, como foi feito na IS.
    - Prêmio de risco ligado à dívida e ao primário em relação à meta, afetando o juro neutro e o câmbio.
    - Decisão em aberto: calibrar o elo dívida → prêmio pela literatura ou estimar com os dados brasileiros desde 2004.

## Como cada item fica pronto

- Roda sozinho no Actions, com edição nova só quando a informação muda.
- Tem avaliação fora da amostra contra referências simples (ou é marcado como premissa).
- Aparece na aba *Satélites* e sugere tunes na aba *Montar a projeção*.
- README, CHANGELOG e, quando houver, a skill correspondente atualizados.
