# ADR 0053 — Satélite de economia global além dos EUA

- **Status:** Aceita (implementada na 1.23.0)
- **Data da decisão:** 2026-12-17
- **Origem:** Fase 5 do roadmap (satélite "Economia global além dos EUA")

## Contexto

O QPM só tem os EUA como economia externa ([ADR 0016](0016-premissas-externas-so-eua.md)). China e área do euro pesam nas commodities e na demanda por exportações, mas não tinham fonte no FPAS.

## Decisão

- **Premissas do FMI:** crescimento do PIB real e inflação média do World Economic Outlook, pela API do DataMapper. Cobrem China, área do euro, mundo e EUA, no ano anterior, no corrente e nos dois seguintes.
- **Dados recentes da área do euro pelo FRED:**
    - PIB real (variação trimestral anualizada e em 4 trimestres);
    - HICP em 12 meses;
    - taxa de depósito do BCE.
- **Status de premissa,** sem avaliação fora da amostra, e **sem tunes.** É insumo de um futuro bloco global.
- **O pacote se chama `satelites/mundo`,** porque `global` é palavra reservada do Python.

## Alternativas consideradas

- **Projeções do BCE:** saem em PDF e em tabelas sem API simples. O FMI cobre a área do euro na mesma base que a China.
- **Nowcast da China:** as séries mensais públicas com histórico (produção industrial e vendas no varejo do NBS) não têm acesso aberto estável. A série do FRED que vinha da OECD foi descontinuada. Fica para depois.

## Consequências

- O satélite muda quando o FMI publica um WEO (abril e outubro, com atualizações em janeiro e julho) e quando sai um dado novo da área do euro.
- **A API do FMI recusa acessos vindos dos servidores do GitHub Actions** (HTTP 403 no primeiro teste). O satélite não tenta contornar a recusa. A ordem é:
    1. a API;
    2. a última cópia local em `dados/cache/fmi_*.csv`;
    3. as premissas digitadas pelo analista em `satelites/mundo/premissas.toml` a cada WEO, como no satélite fiscal com a LDO.
- **Sem nenhuma das três fontes,** a edição sai só com a área do euro e um aviso.
