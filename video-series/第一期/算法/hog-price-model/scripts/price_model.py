#!/usr/bin/env python3
"""供需算猪价。只用 Python 自带的库，3.8 以上都能跑。

用法（在 hog-price-model 文件夹里）：
  python3 scripts/price_model.py                     用现有数据算 2027 年三条线
  python3 scripts/price_model.py --check             和报告里的数对一遍
  python3 scripts/price_model.py --set 2026-12.能繁=3500 --set 2026-12.出场价=9.95
  python3 scripts/price_model.py --link 0.25         换一个传导系数看看
Windows 上把 python3 换成 python。"""
import argparse, csv, math, os, re, sys
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COL = {'能繁': '能繁母猪_万头', '出场价': '全国出场价_元每公斤', '成本': '行业成本_元每公斤', '产肉': '当季猪肉产量_万吨', '存栏': '季末生猪存栏_万头'}
FROM = {'能繁': '能繁怎么来的', '出场价': '猪价怎么来的'}
LINES = (('差价全补回', 1.0), ('基准（补一半）', 0.5), ('差价全不补', 0.0))
ln = math.log

def read(p):
    with open(p, encoding='utf-8-sig', newline='') as f: return list(csv.DictReader(f))
def num(x, at=''):                   # at：这个数在哪，出错时说清楚
    x = str(x if x is not None else '').replace(',', '').strip()
    if not x: return None
    try: v = float(x)
    except ValueError: v = math.nan
    if not math.isfinite(v) or at and v < 0: sys.exit('%s：数字不对，要填普通数字，不能是文字、负数、nan、inf 或大得离谱的数。' % (at or x))
    if '成本=' in at and v == 0: sys.exit('%s：成本不能是 0。没有数就留空，会沿用之前最近一个月的成本。' % at)
    return v
def month(m, at):
    if not re.fullmatch(r'[0-9]{4}-(0[1-9]|1[0-2])', m): sys.exit('%s：月份不对，要写成 2027-01 这样，月份从 01 到 12。' % at)
    return m
def add(m, k):                       # '2026-12' 往后 k 个月
    n = int(m[:4])*12+int(m[5:])-1+k; return '%04d-%02d' % (n//12, n % 12+1)
def gap(a, b): return (int(b[:4])-int(a[:4]))*12+int(b[5:])-int(a[5:])
def mean(x): x = list(x); return sum(x)/len(x)

def load(path, sets=()):
    T = {month(r['月份'].strip(), '月度数据 '+r['月份']): {k: num(r[c], '月度数据 %s.%s=%s' % (r['月份'], k, r[c])) for k, c in COL.items()} for r in read(path) if r['月份'].strip()}
    guess = {(r['月份'].strip(), k) for r in read(path) for k, c in FROM.items() if '估' in (r.get(c) or '')}   # 哪些格子是估的，看表里“怎么来的”那两列
    for s in sets:
        g = re.fullmatch(r'([^.=]*)\.([^=]*)=(.*)', s)
        if not g or g[2] not in COL: sys.exit('看不懂 --set %s。写法：2026-12.能繁=3500。能改的项目：%s' % (s, '、'.join(COL)))
        month(g[1], s); v = num(g[3] if re.fullmatch(r'[\d.]*', g[3]) else 'nan', s)
        T.setdefault(g[1], {k: None for k in COL})[g[2]] = v; guess.discard((g[1], g[2]))   # 换进来的数，不再算我们估的
    return dict(sorted(T.items())), {(m, k) for m, k in guess if T[m][k]}

def prepare(T, C, link=None):
    """从月度数据算出起点。每一步对应报告 1.1 节和附录 A"""
    b = C['b'] if link is None else link
    if not math.isfinite(b): sys.exit('传导系数须为数字，不能是 %s。' % b)
    t0 = max(m for m, r in T.items() if r['出场价'])                              # 最后一个有猪价的月份
    if t0 >= '2027-12': sys.exit('2027 年已经全有实际价了，不用再算。2028 年要重新估季节项。')
    sows = {m: ln(r['能繁']) for m, r in T.items() if r['能繁']}; ms = sorted(sows)
    for a, z in zip(ms, ms[1:]):                                                 # 只有季度数时，中间两个月按比例补
        for k in range(1, gap(a, z)): sows[add(a, k)] = sows[a]+(sows[z]-sows[a])*k/gap(a, z)
    costs, c = {}, None
    for m in sorted(T): c = T[m]['成本'] or c; costs[m] = c                       # 没填成本的月份，用它之前最近一个有成本的月份
    n0 = ms[-1]; margin = {m: ln(r['出场价']/costs[m]) for m, r in T.items() if r['出场价'] and costs[m]}
    q = max(m for m, r in T.items() if r['产肉'] and r['存栏'])                    # 最后一个有产肉和存栏的季度
    try:
        meat = sum(T[add(q, -3*k)]['产肉'] for k in (1, 2, 3, 4)); stock = ln(T[q]['存栏']/T[add(q, -12)]['存栏'])
    except (KeyError, TypeError): sys.exit('%s 往前要有连续 5 个季度的产肉，和去年同一季的存栏。请把缺的补上。' % q)
    if not 0 <= gap(q, t0) <= 6: sys.exit('猪价最新是 %s，产肉最新是 %s，差得太远，补齐再算。' % (t0, q))
    cost = costs[t0]
    def drive(m, mg):
        for k in range(12, 0, -1):
            if add(m, -k) not in mg: sys.exit('%s 缺出场价，或者它和之前的月份都没有成本。请补上。' % add(m, -k))
        return (C['cs']+C['bs']*mean(mg[add(m, -k)] for k in range(1, 13)))/12
    res = (sows[n0]-sows[add(n0, -3)])/3-drive(n0, margin)                       # 最近三个月比式子多减（多加）了多少
    def sow(m, S, mg):                                                          # 要用到哪个月，就把母猪推到哪个月
        while max(S) < m: x = add(max(S), 1); S[x] = S[add(x, -1)]+drive(x, mg)+res*.5**(gap(n0, x)/6)
        return S[m]
    lag = lambda m, S, mg: ln(mean(math.exp(sow(add(m, -k), S, mg)) for k in (9, 10, 11)))
    near = [add(q, k) for k in range(1, 7)]; base = ln(meat)+C['ci']+C['bi']*stock; S0 = dict(sows)
    base_l = mean(lag(m, S0, margin) for m in near); pop = lambda m: C['pop']*math.exp(C['gp']*gap('2026-12', m)/12)
    supply = lambda m, S, mg: math.exp(base+C['g0']*(gap(q, m)-3.5)/12+b*(lag(m, S, mg)-base_l))+C['net']+C['frozen']*(m > t0)
    now = supply(t0, S0, margin); u0 = ln(T[t0]['出场价'])-C['s'][t0[5:]]-C['phi']*ln(now/pop(t0))
    return dict(t0=t0, q=q, n0=n0, sows=sows, margin=margin, cost=cost, sow=sow, supply=supply, pop=pop, u0=u0, model_now=math.exp(C['a']+C['s'][t0[5:]]+C['phi']*ln(now/pop(t0))), base=base, base_l=base_l, res=res)

def solve(P, C, fill):
    """fill：12 月（或最新一个月）的差价补回多少，1 全补，0 不补"""
    S, mg, out = dict(P['sows']), dict(P['margin']), []; goal = P['u0']+fill*(C['a']-P['u0'])
    for h in range(1, gap(P['t0'], '2027-12')+1):
        m = add(P['t0'], h); s = P['sow'](m, S, mg); Q = P['supply'](m, S, mg); u = goal+(P['u0']-goal)*C['rho']**h
        p = math.exp(u+C['s'][m[5:]]+C['phi']*ln(Q/P['pop'](m))); mg[m] = ln(p/P['cost'])
        out.append(dict(月份=m, 猪价=p, 能繁=math.exp(s), 供肉=Q, 人均=Q/P['pop'](m)*1000))
    return out

def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--data', default=os.path.join(HERE, 'data', '月度数据.csv')); a.add_argument('--coef', default=os.path.join(HERE, 'data', '系数.csv'))
    a.add_argument('--set', action='append', default=[], metavar='月份.项目=数'); a.add_argument('--link', type=float, help='母猪少 1%%，肉少百分之几'); a.add_argument('--out', help='结果另存成 csv')
    a.add_argument('--check', action='store_true', help='和报告的数对一遍'); o = a.parse_args()
    R = {r['代号']: num(r['值']) for r in read(o.coef)}; C = dict(R, s={k[1:]: v for k, v in R.items() if re.fullmatch(r's\d\d', k)}); T, guess = load(o.data, o.set); how = lambda m: '我们估' if (m, '出场价') in guess else '实际'
    try: P = prepare(T, C, o.link); L = {n: solve(P, C, f) for n, f in LINES}
    except (KeyError, ValueError, ArithmeticError): sys.exit('算不出有效数字。请检查数据有没有缺月份，或者有没有填得离谱的数。')
    if not all(math.isfinite(v) for x in L.values() for r in x for v in (r['猪价'], r['能繁'], r['供肉'])): sys.exit('算不出有效数字。请检查有没有填得离谱的数。')
    B = L['基准（补一半）']; done = {m: r['出场价'] for m, r in T.items() if m[:4] == '2027' and r['出场价']}
    print('起点：猪价用到 %s，产肉和存栏用到 %s，能繁母猪用到 %s。' % (P['t0'], P['q'], P['n0'])); sow = sorted(m for m, k in guess if k == '能繁')
    if sow: print('%s 的能繁母猪是我们估的，官方还没公布。' % '、'.join(sow))
    had = [m for m, r in T.items() if r['成本']]; lack = [m for m, r in T.items() if r['出场价'] and not r['成本'] and had and m > had[0]]
    if lack: print('%s 没填成本，沿用之前最近一个有成本的月份。' % '、'.join(lack))
    print('%s %s %.2f 元，式子算出 %.2f 元，差 %.2f 元。三条线只在“这个差价补回多少”上不同。\n' % (P['t0'], how(P['t0']), T[P['t0']]['出场价'], P['model_now'], P['model_now']-T[P['t0']]['出场价']))
    print('| 月份 | '+' | '.join(L)+' | 能繁母猪（万头，基准） | 供肉（万吨/年，基准） |\n|---|'+'---:|'*5)
    for m, p in done.items(): print('| %s %s | %.2f | %.2f | %.2f | | |' % (m, how(m), p, p, p))
    for i, r in enumerate(B): print('| %s | %s | %.0f | %.0f |' % (r['月份'], ' | '.join('%.2f' % L[n][i]['猪价'] for n in L), r['能繁'], r['供肉']))
    yr = {n: mean(list(done.values())+[r['猪价'] for r in x if r['月份'][:4] == '2027']) for n, x in L.items()}
    print('| 2027 全年平均 | '+' | '.join('%.2f' % v for v in yr.values())+' | | |\n\n单位：元/公斤，全国生猪出场价。')
    low = min((r for r in B if r['月份'][:4] == '2027'), key=lambda r: r['猪价']); print('基准最低在 %s，%.2f 元；年底能繁母猪约 %.0f 万头。' % (low['月份'], low['猪价'], B[-1]['能繁']))
    print('提醒：这个办法往后看一年，历史平均误差比期货还大。看哪个条件变了、猪价往哪边动，不要只看一个数。')
    if o.out:
        with open(o.out, 'w', encoding='utf-8-sig', newline='') as f:
            w = csv.writer(f); w.writerow(['月份']+list(L)+['能繁母猪_万头_基准', '供肉_万吨每年_基准']); w.writerows([r['月份']]+[round(L[n][i]['猪价'], 4) for n in L]+[round(r['能繁'], 1), round(r['供肉'], 1)] for i, r in enumerate(B))
        print('已存：', o.out)
    if o.check:
        E = read(os.path.join(HERE, 'example', '正确结果.csv')); bad = 0; print('\n和报告对数（差不超过 0.02 元算对上）：')
        for e in E:
            n, m = e['线'], e['月份']; got = yr[n] if m == '全年' else next(r['猪价'] for r in L[n] if r['月份'] == m); d = got-float(e['报告的数']); ok = abs(d) <= .02; bad += not ok
            if m == '全年' or not ok: print('  %s %s：算出 %.2f，报告 %s，%s' % (n, m, got, e['报告的数'], '对上' if ok else '没对上'))
        print('  共 %d 个数，%d 个对上。' % (len(E), len(E)-bad)); sys.exit(1 if bad else 0)
if __name__ == '__main__': main()
