# Mudar os cenários para clientes

As tabelas por cliente saem de `blocos/cenarios.toml` ([ADR 0055](../adr/0055-cenarios-para-clientes.md)). Para mudar uma tabela ou criar um cliente:

1. Abra `blocos/cenarios.toml` e copie um bloco de cliente (`[energia]`, por exemplo) com outro nome.
2. Em `linhas`, cada item é `[rótulo, unidade, fonte, casas decimais]`. A fonte é `bloco.chave`:
    - `anual.pib`, `anual.ipca`, `anual.hiato_medio` (tabela anual do QPM);
    - `mercado.ipca`, `mercado.selic_fim`, `mercado.selic_media`, `mercado.cambio_dez`, `mercado.cambio_media` (definições do Focus);
    - `pib_nominal.nominal`, `pib_nominal.deflator`, `pib_nominal.pib_nominal`;
    - `trabalho.media`, `trabalho.t4`;
    - `demanda_oferta.consumo`, `governo`, `fbcf`, `exportacoes`, `importacoes`, `agro`, `industria`, `servicos`;
    - `inflacao_grupos.alim`, `ind`, `serv`, `adm`, `livres`;
    - `contas_fiscais.primario`, `juros`, `nominal`, `divida`, `meta_gc`, `primario_rs`, `receita_rs`, `receita_var`, `receita_pib`, `liquida_rs`, `liquida_var`, `liquida_pib`;
    - `juros_mercado.pre_1a`, `pre_2a`, `pre_5a`;
    - `contas_externas.bc`, `tc`, `idp`, `nfe`, `tc_usd`;
    - `energia.diesel`, `otto`, `carga` (crescimento, %), `diesel_nivel`, `otto_nivel`, `carga_nivel`, `gasolina_ipca`, `diesel_ipca`, `glp_ipca`.
3. Rode `python -m pytest -q tests/test_cenarios.py`: o teste confere que toda fonte existe.
4. Para conferir a tabela, congele uma rodada em outra pasta: `python -m qpm.congelar rodadas/<arquivo>.json --saida /tmp/teste` e `python -m qpm.relatorio /tmp/teste/<arquivo>.resultado.json`. No painel, ela aparece a partir da próxima rodada: as já congeladas não são refeitas.
