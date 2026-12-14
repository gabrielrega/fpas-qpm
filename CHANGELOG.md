# Changelog

## 0.5.0 — 2026-12-14

- Curva de Phillips do núcleo: inércia e repasse do choque de oferta pela inflação de 12 meses (antes, pelo último trimestre), como na indexação brasileira. A transição do histórico para a projeção deixa de herdar o trimestre atípico: na vintage de 14/12, o núcleo vai de 4,8% (3T26) para 4,5% no 4T26, em vez de 3,9%.

## 0.4.0 — 2026-12-14

- Inflação em dois blocos: núcleo (industriais + serviços) com curva de Phillips e não-núcleo (alimentação no domicílio + administrados) como choque de oferta que se dissipa. A regra de Taylor passa a olhar o núcleo.
- Núcleo observado no filtro (grupos do IPCA, SGS 27863, 10844, 27864, 4449).
- Satélite de IPCA bottom-up (pipeline da skill `ipca-mensal`), com edição mensal, avaliação pseudo-OOS e sugestões de tune na interface.
- Workflow de laboratório: branches `lab/*` rodam rodada e satélites sem tocar no main.

## 0.3.0 — 2026-12-14

- Meta percebida no lugar da meta do CMN: mediana do Focus para o IPCA de 3 anos-calendário à frente; converge à meta de 3% com ρ = 0,95.
- Retirado o bloco de curto prazo automático (Focus mensal e dados realizados como tunes), que tinha entrado por engano no mesmo commit. A vintage 2026-12-14-3 foi gerada com ele e fica como registro. O bloco de curto prazo virá de modelos próprios.

## 0.2.0 — 2026-12-14

- Juro real ex ante passa a usar a inflação esperada para os próximos 12 meses, e não a do trimestre seguinte (Brasil e EUA). Na vintage de 14/12, a série do juro real fica menos volátil (desvio-padrão da variação trimestral de 4,0 para 3,2 p.p. desde 2010), e a projeção quase não muda (IPCA 2027 de 2,29% para 2,33%).
- Vintage nova no mesmo dia recebe sufixo em vez de sobrescrever a anterior.
- FRED pela API oficial (secret FRED_API_KEY); cópia local de todas as fontes quando o download falha; aviso no painel.

## 0.1.0 — 2026-12-13

- QPM de economia aberta canônico, calibrado para o Brasil, com bloco dos EUA.
- Solver de expectativas racionais, filtro e suavizador de Kalman, projeção com tunes exatos.
- Coleta de dados públicos (BCB, IBGE, FRED) e vintages com a base e a solução.
- Rodada automática agendada no GitHub Actions; grava vintage só quando os dados mudam.
- Interface estática: painel da rodada, montagem da projeção com tunes no navegador, choques em desvios-padrão, envio da rodada para congelar e histórico de rodadas.
- Congelamento pelo Actions sobre a vintage de base.
