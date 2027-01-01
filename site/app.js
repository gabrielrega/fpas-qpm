// FPAS · QPM Brasil — interface v2
// A conta da projeção fica em motor.js (paridade com qpm/motor.py); aqui só a interface.
import { NIVEIS, anualMercado, calcular, chaveOrigem, ipcaExigido, decompor, exibir, paraModelo, porAnoSerie, projetar, validar } from "./motor.js";

const VERSAO = "2.0.0";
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
// Hiatos e tendências, só na tela do modelo base
const GRAFS_TEND = [
  { v: "DLA_GDP", t: "PIB e potencial", u: "tri anualizado, %", refs: [["DLA_GDP_BAR", "potencial", "ref", "pontilhado"]] },
  { v: "L_Z", t: "Câmbio real e equilíbrio", u: "100·log, + = depreciação", refs: [["L_Z_BAR", "equilíbrio", "ref", "pontilhado"]] },
  { v: "L_Z_GAP", t: "Hiato do câmbio real", u: "%" },
  { v: "RR_GAP", t: "Hiato do juro real", u: "p.p." },
  { v: "PREM", t: "Prêmio de risco", u: "p.p." },
  { v: "DIV", t: "Dívida bruta", u: "% do PIB" },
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
  ["Atividade", ["DLA_GDP", "L_GDP_GAP", "DLA_GDP_BAR", "UNR_BAR"]],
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
  DLA_GDP_BAR: ["Crescimento potencial", "% a.a."], UNR_BAR: ["Desemprego neutro", "%"], S: ["Câmbio", "R$/US$, média do tri"],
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
  SHK_L_Z_BAR: "câmbio real de equilíbrio", SHK_UNR_GAP: "hiato do desemprego", SHK_UNR_BAR: "desemprego neutro",
  SHK_DLA_CAP: "capital", SHK_DLA_FT_BAR: "força de trabalho de tendência", SHK_L_FT_GAP: "desvio da força de trabalho",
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
  ["Tendências", { rho_g: "persistência da produtividade de tendência", g_ss: "crescimento potencial de longo prazo (% a.a.)", rho_tar: "persistência da meta percebida", rho_prem: "persistência do prêmio de risco", prem_ss: "prêmio de risco de longo prazo (p.p.)", rho_dz: "persistência da tendência do câmbio real", dz_ss: "tendência do câmbio real de longo prazo (% a.a.)" }],
  ["Fiscal", { rho_prim: "persistência do primário estrutural", f_div: "reação do primário à dívida", f_cic: "componente cíclico do primário (zerado)", div_ss: "DBGG de longo prazo (% do PIB)", prim_ss: "primário que estabiliza a dívida (% do PIB)", f_prem: "prêmio por p.p. de dívida acima da de longo prazo", f_prim: "prêmio por p.p. de primário abaixo do que estabiliza a dívida" }],
  ["Expectativas", { c_cred: "deslocamento da meta percebida pela inflação acima dela" }],
  ["Crédito", { rho_spr: "persistência do hiato do spread", c_spr: "resposta do spread ao juro real" }],
  ["Função de produção", { alfa: "participação do capital", lam_u: "emprego por p.p. de desemprego neutro (%)", rho_k: "persistência do crescimento do capital", c_k: "resposta do capital ao hiato", rho_ft: "persistência da força de trabalho de tendência", gft_ss: "força de trabalho de longo prazo (% a.a.)", rho_ftg: "persistência do desvio da força de trabalho" }],
  ["Desemprego e capacidade", { tau1: "persistência do hiato do desemprego", tau2: "Okun: hiato do desemprego por 1% de hiato", kappa: "utilização da capacidade por 1% de hiato", rho_nuci: "persistência da NUCI de equilíbrio", nuci_ss: "NUCI de longo prazo (%)" }],
  ["EUA", { rho_yrw: "persistência do hiato", rho_pirw: "persistência do CPI", pirw_ss: "CPI de longo prazo (%)", rho_rsrw: "suavização do Fed", rho_rrrw: "persistência do neutro", rrrw_ss: "juro neutro de longo prazo (%)" }],
];

// ------------------------------------------------------------------ estado
let E = null;            // última vintage
let INDICE = null;
let CASA = null;         // rodada vigente
let CASA_FOCUS = null;   // Focus guardado no congelamento da vintage vigente
const SATS = [];          // satélites: {chave, info, ficha, ed: {independente, condicionado}, hist}
let USO_SAT = {};          // avaliação ex post das sugestões aplicadas, por satélite
let TELA = null;         // rodada aberta na tela da casa: {arquivo, vig, d, est, foc}
let BASE = null;         // vintage aberta na tela do modelo base
let tunes = [];
let historico = [];
let ultimo = null;       // resultado da sua versão
let salvoEm = null, falhouSalvar = false, recuperado = false;
const charts = {};
const cacheJson = {};
const prefs = Object.assign({ horizonte: "2016Q1", compCasa: "nada", compRod: "nada", periodoRod: "tri", anoBase: null, tema: null, comp: "base", casa: true, soTunadas: false, ano: null, def: "mercado", sat: null, satModo: "independente", leque: true, decVar: "D4L_CPI", decModo: "contrib" }, lerLocal(CHAVE_PREFS) || {});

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
const ultHist = (est = E) => anoDe(est.ultimo_trimestre) - (est.ultimo_trimestre.endsWith("Q4") ? 0 : 1);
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
const comb = (proj, est) => Object.fromEntries(["D4L_CPI", "RS", "S"].map((k) => [k, est.hist[k].concat(proj[k])]));
const anualBase = (est = E) => completo(est.anual_base, est.anual_mercado_base || anualMercado(est.trimestres_hist.concat(est.trimestres_proj), comb(est.base, est), est.mercado_conhecido?.anos));
function anualCasa(r = CASA, est = E) {
  if (!r) return null;
  return completo(r.anual, r.anual_mercado || anualMercado(est.trimestres_hist.concat(r.trimestres_proj), comb(r.projecao, est)));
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
  ligarSugestoes();
  $$("[data-def]").forEach(seletorDef);
  ligarHorizonte();
  ligarLeque();
  if (INDICE.casa) await abrirCasa(INDICE.casa); else visao();
  BASE = E;
  telaBase();
  parcial();
  satelites();
  metodo();
  recalcular({ salvar: false });
  listaRodadas();
  irPara(location.hash.slice(1) || "visao", false);
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => {
    Object.keys(charts).forEach((k) => { charts[k].destroy(); delete charts[k]; });
    $$(".graficos").forEach((g) => (g.innerHTML = ""));
    pintarGraficos();
    if (prefs.sat) abrirSatelite(false);
  });
}
const pintarGraficos = () => { graficosVisao(); graficosBase(); graficosMontar(); };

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
  const ordem = ["ipca", "alimentos", "administrados", "servicos", "pib", "atividade", "trabalho", "copom", "cambio", "credito", "curva", "igp", "safra", "contas_externas", "fiscal", "externo", "mundo", "hiato", "recessao", "petroleo", "combustiveis", "eletricidade"];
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
    $("#avisos").innerHTML = `<div class="alerta aviso fina"><p><b>${falhas.length === 1 ? "Uma fonte não veio atualizada" : `${falhas.length} fontes não vieram atualizadas`}</b> nesta vintage: ${falhas.map(([k]) => esc(k)).join(", ")}. <a href="#metodo">Detalhes</a></p></div>`;
  }
}

// =================================================================== abas
const ABAS = ["visao", "montar", "base", "satelites", "rodadas", "metodo"];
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
  if (alvo?.startsWith("sat-")) {   // endereço direto de um satélite: #sat-cambio
    const S = SATS.find((x) => x.chave === alvo.slice(4));
    if (S) { prefs.sat = S.chave; prefs.tema = temaDe(S); satelites(); }
    aba = alvo = "satelites";
  }
  if (!ABAS.includes(alvo)) {
    el = alvo ? document.getElementById(alvo) : null;
    aba = el?.closest(".aba")?.id || "visao";
  }
  $$(".abas button").forEach((b) => {
    const at = b.dataset.aba === aba;
    b.setAttribute("aria-selected", at);
    b.tabIndex = at ? 0 : -1;
    if (at) { const n = b.parentElement; n.scrollLeft = Math.min(n.scrollLeft, b.offsetLeft - n.offsetLeft - 12) + Math.max(0, b.offsetLeft - n.offsetLeft + b.offsetWidth + 12 - n.clientWidth - Math.min(n.scrollLeft, b.offsetLeft - n.offsetLeft - 12)); }
  });
  $$(".aba").forEach((a) => a.classList.toggle("ativa", a.id === aba));
  $("#avisos").hidden = ["visao", "rodadas"].includes(aba);   // o aviso é da vintage, não da casa congelada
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
function faixasDe(serie, trimestres, est = E) {
  const dpBase = est.leque_base?.bandas;
  if (!dpBase || !serie) return null;
  const out = {};
  for (const v of Object.keys(dpBase)) {
    if (!serie[v]) continue;
    const d = {};
    for (const n of [70, 90]) {
      const z = NIVEIS[n];
      const lado = (sg) => trimestres.map((q, i) => {
        const k = est.trimestres_proj.indexOf(q), x = serie[v][i];
        if (k < 0 || !ok(x)) return null;
        return exibir(est, v, paraModelo(est, v, x) + sg * z * dpBase[v].dp[k]);
      });
      d[n] = { inferior: lado(-1), superior: lado(1) };
    }
    out[v] = d;
  }
  return out;
}

function eixo(est, linhas) {
  const i0 = Math.max(0, est.trimestres_hist.indexOf(prefs.horizonte));
  const hist = est.trimestres_hist.slice(i0), fim = hist.at(-1);
  const proj = [...new Set(linhas.flatMap((l) => l.trimestres))].filter((q) => q > fim).sort();
  return { i0, rotulos: hist.concat(proj), proj, nh: hist.length };
}
function limparGraficos(alvo) {
  Object.keys(charts).filter((k) => k.startsWith(`${alvo.slice(1)}-`)).forEach((k) => { charts[k].destroy(); delete charts[k]; });
  $(alvo).innerHTML = "";
}

// Linha de projeção ligada ao último ponto do histórico
const serieProj = (rotulos, nh, histUlt, mapa) => rotulos.map((q, i) => (i === nh - 1 ? histUlt : i < nh ? null : mapa[q] ?? null));

// est: vintage do histórico; linhas: [{rotulo, cor, serie, trimestres, marcas, fino, tracejado}], a primeira
// é a principal e dá as referências (meta, neutro…) na projeção; faixa: {bandas, trimestres, cor} ou null
function desenhar(alvo, { est, grafs, linhas, faixa = null }) {
  if (!window.Chart) { $(alvo).innerHTML = "<p class='vazio'>Biblioteca de gráficos indisponível.</p>"; return; }
  const C = cores();
  const { i0, rotulos, proj, nh } = eixo(est, linhas);
  const anos = new Set(rotulos.map(anoDe)).size;
  const passo = anos > 14 ? 4 : anos > 8 ? 2 : 1;
  const box = $(alvo);
  const mapa = (l, v) => Object.fromEntries(l.trimestres.map((q, i) => [q, l.serie[v]?.[i]]));
  for (const g of grafs) {
    if (!est.hist[g.v]) continue;      // variável que a vintage ainda não tinha
    const id = `${alvo.slice(1)}-${g.v}`;
    const hist = est.hist[g.v].slice(i0);
    const ds = [{ label: "histórico", data: hist.concat(proj.map(() => null)), borderColor: C.hist, borderWidth: 1.6, leg: "" }];
    for (const [rv, rt, rc, estilo] of g.refs || []) {
      if (!est.hist[rv]) continue;
      const mr = mapa(linhas[0], rv);
      ds.push({ label: rt, data: est.hist[rv].slice(i0).concat(proj.map((q) => mr[q] ?? null)), borderColor: C[rc], borderWidth: rc === "ref" ? 1.1 : 1.2,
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
    for (const x of linhas) {
      if (!x.serie?.[g.v]) continue;
      const d = { label: x.rotulo, data: serieProj(rotulos, nh, hist[nh - 1], mapa(x, g.v)), borderColor: C[x.cor], borderWidth: x.fino || x.tracejado ? 1.5 : 2.2,
        borderDash: x.tracejado ? [5, 4] : undefined, leg: x.tracejado ? "tracejado" : "" };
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
            filter: (c) => c.parsed.y != null && !c.dataset.faixa && !(c.dataset.label !== "histórico" && c.dataIndex === c.chart.options.plugins.projecao.inicio),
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
    el.onchange = () => { prefs.leque = el.checked; salvarPrefs(); $$("[data-leque]").forEach((o) => (o.checked = prefs.leque)); pintarGraficos(); };
  });
}

function ligarHorizonte() {
  $$("[data-horizonte]").forEach((el) => seletor(el, HORIZONTES, prefs.horizonte, (v) => {
    prefs.horizonte = v; salvarPrefs();
    $$("[data-horizonte]").forEach((o) => $$("button", o).forEach((b) => b.setAttribute("aria-checked", b.dataset.v === v)));
    pintarGraficos();
  }));
}

// ============================================================ tabela anual
// comps: [{rotulo, linhas, tipo: "valor" | "dif"}]: linhas menores abaixo do valor principal
function tabelaAnual(linhas, { anoMin, comps = [], modoDif = false, anoMax = Infinity, colunas = cols(), est = E }) {
  const uh = ultHist(est);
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

// ============================================================ blocos comuns
// Uma tela mostra uma rodada ou uma vintage sobre o histórico de uma vintage `est`.
const celBase = (m, a, k, d, f = 1) => (ok(m[a]?.[k]) ? fmt(m[a][k] * f, d) : "–");

const dataCurta = (d) => d.split("-").reverse().join("/");

// Indicadores do ano: valor principal, faixa de 70% e linhas de comparação
// `con`: mercado_conhecido da vintage ou da rodada; onde o dado já existe, não há faixa
function kpisHtml(ano, linhas, dpAnual, comps = [], con = null) {
  const sabe = con?.anos?.[ano] || {};
  const p = porAno(linhas)[ano] || {}, dps = porAno(dpAnual)[ano] || {}, z70 = NIVEIS[70];
  const cm = comps.map((c) => ({ ...c, l: porAno(c.linhas)[ano] || {} }));
  return (KPIS_DEF[prefs.def] || KPIS_DEF.mercado).map(({ k, t, u, d, nota }) => {
    const ls = cm.filter((c) => ok(c.l[k])).map((c) => `<span><i class="pt ${c.cls}"></i>${esc(c.rotulo)}</span><span>${fmt(c.l[k], d)}</span><span>${ok(p[k]) ? `<span class="delta">${sinal(c.l[k] - p[k], d)}</span>` : ""}</span>`);
    return `<div class="kpi"><div class="rot"><span><b>${t}</b> ${ano}</span><span>${nota}</span></div>
      <div class="valor">${fmt(p[k], d)}<small>${u === "%" ? "%" : " " + u}</small></div>
      ${k in sabe ? `<div class="faixa-kpi">${k === "cambio_dez" ? (sabe.cambio_ate ? `PTAX até ${dataCurta(sabe.cambio_ate)}` : "já conhecido") : "já conhecida"}</div>` : ok(dps[k]) && ok(p[k]) && dps[k] > 0 ? `<div class="faixa-kpi" title="Faixa de 70% do modelo: incerteza do estado atual e dos choques futuros">70%: ${fmt(p[k] - z70 * dps[k], d)} a ${fmt(p[k] + z70 * dps[k], d)}</div>` : ""}
      ${ls.length ? `<div class="linhas">${ls.join("")}</div>` : ""}</div>`;
  }).join("");
}

// Contas derivadas (blocos/): `j` da tela; `jb`, opcional, abaixo de cada valor com o rótulo `rot`
const BLOCOS_J = [
  ["inflacao_grupos", "Inflação por grupo (dezembro sobre dezembro, %)", [["alim", "Alimentação no domicílio"], ["ind", "Industriais"], ["serv", "Serviços"], ["adm", "Administrados"], ["livres", "Livres"]]],
  ["demanda_oferta", "Demanda e oferta (crescimento da média anual, %)", [["consumo", "Consumo das famílias"], ["governo", "Consumo do governo"], ["fbcf", "Investimento"],
    ["exportacoes", "Exportações"], ["importacoes", "Importações"], ["agro", "Agropecuária"], ["industria", "Indústria"], ["servicos", "Serviços"]]],
  ["contas_fiscais", "Contas fiscais (4º trimestre, 12 meses, % do PIB; + = superávit)", [["primario", "Primário"], ["meta_gc", "Meta do governo central"], ["juros", "Juros nominais"],
    ["nominal", "Resultado nominal"], ["divida", "Dívida bruta"], ["primario_rs", "Primário (R$ bi)"],
    ["receita_rs", "Arrecadação federal (R$ bi)"], ["receita_pib", "Arrecadação federal (% do PIB)"],
    ["liquida_rs", "Receita líquida do governo central (R$ bi)"], ["liquida_pib", "Receita líquida (% do PIB)"]]],
  ["juros_mercado", "Juros de mercado (fim do ano, % a.a.)", [["pre_1a", "Prefixado 1 ano"], ["pre_2a", "Prefixado 2 anos"], ["pre_5a", "Prefixado 5 anos"]]],
  ["contas_externas", "Contas externas (4 trimestres até o 4º, % do PIB)", [["bc", "Balança de bens"], ["tc", "Transações correntes"], ["idp", "Investimento direto"],
    ["nfe", "Necessidade de financiamento"], ["tc_usd", "Transações correntes (US$ bi)"]]],
  ["energia", "Energia (crescimento anual, %)", [["diesel", "Demanda de diesel"], ["otto", "Demanda do ciclo Otto"], ["carga", "Carga de energia"],
    ["gasolina_ipca", "Gasolina no IPCA"], ["diesel_ipca", "Diesel no IPCA"]]],
];
function jusanteHtml(j, jb, rot) {
  const tab = (cols, mapas) => {
    const as = [...new Set(mapas.flatMap(([m]) => Object.keys(m)).map(Number))].sort((a, b) => a - b).slice(0, 4);
    if (!as.length) return "";
    return `<div class="rolagem"><table><thead><tr><th>Ano</th>${cols.map((c) => `<th>${c[1]}</th>`).join("")}</tr></thead><tbody>${
      as.map((a) => `<tr><td>${a}</td>${cols.map(([k, , d = 1, f = 1, im = 0]) => `<td>${celBase(mapas[im][0], a, k, d, f)}${jb ? `<span class="dif">${esc(rot)} ${celBase(mapas[im][1], a, k, d, f)}</span>` : ""}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
  };
  let h = tab([["pib_nominal", "PIB nominal (R$ tri)", 2, 1e-3], ["nominal", "PIB nominal (%)"], ["deflator", "Deflator (%)"], ["media", "Desemprego médio (%)", 1, 1, 1], ["t4", "Desemprego 4º tri (%)", 1, 1, 1]],
    [[porAno(j.pib_nominal), porAno(jb?.pib_nominal)], [porAno(j.trabalho?.anual), porAno(jb?.trabalho?.anual)]]);
  for (const [chave, titulo, cs] of BLOCOS_J) {
    const t = tab(cs.map(([k, r]) => [k, r, k === "meta_gc" ? 2 : 1]), [[porAno(j[chave]?.anual), porAno(jb?.[chave]?.anual)]]);
    if (t) h += `<div class="sat-sub">${titulo}</div>${t}`;
  }
  return h;
}
function notaJusante(est, casa) {
  const ins = est?.jusante_insumos || {};
  const spread = ins.pib_nominal ? `deflator = IPCA médio do ano + ${fmt(ins.pib_nominal.spread, 2)} p.p. (mediana ${ins.pib_nominal.janela.join("–")} da diferença entre deflator e IPCA médio), a partir do PIB nominal de ${ins.pib_nominal.ultimo_ano} (IBGE, via SGS)` : "";
  const sat = ins.trabalho?.satelite && Object.keys(ins.trabalho.satelite).length
    ? `satélite de trabalho (edição ${ins.trabalho.satelite_edicao}) em ${Object.keys(ins.trabalho.satelite).map(qlab).join(" e ")}, depois ` : "";
  const okun = ins.trabalho ? `desemprego pelo ${sat}lei de Okun do modelo sobre o hiato ${casa ? "da casa" : "da base"}, a partir do último dado (${qlab(ins.trabalho.ultimo)}: ${fmt(ins.trabalho.unr.at(-1), 1)}%)` : "";
  const grupos = ins.inflacao_grupos ? "grupos do IPCA pela divisão do núcleo e do não-núcleo do modelo, com as diferenças entre grupos voltando à média histórica" : "";
  const demanda = ins.demanda_oferta ? `componentes do PIB por elasticidades ao PIB, ao câmbio real e ao hiato dos EUA (não somam o PIB)${ins.demanda_oferta.safra ? `, com a agropecuária de ${Object.keys(ins.demanda_oferta.safra.va).map(qlab).join(" e ")} pelo satélite de safra (edição ${ins.demanda_oferta.safra.edicao})` : ""}` : "";
  const juros = ins.juros_mercado ? `prefixados = Selic média projetada no prazo + prêmio de prazo do satélite de curva (${ins.juros_mercado.mes}), voltando à média histórica` : "";
  const externas = ins.contas_externas ? `contas externas com as razões ao PIB em dólares de ${qlab(ins.contas_externas.ultimo)} paradas, câmbio e PIB nominal da projeção` : "";
  const fiscal = ins.contas_fiscais ? `primário e dívida do modelo; juros nominais = ${fmt(ins.contas_fiscais.k, 2)} × dívida média × Selic média (razão média ${ins.contas_fiscais.janela.map(qlab).join("–")})${ins.contas_fiscais.receita ? `; arrecadação federal com elasticidade de ${fmt(ins.contas_fiscais.receita.elasticidade, 2)} ao PIB nominal${ins.contas_fiscais.liquida ? ` e receita líquida do governo central, de ${fmt(ins.contas_fiscais.liquida.elasticidade, 2)}` : ""}, sem efeito no primário` : ""}` : "";
  const energia = ins.energia ? `demanda de diesel, ciclo Otto e carga de energia pelas elasticidades ao PIB${ins.energia.precos_edicao ? `, preços de combustíveis do satélite (IPCA de ${ins.energia.precos_edicao})` : ""}` : "";
  const ps = [spread, okun, grupos, demanda, fiscal, juros, externas, energia].filter(Boolean);
  return `Blocos a jusante, que não voltam para o modelo${ps.length ? `: ${ps.join("; ")}` : ""}.`;
}
// Cenários para clientes (blocos/cenarios.toml), só em rodada congelada
const cenariosHtml = (cen, cartao) => Object.values(cen || {}).map((c) => {
  const tab = `<div class="rolagem"><table><thead><tr><th></th><th style="text-align:left">Unidade</th>${c.anos.map((a) => `<th>${a}</th>`).join("")}</tr></thead><tbody>${
    c.linhas.map((l) => `<tr><td>${esc(l.rotulo)}</td><td style="text-align:left" class="sutil">${esc(l.unidade)}</td>${l.valores.map((v) => `<td>${ok(v) ? fmt(v, l.decimais) : "–"}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
  return cartao ? `<article class="cartao"><h3>Cenário para clientes: ${esc(c.nome)}</h3><p class="nota" style="margin-top:0">${esc(c.descricao)}</p>${tab}</article>`
    : `<p class="nota"><b>${esc(c.nome)}</b> · ${esc(c.descricao)}</p>${tab}`;
}).join("");

const notaDef = () => " IPCA: dezembro sobre dezembro (dessazonalizado). PIB: crescimento da média anual, como no IBGE (sem ajuste sazonal). " + (prefs.def !== "modelo"
  ? "Selic: meta no fim do ano; câmbio: média de dezembro (conceitos do Focus), estimados das médias trimestrais do modelo, salvo onde o dado já existe. Realizado: PIB do IBGE, meta Selic e PTAX. Médias anuais para referência."
  : "Selic e câmbio: média do 4º tri, como o modelo projeta. O Focus só aparece na definição do mercado.");
const anosProjecao = (est) => (est.anual_base || []).map((l) => l.ano).filter((a) => a > ultHist(est)).slice(0, 4);

function seletorDef(el) {
  seletor(el, [["mercado", "Definição do mercado"], ["modelo", "Do modelo"]], prefs.def, (v) => {
    prefs.def = v; salvarPrefs();
    $$("[data-def]").forEach((o) => $$("button", o).forEach((b) => b.setAttribute("aria-checked", b.dataset.v === v)));
    if (TELA) { kpis(); alertaRevisao(); tabelaVisao(); }
    kpisBase(); tabelaBase(); if (ultimo) { tabelaMontar(); resumoAnual(); }
  });
}

// ========================================================= projeção da casa
// Abre uma rodada congelada na tela da casa. A vigente usa o histórico de hoje;
// as antigas, o da vintage em que foram congeladas.
async function abrirCasa(arquivo) {
  const info = (INDICE.rodadas || []).find((r) => r.arquivo === arquivo) || {};
  const vig = arquivo === INDICE.casa;
  const d = await json(`data/rodadas/${arquivo}`);
  const [est, foc] = await Promise.all([
    vig ? E : json(`data/vintages/${d.base_vintage}.json`).catch(() => E),
    info.focus ? json(`data/rodadas/${info.focus}`).catch(() => null) : null,
  ]);
  TELA = { arquivo, vig, d, est, foc };
  visao();
}

function visao() {
  const rs = (INDICE.rodadas || []).slice().reverse();
  const sel = $("#sel-rodada");
  $("#casa-corpo").hidden = !TELA;
  sel.closest("label").hidden = $("#sel-comp-casa").hidden = !TELA;
  if (!TELA) {
    $("#sub-visao").innerHTML = `Ainda não há projeção da casa congelada. <a href="#montar">Monte a primeira rodada</a> a partir do <a href="#base">modelo base</a> e das sugestões dos satélites.`;
    return;
  }
  const { d, est, foc, vig } = TELA;
  sel.innerHTML = rs.map((r) => `<option value="${esc(r.arquivo)}">${esc(r.rodada)} · ${dataBr(r.congelado_em)}${r.arquivo === INDICE.casa ? " · vigente" : ""} · ${r.n_tunes} tunes${r.nota ? ` · ${esc(r.nota.length > 40 ? r.nota.slice(0, 39) + "…" : r.nota)}` : ""}</option>`).join("");
  sel.value = TELA.arquivo;
  sel.onchange = () => abrirCasa(sel.value).catch((e) => toast(e.message));
  $("#sub-visao").innerHTML = `Rodada <b>${esc(d.rodada)}</b>${vig ? " (vigente)" : ""}, de ${esc(d.autor)}, congelada em ${dataBr(d.congelado_em, false)} sobre a vintage ${esc(d.base_vintage)}. <a href="#rodadas" id="ver-rodada">Todas as variáveis, tunes e CSV</a>`;
  $("#ver-rodada").onclick = () => { abrirRodada(TELA.arquivo, false); };
  const comps = [["nada", "Só a casa"], ["base", vig ? "Com a base de hoje" : "Com a base da época"], ...(foc ? [["focus", "Com o Focus"]] : [])];
  if (!comps.some(([c]) => c === prefs.compCasa)) prefs.compCasa = "nada";
  seletor($("#sel-comp-casa"), comps, prefs.compCasa, (v) => { prefs.compCasa = v; salvarPrefs(); pintarCasa(); });
  const anos = anosProjecao(est);
  if (!anos.includes(Number(prefs.ano))) prefs.ano = anos[Math.min(1, anos.length - 1)];
  seletor($("#sel-ano"), anos.map((a) => [String(a), String(a)]), String(prefs.ano), (v) => { prefs.ano = Number(v); salvarPrefs(); kpis(); });
  limparGraficos("#graf-visao");
  pintarCasa();
  const cen = $("#cenarios-clientes");
  cen.innerHTML = cenariosHtml(d.cenarios, true);
}

function pintarCasa() {
  kpis(); alertaRevisao(); graficosVisao(); tabelaVisao();
  const { d, est } = TELA, box = $("#jusante");
  box.hidden = !d.jusante;
  if (d.jusante) box.innerHTML = `<h3>Contas derivadas</h3>${jusanteHtml(d.jusante, prefs.compCasa === "base" ? est.jusante_base : null, "base")}<p class="nota">${notaJusante(est, true)}</p>`;
}

// Comparação escolhida, nas tabelas e nos indicadores
function compsCasa() {
  const { est, foc } = TELA;
  if (prefs.compCasa === "base") return [{ cls: "base", rotulo: "base", linhas: anualBase(est), tipo: "valor" }];
  if (prefs.compCasa === "focus" && foc) return [{ cls: "focus", rotulo: "Focus", linhas: focusLinhas(foc), tipo: "valor" }];
  return [];
}
// Ano a ano da rodada: realizado da vintage da tela, projeção da rodada
function linhasCasa({ d, est } = TELA) {
  const uh = ultHist(est), c = porAno(anualCasa(d, est));
  return anualBase(est).map((l) => (l.ano > uh && c[l.ano] ? c[l.ano] : l));
}
function kpis() { $("#kpis").innerHTML = kpisHtml(Number(prefs.ano), anualCasa(TELA.d, TELA.est), TELA.d.leque?.anual_dp || TELA.est.leque_base?.anual_dp, compsCasa(), TELA.d.mercado_conhecido); }
function tabelaVisao() {
  $("#tabela-visao").innerHTML = tabelaAnual(linhasCasa(), { anoMin: ultHist(TELA.est) - 1, comps: compsCasa(), est: TELA.est });
  $("#nota-tabela-visao").textContent = `Projeção da casa (rodada ${TELA.d.rodada}).${prefs.compCasa === "nada" ? "" : prefs.compCasa === "base" ? " Abaixo, a base do modelo." : " Abaixo, o Focus do congelamento."}${notaDef()}`;
}

// IPCA do ano corrente: o que a projeção exige dos meses que faltam
const MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"];
function checaIpca(linhas, est = E) {
  const a = est.mercado_conhecido?.ipca_ano, x = a && ipcaExigido(porAno(linhas)[a.ano]?.ipca, a);
  if (!x) return null;
  const meses = MESES.slice(12 - a.faltam);
  return { ...x, texto: `o IPCA de ${a.ano} em ${fmt(porAno(linhas)[a.ano].ipca, 1)}% exige ${fmt(x.exigido, 2)}% em ${meses.join(meses.length > 2 ? ", " : " e ")} (até ${MESES[11 - a.faltam]}, ${fmt(a.acumulado, 2)}%; média dos dez anos anteriores ${a.faltam === 1 ? "para o mês" : "para esses meses"}, ${fmt(a.media, 2)}%)` };
}

// Só na vigente: o que mudou desde o congelamento. Compara a base de hoje com a
// base da época (não com a casa: a diferença entre elas são os tunes) e a casa
// com o que já se sabe.
async function alertaRevisao() {
  const box = $("#alerta-revisao"), tela = TELA;
  if (!tela.vig) { box.innerHTML = ""; return; }
  const epoca = E.vintage === CASA.base_vintage ? E : await json(`data/vintages/${CASA.base_vintage}.json`).catch(() => null);
  if (TELA !== tela) return;
  const uh = ultHist(), sabe = E.mercado_conhecido?.anos || {};
  const b = porAno(anualBase()), v = porAno(epoca && anualBase(epoca)), c = porAno(anualCasa());
  const nomes = { ipca: "IPCA", pib: "PIB", selic_4t: "Selic 4º tri", cambio_4t: "câmbio 4º tri", selic_fim: "Selic fim do ano", cambio_dez: "câmbio de dezembro" };
  const chaves = prefs.def === "modelo" ? ["ipca", "pib", "selic_4t", "cambio_4t"] : ["ipca", "pib", "selic_fim", "cambio_dez"];
  const motivos = [];
  for (let a = uh + 1; a <= uh + 3; a++) for (const k of chaves) {
    const dc = k.startsWith("cambio") ? 2 : k === "selic_fim" ? 2 : 1;
    if (sabe[a] && k in sabe[a]) {
      const df = sabe[a][k] - c[a]?.[k];
      if (ok(df) && Math.abs(df) >= 0.1) motivos.push(`${nomes[k]} ${a}: a casa tem ${fmt(c[a][k], dc)}, e o dado já conhecido é ${fmt(sabe[a][k], dc)}${k === "cambio_dez" && sabe[a].cambio_ate ? ` (PTAX até ${dataCurta(sabe[a].cambio_ate)})` : ""}`);
      continue;
    }
    const df = b[a]?.[k] - v[a]?.[k];
    if (ok(df) && Math.abs(df) >= LIMITE_REVISAO[k]) motivos.push(`${nomes[k]} ${a}: a base do modelo foi de ${fmt(v[a][k], dc)} para ${fmt(b[a][k], dc)} (${sinal(df, dc)})`);
  }
  const x = checaIpca(anualCasa());
  if (x?.fora) motivos.push(x.texto);
  const vs = INDICE.vintages || [];
  const novas = Math.max(0, vs.length - 1 - vs.indexOf(CASA.base_vintage));
  box.innerHTML = motivos.length
    ? `<div class="alerta aviso"><h4>Vale revisar a projeção da casa</h4>
        <ul>${motivos.slice(0, 6).map((m) => `<li>${esc(m)}</li>`).join("")}</ul>
        <div class="botoes"><button type="button" id="revisar">Revisar a partir da casa</button><span class="nota" style="margin:0">Avisa quando a base muda desde o congelamento (IPCA e PIB 0,3 p.p.; Selic 0,5 p.p.; câmbio R$ 0,15) ou quando a casa contraria um dado já conhecido.</span></div></div>`
    : prefs.compCasa === "base" && epoca
      ? `<div class="alerta ok"><p>${novas ? `A base do modelo não mudou de forma relevante desde o congelamento (${novas} vintage${novas === 1 ? " nova" : "s novas"}).` : "A casa já usa a vintage mais recente."} A diferença entre casa e base são os tunes.</p></div>` : "";
  $("#revisar")?.addEventListener("click", () => { carregarTunesDe(CASA, "casa vigente"); history.replaceState(null, "", "#montar"); irPara("montar"); });
}

function graficosVisao() {
  if (!TELA) return;
  const { d, est } = TELA;
  const b = d.leque?.bandas || faixasDe(d.projecao, d.trimestres_proj, est);
  const linhas = [{ rotulo: "casa", cor: "casa", serie: d.projecao, trimestres: d.trimestres_proj }];
  if (prefs.compCasa === "base") linhas.push(linhaBase(est));
  desenhar("#graf-visao", { est, grafs: GRAFS, linhas, faixa: b ? { bandas: b, trimestres: d.trimestres_proj, cor: "casa" } : null });
  historia("#hist-visao", decCasa());
}
const linhaBase = (est) => ({ rotulo: "base do modelo", cor: "base", serie: est.base, trimestres: est.trimestres_proj, tracejado: true });

function decCasa() {
  const { d, est } = TELA;
  if (!est.decomposicao) return null;
  let proj = d.decomposicao;
  if (!proj && d.trimestres_proj.join() === est.trimestres_proj.join()) {
    try { const pr = projetar(est, d.tunes || []); proj = decompor(est, pr.E, pr.EA); } catch { proj = null; }
  }
  return proj ? { hist: est.decomposicao, proj, trimestres: d.trimestres_proj, rotulo: "casa" } : null;
}

// ============================================================== modelo base
// A vintage pura: sem tunes, sem casa e sem sugestões
async function abrirBase(v) {
  BASE = v === E.vintage ? E : await json(`data/vintages/${v}.json`);
  telaBase();
}

// O que cada vintage mudou na base (qpm/publicar.py: mudou_a_base)
const NOME_ANUAL = { ipca: "IPCA", pib: "PIB", selic_4t: "Selic", cambio_4t: "câmbio" };
function mudouVint(v) {
  const m = INDICE.vintages_resumo?.[v]?.mudou;
  if (!m) return "primeira";
  return m.length ? m.map((x) => { const d = x.chave === "cambio_4t" ? 2 : 1; return `${NOME_ANUAL[x.chave]} ${x.ano} ${fmt(x.de, d)} → ${fmt(x.para, d)}`; }).join(", ") : "base igual à anterior";
}

function telaBase() {
  const sel = $("#sel-vintage");
  const todas = $("#vint-todas");
  todas.checked = !!prefs.vintTodas;
  todas.onchange = () => { prefs.vintTodas = todas.checked; salvarPrefs(); telaBase(); };
  const mostra = (v) => prefs.vintTodas || v === E.vintage || v === BASE.vintage || v === CASA?.base_vintage || mudouVint(v) !== "base igual à anterior";
  sel.innerHTML = (INDICE.vintages || []).slice().reverse().filter(mostra).map((v) => `<option value="${esc(v)}">${esc(v)}${v === E.vintage ? " · mais recente" : ""}${v === CASA?.base_vintage ? " · base da casa" : ""} · ${mudouVint(v)}</option>`).join("");
  sel.value = BASE.vintage;
  sel.onchange = () => abrirBase(sel.value).catch((e) => toast(e.message));
  $("#sub-base").innerHTML = `O cenário do modelo com os dados da vintage <b>${esc(BASE.vintage)}</b> (até ${qlab(BASE.ultimo_trimestre)}, gerada em ${dataBr(BASE.gerado_em)}), sem julgamento: nenhum tune, nada da casa nem dos satélites nas trajetórias.`;
  const anos = anosProjecao(BASE);
  if (!anos.includes(Number(prefs.anoBase))) prefs.anoBase = anos[Math.min(1, anos.length - 1)];
  seletor($("#sel-ano-base"), anos.map((a) => [String(a), String(a)]), String(prefs.anoBase), (v) => { prefs.anoBase = Number(v); salvarPrefs(); kpisBase(); });
  limparGraficos("#graf-base"); limparGraficos("#graf-tend");
  kpisBase(); mudou(); equilibrios(); graficosBase(); tabelaBase();
  const box = $("#jusante-base");
  box.hidden = !BASE.jusante_base;
  if (BASE.jusante_base) box.innerHTML = `<h3>Contas derivadas</h3>${jusanteHtml(BASE.jusante_base)}<p class="nota">${notaJusante(BASE, false)}</p>`;
}
function kpisBase() { if (BASE) $("#kpis-base").innerHTML = kpisHtml(Number(prefs.anoBase), anualBase(BASE), BASE.leque_base?.anual_dp, [], BASE.mercado_conhecido); }
function tabelaBase() {
  if (!BASE) return;
  $("#tabela-base").innerHTML = tabelaAnual(anualBase(BASE), { anoMin: ultHist(BASE) - 1, est: BASE });
  $("#nota-tabela-base").textContent = "Cenário base do modelo, sem julgamento." + notaDef();
}
function graficosBase() {
  if (!BASE) return;
  const faixa = BASE.leque_base ? { bandas: BASE.leque_base.bandas, trimestres: BASE.trimestres_proj, cor: "base" } : null;
  const linhas = [{ ...linhaBase(BASE), tracejado: false }];
  desenhar("#graf-base", { est: BASE, grafs: GRAFS, linhas, faixa });
  desenhar("#graf-tend", { est: BASE, grafs: GRAFS_TEND, linhas, faixa });
  historia("#hist-base", BASE.decomposicao && BASE.decomposicao_base ? { hist: BASE.decomposicao, proj: BASE.decomposicao_base, trimestres: BASE.trimestres_proj, rotulo: "base" } : null);
}

// Tendências estimadas pelo filtro: hoje, na projeção e no longo prazo (parâmetro)
function equilibrios() {
  const P = BASE.parametros || {};
  const nomes = { RR_BAR: "Juro real neutro (%)", DLA_GDP_BAR: "Crescimento potencial (%)", L_Z_BAR: "Câmbio real de equilíbrio", PREM: "Prêmio de risco (p.p.)", D4L_CPI_TAR: "Meta percebida (%)", PRIM: "Primário estrutural (% PIB)", DIV: "Dívida bruta (% PIB)" };
  const ls = [["RR_BAR", null], ["DLA_GDP_BAR", "g_ss"], ["L_Z_BAR", null], ["PREM", "prem_ss"], ["D4L_CPI_TAR", null], ["PRIM", "prim_ss"], ["DIV", "div_ss"]].filter(([v]) => BASE.hist[v]);
  const tp = BASE.trimestres_proj, cols = [3, tp.length - 1];
  $("#equilibrios").innerHTML = `<table><thead><tr><th></th><th>${qlab(BASE.ultimo_trimestre)}</th>${cols.map((i) => `<th>${qlab(tp[i])}</th>`).join("")}<th>Longo prazo</th></tr></thead><tbody>${
    ls.map(([v, p]) => `<tr><td style="white-space:normal" title="${esc(rotuloVar(v, BASE))}">${nomes[v]}</td><td>${fmt(BASE.hist[v].at(-1), 1)}</td>${cols.map((i) => `<td class="proj">${fmt(BASE.base[v]?.[i], 1)}</td>`).join("")}<td class="sutil">${p && ok(P[p]) ? fmt(P[p], 1) : "–"}</td></tr>`).join("")}</tbody></table>`;
}

function mudou() {
  const m = BASE.mudancas;
  const box = $("#mudou .corpo");
  if (!m) { box.innerHTML = "<p class='vazio'>Nada para comparar nesta vintage.</p>"; return; }
  const rot = { L_GDP_GAP: "Hiato do produto", RR_BAR: "Juro neutro", L_Z_GAP: "Hiato do câmbio real", DLA_GDP_BAR: "Crescimento potencial" };
  let h = `<p class="nota" style="margin-top:0">Contra a vintage ${esc(m.vintage_anterior)}. ${m.trimestres_novos?.length ? `<span class="selo casa">novo: ${m.trimestres_novos.map(qlab).join(", ")}</span>` : "Sem trimestre novo: mudaram dados revisados ou parciais."}</p>`;
  const est = Object.entries(m.ultimo_trimestre || {});
  const relev = est.filter(([, d]) => Math.abs(d.revisao) >= 0.005);
  if (est.length) {
    h += `<div class="rolagem"><table><thead><tr><th>Estimativa em ${qlab(est[0][1].trimestre)}</th><th>Agora</th><th>Antes</th><th>Revisão</th></tr></thead><tbody>${
      est.map(([v, d]) => `<tr><td>${rot[v] || v}</td><td>${fmt(d.novo)}</td><td class="sutil">${fmt(d.anterior)}</td><td>${Math.abs(d.revisao) >= 0.005 ? `<b>${sinal(d.revisao)}</b>` : "<span class='sutil'>0</span>"}</td></tr>`).join("")}</tbody></table></div>`;
    if (!relev.length) h += "<p class='nota'>Nenhuma revisão relevante nas estimativas do último trimestre.</p>";
  }
  const uh = ultHist(BASE);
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
    const val = ok(s.valor) ? `<b>${fmt(s.valor, s.rotulo.includes("R$") ? 3 : 2)}</b> <span class="sutil">média de ${s.meses.join(", ")}${s.ate ? `; até ${dataCurta(s.ate)}, e a última cotação nos dias que faltam no trimestre` : ""}</span>`
      : s.valores.map((v, i) => `<b>${fmt(v)}</b> <span class="sutil">${s.meses[i]}</span>`).join(" · ");
    return `<tr><td>${esc(s.rotulo)}</td><td style="text-align:left;white-space:normal">${val}</td></tr>`;
  }).join("");
  const naBase = E.borda?.trimestres?.includes(p.trimestre)
    ? " Selic, câmbio, Brent e expectativas do Focus deles já entram na base do modelo (borda irregular, ADR 0043); o IPCA mensal fica para os tunes e os satélites."
    : "";
  box.innerHTML = `<p class="nota" style="margin-top:0">Meses de ${qlab(p.trimestre)} já divulgados, para apoiar os tunes do trimestre.${naBase}</p><div class="rolagem"><table>${linhas}</table></div>`;
}

// ======================================================= história (choques)
const DEC_VARS = { D4L_CPI: "IPCA 12 meses", D4L_CPIX: "Núcleo 12 meses", RS: "Selic", RR_GAP: "Hiato do juro real",
  L_GDP_GAP: "Hiato do produto", L_Z_GAP: "Hiato do câmbio real", D4L_GDP: "PIB, 4 trimestres" };
const COR_GRUPO = ["#4e79a7", "#f28e2b", "#e15759", "#76b7b2", "#59a14f", "#edc948", "#b07aa1", "#ff9da7", "#9c755f"];

function historia(alvo, d) {
  const box = $(alvo);
  if (!box) return;
  box.hidden = !d;
  if (!d || !window.Chart) return;
  const id = `${alvo.slice(1)}-canvas`;
  {
    const sel = $("[data-dec-var]", box);
    sel.innerHTML = Object.entries(DEC_VARS).filter(([v]) => d.hist.variaveis.includes(v)).map(([v, t]) => `<option value="${v}">${esc(t)}</option>`).join("");
    sel.onchange = () => { prefs.decVar = sel.value; salvarPrefs(); pintarGraficos(); };
  }
  const sel = $("[data-dec-var]", box);
  if (!d.hist.variaveis.includes(prefs.decVar)) prefs.decVar = d.hist.variaveis[0];
  sel.value = prefs.decVar;
  seletor($("[data-dec-modo]", box), [["contrib", "Contribuições"], ["tunes", `${d.rotulo[0].toUpperCase() + d.rotulo.slice(1)} − base`]], prefs.decModo,
    (m) => { prefs.decModo = m; salvarPrefs(); pintarGraficos(); });
  const v = prefs.decVar, grupos = d.hist.grupos, modo = d.rotulo === "base" ? "contrib" : prefs.decModo;
  $("[data-dec-modo]", box).hidden = d.rotulo === "base";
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

// ================================================================= montar
function salvarRascunho() {
  const okk = gravarLocal(CHAVE_RASCUNHO, { vintage: E.vintage, tunes, rodada: $("#f-rodada").value, autor: $("#f-autor").value, nota: $("#f-nota").value });
  salvoEm = okk ? new Date() : null; falhouSalvar = !okk;
}

// Nome livre para a rodada: o mês e, se já houver, o número seguinte (2026-12-2)
const nomeRepetido = (n) => (INDICE.rodadas || []).some((r) => r.rodada === n);
function proximaRodada() {
  const mes = E.vintage.slice(0, 7);
  let n = (INDICE.rodadas || []).filter((r) => String(r.rodada).startsWith(mes)).length + 1;
  while (n > 1 && nomeRepetido(`${mes}-${n}`)) n += 1;
  return n === 1 ? mes : `${mes}-${n}`;
}

function carregarRascunho() {
  $("#f-rodada").value = proximaRodada();
  const r = lerLocal(CHAVE_RASCUNHO);
  if (!r) return;
  const antes = (r.tunes || []).length;
  tunes = (r.tunes || []).filter((t) => E.trimestres_proj.includes(t.trimestre) && E.tunaveis[t.var]);
  recuperado = tunes.length > 0;
  if (r.autor) $("#f-autor").value = r.autor;
  if (r.nota) $("#f-nota").value = r.nota;
  if (r.rodada && r.vintage === E.vintage && !nomeRepetido(r.rodada)) $("#f-rodada").value = r.rodada;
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
    if (origem) existente.origem = origem;
    else if (motivo == null && existente.origem) { delete existente.origem; existente.motivo = ""; } // editado à mão: julgamento, com motivo próprio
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
  graficosMontar();
  tabelaMontar();
  resumoAnual();
  resumoOrigens();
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

// Choque que quase sempre é erro de digitação: avisa na hora e, sem motivo, não deixa fechar
const DP_ABSURDO = 6;
const absurdo = (t) => Math.abs(choqueTune(t) ?? 0) > DP_ABSURDO;
const absurdosSemMotivo = () => tunes.filter((t) => absurdo(t) && !String(t.motivo || "").trim());
const textoAbsurdo = (t) => `${rotulo(t.var)} de ${fmt(Number(t.valor), dec(t.var))} em ${qlab(t.trimestre)} exige um choque de ${fmt(Math.abs(choqueTune(t)), 0)} desvios-padrão.`;

// O ano, sempre à vista enquanto se mexe no trimestre
function resumoAnual() {
  const box = $("#resumo-anual");
  if (!ultimo) return;
  const s = porAno(completo(ultimo.anual, ultimo.mercado)), b = porAno(anualBase());
  const cs = (KPIS_DEF[prefs.def] || KPIS_DEF.mercado);
  box.innerHTML = anosProjecao(E).slice(0, 3).map((a) => `<span class="ano"><b>${a}</b>${cs.map(({ k, t: rot, d, nota }) => {
    const df = s[a]?.[k] - b[a]?.[k];
    return `<span title="${esc(rot)}, ${esc(nota)}; ao lado, a diferença contra a base"><small>${rot}</small> ${fmt(s[a]?.[k], d)}${ok(df) && Math.abs(df) >= 0.5 * 10 ** -d ? `<i class="${df > 0 ? "num-mais" : "num-menos"}">${sinal(df, d)}</i>` : ""}</span>`;
  }).join("")}</span>`).join("");
}

// De onde vem a sua versão: tunes e efeito por origem, e o que ficou de fora
const nomeOrigem = (k) => {
  if (k === "julgamento") return "Julgamento";
  const [sat, ...r] = k.split("|"), S = SATS.find((x) => x.chave === sat);
  return [(S?.ficha?.nome || sat).split(/[:(]/)[0].trim(), ...r].join(" · ");
};
function resumoOrigens() {
  const box = $("#origens"), or = ultimo?.origens || {}, qs = E.trimestres_proj;
  const anos = anosProjecao(E).slice(0, 3).filter((a) => qs.includes(`${a}Q4`)), iq = anos.map((a) => qs.indexOf(`${a}Q4`));
  const ks = Object.keys(or);
  const cel = (o, v, i) => { const x = o[v][i]; return `<td>${Math.abs(x) < 0.05 ? "<span class='sutil'>0</span>" : `<span class="${x > 0 ? "num-mais" : "num-menos"}">${sinal(x, 1)}</span>`}</td>`; };
  let h = "";
  if (ks.length) {
    const peso = (o) => Math.max(...["D4L_CPI", "RS"].flatMap((v) => iq.map((i) => Math.abs(o[v][i]))));
    h = `<div class="rolagem"><table><thead><tr><th>Origem</th><th>Tunes</th>${["IPCA", "Selic"].flatMap((r) => anos.map((a) => `<th>${r} ${a}</th>`)).join("")}<th></th></tr></thead><tbody>${
      ks.sort((a, b) => peso(or[b]) - peso(or[a])).map((k) => {
        const ts = tunes.filter((t) => chaveOrigem(t) === k), vars = [...new Set(ts.map((t) => rotulo(t.var)))];
        const novas = k !== "julgamento" && ts.some((t) => listaSug().some((x) => chaveOrigem(x) === k && x.var === t.var && x.trimestre === t.trimestre && !sugUsada(x)));
        return `<tr><td>${esc(nomeOrigem(k))}<span class="dif">${esc(vars.join(", "))}${novas ? " · <b>há edição mais nova</b>" : ""}</span></td><td>${ts.length}</td>${["D4L_CPI", "RS"].flatMap((v) => iq.map((i) => cel(or[k], v, i))).join("")}<td><button type="button" class="sec mini" data-tirar="${esc(k)}">Retirar</button></td></tr>`;
      }).join("")}</tbody></table></div><p class="nota">Efeito sobre a base no 4º trimestre, em p.p. As parcelas somam o efeito total dos tunes.</p>`;
  }
  // Sugestões do primeiro trimestre que não entraram: é onde o satélite tem mais informação
  const q0 = qs[0], usadas = new Set(tunes.map((t) => t.origem?.satelite).filter(Boolean)), vistas = new Set();
  const fora = listaSug().filter((t) => t.trimestre === q0 && t.origem.modo !== "condicionado" && !usadas.has(t.origem.satelite) && !vistas.has(t.origem.satelite + t.var) && vistas.add(t.origem.satelite + t.var))
    .map((t) => ({ t, sua: ultimo?.serie?.[t.var]?.[0] })).filter(({ t, sua }) => ok(sua) && Math.abs(t.valor - sua) >= 0.01 * Math.max(1, Math.abs(sua)));
  if (fora.length) h += `<div class="sat-sub">Satélites não usados em ${qlab(q0)}</div><div class="rolagem"><table><thead><tr><th>Satélite</th><th style="text-align:left">Variável</th><th>Sugere</th><th>Sua versão</th><th></th></tr></thead><tbody>${
    fora.map(({ t, sua }) => `<tr><td>${esc(t.curto)}${t.status === "nao_passa" ? "<span class='dif'>não passa na avaliação</span>" : ""}</td><td style="text-align:left">${esc(rotulo(t.var))}</td><td>${fmt(t.valor, dec(t.var))}</td><td>${fmt(sua, dec(t.var))}</td><td><button type="button" class="sec mini" data-ver="${t.var}">Ver na grade</button></td></tr>`).join("")}</tbody></table></div>`;
  box.innerHTML = h || "<p class='vazio'>Sem tunes: sua versão é a base do modelo.</p>";
  $$("[data-ver]", box).forEach((b) => b.addEventListener("click", () => {
    prefs.soTunadas = false; $("#so-tunadas").checked = false;
    abertas.add(b.dataset.ver); grade();
    $(`#grade [data-sv="${b.dataset.ver}"]`)?.scrollIntoView({ behavior: "smooth", block: "center" });
  }));
  $$("[data-tirar]", box).forEach((b) => b.addEventListener("click", () => {
    const k = b.dataset.tirar, n = tunes.length;
    guardar(); tunes = tunes.filter((t) => chaveOrigem(t) !== k); recalcular();
    toast(`${nomeOrigem(k)}: ${n - tunes.length} tune(s) retirado(s).`, { rotulo: "Desfazer", fn: desfazer });
  }));
}

function barraEstado() {
  const n = tunes.length;
  const altos = tunes.filter((t) => Math.abs(choqueTune(t) ?? 0) > 2).length;
  const semMotivo = tunes.filter((t) => !String(t.motivo || "").trim()).length;
  const partes = [`<b>${n}</b> tune${n === 1 ? "" : "s"}`];
  if (altos) partes.push(`<span class="alto">${altos} acima de 2 dp</span>`);
  if (semMotivo) partes.push(`${semMotivo} sem motivo`);
  if (salvoEm) partes.push(`rascunho salvo neste navegador às ${salvoEm.toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" })}`);
  else if (falhouSalvar) partes.push(`<span class="alto">o navegador não deixou salvar o rascunho: baixe o arquivo antes de sair</span>`);
  else if (recuperado) partes.push("rascunho recuperado deste navegador");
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
      h += `<tr><td class="rotulo" title="${esc(E.tunaveis[v].rotulo)} · choque: ${esc(NOME_CHOQUE[E.tunaveis[v].choque] || E.tunaveis[v].choque)}">${esc(nome)}<small>${esc(unid)}</small>${botaoSug(v)}</td>`;
      qs.forEach((q, i) => {
        const t = acharTune(v, q);
        const sua = ultimo?.serie?.[v]?.[i];
        const base = E.base[v]?.[i];
        const efeito = !t && ok(sua) && ok(base) && Math.abs(sua - base) >= 0.005;
        const cls = ["cel" + ini(q), t ? "tune" : efeito ? "efeito" : "", conflitos.has(v + "|" + q) || (t && absurdo(t)) ? "conflito" : ""].join(" ");
        const val = t ? Number(t.valor) : sua;
        const tit = `${nome} em ${qlab(q)} · base ${fmt(base, 2)}${t ? ` · tune ${fmt(val, dec(v))}` : ""}${efeito ? ` · sua versão ${fmt(sua, 2)}` : ""}`;
        h += `<td class="${cls}" data-v="${v}" data-q="${q}" tabindex="0" title="${esc(tit)}"><span>${fmt(val, 2)}</span></td>`;
      });
      h += "</tr>" + linhasSug(v);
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
    const tn = mudou && acharTune(v, q);
    if (tn && absurdo(tn)) toast(`${textoAbsurdo(tn)} Confira o valor.`, { rotulo: "Desfazer", fn: desfazer, duracao: 10000 });
    else if (msg) toast(msg, { rotulo: "Desfazer", fn: desfazer });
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
      while (r && /grupo|sugl/.test(r.className)) r = mov[0] > 0 ? r.nextElementSibling : r.previousElementSibling;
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
  if (!tunes.length) { box.innerHTML = "<p class='vazio'>Sem tunes: sua versão é igual à base do modelo. Clique numa célula da grade ou abra as sugestões de uma variável.</p>"; return; }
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

// Sugestões dos satélites, uma linha por fonte (satélite, modo e opção) sob a variável
let SUG = null;
const abertas = new Set();   // variáveis com as sugestões à mostra
function listaSug() {
  if (SUG) return SUG;
  const todas = [];
  for (const S of SATS) for (const [modo, ed] of Object.entries(S.ed)) {
    if (!ed?.sugestoes?.length) continue;
    const nome = S.ficha?.nome || ed.nome || S.chave, cond = modo === "condicionado" ? " · condicionado à casa" : "";
    for (const t of ed.sugestoes) todas.push({ ...t, grupo: nome + cond + (t.opcao ? ` · opção ${t.opcao}` : ""), curto: nome.split(/[:(]/)[0].trim() + (cond ? " · condicionado" : "") + (t.opcao ? ` · ${t.opcao}` : ""), status: statusSat(ed),
      origem: { satelite: S.chave, edicao: ed.edicao ?? ed.origem ?? null, modo, ...(t.opcao ? { opcao: t.opcao } : {}) } });
  }
  return (SUG = todas.filter((t) => E.trimestres_proj.includes(t.trimestre) && E.tunaveis[t.var]));
}
const sugUsada = (t) => { const x = acharTune(t.var, t.trimestre); return !!x && Math.abs(Number(x.valor) - t.valor) < 1e-6; };
const aplicarSug = (t) => definirTune(t.var, t.trimestre, t.valor, `${t.fonte}${t.detalhe || t.meses ? ` (${t.detalhe || t.meses})` : ""}`, t.origem);

// Aplica as sugestões da lista ou, se todas já estão aplicadas, retira esses tunes
function alternarSug(ls, nome) {
  guardar();
  if (ls.every(sugUsada)) {
    const fora = new Set(ls.map((t) => acharTune(t.var, t.trimestre)));
    tunes = tunes.filter((t) => !fora.has(t));
    recalcular();
    toast(`${nome}: ${fora.size} tune${fora.size === 1 ? "" : "s"} retirado${fora.size === 1 ? "" : "s"}.`, { rotulo: "Desfazer", fn: desfazer });
    return;
  }
  const msgs = ls.map(aplicarSug).filter(Boolean);
  recalcular();
  toast(`${nome}: ${ls.length} sugest${ls.length === 1 ? "ão aplicada" : "ões aplicadas"}.${msgs.length ? " " + [...new Set(msgs)].join(" ") : ""}`, { rotulo: "Desfazer", fn: desfazer });
}

const sugDaVar = (v) => listaSug().filter((t) => t.var === v);
function botaoSug(v) {
  const ls = sugDaVar(v);
  if (!ls.length) return "";
  const n = new Set(ls.map((t) => t.grupo)).size, ap = ls.filter(sugUsada).length;
  return `<button type="button" class="sug-b${ap ? " usada" : ""}" data-sv="${v}" aria-expanded="${abertas.has(v)}" title="Sugestões dos satélites para ${esc(rotulo(v))}">${n} sugest${n === 1 ? "ão" : "ões"}${ap ? " ✓" : ""}</button>`;
}
function linhasSug(v) {
  if (!abertas.has(v)) return "";
  const todas = listaSug(), ls = sugDaVar(v);
  return [...new Set(ls.map((t) => t.grupo))].map((g) => {
    const da = ls.filter((t) => t.grupo === g), doGrupo = todas.filter((t) => t.grupo === g);
    const porQ = Object.fromEntries(da.map((t) => [t.trimestre, t]));
    const varias = new Set(doGrupo.map((t) => t.var)).size > 1;
    const st = da[0].status, rotSt = { passa: "passa na avaliação", nao_passa: "não passa na avaliação", premissa: "premissa oficial" }[st];
    return `<tr class="sugl"><td class="rotulo" title="${esc(g)} · ${rotSt}"><i class="ponto-av ${st}" role="img" aria-label="${rotSt}"></i>${esc(da[0].curto)}
      <span class="acoes"><button type="button" class="sec" data-sl="${esc(g)}" data-de="${v}">${da.every(sugUsada) ? "Retirar" : "Aplicar"}</button>${varias ? `<button type="button" class="sec" data-sg="${esc(g)}">${doGrupo.every(sugUsada) ? "Retirar grupo" : `Grupo (${doGrupo.length})`}</button>` : ""}</span></td>${
      E.trimestres_proj.map((q) => {
        const t = porQ[q], ini = q.endsWith("Q1") ? " ano-ini" : "";
        if (!t) return `<td class="cels${ini}"></td>`;
        const b = t.banda, us = sugUsada(t);
        const tit = `${g}: ${rotulo(v)} em ${qlab(q)}, ${fmt(t.valor, dec(v))}${b ? `, banda de 90% de ${fmt(b[0], 1)} a ${fmt(b[1], 1)}` : ""} · ${t.fonte || ""}${t.detalhe || t.meses ? ` (${t.detalhe || t.meses})` : ""}${us ? " · aplicada; clique para retirar" : " · clique para aplicar"}`;
        return `<td class="cels${ini}"><button type="button" class="sv${us ? " usada" : ""}" data-si="${todas.indexOf(t)}" title="${esc(tit)}" aria-label="${esc(tit)}">${fmt(t.valor, 2)}${b ? `<small>${fmt(b[0], 1)} a ${fmt(b[1], 1)}</small>` : ""}</button></td>`;
      }).join("")}</tr>`;
  }).join("");
}
function ligarSugestoes() {
  const chk = $("#todas-sug");
  const vars = () => [...new Set(listaSug().map((t) => t.var))];
  const marcar = () => { chk.checked = vars().length > 0 && vars().every((v) => abertas.has(v)); };
  $("#grade").addEventListener("click", (ev) => {
    const b = ev.target.closest("button");
    if (!b) return;
    if (b.dataset.sv) { const v = b.dataset.sv; abertas.has(v) ? abertas.delete(v) : abertas.add(v); marcar(); grade(); $(`#grade [data-sv="${v}"]`)?.focus(); return; }
    if (b.dataset.si) { const t = listaSug()[Number(b.dataset.si)]; alternarSug([t], `${rotulo(t.var)} em ${qlab(t.trimestre)}`); $(`#grade [data-si="${b.dataset.si}"]`)?.focus(); return; }
    if (b.dataset.sl) alternarSug(sugDaVar(b.dataset.de).filter((t) => t.grupo === b.dataset.sl), rotulo(b.dataset.de));
    else if (b.dataset.sg) alternarSug(listaSug().filter((t) => t.grupo === b.dataset.sg), b.dataset.sg);
  });
  chk.addEventListener("change", () => { abertas.clear(); if (chk.checked) vars().forEach((v) => abertas.add(v)); grade(); });
}

function graficosMontar() {
  if (!ultimo) return;
  const marcas = {};
  for (const t of tunes) (marcas[t.var] = marcas[t.var] || []).push(t.trimestre);
  const linhas = [{ rotulo: "sua versão", cor: "sua", serie: ultimo.serie, trimestres: E.trimestres_proj, marcas }, linhaBase(E)];
  if (CASA && prefs.casa) linhas.push({ rotulo: "casa vigente", cor: "casa", serie: CASA.projecao, trimestres: CASA.trimestres_proj, fino: true });
  const fx = ultimo.leque ? { bandas: ultimo.leque.bandas, trimestres: E.trimestres_proj, cor: "sua" } : null;
  desenhar("#graf-montar", { est: E, grafs: GRAFS, linhas, faixa: fx });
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
  const rodada = $("#f-rodada").value.trim() || proximaRodada();
  itens.push(["", `Rodada ${esc(rodada)} sobre a vintage ${esc(E.vintage)}, com ${tunes.length} tune${tunes.length === 1 ? "" : "s"}.`]);
  if (nomeRepetido(rodada)) itens.push(["pendente", `Já existe uma rodada chamada ${esc(rodada)}. Sugestão: ${proximaRodada()}.`]);
  absurdosSemMotivo().forEach((t) => itens.push(["erro", `${textoAbsurdo(t)} Corrija o valor ou escreva o motivo.`]));
  const semMotivo = tunes.filter((t) => !String(t.motivo || "").trim()).length;
  if (semMotivo) itens.push(["pendente", `${semMotivo} tune(s) sem motivo.`]);
  const altos = tunes.filter((t) => Math.abs(choqueTune(t) ?? 0) > 2);
  if (altos.length) itens.push(["pendente", `${altos.length} tune(s) com choque acima de 2 dp (${altos.map((t) => `${rotulo(t.var)} ${qlab(t.trimestre)}`).join(", ")}): vale explicar na nota.`]);
  const x = ultimo && checaIpca(completo(ultimo.anual, ultimo.mercado));
  if (x) itens.push([x.fora ? "pendente" : "", x.texto[0].toUpperCase() + x.texto.slice(1) + "."]);
  if (!$("#f-nota").value.trim()) itens.push(["pendente", "A nota está vazia: ela abre o relatório da rodada."]);
  $("#checklist").innerHTML = itens.map(([c, t]) => `<li class="${c}">${t}</li>`).join("");
}

function arquivoRodada() {
  const autor = $("#f-autor").value.trim();
  const rodada = $("#f-rodada").value.trim() || proximaRodada();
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

function baixarArquivo(nome, texto, tipo = "application/json") {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([texto], { type: tipo }));
  a.download = nome; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}

function podeFechar() {
  checklist();
  const erros = validar(E, tunes);
  if (!$("#f-autor").value.trim()) erros.push("Preencha o autor.");
  if (absurdosSemMotivo().length) erros.push(`${textoAbsurdo(absurdosSemMotivo()[0])} Corrija o valor ou escreva o motivo.`);
  if (erros.length) { toast(erros[0]); $("#fechar").scrollIntoView({ behavior: "smooth" }); return false; }
  return true;
}

// ============================================================== satélites
const temaDe = (S) => S.ficha?.tema || "Outros";
const sugere = (S) => (S.ficha?.ponte?.variaveis || []).length > 0;   // sem variáveis na ponte = monitora ou alimenta blocos

function satelites() {
  const box = $("#temas-sat");
  if (!SATS.length) { box.innerHTML = ""; $("#grupos-sat").innerHTML = "<div class='cartao'><p class='vazio'>Nenhum satélite publicou edição ainda.</p></div>"; return; }
  const ordem = INDICE.temas || [];
  const temas = [...new Set(SATS.map(temaDe))].sort((a, b) => ((ordem.indexOf(a) + 1) || 99) - ((ordem.indexOf(b) + 1) || 99));
  if (!temas.includes(prefs.tema)) prefs.tema = temas[0];
  box.innerHTML = temas.map((t) => `<button type="button" role="tab" aria-selected="${t === prefs.tema}" tabindex="${t === prefs.tema ? 0 : -1}" data-t="${esc(t)}">${esc(t)} <span class="sutil">${SATS.filter((S) => temaDe(S) === t).length}</span></button>`).join("");
  $$("button", box).forEach((b) => b.addEventListener("click", () => { prefs.tema = b.dataset.t; prefs.sat = null; salvarPrefs(); satelites(); $("#temas-sat [aria-selected=true]")?.focus(); }));
  box.onkeydown = (ev) => {
    if (!["ArrowLeft", "ArrowRight"].includes(ev.key)) return;
    ev.preventDefault();
    const i = temas.indexOf(prefs.tema);
    $$("button", box)[(i + (ev.key === "ArrowRight" ? 1 : -1) + temas.length) % temas.length].click();
  };
  const doTema = SATS.filter((S) => temaDe(S) === prefs.tema);
  const cartao = (S) => {
    const ed = S.ed.independente || S.ed.condicionado;
    return `<button type="button" class="rodada-card" data-s="${esc(S.chave)}"><span class="t">${esc(S.ficha?.nome || S.chave)}</span>
      <span class="r">${esc(ed?.resumo?.[0] || S.ficha?.pergunta || "")}</span>
      <span class="d">${SELO_SAT[statusSat(ed)]}${S.ed.condicionado ? " <span class='selo casa'>condicionado</span>" : ""} edição ${esc(ed?.edicao ?? ed?.origem ?? "–")} · ${dataBr(ed?.gerado_em, false)}</span></button>`;
  };
  const grupo = (titulo, ls) => (ls.length ? `<div class="sat-grupo"><div class="sat-sub">${titulo}</div><div class="sat-cartoes">${ls.map(cartao).join("")}</div></div>` : "");
  $("#grupos-sat").innerHTML = grupo("Sugerem tunes ao QPM", doTema.filter(sugere)) + grupo("Monitoram ou alimentam as contas derivadas", doTema.filter((S) => !sugere(S)));
  $$("#grupos-sat .rodada-card").forEach((b) => b.addEventListener("click", () => { prefs.sat = b.dataset.s; salvarPrefs(); abrirSatelite(true); }));
  if (!doTema.some((S) => S.chave === prefs.sat)) prefs.sat = null;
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
  $$("#grupos-sat .rodada-card").forEach((b) => b.setAttribute("aria-current", b.dataset.s === prefs.sat));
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
    ev.preventDefault();
    abertas.clear();
    listaSug().filter((t) => t.origem.satelite === S.chave).forEach((t) => abertas.add(t.var));
    grade();
    history.replaceState(null, "", "#montar"); irPara("montar", false);
    const alvo = $("#grade [data-sv][aria-expanded=true]")?.closest("tr") || $("#grade");
    setTimeout(() => alvo.scrollIntoView({ behavior: "smooth", block: "center" }), 50);
  }));
  if (rolar) box.scrollIntoView({ behavior: "smooth", block: "start" });
}

// ================================================================ rodadas
function listaRodadas() {
  const rs = (INDICE.rodadas || []).slice().reverse();
  const box = $("#lista-rodadas");
  if (!rs.length) { box.innerHTML = "<div class='cartao'><p class='vazio'>Nenhuma rodada congelada ainda.</p></div>"; $("#detalhe-rodada").innerHTML = ""; return; }
  box.innerHTML = rs.map((r) => `<button type="button" class="rodada-card" data-a="${esc(r.arquivo)}">
    <div class="t">${esc(r.rodada)} ${r.arquivo === INDICE.casa ? "<span class='selo casa'>vigente</span>" : ""}</div>
    <div class="d">${esc(r.autor)} · ${dataBr(r.congelado_em)}</div>
    <div class="d">vintage ${esc(r.base_vintage)} · ${r.n_tunes} tune${r.n_tunes === 1 ? "" : "s"}</div>${r.nota ? `<div class="d nota-rodada">${esc(r.nota)}</div>` : ""}</button>`).join("");
  $$(".rodada-card", box).forEach((b) => b.addEventListener("click", () => abrirRodada(b.dataset.a, true)));
}

// Todas as variáveis do QPM, na ordem da tela da rodada; as que faltarem vão em "Outras"
const GRUPOS_VAR = [
  ["Inflação e expectativas", ["D4L_CPI", "D4L_CPIX", "DLA_CPI", "DLA_CPIX", "DLA_CPIN", "D4L_CPI_TAR", "D4L_CPI_META", "E12", "W_E12"]],
  ["Juros e crédito", ["RS", "RR", "RR_BAR", "RR_GAP", "SPR", "SPR_GAP", "MCI", "PREM"]],
  ["Atividade", ["D4L_GDP", "DLA_GDP", "L_GDP_GAP", "DLA_GDP_BAR", "DLA_PTF_BAR", "DLA_CAP", "DLA_FT_BAR", "UNR_BAR"]],
  ["Câmbio e petróleo", ["S", "L_Z", "L_Z_BAR", "L_Z_GAP", "L_POIL"]],
  ["Fiscal", ["PRIM_T", "PRIM", "IMP", "DIV"]],
  ["EUA", ["RS_RW", "DLA_CPI_RW", "L_GDP_RW_GAP"]],
];
const rotuloVar = (v, est = E) => est.rotulos?.[v] || E.rotulos?.[v] || rotulo(v);
let RODADA = null;   // {arquivo, d, est, foc, aval, ant}

async function abrirRodada(arquivo, rolar) {
  const box = $("#detalhe-rodada");
  box.dataset.aberta = arquivo;
  $$("#lista-rodadas .rodada-card").forEach((b) => b.setAttribute("aria-current", b.dataset.a === arquivo));
  box.innerHTML = "<div class='cartao'><p class='vazio'>carregando…</p></div>";
  let d;
  try { d = await json(`data/rodadas/${arquivo}`); } catch (e) { box.innerHTML = `<div class='cartao'><p class='erros'>${esc(e.message)}</p></div>`; return; }
  const rs = INDICE.rodadas || [], i = rs.findIndex((r) => r.arquivo === arquivo), info = rs[i] || {};
  const [foc, est, aval, ant] = await Promise.all([
    info.focus ? json(`data/rodadas/${info.focus}`).catch(() => null) : null,
    json(`data/vintages/${d.base_vintage}.json`).catch(() => null),
    json(`data/avaliacoes/${arquivo.replace(".resultado.json", ".json")}`).catch(() => null),
    i > 0 ? json(`data/rodadas/${rs[i - 1].arquivo}`).catch(() => null) : null,
  ]);
  const antEst = ant && !ant.anual_mercado ? await json(`data/vintages/${ant.base_vintage}.json`).catch(() => null) : est || E;
  if (box.dataset.aberta !== arquivo) return;   // outra rodada foi aberta enquanto esta carregava
  RODADA = { arquivo, info, d, est: est || E, foc, aval, ant, antEst: antEst || E, semBase: !est };
  telaRodada();
  if (rolar && matchMedia("(max-width: 1080px)").matches) box.scrollIntoView({ behavior: "smooth", block: "start" });
}

// Referência da comparação: trajetórias por trimestre, tabela anual e contas derivadas
function refRodada() {
  const { d, est, foc, ant, antEst, semBase } = RODADA;
  const mapa = (serie, tri) => (v, q) => serie?.[v]?.[tri.indexOf(q)];
  if (prefs.compRod === "base" && !semBase) return { rotulo: "base", valor: mapa(est.base, est.trimestres_proj), anual: anualBase(est), jus: est.jusante_base };
  if (prefs.compRod === "hoje") return { rotulo: "hoje", valor: mapa(E.base, E.trimestres_proj), anual: anualBase(), jus: E.jusante_base };
  if (prefs.compRod === "anterior" && ant) return { rotulo: "anterior", valor: mapa(ant.projecao, ant.trimestres_proj), anual: anualCasa(ant, antEst), jus: ant.jusante };
  if (prefs.compRod === "focus" && foc) return { rotulo: "Focus", valor: () => null, anual: focusLinhas(foc), jus: null };
  return null;
}
function gruposVar(d) {
  const conhecidas = new Set(GRUPOS_VAR.flatMap(([, vs]) => vs));
  const outras = Object.keys(d.projecao).filter((v) => !conhecidas.has(v));
  return GRUPOS_VAR.map(([g, vs]) => [g, vs.filter((v) => d.projecao[v])]).concat(outras.length ? [["Outras", outras]] : []).filter(([, vs]) => vs.length);
}

// Trajetórias com o realizado do ano corrente, para as médias anuais
function serieCompleta(v) {
  const { d, est } = RODADA, h = est.hist[v] || [];
  const n = est.trimestres_hist.filter((q) => q < d.trimestres_proj[0]).length;
  return [est.trimestres_hist.slice(0, n).concat(d.trimestres_proj), h.slice(0, n).concat(d.projecao[v])];
}
function tabelaVars(ref) {
  const { d, est } = RODADA, modo = prefs.periodoRod;
  const dif = (x, y) => (ref && ok(x) && ok(y) ? (Math.abs(x - y) >= 0.005 ? `<span class="dif">${sinal(x - y, 2)}</span>` : `<span class="dif">0</span>`) : "");
  let cab, linha;
  if (modo === "tri") {
    const tunado = new Set(d.tunes.map((t) => t.var + t.trimestre));
    cab = d.trimestres_proj.map(qlab);
    linha = (v) => d.trimestres_proj.map((q, i) => { const x = d.projecao[v][i], t = tunado.has(v + q); return `<td>${t ? `<span class="marca-tune" title="fixado por tune">${fmt(x, 2)}</span>` : fmt(x, 2)}${dif(x, ref?.valor(v, q))}</td>`; });
  } else {
    const anos = [...new Set(d.trimestres_proj.map(anoDe))];
    cab = anos;
    linha = (v) => {
      const [tri, val] = serieCompleta(v), m = porAnoSerie(tri, val);
      const r = ref ? porAnoSerie(tri, tri.map((q, i) => (q < d.trimestres_proj[0] ? val[i] : ref.valor(v, q)))) : {};
      return anos.map((a) => `<td>${fmt(m[a]?.[modo], 2)}${dif(m[a]?.[modo], r[a]?.[modo])}</td>`);
    };
  }
  return `<table class="tab-vars"><thead><tr><th>Variável</th>${cab.map((c) => `<th>${c}</th>`).join("")}</tr></thead><tbody>${
    gruposVar(d).map(([g, vs]) => `<tr class="grupo"><td colspan="${cab.length + 1}">${esc(g)}</td></tr>${vs.map((v) => `<tr><td>${esc(rotuloVar(v, est))}</td>${linha(v).join("")}</tr>`).join("")}`).join("")}</tbody></table>`;
}

function origemTune(t) {
  const o = t.origem;
  if (!o) return "<span class='sutil'>julgamento</span>";
  const S = SATS.find((x) => x.chave === o.satelite);
  return `${esc(S?.ficha?.nome || o.satelite)}<span class="dif">edição ${esc(o.edicao ?? "–")}${o.modo === "condicionado" ? " · condicionado" : ""}${o.opcao ? ` · ${esc(o.opcao)}` : ""}</span>`;
}
function tabelaTunes() {
  const { d, est, semBase } = RODADA;
  if (!d.tunes.length) return "<p class='vazio'>Sem tunes: a casa adotou a base do modelo.</p>";
  return `<table><thead><tr><th>Tri</th><th>Variável</th><th>Tune</th><th>Base</th><th>Choque</th><th style="text-align:left">Origem</th><th style="text-align:left">Motivo</th></tr></thead><tbody>${d.tunes.map((t) => {
    const i = d.trimestres_proj.indexOf(t.trimestre), b = semBase ? null : est.base?.[t.var]?.[i];
    const ch = (est.tunaveis?.[t.var] || E.tunaveis[t.var])?.choque, dp = est.desvios_choques?.[ch] ?? E.desvios_choques[ch];
    const z = ch && d.choques_usados?.[ch] && dp ? d.choques_usados[ch][i] / dp : null;
    return `<tr><td>${qlab(t.trimestre)}</td><td title="${esc(rotuloVar(t.var, est))}">${esc(rotulo(t.var))}${t.antecipado ? "<span class='dif'>antecipado</span>" : ""}</td><td><b>${fmt(Number(t.valor), dec(t.var))}</b></td>
      <td class="sutil">${fmt(b, 2)}${ok(b) ? `<span class="dif">${sinal(Number(t.valor) - b, 2)}</span>` : ""}</td><td class="${Math.abs(z ?? 0) > 2 ? "alto" : ""}">${ok(z) ? sinal(z, 1) + " dp" : "–"}</td>
      <td style="text-align:left">${origemTune(t)}</td><td class="quebra" style="text-align:left">${esc(t.motivo)}</td></tr>`;
  }).join("")}</tbody></table>`;
}

function telaRodada() {
  const box = $("#detalhe-rodada"), { arquivo, info, d, est, foc, aval, ant, semBase } = RODADA;
  const comps = [["nada", "Só a rodada"], ...(semBase ? [] : [["base", "Base da rodada"]]), ["hoje", "Base de hoje"], ...(ant ? [["anterior", "Rodada anterior"]] : []), ...(foc ? [["focus", "Focus"]] : [])];
  if (!comps.some(([c]) => c === prefs.compRod)) prefs.compRod = "nada";
  const ref = refRodada();
  const compA = ref ? [{ rotulo: ref.rotulo, linhas: ref.anual, tipo: "valor" }] : [];
  const anoMin = anoDe(d.trimestres_proj[0]);
  const jus = d.jusante ? jusanteHtml(d.jusante, ref?.jus, ref?.rotulo) : "";
  const cen = cenariosHtml(d.cenarios, false);
  const refTxt = { base: "a base do modelo na vintage da rodada", hoje: "a base do modelo com os dados de hoje", anterior: `a rodada anterior (${ant ? `${esc(ant.rodada)}, ${dataBr(ant.congelado_em, false)}` : ""})`, focus: "o Focus do dia do congelamento (só nas definições do mercado)" }[prefs.compRod];
  box.innerHTML = `<article class="cartao">
    <div class="sat-cab"><h3>Rodada ${esc(d.rodada)}</h3>${arquivo === INDICE.casa ? "<span class='selo casa'>vigente</span>" : ""}</div>
    <div class="sat-meta"><span>${esc(d.autor)}</span><span>congelada em ${dataBr(d.congelado_em)}</span><span>vintage <b>${esc(d.base_vintage)}</b></span><span>dados até ${qlab(d.ultimo_trimestre)}</span>${foc ? `<span>Focus de ${dataBr(foc.data, false)}</span>` : ""}</div>
    <div class="botoes" style="margin-top:0">
      <button type="button" id="ver-na-casa">Ver gráficos</button>
      ${info.relatorio ? `<a class="botao sec" href="data/rodadas/${esc(info.relatorio)}" target="_blank" rel="noopener">Relatório</a>` : ""}
      <button type="button" class="sec" id="csv-rodada">Baixar CSV</button>
      <button type="button" class="sec" id="usar-rodada">Usar como ponto de partida</button>
    </div>
    ${d.nota ? `<blockquote class="nota-rodada">${esc(d.nota).replace(/\n/g, "<br>")}</blockquote>` : ""}
    <div class="linha-controles" style="margin:14px 0 0"><div class="rolagem"><div class="seletor pequeno" id="sel-comp-rod" role="radiogroup" aria-label="Comparar com"></div></div></div>
    <p class="nota">${refTxt ? `Abaixo de cada valor: ${refTxt}. Nas trajetórias, a diferença (rodada menos referência).` : "Escolha uma referência para ver as diferenças."}</p>
  </article>
  <article class="cartao"><h3>Projeção anual: definições do mercado</h3><div class="rolagem">${tabelaAnual(anualCasa(d, est), { anoMin, comps: compA, colunas: COLS_DEF.mercado, est })}</div>
    <div class="sat-sub">Definições do modelo</div><div class="rolagem">${tabelaAnual(anualCasa(d, est), { anoMin, comps: prefs.compRod === "focus" ? [] : compA, colunas: COLS_DEF.modelo, est })}</div></article>
  <article class="cartao"><div class="cabeca-cartao"><h3>Todas as variáveis do modelo</h3><div class="seletor pequeno" id="sel-periodo" role="radiogroup" aria-label="Período"></div></div>
    <div class="rolagem">${tabelaVars(prefs.compRod === "focus" ? null : ref)}</div>
    <p class="nota"><span class="marca-tune">Laranja</span> = fixado por tune. Nas colunas por ano, o realizado do ano corrente entra na média; sem os quatro trimestres, o ano fica sem média.</p></article>
  <article class="cartao"><h3>Tunes <span class="sutil">· ${d.tunes.length}</span></h3><div class="rolagem">${tabelaTunes()}</div></article>
  ${jus ? `<article class="cartao"><h3>Contas derivadas</h3>${jus}</article>` : ""}
  ${cen ? `<article class="cartao"><h3>Cenários para clientes</h3>${cen}</article>` : ""}
  <article class="cartao">${avaliacaoHtml(aval)}</article>`;
  seletor($("#sel-comp-rod"), comps, prefs.compRod, (v) => { prefs.compRod = v; salvarPrefs(); telaRodada(); });
  seletor($("#sel-periodo"), [["tri", "Trimestre"], ["t4", "4º trimestre"], ["media", "Média do ano"]], prefs.periodoRod, (v) => { prefs.periodoRod = v; salvarPrefs(); telaRodada(); });
  $("#usar-rodada").addEventListener("click", () => { carregarTunesDe(d, `rodada ${d.rodada}`); history.replaceState(null, "", "#montar"); irPara("montar"); });
  $("#ver-na-casa").addEventListener("click", () => { history.replaceState(null, "", "#visao"); abrirCasa(arquivo).then(() => irPara("visao")).catch((e) => toast(e.message)); });
  $("#csv-rodada").addEventListener("click", () => baixarArquivo(arquivo.replace(".resultado.json", ".csv"), csvRodada(), "text/csv;charset=utf-8"));
}

// CSV longo com tudo o que o resultado congelado guarda (separador ; e vírgula decimal)
function csvRodada() {
  const { d, est, ant, semBase } = RODADA, L = [];
  const num = (v) => (typeof v === "number" ? (Number.isFinite(v) ? String(v).replace(".", ",") : "") : v ?? "");
  const cel = (v) => { const s = String(num(v)); return /[;"\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; };
  const add = (bloco, serie, rot, periodo, valor, base, anterior) => L.push([bloco, serie, rot, periodo, valor, base, anterior].map(cel).join(";"));
  for (const [v, s] of Object.entries(d.projecao)) d.trimestres_proj.forEach((q, i) => add("projecao", v, rotuloVar(v, est), q, s[i],
    semBase ? null : est.base?.[v]?.[est.trimestres_proj.indexOf(q)], ant?.projecao?.[v]?.[ant.trimestres_proj.indexOf(q)]));
  // Blocos aninhados: o caminho vira o nome da série; ano ou trimestre viram o período
  const plano = (bloco, x, serie, periodo) => {
    if (x == null) return;
    if (Array.isArray(x)) {
      if (x.every((y) => y !== null && typeof y === "object")) x.forEach((y) => { const p = y.ano ?? y.trimestre; plano(bloco, y, serie, p ?? periodo); });
      else x.forEach((y, i) => plano(bloco, y, serie, x.length === d.trimestres_proj.length ? d.trimestres_proj[i] : i + 1));
    } else if (typeof x === "object") {
      for (const [k, y] of Object.entries(x)) if (k !== "ano" && k !== "trimestre") plano(bloco, y, serie ? `${serie}.${k}` : k, periodo);
    } else add(bloco, serie, "", periodo, x);
  };
  for (const [k, x] of Object.entries(d)) {
    if (["projecao", "trimestres_proj", "tunes", "cenarios", "mercado_conhecido"].includes(k)) continue;
    if (x !== null && typeof x === "object") plano(k, x, "", ""); else add("rodada", k, "", "", x);
  }
  for (const c of Object.values(d.cenarios || {})) for (const l of c.linhas) c.anos.forEach((a, i) => add("cenarios", `${c.nome}: ${l.rotulo}`, l.unidade, a, l.valores[i]));
  for (const t of d.tunes) add("tunes", t.var, `${t.origem ? `${t.origem.satelite} ${t.origem.edicao ?? ""} ${t.origem.modo ?? ""} ${t.origem.opcao ?? ""}`.trim() : "julgamento"}${t.antecipado ? ", antecipado" : ""}: ${t.motivo || ""}`, t.trimestre, Number(t.valor));
  return "\ufeffbloco;serie;rotulo;periodo;valor;base_da_rodada;rodada_anterior\n" + L.join("\n") + "\n";
}

function avaliacaoHtml(a) {
  let h = `<h3>Avaliação ex post</h3>`;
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
    <div class="rolagem" style="max-height:420px"><table><thead><tr><th style="text-align:left">Vintage</th><th style="text-align:left">Gravada em</th><th style="text-align:left">O que mudou na base</th></tr></thead><tbody>${vs.map((v) => `<tr><td>${esc(v)}${v === E.vintage ? " <b>atual</b>" : ""}${CASA && v === CASA.base_vintage ? " · base da casa" : ""}</td><td style="text-align:left">${dataBr(INDICE.vintages_resumo?.[v]?.gerado_em)}</td><td style="text-align:left">${mudouVint(v)}</td></tr>`).join("")}</tbody></table></div>`;
}

iniciar();
