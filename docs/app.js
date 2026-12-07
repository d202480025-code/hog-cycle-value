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
  const x0 = opt.x0 ?? Math.min(...xs), x1 = Math.max(...xs);
  let y0 = opt.ymin ?? Math.floor(Math.min(...ys) * 0.95), y1 = opt.ymax ?? Math.ceil(Math.max(...ys) * 1.03);
  const xb = opt.xbreak;  // {at: 年份, frac: 该年份之前占的宽度比例}
  const sx = x => {
    const PW = W - L - R;
    if (!xb || xb.at <= x0 || xb.at >= x1) return L + (x - x0) / (x1 - x0 || 1) * PW;
    return x <= xb.at ? L + (x - x0) / (xb.at - x0) * PW * xb.frac
                      : L + PW * xb.frac + (x - xb.at) / (x1 - xb.at) * PW * (1 - xb.frac);
  };
  const sy = y => T + (1 - (y - y0) / (y1 - y0 || 1)) * (H - T - B);
  let g = "";
  const ticks = 5;
  for (let i = 0; i <= ticks; i++) {
    const v = y0 + (y1 - y0) * i / ticks, y = sy(v);
    g += `<line x1="${L}" x2="${W - R}" y1="${y}" y2="${y}" class="grid"/><text x="${L - 8}" y="${y + 4}" class="ax" text-anchor="end">${fmt(v, opt.yd ?? 0)}</text>`;
  }
  const yStep = Math.max(1, Math.round((x1 - x0) / 8));
  for (let yr = Math.ceil(x0); yr <= x1; yr += (xb && yr < xb.at ? (xb.step || 2) : xb ? 1 : yStep)) {
    g += `<text x="${sx(yr)}" y="${H - 8}" class="ax" text-anchor="middle">${yr}</text>`;
    if (xb && yr >= xb.at) g += `<line x1="${sx(yr)}" x2="${sx(yr)}" y1="${T}" y2="${H - B}" class="grid" opacity=".5"/>`;
  }
  if (xb) g += `<line x1="${sx(xb.at)}" x2="${sx(xb.at)}" y1="${T}" y2="${H - B}" stroke="currentColor" opacity=".35" stroke-dasharray="1 3"/><text x="${sx(xb.at) - 4}" y="${H - B - 6}" class="ax" text-anchor="end">← 横轴压缩</text>`;
  (opt.vmarks || []).forEach(v => { g += `<line x1="${sx(v.x)}" x2="${sx(v.x)}" y1="${T}" y2="${H - B}" class="hl"/><text x="${sx(v.x) + 4}" y="${T + 12}" class="ax">${v.label}</text>`; });
  (opt.points || []).forEach(p => { g += `<circle cx="${sx(p[0])}" cy="${sy(p[1])}" r="2.6" fill="currentColor"/><text x="${sx(p[0])}" y="${sy(p[1]) - 7}" class="ax" text-anchor="middle">${p[2]}</text>`; });
  (opt.bands || []).forEach(b => {
    const bx0 = sx(Math.max(b.x0, x0)), bx1 = sx(Math.min(b.x1, x1));
    if (bx1 <= bx0) return;
    const by0 = sy(Math.min(b.y1, y1)), by1 = sy(Math.max(b.y0, y0));
    g += `<rect x="${bx0}" y="${by0}" width="${bx1 - bx0}" height="${Math.max(0, by1 - by0)}" fill="${b.color}" opacity="${b.op ?? 0.16}"/>`;
    if (b.label) g += `<text x="${bx0 + 4}" y="${T + 12}" class="ax">${b.label}</text>`;
  });
  (opt.hlines || []).forEach(h => {
    g += `<line x1="${L}" x2="${W - R}" y1="${sy(h.y)}" y2="${sy(h.y)}" class="hl"/><text x="${W - R - 4}" y="${sy(h.y) - 5}" class="ax" text-anchor="end">${h.label}</text>`;
  });
  series.forEach(s => {
    let d = "", pen = false;
    let px = null;
    s.data.forEach(([x, y], i) => {
      if (y == null) { pen = false; return; }
      if (opt.gap && px != null && x - px > opt.gap) pen = false;   // 缺数据的月份断开
      px = x;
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

  const A = D.annual, CI = D.cpi_index || {}, BY = D.cpi_base_year;
  // 实际价格：按 CPI 换算成 BY 年物价；还没有全年 CPI 的年份按 BY 年计
  const defl = (y, v) => v == null ? null : v / (CI[String(y)] ?? 1);
  const PATH = [[2026, 13.9], [2028, 13.6], [2031, 13.2], [2035, 12.98]];  // 只画到 2035，后段见计算器
  function drawCenter(real) {
    const f = real ? defl : (y, v) => v;
    const S = [
      { name: real ? `月度活猪价（按 ${BY} 年物价）` : "月度活猪价（集贸，当年价）", color: "#5aa9ff", w: 1.6, data: D.price.map(([m, v]) => [ym(m), f(+m.slice(0, 4), v)]) },
      { name: "散户完全成本（年度，长期价格中枢）", color: "#f5b041", step: true, w: 2.4, data: A.map(a => [a.year, f(a.year, a.backyard)]) },
      { name: "规模场完全成本（年度）", color: "#3ecf8e", step: true, dash: "5 4", data: A.map(a => [a.year, f(a.year, a.scale)]) },
    ];
    if (real) S.push({ name: "估值用的长期猪价路径（不变价，基准）", color: "#c0392b", dash: "2 4", w: 2, data: PATH });
    lineChart($("#chart-center"), S, { ymin: 4, h: 360 });
    $$("[data-real]").forEach(b => b.classList.toggle("on", (b.dataset.real === "1") === real));
    const rows = [[2010, 2017], [2021, 2025]].map(([a, b]) => {
      const s = A.filter(x => x.year >= a && x.year <= b && x.backyard);
      const p = s.reduce((t, x) => t + f(x.year, x.price), 0) / s.length, c = s.reduce((t, x) => t + f(x.year, x.backyard), 0) / s.length;
      return `<tr><td>${a}–${b}</td><td>${fmt(p, 2)}</td><td>${fmt(c, 2)}</td><td><b>${fmt(p / c, 2)}</b></td></tr>`;
    });
    $("#center-table").innerHTML = rows.join("");
    $("#center-unit").textContent = real ? `元/kg，按 ${BY} 年物价` : "元/kg，当年价";
  }
  $$("[data-real]").forEach(b => b.onclick = () => drawCenter(b.dataset.real === "1"));
  drawCenter(true);

  // 能繁母猪：全部历史 + 三版调控方案的绿/黄/红区（按月份切换）
  const bands = [];
  const end = ym(D.sows[D.sows.length - 1][0]) + 0.3;
  (D.sow_regimes || []).forEach(g => {
    const a = ym(g.from) - 1 / 24, b = g.to ? ym(g.to) + 1 / 24 : end, N = g.normal / 100;
    bands.push({ x0: a, x1: b, y0: 0, y1: 1e5, color: "#e74c3c", op: 0.10 });
    bands.push({ x0: a, x1: b, y0: g.yellow[0] * N, y1: g.yellow[1] * N, color: "#f1c40f", op: 0.22 });
    bands.push({ x0: a, x1: b, y0: g.green[0] * N, y1: g.green[1] * N, color: "#2ecc71", op: 0.28 });
    bands.push({ x0: a, x1: b, y0: g.normal - 4, y1: g.normal + 4, color: "#2e7d32", op: 0.9 });
  });
  const sw = D.sows.map(([m, v]) => [ym(m), v]);
  lineChart($("#chart-sows"), [
    { name: "能繁母猪存栏（万头；2021 年前为年末/季末数）", color: "#1f2328", w: 2, data: sw },
  ], { bands, ymin: 2800, ymax: 5400, h: 400, xbreak: { at: 2021, frac: 0.40, step: 1 },
       points: D.sows.filter(([m]) => m < "2021-01" || (m >= "2021-06" && /-(03|06|09|12)$/.test(m))).map(([m, v]) => [ym(m), v, Math.round(v)]) });
  // 区间数值表
  const fmt0 = x => Math.round(x).toLocaleString();
  $("#sow-zones").innerHTML = (D.sow_regimes || []).map(g => {
    const N = g.normal / 100, c = x => fmt0(x * N);
    return `<tr><td>${g.from}${g.to ? " 至 " + g.to : " 起（现行）"}</td><td><b>${g.normal.toLocaleString()}</b></td>
      <td>${c(g.green[0])}–${c(g.green[1])}<br><span class="note">${g.green[0]}%–${g.green[1]}%</span></td>
      <td>${c(g.yellow[0])}–${c(g.green[0])}，${c(g.green[1])}–${c(g.yellow[1])}<br><span class="note">${g.yellow[0]}%–${g.green[0]}%，${g.green[1]}%–${g.yellow[1]}%</span></td>
      <td>低于 ${c(g.yellow[0])} 或高于 ${c(g.yellow[1])}<br><span class="note">&lt;${g.yellow[0]}%，&gt;${g.yellow[1]}%</span></td></tr>`;
  }).join("");
  const cur = (D.sow_regimes || []).slice(-1)[0];
  if (cur) $("#k-sows-t").textContent += ` · 正常保有量 ${cur.normal.toLocaleString()} 的 ${fmt(k.sows[1] / cur.normal * 100, 1)}%`;
  lineChart($("#chart-ratio"), [{ name: "猪粮比", color: "#5aa9ff", data: D.ratio.map(([m, v]) => [ym(m), v]) }],
    { ymin: 3, yd: 1, gap: 0.2, h: 340, vmarks: D.ratio_switch ? [{ x: ym(D.ratio_switch), label: "← 集贸口径 | 发改委口径 →" }] : [], hlines: [{ y: 5, label: "一级预警 5:1" }, { y: 7, label: "盈亏平衡约 7:1（2021 年预案）" }] });

}).catch(() => { $("#updated").textContent = "数据加载失败（本地打开请用浏览器直接打开 docs/index.html 所在的网址）"; });

/* ---------- 估值计算器 ---------- */
const PRESETS = {
  example: { H: 8190, W: 126.18, cost: 11.11, disc: 0, book: 765, minority: 3, shares: 56.998, price: 43,
    a2028: 13.6, a2031: 13.2, a2040: 12.7, a2050: 12.2, trough: 0.5, loss: -1.0, peak: 1.5, r: 10, g: 1, pi: 2, debt: 0, cash: "" },
  blank: { H: "", W: 120, cost: "", disc: 0, book: "", minority: 0, shares: "", price: "",
    a2028: 13.6, a2031: 13.2, a2040: 12.7, a2050: 12.2, trough: 0.5, loss: -1.0, peak: 1.5, r: 10, g: 1, pi: 2, debt: 0, cash: "" },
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
  const pi = (p.pi || 0) / 100, inf = t => (1 + pi) ** t;   // 猪价、成本都按不变价填，这里统一乘上通胀
  const kg = p.H * 1e4 * p.W;                      // 年出栏公斤数
  const book = p.book * 1e8, sh = p.shares * 1e8;
  const anc = { 2028: p.a2028, 2031: p.a2031, 2040: p.a2040, 2050: p.a2050 };
  const m = y => interp(anc, y) - p.disc - p.cost; // 每公斤赚的钱
  let v = 0, el = 0, parts = { trough: 0, peak: 0, near: 0, mid: 0, tail: 0 };
  while (el < p.trough - 1e-9) {
    const du = Math.min(1, p.trough - el); el += du;
    const x = kg * p.loss * du * inf(el) / (1 + r) ** el; v += x; parts.trough += x;
  }
  let c = 0;
  for (let t = 1; t <= N; t++) {
    const y = 2026 + p.trough + t;
    c = kg * m(y) - g * book;
    const x = c * (1 + g) ** (t - 1) * inf(p.trough + t) / (1 + r) ** (p.trough + t);
    v += x; if (y <= 2035.5) parts.near += x; else if (y <= 2050.5) parts.mid += x; else parts.tail += x;
  }
  const G = (1 + g) * (1 + pi) - 1;
  const tv = r > G ? c * (1 + g) ** (N - 1) * inf(p.trough + N) * (1 + G) / (r - G) / (1 + r) ** (p.trough + N) : NaN; v += tv; parts.tail += tv;
  const pk = kg * p.peak * inf(p.trough + 1) / (1 + r) ** (p.trough + 1); v += pk; parts.peak = pk;
  const k = (1 - p.minority / 100) / sh;
  Object.keys(parts).forEach(x => parts[x] *= k);
  parts.debt = -(p.debt || 0) * 1e8 / sh;                    // 要另外偿还的有息负债，全部由股东承担
  const troughLoss = p.loss < 0 ? -kg * p.loss * p.trough / 1e8 : 0; // 低谷累计亏损（亿元，未折现）
  return { v: v * k + parts.debt, parts, m, troughLoss };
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
  <table><tr><th>价值来自</th><th>低谷</th><th>低谷后高位</th><th>正常年份至 2035</th><th>2036–2050</th><th>2050 以后</th><th>扣负债</th></tr>
  <tr><td>每股（元）</td><td>${fmt(R.parts.trough, 1)}</td><td>${fmt(R.parts.peak, 1)}</td><td>${fmt(R.parts.near, 1)}</td><td>${fmt(R.parts.mid, 1)}</td><td>${fmt(R.parts.tail, 1)}</td><td>${fmt(R.parts.debt, 1)}</td></tr></table>
  ${p.cash > 0 ? `<p class="note">${R.troughLoss > p.cash ? "<b>⚠ 扛不过低谷：</b>" : "低谷检查："}低谷按你填的参数累计亏约 ${fmt(R.troughLoss, 0)} 亿元，可动用现金和未用授信 ${fmt(p.cash, 0)} 亿元。${R.troughLoss > p.cash ? "缺口要靠增发、卖资产或债务重组补，现有股东会被摊薄，上面的每股价值不再成立。" : "够用，但还要扣掉期间到期的债。"}</p>` : ""}
  <table><tr><th>要求回报</th><th>8%</th><th>9%</th><th>10%</th><th>11%</th><th>12%</th></tr><tr><td>每股价值</td>${[8, 9, 10, 11, 12].map(x => `<td>${fmt(value(p, x).v, 1)}</td>`).join("")}</tr></table>`;
}
$$("#calc input").forEach(i => i.addEventListener("input", calc));
$$("[data-preset]").forEach(b => b.addEventListener("click", () => fill(PRESETS[b.dataset.preset])));
$$("[data-path]").forEach(b => b.addEventListener("click", () => {
  const [a, b2, c, d] = PATHS[b.dataset.path]; fill({ a2028: a, a2031: b2, a2040: c, a2050: d });
}));
fill(PRESETS.example);
