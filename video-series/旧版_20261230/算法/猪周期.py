#!/usr/bin/env python3
"""第一期用到的几笔账：每轮涨跌、隔了多久、季节、母猪和猪价一起看、母猪准不准。
用法：python3 猪周期.py      只用 Python 自带的库，数据在 ../数据
"""
import csv, os
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '数据')
def rd(n): return list(csv.DictReader(open(os.path.join(D, n), encoding='utf-8-sig')))
def F(x): return float(x) if x not in ('', None) else None
def gap(a, b): return (int(b[:4]) - int(a[:4])) * 12 + int(b[5:]) - int(a[5:])

P = {r['月份']: F(r['集市活猪价_元每公斤']) for r in rd('01_猪价_月度.csv')}
R = {r['月份']: F(r['集市活猪价_折成2026年的钱']) for r in rd('01_猪价_月度.csv')}
Q = {r['季末']: r for r in rd('02_能繁母猪和猪肉_季度.csv')}

# 高低点是人挑的：谷底到山顶、山顶到谷底。换一种挑法，轮数会变。
TURN = [('2006-05', '2008-04', '2009-05'), ('2009-05', '2011-09', '2014-04'), ('2014-04', '2016-05', '2018-05'),
        ('2018-05', '2020-08', '2022-03'), ('2022-03', '2022-10', '2023-07'), ('2023-07', '2024-08', '2026-11')]
print('一、每一轮涨了多少、跌了多少（最后一轮谷底先取到 2026-11，还没确认见底）')
for a, b, c in TURN:
    print(f'  {a} {P[a]:5.2f} → {b} {P[b]:5.2f} → {c} {P[c]:5.2f}   涨 {P[b]/P[a]-1:+.0%}，用了 {gap(a,b)} 个月；跌 {P[c]/P[b]-1:+.0%}，用了 {gap(b,c)} 个月')
top = ['2004-09'] + [t[1] for t in TURN]
print('二、山顶到山顶隔几个月：', [gap(a, b) for a, b in zip(top, top[1:])])

now = '2026-11'
low = sum(v < R[now] for v in R.values()) / len(R)
print(f'三、算上物价，{now} 比 {1-low:.0%} 的月份便宜')

print('四、季节（全年平均 = 100，1996 到 2025 年）')
yr = {y: [P[f'{y}-{m:02d}'] for m in range(1, 13)] for y in range(1996, 2026)}
print('  ', [round(sum(v[m] / (sum(v) / 12) for v in yr.values()) / 30 * 100, 1) for m in range(12)])

S = {k: F(r['全国能繁母猪_万头']) for k, r in Q.items()}
def chg(a, b): return f'{a} {S[a]:.0f} → {b} {S[b]:.0f} 万头，{S[b]/S[a]-1:+.0%}'
print('五、涨价之前，母猪少了多少')
for t, a, b in (('2018 到 2020 年那次', '2017-12', '2019-12'), ('2022 年那次', '2021-06', '2022-03'), ('2024 年那次', '2022-12', '2024-03'), ('这一次，到最近', '2022-12', '2026-09')):
    print(f'  {t}：{chg(a, b)}')

def back(k, n):
    y, m = int(k[:4]), int(k[5:]) - 3 * n
    while m < 1: y, m = y - 1, m + 12
    return f'{y}-{m:02d}'
print('六、母猪同比往哪走，过几个季度猪肉同比是不是也往哪走（母猪从 2021 年一季度起算，那之后每季都有数）')
W = {k: F(r['当季猪肉_万吨']) for k, r in Q.items()}
def yoy(T, k):
    a, b = T.get(k), T.get(back(k, 4))
    return a - b if a is not None and b is not None else None
for n in (3, 4):
    v = [(yoy(S, back(k, n)), yoy(W, k)) for k in Q if back(k, n) >= '2021-03']
    v = [x * y > 0 for x, y in v if x is not None and y is not None]
    print(f'  隔 {n} 个季度：{len(v)} 次里说对 {sum(v)} 次')
