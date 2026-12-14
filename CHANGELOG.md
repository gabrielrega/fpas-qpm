# Changelog

## 0.3.0 — 2026-12-14

- Meta percebida no lugar da meta do CMN: mediana do Focus para o IPCA de 3 anos-calendário à frente; converge à meta de 3% com ρ = 0,95.
- Bloco de curto prazo automático: IPCA do trimestre corrente e do seguinte (IBGE + Focus mensal dessazonalizado), Selic e câmbio do trimestre corrente. A base da vintage já vem condicionada; o analista pode desligar ou substituir.
- Painel mostra os tunes automáticos e o IPCA que o modelo daria sem eles.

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
