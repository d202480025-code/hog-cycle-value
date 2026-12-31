#!/usr/bin/env python3
"""猪企能撑多久。只用 Python 自带的库，3.8 以上都能跑。

用法（在 hog-firm-runway 文件夹里）：
  python3 scripts/runway.py                                  算例子：牧原
  python3 scripts/runway.py --company data/空白_填你的公司.csv     算你填的公司
  python3 scripts/runway.py --line 偏松                       换一条猪价线
  python3 scripts/runway.py --all                            十家一起算
  python3 scripts/runway.py --check                          和报告里的数对一遍
Windows 上把 python3 换成 python。"""
import argparse, csv, os, re, sys
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = lambda *p: os.path.join(HERE, *p)
def read(p):
    with open(p, encoding='utf-8-sig', newline='') as f: return list(csv.DictReader(f))
def num(x):
    x = re.sub(r'[,，\s]', '', str(x if x is not None else ''))
    if x in ('', '缺', '无', '不知道'): return None
    try: return float(x)
    except ValueError: sys.exit('这里要填数字，现在写的是：%s' % x)
def add(m, k): n = int(m[:4])*12+int(m[5:])-1+k; return '%04d-%02d' % (n//12, n % 12+1)
MUST = ['起点现金', '月均卖出公斤', '卖价比全国价', '现金成本', '一年利息', '一年内到期借款']
ZERO = ['一年租赁', '今年剩下每月设备更新', '明年一年设备更新', '可转债要还', '已到账新钱']

def company(rows):
    """一家公司一份表：项目、数值。已公布的月份写成 2026-10 销售收入 / 2026-10 卖出公斤"""
    x = {'名字': '这家公司', '实际': {}}
    for r in rows:
        k, v = r['项目'].strip(), (r['数值'] or '').strip(); g = re.fullmatch(r'(\d{4}-\d{2}) (销售收入|卖出公斤)', k)
        if g: x['实际'].setdefault(g[1], {})[g[2]] = num(v)
        elif k in ('公司', '起点月份', '可转债到期月', '新钱到账月'): x[{'公司': '名字'}.get(k, k)] = v
        else: x[k] = num(v)
    miss = [k for k in MUST if x.get(k) is None]
    if miss or not x.get('起点月份'): sys.exit('还没填：'+'、'.join(miss+([] if x.get('起点月份') else ['起点月份']))+'。填完再跑。')
    for k in ZERO: x[k] = x.get(k) or 0.
    if x['可转债要还'] and not x.get('可转债到期月'): sys.exit('填了可转债要还多少，就要填哪个月到期，例如 2027-08。')
    x['实际'] = {m: d for m, d in x['实际'].items() if d.get('销售收入') is not None and d.get('卖出公斤')}
    return x

def run(x, price, renew, bond, flat=None):
    """逐月往后推到 2027-12。renew：到期借款续上几成；bond：现金还 或 借新还旧；flat：明年每个月同一个价"""
    c, out, m = x['起点现金'], [], add(x['起点月份'], 1)
    while m <= '2027-12':
        nxt = m >= '2027-01'; p = flat if (flat and nxt) else price[m]
        if m in x['实际']: d = x['实际'][m]; got = d['销售收入']-d['卖出公斤']*x['现金成本']
        else: got = x['月均卖出公斤']*(p+x['卖价比全国价']-x['现金成本'])
        c += got-x['一年利息']/12-x['一年租赁']/12-(x['明年一年设备更新']/12 if nxt else x['今年剩下每月设备更新'])
        if nxt: c -= x['一年内到期借款']/12*(1-renew)
        if m == x.get('新钱到账月'): c += x['已到账新钱']
        if m == x.get('可转债到期月') and bond == '现金还': c -= x['可转债要还']
        out.append((m, c)); m = add(m, 1)
    return out
def look(o):
    bad = next((m for m, c in o if c < 0), None); low = min(o, key=lambda t: t[1]); return bad, low, o[-1][1], max(0., -low[1])
def need(x, price, renew, bond):
    lo, hi = 3., 40.
    for _ in range(60):
        p = (lo+hi)/2; o = run(x, price, renew, bond, p); lo, hi = (lo, p) if min(c for m, c in o if m >= '2027-01') >= 0 else (p, hi)
    return hi
def lines(p):
    R = read(p); return {k: {r['月份']: float(r[k]) for r in R} for k in R[0] if k != '月份'}
def wide(p): return {r['公司']: company([{'项目': k, '数值': v} for k, v in r.items() if k]) for r in read(p)}
def cases(x): return [(r, b) for b in (('现金还', '借新还旧') if x['可转债要还'] else ('没有可转债',)) for r in (1., .9)]
WHO = {1.: '到期借款全部续上', .9: '只续上九成'}

def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--company', default=D('data', '例子_牧原.csv')); a.add_argument('--price', default=D('data', '五条猪价线.csv')); a.add_argument('--line', default='基准')
    a.add_argument('--all', action='store_true'); a.add_argument('--check', action='store_true'); a.add_argument('--out'); o = a.parse_args(); P = lines(o.price)
    if o.line not in P: sys.exit('没有这条线。可选：'+'、'.join(P))
    if o.check: return check(P)
    if o.all:
        print('猪价线：%s。到期借款只续上九成，可转债用现金还。单位亿元。\n\n| 公司 | 哪月用完 | 2027 年底剩 | 最大缺口 | 查得到的未用授信 | 全年猪价要到多少 |\n|---|---|---:|---:|---:|---:|' % o.line)
        for n, x in wide(D('data', '十家公司.csv')).items():
            bad, low, end, g = look(run(x, P[o.line], .9, '现金还')); cr = x.get('未用授信'); print('| %s | %s | %.1f | %.1f | %s | %.2f |' % (n, bad or '够用', end, g, '没披露' if cr is None else '%.0f' % cr, need(x, P[o.line], .9, '现金还')))
        print('\n“用完”是说要另外找钱，不是说公司会倒。'); return
    x = company(read(o.company)); cr = x.get('未用授信')
    print('%s，猪价线：%s。从 %s 月底的 %.1f 亿元往后推。单位亿元。\n' % (x['名字'], o.line, x['起点月份'], x['起点现金'])); K = [(r, b, run(x, P[o.line], r, b)) for r, b in cases(x)]
    print('| 月份 | 全国猪价 | '+' | '.join('%s，可转债%s' % (WHO[r], b) if b != '没有可转债' else WHO[r] for r, b, _ in K)+' |\n|---|---:|'+'---:|'*len(K))
    for i, (m, _) in enumerate(K[0][2]): print('| %s | %.2f | %s |' % (m, P[o.line][m], ' | '.join('%.1f' % k[2][i][1] for k in K)))
    print('\n| 情形 | 哪月用完 | 最低剩多少 | 2027 年底剩 | 不找新钱，2027 年全国猪价要到 |\n|---|---|---:|---:|---:|')
    for r, b, y in K:
        bad, low, end, g = look(y); print('| %s，%s | %s | %.1f（%s） | %.1f | %.2f 元/公斤 |' % (WHO[r], b, bad or '够用', low[1], low[0], end, need(x, P[o.line], r, b)))
    g = max(look(y)[3] for _, _, y in K)
    if g <= 0: print('\n四种情形都不用另外找钱。' if len(K) == 4 else '\n两种情形都不用另外找钱。')
    elif cr is None: print('\n最大缺口 %.1f 亿元。没填未用授信：去评级报告和公告里查。查不到就写“不知道”，不要当成借得到。' % g)
    else: print('\n最大缺口 %.1f 亿元，查得到的未用授信 %.0f 亿元，%s。授信是银行答应过的额度，不是一定能提出来的钱。' % (g, cr, '额度上够' if cr >= g else '不够'))
    print('“用完”是说那个月要另外找钱，不是说公司会倒。没有算：增发、卖资产、供应商催款、饲料涨跌。')
    if o.out:
        with open(o.out, 'w', encoding='utf-8-sig', newline='') as f:
            w = csv.writer(f); w.writerow(['月份', '全国猪价']+['%s_%s' % (WHO[r], b) for r, b, _ in K]); w.writerows([m, P[o.line][m]]+[round(k[2][i][1], 2) for k in K] for i, (m, _) in enumerate(K[0][2]))
        print('已存：', o.out)

def check(P):
    W = wide(D('data', '十家公司.csv')); bad = 0; E = read(D('example', '正确结果.csv')); n = 0
    for e in E:
        x = W[e['公司']]; r = float(e['续几成']); y = run(x, P[e['猪价线']], r, e['可转债']) if e['看什么'] != '要多高的猪价' else None; k = e['看什么']
        v = need(x, P[e['猪价线']], r, e['可转债']) if y is None else dict(y).get('2027-08') if k == '2027年8月底剩' else look(y)[2] if k == '2027年底剩' else look(y)[0] or '够用'
        ok = v == e['报告的数'] if isinstance(v, str) else abs(v-float(e['报告的数'])) <= float(e['允许差']); bad += not ok; n += 1
        if not ok or e['公司'] == '牧原': print('%s，%s，续%s，%s，%s：算出 %s，报告 %s，%s' % (e['公司'], e['猪价线'], e['续几成'], e['可转债'], k, v if isinstance(v, str) else '%.2f' % v, e['报告的数'], '对上' if ok else '没对上'))
    print('共 %d 个数，%d 个对上。' % (n, n-bad)); sys.exit(1 if bad else 0)
if __name__ == '__main__': main()
