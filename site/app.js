import { calcular, validar } from "./motor.js";

const INICIO_GRAF = "2010Q1";
const GRAFS = [
  { v: "L_GDP_GAP", t: "Hiato do produto (%)" },
  { v: "D4L_CPI", t: "IPCA 12 meses (%)", ref: "D4L_CPI_TAR", refT: "meta percebida" },
  { v: "RS", t: "Selic (% a.a., média do tri)" },
  { v: "S", t: "Câmbio R$/US$ (média do tri)" },
  { v: "RR", t: "Juro real ex ante, expectativa 12 meses (% a.a.)", ref: "RR_BAR", refT: "neutro" },
  { v: "D4L_GDP", t: "PIB, variação em 4 trimestres (%)" },
];
const COR = { hist: "#1d2329", base: "#2f6fa8", casa: "#c2571a", sua: "#2e8b57", ref: "#9aa0a3" };
const CHAVE_RASCUNHO = "fpas-qpm-rascunho";

let E = null;        // estado da última vintage
let CASA = null;     // última rodada congelada
let INDICE = null;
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

  // Curto prazo automático e dados parciais
  const cp = E.curto_prazo || [];
  let c = cp.length
    ? "<ul class='lista-mud'>" + cp.map((t) => `<li><b>${t.trimestre}</b> · ${esc(E.tunaveis[t.var].rotulo)}: ${fmt(t.valor, t.var === "S" ? 3 : 2)} <span class='dif'>${esc(t.fonte)}</span></li>`).join("") + "</ul>"
    : "<p class='nota'>Sem tunes automáticos nesta vintage.</p>";
  const pu = Object.fromEntries((E.anual_modelo_puro || []).map((l) => [l.ano, l]));
  const ab = Object.fromEntries(E.anual_base.map((l) => [l.ano, l]));
  const anos = Object.keys(pu).map(Number).filter((a) => a > Number(E.ultimo_trimestre.slice(0, 4)) && ab[a]).slice(0, 3);
  if (anos.length) c += `<p class='nota'>Sem o curto prazo, o modelo daria IPCA de ${anos.map((a) => `${fmt(pu[a].ipca, 1)}% em ${a}`).join(", ")} (com ele: ${anos.map((a) => `${fmt(ab[a].ipca, 1)}%`).join(", ")}).</p>`;
  $("#curto .corpo").innerHTML = c;

  const p = E.parcial;
  if (p && p.series && Object.keys(p.series).length) {
    let t = `<p class='nota'>Meses de ${p.trimestre} já divulgados.</p><ul class='lista-mud'>`;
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

const usarCP = () => $("#usar-cp").checked;

function salvarRascunho() {
  try {
    localStorage.setItem(CHAVE_RASCUNHO, JSON.stringify({ vintage: E.vintage, tunes, usarCP: usarCP(),
      rodada: $("#f-rodada").value, autor: $("#f-autor").value, nota: $("#f-nota").value }));
  } catch { /* armazenamento indisponível */ }
}

function carregarRascunho() {
  $("#f-rodada").value = E.vintage.slice(0, 7);
  try {
    const r = JSON.parse(localStorage.getItem(CHAVE_RASCUNHO) || "null");
    if (!r) return;
    tunes = (r.tunes || []).filter((t) => E.trimestres_proj.includes(t.trimestre));
    if (r.usarCP === false) $("#usar-cp").checked = false;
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
    const r = calcular(E, tunes, usarCP());
    const ocup = new Set(tunes.map((t) => t.trimestre + "|" + E.tunaveis[t.var].choque));
    $("#cp-lista").innerHTML = (E.curto_prazo || []).map((t) => {
      const sub = ocup.has(t.trimestre + "|" + E.tunaveis[t.var].choque);
      return `<li class="${!usarCP() || sub ? "riscado" : ""}">${t.trimestre} · ${esc(E.tunaveis[t.var].rotulo)}: ${fmt(t.valor, t.var === "S" ? 3 : 2)}${sub ? " (substituído pelo seu tune)" : ""}</li>`;
    }).join("");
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
$("#usar-cp").addEventListener("change", recalcular);

// ---------------------------------------------------------------- fechar
function arquivoRodada() {
  const autor = $("#f-autor").value.trim();
  const rodada = $("#f-rodada").value.trim() || E.vintage.slice(0, 7);
  const slug = (autor || "analista").normalize("NFD").replace(/[^\w]+/g, "-").replace(/^-|-$/g, "").toLowerCase();
  const nome = `${rodada}-${slug}-${new Date().toISOString().slice(0, 16).replace(/[-:T]/g, "")}`;
  const conteudo = {
    rodada, base_vintage: E.vintage, autor, nota: $("#f-nota").value.trim(), usar_curto_prazo: usarCP(),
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
    box.innerHTML = `<h3>${esc(d.rodada)} · ${esc(d.autor)}</h3>
      ${d.nota ? `<p>${esc(d.nota).replace(/\n/g, "<br>")}</p>` : ""}
      <p class="nota">Curto prazo automático: ${d.usar_curto_prazo === false ? "desligado" : "ligado"}.</p>
      <table><thead><tr><th>Ano</th>${COLS.map((c) => `<th>${c[1]}</th>`).join("")}</tr></thead><tbody>${
        d.anual.filter((l) => l.ano >= Number(d.ultimo_trimestre.slice(0, 4)) - 1).map((l) => `<tr><td>${l.ano}</td>${COLS.map(([k]) => `<td>${fmt(l[k])}</td>`).join("")}</tr>`).join("")}</tbody></table>
      <h3 style="margin-top:14px">Tunes</h3>
      <table class="tunes"><thead><tr><th>Variável</th><th>Trimestre</th><th>Valor</th><th>Motivo</th></tr></thead><tbody>${
        d.tunes.map((t) => `<tr><td>${esc(rot(t.var))}</td><td>${t.trimestre}</td><td>${fmt(Number(t.valor), t.var === "S" ? 3 : 2)}</td><td>${esc(t.motivo)}</td></tr>`).join("") || "<tr><td colspan=4>sem tunes</td></tr>"}</tbody></table>`;
    box.scrollIntoView({ behavior: "smooth" });
  }));
}

iniciar();
