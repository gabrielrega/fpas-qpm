// FPAS · QPM Brasil — interface v1
// A conta da projeção fica em motor.js (paridade com qpm/motor.py); aqui só a interface.
import { NIVEIS, anualMercado, calcular, decompor, exibir, paraModelo, projetar, validar } from "./motor.js";

const VERSAO = "1.14.0";
const CHAVE_RASCUNHO = "fpas-qpm-rascunho";
const CHAVE_PREFS = "fpas-qpm-prefs";

// ------------------------------------------------------------- definições
const GRAFS = [
  { v: "L_GDP_GAP", t: "Hiato do produto", u: "%" },
  { v: "D4L_CPI", t: "IPCA 12 meses", u: "%", refs: [["D4L_CPI_TAR", "meta percebida", "ref", "pontilhado"], ["D4L_CPIX", "núcleo", "nucleo", ""]] },
  { v: "RS", t: "Selic", u: "% a.a., média do tri" },
  { v: "S", t: "Câmbio", u: "R$/US$, média do tri" },
  { v: "RR", t: "Juro real ex ante", u: "% a.a., expectativa 12 meses", refs: [["RR_BAR", "neutro", "ref", "pontilhado"]] },
  { v: "D4L_GDP", t: "PIB", u: "variação em 4 trimestres, %" },
];
const HORIZONTES = [["2010Q1", "2010"], ["2016Q1", "2016"], ["2021Q1", "2021"]];

// Colunas das tabelas anuais por definição: chave, rótulo, decimais (Padrão
// Macro: uma casa; câmbio, duas). "mercado" = definições do Focus (blocos/mercado.py).
const COLS_DEF = {
  mercado: [["pib", "PIB (%)", 1], ["ipca", "IPCA dez/dez (%)", 1], ["selic_fim", "Selic fim do ano (%)", 2],
    ["cambio_dez", "R$/US$ dezembro", 2], ["selic_media", "Selic média do ano (%)", 1], ["cambio_media", "R$/US$ média do ano", 2]],
  modelo: [["pib", "PIB (%)", 1], ["ipca", "IPCA dez/dez (%)", 1], ["selic_4t", "Selic 4º tri (%)", 1],
    ["cambio_4t", "R$/US$ 4º tri", 2], ["hiato_medio", "Hiato médio (%)", 1]],
};
const cols = () => COLS_DEF[prefs.def] || COLS_DEF.mercado;
const KPIS_DEF = {
  mercado: [
    { k: "ipca", t: "IPCA", u: "%", d: 1, nota: "dez/dez" },
    { k: "pib", t: "PIB", u: "%", d: 1, nota: "média anual" },
    { k: "selic_fim", t: "Selic", u: "%", d: 2, nota: "meta no fim do ano" },
    { k: "cambio_dez", t: "Câmbio", u: "R$/US$", d: 2, nota: "média de dezembro" },
  ],
  modelo: [
    { k: "ipca", t: "IPCA", u: "%", d: 1, nota: "dez/dez" },
    { k: "pib", t: "PIB", u: "%", d: 1, nota: "média anual" },
    { k: "selic_4t", t: "Selic", u: "%", d: 1, nota: "média do 4º tri" },
    { k: "cambio_4t", t: "Câmbio", u: "R$/US$", d: 2, nota: "média do 4º tri" },
  ],
};
// Distância base × casa que sugere revisar a projeção
const LIMITE_REVISAO = { ipca: 0.3, pib: 0.3, selic_4t: 0.5, cambio_4t: 0.15, selic_fim: 0.5, cambio_dez: 0.15 };

const GRUPOS = [
  ["Política monetária", ["RS", "RR_BAR"]],
  ["Inflação", ["D4L_CPI", "DLA_CPI", "DLA_CPIX", "DLA_CPIN"]],
  ["Atividade", ["DLA_GDP", "L_GDP_GAP", "DLA_GDP_BAR"]],
  ["Câmbio", ["S", "L_Z_BAR"]],
  ["Petróleo", ["L_POIL"]],
  ["Fiscal e expectativas", ["PRIM_T", "DIV", "D4L_CPI_TAR"]],
  ["Crédito", ["SPR"]],
  ["EUA", ["RS_RW", "DLA_CPI_RW", "L_GDP_RW_GAP"]],
];
const CURTO = {
  RS: ["Selic", "% a.a., média do tri"], RR_BAR: ["Juro neutro", "% a.a."],
  D4L_CPI: ["IPCA 12 meses", "%"], DLA_CPI: ["IPCA", "tri anualizado, dessaz."],
  DLA_CPIX: ["Núcleo", "ind. + serviços, tri anualiz."], DLA_CPIN: ["Alim. + administrados", "tri anualizado, dessaz."],
  DLA_GDP: ["PIB", "tri anualizado, dessaz."], L_GDP_GAP: ["Hiato do produto", "%"],
  DLA_GDP_BAR: ["Crescimento potencial", "% a.a."], S: ["Câmbio", "R$/US$, média do tri"],
  L_Z_BAR: ["Câmbio real de equilíbrio", "100·log, 2004T1 = 0"],
  L_POIL: ["Brent", "US$/barril, média do tri"],
  RS_RW: ["Fed funds", "% a.a."], DLA_CPI_RW: ["CPI EUA", "tri anualizado"], L_GDP_RW_GAP: ["Hiato dos EUA", "%"],
  SPR: ["Spread do crédito", "p.p., média do tri"], PRIM_T: ["Primário", "% do PIB, 12 meses"], DIV: ["Dívida bruta", "% do PIB, fim do tri"], D4L_CPI_TAR: ["Meta percebida", "%"],
};
const NOME_CHOQUE = {
  SHK_RS: "política monetária", SHK_DLA_CPIX: "núcleo", SHK_DLA_CPIN: "oferta (alim. + adm.)",
  SHK_L_GDP_GAP: "demanda", SHK_L_Z: "câmbio", SHK_PREM: "prêmio de risco", SHK_DLA_GDP_BAR: "potencial",
  SHK_L_GDP_RW_GAP: "demanda EUA", SHK_DLA_CPI_RW: "inflação EUA", SHK_RS_RW: "Fed",
  SHK_L_GDP_BAR: "nível do potencial", SHK_D4L_CPI_TAR: "meta percebida", SHK_DLA_Z_BAR: "tendência do câmbio real",
  SHK_L_Z_BAR: "câmbio real de equilíbrio", SHK_UNR_GAP: "hiato do desemprego", SHK_UNR_BAR: "NAIRU",
  SHK_NUCI: "utilização da capacidade", SHK_NUCI_BAR: "NUCI de equilíbrio", SHK_RR_RW_BAR: "neutro dos EUA",
  SHK_SPR_GAP: "spread de crédito", SHK_SPR_BAR: "tendência do spread", SHK_PRIM: "primário estrutural", SHK_DIV: "ajuste patrimonial da dívida", SHK_E12: "Focus 12 meses", SHK_D4L_CPI_META: "meta do CMN",
};
// Situação da avaliação de um satélite: true, false ou null (premissa, sem teste fora da amostra)
// Situação da avaliação de uma edição: "passa", "nao_passa" ou "premissa"
const statusSat = (ed) => ed?.avaliacao?.status || (!ed?.avaliacao || /^premissa/i.test(ed.avaliacao.criterio || "") ? "premissa" : ed.avaliacao.aprovado ? "passa" : "nao_passa");
const SELO_SAT = { passa: "<span class='selo ok'>passa na avaliação</span>", nao_passa: "<span class='selo ruim'>não passa na avaliação</span>", premissa: "<span class='selo neutro'>premissa oficial</span>" };
const PARAM_GRUPOS = [
  ["Curva IS", { b1: "persistência do hiato", b2: "sensibilidade ao juro real", b3: "efeito do hiato dos EUA", b4: "peso do juro real nas condições monetárias (1 = câmbio fora da IS)", b5: "peso do impulso fiscal", b6: "peso do hiato do spread de crédito" }],
  ["Curva de Phillips do núcleo", { a1: "peso da inflação passada de 12 meses", a2: "sensibilidade aos custos marginais reais", a3: "peso do hiato nos custos marginais (resto: câmbio real)", a4: "repasse do choque de oferta ao núcleo" }],
  ["Inflação cheia", { w_x: "peso do núcleo no IPCA", rho_n: "persistência do choque de oferta" }],
  ["Regra de Taylor", { g1: "suavização", g2: "resposta à inflação esperada contra a meta efetiva", g3: "resposta ao hiato", k_meta: "peso da meta do CMN na meta efetiva (resto: percebida)" }],
  ["Câmbio (UIP)", { e1: "peso do componente adaptativo na expectativa" }],
  ["Tendências", { rho_g: "persistência do crescimento potencial", g_ss: "crescimento potencial de longo prazo (% a.a.)", rho_tar: "persistência da meta percebida", rho_prem: "persistência do prêmio de risco", prem_ss: "prêmio de risco de longo prazo (p.p.)", rho_dz: "persistência da tendência do câmbio real", dz_ss: "tendência do câmbio real de longo prazo (% a.a.)" }],
  ["Fiscal", { rho_prim: "persistência do primário estrutural", f_div: "reação do primário à dívida", f_cic: "componente cíclico do primário (zerado)", div_ss: "DBGG de longo prazo (% do PIB)", prim_ss: "primário que estabiliza a dívida (% do PIB)", f_prem: "prêmio por p.p. de dívida acima da de longo prazo", f_prim: "prêmio por p.p. de primário abaixo do que estabiliza a dívida" }],
  ["Expectativas", { c_cred: "deslocamento da meta percebida pela inflação acima dela" }],
  ["Crédito", { rho_spr: "persistência do hiato do spread", c_spr: "resposta do spread ao juro real" }],
  ["Desemprego e capacidade (fora do filtro)", { tau1: "persistência do hiato do desemprego", tau2: "Okun: hiato do desemprego por 1% de hiato", kappa: "utilização da capacidade por 1% de hiato", rho_nuci: "persistência da NUCI de equilíbrio", nuci_ss: "NUCI de longo prazo (%)" }],
  ["EUA", { rho_yrw: "persistência do hiato", rho_pirw: "persistência do CPI", pirw_ss: "CPI de longo prazo (%)", rho_rsrw: "suavização do Fed", rho_rrrw: "persistência do neutro", rrrw_ss: "juro neutro de longo prazo (%)" }],
];

// ------------------------------------------------------------------ estado
let E = null;            // última vintage
let INDICE = null;
let CASA = null;         // rodada vigente
let CASA_FOCUS = null;   // Focus guardado no congelamento da vintage vigente
const SATS = [];          // satélites: {chave, info, ficha, ed: {independente, condicionado}, hist}
let USO_SAT = {};          // avaliação ex post das sugestões aplicadas, por satélite
let tunes = [];
let historico = [];
let ultimo = null;       // resultado da sua versão
let salvoEm = null;
const charts = {};
const cacheJson = {};
const prefs = Object.assign({ horizonte: "2016Q1", tabela: "casa", comp: "base", casa: true, soTunadas: false, ano: null, def: "mercado", sat: null, satModo: "independente", leque: true, decVar: "D4L_CPI", decModo: "contrib" }, lerLocal(CHAVE_PREFS) || {});

// --------------------------------------------------------------- utilidades
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const ok = (v) => v != null && Number.isFinite(v);
const fmt = (v, d = 2) => (!ok(v) ? "–" : v.toLocaleString("pt-BR", { minimumFractionDigits: d, maximumFractionDigits: d }));
const sinal = (v, d = 2) => (!ok(v) ? "–" : (v > 0 ? "+" : v < 0 ? "−" : "") + fmt(Math.abs(v), d));
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const qlab = (q) => (q ? q.replace("Q", "T") : "");
const dec = (v) => (v === "S" ? 3 : 2);
const anoDe = (q) => Number(q.slice(0, 4));
const rotulo = (v) => (CURTO[v] ? CURTO[v][0] : E.tunaveis[v]?.rotulo || v);
const dataBr = (s, hora = true) => {
  if (!s) return "–";
  const d = new Date(s.length === 10 ? s + "T12:00:00" : s);
  return hora ? d.toLocaleString("pt-BR", { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit" })
    : d.toLocaleDateString("pt-BR");
};
const numCurto = (v) => (ok(v) ? v.toLocaleString("pt-BR", { maximumFractionDigits: 4 }) : "–");
function parseNum(s) {
  const t = String(s).trim().replace(/\s/g, "").replace(",", ".");
  if (t === "") return null;
  const n = Number(t);
  return Number.isFinite(n) ? n : NaN;
}
function lerLocal(k) { try { return JSON.parse(localStorage.getItem(k) || "null"); } catch { return null; } }
function gravarLocal(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch { return false; } }
const salvarPrefs = () => gravarLocal(CHAVE_PREFS, prefs);

async function json(u) {
  if (cacheJson[u]) return cacheJson[u];
  const r = await fetch(u, { cache: "no-cache" });
  if (!r.ok) throw new Error(`${u}: ${r.status}`);
  return (cacheJson[u] = await r.json());
}

let toastTimer = null;
// acao: {rotulo, fn} põe um botão; {duracao} (ms) só muda o tempo na tela
function toast(msg, acao) {
  const el = $("#toast");
  const botao = acao?.rotulo;
  el.innerHTML = `<span>${esc(msg)}</span>` + (botao ? `<button type="button">${esc(acao.rotulo)}</button>` : "");
  el.hidden = false;
  if (botao) $("button", el).addEventListener("click", () => { el.hidden = true; acao.fn(); });
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { el.hidden = true; }, acao?.duracao ?? (botao ? 6000 : 3200));
}

function seletor(el, opcoes, atual, aoMudar) {
  el.innerHTML = opcoes.map(([v, r]) => `<button type="button" role="radio" aria-checked="${v === atual}" data-v="${esc(v)}">${esc(r)}</button>`).join("");
  $$("button", el).forEach((b) => b.addEventListener("click", () => {
    $$("button", el).forEach((x) => x.setAttribute("aria-checked", x === b));
    aoMudar(b.dataset.v);
  }));
}

function cores() {
  const cs = getComputedStyle(document.documentElement);
  const g = (n) => cs.getPropertyValue(n).trim();
  return { hist: g("--hist"), base: g("--base"), casa: g("--casa"), sua: g("--sua"), ref: g("--ref"), nucleo: g("--nucleo"),
    grade: g("--grade"), linha: g("--linha-forte"), sutil: g("--sutil"), fundo2: g("--cartao2"), focus: g("--ref") };
}

// Anos: último ano com os 4 trimestres realizados
const ultHist = () => anoDe(E.ultimo_trimestre) - (E.ultimo_trimestre.endsWith("Q4") ? 0 : 1);
const porAno = (linhas) => Object.fromEntries((linhas || []).map((l) => [l.ano, l]));
// Focus no formato das tabelas: IPCA dez/dez, PIB, Selic meta no fim do ano e
// câmbio média de dezembro (definições de mercado; não se comparam às médias do 4º tri)
function focusLinhas(f) {
  if (!f?.valores) return null;
  return Object.entries(f.valores).map(([a, v]) => ({ ano: Number(a), pib: v.pib, ipca: v.ipca, selic_fim: v.selic, cambio_dez: v.cambio }));
}

// Tabela anual completa: definições do modelo e de mercado, por ano
function completo(anual, mercado) {
  const m = porAno(mercado);
  return (anual || []).map((l) => ({ ...l, ...(m[l.ano] || {}), ipca: l.ipca }));
}
const comb = (proj, trimestresProj) => Object.fromEntries(["D4L_CPI", "RS", "S"].map((k) => [k, E.hist[k].concat(proj[k])]));
const anualBase = () => completo(E.anual_base, E.anual_mercado_base || anualMercado(E.trimestres_hist.concat(E.trimestres_proj), comb(E.base)));
function anualCasa(r = CASA) {
  if (!r) return null;
  return completo(r.anual, r.anual_mercado || anualMercado(E.trimestres_hist.concat(r.trimestres_proj), comb(r.projecao)));
}

// ===================================================================== carga
async function iniciar() {
  $("#versao").textContent = `interface v${VERSAO}`;
  try {
    INDICE = await json("data/indice.json");
    if (!INDICE.ultima_vintage) throw new Error("nenhuma vintage publicada ainda");
    E = await json(`data/vintages/${INDICE.ultima_vintage}.json`);
    if (INDICE.casa) {
      CASA = await json(`data/rodadas/${INDICE.casa}`);
      const info = INDICE.rodadas.find((r) => r.arquivo === INDICE.casa);
      if (info?.focus) CASA_FOCUS = await json(`data/rodadas/${info.focus}`).catch(() => null);
    }
    await carregarSatelites();
  } catch (e) {
    $("#meta").innerHTML = `<span class="pilula">Erro ao carregar os dados: ${esc(e.message)}</span>`;
    return;
  }
  if (window.Chart) {
    Chart.defaults.font.family = getComputedStyle(document.body).fontFamily;
    Chart.defaults.font.size = 11;
    Chart.register(pluginProjecao);
  }
  cabecalho();
  const topo = $(".topo");
  new ResizeObserver(() => document.documentElement.style.setProperty("--topo", topo.offsetHeight + "px")).observe(topo);
  carregarRascunho();
  ligarAbas();
  ligarMontar();
  visao();
  satelites();
  metodo();
  recalcular({ salvar: false });
  listaRodadas();
  irPara(location.hash.slice(1) || "visao", false);
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => {
    Object.keys(charts).forEach((k) => { charts[k].destroy(); delete charts[k]; });
    $$(".graficos").forEach((g) => (g.innerHTML = ""));
    graficosVisao(); graficosMontar();
  });
}

async function carregarSatelites() {
  const lista = (INDICE.satelites || []).map((x) => (typeof x === "string" ? { chave: x, nome: x, edicoes: {} } : x));
  await Promise.all(lista.map(async (info) => {
    const base = `data/satelites/${info.chave}`;
    const ficha = await json(`${base}/ficha.json`).catch(() => null);
    const ed = {};
    for (const modo of ["independente", "condicionado"]) {
      if (info.edicoes?.[modo]) ed[modo] = await json(`${base}/${modo}/ultima.json`).catch(() => null);
    }
    if (!ed.independente) ed.independente = await json(`data/satelites/${info.chave}.json`).catch(() => null); // formato antigo
    if (ed.independente || ed.condicionado) SATS.push({ chave: info.chave, info, ficha, ed });
  }));
  const ordem = ["ipca", "pib", "atividade", "trabalho", "copom", "cambio", "credito", "curva", "igp", "safra", "contas_externas", "fiscal", "externo", "mundo", "hiato", "recessao", "petroleo", "combustiveis", "eletricidade"];
  SATS.sort((a, b) => ((ordem.indexOf(a.chave) + 1) || 99) - ((ordem.indexOf(b.chave) + 1) || 99) || a.chave.localeCompare(b.chave));
  USO_SAT = await json("data/avaliacoes/satelites.json").catch(() => ({}));
}

function cabecalho() {
  const casa = CASA
    ? `<span class="pilula casa" title="Projeção da casa vigente">Casa <b>${esc(CASA.rodada)}</b> · ${esc(CASA.autor)}</span>`
    : `<span class="pilula">Sem projeção da casa</span>`;
  $("#meta").innerHTML = `<span class="pilula">Vintage <b>${esc(E.vintage)}</b></span>
    <span class="pilula">Dados até <b>${qlab(E.ultimo_trimestre)}</b></span>
    <span class="pilula opc">Atualizada ${dataBr(E.gerado_em)}</span>${casa}`;
  const falhas = Object.entries(E.fontes).filter(([, v]) => /indisponível|cópia local|falhou/i.test(v));
  if (falhas.length) {
    $("#avisos").innerHTML = `<div class="alerta aviso"><h4>${falhas.length} fonte(s) não vieram atualizadas nesta vintage</h4>
      <p>${falhas.map(([k, v]) => `<b>${esc(k)}</b>: ${esc(v)}`).join(" · ")}. Detalhes em <a href="#metodo">Método e fontes</a>.</p></div>`;
  }
}

// =================================================================== abas
const ABAS = ["visao", "montar", "satelites", "rodadas", "metodo"];
function ligarAbas() {
  $$(".abas button").forEach((b) => b.addEventListener("click", () => {
    history.replaceState(null, "", "#" + b.dataset.aba);
    irPara(b.dataset.aba);
  }));
  $(".abas").addEventListener("keydown", (ev) => {
    if (!["ArrowLeft", "ArrowRight"].includes(ev.key)) return;
    const bs = $$(".abas button");
    const i = bs.indexOf(document.activeElement);
    if (i < 0) return;
    const j = (i + (ev.key === "ArrowRight" ? 1 : -1) + bs.length) % bs.length;
    bs[j].focus(); bs[j].click();
  });
  window.addEventListener("hashchange", () => irPara(location.hash.slice(1)));
}

function irPara(alvo, rolar = true) {
  let aba = alvo, el = null;
  if (!ABAS.includes(alvo)) {
    el = alvo ? document.getElementById(alvo) : null;
    aba = el?.closest(".aba")?.id || "visao";
  }
  $$(".abas button").forEach((b) => {
    const at = b.dataset.aba === aba;
    b.setAttribute("aria-selected", at);
    b.tabIndex = at ? 0 : -1;
  });
  $$(".aba").forEach((a) => a.classList.toggle("ativa", a.id === aba));
  Object.values(charts).forEach((c) => c.resize());
  if (aba === "rodadas" && !$("#detalhe-rodada").dataset.aberta && INDICE.casa) abrirRodada(INDICE.casa, false);
  if (el && rolar) el.scrollIntoView({ behavior: "smooth", block: "start" });
  else if (rolar) window.scrollTo({ top: 0 });
}

// ================================================================ gráficos
const pluginProjecao = {
  id: "projecao",
  beforeDatasetsDraw(ch, _a, o) {
    if (o?.inicio == null) return;
    const { ctx, chartArea: a, scales: { x } } = ch;
    const x0 = x.getPixelForValue(o.inicio);
    if (!(x0 < a.right)) return;
    ctx.save();
    ctx.fillStyle = o.fundo;
    ctx.fillRect(x0, a.top, a.right - x0, a.bottom - a.top);
    ctx.strokeStyle = o.linha; ctx.lineWidth = 1; ctx.setLineDash([3, 3]);
    ctx.beginPath(); ctx.moveTo(x0, a.top); ctx.lineTo(x0, a.bottom); ctx.stroke();
    ctx.fillStyle = o.texto; ctx.font = `10px ${Chart.defaults.font.family}`; ctx.textAlign = "right";
    ctx.fillText("projeção", a.right - 4, a.top + 11);
    ctx.restore();
  },
};

// Faixas de incerteza (qpm/leque.py) de uma trajetória em qualquer vintage:
// larguras da vintage atual (unidades do modelo), centradas na trajetória dada.
function faixasDe(serie, trimestres) {
  const dpBase = E.leque_base?.bandas;
  if (!dpBase || !serie) return null;
  const out = {};
  for (const v of Object.keys(dpBase)) {
    if (!serie[v]) continue;
    const d = {};
    for (const n of [70, 90]) {
      const z = NIVEIS[n];
      const lado = (sg) => trimestres.map((q, i) => {
        const k = E.trimestres_proj.indexOf(q), x = serie[v][i];
        if (k < 0 || !ok(x)) return null;
        return exibir(E, v, paraModelo(E, v, x) + sg * z * dpBase[v].dp[k]);
      });
      d[n] = { inferior: lado(-1), superior: lado(1) };
    }
    out[v] = d;
  }
  return out;
}

function eixo() {
  const i0 = Math.max(0, E.trimestres_hist.indexOf(prefs.horizonte));
  const hist = E.trimestres_hist.slice(i0);
  return { i0, rotulos: hist.concat(E.trimestres_proj), nh: hist.length };
}

// Linha de projeção ligada ao último ponto do histórico
const serieProj = (rotulos, nh, histUlt, mapa) => rotulos.map((q, i) => (i === nh - 1 ? histUlt : i < nh ? null : mapa[q] ?? null));

// faixa: {bandas, trimestres, cor} ou null
function desenhar(alvo, extras, faixa = null) {
  if (!window.Chart) { $(alvo).innerHTML = "<p class='vazio'>Biblioteca de gráficos indisponível.</p>"; return; }
  const C = cores();
  const { i0, rotulos, nh } = eixo();
  const anos = new Set(rotulos.map(anoDe)).size;
  const passo = anos > 14 ? 4 : anos > 8 ? 2 : 1;
  const box = $(alvo);
  for (const g of GRAFS) {
    const id = `${alvo.slice(1)}-${g.v}`;
    const hist = E.hist[g.v].slice(i0);
    const ds = [{ label: "histórico", data: hist.concat(E.trimestres_proj.map(() => null)), borderColor: C.hist, borderWidth: 1.6, leg: "" }];
    for (const [rv, rt, rc, estilo] of g.refs || []) {
      if (!E.hist[rv]) continue;
      ds.push({ label: rt, data: E.hist[rv].slice(i0).concat(E.base[rv]), borderColor: C[rc], borderWidth: rc === "ref" ? 1.1 : 1.2,
        borderDash: estilo === "pontilhado" ? [2, 3] : undefined, leg: estilo });
    }
    const fx = prefs.leque && faixa?.bandas?.[g.v];
    if (fx) {
      for (const [n, alfa] of [[90, "1f"], [70, "3d"]]) {
        const mp = (lado) => Object.fromEntries(faixa.trimestres.map((q, i) => [q, fx[n][lado][i]]));
        ds.push({ label: `faixa ${n}%`, data: serieProj(rotulos, nh, hist[nh - 1], mp("inferior")), borderWidth: 0, pointRadius: 0, fill: false, faixa: true });
        ds.push({ label: `faixa ${n}% `, data: serieProj(rotulos, nh, hist[nh - 1], mp("superior")), borderWidth: 0, pointRadius: 0,
          fill: "-1", backgroundColor: C[faixa.cor] + alfa, faixa: true });
      }
    }
    const baseMap = Object.fromEntries(E.trimestres_proj.map((q, i) => [q, E.base[g.v][i]]));
    ds.push({ label: "base do modelo", data: serieProj(rotulos, nh, hist[nh - 1], baseMap), borderColor: C.base, borderWidth: 1.6, borderDash: [5, 4], leg: "tracejado" });
    for (const x of extras) {
      if (!x.serie?.[g.v]) continue;
      const mp = Object.fromEntries(x.trimestres.map((q, i) => [q, x.serie[g.v][i]]));
      const d = { label: x.rotulo, data: serieProj(rotulos, nh, hist[nh - 1], mp), borderColor: C[x.cor], borderWidth: x.fino ? 1.4 : 2.2, leg: "" };
      const marcas = x.marcas?.[g.v];
      if (marcas?.length) {
        d.pointRadius = rotulos.map((q) => (marcas.includes(q) ? 3.5 : 0));
        d.pointBackgroundColor = C[x.cor];
      }
      ds.push(d);
    }
    const leg = ds.filter((d) => !d.faixa).map((d) => `<span><i class="${d.leg}" style="border-color:${d.borderColor}"></i>${esc(d.label)}</span>`).join("")
      + (fx ? `<span><i class="faixa" style="background:${C[faixa.cor]}3d"></i>faixas de 70% e 90%</span>` : "");
    const plug = { inicio: nh - 1, fundo: C.fundo2, linha: C.linha, texto: C.sutil };
    if (charts[id]) {
      const c = charts[id];
      c.data.labels = rotulos; c.data.datasets = ds;
      c.options.plugins.projecao = plug;
      c.options.scales.x.ticks.callback = tickAno(rotulos, passo);
      c.update("none");
      $(`#${id}-leg`).innerHTML = leg;
      continue;
    }
    const div = document.createElement("figure");
    div.className = "graf";
    div.style.margin = "0";
    div.innerHTML = `<h4>${esc(g.t)} <span class="sutil">· ${esc(g.u)}</span></h4><div class="leg" id="${id}-leg">${leg}</div>
      <div class="area"><canvas id="${id}" role="img" aria-label="${esc(g.t)}: histórico e projeção"></canvas></div>`;
    box.appendChild(div);
    charts[id] = new Chart($("canvas", div), {
      type: "line",
      data: { labels: rotulos, datasets: ds },
      options: {
        animation: false, maintainAspectRatio: false, spanGaps: false,
        elements: { point: { radius: 0, hitRadius: 6, hoverRadius: 3 }, line: { tension: 0 } },
        interaction: { mode: "index", intersect: false },
        plugins: {
          legend: { display: false },
          projecao: plug,
          tooltip: {
            filter: (c) => c.parsed.y != null && !c.dataset.faixa && !(c.dataset.label !== "histórico" && c.dataIndex === nh - 1),
            callbacks: { title: (it) => qlab(it[0]?.label), label: (c) => `${c.dataset.label}: ${fmt(c.parsed.y, g.v === "S" ? 2 : 1)}` },
          },
        },
        scales: {
          x: { ticks: { autoSkip: false, maxRotation: 0, callback: tickAno(rotulos, passo) }, grid: { display: false } },
          y: { ticks: { maxTicksLimit: 6 }, grid: { color: (c) => (c.tick.value === 0 ? C.linha : C.grade) }, border: { display: false } },
        },
      },
    });
  }
}
function tickAno(rotulos, passo) {
  return (_v, i) => { const q = rotulos[i]; return q && q.endsWith("Q1") && anoDe(q) % passo === 0 ? String(anoDe(q)) : ""; };
}

function ligarLeque() {
  $$("[data-leque]").forEach((el) => {
    el.checked = prefs.leque;
    el.onchange = () => { prefs.leque = el.checked; salvarPrefs(); $$("[data-leque]").forEach((o) => (o.checked = prefs.leque)); graficosVisao(); graficosMontar(); };
  });
}

function ligarHorizonte() {
  $$("[data-horizonte]").forEach((el) => seletor(el, HORIZONTES, prefs.horizonte, (v) => {
    prefs.horizonte = v; salvarPrefs();
    $$("[data-horizonte]").forEach((o) => $$("button", o).forEach((b) => b.setAttribute("aria-checked", b.dataset.v === v)));
    graficosVisao(); graficosMontar();
  }));
}

// ============================================================ tabela anual
// comps: [{rotulo, linhas, tipo: "valor" | "dif"}]: linhas menores abaixo do valor principal
function tabelaAnual(linhas, { anoMin, comps = [], modoDif = false, anoMax = Infinity, colunas = cols() }) {
  const uh = ultHist();
  const cm = comps.map((c) => ({ ...c, m: porAno(c.linhas) }));
  const COLS = colunas;
  let h = `<table><thead><tr><th>Ano</th>${COLS.map((c) => `<th>${c[1]}</th>`).join("")}</tr></thead><tbody>`;
  for (const l of linhas.filter((l) => l.ano >= anoMin && l.ano <= anoMax)) {
    const proj = l.ano > uh;
    h += `<tr class="${proj ? "" : "realizado"}"><td>${l.ano}</td>`;
    for (const [k, , d] of COLS) {
      let cel;
      if (modoDif) {
        const v = l[k];
        cel = ok(v) && Math.abs(v) >= 0.5 * 10 ** -d ? `<span class="${v > 0 ? "num-mais" : "num-menos"}">${sinal(v, d)}</span>` : `<span class="sutil">${ok(v) ? "0" : "–"}</span>`;
      } else {
        cel = fmt(l[k], d);
        if (proj) for (const c of cm) {
          const o = c.m[l.ano]?.[k];
          if (!ok(o) || !ok(l[k])) continue;
          if (c.tipo === "valor") cel += `<span class="dif">${esc(c.rotulo)} ${fmt(o, d)}</span>`;
          else {
            const df = l[k] - o;
            if (Math.abs(df) >= 0.5 * 10 ** -d) cel += `<span class="dif">${esc(c.rotulo)} ${sinal(df, d)}</span>`;
          }
        }
      }
      h += `<td class="${proj ? "proj" : ""}">${cel}</td>`;
    }
    h += "</tr>";
  }
  return h + "</tbody></table>";
}

// Ano a ano da casa: realizado da vintage atual, projeção da rodada
function linhasCasa() {
  const uh = ultHist();
  const c = porAno(anualCasa());
  return anualBase().map((l) => (l.ano > uh && c[l.ano] ? c[l.ano] : l));
}

function seletorDef(el, depois) {
  seletor(el, [["mercado", "Definição do mercado"], ["modelo", "Do modelo"]], prefs.def, (v) => {
    prefs.def = v; salvarPrefs();
    $$("[data-def]").forEach((o) => $$("button", o).forEach((b) => b.setAttribute("aria-checked", b.dataset.v === v)));
    kpis(); alertaRevisao(); tabelaVisao(); if (ultimo) tabelaMontar();
  });
}

// ================================================================== visão
function visao() {
  const uh = ultHist();
  const anosProj = E.anual_base.filter((l) => l.ano > uh).map((l) => l.ano).slice(0, 4);
  if (!anosProj.includes(Number(prefs.ano))) prefs.ano = anosProj[Math.min(1, anosProj.length - 1)];
  seletor($("#sel-ano"), anosProj.map((a) => [String(a), String(a)]), String(prefs.ano), (v) => { prefs.ano = Number(v); salvarPrefs(); kpis(); });

  $("#titulo-visao").textContent = CASA ? "Projeção da casa" : "Base do modelo";
  $("#sub-visao").innerHTML = CASA
    ? `Rodada <b>${esc(CASA.rodada)}</b>, de ${esc(CASA.autor)}, congelada em ${dataBr(CASA.congelado_em, false)} sobre a vintage ${esc(CASA.base_vintage)}. Ao lado, a base do modelo com os dados de hoje${CASA_FOCUS ? ` e o Focus de ${dataBr(CASA_FOCUS.data, false)}` : ""}.`
    : "Ainda não há projeção da casa congelada: os números abaixo são o cenário base do modelo, sem julgamento.";
  $$("[data-def]").forEach((el) => seletorDef(el));
  kpis();
  alertaRevisao();
  mudou();
  parcial();
  ligarHorizonte();
  ligarLeque();
  graficosVisao();
  const modos = CASA ? [["casa", "Casa"], ["base", "Base do modelo"], ["dif", "Base − casa"]] : [["base", "Base do modelo"]];
  if (!modos.some(([m]) => m === prefs.tabela)) prefs.tabela = modos[0][0];
  seletor($("#sel-tabela"), modos, prefs.tabela, (v) => { prefs.tabela = v; salvarPrefs(); tabelaVisao(); });
  tabelaVisao();
  tabelaJusante();
}

function kpis() {
  const a = Number(prefs.ano);
  const base = porAno(anualBase())[a] || {};
  const casa = CASA ? porAno(anualCasa())[a] || {} : null;
  const foc = porAno(focusLinhas(CASA_FOCUS))[a] || null;
  const dps = porAno((CASA ? CASA.leque?.anual_dp : null) || E.leque_base?.anual_dp)[a] || {};
  const z70 = NIVEIS[70];
  $("#kpis").innerHTML = (KPIS_DEF[prefs.def] || KPIS_DEF.mercado).map(({ k, t, u, d, nota }) => {
    const prin = casa ? casa[k] : base[k];
    const linhas = [];
    if (casa) linhas.push(["casa", "Casa", casa[k], null]);
    linhas.push(["base", casa ? "Base hoje" : "Base", base[k], casa ? base[k] - casa[k] : null]);
    if (foc && ok(foc[k])) linhas.push(["focus", "Focus", foc[k], casa ? foc[k] - casa[k] : null]);
    return `<div class="kpi"><div class="rot"><span><b>${t}</b> ${a}</span><span>${nota}</span></div>
      <div class="valor">${fmt(prin, d)}<small>${u === "%" ? "%" : " " + u}</small></div>
      ${ok(dps[k]) && ok(prin) && dps[k] > 0 ? `<div class="faixa-kpi" title="Faixa de 70% do modelo: incerteza do estado atual e dos choques futuros">70%: ${fmt(prin - z70 * dps[k], d)} a ${fmt(prin + z70 * dps[k], d)}</div>` : ""}
      <div class="linhas">${linhas.map(([c, r, v, df]) => `<span><i class="pt ${c}"></i>${r}</span><span>${fmt(v, d)}</span><span>${ok(df) ? `<span class="delta">${sinal(df, d)}</span>` : ""}</span>`).join("")}</div></div>`;
  }).join("");
}

function alertaRevisao() {
  const box = $("#alerta-revisao");
  if (!CASA) {
    box.innerHTML = `<div class="alerta aviso"><h4>Nenhuma projeção da casa congelada</h4><p>Monte a primeira rodada a partir da base do modelo e das sugestões dos satélites.</p>
      <div class="botoes"><a class="botao" href="#montar">Montar a projeção</a></div></div>`;
    return;
  }
  const uh = ultHist();
  const b = porAno(anualBase()), c = porAno(anualCasa());
  const nomes = { ipca: "IPCA", pib: "PIB", selic_4t: "Selic 4º tri", cambio_4t: "câmbio 4º tri", selic_fim: "Selic fim do ano", cambio_dez: "câmbio de dezembro" };
  const chaves = prefs.def === "modelo" ? ["ipca", "pib", "selic_4t", "cambio_4t"] : ["ipca", "pib", "selic_fim", "cambio_dez"];
  const desvios = [];
  for (let a = uh + 1; a <= uh + 3; a++) for (const k of chaves) {
    const lim = LIMITE_REVISAO[k], dc = k.startsWith("cambio") ? 2 : 1;
    const df = b[a]?.[k] - c[a]?.[k];
    if (ok(df) && Math.abs(df) >= lim) desvios.push(`${nomes[k]} ${a}: base ${fmt(b[a][k], dc)} contra casa ${fmt(c[a][k], dc)} (${sinal(df, dc)})`);
  }
  const vs = INDICE.vintages || [];
  const novas = Math.max(0, vs.length - 1 - vs.indexOf(CASA.base_vintage));
  const desde = novas ? `${novas} vintage(s) nova(s) desde a base da casa (${esc(CASA.base_vintage)}).` : "A casa já usa a vintage mais recente.";
  box.innerHTML = desvios.length
    ? `<div class="alerta aviso"><h4>A base do modelo se afastou da projeção da casa</h4><p>${desde} Com os dados de hoje, sem julgamento:</p>
        <ul>${desvios.slice(0, 6).map((d) => `<li>${d}</li>`).join("")}</ul>
        <div class="botoes"><button type="button" id="revisar">Revisar a partir da casa</button><span class="nota" style="margin:0">Limites: IPCA e PIB 0,3 p.p.; Selic 0,5 p.p.; câmbio R$ 0,15.</span></div></div>`
    : `<div class="alerta ok"><p><b>Casa e base do modelo próximas.</b> ${desde} Nenhuma diferença acima dos limites de revisão nos próximos três anos.</p></div>`;
  $("#revisar")?.addEventListener("click", () => { carregarTunesDe(CASA, "casa vigente"); history.replaceState(null, "", "#montar"); irPara("montar"); });
}

function mudou() {
  const m = E.mudancas;
  const box = $("#mudou .corpo");
  if (!m) { box.innerHTML = "<p class='vazio'>Primeira vintage: nada para comparar.</p>"; return; }
  const rot = { L_GDP_GAP: "Hiato do produto", RR_BAR: "Juro neutro", L_Z_GAP: "Hiato do câmbio real", DLA_GDP_BAR: "Crescimento potencial" };
  let h = `<p class="nota" style="margin-top:0">Contra a vintage ${esc(m.vintage_anterior)}. ${m.trimestres_novos?.length ? `<span class="selo casa">novo: ${m.trimestres_novos.map(qlab).join(", ")}</span>` : "Sem trimestre novo: mudaram dados revisados ou parciais."}</p>`;
  const est = Object.entries(m.ultimo_trimestre || {});
  const relev = est.filter(([, d]) => Math.abs(d.revisao) >= 0.005);
  if (est.length) {
    h += `<div class="rolagem"><table><thead><tr><th>Estimativa em ${qlab(est[0][1].trimestre)}</th><th>Agora</th><th>Antes</th><th>Revisão</th></tr></thead><tbody>${
      est.map(([v, d]) => `<tr><td>${rot[v] || v}</td><td>${fmt(d.novo)}</td><td class="sutil">${fmt(d.anterior)}</td><td>${Math.abs(d.revisao) >= 0.005 ? `<b>${sinal(d.revisao)}</b>` : "<span class='sutil'>0</span>"}</td></tr>`).join("")}</tbody></table></div>`;
    if (!relev.length) h += "<p class='nota'>Nenhuma revisão relevante nas estimativas do último trimestre.</p>";
  }
  const uh = ultHist();
  const anuais = (m.anual || []).filter((a) => a.ano > uh).map((a) => [a.ano, [["ipca", "IPCA", 1], ["pib", "PIB", 1], ["selic_4t", "Selic", 1], ["cambio_4t", "câmbio", 2]]
    .filter(([k, , d]) => ok(a[k]) && Math.abs(a[k]) >= 0.5 * 10 ** -d).map(([k, r, d]) => `${r} ${sinal(a[k], d)}`)]).filter(([, p]) => p.length);
  h += anuais.length
    ? `<p class="nota"><b>Base do modelo:</b> ${anuais.map(([a, p]) => `${a}: ${p.join(", ")}`).join(" · ")}</p>`
    : "<p class='nota'>A projeção anual da base não mudou de forma relevante.</p>";
  box.innerHTML = h;
}

function parcial() {
  const p = E.parcial;
  const box = $("#parcial .corpo");
  if (!p?.series || !Object.keys(p.series).length) { box.innerHTML = "<p class='vazio'>Nenhum mês do trimestre corrente divulgado ainda.</p>"; return; }
  const linhas = Object.values(p.series).map((s) => {
    const val = ok(s.valor) ? `<b>${fmt(s.valor, s.rotulo.includes("R$") ? 3 : 2)}</b> <span class="sutil">média de ${s.meses.join(", ")}</span>`
      : s.valores.map((v, i) => `<b>${fmt(v)}</b> <span class="sutil">${s.meses[i]}</span>`).join(" · ");
    return `<tr><td>${esc(s.rotulo)}</td><td style="text-align:left;white-space:normal">${val}</td></tr>`;
  }).join("");
  const naBase = E.borda?.trimestres?.includes(p.trimestre)
    ? " Selic, câmbio e expectativas do Focus deles já entram na base do modelo (borda irregular, ADR 0043); o IPCA mensal fica para os tunes e os satélites."
    : "";
  box.innerHTML = `<p class="nota" style="margin-top:0">Meses de ${qlab(p.trimestre)} já divulgados, para apoiar os tunes do trimestre.${naBase}</p><div class="rolagem"><table>${linhas}</table></div>`;
}

function faixaVisao() {
  if (CASA) {
    const b = CASA.leque?.bandas || faixasDe(CASA.projecao, CASA.trimestres_proj);
    return b ? { bandas: b, trimestres: CASA.trimestres_proj, cor: "casa" } : null;
  }
  return E.leque_base ? { bandas: E.leque_base.bandas, trimestres: E.trimestres_proj, cor: "base" } : null;
}

function graficosVisao() {
  desenhar("#graf-visao", CASA ? [{ rotulo: "casa", cor: "casa", serie: CASA.projecao, trimestres: CASA.trimestres_proj }] : [], faixaVisao());
  historia("#hist-visao", decVisao());
}

// ======================================================= história (choques)
const DEC_VARS = { D4L_CPI: "IPCA 12 meses", D4L_CPIX: "Núcleo 12 meses", RS: "Selic", RR_GAP: "Hiato do juro real",
  L_GDP_GAP: "Hiato do produto", L_Z_GAP: "Hiato do câmbio real", D4L_GDP: "PIB, 4 trimestres" };
const COR_GRUPO = ["#4e79a7", "#f28e2b", "#e15759", "#76b7b2", "#59a14f", "#edc948", "#b07aa1", "#ff9da7", "#9c755f"];

function decVisao() {
  if (!E.decomposicao) return null;
  if (CASA) {
    let proj = CASA.decomposicao;
    if (!proj && CASA.trimestres_proj.join() === E.trimestres_proj.join()) {
      try { const pr = projetar(E, CASA.tunes || []); proj = decompor(E, pr.E, pr.EA); } catch { proj = null; }
    }
    if (proj) return { hist: E.decomposicao, proj, trimestres: CASA.trimestres_proj, rotulo: "casa" };
  }
  return { hist: E.decomposicao, proj: E.decomposicao_base, trimestres: E.trimestres_proj, rotulo: "base" };
}

function historia(alvo, d) {
  const box = $(alvo);
  if (!box) return;
  box.hidden = !d;
  if (!d || !window.Chart) return;
  const id = `${alvo.slice(1)}-canvas`;
  if (!box.dataset.ligado) {
    box.dataset.ligado = "1";
    const sel = $("[data-dec-var]", box);
    sel.innerHTML = Object.entries(DEC_VARS).filter(([v]) => d.hist.variaveis.includes(v)).map(([v, t]) => `<option value="${v}">${esc(t)}</option>`).join("");
    sel.addEventListener("change", () => { prefs.decVar = sel.value; salvarPrefs(); graficosVisao(); graficosMontar(); });
  }
  const sel = $("[data-dec-var]", box);
  if (!d.hist.variaveis.includes(prefs.decVar)) prefs.decVar = d.hist.variaveis[0];
  sel.value = prefs.decVar;
  seletor($("[data-dec-modo]", box), [["contrib", "Contribuições"], ["tunes", `${d.rotulo === "base" ? "Casa" : d.rotulo[0].toUpperCase() + d.rotulo.slice(1)} − base`]], prefs.decModo,
    (m) => { prefs.decModo = m; salvarPrefs(); graficosVisao(); graficosMontar(); });
  const v = prefs.decVar, grupos = d.hist.grupos, modo = d.rotulo === "base" ? "contrib" : prefs.decModo;
  $$("[data-dec-modo] button", box).forEach((b) => { b.disabled = d.rotulo === "base" && b.dataset.v === "tunes"; });
  let rotulos, valores, nh;
  if (modo === "tunes") {
    rotulos = d.trimestres; nh = 0;
    valores = Object.fromEntries(grupos.map((g) => [g, d.proj.tunes[v][g]]));
  } else {
    const i0 = Math.max(0, d.hist.trimestres.indexOf(prefs.horizonte));
    const th = d.hist.trimestres.slice(i0);
    rotulos = th.concat(d.trimestres); nh = th.length;
    valores = Object.fromEntries(grupos.map((g) => [g, d.hist.contrib[v][g].slice(i0).concat(d.proj.contrib[v][g])]));
  }
  const visiveis = grupos.filter((g) => valores[g].some((x) => Math.abs(x) >= 0.01));
  const total = rotulos.map((_, i) => grupos.reduce((s_, g) => s_ + (valores[g][i] || 0), 0));
  const C = cores();
  const ds = visiveis.map((g) => ({ type: "bar", label: g, data: valores[g], backgroundColor: COR_GRUPO[grupos.indexOf(g) % COR_GRUPO.length], stack: "c", order: 2 }));
  ds.push({ type: "line", label: modo === "tunes" ? `${d.rotulo} − base` : "desvio total", data: total, borderColor: C.hist, borderWidth: 1.8, pointRadius: 0, order: 1 });
  $(".sub-hist", box).innerHTML = modo === "tunes"
    ? `Quanto os tunes da ${esc(d.rotulo)} afastam ${esc(DEC_VARS[v])} da base do modelo, por grupo de choques. Unidades do modelo (≈ p.p.).`
    : `${esc(DEC_VARS[v])}: desvio em relação ao equilíbrio do modelo (condições iniciais e constante), por grupo de choques; no histórico, os choques estimados pelo filtro; na projeção, ${d.rotulo === "base" ? "só a propagação deles" : `eles mais os tunes da ${esc(d.rotulo)}`}. Unidades do modelo (≈ p.p.).`;
  $(".leg", box).innerHTML = ds.map((x) => `<span><i class="${x.type === "bar" ? "faixa" : ""}" style="${x.type === "bar" ? `background:${x.backgroundColor}` : `border-color:${x.borderColor}`}"></i>${esc(x.label)}</span>`).join("");
  const anos = new Set(rotulos.map(anoDe)).size;
  const passo = anos > 14 ? 4 : anos > 8 ? 2 : 1;
  const plug = { inicio: nh - 1, fundo: C.fundo2, linha: C.linha, texto: C.sutil };
  if (charts[id]) charts[id].destroy();
  charts[id] = new Chart(document.getElementById(id), {
    type: "bar", data: { labels: rotulos, datasets: ds },
    options: {
      animation: false, maintainAspectRatio: false, interaction: { mode: "index", intersect: false },
      plugins: {
        legend: { display: false }, projecao: nh > 0 ? plug : {},
        tooltip: { itemSort: (a, b) => Math.abs(b.parsed.y) - Math.abs(a.parsed.y),
          filter: (c) => c.dataset.type === "line" || Math.abs(c.parsed.y) >= 0.01,
          callbacks: { title: (it) => qlab(it[0]?.label), label: (c) => `${c.dataset.label}: ${sinal(c.parsed.y, 2)}` } },
      },
      scales: {
        x: { stacked: true, ticks: { autoSkip: false, maxRotation: 0, callback: modo === "tunes" ? undefined : tickAno(rotulos, passo) }, grid: { display: false } },
        y: { stacked: true, ticks: { maxTicksLimit: 6 }, grid: { color: (c) => (c.tick.value === 0 ? C.linha : C.grade) }, border: { display: false } },
      },
    },
  });
  if (modo === "tunes") charts[id].options.scales.x.ticks.callback = (_v, i) => qlab(rotulos[i]);
  charts[id].update("none");
}

// Blocos a jusante (blocos/): PIB nominal e desemprego, casa e base
function tabelaJusante() {
  const box = $("#jusante");
  const jb = E.jusante_base, jc = CASA?.jusante;
  box.hidden = !jb && !jc;
  if (box.hidden) return;
  const pn = porAno((jc || jb).pib_nominal), pnb = porAno(jb?.pib_nominal);
  const tr = porAno((jc || jb).trabalho?.anual), trb = porAno(jb?.trabalho?.anual);
  const anos = [...new Set([...Object.keys(pn), ...Object.keys(tr)].map(Number))].sort().slice(0, 4);
  const cols = [["PIB nominal (R$ tri)", pn, pnb, "pib_nominal", 2, 1e-3], ["PIB nominal (%)", pn, pnb, "nominal", 1, 1], ["Deflator (%)", pn, pnb, "deflator", 1, 1],
    ["Desemprego médio (%)", tr, trb, "media", 1, 1], ["Desemprego 4º tri (%)", tr, trb, "t4", 1, 1]];
  const cel = (m, a, k, d, f) => (ok(m[a]?.[k]) ? fmt(m[a][k] * f, d) : "–");
  $("#tabela-jusante").innerHTML = `<table><thead><tr><th>Ano</th>${cols.map((c) => `<th>${c[0]}</th>`).join("")}</tr></thead><tbody>${
    anos.map((a) => `<tr><td>${a}</td>${cols.map(([, m, mb, k, d, f]) => `<td>${cel(m, a, k, d, f)}${jc && jb ? `<span class="dif">base ${cel(mb, a, k, d, f)}</span>` : ""}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
  const tabBloco = (alvo, chave, colsB) => {
    const mc = porAno((jc || jb)?.[chave]?.anual), mb = porAno(jb?.[chave]?.anual);
    const as = Object.keys(mc).map(Number).sort().slice(0, 4);
    $(alvo).innerHTML = as.length ? `<table><thead><tr><th>Ano</th>${colsB.map((c) => `<th>${c[1]}</th>`).join("")}</tr></thead><tbody>${
      as.map((a) => `<tr><td>${a}</td>${colsB.map(([k]) => `<td>${cel(mc, a, k, k === "meta_gc" ? 2 : 1, 1)}${jc && jb ? `<span class="dif">base ${cel(mb, a, k, k === "meta_gc" ? 2 : 1, 1)}</span>` : ""}</td>`).join("")}</tr>`).join("")}</tbody></table>`
      : "<p class='vazio'>Sem dados nesta vintage.</p>";
  };
  tabBloco("#tabela-grupos", "inflacao_grupos", [["alim", "Alimentação no domicílio"], ["ind", "Industriais"], ["serv", "Serviços"], ["adm", "Administrados"], ["livres", "Livres"]]);
  tabBloco("#tabela-demanda", "demanda_oferta", [["consumo", "Consumo das famílias"], ["governo", "Consumo do governo"], ["fbcf", "Investimento"],
    ["exportacoes", "Exportações"], ["importacoes", "Importações"], ["agro", "Agropecuária"], ["industria", "Indústria"], ["servicos", "Serviços"]]);
  tabBloco("#tabela-fiscal", "contas_fiscais", [["primario", "Primário"], ["meta_gc", "Meta do governo central"], ["juros", "Juros nominais"],
    ["nominal", "Resultado nominal"], ["divida", "Dívida bruta"], ["primario_rs", "Primário (R$ bi)"]]);
  tabBloco("#tabela-externas", "contas_externas", [["bc", "Balança de bens"], ["tc", "Transações correntes"], ["idp", "Investimento direto"],
    ["nfe", "Necessidade de financiamento"], ["tc_usd", "Transações correntes (US$ bi)"]]);
  tabBloco("#tabela-juros", "juros_mercado", [["pre_1a", "Prefixado 1 ano"], ["pre_2a", "Prefixado 2 anos"], ["pre_5a", "Prefixado 5 anos"]]);
  tabBloco("#tabela-energia", "energia", [["diesel", "Demanda de diesel"], ["otto", "Demanda do ciclo Otto"], ["carga", "Carga de energia"],
    ["gasolina_ipca", "Gasolina no IPCA"], ["diesel_ipca", "Diesel no IPCA"]]);
  // Cenários para clientes (blocos/cenarios.toml), só na casa congelada
  const cen = CASA?.cenarios || {};
  $("#cenarios-clientes").innerHTML = Object.values(cen).map((c) => `<div class="sat-sub">Cenário para clientes: ${esc(c.nome)} <span class="sutil">${esc(c.descricao)}</span></div>
    <div class="rolagem"><table><thead><tr><th></th><th>Unidade</th>${c.anos.map((a) => `<th>${a}</th>`).join("")}</tr></thead><tbody>${
      c.linhas.map((l) => `<tr><td>${esc(l.rotulo)}</td><td>${esc(l.unidade)}</td>${l.valores.map((v) => `<td>${ok(v) ? fmt(v, l.decimais) : "–"}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`).join("");
  const ins = E.jusante_insumos || {};
  const spread = ins.pib_nominal ? `deflator = IPCA médio do ano + ${fmt(ins.pib_nominal.spread, 2)} p.p. (mediana ${ins.pib_nominal.janela.join("–")} da diferença entre deflator e IPCA médio), a partir do PIB nominal de ${ins.pib_nominal.ultimo_ano} (IBGE, via SGS)` : "";
  const sat = ins.trabalho?.satelite && Object.keys(ins.trabalho.satelite).length
    ? `satélite de trabalho (edição ${ins.trabalho.satelite_edicao}) em ${Object.keys(ins.trabalho.satelite).map(qlab).join(" e ")}, depois `
    : "";
  const okun = ins.trabalho ? `desemprego pelo ${sat}lei de Okun do modelo sobre o hiato ${jc ? "da casa" : "da base"}, a partir do último dado (${qlab(ins.trabalho.ultimo)}: ${fmt(ins.trabalho.unr.at(-1), 1)}%)` : "";
  const grupos = ins.inflacao_grupos ? "grupos do IPCA pela divisão do núcleo e do não-núcleo do modelo, com as diferenças entre grupos voltando à média histórica" : "";
  const demanda = ins.demanda_oferta ? `componentes do PIB por elasticidades ao PIB, ao câmbio real e ao hiato dos EUA (não somam o PIB)${ins.demanda_oferta.safra ? `, com a agropecuária de ${Object.keys(ins.demanda_oferta.safra.va).map(qlab).join(" e ")} pelo satélite de safra (edição ${ins.demanda_oferta.safra.edicao})` : ""}` : "";
  const juros = ins.juros_mercado ? `prefixados = Selic média projetada no prazo + prêmio de prazo do satélite de curva (${ins.juros_mercado.mes}), voltando à média histórica` : "";
  const externas = ins.contas_externas ? `contas externas com as razões ao PIB em dólares de ${qlab(ins.contas_externas.ultimo)} paradas, câmbio e PIB nominal da projeção` : "";
  const fiscal = ins.contas_fiscais ? `primário e dívida do modelo; juros nominais = ${fmt(ins.contas_fiscais.k, 2)} × dívida média × Selic média (razão média ${ins.contas_fiscais.janela.map(qlab).join("–")})` : "";
  const energia = ins.energia ? `demanda de diesel, ciclo Otto e carga de energia pelas elasticidades ao PIB${ins.energia.precos_edicao ? `, preços de combustíveis do satélite (IPCA de ${ins.energia.precos_edicao})` : ""}` : "";
  $("#nota-jusante").textContent = `${jc ? "Projeção da casa, com a base do modelo abaixo." : "Base do modelo."} Blocos a jusante, que não voltam para o modelo: ${[spread, okun, grupos, demanda, fiscal, juros, externas, energia].filter(Boolean).join("; ")}.`;
}

function tabelaVisao() {
  const anoMin = ultHist() - 1;
  const mercado = prefs.def !== "modelo";
  let h, nota;
  if (prefs.tabela === "casa" && CASA) {
    const comps = [{ rotulo: "base", linhas: anualBase(), tipo: "valor" }];
    if (CASA_FOCUS && mercado) comps.push({ rotulo: "Focus", linhas: focusLinhas(CASA_FOCUS), tipo: "valor" });
    h = tabelaAnual(linhasCasa(), { anoMin, comps });
    nota = `Projeção da casa (rodada ${esc(CASA.rodada)}); abaixo, a base do modelo de hoje${CASA_FOCUS && mercado ? " e o Focus do congelamento" : ""}.`;
  } else if (prefs.tabela === "dif" && CASA) {
    const c = porAno(anualCasa());
    const uh = ultHist();
    const dif = anualBase().filter((l) => l.ano > uh && c[l.ano]).map((l) => Object.fromEntries([["ano", l.ano], ...cols().map(([k]) => [k, ok(l[k]) && ok(c[l.ano][k]) ? l[k] - c[l.ano][k] : null])]));
    h = tabelaAnual(dif, { anoMin, modoDif: true });
    nota = "Base do modelo de hoje menos a projeção da casa: positivo = a base está acima da casa.";
  } else {
    h = tabelaAnual(anualBase(), { anoMin, comps: CASA ? [{ rotulo: "vs casa", linhas: anualCasa(), tipo: "dif" }] : [] });
    nota = "Cenário base do modelo, sem julgamento" + (CASA ? "; abaixo, a diferença para a casa." : ".");
  }
  $("#tabela-visao").innerHTML = h;
  $("#nota-tabela-visao").innerHTML = nota + " IPCA: dezembro sobre dezembro (dessazonalizado). PIB: crescimento da média anual. " + (mercado
    ? "Selic: meta no fim do ano; câmbio: média de dezembro (conceitos do Focus), estimados das médias trimestrais do modelo. Médias anuais para referência."
    : "Selic e câmbio: média do 4º tri, como o modelo projeta. O Focus só aparece na definição do mercado.");
}

// ================================================================= montar
function salvarRascunho() {
  const okk = gravarLocal(CHAVE_RASCUNHO, { vintage: E.vintage, tunes, rodada: $("#f-rodada").value, autor: $("#f-autor").value, nota: $("#f-nota").value });
  salvoEm = okk ? new Date() : null;
}

function carregarRascunho() {
  $("#f-rodada").value = E.vintage.slice(0, 7);
  const r = lerLocal(CHAVE_RASCUNHO);
  if (!r) return;
  const antes = (r.tunes || []).length;
  tunes = (r.tunes || []).filter((t) => E.trimestres_proj.includes(t.trimestre) && E.tunaveis[t.var]);
  if (r.autor) $("#f-autor").value = r.autor;
  if (r.nota) $("#f-nota").value = r.nota;
  if (r.rodada && r.vintage === E.vintage) $("#f-rodada").value = r.rodada;
  if (antes > tunes.length) setTimeout(() => toast(`${antes - tunes.length} tune(s) do rascunho ficaram fora do horizonte desta vintage.`), 400);
}

function guardar() {
  historico.push(JSON.stringify(tunes));
  if (historico.length > 60) historico.shift();
}
function desfazer() {
  if (!historico.length) return;
  tunes = JSON.parse(historico.pop());
  recalcular();
  toast("Desfeito.");
}

const acharTune = (v, q) => tunes.find((t) => t.var === v && t.trimestre === q);

// Fixa (ou remove, com valor null) um tune. Tunes no mesmo trimestre e com o
// mesmo choque são substituídos, em vez de travar a conta.
function definirTune(v, q, valor, motivo, origem) {
  const existente = acharTune(v, q);
  if (valor == null) {
    if (!existente) return null;
    tunes = tunes.filter((t) => t !== existente);
    return `Tune removido: ${rotulo(v)} em ${qlab(q)}.`;
  }
  const ch = E.tunaveis[v].choque;
  const rivais = tunes.filter((t) => t.trimestre === q && t.var !== v && E.tunaveis[t.var]?.choque === ch);
  tunes = tunes.filter((t) => !rivais.includes(t));
  if (existente) {
    existente.valor = valor;
    if (motivo != null) existente.motivo = motivo;
    if (origem) existente.origem = origem; else if (motivo == null) delete existente.origem; // editado à mão: julgamento
  } else tunes.push({ var: v, trimestre: q, valor, motivo: motivo || "", ...(origem ? { origem } : {}) });
  return rivais.length ? `${rivais.map((t) => rotulo(t.var)).join(", ")} em ${qlab(q)} saiu: usa o mesmo choque (${NOME_CHOQUE[ch] || ch}).` : null;
}

function carregarTunesDe(rodada, nome) {
  const ok_ = rodada.tunes.filter((t) => E.trimestres_proj.includes(t.trimestre) && E.tunaveis[t.var]);
  const fora = rodada.tunes.length - ok_.length;
  guardar();
  tunes = ok_.map((t) => ({ var: t.var, trimestre: t.trimestre, valor: Number(t.valor), motivo: t.motivo || "", ...(t.origem ? { origem: t.origem } : {}),
    ...(t.antecipado && E.solucao.J ? { antecipado: true } : {}) }));
  recalcular();
  toast(`${ok_.length} tune(s) da ${nome} carregados${fora ? `; ${fora} ficaram fora do horizonte` : ""}.`, { rotulo: "Desfazer", fn: desfazer });
}

function sugerir(v, q) {
  const i = E.trimestres_proj.indexOf(q);
  const s = ultimo?.serie?.[v]?.[i] ?? E.base[v]?.[i];
  const f = 10 ** dec(v);
  return ok(s) ? Math.round(s * f) / f : 0;
}

function recalcular({ salvar = true } = {}) {
  const erros = validar(E, tunes);
  $("#erros").textContent = erros.join("\n");
  if (!erros.length) {
    try { ultimo = calcular(E, tunes); }
    catch (e) { $("#erros").textContent = e.message; }
  }
  if (!ultimo) ultimo = calcular(E, []);
  if (salvar) salvarRascunho();
  renderMontar();
}

function renderMontar() {
  grade();
  listaTunes();
  sugestoes();
  graficosMontar();
  tabelaMontar();
  barraEstado();
  checklist();
}

function choqueTune(t) {
  const p = E.trimestres_proj.indexOf(t.trimestre);
  const ch = E.tunaveis[t.var].choque;
  const j = E.choques.indexOf(ch);
  const v = ultimo?.E?.[p]?.[j];
  return ok(v) ? v / E.desvios_choques[ch] : null;
}

function barraEstado() {
  const n = tunes.length;
  const altos = tunes.filter((t) => Math.abs(choqueTune(t) ?? 0) > 2).length;
  const semMotivo = tunes.filter((t) => !String(t.motivo || "").trim()).length;
  const partes = [`<b>${n}</b> tune${n === 1 ? "" : "s"}`];
  if (altos) partes.push(`<span class="alto">${altos} acima de 2 dp</span>`);
  if (semMotivo) partes.push(`${semMotivo} sem motivo`);
  partes.push(salvoEm ? `rascunho salvo às ${salvoEm.toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" })}` : "rascunho só nesta aba");
  $("#estado-rascunho").innerHTML = partes.map((p) => `<span>${p}</span>`).join("");
  $("#desfazer").disabled = !historico.length;
  const c = $("#cont-tunes");
  c.hidden = !n; c.textContent = n;
}

// ---------------------------------------------------------- grade de tunes
function linhasGrade() {
  const conhecidas = new Set(GRUPOS.flatMap(([, vs]) => vs));
  const outras = Object.keys(E.tunaveis).filter((v) => !conhecidas.has(v));
  const gs = GRUPOS.map(([g, vs]) => [g, vs.filter((v) => E.tunaveis[v])]).concat(outras.length ? [["Outras", outras]] : []);
  if (!prefs.soTunadas) return gs.filter(([, vs]) => vs.length);
  const com = new Set(tunes.map((t) => t.var));
  return gs.map(([g, vs]) => [g, vs.filter((v) => com.has(v))]).filter(([, vs]) => vs.length);
}

function grade() {
  const qs = E.trimestres_proj;
  const conflitos = new Set();
  const porChave = {};
  for (const t of tunes) {
    const k = t.trimestre + "|" + E.tunaveis[t.var]?.choque;
    (porChave[k] = porChave[k] || []).push(t);
  }
  Object.values(porChave).filter((l) => l.length > 1).flat().forEach((t) => conflitos.add(t.var + "|" + t.trimestre));
  const ini = (q) => (q.endsWith("Q1") ? " ano-ini" : "");
  let h = `<thead><tr><th class="rotulo">Variável</th>${qs.map((q) => `<th class="${ini(q)}" scope="col">${qlab(q)}</th>`).join("")}</tr></thead><tbody>`;
  const gs = linhasGrade();
  if (!gs.length) h += `<tr><td class="rotulo" colspan="${qs.length + 1}">Nenhuma linha com tune.</td></tr>`;
  for (const [g, vs] of gs) {
    h += `<tr class="grupo"><td colspan="${qs.length + 1}">${esc(g)}</td></tr>`;
    for (const v of vs) {
      const [nome, unid] = CURTO[v] || [E.tunaveis[v].rotulo, ""];
      h += `<tr><td class="rotulo" title="${esc(E.tunaveis[v].rotulo)} · choque: ${esc(NOME_CHOQUE[E.tunaveis[v].choque] || E.tunaveis[v].choque)}">${esc(nome)}<small>${esc(unid)}</small></td>`;
      qs.forEach((q, i) => {
        const t = acharTune(v, q);
        const sua = ultimo?.serie?.[v]?.[i];
        const base = E.base[v]?.[i];
        const efeito = !t && ok(sua) && ok(base) && Math.abs(sua - base) >= 0.005;
        const cls = ["cel" + ini(q), t ? "tune" : efeito ? "efeito" : "", conflitos.has(v + "|" + q) ? "conflito" : ""].join(" ");
        const val = t ? Number(t.valor) : sua;
        const tit = `${nome} em ${qlab(q)} · base ${fmt(base, 2)}${t ? ` · tune ${fmt(val, dec(v))}` : ""}${efeito ? ` · sua versão ${fmt(sua, 2)}` : ""}`;
        h += `<td class="${cls}" data-v="${v}" data-q="${q}" tabindex="0" title="${esc(tit)}"><span>${fmt(val, 2)}</span></td>`;
      });
      h += "</tr>";
    }
  }
  $("#grade").innerHTML = h + "</tbody>";
}

function abrirEditor(td) {
  if (!td || $("input", td)) return;
  const v = td.dataset.v, q = td.dataset.q;
  const t = acharTune(v, q);
  const inicial = t ? Number(t.valor) : sugerir(v, q);
  const texto0 = String(inicial).replace(".", ",");
  const inp = document.createElement("input");
  inp.inputMode = "decimal"; inp.value = texto0; inp.setAttribute("aria-label", `${rotulo(v)} em ${qlab(q)}`);
  td.innerHTML = ""; td.appendChild(inp); inp.focus(); inp.select();
  let fim = false;
  const fechar = (salvar, mover) => {
    if (fim) return; fim = true;
    const txt = inp.value;
    let msg = null, mudou = false;
    if (salvar && (txt.trim() !== texto0 || (txt.trim() === "" && t))) {
      const n = parseNum(txt);
      if (Number.isNaN(n) || ((v === "S" || v === "L_POIL") && n != null && n <= 0)) { toast("Valor inválido."); grade(); return; }
      if (n == null && !t) { grade(); }
      else { guardar(); msg = definirTune(v, q, n); mudou = true; }
    }
    if (mudou) recalcular(); else grade();
    if (msg) toast(msg, { rotulo: "Desfazer", fn: desfazer });
    if (mover) {
      const qs = E.trimestres_proj;
      let j = qs.indexOf(q) + mover;
      const prox = j >= 0 && j < qs.length ? $(`#grade td.cel[data-v="${v}"][data-q="${qs[j]}"]`) : null;
      if (prox) abrirEditor(prox); else $(`#grade td.cel[data-v="${v}"][data-q="${q}"]`)?.focus();
    } else $(`#grade td.cel[data-v="${v}"][data-q="${q}"]`)?.focus();
  };
  inp.addEventListener("keydown", (ev) => {
    if (ev.key === "Enter") { ev.preventDefault(); fechar(true, 0); }
    else if (ev.key === "Escape") { ev.preventDefault(); fechar(false, 0); }
    else if (ev.key === "Tab") { ev.preventDefault(); fechar(true, ev.shiftKey ? -1 : 1); }
  });
  inp.addEventListener("blur", () => fechar(true, 0));
}

function ligarMontar() {
  const g = $("#grade");
  // pointerdown guarda a célula: se outra estava em edição, a grade é refeita no
  // blur e o clique não chega à célula nova
  let pend = null;
  g.addEventListener("pointerdown", (ev) => { const td = ev.target.closest("td.cel"); pend = td && !$("input", td) ? [td.dataset.v, td.dataset.q] : null; });
  g.addEventListener("pointerup", () => {
    if (!pend) return;
    const [v, q] = pend; pend = null;
    abrirEditor($(`#grade td.cel[data-v="${v}"][data-q="${q}"]`));
  });
  g.addEventListener("keydown", (ev) => {
    const td = ev.target.closest?.("td.cel");
    if (!td || ev.target.tagName === "INPUT") return;
    if (ev.key === "Enter" || ev.key === "F2") { ev.preventDefault(); abrirEditor(td); return; }
    if (ev.key === "Delete" || ev.key === "Backspace") {
      if (acharTune(td.dataset.v, td.dataset.q)) { ev.preventDefault(); guardar(); const m = definirTune(td.dataset.v, td.dataset.q, null); recalcular(); if (m) toast(m, { rotulo: "Desfazer", fn: desfazer }); }
      return;
    }
    if (/^[-0-9.,]$/.test(ev.key) && !ev.ctrlKey && !ev.metaKey) { ev.preventDefault(); abrirEditor(td); const i = $("input", td); if (i) i.value = ev.key; return; }
    const tr = td.parentElement;
    const mov = { ArrowRight: [0, 1], ArrowLeft: [0, -1], ArrowDown: [1, 0], ArrowUp: [-1, 0] }[ev.key];
    if (!mov) return;
    ev.preventDefault();
    if (mov[1]) {
      const viz = mov[1] > 0 ? td.nextElementSibling : td.previousElementSibling;
      if (viz?.matches(".cel")) viz.focus();
    } else {
      let r = mov[0] > 0 ? tr.nextElementSibling : tr.previousElementSibling;
      while (r && r.classList.contains("grupo")) r = mov[0] > 0 ? r.nextElementSibling : r.previousElementSibling;
      r?.children[[...tr.children].indexOf(td)]?.focus();
    }
  });
  $("#so-tunadas").checked = prefs.soTunadas;
  $("#so-tunadas").addEventListener("change", (e) => { prefs.soTunadas = e.target.checked; salvarPrefs(); grade(); });
  $("#mostrar-casa").checked = prefs.casa;
  $("#mostrar-casa").disabled = !CASA;
  $("#mostrar-casa").addEventListener("change", (e) => { prefs.casa = e.target.checked; salvarPrefs(); graficosMontar(); });
  $("#desfazer").addEventListener("click", desfazer);
  document.addEventListener("keydown", (ev) => {
    if ((ev.ctrlKey || ev.metaKey) && ev.key === "z" && !/INPUT|TEXTAREA/.test(document.activeElement?.tagName) && $("#montar").classList.contains("ativa")) { ev.preventDefault(); desfazer(); }
  });
  $("#limpar").addEventListener("click", () => {
    if (!tunes.length) return;
    guardar(); tunes = []; recalcular();
    toast("Tunes limpos.", { rotulo: "Desfazer", fn: desfazer });
  });
  $("#carregar-casa").disabled = !CASA;
  $("#carregar-casa").addEventListener("click", () => CASA && carregarTunesDe(CASA, "casa vigente"));
  ["#f-rodada", "#f-autor", "#f-nota"].forEach((s) => $(s).addEventListener("input", () => { salvarRascunho(); checklist(); barraEstado(); }));
  $("#congelar").addEventListener("click", () => {
    if (!podeFechar()) return;
    if (!E.repo) { toast("Repositório não identificado na vintage; use Baixar o arquivo."); return; }
    const { nome, texto } = arquivoRodada();
    const base = `https://github.com/${E.repo}/new/main?filename=${encodeURIComponent("rodadas/" + nome)}`;
    const completo = `${base}&value=${encodeURIComponent(texto)}`;
    if (completo.length <= LIMITE_URL) { window.open(completo, "_blank", "noopener"); return; }
    // Rodada grande: copia o conteúdo e abre o editor só com o nome do arquivo
    const copia = navigator.clipboard?.writeText(texto);
    window.open(base, "_blank", "noopener");
    (copia || Promise.reject()).then(
      () => toast("A rodada é grande demais para ir no endereço: o conteúdo foi copiado. Cole no editor do GitHub e confirme o commit.", { duracao: 12000 }),
      () => {
        baixarArquivo(nome, texto);
        toast("A rodada é grande demais para ir no endereço e não deu para copiar: o arquivo foi baixado. Envie-o em rodadas/ pelo GitHub (Add file → Upload files).", { duracao: 12000 });
      });
  });
  $("#baixar").addEventListener("click", () => {
    if (!podeFechar()) return;
    const { nome, texto } = arquivoRodada();
    baixarArquivo(nome, texto);
  });
  const comps = [["base", "vs base"], ...(CASA ? [["casa", "vs casa"]] : []), ...(CASA_FOCUS ? [["focus", "Focus"]] : [])];
  if (!comps.some(([c]) => c === prefs.comp)) prefs.comp = "base";
  seletor($("#sel-comp"), comps, prefs.comp, (v) => { prefs.comp = v; salvarPrefs(); tabelaMontar(); });
}

function listaTunes() {
  $("#n-tunes").textContent = tunes.length ? `· ${tunes.length}` : "";
  const box = $("#lista-tunes");
  if (!tunes.length) { box.innerHTML = "<p class='vazio'>Sem tunes: sua versão é igual à base do modelo. Clique numa célula da grade ou aplique uma sugestão.</p>"; return; }
  const qs = E.trimestres_proj;
  const ord = tunes.slice().sort((a, b) => qs.indexOf(a.trimestre) - qs.indexOf(b.trimestre) || a.var.localeCompare(b.var));
  box.innerHTML = `<table class="lista-tunes"><thead><tr><th>Trimestre</th><th>Variável</th><th>Tune</th><th>Base</th><th>Choque</th><th title="Antecipado: os agentes conhecem o tune desde o início da projeção (trajetória anunciada, reajuste contratado)">Antecipado</th><th style="text-align:left">Motivo</th><th></th></tr></thead><tbody>${
    ord.map((t) => {
      const i = qs.indexOf(t.trimestre);
      const base = E.base[t.var]?.[i];
      const z = choqueTune(t);
      return `<tr data-k="${t.var}|${t.trimestre}"><td>${qlab(t.trimestre)}</td><td title="${esc(E.tunaveis[t.var].rotulo)}">${esc(rotulo(t.var))}</td>
        <td><b>${fmt(Number(t.valor), dec(t.var))}</b></td><td class="sutil">${fmt(base, 2)}<span class="dif">${sinal(Number(t.valor) - base, 2)}</span></td>
        <td class="${Math.abs(z ?? 0) > 2 ? "alto" : ""}" title="choque de ${esc(NOME_CHOQUE[E.tunaveis[t.var].choque] || "")}, em desvios-padrão">${sinal(z, 1)} dp</td>
        <td><input type="checkbox" class="ant" ${t.antecipado ? "checked" : ""} ${E.solucao.J ? "" : "disabled"} aria-label="Tune antecipado pelos agentes"></td>
        <td><input class="motivo ${String(t.motivo || "").trim() ? "" : "falta"}" value="${esc(t.motivo || "")}" placeholder="por quê" aria-label="Motivo"></td>
        <td><button class="x" title="remover" aria-label="Remover tune">×</button></td></tr>`;
    }).join("")}</tbody></table>`;
  $$("tr[data-k]", box).forEach((tr) => {
    const [v, q] = tr.dataset.k.split("|");
    const t = acharTune(v, q);
    $("input.ant", tr).addEventListener("change", (e) => { guardar(); if (e.target.checked) t.antecipado = true; else delete t.antecipado; recalcular(); });
    $("input.motivo", tr).addEventListener("input", (e) => { t.motivo = e.target.value; e.target.classList.toggle("falta", !e.target.value.trim()); salvarRascunho(); barraEstado(); checklist(); });
    $("button", tr).addEventListener("click", () => { guardar(); const m = definirTune(v, q, null); recalcular(); toast(m, { rotulo: "Desfazer", fn: desfazer }); });
  });
}

function sugestoes() {
  const todas = [];
  for (const S of SATS) for (const [modo, ed] of Object.entries(S.ed)) {
    if (!ed?.sugestoes?.length) continue;
    const grupo = (S.ficha?.nome || ed.nome || S.chave) + (modo === "condicionado" ? " · condicionado à casa" : "");
    for (const t of ed.sugestoes) todas.push({ ...t, grupo: t.opcao ? `${grupo} · opção ${t.opcao}` : grupo, status: statusSat(ed), origem: { satelite: S.chave, edicao: ed.edicao ?? ed.origem ?? null, modo, ...(t.opcao ? { opcao: t.opcao } : {}) } });
  }
  const lista = todas.filter((t) => E.trimestres_proj.includes(t.trimestre) && E.tunaveis[t.var]);
  const box = $("#sug");
  if (!lista.length) { box.innerHTML = "<p class='vazio'>Sem sugestões dos satélites para os trimestres desta projeção.</p>"; return; }
  const usado = (t) => { const x = acharTune(t.var, t.trimestre); return x && Math.abs(Number(x.valor) - t.valor) < 1e-6; };
  const grupos = [...new Set(lista.map((t) => t.grupo))];
  const abertos = new Set($$("details.grupo-sug[open]", box).map((d) => d.dataset.g));
  const primeiraVez = !box.dataset.pronto;
  let h = "<p class='nota' style='margin-top:0'>Nada entra sozinho: aplique o que fizer sentido. O tune guarda o satélite e a edição, para a avaliação ex post.</p>";
  for (const g of grupos) {
    const ls = lista.map((t, i) => [t, i]).filter(([t]) => t.grupo === g);
    const ap = ls.filter(([t]) => usado(t)).length;
    const aberto = primeiraVez ? ls.length <= 6 : abertos.has(g);
    h += `<details class="grupo-sug" data-g="${esc(g)}" ${aberto ? "open" : ""}><summary><b>${esc(g)}</b> ${SELO_SAT[ls[0][0].status].replace("na avaliação", "")} <span class="sutil">${ls.length} sugest${ls.length === 1 ? "ão" : "ões"}${ap ? `, ${ap} aplicada${ap === 1 ? "" : "s"}` : ""}</span>
      <span class="acoes"><button class="sec mini" data-g="${esc(g)}" ${ap === ls.length ? "disabled" : ""}>Aplicar todas</button></span></summary>
      <div class="rolagem"><table><thead><tr><th>Tri</th><th>Variável</th><th>Sugerido</th><th>Banda 90%</th><th>Sua versão</th><th></th></tr></thead><tbody>${ls.map(([t, i]) => {
        const q = E.trimestres_proj.indexOf(t.trimestre);
        const atual = ultimo?.serie?.[t.var]?.[q];
        const b = t.banda;
        return `<tr><td>${qlab(t.trimestre)}</td><td title="${esc(t.detalhe || t.meses || "")}">${esc(rotulo(t.var))}</td><td><b>${fmt(t.valor, 2)}</b></td>
          <td class="sutil">${b ? `${fmt(b[0], 1)} a ${fmt(b[1], 1)}` : "–"}</td>
          <td class="sutil">${fmt(atual, 2)}<span class="dif">${ok(atual) ? sinal(t.valor - atual, 2) : ""}</span></td>
          <td>${usado(t) ? "<span class='selo ok'>aplicado</span>" : `<button class="sec mini" data-i="${i}">Aplicar</button>`}</td></tr>`;
      }).join("")}</tbody></table></div></details>`;
  }
  box.innerHTML = h;
  box.dataset.pronto = "1";
  const aplicar = (t) => definirTune(t.var, t.trimestre, t.valor, `${t.fonte}${t.detalhe || t.meses ? ` (${t.detalhe || t.meses})` : ""}`, t.origem);
  $$("button[data-i]", box).forEach((b) => b.addEventListener("click", () => {
    guardar(); const m = aplicar(lista[Number(b.dataset.i)]); recalcular(); toast(m || "Sugestão aplicada.", { rotulo: "Desfazer", fn: desfazer });
  }));
  $$("button[data-g]", box).forEach((b) => b.addEventListener("click", (ev) => {
    ev.preventDefault(); ev.stopPropagation();
    guardar(); const ls = lista.filter((t) => t.grupo === b.dataset.g); ls.forEach(aplicar); recalcular();
    toast(`${ls.length} sugestões aplicadas.`, { rotulo: "Desfazer", fn: desfazer });
  }));
}

function graficosMontar() {
  if (!ultimo) return;
  const marcas = {};
  for (const t of tunes) (marcas[t.var] = marcas[t.var] || []).push(t.trimestre);
  const extras = [];
  if (CASA && prefs.casa) extras.push({ rotulo: "casa vigente", cor: "casa", serie: CASA.projecao, trimestres: CASA.trimestres_proj, fino: true });
  extras.push({ rotulo: "sua versão", cor: "sua", serie: ultimo.serie, trimestres: E.trimestres_proj, marcas });
  const fx = ultimo.leque ? { bandas: ultimo.leque.bandas, trimestres: E.trimestres_proj, cor: "sua" } : null;
  desenhar("#graf-montar", extras, fx);
  historia("#hist-montar", ultimo.decomposicao ? { hist: E.decomposicao, proj: ultimo.decomposicao, trimestres: E.trimestres_proj, rotulo: "sua versão" } : null);
}

function tabelaMontar() {
  if (!ultimo) return;
  const anoMin = ultHist() - 1;
  const comps = { base: [{ rotulo: "vs base", linhas: anualBase(), tipo: "dif" }],
    casa: CASA ? [{ rotulo: "vs casa", linhas: anualCasa(), tipo: "dif" }] : [],
    focus: CASA_FOCUS ? [{ rotulo: "Focus", linhas: focusLinhas(CASA_FOCUS), tipo: "valor" }] : [] }[prefs.comp] || [];
  $("#tabela-montar").innerHTML = tabelaAnual(completo(ultimo.anual, ultimo.mercado), { anoMin, comps: prefs.comp === "focus" && prefs.def === "modelo" ? [] : comps });
}

// ---------------------------------------------------------------- fechar
function checklist() {
  const itens = [];
  const erros = validar(E, tunes);
  if (erros.length) itens.push(["erro", `Tunes com conflito: ${erros.join("; ")}`]);
  const autor = $("#f-autor").value.trim();
  itens.push([autor ? "" : "erro", autor ? `Autor: ${esc(autor)}` : "Preencha o autor."]);
  const rodada = $("#f-rodada").value.trim() || E.vintage.slice(0, 7);
  itens.push(["", `Rodada ${esc(rodada)} sobre a vintage ${esc(E.vintage)}, com ${tunes.length} tune${tunes.length === 1 ? "" : "s"}.`]);
  const semMotivo = tunes.filter((t) => !String(t.motivo || "").trim()).length;
  if (semMotivo) itens.push(["pendente", `${semMotivo} tune(s) sem motivo.`]);
  const altos = tunes.filter((t) => Math.abs(choqueTune(t) ?? 0) > 2);
  if (altos.length) itens.push(["pendente", `${altos.length} tune(s) com choque acima de 2 dp (${altos.map((t) => `${rotulo(t.var)} ${qlab(t.trimestre)}`).join(", ")}): vale explicar na nota.`]);
  if (!$("#f-nota").value.trim()) itens.push(["pendente", "A nota está vazia: ela abre o relatório da rodada."]);
  $("#checklist").innerHTML = itens.map(([c, t]) => `<li class="${c}">${t}</li>`).join("");
}

function arquivoRodada() {
  const autor = $("#f-autor").value.trim();
  const rodada = $("#f-rodada").value.trim() || E.vintage.slice(0, 7);
  const slug = (autor || "analista").normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^\w]+/g, "-").replace(/^-|-$/g, "").toLowerCase();
  const nome = `${rodada}-${slug}-${new Date().toISOString().slice(0, 16).replace(/[-:T]/g, "")}`;
  const conteudo = {
    rodada, base_vintage: E.vintage, autor, nota: $("#f-nota").value.trim(),
    tunes: tunes.map(({ var: v, trimestre, valor, motivo, origem, antecipado }) => ({ var: v, trimestre, valor: Number(valor), motivo: motivo || "",
      ...(origem ? { origem } : {}), ...(antecipado ? { antecipado: true } : {}) })),
  };
  // Um tune por linha: arquivo curto (cabe mais no endereço do GitHub) e diff legível
  const { tunes: ts, ...cab } = conteudo;
  const linhas = Object.entries(cab).map(([k, v]) => ` ${JSON.stringify(k)}: ${JSON.stringify(v)}`);
  const lt = ts.map((t) => `  ${JSON.stringify(t)}`).join(",\n");
  const texto = `{\n${linhas.join(",\n")},\n "tunes": [${ts.length ? `\n${lt}\n ` : ""}]\n}\n`;
  return { nome: `${nome}.json`, texto };
}

// O GitHub recusa endereços longos (erro 414): acima disto, o conteúdo vai pela
// área de transferência e o endereço leva só o nome do arquivo
const LIMITE_URL = 6000;

function baixarArquivo(nome, texto) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([texto], { type: "application/json" }));
  a.download = nome; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}

function podeFechar() {
  checklist();
  const erros = validar(E, tunes);
  if (!$("#f-autor").value.trim()) erros.push("Preencha o autor.");
  if (erros.length) { toast(erros[0]); $("#fechar").scrollIntoView({ behavior: "smooth" }); return false; }
  return true;
}

// ============================================================== satélites
function satelites() {
  const lista = $("#lista-satelites");
  if (!SATS.length) { lista.innerHTML = "<div class='cartao'><p class='vazio'>Nenhum satélite publicou edição ainda.</p></div>"; return; }
  if (!SATS.some((S) => S.chave === prefs.sat)) prefs.sat = SATS[0].chave;
  const temas = [...new Set(SATS.map((S) => S.ficha?.tema || "Outros"))];
  lista.innerHTML = temas.map((t) => `<div class="sat-sub" style="margin:4px 2px 2px">${esc(t)}</div>` + SATS.filter((S) => (S.ficha?.tema || "Outros") === t).map((S) => {
    const ed = S.ed.independente || S.ed.condicionado;
    return `<button type="button" class="rodada-card" data-s="${esc(S.chave)}"><div class="t">${esc(S.ficha?.nome || S.chave)}</div>
      <div class="d">${SELO_SAT[statusSat(ed)]}${S.ed.condicionado ? " <span class='selo casa'>condicionado</span>" : ""}</div>
      <div class="d">edição ${esc(ed?.edicao ?? ed?.origem ?? "–")} · ${dataBr(ed?.gerado_em, false)}</div></button>`;
  }).join("")).join("");
  $$(".rodada-card", lista).forEach((b) => b.addEventListener("click", () => {
    prefs.sat = b.dataset.s; salvarPrefs(); abrirSatelite(true);
  }));
  abrirSatelite(false);
}

function celSat(t, v, j) {
  if (typeof v !== "number") return esc(v ?? "–");
  const d = Array.isArray(t.decimais) ? t.decimais[j] ?? 2 : t.decimais ?? 2;
  return fmt(v, d);
}

function tabelaSat(t) {
  if (!t) return "";
  return `<div class="sat-sub">${esc(t.titulo)}</div><div class="rolagem"><table><thead><tr>${t.colunas.map((c) => `<th>${esc(c)}</th>`).join("")}</tr></thead><tbody>${
    t.linhas.map((l) => `<tr>${l.map((v, j) => `<td${j && typeof v !== "number" ? " class='sutil' style='text-align:left'" : ""}>${celSat(t, v, j)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>${t.nota ? `<p class="nota">${esc(t.nota)}</p>` : ""}`;
}

function graficoSat(g, id) {
  if (!window.Chart) return;
  const C = cores();
  const paleta = [C.hist, C.casa, C.base, C.sua, C.nucleo, C.ref];
  const ds = [];
  g.series.forEach((s_, i) => {
    const cor = s_.cor || paleta[i % paleta.length];
    if (s_.inferior && s_.superior) {
      ds.push({ label: `${s_.nome} (banda)`, data: s_.inferior, borderWidth: 0, pointRadius: 0, fill: false, leg: false });
      ds.push({ label: `${s_.nome} (banda) `, data: s_.superior, borderWidth: 0, pointRadius: 0, fill: "-1", backgroundColor: cor + "26", leg: false });
    }
    const st = s_.estilo || "linha";
    ds.push({ label: s_.nome, data: s_.valores, borderColor: cor, backgroundColor: cor, type: st === "barras" ? "bar" : "line",
      borderWidth: 1.8, borderDash: st === "tracejado" ? [5, 4] : undefined, pointRadius: st === "pontos" ? 4 : 0,
      showLine: st !== "pontos", spanGaps: false, leg: true });
  });
  if (charts[id]) charts[id].destroy();
  charts[id] = new Chart(document.getElementById(id), {
    type: "line", data: { labels: g.x, datasets: ds },
    options: { animation: false, maintainAspectRatio: false, interaction: { mode: "index", intersect: false },
      plugins: { legend: { display: true, position: "bottom", labels: { boxWidth: 12, filter: (it, d) => d.datasets[it.datasetIndex].leg !== false } },
        tooltip: { filter: (c) => c.parsed.y != null && c.dataset.leg !== false, callbacks: { label: (c) => `${c.dataset.label}: ${fmt(c.parsed.y, 2)}` } } },
      scales: { x: { ticks: { maxRotation: 0, autoSkip: true, maxTicksLimit: 10 }, grid: { display: false } },
        y: { ticks: { maxTicksLimit: 6 }, grid: { color: (c) => (c.tick.value === 0 ? C.linha : C.grade) }, border: { display: false } } } },
  });
}

async function abrirSatelite(rolar) {
  const S = SATS.find((x) => x.chave === prefs.sat);
  const box = $("#detalhe-satelite");
  $$("#lista-satelites .rodada-card").forEach((b) => b.setAttribute("aria-current", b.dataset.s === prefs.sat));
  if (!S) { box.innerHTML = ""; return; }
  const modos = Object.keys(S.ed).filter((m) => S.ed[m]);
  const modo = modos.includes(prefs.satModo) ? prefs.satModo : modos[0];
  const ed = S.ed[modo];
  const f = S.ficha || {};
  Object.keys(charts).filter((k) => k.startsWith("sat-")).forEach((k) => { charts[k].destroy(); delete charts[k]; });
  if (!ed.tabelas) {
    box.innerHTML = `<article class="cartao"><h3>${esc(f.nome || S.chave)}</h3><p class="vazio">Edição no formato antigo; a próxima edição do satélite traz o quadro completo.</p></article>`;
    return;
  }
  const hist = await json(`data/satelites/${S.chave}/${modo}/edicoes.json`).catch(() => []);
  const uso = USO_SAT[S.chave];
  const nsug = (ed.sugestoes || []).filter((t) => E.trimestres_proj.includes(t.trimestre)).length;
  const av = ed.avaliacao || {};
  box.innerHTML = `<article class="cartao">
    <div class="sat-cab"><h3>${esc(f.nome || ed.nome)}</h3>${SELO_SAT[statusSat(ed)]}
      <span class="acoes">${modos.length > 1 ? `<span class="seletor pequeno" id="sel-modo-sat" role="radiogroup" aria-label="Modo"></span>` : ""}</span></div>
    ${f.pergunta ? `<p class="sub" style="margin:0 0 8px">${esc(f.pergunta)}</p>` : ""}
    <div class="sat-meta"><span>edição <b>${esc(ed.edicao)}</b></span><span>${esc(ed.origem || "")}</span><span>gerada em ${dataBr(ed.gerado_em)}</span>
      ${ed.casa ? `<span>casa: ${esc(ed.casa)}</span>` : ""}${f.frequencia ? `<span>${esc(f.frequencia)}</span>` : ""}${f.skill ? `<span>skill <code>${esc(f.skill)}</code></span>` : ""}</div>
    <div class="botoes" style="margin:0 0 6px">
      <a class="botao sec" href="data/satelites/${esc(S.chave)}/${modo}/relatorio.html" target="_blank" rel="noopener">Relatório da edição</a>
      ${nsug ? `<a class="botao sec" href="#montar" data-ir-sug>${nsug} sugest${nsug === 1 ? "ão" : "ões"} para o QPM →</a>` : ""}
    </div>
    ${ed.resumo?.length ? `<ul class="destaques">${ed.resumo.map((r) => `<li>${esc(r)}</li>`).join("")}</ul>` : ""}
    ${ed.avisos?.length ? `<div class="alerta aviso" style="margin:8px 0"><p>${ed.avisos.map(esc).join(" ")}</p></div>` : ""}
    <div class="graficos sat-graficos">${(ed.graficos || []).map((g, i) => `<figure class="graf" style="margin:0"><h4>${esc(g.titulo)}${g.unidade ? ` <span class="sutil">· ${esc(g.unidade)}</span>` : ""}</h4><div class="area"><canvas id="sat-${esc(S.chave)}-${i}" role="img" aria-label="${esc(g.titulo)}"></canvas></div>${g.nota ? `<p class="nota">${esc(g.nota)}</p>` : ""}</figure>`).join("")}</div>
    ${(ed.tabelas || []).map(tabelaSat).join("")}
    <div class="sat-sub">Avaliação</div><p class="nota" style="margin-top:0">Critério: ${esc(av.criterio || f.criterio || "")}</p>
    ${av.tabela ? tabelaSat(av.tabela) : ""}
    <div class="sat-sub">Uso na projeção da casa</div>
    ${uso ? `<p class="nota" style="margin-top:0">${uso.n} sugest${uso.n === 1 ? "ão aplicada já tem" : "ões aplicadas já têm"} dado. RMSE das sugestões ${fmt(uso.rmse_satelite)} contra ${fmt(uso.rmse_base)} da base do modelo nos mesmos trimestres: ${uso.ganho > 0 ? "<b>o satélite melhorou</b>" : "<b class='alto'>o satélite piorou</b>"} a projeção (${sinal(uso.ganho)}).</p>`
      : "<p class='vazio'>Nenhuma sugestão aplicada tem dado realizado ainda. A comparação com a base do modelo aparece aqui quando tiver.</p>"}
    ${f.metodo ? `<details style="margin-top:12px"><summary class="sat-sub" style="cursor:pointer;display:inline">Método</summary><p style="white-space:pre-line;font-size:13px">${esc(f.metodo.trim())}</p></details>` : ""}
    ${Object.keys(ed.fontes || {}).length ? `<details style="margin-top:6px"><summary class="sat-sub" style="cursor:pointer;display:inline">Fontes e conjunto de informação</summary><ul class="nota">${Object.entries(ed.fontes).map(([k, v]) => `<li><b>${esc(k)}</b>: ${esc(v)}</li>`).join("")}</ul>
      ${Object.keys(ed.informacao || {}).length ? `<div class="rolagem"><table><thead><tr><th>Série</th><th>Último dado</th><th>Observações</th></tr></thead><tbody>${Object.entries(ed.informacao).map(([k, v]) => `<tr><td>${esc(k)}</td><td>${esc(v.ultimo)}</td><td>${v.n}</td></tr>`).join("")}</tbody></table></div>` : ""}</details>` : ""}
    ${hist.length ? `<details style="margin-top:6px"><summary class="sat-sub" style="cursor:pointer;display:inline">Edições anteriores (${hist.length})</summary><div class="rolagem"><table><thead><tr><th>Edição</th><th>Gerada em</th><th style="text-align:left">Destaque</th></tr></thead><tbody>${hist.map((h_) => `<tr><td>${esc(h_.edicao)}</td><td>${dataBr(h_.gerado_em)}</td><td class="quebra" style="text-align:left">${esc(h_.resumo)}</td></tr>`).join("")}</tbody></table></div></details>` : ""}
  </article>`;
  (ed.graficos || []).forEach((g, i) => graficoSat(g, `sat-${S.chave}-${i}`));
  if (modos.length > 1) seletor($("#sel-modo-sat"), modos.map((m) => [m, m === "independente" ? "Independente" : "Condicionado à casa"]), modo, (v) => { prefs.satModo = v; salvarPrefs(); abrirSatelite(false); });
  $$("[data-ir-sug]", box).forEach((a) => a.addEventListener("click", (ev) => {
    ev.preventDefault(); history.replaceState(null, "", "#montar"); irPara("montar", false);
    setTimeout(() => $("#sug").closest(".cartao").scrollIntoView({ behavior: "smooth", block: "start" }), 50);
  }));
  if (rolar && matchMedia("(max-width: 1080px)").matches) box.scrollIntoView({ behavior: "smooth", block: "start" });
}

// ================================================================ rodadas
function listaRodadas() {
  const rs = (INDICE.rodadas || []).slice().reverse();
  const box = $("#lista-rodadas");
  if (!rs.length) { box.innerHTML = "<div class='cartao'><p class='vazio'>Nenhuma rodada congelada ainda.</p></div>"; $("#detalhe-rodada").innerHTML = ""; return; }
  box.innerHTML = rs.map((r) => `<button type="button" class="rodada-card" data-a="${esc(r.arquivo)}">
    <div class="t">${esc(r.rodada)} ${r.arquivo === INDICE.casa ? "<span class='selo casa'>vigente</span>" : ""}</div>
    <div class="d">${esc(r.autor)} · ${dataBr(r.congelado_em)}</div>
    <div class="d">vintage ${esc(r.base_vintage)} · ${r.n_tunes} tune${r.n_tunes === 1 ? "" : "s"}</div></button>`).join("");
  $$(".rodada-card", box).forEach((b) => b.addEventListener("click", () => abrirRodada(b.dataset.a, true)));
}

async function abrirRodada(arquivo, rolar) {
  const box = $("#detalhe-rodada");
  box.dataset.aberta = arquivo;
  $$(".rodada-card").forEach((b) => b.setAttribute("aria-current", b.dataset.a === arquivo));
  box.innerHTML = "<div class='cartao'><p class='vazio'>carregando…</p></div>";
  let d;
  try { d = await json(`data/rodadas/${arquivo}`); } catch (e) { box.innerHTML = `<div class='cartao'><p class='erros'>${esc(e.message)}</p></div>`; return; }
  const info = (INDICE.rodadas || []).find((r) => r.arquivo === arquivo) || {};
  const [foc, baseV, aval] = await Promise.all([
    info.focus ? json(`data/rodadas/${info.focus}`).catch(() => null) : null,
    json(`data/vintages/${d.base_vintage}.json`).catch(() => null),
    json(`data/avaliacoes/${arquivo.replace(".resultado.json", ".json")}`).catch(() => null),
  ]);
  const anoMin = anoDe(d.ultimo_trimestre);
  const comps = [...(foc && prefs.def !== "modelo" ? [{ rotulo: "Focus", linhas: focusLinhas(foc), tipo: "valor" }] : []), { rotulo: "base hoje", linhas: anualBase(), tipo: "valor" }];
  const tunesH = d.tunes.map((t) => {
    const i = d.trimestres_proj.indexOf(t.trimestre);
    const b = baseV?.base?.[t.var]?.[i];
    const ch = E.tunaveis[t.var]?.choque;
    const z = ch && d.choques_usados?.[ch] ? d.choques_usados[ch][i] / E.desvios_choques[ch] : null;
    return `<tr><td>${qlab(t.trimestre)}</td><td title="${esc(E.tunaveis[t.var]?.rotulo || t.var)}">${esc(rotulo(t.var))}</td><td><b>${fmt(Number(t.valor), dec(t.var))}</b></td>
      <td class="sutil">${fmt(b, 2)}${ok(b) ? `<span class="dif">${sinal(Number(t.valor) - b, 2)}</span>` : ""}</td><td class="${Math.abs(z ?? 0) > 2 ? "alto" : ""}">${ok(z) ? sinal(z, 1) + " dp" : "–"}</td>
      <td class="quebra" style="text-align:left">${esc(t.motivo)}</td></tr>`;
  }).join("");
  box.innerHTML = `<article class="cartao">
    <div class="sat-cab"><h3>Rodada ${esc(d.rodada)}</h3>${arquivo === INDICE.casa ? "<span class='selo casa'>vigente</span>" : ""}</div>
    <div class="sat-meta"><span>${esc(d.autor)}</span><span>congelada em ${dataBr(d.congelado_em)}</span><span>vintage <b>${esc(d.base_vintage)}</b></span><span>dados até ${qlab(d.ultimo_trimestre)}</span>${foc ? `<span>Focus de ${dataBr(foc.data, false)}</span>` : ""}</div>
    <div class="botoes" style="margin-top:0">
      ${info.relatorio ? `<a class="botao" href="data/rodadas/${esc(info.relatorio)}" target="_blank" rel="noopener">Abrir o relatório</a>` : ""}
      <button type="button" class="sec" id="usar-rodada">Usar como ponto de partida</button>
    </div>
    ${d.nota ? `<blockquote style="margin:14px 0 4px;padding:8px 12px;border-left:3px solid var(--casa);background:var(--cartao2);border-radius:0 6px 6px 0">${esc(d.nota).replace(/\n/g, "<br>")}</blockquote>` : ""}
    <div class="sat-sub">Projeção anual</div>
    <div class="rolagem">${tabelaAnual(anualCasa(d), { anoMin, comps })}</div>
    <p class="nota">Abaixo de cada valor da casa: ${foc ? "o Focus do dia do congelamento e " : ""}a base do modelo com os dados de hoje.</p>
    <div class="sat-sub">Tunes</div>
    <div class="rolagem">${d.tunes.length ? `<table><thead><tr><th>Tri</th><th>Variável</th><th>Tune</th><th>Base</th><th>Choque</th><th style="text-align:left">Motivo</th></tr></thead><tbody>${tunesH}</tbody></table>` : "<p class='vazio'>Sem tunes: a casa adotou a base do modelo.</p>"}</div>
    ${avaliacaoHtml(aval)}
  </article>`;
  $("#usar-rodada").addEventListener("click", () => { carregarTunesDe(d, `rodada ${d.rodada}`); history.replaceState(null, "", "#montar"); irPara("montar"); });
  if (rolar && matchMedia("(max-width: 1080px)").matches) box.scrollIntoView({ behavior: "smooth", block: "start" });
}

function avaliacaoHtml(a) {
  let h = `<div class="sat-sub">Avaliação ex post</div>`;
  if (!a) return h + "<p class='vazio'>Avaliação indisponível.</p>";
  if (a.status === "aguardando") return h + `<p class='vazio'>Aguardando dados: o primeiro trimestre avaliável é ${qlab(a.proximo)}. A avaliação é refeita a cada vintage nova.</p>`;
  h += `<p class='nota' style='margin-top:0'>Com a vintage ${esc(a.vintage_avaliacao)}. Erro = realizado − casa, decomposto em julgamento (base − casa), revisão de dados e modelo e choques; as três parcelas somam o erro.</p>`;
  for (const [v, d] of Object.entries(a.variaveis)) {
    if (!d.linhas.length) continue;
    const dc = v === "S" ? 3 : 2;
    h += `<p class='nota'><b>${esc(d.rotulo)}</b></p><div class="rolagem"><table><thead><tr><th>Tri</th><th>Realizado</th><th>Casa</th><th>Erro</th><th>Julgamento</th><th>Dados</th><th>Modelo e choques</th></tr></thead><tbody>${
      d.linhas.map((l) => `<tr><td>${qlab(l.trimestre)}${l.dentro_90 === false ? " <span class='selo ruim' title='fora da faixa de 90%'>fora</span>" : ""}</td><td>${fmt(l.realizado, dc)}</td><td>${fmt(l.casa, dc)}</td><td><b>${sinal(l.erro, dc)}</b></td><td>${sinal(l.julgamento, dc)}</td><td>${sinal(l.dados, dc)}</td><td>${sinal(l.modelo_choques, dc)}</td></tr>`).join("")}</tbody></table></div>`;
  }
  if (a.cobertura) {
    const c = a.cobertura;
    h += `<p class="nota">Calibração das faixas: ${c["70"].dentro} de ${c["70"].total} realizados dentro da faixa de 70% (${fmt(100 * c["70"].fracao, 0)}%) e ${c["90"].dentro} dentro da de 90% (${fmt(100 * c["90"].fracao, 0)}%).</p>`;
  }
  return h;
}

// ================================================================= método
function metodo() {
  $("#fontes").innerHTML = `<table class="texto-esq"><thead><tr><th>Série</th><th>Fonte</th><th>Situação</th></tr></thead><tbody>${
    Object.entries(E.fontes).map(([k, v]) => {
      const falha = /indisponível|falhou/i.test(v), copia = /cópia local/i.test(v);
      return `<tr><td><code>${esc(k)}</code></td><td style="white-space:normal">${esc(v)}</td><td>${falha ? "<span class='selo ruim'>falhou</span>" : copia ? "<span class='selo aviso'>cópia local</span>" : "<span class='selo ok'>atualizada</span>"}</td></tr>`;
    }).join("")}</tbody></table>`;
  const usados = new Set();
  let h = "";
  for (const [g, ps] of PARAM_GRUPOS) {
    const ls = Object.entries(ps).filter(([k]) => k in E.parametros);
    if (!ls.length) continue;
    ls.forEach(([k]) => usados.add(k));
    h += `<tr class="grupo"><td colspan="3" style="font-weight:600;padding-top:12px">${esc(g)}</td></tr>` +
      ls.map(([k, d]) => `<tr><td><code>${k}</code></td><td style="text-align:left;white-space:normal">${esc(d)}</td><td>${numCurto(E.parametros[k])}</td></tr>`).join("");
  }
  const resto = Object.keys(E.parametros).filter((k) => !usados.has(k));
  if (resto.length) h += `<tr class="grupo"><td colspan="3" style="font-weight:600;padding-top:12px">Outros</td></tr>` + resto.map((k) => `<tr><td><code>${k}</code></td><td></td><td>${E.parametros[k]}</td></tr>`).join("");
  h += `<tr class="grupo"><td colspan="3" style="font-weight:600;padding-top:12px">Desvios-padrão dos choques</td></tr>` +
    Object.entries(E.desvios_choques).map(([k, v]) => `<tr><td><code>${k}</code></td><td style="text-align:left">${esc(NOME_CHOQUE[k] || "")}</td><td>${fmt(v, 2)}</td></tr>`).join("");
  $("#parametros").innerHTML = `<table><thead><tr><th>Parâmetro</th><th style="text-align:left">Descrição</th><th>Valor</th></tr></thead><tbody>${h}</tbody></table>`;
  $("#convencoes").innerHTML = `<dl class="conv">
    <dt>Taxas</dt><dd>Calculadas em capitalização contínua; a interface mostra % a.a. comum.</dd>
    <dt>Trimestres</dt><dd>Variações trimestrais anualizadas e dessazonalizadas; "12 meses" é a variação em 4 trimestres.</dd>
    <dt>Tabela anual</dt><dd>IPCA: dezembro sobre dezembro (soma das variações mensais dessazonalizadas). PIB: crescimento da média anual. Na definição do modelo, Selic e câmbio são a média do 4º tri; na do mercado (padrão), Selic é a meta no fim do ano e câmbio a média de dezembro, como no Focus (<code>blocos/mercado.py</code>).</dd>
    <dt>Tunes</dt><dd>Exatos, um choque por equação, escolhidos trimestre a trimestre e não antecipados pelos agentes.</dd>
    <dt>Choque em dp</dt><dd>Tamanho do choque que o tune exige, em desvios-padrão. Acima de 2: pouco provável para o modelo.</dd>
    <dt>Câmbio nominal</dt><dd>Identidade a partir do câmbio real e do diferencial de inflação.</dd></dl>`;
  const vs = (INDICE.vintages || []).slice().reverse();
  $("#vintages").innerHTML = `<p class="nota" style="margin-top:0">${vs.length} vintages. Cada uma guarda a base e a solução do modelo, para a avaliação ex post; nunca são sobrescritas.</p>
    <div class="chips" style="margin-top:8px">${vs.map((v) => `<span class="pilula">${v === E.vintage ? `<b>${esc(v)}</b> atual` : esc(v)}${CASA && v === CASA.base_vintage ? " · base da casa" : ""}</span>`).join("")}</div>`;
}

iniciar();
