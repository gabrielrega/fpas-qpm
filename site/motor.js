// Motor da projeção no navegador. Faz a mesma conta de qpm/motor.py
// (projetar), qpm/rodada.py (series_exibidas, tabela_anual), blocos/mercado.py,
// qpm/leque.py e qpm/decomposicao.py, a partir da solução
// x_t = c + P x_{t-1} + Q e_t gravada na vintage.

function solve(G, b) {
  // Eliminação de Gauss com pivotamento parcial (sistemas pequenos)
  const n = b.length;
  const A = G.map((l, i) => [...l, b[i]]);
  for (let k = 0; k < n; k++) {
    let p = k;
    for (let i = k + 1; i < n; i++) if (Math.abs(A[i][k]) > Math.abs(A[p][k])) p = i;
    if (Math.abs(A[p][k]) < 1e-12) throw new Error("tunes sem solução (sistema singular)");
    [A[k], A[p]] = [A[p], A[k]];
    for (let i = k + 1; i < n; i++) {
      const f = A[i][k] / A[k][k];
      for (let j = k; j <= n; j++) A[i][j] -= f * A[k][j];
    }
  }
  const x = new Array(n).fill(0);
  for (let i = n - 1; i >= 0; i--) {
    let s = A[i][n];
    for (let j = i + 1; j < n; j++) s -= A[i][j] * x[j];
    x[i] = s / A[i][i];
  }
  return x;
}

const niveisLog = (estado) => estado.niveis_log || ["L_S"];

export function paraModelo(estado, v, valor) {
  if (v === "S" || niveisLog(estado).includes(v)) return 100 * Math.log(valor);
  if (estado.taxas_log.includes(v)) return 100 * Math.log1p(valor / 100);
  return valor;
}

export function exibir(estado, v, x) {
  if (v === "S" || niveisLog(estado).includes(v)) return Math.exp(x / 100);
  if (estado.taxas_log.includes(v)) return Math.expm1(x / 100) * 100;
  return x;
}

function linhaTune(estado, v) {
  return estado.variaveis.indexOf(v === "S" ? "L_S" : v);
}

export function validar(estado, tunes) {
  const erros = [];
  const vistos = {};
  tunes.forEach((t, i) => {
    const def = estado.tunaveis[t.var];
    if (!def) { erros.push(`tune ${i + 1}: variável ${t.var} não é tunável`); return; }
    if (!estado.trimestres_proj.includes(t.trimestre)) { erros.push(`tune ${i + 1}: trimestre fora do horizonte`); return; }
    const v = Number(t.valor);
    if (!Number.isFinite(v) || ((t.var === "S" || niveisLog(estado).includes(t.var)) && v <= 0)) { erros.push(`tune ${i + 1}: valor inválido`); return; }
    const k = t.trimestre + "|" + def.choque;
    if (vistos[k]) erros.push(`tune ${i + 1}: ${t.var} e ${vistos[k]} em ${t.trimestre} usam o mesmo choque`);
    vistos[k] = t.var;
  });
  return erros;
}

// Efeito de um choque unitário (coluna, passo) na trajetória (qpm/motor.py: resposta).
// Surpresa: x(passo) = Q·e. Antecipado: x(p) = P·x(p−1) + J^(passo−p)·Q·e para p ≤ passo.
export function resposta(estado, coluna, passo, h, antecipado = false) {
  const { P, Q, J } = estado.solucao;
  const n = P.length;
  const mv = (M, x) => M.map((l) => l.reduce((s, a, k) => s + a * x[k], 0));
  const q = Q.map((l) => l[coluna]);
  const g = [q];
  if (antecipado) for (let k = 1; k < passo; k++) g.push(mv(J, g[k - 1]));
  const out = [];
  let y = new Array(n).fill(0);
  for (let p = 1; p <= h; p++) {
    y = mv(P, y);
    if (antecipado && p <= passo) y = y.map((v, i) => v + g[passo - p][i]);
    else if (!antecipado && p === passo) y = y.map((v, i) => v + q[i]);
    out.push(y);
  }
  return out;
}

// Devolve {X: h x n (unidade do modelo), E: h x m (choques-surpresa), EA: h x m (antecipados)}.
// Todos os tunes são resolvidos juntos (sistema linear, um choque por tune).
// Borda irregular (qpm/motor.py: projetar, ADR 0043): nos primeiros k trimestres,
// a base soma Q·borda(p), os choques que o filtro tirou dos dados já divulgados.
export function projetar(estado, tunes = []) {
  const { c, P, Q, x0, J } = estado.solucao;
  const borda = estado.solucao.borda || [];
  const n = c.length, ns = estado.choques.length;
  const h = estado.trimestres_proj.length;
  const X = [];
  let x = x0.slice();
  for (let p = 1; p <= h; p++) {
    x = P.map((l, i) => c[i] + l.reduce((s, a, k) => s + a * x[k], 0));
    if (p <= borda.length) {
      const e = borda[p - 1];
      x = x.map((v, i) => v + Q[i].reduce((s, q, j) => s + q * e[j], 0));
    }
    X.push(x);
  }
  const E = Array.from({ length: h }, () => new Array(ns).fill(0));
  const EA = Array.from({ length: h }, () => new Array(ns).fill(0));
  if (!tunes.length) return { X, E, EA };
  const vistos = new Set(), linhas = [], alvos = [], resp = [], meta = [];
  for (const t of tunes) {
    const passo = estado.trimestres_proj.indexOf(t.trimestre) + 1;
    const i = linhaTune(estado, t.var);
    const ch = estado.choques.indexOf(estado.tunaveis[t.var].choque);
    if (vistos.has(`${passo}|${ch}`)) throw new Error(`dois tunes no passo ${passo} usam o mesmo choque`);
    vistos.add(`${passo}|${ch}`);
    const ant = !!t.antecipado;
    if (ant && !J) throw new Error("a vintage não aceita tunes antecipados");
    linhas.push([passo - 1, i]); alvos.push(paraModelo(estado, t.var, Number(t.valor)));
    resp.push(resposta(estado, ch, passo, h, ant)); meta.push([passo - 1, ch, ant]);
  }
  const G = linhas.map(([p, i]) => resp.map((r) => r[p][i]));
  const b = linhas.map(([p, i], k) => alvos[k] - X[p][i]);
  const e = solve(G, b);
  e.forEach((ek, k) => {
    const r = resp[k];
    for (let p = 0; p < h; p++) for (let i = 0; i < n; i++) X[p][i] += ek * r[p][i];
    const [p, ch, ant] = meta[k];
    (ant ? EA : E)[p][ch] += ek;
  });
  return { X, E, EA };
}

// Quem pediu cada tune: "ipca", "cambio|BEER", "copom|condicionado" ou "julgamento"
export function chaveOrigem(t) {
  const o = t.origem;
  return o?.satelite ? [o.satelite, o.modo === "condicionado" ? o.modo : null, o.opcao].filter(Boolean).join("|") : "julgamento";
}

// Efeito dos tunes de cada origem sobre a base (qpm/decomposicao.py: por_origem), nas
// unidades do modelo. Os choques são resolvidos juntos; as parcelas somam o total.
const ORIGEM_VARS = ["D4L_CPI", "RS", "L_GDP_GAP"];
export function porOrigem(estado, tunes, E, EA) {
  const h = estado.trimestres_proj.length, out = {};
  for (const t of tunes) {
    const p = estado.trimestres_proj.indexOf(t.trimestre), j = estado.choques.indexOf(estado.tunaveis[t.var].choque);
    const resp = resposta(estado, j, p + 1, h, !!t.antecipado), e = (t.antecipado ? EA : E)[p][j];
    const o = (out[chaveOrigem(t)] ??= Object.fromEntries(ORIGEM_VARS.map((v) => [v, new Array(h).fill(0)])));
    for (const v of ORIGEM_VARS) { const i = estado.variaveis.indexOf(v); for (let q = 0; q < h; q++) o[v][q] += e * resp[q][i]; }
  }
  for (const o of Object.values(out)) for (const v of ORIGEM_VARS) o[v] = o[v].map((x) => r(x, 4));
  return out;
}

const r4 = (v) => (v == null || !Number.isFinite(v) ? null : Math.round(v * 1e4) / 1e4);
const r = (v, d) => Math.round(v * 10 ** d) / 10 ** d;

export function seriesExibidas(estado, X) {
  const out = {};
  for (const v of Object.keys(estado.rotulos)) {
    if (v === "S") continue;
    const i = estado.variaveis.indexOf(v);
    out[v] = X.map((x) => r4(exibir(estado, v, x[i])));
  }
  const iS = estado.variaveis.indexOf("L_S");
  out.S = X.map((x) => r4(exibir(estado, "S", x[iS])));
  return out;
}

// PIB do ano na definição do IBGE, sem ajuste sazonal (qpm/rodada.py: pib_do_ano)
export function pibDoAno(trimestres, nivel, ibge) {
  const n = trimestres.map((q) => ibge.nsa[q] ?? null), soma = {};
  trimestres.forEach((q, i) => {
    const a = Number(q.slice(0, 4));
    if (n[i] == null && i >= 4 && n[i - 4] != null) {
      const dia = q.endsWith("Q1") ? (a % 4 === 0) - (a % 4 === 1) : 0;
      n[i] = n[i - 4] * nivel[i] / nivel[i - 4] * Math.exp(ibge.bissexto * dia / 100);
    }
    if (n[i] != null) (soma[a] ??= []).push(n[i]);
  });
  const t = (a) => soma[a].reduce((x, y) => x + y, 0), out = {};
  for (const a of Object.keys(soma).map(Number)) if (soma[a].length === 4 && soma[a - 1]?.length === 4) out[a] = (t(a) / t(a - 1) - 1) * 100;
  return out;
}

export function tabelaAnual(trimestres, s, ibge = null) {
  const anos = trimestres.map((t) => Number(t.slice(0, 4)));
  let nv = 1;
  const nivel = s.DLA_GDP.map((g) => { nv *= g == null ? 1 : (1 + g / 100) ** 0.25; return nv; });
  const oficial = ibge ? pibDoAno(trimestres, nivel, ibge) : {};
  const media = (a) => a.reduce((x, y) => x + y, 0) / a.length;
  const linhas = [];
  for (const a of [...new Set(anos)].sort((x, y) => x - y)) {
    const ix = anos.map((y, i) => (y === a ? i : -1)).filter((i) => i >= 0);
    if (ix.length < 4) continue;
    const ia = anos.map((y, i) => (y === a - 1 ? i : -1)).filter((i) => i >= 0);
    const ult = ix[ix.length - 1];
    linhas.push({
      ano: a,
      pib: a in oficial ? r(oficial[a], 2) : ia.length === 4 ? r((media(ix.map((i) => nivel[i])) / media(ia.map((i) => nivel[i])) - 1) * 100, 2) : null,
      ipca: r(s.D4L_CPI[ult], 2),
      selic_4t: r(s.RS[ult], 2),
      cambio_4t: r(s.S[ult], 3),
      hiato_medio: r(media(ix.map((i) => s.L_GDP_GAP[i])), 2),
    });
  }
  return linhas;
}

export function calcular(estado, tunes) {
  const { X, E: Es, EA } = projetar(estado, tunes);
  const E = Es.map((l, p) => l.map((v, j) => v + EA[p][j]));
  const serie = seriesExibidas(estado, X);
  const h = estado.hist;
  const comb = {};
  for (const k of ["DLA_GDP", "D4L_CPI", "RS", "S", "L_GDP_GAP"]) comb[k] = h[k].concat(serie[k]);
  const tri = estado.trimestres_hist.concat(estado.trimestres_proj);
  const anual = tabelaAnual(tri, comb, estado.pib_ibge);
  const mercado = anualMercado(tri, comb, estado.mercado_conhecido?.anos);
  return { serie, anual, mercado, E, leque: leque(estado, X, comb), decomposicao: decompor(estado, Es, EA), origens: porOrigem(estado, tunes, Es, EA) };
}

// Definições de mercado (blocos/mercado.py): IPCA dez/dez, Selic meta no fim
// do ano, câmbio média de dezembro e médias anuais. Mesmos coeficientes.
export const MERCADO = { alfaSelic: 0.5, spreadMeta: 0.11, alfaCambio: 1 / 3 };

// Inflação que o IPCA projetado exige dos meses que faltam no ano (blocos/mercado.py)
export function ipcaExigido(ipca, ano) {
  if (ipca == null || !ano || ano.faltam < 1 || ano.faltam > 3) return null;
  const x = 100 * ((1 + ipca / 100) / (1 + ano.acumulado / 100) - 1);
  return { exigido: r(x, 2), fora: Math.abs(x - ano.media) > ano.dp };
}

// `conhecido`: por ano, o dado que já existe no lugar da estimativa (ADR 0079)
const CONHECIDAS = ["pib", "selic_fim", "cambio_dez"];
export function anualMercado(trimestres, s, conhecido) {
  const pos = Object.fromEntries(trimestres.map((q, i) => [q, i]));
  const anos = [...new Set(trimestres.map((q) => Number(q.slice(0, 4))))].sort((a, b) => a - b);
  const rr = (v, d) => (v == null || !Number.isFinite(v) ? null : r(v, d));
  const linhas = [];
  for (const a of anos) {
    const qs = [1, 2, 3, 4].map((k) => `${a}Q${k}`);
    if (!qs.every((q) => q in pos)) continue;
    const v = (k, q) => { const x = s[k][pos[q]]; return x == null ? null : Number(x); };
    const rs3 = v("RS", qs[2]), rs4 = v("RS", qs[3]), s3 = v("S", qs[2]), s4 = v("S", qs[3]);
    const rs = qs.map((q) => v("RS", q)), ss = qs.map((q) => v("S", q));
    const ok = (l) => l.every((x) => x != null);
    linhas.push({
      ano: a,
      ipca: rr(v("D4L_CPI", qs[3]), 2),
      selic_fim: ok([rs3, rs4]) ? rr(rs4 + MERCADO.alfaSelic * (rs4 - rs3) + MERCADO.spreadMeta, 2) : null,
      cambio_dez: ok([s3, s4]) ? rr(s4 + MERCADO.alfaCambio * (s4 - s3), 3) : null,
      selic_media: ok(rs) ? rr(rs.reduce((x, y) => x + y, 0) / 4, 2) : null,
      cambio_media: ok(ss) ? rr(ss.reduce((x, y) => x + y, 0) / 4, 3) : null,
      ...Object.fromEntries(Object.entries(conhecido?.[a] || {}).filter(([k]) => CONHECIDAS.includes(k))),
    });
  }
  return linhas;
}

// Uma série trimestral por ano, só para exibir: valor do 4º tri e média do ano
// (só com os quatro trimestres). {ano: {t4, media}}
export function porAnoSerie(trimestres, valores) {
  const out = {};
  trimestres.forEach((q, i) => {
    const v = valores[i];
    if (v == null || !Number.isFinite(v)) return;
    const a = (out[Number(q.slice(0, 4))] ??= { t4: null, media: null, n: 0, soma: 0 });
    a.n += 1; a.soma += v;
    if (q.endsWith("Q4")) a.t4 = v;
    if (a.n === 4) a.media = a.soma / 4;
  });
  return Object.fromEntries(Object.entries(out).map(([a, { t4, media }]) => [a, { t4, media }]));
}

// ------------------------------------------------------------------ leque
// Leque de incerteza (qpm/leque.py): covariância do estado no último
// trimestre (solucao.P0) mais choques futuros, propagados pela forma reduzida.
// Nos trimestres da borda irregular, a covariância suavizada (solucao.cov_borda).
export const NIVEIS = { 50: 0.6744897501960817, 70: 1.0364333894937898, 90: 1.6448536269514722 };
export const VARS_ANUAIS = ["L_GDP", "D4L_CPI", "RS", "L_S", "L_GDP_GAP"];

const matmul = (A, B) => A.map((l) => B[0].map((_, j) => l.reduce((s, a, k) => s + a * B[k][j], 0)));
const transp = (A) => A[0].map((_, j) => A.map((l) => l[j]));

const _cacheCov = new WeakMap();
export function covariancias(estado) {
  if (_cacheCov.has(estado)) return _cacheCov.get(estado);
  const { P, Q, P0 } = estado.solucao;
  const sig = estado.choques.map((s) => estado.desvios_choques[s]);
  const QS = Q.map((l) => l.map((q, j) => q * sig[j] * sig[j]));
  const QQ = matmul(QS, transp(Q));
  const Pt = transp(P);
  const ini = estado.solucao.cov_borda || [];
  const out = [];
  let S = P0;
  for (let k = 0; k < estado.trimestres_proj.length; k++) {
    S = k < ini.length ? ini[k] : matmul(matmul(P, S), Pt).map((l, i) => l.map((v, j) => v + QQ[i][j]));
    out.push(S);
  }
  _cacheCov.set(estado, out);
  return out;
}

const indice = (estado, v) => estado.variaveis.indexOf(v === "S" ? "L_S" : v);

export function bandas(estado, X, variaveis, niveis = [50, 70, 90]) {
  const Sig = covariancias(estado);
  const out = {};
  for (const v of variaveis) {
    const i = indice(estado, v);
    const dp = Sig.map((S) => Math.sqrt(Math.max(S[i][i], 0)));
    const d = { dp: dp.map((x) => r(x, 6)) };
    for (const n of niveis) {
      const z = NIVEIS[n];
      d[n] = {
        inferior: X.map((x, p) => r(exibir(estado, v, x[i] - z * dp[p]), 4)),
        superior: X.map((x, p) => r(exibir(estado, v, x[i] + z * dp[p]), 4)),
      };
    }
    out[v] = d;
  }
  return out;
}

// Cov(x(a)[v], x(b)[w]) = (P^(a−b) Σ(b))[v, w]; índice = j·h + passo − 1
export function covCruzada(estado, variaveis = VARS_ANUAIS) {
  const Sig = covariancias(estado);
  const { P } = estado.solucao;
  const h = Sig.length, n = P.length;
  const sel = variaveis.map((v) => estado.variaveis.indexOf(v));
  const k = sel.length;
  const C = Array.from({ length: k * h }, () => new Array(k * h).fill(0));
  // R = linhas sel de P^d, d = 0..h−1
  let R = sel.map((i) => { const l = new Array(n).fill(0); l[i] = 1; return l; });
  const pot = [R];
  for (let d = 1; d < h; d++) { R = matmul(R, P); pot.push(R); }
  for (let b = 0; b < h; b++) {
    const SbSel = Sig[b].map((l) => sel.map((j) => l[j]));   // n × k
    for (let a = b; a < h; a++) {
      const bloco = matmul(pot[a - b], SbSel);                // k × k
      for (let j1 = 0; j1 < k; j1++) for (let j2 = 0; j2 < k; j2++) {
        C[j1 * h + a][j2 * h + b] = bloco[j1][j2];
        C[j2 * h + b][j1 * h + a] = bloco[j1][j2];
      }
    }
  }
  return C;
}

export function gradientesAnuais(trimestres, proj, s) {
  const pos = Object.fromEntries(trimestres.map((q, i) => [q, i]));
  const passo = Object.fromEntries(proj.map((q, i) => [q, i + 1]));
  const taxa = (v, q) => 1 + Number(s[v][pos[q]]) / 100;
  const cambio = (q) => Number(s.S[pos[q]]) / 100;
  let nv = 1;
  const nivel = s.DLA_GDP.map((g) => { nv *= g == null ? 1 : (1 + g / 100) ** 0.25; return nv; });
  const anos = [...new Set(proj.map((q) => Number(q.slice(0, 4))))].sort((a, b) => a - b);
  const out = {};
  for (const a of anos) {
    const qs = [1, 2, 3, 4].map((k) => `${a}Q${k}`);
    if (!qs.every((q) => q in pos)) continue;
    const ant = [1, 2, 3, 4].map((k) => `${a - 1}Q${k}`);
    const g = {};
    const add = (conta, v, q, d) => {
      if (!(q in passo)) return;
      const ch = `${v}|${passo[q]}`;
      g[conta] = g[conta] || {};
      g[conta][ch] = (g[conta][ch] || 0) + d;
    };
    add("ipca", "D4L_CPI", qs[3], taxa("D4L_CPI", qs[3]));
    add("selic_4t", "RS", qs[3], taxa("RS", qs[3]));
    add("selic_fim", "RS", qs[3], (1 + MERCADO.alfaSelic) * taxa("RS", qs[3]));
    add("selic_fim", "RS", qs[2], -MERCADO.alfaSelic * taxa("RS", qs[2]));
    add("cambio_4t", "L_S", qs[3], cambio(qs[3]));
    add("cambio_dez", "L_S", qs[3], (1 + MERCADO.alfaCambio) * cambio(qs[3]));
    add("cambio_dez", "L_S", qs[2], -MERCADO.alfaCambio * cambio(qs[2]));
    for (const q of qs) {
      add("selic_media", "RS", q, taxa("RS", q) / 4);
      add("cambio_media", "L_S", q, cambio(q) / 4);
      add("hiato_medio", "L_GDP_GAP", q, 0.25);
    }
    if (ant.every((q) => q in pos)) {
      const A = qs.reduce((x, q) => x + nivel[pos[q]], 0);
      const B = ant.reduce((x, q) => x + nivel[pos[q]], 0);
      for (const q of qs) add("pib", "L_GDP", q, nivel[pos[q]] / B);
      for (const q of ant) add("pib", "L_GDP", q, -A * nivel[pos[q]] / B ** 2);
    }
    out[a] = g;
  }
  return out;
}

export function dpAnual(C, h, grad, variaveis = VARS_ANUAIS) {
  const linhas = [];
  for (const [a, contas] of Object.entries(grad)) {
    const lin = { ano: Number(a) };
    for (const [conta, g] of Object.entries(contas)) {
      const ix = [], w = [];
      for (const [ch, d] of Object.entries(g)) {
        const [v, p] = ch.split("|");
        ix.push(variaveis.indexOf(v) * h + Number(p) - 1); w.push(d);
      }
      let s = 0;
      for (let i = 0; i < ix.length; i++) for (let j = 0; j < ix.length; j++) s += w[i] * C[ix[i]][ix[j]] * w[j];
      lin[conta] = r(Math.sqrt(Math.max(s, 0)), 4);
    }
    linhas.push(lin);
  }
  return linhas;
}

const _cacheC = new WeakMap();
export function leque(estado, X, comb) {
  if (!estado.solucao.P0) return null;
  if (!_cacheC.has(estado)) _cacheC.set(estado, covCruzada(estado));
  const tri = estado.trimestres_hist.concat(estado.trimestres_proj);
  const grad = gradientesAnuais(tri, estado.trimestres_proj, comb);
  return {
    bandas: bandas(estado, X, Object.keys(estado.rotulos)),
    anual_dp: dpAnual(_cacheC.get(estado), estado.trimestres_proj.length, grad),
  };
}

// ---------------------------------------------------------- decomposição
// Decomposição por choques (qpm/decomposicao.py): continua na projeção a conta
// do histórico gravada na vintage. Contribuições nas unidades do modelo.
function propagar(estado, xIni, E, zIni) {
  const { c, P, Q } = estado.solucao;
  const n = c.length;
  const grupos = estado.decomposicao.grupos;
  const gi = Object.fromEntries(grupos.map((g) => [g, estado.grupos_choques[g].map((s) => estado.choques.indexOf(s))]));
  const mv = (x) => P.map((l) => l.reduce((s, a, j) => s + a * x[j], 0));
  let xa = xIni.slice();
  const za = Object.fromEntries(grupos.map((g) => [g, zIni ? zIni[g].slice() : new Array(n).fill(0)]));
  const x0 = [], z = Object.fromEntries(grupos.map((g) => [g, []]));
  for (const e of E) {
    xa = mv(xa).map((v, i) => v + c[i]);
    x0.push(xa);
    for (const g of grupos) {
      const nv = mv(za[g]);
      for (const j of gi[g]) if (e[j]) for (let i = 0; i < n; i++) nv[i] += Q[i][j] * e[j];
      za[g] = nv; z[g].push(nv);
    }
  }
  return { x0, z };
}

export function decompor(estado, E, EA = null) {
  const dec = estado.decomposicao;
  if (!dec || !estado.grupos_choques) return null;
  const n = estado.variaveis.length;
  // Choques da borda irregular: entram nas contribuições, não na parte dos tunes
  const borda = estado.solucao.borda || [];
  const Eb = E.map((l, p) => (p < borda.length ? l.map((v, j) => v + borda[p][j]) : l));
  const a = propagar(estado, dec.x0_final, Eb, dec.z_final);
  const b = propagar(estado, new Array(n).fill(0), E, null);
  if (EA && EA.some((l) => l.some((v) => v))) {
    const h = EA.length;
    for (const g of dec.grupos) {
      for (const s of estado.grupos_choques[g]) {
        const j = estado.choques.indexOf(s);
        for (let p = 0; p < h; p++) {
          if (!EA[p][j]) continue;
          const r = resposta(estado, j, p + 1, h, true);
          for (let t = 0; t < h; t++) for (let i = 0; i < n; i++) {
            a.z[g][t][i] += EA[p][j] * r[t][i];
            b.z[g][t][i] += EA[p][j] * r[t][i];
          }
        }
      }
    }
  }
  const col = (M, v) => M.map((x) => r(x[estado.variaveis.indexOf(v)], 4));
  const out = { inicial: {}, contrib: {}, tunes: {} };
  for (const v of dec.variaveis) {
    out.inicial[v] = col(a.x0, v);
    out.contrib[v] = Object.fromEntries(dec.grupos.map((g) => [g, col(a.z[g], v)]));
    out.tunes[v] = Object.fromEntries(dec.grupos.map((g) => [g, col(b.z[g], v)]));
  }
  return out;
}
