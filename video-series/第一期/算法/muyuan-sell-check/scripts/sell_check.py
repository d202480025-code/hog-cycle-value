#!/usr/bin/env python3
"""牧原卖出检查。只告诉你哪条信号响了、哪种情况要重新考虑，不说该买该卖。只用 Python 自带的库，3.8 以上都能跑。

用法（在 muyuan-sell-check 文件夹里）：
  python3 scripts/sell_check.py                               算例子：2026 年 12 月底
  python3 scripts/sell_check.py --input data/空白_每周每季填这里.csv   算你填的
  python3 scripts/sell_check.py --lines                       五条猪价线，哪条等得到 300 元
  python3 scripts/sell_check.py --check                       和报告里的数对一遍
Windows 上把 python3 换成 python。"""
import argparse, csv, datetime as dt, os, re, sys
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = lambda *p: os.path.join(HERE, *p)
def read(p):
    with open(p, encoding='utf-8-sig', newline='') as f: return list(csv.DictReader(f))
def num(x):
    x = re.sub(r'[,，\s]', '', str(x if x is not None else ''))
    if x in ('', '缺', '不知道'): return None
    try: return float(x)
    except ValueError: sys.exit('这里要填数字，现在写的是：%s' % x)
yes = lambda x: {'是': True, '否': False}.get((x or '').strip())
mean = lambda x: sum(x)/len(x)

def look(V, L):
    """返回 [(名字, 结果, 为什么)]。结果只有五种：响了、没响、缺数、接近、数到了但不算"""
    f = lambda k: num(V.get(k)); four = lambda k: [f('%s_第%d周' % (k, i)) for i in (1, 2, 3, 4)]; out = []
    pf, px, py = four('每头利润'), four('外三元'), four('去年同期外三元'); p4 = mean(pf) if None not in pf else None; x4 = mean(px) if None not in px else None; y4 = mean(py) if None not in py else None
    black = yes(V.get('这一轮已经转盈过吗')); black = True if (p4 is not None and p4 > 0) else black
    def sig(n, hit, why): out.append((n, '缺数' if hit is None else ('响了' if black else '数到了但不算' if black is False else '缺数') if hit else '没响', why))
    sig('① 行业赚到厚利', None if p4 is None else p4 >= L['利润门槛'], '四周平均每头 %.0f 元，线是 %.0f 元' % (p4, L['利润门槛']) if p4 is not None else '四周的每头利润没填全')
    a, b, c = f('能繁_上上季末'), f('能繁_上季末'), f('能繁_最近季末'); mo = [f('能繁月环比_最近一月'), f('能繁月环比_再前一月')]
    sig('② 母猪转增', None if (b is None or c is None) and None in mo else (c is not None and b is not None and c > b) or (None not in mo and min(mo) > 0), ('最近一季 %.0f 万头，上一季 %.0f 万头' % (c, b) if None not in (b, c) else '')+('；最近两个月环比 %+.1f%%、%+.1f%%' % (mo[1], mo[0]) if None not in mo else '') or '最近两季的能繁没填')
    fu, sp = f('约半年后期货'), f('外三元_第4周'); r = None if None in (fu, sp) else (fu/sp-1)*100
    sig('③ 远期期货比现货低', None if r is None else r <= -L['期货门槛'], '期货比现货%s %.0f%%，线是低 %.0f%%' % ('高' if r > 0 else '低', abs(r), L['期货门槛']) if r is not None else '期货或现货没填')
    yoy = None if None in (x4, y4) else (x4/y4-1)*100; hi = f('这一轮同比最高到过'); hi = max([v for v in (hi, yoy) if v is not None], default=None)
    sig('④ 猪价同比见顶回落', None if yoy is None else hi >= L['同比门槛'] and yoy <= hi-L['同比回落'], '同比 %+.0f%%，这一轮最高到过 %+.0f%%。要先到过 +%.0f%%，再回落 %.0f 个百分点' % (yoy, hi, L['同比门槛'], L['同比回落']) if yoy is not None else '今年或去年的四周猪价没填全')
    # 三种要重新考虑的情况
    g, cr, bad = f('最大缺口'), f('查得到的未用授信'), yes(V.get('授信收紧或借钱变难了吗')); n = '一、钱续不上'
    if bad: out.append((n, '响了', '你填了“授信收紧或借钱变难”'))
    elif g is None: out.append((n, '缺数', '先用“猪企能撑多久”算出最大缺口，再填进来'))
    elif g <= 0: out.append((n, '没响', '算下来不用另外找钱'))
    elif cr is None: out.append((n, '缺数', '缺口 %.0f 亿元，没查到授信有多少' % g))
    else: out.append((n, '响了' if g > cr else '接近', '最大缺口 %.0f 亿元，查得到的未用授信 %.0f 亿元，%s' % (g, cr, '不够' if g > cr else '额度上够，但要一直盯着')))
    m2, m1, t2, t1 = f('牧原成本_上一期'), f('牧原成本_最近一期'), f('主要同行成本_上一期'), f('主要同行成本_最近一期'); n = '二、成本领先没了'
    if None in (m1, t1): out.append((n, '缺数', '最近一期的成本没填'))
    else:
        l1 = m1 >= t1; l2 = None not in (m2, t2) and m2 >= t2; w = '最近一期牧原 %.1f、同行 %.1f 元/公斤' % (m1, t1)+('；上一期 %.1f、%.1f' % (m2, t2) if None not in (m2, t2) else '；上一期没填')
        qq = yes(V.get('两期都是整季度的数吗')); out.append((n, '响了' if l1 and l2 and qq else '接近' if l1 else '没响', w+('。已经不低于同行，还要看是不是连续两个季度' if l1 and not (l2 and qq) else '')))
    top, px_hi, n = f('这一轮每头利润四周平均最高'), f('这一轮外三元四周平均最高'), '三、没到 300 元就掉头'; top = max([v for v in (top, p4) if v is not None], default=None); px_hi = max([v for v in (px_hi, x4) if v is not None], default=None)
    if not black: out.append((n, '没响' if black is False else '缺数', '这一轮还没有稳定转盈，谈不上掉头' if black is False else '先填这一轮转盈过没有'))
    elif top is None or p4 is None or x4 is None: out.append((n, '缺数', '利润或猪价没填全'))
    elif top >= L['利润门槛']: out.append((n, '没响', '这一轮利润已经到过 300 元，看①'))
    else: dn = (1-x4/px_hi)*100; out.append((n, '响了' if p4 < 0 or dn >= L['高点回落'] else '没响', '利润最高到过 %.0f 元，现在 %.0f 元；猪价四周平均比高点低 %.0f%%，线是 %.0f%%' % (top, p4, dn, L['高点回落'])))
    return out

def report(V, L):
    R = look(V, L); print('检查日期：%s\n\n四个信号\n\n| 信号 | 结果 | 为什么 |\n|---|---|---|' % (V.get('检查日期') or '没填'))
    for r in R[:4]: print('| %s | **%s** | %s |' % r)
    print('\n三种要重新考虑的情况\n\n| 情况 | 结果 | 为什么 |\n|---|---|---|')
    for r in R[4:]: print('| %s | **%s** | %s |' % r)
    on = [r[0] for r in R if r[1] == '响了']; near = [r[0] for r in R if r[1] == '接近']; miss = [r[0] for r in R if r[1] == '缺数']
    print('\n响了：%s。\n接近：%s。\n缺数：%s。' % tuple('；'.join(x) or '没有' for x in (on, near, miss)))
    if any(r[1] == '数到了但不算' for r in R): print('“数到了但不算”：数字过了线，但行业还没转盈。报告的回测只在转盈以后才算信号。')
    if R[0][1] == '响了': print('①响了，先看两件事：全国母猪是不是还在减、牧原是不是还在明显多出栏；成本是不是还在明显往下走。2019 年 4 月和 2024 年 6 月响了以后，股价后来又涨了不少，当时就是这两种情况。')
    print('这只是检查结果，不是买卖建议。历史只有四到五轮，300 元这条线是事后挑出来的。')
    return R

def lines(L, path):
    """每个月的全国出场价 → 每周外三元 → 每头利润，看哪一周四周平均到 300 元"""
    T = read(path); W = [(dt.date.fromisoformat(r['周五']), float(r['外三元']), float(r['每头利润'])) for r in read(D('data', '最近四周.csv'))]; last, p0 = W[-1][0], W[-1][1]; out = []
    for k in [c for c in T[0] if c != '月份']:
        pts = [(0, p0)]+[((dt.date(int(r['月份'][:4]), int(r['月份'][5:]), 15)-last).days, float(r[k])*L['外三元比出场价']) for r in T]; S = [(d, x, y) for d, x, y in W]; t = last+dt.timedelta(7)
        while t <= dt.date(2027, 12, 31):
            n = (t-last).days; i = next(j for j in range(1, len(pts)) if pts[j][0] >= n); (a, x), (b, y) = pts[i-1], pts[i]; p = x+(y-x)*(n-a)/(b-a); S.append((t, p, (p-L['自繁成本'])*L['出栏体重'])); t += dt.timedelta(7)
        A = [(S[i][0], mean([s[1] for s in S[i-3:i+1]]), mean([s[2] for s in S[i-3:i+1]])) for i in range(3, len(S)) if S[i][0].year == 2027]
        hit = next((a for a in A if a[2] >= L['利润门槛']), None); out.append(dict(线=k, 最高利润=max(a[2] for a in A), 最高外三元=max(a[1] for a in A), 哪天=(hit[0]+dt.timedelta(3)).isoformat() if hit else '等不到', 当时外三元=hit[1] if hit else None))
    return out

def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('--input', default=D('data', '例子_2026年12月底.csv')); a.add_argument('--lines', action='store_true'); a.add_argument('--price', default=D('data', '五条猪价线.csv')); a.add_argument('--check', action='store_true'); o = a.parse_args()
    L = {r['名称']: float(r['值']) for r in read(D('data', '门槛.csv'))}
    if o.lines or o.check:
        X = lines(L, o.price); print('| 猪价线 | 2027 年能到 300 元吗 | 四周平均最高，每头利润 | 四周平均最高，外三元 |\n|---|---|---:|---:|')
        for x in X: print('| %s | %s | %.0f 元 | %.2f 元 |' % (x['线'], x['哪天'], x['最高利润'], x['最高外三元']))
        if o.lines: print('\n外三元要到约 %.1f 元，每头利润才到 %.0f 元。猪价线是估算，不是预告。' % (L['自繁成本']+L['利润门槛']/L['出栏体重'], L['利润门槛'])); return
        print(); bad = 0; E = read(D('example', '正确结果.csv')); R = {r[0]: r[1] for r in look({r['项目']: r['数值'] for r in read(D('data', '例子_2026年12月底.csv'))}, L)}
        for e in E:
            k, w = e['看什么'], e['应该是']; got = R[e['哪一条']] if k == '结果' else next(x for x in X if x['线'] == e['哪一条'])[k]; ok = got == w if isinstance(got, str) else abs(got-float(w)) <= float(e['允许差']); bad += not ok
            print('%s，%s：算出 %s，应该是 %s，%s' % (e['哪一条'], k, got if isinstance(got, str) else '%.2f' % got, w, '对上' if ok else '没对上'))
        print('共 %d 个，%d 个对上。' % (len(E), len(E)-bad)); sys.exit(1 if bad else 0)
    report({r['项目'].strip(): r['数值'] for r in read(o.input) if r['项目'].strip()}, L)
if __name__ == '__main__': main()
