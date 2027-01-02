'use strict';
const el = id => document.getElementById(id);
const put = (id, html) => { el(id).innerHTML = html; };
const NA = '暂无', finite = Number.isFinite, last = list => list.at(-1);
const data = window.DATA || {}, report = window.REPORT || {};
const rows = key => report[key]?.rows || [];
const paths = new WeakMap();
for (const [key, group] of Object.entries(report)) {
  group.rows?.forEach((row, i) => paths.set(row, [key, i]));
}
const fmt = (v, digits) => v == null || v === '' ? NA :
  digits == null ? String(v) : finite(v) ? v.toFixed(digits) : NA;
// 每个报告数保留行列坐标，验页时独立回查 JSON。
function ref(row, field, digits, tag='span') {
  const [key, i] = paths.get(row) || [];
  if (!key) return NA;
  return `<${tag} data-ref="${key}/${i}/${field}" data-dp="${digits ?? ''}">${fmt(row[field],digits)}</${tag}>`;
}
const note = (name, dp) => ref(rows('notes').find(r=>r.name===name),'value',dp);
const months = rows('monthly'), base = '基准（补一半）';
// 起点是最后一个有猪价的月份。那个月缺别的项，就用它之前最近一个有数的月份。
const inputRows = [...rows('inputs')].sort((a,b)=>a.月份<b.月份?-1:1);
const start = last(inputRows.filter(r=>r.全国出场价_元每公斤));
const latest = key => last(inputRows.filter(r=>r.月份<=start?.月份 && r[key]));
const sow = last(rows('sows')), link = rows('coefficients').find(r=>r.代号==='b');
const year = months[0]?.月份?.slice(0,4) || NA;
const centers = rows('center').filter(r => [year, start?.月份?.slice(0,4)].includes(String(r.年份)));
const recent = rows('sensitivity').find(r=>r.改哪个?.includes('近年）'));
const phi = rows('coefficients').find(c=>c.代号==='phi')?.值;
const standard = rows('sensitivity').find(r=>r.取值===Number(phi?.toFixed(2)));
const avg = () => ref(standard,'2027全年',2);
const survey = r => {
  const [month,day] = r.调查日?.match(/\d+/g) || [];
  return Number(month)*100+Number(day);
};
const farm = [...rows('farm')].sort((a,b)=>survey(a)-survey(b)).pop();
const price = () => ref(start,'全国出场价_元每公斤',2);
const sowCount = () => ref(sow,'能繁万头',1);
// 能繁的年月跟着能繁那张表走，不一定和起点同月。
const sowTitle = () => sow?.月份?.endsWith('-12') ? sow.月份.slice(0,4)+' 年底能繁母猪' : ref(sow,'月份')+' 月底能繁母猪';
const sowMonth = () => sow?.月份===start?.月份 ? '' : ref(sow,'月份')+' ';
const sowRange = () => ref(sow,'下限',0)+'–'+ref(sow,'上限',0);
const band = r => ref(r,'下限',2)+'–'+ref(r,'上限',2);
const chapter = (section, text) => `<a href="report/index.html#section-${section}">${text} ↗</a>`;
const metric = (title, value, unit) => `<div>${title}<div class="number">${value} <small>${unit}</small></div></div>`;
put('hero-year',' '+year+' ');
put('date', report.monthly?.date || NA);
el('year').textContent = year+' 年怎么走';
el('updated').textContent = '每日数据更新于 '+(data.updated || NA);
function headline(title, value, unit, detail, confidence, section) {
  return `<a href="report/index.html#section-${section}">${metric(title,value,unit)}
    <small>${detail}</small><span class="confidence">把握 · ${confidence}　↗</span></a>`;
}
put('summary',
  headline(sowTitle(),sowCount(),'万头','估计范围 '+sowRange()+' 万头','中',17)+
  headline(year+' 年出场均价 · 基准',avg(),'元/公斤','八成范围 '+note('全年八成范围')+' 元','低',18)+
  headline(year+' 年长期中枢',ref(last(centers),'中枢_当年价',2),'元/公斤','估计范围 '+band(last(centers))+' 元','方向高，水平中',9));
const indicators = [
  ['price','活猪集贸月均价','元/公斤'], ['ratio','猪粮比 · 月均','∶ 1'],
  ['sows','能繁母猪 · 期末','万头'], ['piglet','仔猪集贸价','元/公斤']
];
put('actual', `<div class="kpis">${indicators.map(([key,title,unit])=>{
  const [date,value] = data.kpi?.[key] || [];
  return `<div>${metric(title,fmt(value,key==='sows'?0:2),unit)}<small>${date || NA}</small></div>`;
}).join('')}</div>
<div class="strip"><b>报告最近一周</b><span>全国出场价 ${ref(farm,'全国出场价',2)} 元/公斤</span>
<small>调查日 ${farm?.公布日期?.slice(0,4) || NA} 年 ${ref(farm,'调查日')} · 和集贸价口径不同</small></div>
<div class="strip estimate"><b>我们估的</b><span>${ref(start,'月份')} 全国出场均价 ${price()} 元/公斤，${sowMonth()}月底能繁 ${sowCount()} 万头</span>
<small>${chapter(16,'猪价估法')}　${chapter(17,'母猪估法')}</small></div>`);
put('explain', `<h3>肉多了，要降价才卖得完</h3>
<p>先看栏里有多少猪，再看母猪能生多少仔，推算每个月能供多少肉。人均供肉多 ${note('供肉变化')}，猪价变化约为 ${note('人均供肉多1%时猪价变化')}%，跌幅大致在 ${note('需求范围')}。</p>
<p>养猪亏钱，养殖户就少留母猪。成本通过以后能供多少肉影响猪价。</p>
<h3>长期中枢逐年下移</h3><p>中枢是让养殖户不扩产也不减产的价格。饲料变便宜，养猪效率提高，中枢也跟着降。单年均价可能离它很远。</p>${chapter(9,'中枢怎么算')}`);
put('anchors',centers.map(r=>`<span>${ref(r,'年份')} 年　<b>${ref(r,'中枢_当年价',2)}</b> <small>（${band(r)}）</small></span>`).join(''));
put('accuracy', `<h3>基准只补回一半差价</h3>
<p>年末出场均价估计比供需模型低 ${ref(standard,'12月差价',2)} 元。差价若全补回，全年均价 ${note('全补回')} 元，全不补是 ${note('全不补')} 元。上半年要卖的猪已在栏里，母猪减少的影响到年中才明显。</p>
<h3>把握低，目前期货更准</h3>
<p>往后看一年，模型平均差 ${note('模型一年平均误差')} 元，期货差 ${note('期货一年平均误差')} 元。</p>
<p>若近几年母猪和产肉的关系更可靠，传导系数只有 ${ref(recent,'取值')}，全年约 <b>${ref(recent,'2027全年',1)} 元</b>。</p>`);
put('futures', `期货只作对照。用 ${ref(rows('futures')[0],'交易日')} 大商所结算价加 ${note('期货加价')} 元折成全国出场价，缺合约的月份用相邻合约估算。`);
function table(headers, body, cls='') {
  return `<table class="${cls}"><thead><tr>${headers.map(h=>`<th>${h}</th>`).join('')}</tr></thead><tbody>${body.map(row=>`<tr>${row.map((c,i)=>`<td data-label="${headers[i]}">${c}</td>`).join('')}</tr>`).join('')}</tbody></table>`;
}
const cash = rows('cash').filter(r=>r.猪价线==='基准' && r.可转债!=='借新还旧');
const companies = cash.filter(r=>r.借款==='全部能续');
const tight = r => cash.find(c=>c.公司===r?.公司 && c.借款==='只续九成');
const mu = companies.find(r=>r.公司==='牧原'), funds = rows('funds').find(r=>r.公司==='牧原');
put('sector', `按基准均价 ${avg()} 元/公斤估算，唐人神、天康两种情况下都够用。天邦、东瑞没查到足够的备用资金，合占全国出栏 ${note('出栏占比')}%。现金用完不等于破产，未披露的授信按零算。`);
put('cash', `<h3>自有现金首次用完的月份</h3>`+table(['公司','借款全续','只续九成'],companies.map(r=>[r.公司,ref(r,'哪月用完'),ref(tight(r),'哪月用完')]),'numeric')+
  `<small>假设可转债用现金还。“够用”指能撑到 ${ref(last(months),'月份')} 底。</small>`);
put('august', `<h3>牧原 · ${ref(funds,'可转债到期月')}</h3>
<p>约 ${ref(funds,'可转债要还',0)} 亿元可转债到期。按每年更新设备花 ${ref(funds,'明年一年设备更新')} 亿元估算，还债后月底现金为</p>
<div class="duo">${metric('全续',ref(mu,'最低剩多少',0),'亿元')}${metric('只续九成',ref(tight(mu),'最低剩多少',0),'亿元')}</div>
<p>负数是缺口。设备开支若升至每年 ${note('设备上档')} 亿元，借款全续也缺 ${note('设备缺口')} 亿元。</p>
<small>报告查到未用授信超过 ${ref(funds,'未用授信')} 亿元，能否提取还要看银行。</small>`);
const threshold = name=>ref(rows('thresholds').find(r=>r.名称===name),'值');
const peak = rows('peaks').find(r=>r.猪价线==='基准');
const tradingDay = rows('futures')[0];
const signals = [
  `自繁自养每头利润四周平均到 ${threshold('利润门槛')} 元`,
  '能繁母猪'+note('信号②'),
  `约半年后的期货比现货低 ${threshold('期货门槛')}% 以上`,
  `猪价四周均价同比涨过 ${threshold('同比门槛')}%，再回落 ${threshold('同比回落')} 个百分点`
];
const history = rows('history').filter(r=>r.哪些公司==='牧原')
  .sort((a,b)=>a.信号?.codePointAt(0)-b.信号?.codePointAt(0));
put('history', `<p>历史只有四到五轮。下表统计牧原，命中指${note('命中')}。利润门槛是事后选的，把握低。</p>`+
  table(['信号','响过','命中','这一轮'],history.map((r,i)=>{
    const now=rows('current').find(t=>t.信号?.[0]===r.信号?.[0]);
    return [signals[i],ref(r,'响过几次')+' 次',ref(r,'命中')+' 次',ref(now,'结果')+' · '+ref(now,'依据')];
  }),'signals')+
  `<small>检查日 ${ref(rows('current')[0],'检查日')}。${year} 年基准下四周平均利润最高约 ${ref(peak,'2027年每头利润四周平均最高',0)} 元/头，只有偏紧情形能触发利润信号。</small>`);
put('returns', `<h3>按利润信号操作，过去不如一直拿着</h3>
<p>${note('回测起点')} 至 ${ref(tradingDay,'交易日')}，按信号卖出、下轮亏损再买回。</p>
<div class="duo">${metric('一直持有',note('一直拿着'),'倍')}${metric('按信号操作',note('按信号'),'倍')}</div>
<small>牧原当年高速扩产，今天的条件已经变了。温氏、新希望、正邦按同样办法做，都比一直拿着好。</small>`);
const values = rows('value');
put('value', `<h3>牧原每股价值估算 <small>元/股</small></h3>`+
  table(['成本领先','估企业再扣债','长期续借'],values.slice(0,3).map(r=>{
    const pair = values.filter(t=>t.成本领先怎么走===r.成本领先怎么走);
    return [r.成本领先怎么走,...['先算企业再扣债','借款长期续借'].map(k=>pair.map(t=>ref(t,k,0)).join(' / '))];
  }),'numeric')+`<small>设备开支依次为${ref(values[0],'更新设备花多少')}、${ref(last(values),'更新设备花多少')}。误差很大，只看方向。${chapter(53,'估值算法')}</small>`);
for (const key of ['risks','calendar']) {
  const fields = Object.keys(rows(key)[0] || {});
  put(key,fields.length ? table(fields,rows(key).map(r=>fields.map(k=>ref(r,k))),'evidence') : NA);
}

// 共用坐标轴，历史数据按实际月份间隔排布。标签在图外侧单独排开。
const line = (key,name,color='teal',dash='',dp=2)=>({key,name,color,dash,dp});
const charts = new Map();
function chart(id, list, xKey, lines, range, zones) {
  const box = el(id);
  const draw = () => {
    const W = box.clientWidth, compact = W<480, H = lines.length>1 ? 300 : 233;
    if (!W) return;
    const R = W-(compact?72:96), L = zones?43:32, T=17, B=H-30;
    const asMonth = v => typeof v==='number' ? v*12 : Number(v?.slice(0,4))*12+Number(v?.slice(5,7))-1;
    const points = list.filter(r=>r && finite(asMonth(r[xKey])));
    const index = r=>asMonth(r[xKey]);
    const values = points.flatMap(r=>[...lines.map(l=>r[l.key]),...(range || []).map(k=>r[k])]).filter(finite);
    const bands = (zones||[]).filter(z=>finite(z?.normal)&&z.green?.length===2&&z.yellow?.length===2&&[...z.green,...z.yellow].every(finite));
    for (const z of bands) values.push(...z.yellow.map(p=>p*z.normal/100));
    if (!values.length || points.length<2) { box.textContent=NA;return; }
    const startX=index(points[0]), endX=index(last(points));
    const lo=Math.min(...values), hi=Math.max(...values), dy=(hi-lo || 1)/4;
    const size=10**Math.floor(Math.log10(dy));
    const step=([1,1.5,2,2.5,3,4,5,6,8,10].find(k=>k*size>=dy) || 10)*size;
    const low=Math.floor(lo/step)*step, high=Math.ceil(hi/step)*step || step;
    const x=v=>L+(R-L)*(v-startX)/(endX-startX || 1), X=r=>x(index(r));
    const y=v=>B-(B-T)*(v-low)/(high-low || 1);
    const color = c=>`var(--${c})`;
    const text=(a,b,t,anchor='start',c='muted')=>`<text x="${a}" y="${b}" fill="${color(c)}" text-anchor="${anchor}">${t}</text>`;
    const segment=(a,b,c,d,stroke='rule',dash='')=>`<line x1="${a}" y1="${b}" x2="${c}" y2="${d}" stroke="${color(stroke)}" stroke-dasharray="${dash}"/>`;
    let svg='';
    for(let v=low;v<=high+step/100;v+=step) {
      svg+=segment(L,y(v),R,y(v))+text(L-6,y(v)+4,Math.round(v*100)/100,'end');
    }
    for(const z of bands) {
      const a=Math.max(L,x(asMonth(z.from))), b=Math.min(R,z.to?x(asMonth(z.to)+1):R);
      if (!(a<b)) continue;
      for (const [key,c] of [['yellow','orange'],['green','teal']]) {
        const [p,q]=z[key].map(n=>y(n*z.normal/100));
        svg+=`<rect x="${a}" y="${q}" width="${b-a}" height="${p-q}" fill="${color(c)}" opacity="${key==='green'?.24:.13}"/>`;
      }
      svg+=segment(a,y(z.normal),b,y(z.normal),'muted','4 4');
    }
    if(range && points.every(r=>range.every(k=>finite(r[k])))) {
      const edge=(arr,k)=>arr.map(r=>X(r)+','+y(r[k])).join(' ');
      svg+=`<polygon points="${edge(points,range[0])} ${edge([...points].reverse(),range[1])}" fill="var(--teal)" opacity=".14"/>`;
    }
    const monthly = xKey==='月份';
    if (monthly) {
      const ticks = compact?4:6;
      for(let i=0;i<=ticks;i++) {
        const pos=startX+(endX-startX)*i/ticks;
        const pt=points.reduce((a,b)=>Math.abs(index(a)-pos)<Math.abs(index(b)-pos)?a:b);
        svg+=text(X(pt),B+22,Number(pt[xKey].slice(5))+'月','middle');
      }
    } else {
      // 年份标在当年 1 月的位置。
      const first=Math.ceil(startX/12), final=Math.floor(endX/12);
      const every=Math.max(1,Math.ceil((final-first+1)/Math.max(2,Math.min(10,Math.floor((R-L)/52)))));
      for(let v=final;v>=first;v-=every) svg+=text(x(v*12),B+22,v,'middle');
    }
    const render = (r,l,tag='span')=>paths.has(r)?ref(r,l.key,l.dp,tag):fmt(r[l.key],l.dp);
    if (id==='center') {
      centers.forEach((r,i)=>{
        if (!finite(r.中枢_当年价)) return;
        const a=X(r), b=y(r.中枢_当年价), labelY=i ? B-22 : T+22;
        const label=ref(r,'年份',null,'tspan')+' · '+ref(r,'中枢_当年价',2,'tspan');
        svg+=segment(a,b,a,labelY+(i?-14:7),'teal','3 3')+
          text(a,labelY,label,'middle','teal')+
          `<circle cx="${a}" cy="${b}" r="4" stroke="var(--paper)" fill="var(--teal)"/>`;
      });
    }
    const ends=[];
    for(const l of [...lines].reverse()) {
      let path='', move=true;
      for(const r of points) {
        if (!finite(r[l.key])) {move=true;continue;}
        path+=(move?'M':'L')+X(r)+' '+y(r[l.key]);move=false;
      }
      svg+=`<path d="${path}" stroke="${color(l.color)}" stroke-width="${l===lines[0]?3:2}" stroke-dasharray="${l.dash}" stroke-linejoin="round" fill="none"/>`;
      const r=last(points);
      if (finite(r[l.key])) ends.push({l,pos:y(r[l.key])});
    }
    ends.sort((a,b)=>a.pos-b.pos);
    let bottom=T-24;
    for(const e of ends) {e.at=bottom=Math.max(bottom+36,e.pos);}
    bottom=B+26;
    for(const e of ends.reverse()) {
      bottom=Math.min(bottom-36,e.at);
      svg+=segment(R,e.pos,R+12,bottom,e.l.color)+text(R+15,bottom-3,e.l.name,'start',e.l.color)+
        text(R+15,bottom+13,render(last(points),e.l,'tspan'),'start',e.l.color);
    }
    box.innerHTML=`<svg class="plot" width="100%" height="${H}" tabindex="0" role="group" aria-label="${lines.map(l=>l.name).join('、')}，用左右键切换日期">${svg}<g class="focus"></g></svg><div class="readout"></div>`;
    const plot=box.firstChild;
    let current;
    const select = i=>{
      current=Math.max(0,Math.min(points.length-1,i));
      const r=points[current], a=X(r);
      plot.lastChild.innerHTML=segment(a,T,a,B,'muted','2 4')+lines.map(l=>finite(r[l.key])?
        `<circle cx="${a}" cy="${y(r[l.key])}" r="4" fill="${color(l.color)}" stroke="var(--paper)" stroke-width="1.5"/>`:'').join('');
      const date=paths.has(r)?ref(r,xKey):r[xKey];
      const z=bands.find(v=>v.from<=date && (!v.to || date<=v.to));
      const normal=z ? `<span>正常保有量 ${z.normal}</span>` : '';
      box.lastChild.innerHTML=`<b>${date}</b>`+normal+lines.map(l=>`<span style="color:${color(l.color)}">${l.name} ${render(r,l)}</span>`).join('')+
        (range?`<span>范围 ${ref(r,range[0],2)}–${ref(r,range[1],2)}</span>`:'');
    };
    plot.onpointermove=plot.onpointerdown=e=>{
      const a=e.clientX-plot.getBoundingClientRect().left;
      select(points.reduce((n,r,i)=>Math.abs(X(r)-a)<Math.abs(X(points[n])-a)?i:n,0));
    };
    plot.onkeydown=e=>{
      if (['ArrowLeft','ArrowRight'].includes(e.key)) {
        e.preventDefault();select(current+(e.key==='ArrowLeft'?-1:1));
      }
    };
    const focus=points.reduce((n,r,i)=>r[lines[0].key]<points[n][lines[0].key]?i:n,0);
    select(monthly?focus:points.length-1);
  };
  charts.set(id,draw);draw();
}
window.addEventListener('resize',()=>charts.forEach(draw=>draw()));
const zones=data.sow_regimes || [], zone=last(zones);
const zoneValues=zone?.green?.map(p=>fmt(finite(p)&&finite(zone.normal)?p*zone.normal/100:null,1));
put('zone','虚线是正常保有量，橙色为预警区间。青色正常区间现为 '+(zoneValues?.join('–') || NA)+' 万头。');
function drawSows(all) {
  const button=el('sow-toggle');
  button.textContent=all?'只看调控期':'全部历史';
  button.setAttribute('aria-pressed',all);
  button.onclick=()=>drawSows(!all);
  const series=(data.sows || []).filter(r=>r && (all || r[0]>=(zones[0]?.from || '')));
  chart('sows',series,0,[line(1,'能繁','blue','',0)],null,zones);
}
drawSows(false);
chart('price',data.price || [],0,[line(1,'集贸价')]);
chart('ratio',data.ratio || [],0,[line(1,'猪粮比')]);
chart('center',rows('center'),'年份',[line('中枢_当年价','中枢')],['下限','上限']);
chart('monthly',months,'月份',[line(base,'基准'),line('差价全补回','全补回','blue','6 3'),
  line('差价全不补','全不补','purple','2 3'),line('期货折全国出场价','折算期货','orange','9 3 2 3')],['区间下沿80%','区间上沿80%']);

function calculator() {
  const sowRow=latest('能繁母猪_万头'), costRow=latest('行业成本_元每公斤');
  const fields=[
    ['能繁','月底能繁母猪 · 万头','能生仔的母猪越少，以后可出栏的猪通常越少。',sowRow?.能繁母猪_万头,2500,4500,0.5,sowRow],
    ['出场价','全国出场均价 · 元/公斤','用它衡量出场价与供需模型相差多少。',start?.全国出场价_元每公斤,5,25,.001],
    ['成本','行业成本 · 元/公斤','全行业养一公斤猪的成本，影响以后留多少母猪，对 '+year+' 年猪价几乎没影响。',costRow?.行业成本_元每公斤,7,23,.0001,costRow],
    ['传导','传导系数','母猪减少百分之一，产肉量跟着少百分之几。',link?.值,0,1,.00000001]
  ];
  if (fields.some(f=>!finite(f[3]))) {put('controls',NA); el('reset').disabled=true;return;}
  const borrowed=fields.map(f=>f[7] && f[7]!==start), touched=new Set();
  put('controls',`<h3>${ref(start,'月份')} 的起点</h3>`+fields.map(([id,title,hint,v,min,max,step,row],i)=>{
    const late=borrowed[i]?`这个月还没公布，先用 ${ref(row,'月份')} 月的数。`:'';
    const attributes=`min="${min}" max="${max}" step="${step}" value="${v}" aria-label="${title}"`;
    return `<div class="control"><label for="field${i}">${title}</label><input type="number" id="field${i}" ${attributes}>
      <input type="range" id="bar${i}" ${attributes}><small>${hint}${late}</small></div>`;
  }).join(''));
  let initial;
  function update() {
    const inputs=fields.map((f,i)=>el('field'+i));
    // 借来的数没动过，就不查步长，也不当成这个月的数传进模型，由模型自己往后推。
    const asIs=i=>borrowed[i]&&!touched.has(i);
    const invalid=inputs.findIndex((input,i)=>!asIs(i)&&(!finite(input.valueAsNumber)||!input.validity.valid));
    inputs.forEach((input,i)=>input.setAttribute('aria-invalid',i===invalid));
    el('error').textContent='';
    try {
      if(invalid>=0) {
        const [id,,,,min,max,step]=fields[invalid];
        throw Error(`${id}请填 ${min} 到 ${max} 之间的数，步长 ${step}。`);
      }
      const changes=inputs.slice(0,3).map((input,i)=>start.月份+'.'+fields[i][0]+'='+input.valueAsNumber).filter((_,i)=>!asIs(i));
      const result=window.hogPriceModel(changes,inputs[3].valueAsNumber).lines[base];
      initial ??=result;
      const low=result.rows.reduce((a,b)=>a.猪价<b.猪价?a:b);
      put('results',metric('全年均价',`<span id="average">${fmt(result.annual,2)}</span>`,'元/公斤')+
        metric(Number(low.月份.slice(5))+' 月最低',fmt(low.猪价,2),'元/公斤'));
      const points=result.rows.map((r,i)=>({...r,默认:initial.rows[i].猪价}));
      chart('scenario',points,'月份',[line('猪价','试算'),line('默认','默认','orange','6 4')]);
    } catch(e) {
      el('error').textContent=invalid>=0?e.message:'模型输入暂无，请检查数据。';
      put('results',NA);put('scenario','');charts.delete('scenario');
    }
  }
  fields.forEach((f,i)=>{
    const input=el('field'+i), slider=el('bar'+i);
    input.oninput=()=>{touched.add(i);if(input.validity.valid) slider.value=input.value;update();};
    slider.onkeydown=e=>{
      if (!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(e.key)) return;
      e.preventDefault();
      const direction=['ArrowUp','ArrowRight'].includes(e.key)?1:-1;
      slider.value=Number(slider.value)+direction*(i===0?1:.01);
      slider.oninput();
    };
    slider.oninput=()=>{
      touched.add(i);
      input.value=Number(slider.value).toFixed(i===0?1:2);
      slider.value=input.value;
      update();
    };
  });
  el('reset').onclick=()=>{
    touched.clear();
    fields.forEach((f,i)=>{el('field'+i).value=el('bar'+i).value=f[3];});update();
  };
  update();
}
calculator();
