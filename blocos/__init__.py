"""Blocos a jusante do QPM ([ADR 0022](../../adr/0022-blocos-a-jusante.md)).

Contas feitas a partir da projeção trimestral (base ou casa), sem voltar para
ela: funções puras, que recebem séries e devolvem tabelas. Rodam na rodada
automática e no congelamento; as de pura conversão também no navegador
(``site/motor.js``), com teste de paridade.
"""
