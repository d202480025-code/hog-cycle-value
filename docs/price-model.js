// 先加载 report-data.js。调用 hogPriceModel(["2026-12.能繁=3500"], 0.25)。
(function () {
  "use strict";
  const {log, exp} = Math;
  const fields = {
    能繁: "能繁母猪_万头", 出场价: "全国出场价_元每公斤", 成本: "行业成本_元每公斤",
    产肉: "当季猪肉产量_万吨", 存栏: "季末生猪存栏_万头"
  };
  const index = m => Number(m.slice(0,4))*12 + Number(m.slice(5))-1;
  const gap = (a,b) => index(b)-index(a);
  function add(m,k) {
    const i = index(m)+k;
    return String(Math.floor(i/12)).padStart(4,"0")+"-"+String(i%12+1).padStart(2,"0");
  }
  const sum = xs => xs.reduce((a,b) => a+b,0);
  const mean = xs => sum(xs)/xs.length;
  const range = n => Array.from({length:n}, (_,i) => i+1);
  function checkMonth(m,at) {
    if (!/^\d{4}-(0[1-9]|1[0-2])$/.test(m)) throw Error(at+"：月份不对，要写成 2027-01 这样，月份从 01 到 12。");
  }
  function checkNumber(v,key,at) {
    if (!Number.isFinite(v) || v<0) throw Error(at+"：数字不对，要填普通数字，不能是文字、负数、nan、inf 或大得离谱的数。");
    if (key === "成本" && v === 0) throw Error(at+"：成本不能是 0。没有数就留空，会沿用之前最近一个月的成本。");
  }
  function last(xs) {
    if (!xs.length) throw Error("缺少起点数据");
    return xs[xs.length-1];
  }

  function prepare(T,C,link) {
    const months = Object.keys(T).sort();
    const latest = key => last(months.filter(m => T[m][key]));
    const b = link ?? C.b;
    const t0 = latest("出场价");
    if (t0 >= "2027-12") throw Error("2027 年已有全年实际价");
    const sows = {}, margin = {};
    const ms = months.filter(m => T[m].能繁);
    for (const m of ms) sows[m] = log(T[m].能繁);
    for (let i=1; i<ms.length; i++) {
      const a = ms[i-1], z = ms[i], n = gap(a,z);
      for (let k=1; k<n; k++) sows[add(a,k)] = sows[a]+(sows[z]-sows[a])*k/n;
    }
    const n0 = last(ms);
    const costs = {};
    let known = null;
    for (const m of months) {
      costs[m] = known = T[m].成本 || known;  // 没填成本的月份，用它之前最近一个有成本的月份
      if (T[m].出场价 && known) margin[m] = log(T[m].出场价/known);
    }
    const q = last(months.filter(m => T[m].产肉 && T[m].存栏));
    const prior = range(4).map(k => T[add(q,-3*k)]?.产肉);
    if (prior.some(x => x == null) || !T[add(q,-12)].存栏) throw Error("缺少连续季度产肉或上年同期存栏");
    if (gap(q,t0)<0 || gap(q,t0)>6) throw Error("价格与产肉月份相差太远");
    const meat = sum(prior), stock = log(T[q].存栏/T[add(q,-12)].存栏);
    const cost = costs[t0];
    function drive(m,mg) {
      const lack = range(12).map(k => add(m,k-13)).find(x => !(x in mg));
      if (lack) throw Error(lack+" 缺出场价，或者它和之前的月份都没有成本。请补上。");
      return (C.cs+C.bs*mean(range(12).map(k => mg[add(m,-k)])))/12;
    }
    const res = (sows[n0]-sows[add(n0,-3)])/3-drive(n0,margin);
    function sow(m,S,mg) {
      let prev = last(Object.keys(S).sort());
      while (prev<m) {
        const x = add(prev,1);
        S[x] = S[prev]+drive(x,mg)+res*0.5**(gap(n0,x)/6);
        prev = x;
      }
      return S[m];
    }
    const lag = (m,S,mg) => log(mean([9,10,11].map(k => exp(sow(add(m,-k),S,mg)))));
    const base = log(meat)+C.ci+C.bi*stock, S0 = {...sows};
    const baseLag = mean(range(6).map(k => lag(add(q,k),S0,margin)));
    const pop = m => C.pop*exp(C.gp*gap("2026-12",m)/12);
    const supply = (m,S,mg) => exp(base+C.g0*(gap(q,m)-3.5)/12+b*(lag(m,S,mg)-baseLag))
      +C.net+C.frozen*(m>t0);
    const now = supply(t0,S0,margin);
    const season = C["s"+t0.slice(5)], demand = C.phi*log(now/pop(t0));
    const u0 = log(T[t0].出场价)-season-demand;
    return {t0,q,n0,sows,margin,cost,sow,supply,pop,u0,modelNow:exp(C.a+season+demand),base,baseLag,res};
  }

  function solve(P,C,fill) {
    const S = {...P.sows}, mg = {...P.margin}, goal = P.u0+fill*(C.a-P.u0);
    return range(gap(P.t0,"2027-12")).map(h => {
      const m = add(P.t0,h), s = P.sow(m,S,mg), Q = P.supply(m,S,mg);
      const u = goal+(P.u0-goal)*C.rho**h;
      const p = exp(u+C["s"+m.slice(5)]+C.phi*log(Q/P.pop(m)));
      mg[m] = log(p/P.cost);
      const row = {月份:m,猪价:p,能繁:exp(s),供肉:Q,人均:Q/P.pop(m)*1000};
      if (![p,row.能繁,Q,row.人均].every(Number.isFinite)) throw Error("算不出有效数字。请检查数据有没有缺月份，或者有没有填得离谱的数。");
      return row;
    });
  }

  window.hogPriceModel = function(sets=[],link=null) {
    const {inputs,coefficients} = window.REPORT;
    const C = Object.fromEntries(coefficients.rows.map(r => [r.代号,r.值]));
    const T = {};
    for (const r of inputs.rows) {
      checkMonth(r.月份,"月度数据 "+r.月份);
      for (const [k,c] of Object.entries(fields)) {
        if (r[c] != null) checkNumber(r[c],k,"月度数据 "+r.月份+"."+k+"="+r[c]);
      }
      T[r.月份] = Object.fromEntries(Object.entries(fields).map(([k,c]) => [k,r[c]]));
    }
    if (link !== null && !Number.isFinite(link)) throw Error("传导系数须为数字，不能是 "+link+"。");
    for (const change of sets) {
      const match = /^([^.=]*)\.(能繁|出场价|成本|产肉|存栏)=(.*)$/.exec(change);
      if (!match) throw Error("看不懂 "+change+"。写法：2026-12.能繁=3500。能改的项目："+Object.keys(fields).join("、"));
      const [,m,key,value] = match;
      checkMonth(m,change);
      if (value !== "") checkNumber(/^\d*\.?\d*$/.test(value) ? Number(value) : NaN,key,change);
      (T[m] ??= {})[key] = value === "" ? null : Number(value);
    }
    const P = prepare(T,C,link);
    const done = Object.keys(T).sort().filter(m => m.startsWith("2027-") && T[m].出场价)
      .map(m => ({月份:m,猪价:T[m].出场价}));
    const lines = {};
    for (const [name,fill] of [["差价全补回",1],["基准（补一半）",0.5],["差价全不补",0]]) {
      const rows = solve(P,C,fill);
      const annual = mean([...done,...rows].filter(r => r.月份.startsWith("2027-")).map(r => r.猪价));
      lines[name] = {rows,annual};
    }
    return {lines,done,t0:P.t0,q:P.q,n0:P.n0,modelNow:P.modelNow};
  };
})();
