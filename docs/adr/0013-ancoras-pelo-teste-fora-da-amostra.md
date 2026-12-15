# ADR 0013 — Âncoras revistas pelo teste fora da amostra do IPCA e da Selic

- **Status:** Aceita · registro retroativo, a revisar
- **Data da decisão:** 2026-12-14
- **Origem:** 0.9.0; `analises/teste_inflacao.py`

## Contexto

Depois da meta percebida, do núcleo e da inércia em 12 meses, o lado da inflação ainda não tinha passado por teste. Dois parâmetros do choque de oferta eram chute (\(\rho_n = 0{,}3\), \(a_4 = 0{,}10\)) e o modelo errava o IPCA para baixo.

## Decisão

Com o pseudo-OOS do IPCA e da Selic (origens 2012T4–2024T4, alvos sem a COVID): juro neutro de longo prazo de 6,5% (prêmio de 5,75; era 5%), meta percebida quase sem volta a 3% (\(\rho_{tar} = 0{,}995\); era 0,95), choque de oferta mais persistente (\(\rho_n = 0{,}6\)) e com mais repasse ao núcleo (\(a_4 = 0{,}25\)).

## Alternativas

- **Meta do CMN no lugar da percebida**: testada como variante no mesmo exercício; a meta percebida foi mantida.
- **\(\rho_n = 0\) ou 0,3; \(a_4 = 0\) ou 0,10**: viés maior, RMSE parecido.
- **Neutro de 5%**: Selic projetada baixa demais.

## Consequências

- Viés do IPCA em 4/8 trimestres de −0,9/−1,7 p.p. para −0,3/−0,9; da Selic de −1,1/−2,4 para −0,2/−0,9; RMSE praticamente igual.
- O modelo trata a descrença do mercado na meta como persistente: a âncora fica perto de 3,5% por muitos anos.
