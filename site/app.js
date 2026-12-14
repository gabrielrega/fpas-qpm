import { calcular, validar } from "./motor.js";

const INICIO_GRAF = "2010Q1";
const GRAFS = [
  { v: "L_GDP_GAP", t: "Hiato do produto (%)" },
  { v: "D4L_CPI", t: "IPCA 12 meses (%)", ref: "D4L_CPI_TAR", refT: "meta percebida", ref2: "D4L_CPIX", ref2T: "núcleo" },
  { v: "RS", t: "Selic (% a.a., média do tri)" },
  { v: "S", t: "Câmbio R$/US$ (média do tri)" },
  { v: "RR", t: "Juro real ex ante, expectativa 12 meses (% a.a.)", ref: "RR_BAR", refT: "neutro" },
  { v: "D4L_GDP", t: "PIB, variação em 4 trimestres (%)" },
];
const COR = { hist: "#1d2329", base: "#2f6fa8", casa: "#c2571a", sua: "#2e8b57", ref: "#9aa0a3", nucleo: "#8a6bb8" };
const CHAVE_RASCUNHO = "fpas-qpm-rascunho";

let E = null;        // estado da última vintage
let CASA = null;     // última rodada congelada
let INDICE = null;
let SAT = {};        // saídas dos modelos satélite
let tunes = [];
const charts = {};

const $ = (s) => document.querySelector(s);
const fmt = (v, d = 2) => (v == null || !Number.isFinite(v) ? "–" : v.toLocaleString("pt-BR", { minimumFractionDigits: d, maximumFractionDigits: d }));
const sinal = (v, d = 2) => (v == null ? "–" : (v > 0 ? "+" : "") + fmt(v, d));
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

async function json(u) {
  const r = await fetch(u, { cache: "no-cache" });
  if (!r.ok) throw new Error(`${u}: ${r.status}`);
  return r.json();
}

// ------------------------------------------------------------------ carga
async function iniciar() {
  try {
    INDICE = await json("data/indice.json");
    if (!INDICE.ultima_vintage) throw new Error("nenhuma vintage publicada ainda");
    E = await json(`data/vintages/${INDICE.ultima_vintage}.json`);
    if (INDICE.casa) CASA = await json(`data/rodadas/${INDICE.casa}`);
    for (const nome of INDICE.satelites || []) {
      try { SAT[nome] = await json(`data/satelites/${nome}.json`); } catch { /* satélite sem saída */ }
    }
  } catch (e) {
    $("#meta").textContent = "Erro ao carregar os dados: " + e.message;
    return;
  }
  const g = new Date(E.gerado_em);
  $("#meta").innerHTML = `Vintage <b>${E.vintage}</b> · dados até <b>${E.ultimo_trimestre}</b> · rodada automática em ${g.toLocaleString("pt-BR")}` +
    (CASA ? ` · projeção da casa: <b>${esc(CASA.rodada)}</b> (${esc(CASA.autor)}, base ${CASA.base_vintage})` : " · nenhuma projeção da casa congelada ainda");
  const falhas = Object.entries(E.fontes).filter(([, v]) => /indisponível|cópia local|falhou/.test(v));
  if (falhas.length) {
    const av = document.createElement("div");
    av.className = "cartao aviso";
    av.innerHTML = `<b>Atenção:</b> nesta vintage, ${falhas.length} fonte(s) não vieram atualizadas (${falhas.map(([k]) => k).join(", ")}). Veja <i>Fontes e calibração</i>.`;
    $("main").prepend(av);
  }
  ligarAbas();
  painel();
  satelites();
  carregarRascunho();
  montarTunes();
  recalcular();
  listaRodadas();
}

function ligarAbas() {
  document.querySelectorAll("nav button").forEach((b) => b.addEventListener("click", () => {
    document.querySelectorAll("nav button").forEach((x) => x.classList.toggle("ativa", x === b));
    document.querySelectorAll(".aba").forEach((a) => a.classList.toggle("ativa", a.id === b.dataset.aba));
    Object.values(charts).forEach((c) => c.resize());
  }));
}

// --------------------------------------------------------------- gráficos
function eixo() {
  const i0 = Math.max(0, E.trimestres_hist.indexOf(INICIO_GRAF));
  const hist = E.trimestres_hist.slice(i0);
  return { i0, rotulos: hist.concat(E.trimestres_proj), nh: hist.length };
}

function serieProj(rotulos, nh, histUlt, mapa) {
  // Linha de projeção ligada ao último ponto do histórico
  return rotulos.map((q, i) => (i === nh - 1 ? histUlt : i < nh ? null : mapa[q] ?? null));
}

function desenhar(alvo, extras) {
  const { i0, rotulos, nh } = eixo();
  const box = $(alvo);
  for (const g of GRAFS) {
    const id = `${alvo.slice(1)}-${g.v}`;
    const hist = E.hist[g.v].slice(i0);
    const ds = [{ label: "histórico", data: hist.concat(E.trimestres_proj.map(() => null)), borderColor: COR.hist, borderWidth: 1.6 }];
    if (g.ref) {
      const ref = E.hist[g.ref].slice(i0).concat(E.base[g.ref]);
      ds.push({ label: g.refT, data: ref, borderColor: COR.ref, borderWidth: 1, borderDash: [2, 3] });
    }
    if (g.ref2 && E.hist[g.ref2]) {
      const ref = E.hist[g.ref2].slice(i0).concat(E.base[g.ref2]);
      ds.push({ label: g.ref2T, data: ref, borderColor: COR.nucleo, borderWidth: 1.2 });
    }
    const baseMap = Object.fromEntries(E.trimestres_proj.map((q, i) => [q, E.base[g.v][i]]));
    ds.push({ label: "base do modelo", data: serieProj(rotulos, nh, hist[nh - 1], baseMap), borderColor: COR.base, borderWidth: 1.6, borderDash: [5, 4] });
    for (const x of extras) {
      if (!x.serie || !x.serie[g.v]) continue;
      const mp = Object.fromEntries(x.trimestres.map((q, i) => [q, x.serie[g.v][i]]));
      ds.push({ label: x.rotulo, data: serieProj(rotulos, nh, hist[nh - 1], mp), borderColor: x.cor, borderWidth: 2 });
    }
    if (charts[id]) {
      charts[id].data.datasets = ds;
      charts[id].update("none");
      continue;
    }
    const div = document.createElement("div");
    div.className = "graf";
    div.innerHTML = `<h4>${g.t}</h4><div class="area"><canvas id="${id}"></canvas></div>`;
    box.appendChild(div);
    charts[id] = new Chart(div.querySelector("canvas"), {
      type: "line",
      data: { labels: rotulos, datasets: ds },
      options: {
        animation: false, maintainAspectRatio: false, spanGaps: false,
        elements: { point: { radius: 0, hitRadius: 6 } },
        interaction: { mode: "index", intersect: false },
        plugins: {
          legend: { display: false },
          tooltip: { callbacks: { label: (c) => `${c.dataset.label}: ${fmt(c.parsed.y, g.v === "S" ? 3 : 2)}` } },
        },
        scales: {
          x: { ticks: { maxTicksLimit: 8, autoSkip: true, maxRotation: 0 }, grid: { display: false } },
          y: { ticks: { maxTicksLimit: 6 }, grid: { color: "#eeece6" } },
        },
      },
    });
  }
}

// ----------------------------------------------------------------- tabelas
const COLS = [
  ["pib", "PIB (%)", 1], ["ipca", "IPCA (%)", 1], ["selic_4t", "Selic 4º tri", 2],
  ["cambio_4t", "R$/US$ 4º tri", 2], ["hiato_medio", "Hiato médio", 1],
];

function tabela(linhas, comp, anoMin) {
  const ultHist = Number(E.ultimo_trimestre.slice(0, 4)) - (E.ultimo_trimestre.endsWith("Q4") ? 0 : 1);
  const cm = Object.fromEntries((comp?.linhas || []).map((l) => [l.ano, l]));
  let h = `<table><thead><tr><th>Ano</th>${COLS.map((c) => `<th>${c[1]}</th>`).join("")}</tr></thead><tbody>`;
  for (const l of linhas.filter((l) => l.ano >= anoMin)) {
    const proj = l.ano > ultHist;
    h += `<tr><td>${l.ano}${proj ? "" : " <span class='dif'>realizado</span>"}</td>`;
    for (const [k, , d] of COLS) {
      const dec = k === "cambio_4t" ? 2 : 2;
      let cel = fmt(l[k], dec);
      if (comp && proj && cm[l.ano] && l[k] != null && cm[l.ano][k] != null) {
        const df = l[k] - cm[l.ano][k];
        if (Math.abs(df) >= 0.005) cel += `<span class="dif">${comp.rotulo} ${sinal(df, dec)}</span>`;
      }
      h += `<td class="${proj ? "proj" : ""}">${cel}</td>`;
    }
    h += "</tr>";
  }
  return h + "</tbody></table>";
}

// ------------------------------------------------------------------ painel
function painel() {
  const anoMin = Number(E.ultimo_trimestre.slice(0, 4)) - 2;
  const extras = CASA ? [{ rotulo: "casa", cor: COR.casa, serie: CASA.projecao, trimestres: CASA.trimestres_proj }] : [];
  desenhar("#graf-painel", extras);
  const comp = CASA ? { rotulo: "vs casa", linhas: CASA.anual } : null;
  $("#tab-painel").innerHTML = tabela(E.anual_base, comp, anoMin) +
    (CASA ? "<p class='nota'>Valores do cenário base do modelo; abaixo, a diferença em relação à projeção da casa.</p>" : "");

  // O que mudou
  const m = E.mudancas;
  let h = "";
  if (!m) h = "<p class='nota'>Primeira vintage: nada para comparar.</p>";
  else {
    h += `<p class='nota'>Comparação com a vintage de ${m.vintage_anterior}.` +
      (m.trimestres_novos?.length ? ` Trimestres novos: ${m.trimestres_novos.join(", ")}.` : " Sem trimestre novo; mudaram dados revisados ou parciais.") + "</p><ul class='lista-mud'>";
    const rot = { L_GDP_GAP: "Hiato", RR_BAR: "Juro neutro", L_Z_GAP: "Hiato do câmbio real", DLA_GDP_BAR: "Crescimento potencial" };
    for (const [v, d] of Object.entries(m.ultimo_trimestre || {}))
      h += `<li>${rot[v]} em ${d.trimestre}: ${fmt(d.novo)} (era ${fmt(d.anterior)}, ${sinal(d.revisao)})</li>`;
    for (const a of m.anual || []) {
      const p = [["ipca", "IPCA"], ["pib", "PIB"], ["selic_4t", "Selic"], ["cambio_4t", "câmbio"]]
        .filter(([k]) => a[k] != null && Math.abs(a[k]) >= 0.05).map(([k, r]) => `${r} ${sinal(a[k])}`);
      if (p.length && a.ano >= anoMin + 2) h += `<li>Base ${a.ano}: ${p.join(", ")}</li>`;
    }
    h += "</ul>";
  }
  $("#mudou .corpo").innerHTML = h;

  // Dados parciais
  const p = E.parcial;
  if (p && p.series && Object.keys(p.series).length) {
    let t = `<p class='nota'>Meses de ${p.trimestre} já divulgados, para apoiar os tunes do trimestre.</p><ul class='lista-mud'>`;
    for (const s of Object.values(p.series)) {
      if (s.valor != null) t += `<li>${s.rotulo}: ${fmt(s.valor, s.rotulo.includes("R$") ? 3 : 2)} (média de ${s.meses.join(", ")})</li>`;
      else t += `<li>${s.rotulo}: ${s.valores.map((v, i) => `${fmt(v)} em ${s.meses[i]}`).join("; ")}</li>`;
    }
    $("#parcial .corpo").innerHTML = t + "</ul>";
  } else $("#parcial .corpo").innerHTML = "<p class='nota'>Nenhum mês do trimestre corrente divulgado ainda.</p>";

  // Fontes e calibração
  let f = "<ul class='lista-mud'>" + Object.entries(E.fontes).map(([k, v]) => `<li><b>${k}</b>: ${esc(v)}</li>`).join("") + "</ul>";
  f += "<p class='nota'>Parâmetros: " + Object.entries(E.parametros).map(([k, v]) => `${k}=${v}`).join(", ") + "</p>";
  $("#fontes").innerHTML = f;
}

// ------------------------------------------------------------------- tunes
function valorBase(v, q) {
  const i = E.trimestres_proj.indexOf(q);
  return i < 0 ? null : E.base[v === "S" ? "S" : v]?.[i];
}

function salvarRascunho() {
  try {
    localStorage.setItem(CHAVE_RASCUNHO, JSON.stringify({ vintage: E.vintage, tunes,
      rodada: $("#f-rodada").value, autor: $("#f-autor").value, nota: $("#f-nota").value }));
  } catch { /* armazenamento indisponível */ }
}

function carregarRascunho() {
  $("#f-rodada").value = E.vintage.slice(0, 7);
  try {
    const r = JSON.parse(localStorage.getItem(CHAVE_RASCUNHO) || "null");
    if (!r) return;
    tunes = (r.tunes || []).filter((t) => E.trimestres_proj.includes(t.trimestre));
    if (r.autor) $("#f-autor").value = r.autor;
    if (r.nota) $("#f-nota").value = r.nota;
    if (r.rodada && r.vintage === E.vintage) $("#f-rodada").value = r.rodada;
  } catch { /* ignora */ }
}

let ultimo = null; // último resultado calculado (sua versão)

function montarTunes() {
  const vars = Object.entries(E.tunaveis);
  const tb = $("#tunes");
  tb.innerHTML = "";
  tunes.forEach((t, i) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td><select data-c="var">${vars.map(([k, d]) => `<option value="${k}" ${k === t.var ? "selected" : ""}>${d.rotulo}</option>`).join("")}</select></td>
      <td><select data-c="trimestre">${E.trimestres_proj.map((q) => `<option ${q === t.trimestre ? "selected" : ""}>${q}</option>`).join("")}</select></td>
      <td><input data-c="valor" type="number" step="0.01" value="${t.valor}"></td>
      <td class="base-val">${fmt(valorBase(t.var, t.trimestre), t.var === "S" ? 3 : 2)}</td>
      <td><input data-c="motivo" value="${esc(t.motivo || "")}" placeholder="por quê"></td>
      <td><button class="x" title="remover">×</button></td>`;
    tr.querySelectorAll("[data-c]").forEach((el) => el.addEventListener("change", () => {
      const c = el.dataset.c;
      t[c] = c === "valor" ? Number(el.value) : el.value;
      if (c === "var" || c === "trimestre") { t.valor = sugerir(t.var, t.trimestre); montarTunes(); }
      recalcular();
    }));
    tr.querySelector(".x").addEventListener("click", () => { tunes.splice(i, 1); montarTunes(); recalcular(); });
    tb.appendChild(tr);
  });
}

function sugerir(v, q) {
  const i = E.trimestres_proj.indexOf(q);
  const s = ultimo?.serie?.[v]?.[i] ?? valorBase(v, q);
  return s == null ? 0 : Math.round(s * (v === "S" ? 1000 : 100)) / (v === "S" ? 1000 : 100);
}

function recalcular() {
  const erros = validar(E, tunes);
  $("#erros").textContent = erros.join("\n");
  if (erros.length) return;
  try {
    const r = calcular(E, tunes);
    ultimo = r;
    desenhar("#graf-montar", [{ rotulo: "sua versão", cor: COR.sua, serie: r.serie, trimestres: E.trimestres_proj }]);
    const anoMin = Number(E.ultimo_trimestre.slice(0, 4)) - 1;
    $("#tab-montar").innerHTML = tabela(r.anual, { rotulo: "vs base", linhas: E.anual_base }, anoMin);
    // Choques em desvios-padrão
    const linhas = [];
    r.E.forEach((e, p) => e.forEach((v, j) => {
      if (v !== 0) {
        const nome = E.choques[j];
        linhas.push([E.trimestres_proj[p], nome, v / E.desvios_choques[nome]]);
      }
    }));
    $("#choques").innerHTML = linhas.length
      ? `<table><thead><tr><th>Trimestre</th><th>Choque</th><th>Tamanho (dp)</th></tr></thead><tbody>${linhas.map(([q, n, z]) =>
        `<tr><td>${q}</td><td>${n.replace("SHK_", "")}</td><td class="${Math.abs(z) > 2 ? "alto" : ""}">${sinal(z)}</td></tr>`).join("")}</tbody></table>`
      : "<p class='nota'>Sem tunes: sua versão é igual à base do modelo.</p>";
  } catch (e) {
    $("#erros").textContent = e.message;
  }
  salvarRascunho();
  sugestoes();
}

$("#add-tune").addEventListener("click", () => {
  const usados = new Set(tunes.filter((t) => t.var === "RS").map((t) => t.trimestre));
  const q = E.trimestres_proj.find((x) => !usados.has(x)) || E.trimestres_proj[0];
  tunes.push({ var: "RS", trimestre: q, valor: sugerir("RS", q), motivo: "" });
  montarTunes(); recalcular();
});
$("#limpar").addEventListener("click", () => { tunes = []; montarTunes(); recalcular(); });
$("#carregar-casa").addEventListener("click", () => {
  if (!CASA) { $("#erros").textContent = "Ainda não há rodada congelada."; return; }
  const ok = CASA.tunes.filter((t) => E.trimestres_proj.includes(t.trimestre));
  const fora = CASA.tunes.length - ok.length;
  tunes = ok.map((t) => ({ ...t }));
  montarTunes(); recalcular();
  if (fora) $("#erros").textContent = `${fora} tune(s) da rodada ${CASA.rodada} ficaram fora do horizonte desta vintage e não foram carregados.`;
});
["#f-rodada", "#f-autor", "#f-nota"].forEach((s) => $(s).addEventListener("input", salvarRascunho));

// ---------------------------------------------------------------- fechar
function arquivoRodada() {
  const autor = $("#f-autor").value.trim();
  const rodada = $("#f-rodada").value.trim() || E.vintage.slice(0, 7);
  const slug = (autor || "analista").normalize("NFD").replace(/[^\w]+/g, "-").replace(/^-|-$/g, "").toLowerCase();
  const nome = `${rodada}-${slug}-${new Date().toISOString().slice(0, 16).replace(/[-:T]/g, "")}`;
  const conteudo = {
    rodada, base_vintage: E.vintage, autor, nota: $("#f-nota").value.trim(),
    tunes: tunes.map(({ var: v, trimestre, valor, motivo }) => ({ var: v, trimestre, valor, motivo: motivo || "" })),
  };
  return { nome: `${nome}.json`, texto: JSON.stringify(conteudo, null, 1) + "\n" };
}

function podeFechar() {
  const erros = validar(E, tunes);
  if (!$("#f-autor").value.trim()) erros.push("Preencha o autor.");
  $("#erros").textContent = erros.join("\n");
  return !erros.length;
}

$("#congelar").addEventListener("click", () => {
  if (!podeFechar()) return;
  if (!E.repo) { $("#erros").textContent = "Repositório não identificado na vintage; use Baixar o arquivo."; return; }
  const { nome, texto } = arquivoRodada();
  const url = `https://github.com/${E.repo}/new/main?filename=${encodeURIComponent("rodadas/" + nome)}&value=${encodeURIComponent(texto)}`;
  window.open(url, "_blank", "noopener");
});
$("#baixar").addEventListener("click", () => {
  if (!podeFechar()) return;
  const { nome, texto } = arquivoRodada();
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([texto], { type: "application/json" }));
  a.download = nome;
  a.click();
});

// --------------------------------------------------------------- satélites
function satelites() {
  satIpca();
  satPib();
  satExterno();
  sugestoes();
}

function satIpca() {
  const S = SAT.ipca;
  const box = $("#sat-ipca");
  if (!S) { box.innerHTML = "<p class='nota'>O satélite de IPCA ainda não publicou uma saída.</p>"; return; }
  const av = S.avaliacao, r = av.rmse_mensal_ex_covid;
  let h = `<p class='nota'>Origem: IPCA de ${S.origem} · Focus de ${S.focus_data} · ${av.aprovado ? "<b>passa</b>" : "<b class='alto'>não passa</b>"} no critério de avaliação (${esc(av.criterio)}).</p>`;
  h += `<table><thead><tr><th>Trimestre</th><th>IPCA</th><th>Núcleo</th><th>Alim. + adm.</th><th>Meses</th></tr></thead><tbody>${
    S.trimestres.map((t) => `<tr><td>${t.trimestre}</td><td>${fmt(t.DLA_CPI, 1)}</td><td>${fmt(t.DLA_CPIX, 1)}</td><td>${fmt(t.DLA_CPIN, 1)}</td><td>${esc(t.meses)}</td></tr>`).join("")}</tbody></table>`;
  h += "<p class='nota'>Tri anualizado e dessazonalizado (%). Núcleo = industriais + serviços; alim. + adm. por diferença.</p>";
  const anos = Object.entries(S.anual);
  h += `<table><thead><tr><th>Ano</th><th>IPCA</th><th>Faixa 80%</th><th>Focus</th><th>Livres</th><th>Adm.</th></tr></thead><tbody>${
    anos.map(([a, v]) => `<tr><td>${a}</td><td>${fmt(v.ipca, 1)}</td><td>${fmt(v.b80[0], 1)}–${fmt(v.b80[1], 1)}</td><td>${fmt(v.focus.ipca, 1)}</td><td>${fmt(v.livres, 1)}</td><td>${fmt(v.adm, 1)}</td></tr>`).join("")}</tbody></table>`;
  h += `<table><thead><tr><th>RMSE mensal (p.p.)</th><th>Bottom-up</th><th>Direto</th><th>Sazonal</th><th>Focus</th></tr></thead><tbody>${
    Object.entries(r).map(([k, v]) => `<tr><td>h = ${k}</td><td>${fmt(v.bottom_up, 2)}</td><td>${fmt(v.direto, 2)}</td><td>${fmt(v.sazonal, 2)}</td><td>${fmt(v.focus, 2)}</td></tr>`).join("")}</tbody></table>`;
  h += "<p class='nota'>Pseudo-OOS desde dez/2012, sem 2020–21. O Focus tem ~15 dias a mais de informação no teste.</p>";
  box.innerHTML = h;
}

function satPib() {
  const S = SAT.pib;
  const box = $("#sat-pib");
  if (!S) { box.innerHTML = "<p class='nota'>O satélite de PIB ainda não publicou uma saída.</p>"; return; }
  const av = S.avaliacao.por_modelo;
  const dm = (d) => (d ? `${fmt(d.estat, 2)} (p ${fmt(d.p, 2)})` : "–");
  let h = `<p class='nota'>Alvo: ${S.alvo} · informação: ${S.m_atual}/3 meses (${Object.entries(S.meses_disp).map(([k, v]) => `${k.toUpperCase()} ${v}`).join(", ")}) · último PIB: ${S.ultimo_pib.trimestre} (${sinal(S.ultimo_pib.pib_qoq)}% QoQ) · ${S.avaliacao.aprovado ? "<b>passa</b>" : "<b class='alto'>não passa</b>"} no critério (${esc(S.avaliacao.criterio)}).</p>`;
  h += `<table><thead><tr><th>Modelo</th><th>QoQ (%)</th><th>Banda 90%</th><th>RMSE m atual</th><th>RMSE m = 3</th><th>DM vs AR(1)</th></tr></thead><tbody>${
    Object.entries(S.nowcast).map(([k, v]) => `<tr><td>${k === S.modelo_preferido ? `<b>${k}</b>` : k}</td><td>${sinal(v.pib_qoq)}</td><td>${fmt(v.ic90_lo)} a ${fmt(v.ic90_hi)}</td><td>${fmt(av[k].rmse_m_atual, 3)}</td><td>${fmt(av[k].rmse_m3, 3)}</td><td>${k === "AR(1)" ? "–" : dm(av[k].dm_m_atual)}</td></tr>`).join("")}</tbody></table>`;
  const f = S.focus && S.focus.mediana_yoy != null ? `Focus a/a: ${fmt(S.focus.mediana_yoy)}% (boletim de ${S.focus.data_boletim})` : "Focus trimestral indisponível";
  h += `<p class='nota'>Modelo preferido (em negrito): a/a sobre índice dessazonalizado ${fmt(S.nowcast_yoy_sa)}%. ${f}; o Focus é a/a sem ajuste, então a base difere. RMSE pseudo-OOS ex-COVID (p.p. de QoQ); DM negativo = melhor que o AR(1).</p>`;
  if (S.avisos && S.avisos.length) h += `<p class='nota alto'>${S.avisos.map(esc).join(" ")}</p>`;
  box.innerHTML = h;
}

function satExterno() {
  const S = SAT.externo;
  const box = $("#sat-externo");
  if (!S) { box.innerHTML = "<p class='nota'>O satélite de premissas externas ainda não publicou uma saída.</p>"; return; }
  const m = S.metodo;
  let h = `<p class='nota'>${esc(S.origem)} · último hiato dos EUA: ${fmt(m.ultimo_hiato.valor)}% (${m.ultimo_hiato.trimestre}) · fed funds: ${fmt(m.ultimo_fed.valor)}% (${m.ultimo_fed.trimestre}) · diferença CPI − PCE usada: ${fmt(m.cunha_cpi_pce)} p.p.</p>`;
  h += `<table><thead><tr><th>Trimestre</th><th>Fed funds (%)</th><th>CPI tri anualizado (%)</th><th>Hiato dos EUA (%)</th></tr></thead><tbody>${
    S.trimestres.filter((t) => t.RS_RW != null || t.DLA_CPI_RW != null || t.L_GDP_RW_GAP != null).slice(0, 12).map((t) => `<tr><td>${t.trimestre}</td><td>${fmt(t.RS_RW)}</td><td>${fmt(t.DLA_CPI_RW)}</td><td>${fmt(t.L_GDP_RW_GAP)}</td></tr>`).join("")}</tbody></table>`;
  h += `<p class='nota'>Medianas do FOMC por ano: fed funds ${Object.entries(m.fed_sep).map(([a, v]) => `${a} ${fmt(v)}`).join(", ")}, longo prazo ${fmt(m.fed_lp)}; inflação PCE ${Object.entries(m.pce_sep).map(([a, v]) => `${a} ${fmt(v)}`).join(", ")}; PIB ${Object.entries(m.pib_sep).map(([a, v]) => `${a} ${fmt(v)}`).join(", ")}. Potencial pelo CBO. Premissas de fontes oficiais, sem avaliação fora da amostra.</p>`;
  box.innerHTML = h;
}

function sugestoes() {
  const todas = Object.values(SAT).flatMap((S) => (S.sugestoes || []).map((t) => ({ ...t, sat: S.nome || "IPCA", ok: S.avaliacao ? S.avaliacao.aprovado : true })));
  const ok = todas.filter((t) => E.trimestres_proj.includes(t.trimestre));
  if (!ok.length) { $("#sug").innerHTML = "<p class='nota'>Sem sugestões dos satélites para os trimestres desta projeção.</p>"; return; }
  const usado = (t) => tunes.some((x) => x.var === t.var && x.trimestre === t.trimestre && Math.abs(Number(x.valor) - t.valor) < 1e-6);
  const grupos = [...new Set(ok.map((t) => t.sat))];
  let h = "<p class='nota'>Nada entra sozinho: aplique o que fizer sentido.</p>";
  for (const g of grupos) {
    const linhas = ok.map((t, i) => [t, i]).filter(([t]) => t.sat === g);
    const aplicadas = linhas.filter(([t]) => usado(t)).length;
    h += `<details class="grupo-sug" ${linhas.length <= 6 ? "open" : ""}><summary><b>${esc(g)}</b>${linhas[0][0].ok ? "" : " <span class='alto'>(não passou na avaliação)</span>"} · ${linhas.length} sugestões${aplicadas ? `, ${aplicadas} aplicadas` : ""} <button class="sec" data-g="${esc(g)}">Aplicar todas</button></summary>
      <table class="tunes"><tbody>${linhas.map(([t, i]) => `<tr><td>${t.trimestre}</td><td>${esc(E.tunaveis[t.var].rotulo)}</td><td>${fmt(t.valor, 2)}</td><td class="base-val">${esc(t.meses)}</td>
        <td>${usado(t) ? "<span class='dif'>aplicado</span>" : `<button class="sec" data-i="${i}">Aplicar</button>`}</td></tr>`).join("")}</tbody></table></details>`;
  }
  $("#sug").innerHTML = h;
  const aplicar = (t) => {
    tunes = tunes.filter((x) => !(x.trimestre === t.trimestre && E.tunaveis[x.var].choque === E.tunaveis[t.var].choque));
    tunes.push({ var: t.var, trimestre: t.trimestre, valor: t.valor, motivo: `${t.fonte} (${t.meses})` });
  };
  document.querySelectorAll("#sug button[data-i]").forEach((b) => b.addEventListener("click", () => {
    aplicar(ok[Number(b.dataset.i)]); montarTunes(); recalcular();
  }));
  document.querySelectorAll("#sug button[data-g]").forEach((b) => b.addEventListener("click", (ev) => {
    ev.preventDefault();
    ok.filter((t) => t.sat === b.dataset.g).forEach(aplicar); montarTunes(); recalcular();
  }));
}

// ------------------------------------------------------- avaliação ex post
async function avaliacaoHtml(arquivo) {
  let a;
  try { a = await json(`data/avaliacoes/${arquivo.replace(".resultado.json", ".json")}`); } catch { return ""; }
  let h = `<h3 style="margin-top:14px">Avaliação ex post</h3>`;
  if (a.status === "aguardando")
    return h + `<p class='nota'>Aguardando dados: o primeiro trimestre avaliável é ${a.proximo}. A avaliação é refeita a cada vintage nova.</p>`;
  h += `<p class='nota'>Com a vintage ${a.vintage_avaliacao}. Erro = realizado − casa, decomposto em: julgamento (base − casa, o efeito dos tunes com sinal trocado), revisão de dados (base com o histórico revisto − base) e modelo e choques (realizado − base com dados revistos). As três parcelas somam o erro.</p>`;
  for (const [v, d] of Object.entries(a.variaveis)) {
    if (!d.linhas.length) continue;
    const dec = v === "S" ? 3 : 2;
    h += `<p class='nota'><b>${esc(d.rotulo)}</b></p><table><thead><tr><th>Trimestre</th><th>Realizado</th><th>Casa</th><th>Erro</th><th>Julgamento</th><th>Dados</th><th>Modelo e choques</th></tr></thead><tbody>${
      d.linhas.map((l) => `<tr><td>${l.trimestre}</td><td>${fmt(l.realizado, dec)}</td><td>${fmt(l.casa, dec)}</td><td><b>${sinal(l.erro, dec)}</b></td><td>${sinal(l.julgamento, dec)}</td><td>${sinal(l.dados, dec)}</td><td>${sinal(l.modelo_choques, dec)}</td></tr>`).join("")}</tbody></table>`;
  }
  return h;
}

// ---------------------------------------------------------------- rodadas
function listaRodadas() {
  const rs = (INDICE.rodadas || []).slice().reverse();
  if (!rs.length) { $("#lista-rodadas").innerHTML = "<p class='nota'>Nenhuma rodada congelada ainda.</p>"; return; }
  $("#lista-rodadas").innerHTML = `<table><thead><tr><th>Rodada</th><th>Autor</th><th>Vintage de base</th><th>Congelada em</th><th>Tunes</th></tr></thead><tbody>${
    rs.map((r) => `<tr class="rodada-item" data-a="${esc(r.arquivo)}"><td>${esc(r.rodada)}${r.arquivo === INDICE.casa ? " <span class='dif'>vigente</span>" : ""}</td><td>${esc(r.autor)}</td><td>${r.base_vintage}</td><td>${new Date(r.congelado_em).toLocaleString("pt-BR")}</td><td>${r.n_tunes}</td></tr>`).join("")}</tbody></table>`;
  document.querySelectorAll(".rodada-item").forEach((tr) => tr.addEventListener("click", async () => {
    const d = await json(`data/rodadas/${tr.dataset.a}`);
    const box = $("#detalhe-rodada");
    box.hidden = false;
    const rot = (v) => E.tunaveis[v]?.rotulo || v;
    const info = (INDICE.rodadas || []).find((r) => r.arquivo === tr.dataset.a) || {};
    box.innerHTML = `<h3>${esc(d.rodada)} · ${esc(d.autor)}</h3>
      ${info.relatorio ? `<p><a href="data/rodadas/${esc(info.relatorio)}" target="_blank" rel="noopener">Abrir o relatório da rodada</a> <span class="dif">página imprimível; para PDF, use imprimir do navegador</span></p>` : ""}
      ${d.nota ? `<p>${esc(d.nota).replace(/\n/g, "<br>")}</p>` : ""}
      <table><thead><tr><th>Ano</th>${COLS.map((c) => `<th>${c[1]}</th>`).join("")}</tr></thead><tbody>${
        d.anual.filter((l) => l.ano >= Number(d.ultimo_trimestre.slice(0, 4)) - 1).map((l) => `<tr><td>${l.ano}</td>${COLS.map(([k]) => `<td>${fmt(l[k])}</td>`).join("")}</tr>`).join("")}</tbody></table>
      <h3 style="margin-top:14px">Tunes</h3>
      <table class="tunes"><thead><tr><th>Variável</th><th>Trimestre</th><th>Valor</th><th>Motivo</th></tr></thead><tbody>${
        d.tunes.map((t) => `<tr><td>${esc(rot(t.var))}</td><td>${t.trimestre}</td><td>${fmt(Number(t.valor), t.var === "S" ? 3 : 2)}</td><td>${esc(t.motivo)}</td></tr>`).join("") || "<tr><td colspan=4>sem tunes</td></tr>"}</tbody></table>`;
    box.insertAdjacentHTML("beforeend", await avaliacaoHtml(tr.dataset.a));
    box.scrollIntoView({ behavior: "smooth" });
  }));
}

iniciar();
