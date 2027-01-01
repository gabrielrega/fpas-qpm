"""Especificação do QPM: economia aberta canônica (Berg, Karam e Laxton, 2006),
calibrada para o Brasil, com bloco externo dos EUA.

Unidades: níveis em 100·log; taxas (juros, inflação, crescimento) em
100·log(1 + taxa/100), isto é, % a.a. com capitalização contínua. Assim a
equação de Fisher e as anualizações ficam exatas. A interface converte de volta
para % a.a. comum (ver `TAXAS_LOG`). Variações trimestrais são anualizadas
(``DLA_`` = 400 × variação trimestral do log).

Sintaxe das equações: ``X{-1}`` é a defasagem, ``X{+1}`` a expectativa um trimestre à
frente; defasagens e avanços maiores que 1 viram variáveis auxiliares.
"""

PARAMETROS = {
    # Curva IS
    "b1": 0.917,   # estimado na 1.40.0, sem a pandemia, ADR 0084 (1.18.0: 0.745) (antes: 0.7); persistência do hiato
    "b2": 0.060,   # estimado na 1.40.0, sem a pandemia, ADR 0084 (1.18.0: 0.088) (antes: 0.15); sensibilidade ao juro real (teste da IS, 14/12/26: estimado −0,26; 0,15 projeta melhor)
    "b3": 0.062,   # estimado na 1.40.0, sem a pandemia, ADR 0084 (1.18.0: 0.216) (antes: 0.05); efeito do hiato externo (estimado 0,04, não significativo)
    "b4": 1.00,   # peso do juro real nas condições monetárias (resto: câmbio real).
                  # 1,0: câmbio fora da IS; o sinal estimado é contrário (depreciação contracionista)
    "b5": 0.036,   # estimado na 1.40.0, sem a pandemia, ADR 0084 (1.18.0: 0.081) (antes: 0.1); impulso fiscal na IS: 1 p.p. do PIB de impulso em 12 meses → 0,1 p.p. de hiato por trimestre
    "b6": 0.093,   # estimado na 1.40.0, sem a pandemia, ADR 0084 (1.18.0: 0.094) (antes: 0.1); peso do hiato do spread de crédito nas condições monetárias (p.p. de MCI por p.p. de spread);
                  # teste de 15/12/26: 0 e 0,10 projetam igual, 0,30 piora o PIB
    # Spread de crédito (p.p.): tendência + hiato, que anda com o juro real
    "rho_spr": 0.765,  # estimado na 1.40.0, sem a pandemia, ADR 0084 (1.18.0: 0.732) (antes: 0.85); persistência do hiato do spread
    "c_spr": 0.279,    # estimado na 1.40.0, sem a pandemia, ADR 0084 (1.18.0: 0.336) (antes: 0.3); resposta do hiato do spread ao hiato do juro real (0 piora a Selic projetada; 0,5 também)
    # Curva de Phillips
    "a1": 0.784,   # estimado na 1.40.0, sem a pandemia, ADR 0084 (1.18.0: 0.802) (antes: 0.75); peso da inflação passada de 12 meses (resto: expectativa)
    "a2": 0.192,   # estimado na 1.40.0, sem a pandemia, ADR 0084 (1.18.0: 0.149) (antes: 0.1); sensibilidade aos custos marginais reais
    "a3": 0.628,   # estimado na 1.40.0, sem a pandemia, ADR 0084 (1.18.0: 0.494) (antes: 0.75); peso do hiato nos custos marginais (resto: hiato do câmbio real)
    "a4": 0.045,   # estimado na 1.40.0, sem a pandemia, ADR 0084 (1.18.0: 0.041) (antes: 0.25); efeito de segunda ordem: repasse do choque de oferta passado ao núcleo (teste de 14/12/26)
    # Inflação cheia = núcleo (industriais + serviços) + não-núcleo (alimentação
    # no domicílio + administrados), com os pesos do IPCA
    "w_x": 0.586,  # peso do núcleo no IPCA
    "rho_n": 0.190, # estimado na 1.40.0, sem a pandemia, ADR 0084 (1.18.0: 0.193) (antes: 0.6); persistência do desvio do não-núcleo em relação ao núcleo (teste de 14/12/26)
    # Petróleo (desde a 1.25.0, ADR 0056)
    "a_oil": 0.023,  # repasse do petróleo real em reais ao não-núcleo: repasses de gasolina, diesel e GLP desde mai/2023 × pesos no IPCA ÷ peso do não-núcleo
    "rho_oil": 0.17, # persistência da variação real do Brent (AR(1) trimestral desde 2004)
    # Regra de Taylor
    "g1": 0.80,   # suavização
    "g2": 1.50,   # resposta ao desvio da inflação esperada da meta efetiva do BC
    "g3": 0.50,   # resposta ao hiato
    "k_meta": 0.5,  # peso da meta do CMN na meta efetiva do BC (resto: meta percebida); escolha de 16/12/26, ADR 0045
    # Paridade descoberta de juros
    "e1": 0.278,   # estimado na 1.40.0, sem a pandemia, ADR 0084 (1.18.0: 0.242) (antes: 0.4); peso do componente adaptativo na expectativa cambial
    # Tendências
    "rho_g": 0.920, "g_ss": 2.00,            # estimado na 1.40.0, sem a pandemia, ADR 0084 (1.18.0: 0.940) (antes: 0.9); PIB potencial, % a.a.
    "rho_tar": 0.995,  # meta percebida quase não volta à meta do CMN (meia-vida ~35 anos)
    "c_cred": 0.008,  # estimado na 1.40.0, sem a pandemia, ADR 0084 (1.18.0: 0.008) (antes: 0.02); credibilidade: fração do desvio da inflação de 12 meses que desloca a meta percebida a cada trimestre (era 2%)
    "rho_e12": 0.632,  # estimado na 1.40.0, sem a pandemia, ADR 0084 (1.18.0: 0.641) (antes: 0.5); persistência da cunha entre o Focus 12 meses e a expectativa do modelo (ADR 0044: 0,5 pelo perfil)
    "rho_prem": 0.968, "prem_ss": 5.75,      # estimado na 1.40.0, sem a pandemia, ADR 0084 (1.18.0: 0.970) (antes: 0.95); prêmio de risco
    # Bloco fiscal (1.10.0): dívida bruta, primário estrutural e o prêmio de risco
    "rho_prim": 0.97,  # persistência do primário estrutural
    "f_div": 0.03,     # reação do primário à dívida (p.p. do PIB por p.p. de dívida acima de div_ss)
    "f_cic": 0.00,     # componente cíclico do primário (p.p. do PIB por 1% de hiato); 0,20 piorou o PIB no filtro (teste de 15/12/26)
    "div_ss": 80.0,    # dívida bruta de referência, % do PIB
    "f_prem": 0.03,    # prêmio de risco por p.p. de dívida acima de div_ss, p.p. a.a.
    "f_prim": 0.25,    # prêmio de risco por p.p. de primário estrutural abaixo do de equilíbrio, p.p. a.a.
    "rho_dz": 0.80, "dz_ss": 0.00,          # tendência do câmbio real, % a.a.
    # Função de produção (1.40.0, ADR 0084): o potencial sai de produtividade, capital e força de trabalho
    "alfa": 0.40,    # participação do capital (a do satélite de hiato, ADR 0069)
    "lam_u": 1.09,   # 1/(1 − u), com u = 8%: % de emprego por p.p. de desemprego neutro
    "rho_k": 0.932,  # estimado na 1.40.0, sem a pandemia, ADR 0084; persistência do crescimento do capital
    "c_k": 0.028,    # estimado na 1.40.0, sem a pandemia, ADR 0084; resposta do capital ao hiato do trimestre anterior, p.p. a.a. por 1% de hiato
    "rho_ft": 0.95, "gft_ss": 0.50,  # força de trabalho de tendência: persistência e crescimento de longo prazo, % a.a.
    "rho_ftg": 0.628,  # estimado na 1.40.0, sem a pandemia, ADR 0084; persistência do desvio da força de trabalho
    # Desemprego (lei de Okun) e utilização da capacidade
    "tau1": 0.826,   # estimado na 1.40.0, sem a pandemia, ADR 0084 (calibrado: 0.68); persistência do hiato do desemprego
    "tau2": 0.181,   # estimado na 1.40.0, sem a pandemia, ADR 0084 (calibrado: 0.17); Okun: hiato do desemprego por 1% de hiato do produto
    "kappa": 1.075,  # estimado na 1.40.0, sem a pandemia, ADR 0084 (calibrado: 0.78); hiato da utilização da capacidade por 1% de hiato do produto
    "rho_nuci": 0.97, "nuci_ss": 80.5,
    # Bloco externo (EUA)
    "rho_yrw": 0.80,
    "rho_pirw": 0.60, "pirw_ss": 2.00,
    "rho_rsrw": 0.80,
    "rho_rrrw": 0.95, "rrrw_ss": 0.75,
}

"""Calibração do QPM, por bloco. Taxas de longo prazo (``g_ss``, ``prem_ss``, ``dz_ss``, ``pirw_ss``, ``rrrw_ss``) em % a.a. contínua; ``nuci_ss`` em %; os demais são adimensionais. Ver a nota técnica."""
# Primário estrutural de equilíbrio: o que estabiliza a dívida em div_ss com o
# juro real neutro e o crescimento potencial de longo prazo, em % do PIB
PARAMETROS["prim_ss"] = PARAMETROS["div_ss"] / 100 * (PARAMETROS["rrrw_ss"] + PARAMETROS["dz_ss"]
                                                       + PARAMETROS["prem_ss"] - PARAMETROS["g_ss"])

# Desvios-padrão dos choques (mesmas unidades das variáveis). Definem a divisão
# entre tendência e hiato no filtro de Kalman.
CHOQUES = {
    "SHK_L_GDP_GAP": 0.92,   # estimado na 1.40.0, sem a pandemia, ADR 0084 (1.18.0: 1.27) (antes: 1.38); estimado na 1.10.0 (calibrado: 0.70)
    "SHK_L_GDP_BAR": 0.40,   # estimado na 1.40.0, sem a pandemia, ADR 0084 (1.18.0: 0.34) (antes: 0.33); estimado na 1.10.0 (calibrado: 0.30)
    "SHK_DLA_GDP_BAR": 0.32,   # estimado na 1.40.0, sem a pandemia, ADR 0084 (1.18.0: 0.50) (antes: 0.48); estimado na 1.10.0 (calibrado: 0.30)
    "SHK_DLA_CPIX": 1.71,   # estimado na 1.40.0, sem a pandemia, ADR 0084 (1.18.0: 1.75) (antes: 1.57); estimado na 1.10.0 (calibrado: 0.80)
    "SHK_DLA_POIL": 63.0,  # variação real anualizada do Brent, p.p. (AR(1) trimestral desde 2004, ADR 0056)
    "SHK_DLA_CPIN": 5.26,   # estimado na 1.40.0, sem a pandemia, ADR 0084 (1.18.0: 5.22) (antes: 5.74); estimado na 1.10.0 (calibrado: 4.00)
    "SHK_D4L_CPI_TAR": 0.15,   # estimado na 1.40.0, sem a pandemia, ADR 0084 (antes: 0.15); estimado na 1.10.0 (calibrado: 0.10)
    "SHK_D4L_CPI_META": 0.10,  # mudança da meta do CMN, p.p.; calibrado (ADR 0045)
    "SHK_RS": 0.56,   # estimado na 1.40.0, sem a pandemia, ADR 0084 (1.18.0: 0.53) (antes: 0.49); estimado na 1.10.0 (calibrado: 0.50)
    "SHK_PREM": 0.36,   # estimado na 1.40.0, sem a pandemia, ADR 0084 (1.18.0: 0.38) (antes: 0.6); estimado na 1.10.0 (calibrado: 0.30)
    "SHK_DLA_Z_BAR": 0.48,   # estimado na 1.40.0, sem a pandemia, ADR 0084 (1.18.0: 0.49) (antes: 0.65); estimado na 1.10.0 (calibrado: 0.50)
    "SHK_L_Z_BAR": 5.55,   # estimado na 1.40.0, sem a pandemia, ADR 0084 (1.18.0: 5.80) (antes: 6.92); estimado na 1.10.0 (calibrado: 2.00)
    "SHK_L_Z": 3.27,   # estimado na 1.40.0, sem a pandemia, ADR 0084 (1.18.0: 3.12) (antes: 3.63); estimado na 1.10.0 (calibrado: 4.00)
    "SHK_UNR_GAP": 0.21,   # estimado na 1.40.0, sem a pandemia, ADR 0084 (calibrado: 0.34)
    "SHK_UNR_BAR": 0.25,   # estimado na 1.40.0, sem a pandemia, ADR 0084 (calibrado: 0.40); desemprego neutro: passeio aleatório
    "SHK_NUCI": 0.60,   # estimado na 1.40.0, sem a pandemia, ADR 0084 (calibrado: 0.97)
    "SHK_NUCI_BAR": 0.30,   # estimado na 1.40.0, sem a pandemia, ADR 0084 (calibrado: 0.30)
    "SHK_DLA_CAP": 0.38,   # estimado na 1.40.0, sem a pandemia, ADR 0084; crescimento do capital, p.p. a.a.
    "SHK_DLA_FT_BAR": 0.23,   # estimado na 1.40.0, sem a pandemia, ADR 0084; crescimento da força de trabalho de tendência, p.p. a.a.
    "SHK_L_FT_GAP": 0.44,   # estimado na 1.40.0, sem a pandemia, ADR 0084; desvio da força de trabalho, %
    "SHK_L_GDP_RW_GAP": 0.63,   # estimado na 1.40.0, sem a pandemia, ADR 0084 (antes: 1.20); estimado na 1.10.0 (calibrado: 0.50)
    "SHK_DLA_CPI_RW": 2.35,   # estimado na 1.40.0, sem a pandemia, ADR 0084 (antes: 2.36); estimado na 1.10.0 (calibrado: 1.50)
    "SHK_RS_RW": 0.72,   # estimado na 1.40.0, sem a pandemia, ADR 0084 (antes: 0.75); estimado na 1.10.0 (calibrado: 0.30)
    "SHK_RR_RW_BAR": 0.27,   # estimado na 1.40.0, sem a pandemia, ADR 0084 (1.18.0: 0.24) (antes: 0.23); estimado na 1.10.0 (calibrado: 0.15)
    "SHK_PRIM": 0.95,   # estimado na 1.40.0, sem a pandemia, ADR 0084 (antes: 0.95); primário estrutural, p.p. do PIB (estimado na 1.10.0; calibrado: 0.40)
    "SHK_DIV": 1.43,    # estimado na 1.40.0, sem a pandemia, ADR 0084 (antes: 1.82); ajustes patrimoniais da dívida (câmbio, reservas, bancos públicos), p.p. do PIB  # estimado na 1.10.0 (calibrado: 1.50)
    "SHK_SPR_GAP": 0.66,  # estimado na 1.40.0, sem a pandemia, ADR 0084 (1.18.0: 0.63) (antes: 0.85); hiato do spread de crédito, p.p. (estimado na 1.11.0; calibrado: 0.80)
    "SHK_SPR_BAR": 0.34,  # estimado na 1.40.0, sem a pandemia, ADR 0084 (1.18.0: 0.30) (antes: 0.31); tendência do spread de crédito, p.p. (estimado na 1.11.0; calibrado: 0.30)
    "SHK_E12": 0.50,    # estimado na 1.40.0, sem a pandemia, ADR 0084 (1.18.0: 0.47) (antes: 1.34); inovação da cunha entre o Focus 12 meses e a expectativa do modelo, p.p.; reestimado com a cunha persistente na 1.16.0 (1.10.0: 1.52; calibrado: 0.50)
}

"""Desvios-padrão dos choques, nas unidades da equação de cada um (p.p. de hiato, p.p. a.a. de inflação ou de juros, % do câmbio real). Dividem tendência e hiato no filtro, medem o tamanho dos tunes e dão a largura do leque. Desde a 1.9.0, os que movem as observáveis são estimados por máxima verossimilhança a posteriori, com priori log-normal em torno da calibração anterior (`analises/estimar_variancias.py`, ADR 0033)."""
EQUACOES = [
    # --- Demanda agregada
    "L_GDP_GAP = b1*L_GDP_GAP{-1} - b2*MCI + b3*L_GDP_RW_GAP + b5*IMP + SHK_L_GDP_GAP",
    "MCI = b4*RR_GAP + (1-b4)*(-L_Z_GAP) + b6*SPR_GAP",
    # Spread de crédito: tendência (passeio aleatório) + hiato, que sobe com o juro real
    "SPR = SPR_BAR + SPR_GAP",
    "SPR_BAR = SPR_BAR{-1} + SHK_SPR_BAR",
    "SPR_GAP = rho_spr*SPR_GAP{-1} + c_spr*RR_GAP + SHK_SPR_GAP",
    "L_GDP = L_GDP_BAR + L_GDP_GAP",
    # Potencial pela função de produção (ADR 0084): cresce com produtividade, capital
    # e força de trabalho de tendência; o desemprego neutro menor eleva o nível
    "L_GDP_BAR = L_GDP_BAR{-1} + DLA_GDP_BAR/4 - (1-alfa)*lam_u*(UNR_BAR - UNR_BAR{-1}) + SHK_L_GDP_BAR",
    "DLA_GDP_BAR = DLA_PTF_BAR + alfa*DLA_CAP + (1-alfa)*DLA_FT_BAR",
    "DLA_PTF_BAR = rho_g*DLA_PTF_BAR{-1} + (1-rho_g)*(1-alfa)*(g_ss-gft_ss) + SHK_DLA_GDP_BAR",
    "DLA_CAP = rho_k*DLA_CAP{-1} + (1-rho_k)*g_ss + c_k*L_GDP_GAP{-1} + SHK_DLA_CAP",
    "DLA_FT_BAR = rho_ft*DLA_FT_BAR{-1} + (1-rho_ft)*gft_ss + SHK_DLA_FT_BAR",
    "L_FT_BAR = L_FT_BAR{-1} + DLA_FT_BAR/4",
    "L_FT_GAP = rho_ftg*L_FT_GAP{-1} + SHK_L_FT_GAP",
    "L_FT = L_FT_BAR + L_FT_GAP",
    "DLA_GDP = 4*(L_GDP - L_GDP{-1})",
    "D4L_GDP = L_GDP - L_GDP{-4}",
    # --- Inflação
    # Núcleo: curva de Phillips (inércia, expectativa, custos marginais, segunda ordem).
    # Inércia e repasse do choque de oferta pela inflação de 12 meses, como na
    # indexação brasileira (contratos, aluguéis e salários reajustados pelo acumulado)
    "DLA_CPIX = a1*D4L_CPIX{-1} + (1-a1)*DLA_CPIX{+1} + a2*RMC + a4*(D4L_CPIN{-1} - D4L_CPIX{-1}) + SHK_DLA_CPIX",
    "RMC = a3*L_GDP_GAP + (1-a3)*L_Z_GAP",
    # Não-núcleo: choque de oferta que se dissipa, voltando ao ritmo do núcleo
    "DLA_CPIN = rho_n*DLA_CPIN{-1} + (1-rho_n)*DLA_CPIX + a_oil*(DLA_POIL_R + 4*(L_Z - L_Z{-1})) + SHK_DLA_CPIN",
    # Petróleo (ADR 0056): Brent em US$ (100·log), com a variação real (descontado o
    # CPI dos EUA) em AR(1); entra no não-núcleo em reais, pelo câmbio real
    "DLA_POIL_R = rho_oil*DLA_POIL_R{-1} + SHK_DLA_POIL",
    "DLA_POIL = DLA_CPI_RW + DLA_POIL_R",
    "L_POIL = L_POIL{-1} + DLA_POIL/4",
    "DLA_CPI = w_x*DLA_CPIX + (1-w_x)*DLA_CPIN",
    "D4L_CPI = (DLA_CPI + DLA_CPI{-1} + DLA_CPI{-2} + DLA_CPI{-3})/4",
    "D4L_CPIX = (DLA_CPIX + DLA_CPIX{-1} + DLA_CPIX{-2} + DLA_CPIX{-3})/4",
    "D4L_CPIN = (DLA_CPIN + DLA_CPIN{-1} + DLA_CPIN{-2} + DLA_CPIN{-3})/4",
    # Meta do CMN: passeio aleatório observado (2004: 5,5%; 2005-18: 4,5%; ...; 2025-: 3% contínua)
    "D4L_CPI_META = D4L_CPI_META{-1} + SHK_D4L_CPI_META",
    # Meta percebida: volta devagar à meta do CMN e anda com a inflação realizada (credibilidade)
    "D4L_CPI_TAR = rho_tar*D4L_CPI_TAR{-1} + (1-rho_tar)*D4L_CPI_META + c_cred*(D4L_CPI{-1} - D4L_CPI_TAR{-1}) + SHK_D4L_CPI_TAR",
    # Focus 12 meses: expectativa do modelo mais uma cunha persistente (ADR 0044)
    "E12 = D4L_CPI{+4} + W_E12",
    "W_E12 = rho_e12*W_E12{-1} + SHK_E12",
    # --- Política monetária
    # O BC olha o núcleo: não reage diretamente a choques de oferta. A meta efetiva
    # do BC mistura a meta percebida e a do CMN (ADR 0045)
    "RS = g1*RS{-1} + (1-g1)*(RR_BAR + D4L_CPIX{+1} + g2*(D4L_CPIX{+3} - (1-k_meta)*D4L_CPI_TAR{+3} - k_meta*D4L_CPI_META{+3}) + g3*L_GDP_GAP) + SHK_RS",
    # Juro real ex ante: Selic menos a inflação esperada nos próximos 12 meses
    "RR = RS - D4L_CPI{+4}",
    "RR_GAP = RR - RR_BAR",
    "RR_BAR = RR_RW_BAR + DLA_Z_BAR + PREM",
    "PREM = rho_prem*PREM{-1} + (1-rho_prem)*(prem_ss + f_prem*(DIV - div_ss) + f_prim*(prim_ss - PRIM)) + SHK_PREM",
    # --- Fiscal: primário estrutural, impulso e dívida bruta (% do PIB)
    "PRIM = rho_prim*PRIM{-1} + (1-rho_prim)*(prim_ss + f_div*(DIV{-1} - div_ss)) + SHK_PRIM",
    "PRIM_T = PRIM + f_cic*L_GDP_GAP",
    "IMP = PRIM{-4} - PRIM",
    "DIV = DIV{-1} + div_ss/400*(RS - DLA_CPI - DLA_GDP) - PRIM_T/4 + SHK_DIV",
    # --- Câmbio real (R$/US$, alta = depreciação)
    "L_Z = (1-e1)*L_Z{+1} + e1*(L_Z{-1} + 2*DLA_Z_BAR/4) - (RR - RR_RW - PREM)/4 + SHK_L_Z",
    "L_Z_BAR = L_Z_BAR{-1} + DLA_Z_BAR/4 + SHK_L_Z_BAR",
    "DLA_Z_BAR = rho_dz*DLA_Z_BAR{-1} + (1-rho_dz)*dz_ss + SHK_DLA_Z_BAR",
    "L_Z_GAP = L_Z - L_Z_BAR",
    # Câmbio nominal: identidade, sem efeito sobre o resto do modelo
    "L_S = L_S{-1} + L_Z - L_Z{-1} + (DLA_CPI - DLA_CPI_RW)/4",
    # --- Mercado de trabalho e capacidade: informam o filtro sobre o hiato
    "UNR = UNR_BAR - UNR_GAP",
    "UNR_GAP = tau1*UNR_GAP{-1} + tau2*L_GDP_GAP + SHK_UNR_GAP",
    "UNR_BAR = UNR_BAR{-1} + SHK_UNR_BAR",
    "NUCI = NUCI_BAR + kappa*L_GDP_GAP + SHK_NUCI",
    "NUCI_BAR = rho_nuci*NUCI_BAR{-1} + (1-rho_nuci)*nuci_ss + SHK_NUCI_BAR",
    # --- Bloco externo (EUA)
    "L_GDP_RW_GAP = rho_yrw*L_GDP_RW_GAP{-1} + SHK_L_GDP_RW_GAP",
    "DLA_CPI_RW = rho_pirw*DLA_CPI_RW{-1} + (1-rho_pirw)*pirw_ss + SHK_DLA_CPI_RW",
    "RS_RW = rho_rsrw*RS_RW{-1} + (1-rho_rsrw)*(RR_RW_BAR + DLA_CPI_RW + 0.5*(DLA_CPI_RW - pirw_ss) + 0.5*L_GDP_RW_GAP) + SHK_RS_RW",
    "D4L_CPI_RW = (DLA_CPI_RW + DLA_CPI_RW{-1} + DLA_CPI_RW{-2} + DLA_CPI_RW{-3})/4",
    "RR_RW = RS_RW - D4L_CPI_RW{+4}",
    "RR_RW_BAR = rho_rrrw*RR_RW_BAR{-1} + (1-rho_rrrw)*rrrw_ss + SHK_RR_RW_BAR",
]

"""Equações do modelo, trimestrais, em texto: ``X{-1}`` é a defasagem e ``X{+1}`` a expectativa um trimestre à frente. Lidas por `qpm.motor.ler_modelo`."""
# D4L_CPI_TAR é a meta percebida, observada pela mediana do Focus para o IPCA
# de 3 anos-calendário à frente (ver qpm/dados.py); D4L_CPI_META é a meta do CMN.

FATORES = ["UNR", "NUCI", "DLA_CAP", "L_FT"]
"""Observáveis da função de produção (ADR 0084): desocupação (%), utilização da capacidade (%), crescimento do capital (tri anualizado, %) e força de trabalho (100·log)."""
OBSERVAVEIS_UNI = [
    "L_GDP", "DLA_CPI", "DLA_CPIX", "D4L_CPI_TAR", "D4L_CPI_META", "RS", "L_Z",
    "L_GDP_RW_GAP", "DLA_CPI_RW", "RS_RW", "PRIM_T", "DIV", "E12", "SPR", "L_POIL",
]
"""Observáveis sem os fatores de produção (o filtro univariado do hiato até a 1.39.0), para comparação."""
OBSERVAVEIS = OBSERVAVEIS_UNI + FATORES
"""Variáveis observadas no filtro de Kalman."""

# Variáveis que o analista pode fixar (tunes) e o choque que absorve cada uma.
# Tunes no mesmo trimestre precisam de choques diferentes.
TUNAVEIS = {
    "RS":           {"choque": "SHK_RS",           "rotulo": "Selic (% a.a., média do tri)"},
    "D4L_CPI":      {"choque": "SHK_DLA_CPIN",     "rotulo": "IPCA 12 meses (%)"},
    "DLA_CPI":      {"choque": "SHK_DLA_CPIN",     "rotulo": "IPCA tri anualizado, dessaz. (%)"},
    "DLA_CPIX":     {"choque": "SHK_DLA_CPIX",     "rotulo": "Núcleo (ind. + serv.) tri anualizado, dessaz. (%)"},
    "DLA_CPIN":     {"choque": "SHK_DLA_CPIN",     "rotulo": "Alim. domicílio + administrados tri anualizado, dessaz. (%)"},
    "DLA_GDP":      {"choque": "SHK_L_GDP_GAP",    "rotulo": "PIB tri anualizado, dessaz. (%)"},
    "L_GDP_GAP":    {"choque": "SHK_L_GDP_GAP",    "rotulo": "Hiato do produto (%)"},
    "S":            {"choque": "SHK_L_Z",          "rotulo": "Câmbio R$/US$ (média do tri)"},
    "L_POIL":       {"choque": "SHK_DLA_POIL",     "rotulo": "Brent (US$/barril, média do tri)"},
    "L_Z_BAR":      {"choque": "SHK_L_Z_BAR",      "rotulo": "Câmbio real de equilíbrio (100·log, 2004T1 = 0)"},
    "RR_BAR":       {"choque": "SHK_PREM",         "rotulo": "Juro real neutro (% a.a.)"},
    "DLA_GDP_BAR":  {"choque": "SHK_DLA_GDP_BAR",  "rotulo": "Crescimento potencial (% a.a.)"},
    "UNR_BAR":      {"choque": "SHK_UNR_BAR",      "rotulo": "Desemprego neutro (%)"},
    "L_GDP_RW_GAP": {"choque": "SHK_L_GDP_RW_GAP", "rotulo": "Hiato dos EUA (%)"},
    "DLA_CPI_RW":   {"choque": "SHK_DLA_CPI_RW",   "rotulo": "CPI EUA tri anualizado (%)"},
    "RS_RW":        {"choque": "SHK_RS_RW",        "rotulo": "Fed funds (% a.a.)"},
    "PRIM_T":       {"choque": "SHK_PRIM",         "rotulo": "Resultado primário, 12 meses (% do PIB)"},
    "SPR":          {"choque": "SHK_SPR_GAP",      "rotulo": "Spread médio do crédito (p.p.)"},
    "DIV":          {"choque": "SHK_DIV",          "rotulo": "Dívida bruta (% do PIB)"},
    "D4L_CPI_TAR":  {"choque": "SHK_D4L_CPI_TAR",  "rotulo": "Meta percebida (Focus 3 anos, %)"},
    "D4L_CPI_META": {"choque": "SHK_D4L_CPI_META", "rotulo": "Meta do CMN (%)"},
}
"""Variáveis tunáveis: choque que absorve cada tune e rótulo exibido. Tunes no mesmo trimestre precisam de choques diferentes."""

# Séries mostradas no painel
ROTULOS = {
    "L_GDP_GAP": "Hiato do produto (%)",
    "D4L_CPI": "IPCA 12 meses (%)",
    "DLA_CPI": "IPCA tri anualizado, dessaz. (%)",
    "D4L_CPIX": "Núcleo (industriais e serviços), 12 meses (%)",
    "DLA_CPIX": "Núcleo (industriais e serviços), tri anualizado, dessaz. (%)",
    "DLA_CPIN": "Alimentação no domicílio e administrados, tri anualizado, dessaz. (%)",
    "D4L_CPI_TAR": "Meta percebida: Focus 3 anos à frente (%)",
    "D4L_CPI_META": "Meta do CMN (%)",
    "RS": "Selic (% a.a.)",
    "RR": "Juro real ex ante, expectativa 12 meses (% a.a.)",
    "RR_BAR": "Juro real neutro (% a.a.)",
    "RR_GAP": "Hiato do juro real (p.p.)",
    "L_Z": "Câmbio real BRL/USD (100·log, 2004T1 = 0, + = depreciação)",
    "L_Z_BAR": "Câmbio real de equilíbrio (100·log, 2004T1 = 0)",
    "L_Z_GAP": "Hiato do câmbio real (%)",
    "L_POIL": "Brent (US$/barril, média do tri)",
    "DLA_GDP": "PIB tri anualizado, dessaz. (%)",
    "D4L_GDP": "PIB, variação em 4 trimestres (%)",
    "DLA_GDP_BAR": "Crescimento potencial (% a.a.)",
    "DLA_PTF_BAR": "Produtividade de tendência, no crescimento potencial (p.p. a.a.)",
    "DLA_CAP": "Capital, tri anualizado (%)",
    "DLA_FT_BAR": "Força de trabalho de tendência (% a.a.)",
    "UNR_BAR": "Desemprego neutro (%)",
    "MCI": "Condições monetárias reais",
    "PREM": "Prêmio de risco (p.p.)",
    "L_GDP_RW_GAP": "Hiato dos EUA (%)",
    "DLA_CPI_RW": "CPI EUA tri anualizado (%)",
    "RS_RW": "Fed funds (% a.a.)",
    "PRIM_T": "Resultado primário, 12 meses (% do PIB)",
    "PRIM": "Primário estrutural (% do PIB)",
    "IMP": "Impulso fiscal em 12 meses (p.p. do PIB)",
    "DIV": "Dívida bruta (% do PIB)",
    "E12": "Focus: IPCA 12 meses à frente (%)",
    "W_E12": "Cunha: Focus 12 meses menos a expectativa do modelo (p.p.)",
    "SPR": "Spread médio do crédito (p.p.)",
    "SPR_GAP": "Hiato do spread de crédito (p.p.)",
}
"""Séries mostradas no painel e seus rótulos, com a unidade exibida."""

# Variáveis em taxa contínua: exibição em % comum = (exp(x/100) - 1) * 100,
# e o valor de um tune em % comum entra como 100*log(1 + v/100).
TAXAS_LOG = [
    "DLA_CPI", "D4L_CPI", "DLA_CPIX", "D4L_CPIX", "DLA_CPIN", "D4L_CPIN", "D4L_CPI_TAR", "D4L_CPI_META", "E12", "DLA_GDP", "D4L_GDP", "DLA_GDP_BAR",
    "DLA_PTF_BAR", "DLA_CAP", "DLA_FT_BAR",
    "RS", "RR", "RR_BAR", "PREM", "DLA_CPI_RW", "D4L_CPI_RW", "RS_RW", "RR_RW", "RR_RW_BAR",
]
"""Variáveis em taxa contínua (100·log(1 + r/100)); a interface mostra em % a.a. comum."""

NIVEIS_LOG = ["L_S", "L_POIL"]
"""Níveis em 100·log mostrados e tunados no nível (câmbio em R$/US$, Brent em US$/barril): exibição ``exp(x/100)`` e tune ``100·log(v)``. O tune do câmbio usa o nome ``S``."""

# Pesos dos grupos do IPCA usados para montar núcleo e não-núcleo (fixos; vêm da
# estimação de pesos do satélite de IPCA, origem ago/26). Ver qpm/dados.py.
PESOS_GRUPOS = {"alim": 0.155, "ind": 0.221, "serv": 0.365, "adm": 0.260}
"""Pesos fixos dos grupos do IPCA (alimentação no domicílio, industriais, serviços e administrados), origem ago/26."""
NUCLEO = ["ind", "serv"]
NAO_NUCLEO = ["alim", "adm"]

# Grupos de choques para contar a história da projeção (decomposição por choques)
GRUPOS_CHOQUES = {
    "Demanda": ["SHK_L_GDP_GAP"],
    "Núcleo": ["SHK_DLA_CPIX"],
    "Alimentos e administrados": ["SHK_DLA_CPIN"],
    "Petróleo": ["SHK_DLA_POIL"],
    "Política monetária": ["SHK_RS"],
    "Câmbio e prêmio de risco": ["SHK_L_Z", "SHK_PREM", "SHK_L_Z_BAR", "SHK_DLA_Z_BAR"],
    "Meta percebida": ["SHK_D4L_CPI_TAR"],
    "Meta do CMN": ["SHK_D4L_CPI_META"],
    "EUA": ["SHK_L_GDP_RW_GAP", "SHK_DLA_CPI_RW", "SHK_RS_RW", "SHK_RR_RW_BAR"],
    "Potencial": ["SHK_L_GDP_BAR", "SHK_DLA_GDP_BAR", "SHK_DLA_CAP", "SHK_DLA_FT_BAR", "SHK_UNR_BAR"],
    "Trabalho e capacidade": ["SHK_UNR_GAP", "SHK_L_FT_GAP", "SHK_NUCI", "SHK_NUCI_BAR"],
    "Fiscal": ["SHK_PRIM", "SHK_DIV"],
    "Expectativas de mercado": ["SHK_E12"],
    "Crédito": ["SHK_SPR_GAP", "SHK_SPR_BAR"],
}
"""Grupos de choques da decomposição (`qpm.decomposicao`), na ordem dos gráficos. Todo choque do modelo está em exatamente um grupo."""

DECOMPOR = ["D4L_CPI", "D4L_CPIX", "RS", "RR_GAP", "L_GDP_GAP", "L_Z_GAP", "D4L_GDP"]
"""Variáveis com decomposição por choques no painel e no relatório."""
