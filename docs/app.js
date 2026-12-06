// 猪周期估值台：图表 + 估值计算器。纯原生 JS，无外部依赖。
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const fmt = (v, d = 1) => (v == null || isNaN(v) ? "—" : Number(v).toFixed(d));

/* ---------- 标签页 ---------- */
function show(id) {
  const secs = $$("main>section");
  if (!secs.some(s => s.id === id)) id = secs[0].id;
  secs.forEach(s => s.classList.toggle("on", s.id === id));
  $$("nav a").forEach(a => a.classList.toggle("on", a.getAttribute("href") === "#" + id));
}
addEventListener("hashchange", () => { show(location.hash.slice(1)); scrollTo(0, 0); });
show(location.hash.slice(1));

/* ---------- 折线图（SVG） ---------- */
function lineChart(el, series, opt = {}) {
  const W = 900, H = opt.h || 320, L = 46, R = 16, T = 16, B = 30;
  const pts = series.flatMap(s => s.data.filter(d => d[1] != null));
  if (!pts.length) return;
  const xs = pts.map(d => d[0]), ys = pts.map(d => d[1]).concat(opt.hlines ? opt.hlines.map(h => h.y) : []);
  const x0 = Math.min(...xs), x1 = Math.max(...xs);
  let y0 = opt.ymin ?? Math.floor(Math.min(...ys) * 0.95), y1 = opt.ymax ?? Math.ceil(Math.max(...ys) * 1.03);
  const sx = x => L + (x - x0) / (x1 - x0 || 1) * (W - L - R);
  const sy = y => T + (1 - (y - y0) / (y1 - y0 || 1)) * (H - T - B);
  let g = "";
  const ticks = 5;
  for (let i = 0; i <= ticks; i++) {
    const v = y0 + (y1 - y0) * i / ticks, y = sy(v);
    g += `<line x1="${L}" x2="${W - R}" y1="${y}" y2="${y}" class="grid"/><text x="${L - 8}" y="${y + 4}" class="ax" text-anchor="end">${fmt(v, opt.yd ?? 0)}</text>`;
  }
  const yStep = Math.max(1, Math.round((x1 - x0) / 8));
  for (let yr = Math.ceil(x0); yr <= x1; yr += yStep)
    g += `<text x="${sx(yr)}" y="${H - 8}" class="ax" text-anchor="middle">${yr}</text>`;
  (opt.hlines || []).forEach(h => {
    g += `<line x1="${L}" x2="${W - R}" y1="${sy(h.y)}" y2="${sy(h.y)}" class="hl"/><text x="${W - R - 4}" y="${sy(h.y) - 5}" class="ax" text-anchor="end">${h.label}</text>`;
  });
  series.forEach(s => {
    let d = "", pen = false;
    s.data.forEach(([x, y], i) => {
      if (y == null) { pen = false; return; }
      if (s.step && pen) d += `H${sx(x)}`;
      d += `${pen ? "L" : "M"}${sx(x)},${sy(y)}`; pen = true;
      if (s.step) d += `H${sx(x + 1)}`;
    });
    g += `<path d="${d}" fill="none" stroke="${s.color}" stroke-width="${s.w || 2}" ${s.dash ? `stroke-dasharray="${s.dash}"` : ""}/>`;
  });
  el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img">${g}</svg>` +
    `<div class="legend">${series.map(s => `<span><i style="background:${s.color}"></i>${s.name}</span>`).join("")}</div>`;
}
const ym = k => +k.slice(0, 4) + (+k.slice(5, 7) - 0.5) / 12;

/* ---------- 数据 ---------- */
(window.DATA ? Promise.resolve(window.DATA) : fetch("data.json").then(r => r.json())).then(D => {
  $("#updated").textContent = D.updated;
  const k = D.kpi;
  $("#k-price").textContent = fmt(k.price[1], 2); $("#k-price-t").textContent = k.price[0];
  $("#k-ratio").textContent = fmt(k.ratio[1], 2); $("#k-ratio-t").textContent = k.ratio[0];
  $("#k-sows").textContent = Math.round(k.sows[1]).toLocaleString(); $("#k-sows-t").textContent = `${k.sows[0]} · 同比 ${k.sows[2] || "—"}%`;
  if (k.piglet) { $("#k-piglet").textContent = fmt(k.piglet[1], 2); $("#k-piglet-t").textContent = k.piglet[0]; }

  const price = D.price.map(([m, v]) => [ym(m), v]);
  const A = D.annual;
  lineChart($("#chart-center"), [
    { name: "月度活猪价（集贸）", color: "#5aa9ff", w: 1.6, data: price },
    { name: "散户完全成本（年度，长期价格中枢）", color: "#f5b041", step: true, w: 2.4, data: A.map(a => [a.year, a.backyard]) },
    { name: "规模场完全成本（年度）", color: "#3ecf8e", step: true, dash: "5 4", data: A.map(a => [a.year, a.scale]) },
  ], { ymin: 4, h: 360 });
  lineChart($("#chart-sows"), [{ name: "能繁母猪存栏（万头）", color: "#f5b041", data: D.sows.map(([m, v]) => [ym(m), v]) }],
    { hlines: [{ y: 3750, label: "正常保有量 3,750" }] });
  lineChart($("#chart-ratio"), [{ name: "猪粮比", color: "#5aa9ff", data: D.ratio.map(([m, v]) => [ym(m), v]) }],
    { ymin: 3, yd: 1, hlines: [{ y: 5, label: "一级预警 5:1" }, { y: 7, label: "盈亏平衡约 7:1（2021 年预案）" }] });

  // 中枢统计表
  const rows = [[2010, 2017], [2021, 2025]].map(([a, b]) => {
    const s = A.filter(x => x.year >= a && x.year <= b && x.backyard);
    const p = s.reduce((t, x) => t + x.price, 0) / s.length, c = s.reduce((t, x) => t + x.backyard, 0) / s.length;
    return `<tr><td>${a}–${b}</td><td>${fmt(p, 2)}</td><td>${fmt(c, 2)}</td><td><b>${fmt(p / c, 2)}</b></td></tr>`;
  });
  $("#center-table").innerHTML = rows.join("");
}).catch(() => { $("#updated").textContent = "数据加载失败（本地打开请用浏览器直接打开 docs/index.html 所在的网址）"; });

/* ---------- 估值计算器 ---------- */
const PRESETS = {
  example: { H: 8190, W: 126.18, cost: 10.95, disc: 0, book: 765, minority: 3, shares: 56.998, price: 43,
    a2028: 13.6, a2031: 13.2, a2040: 12.7, a2050: 12.2, trough: 0.5, loss: -1.0, peak: 1.5, r: 10, g: 1 },
  blank: { H: "", W: 120, cost: "", disc: 0, book: "", minority: 0, shares: "", price: "",
    a2028: 13.6, a2031: 13.2, a2040: 12.7, a2050: 12.2, trough: 0.5, loss: -1.0, peak: 1.5, r: 10, g: 1 },
};
const PATHS = { base: [13.6, 13.2, 12.7, 12.2], slow: [13.7, 13.5, 13.1, 12.8], fast: [13.6, 13.0, 12.3, 11.8] };

function readP() {
  const p = {};
  $$("#calc input").forEach(i => p[i.name] = parseFloat(i.value));
  return p;
}
function fill(p) { $$("#calc input").forEach(i => { if (p[i.name] !== undefined) i.value = p[i.name]; }); calc(); }

function interp(anc, y) {
  const ks = Object.keys(anc).map(Number).sort((a, b) => a - b);
  if (y <= ks[0]) return anc[ks[0]];
  for (let i = 0; i < ks.length - 1; i++)
    if (y <= ks[i + 1]) return anc[ks[i]] + (anc[ks[i + 1]] - anc[ks[i]]) * (y - ks[i]) / (ks[i + 1] - ks[i]);
  return anc[ks[ks.length - 1]];
}

// 与研究报告 tools/value.py 同一算法
function value(p, rOverride) {
  const r = (rOverride ?? p.r) / 100, g = p.g / 100, N = 80;
  const kg = p.H * 1e4 * p.W;                      // 年出栏公斤数
  const book = p.book * 1e8, sh = p.shares * 1e8;
  const anc = { 2028: p.a2028, 2031: p.a2031, 2040: p.a2040, 2050: p.a2050 };
  const m = y => interp(anc, y) - p.disc - p.cost; // 每公斤赚的钱
  let v = 0, el = 0, parts = { trough: 0, peak: 0, near: 0, mid: 0, tail: 0 };
  while (el < p.trough - 1e-9) {
    const du = Math.min(1, p.trough - el); el += du;
    const x = kg * p.loss * du / (1 + r) ** el; v += x; parts.trough += x;
  }
  let c = 0;
  for (let t = 1; t <= N; t++) {
    const y = 2026 + p.trough + t;
    c = kg * m(y) - g * book;
    const x = c * (1 + g) ** (t - 1) / (1 + r) ** (p.trough + t);
    v += x; if (y <= 2035.5) parts.near += x; else if (y <= 2050.5) parts.mid += x; else parts.tail += x;
  }
  const tv = c * (1 + g) / (r - g) / (1 + r) ** (p.trough + N); v += tv; parts.tail += tv;
  const pk = kg * p.peak / (1 + r) ** (p.trough + 1); v += pk; parts.peak = pk;
  const k = (1 - p.minority / 100) / sh;
  Object.keys(parts).forEach(x => parts[x] *= k);
  return { v: v * k, parts, m };
}
function irr(p) {
  if (!(p.price > 0)) return null;
  let lo = 1.5, hi = 40;
  for (let i = 0; i < 60; i++) { const mid = (lo + hi) / 2; (value(p, mid).v > p.price) ? lo = mid : hi = mid; }
  return (lo + hi) / 2;
}
function calc() {
  const p = readP();
  if (["H", "W", "cost", "book", "shares"].some(k => !(p[k] > 0))) { $("#out").innerHTML = `<p class="note">填入公司参数后自动计算。</p>`; return; }
  const R = value(p), ir = irr(p);
  const yrs = [2028, 2031, 2035, 2040, 2050];
  $("#out").innerHTML = `
  <div class="kpis two"><div class="kpi"><label>每股内在价值（要求 ${fmt(p.r, 1)}% 年回报）</label><div class="v">${fmt(R.v, 1)}<small>元/股</small></div><div class="s">按此价或更低买入，预期回报不低于 ${fmt(p.r, 1)}%</div></div>
  <div class="kpi"><label>按当前价 ${p.price > 0 ? fmt(p.price, 2) : "—"} 元买入的预期年回报</label><div class="v">${ir == null ? "—" : fmt(ir, 1)}<small>%</small></div><div class="s">${ir == null ? "填入当前股价" : ir >= p.r ? "高于要求回报" : "低于要求回报"}</div></div></div>
  <table><tr><th>年份</th>${yrs.map(y => `<th>${y}</th>`).join("")}</tr><tr><td>每公斤赚的钱 m</td>${yrs.map(y => `<td>${fmt(R.m(y), 2)}</td>`).join("")}</tr></table>
  <table><tr><th>价值来自</th><th>低谷</th><th>低谷后高位</th><th>正常年份至 2035</th><th>2036–2050</th><th>2050 以后</th></tr>
  <tr><td>每股（元）</td><td>${fmt(R.parts.trough, 1)}</td><td>${fmt(R.parts.peak, 1)}</td><td>${fmt(R.parts.near, 1)}</td><td>${fmt(R.parts.mid, 1)}</td><td>${fmt(R.parts.tail, 1)}</td></tr></table>
  <table><tr><th>要求回报</th><th>8%</th><th>9%</th><th>10%</th><th>11%</th><th>12%</th></tr><tr><td>每股价值</td>${[8, 9, 10, 11, 12].map(x => `<td>${fmt(value(p, x).v, 1)}</td>`).join("")}</tr></table>`;
}
$$("#calc input").forEach(i => i.addEventListener("input", calc));
$$("[data-preset]").forEach(b => b.addEventListener("click", () => fill(PRESETS[b.dataset.preset])));
$$("[data-path]").forEach(b => b.addEventListener("click", () => {
  const [a, b2, c, d] = PATHS[b.dataset.path]; fill({ a2028: a, a2031: b2, a2040: c, a2050: d });
}));
fill(PRESETS.example);
