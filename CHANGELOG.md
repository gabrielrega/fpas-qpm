# Changelog

## 0.1.0 — 2026-12-13

- QPM de economia aberta canônico, calibrado para o Brasil, com bloco dos EUA.
- Solver de expectativas racionais, filtro e suavizador de Kalman, projeção com tunes exatos.
- Coleta de dados públicos (BCB, IBGE, FRED) e vintages com a base e a solução.
- Rodada automática agendada no GitHub Actions; grava vintage só quando os dados mudam.
- Interface estática: painel da rodada, montagem da projeção com tunes no navegador, choques em desvios-padrão, envio da rodada para congelar e histórico de rodadas.
- Congelamento pelo Actions sobre a vintage de base.
