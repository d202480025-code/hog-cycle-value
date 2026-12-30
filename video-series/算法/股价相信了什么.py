#!/usr/bin/env python3
"""第五期的两把尺子。
一、速算：一张纸就能算，每一步都看得懂。
二、逐年算：2027 到 2046 年一年一年算现金，按每年赚 10% 折回今天，再减债。片中“猪价要到 14 块 2”用的是这一把。
用法：
  python3 股价相信了什么.py                       片中的数
  python3 股价相信了什么.py --stock 35 --discount 0.08   换股价、换要求的回报
这里算的是“整个公司的算法”。片中那张八个数的表用的是“股东的算法”（把每年还债、借新债也一笔笔算进去），
结果和这里“先还债”那一列接近，差几毛钱。
"""
import argparse
FOLD, COST, KG, SHARE, DEBT = 0.6, 11.2, 100.8, 56.993, 661.155   # 比全国便宜、长期成本、亿公斤、亿股、净债（亿元，估算到 2026 年底）

def quick(price, fold=FOLD, cost=COST, kg=KG, share=57, debt=11.6, times=12):
    left = price - fold - cost
    return left, left * kg / share, left * kg / share * times - debt
def quick_back(stock, fold=FOLD, cost=COST, kg=KG, share=57, debt=11.6, times=12):
    return (stock + debt) / times * share / kg + fold + cost

def lerp(x, pts):
    for (a, u), (b, v) in zip(pts, pts[1:]):
        if a <= x <= b: return u + (v - u) * (x - a) / (b - a)
    return pts[-1][1]
FALL = [(2026, 13.314404), (2031, 12.7343), (2036, 12.204686), (2046, 11.73424)]   # 猪价慢慢降
FLAT = [(2026, 13.0), (2046, 13.0)]                                                # 猪价长期 13

def value(road=FLAT, keep=100, steady=11.2, follow=0.5, discount=0.10, up=0.0, infl=0.015):
    """每股值多少。keep：一年修猪舍的钱；steady：长期成本；follow：行业成本往下走时跟几成；up：正常年份猪价整体抬高多少。"""
    norm = lambda y: lerp(y, road) + up
    price = {2027: (9.6 * 7 + 12.8 * 5) / 12, 2028: (15.5 * 8 + norm(2028) * 4) / 12, 2029: norm(2029) + .3, 2030: norm(2030) - .3}
    head = {2027: 7500, 2028: 7700, 2029: 7800, 2030: 7900}
    c4 = {2027: 11.3, 2028: 11.15, 2029: 11.05, 2030: 11.0}
    pv, wc = 0, 96.580130043 * 2.5
    for y in range(2027, 2048):
        f, yy = (1 + infl) ** (y - 2026), min(y, 2046)
        kg = head.get(y, min(8000, 7900 + 20 * (y - 2030))) * 126 / 1e4
        cost = c4.get(y) or lerp(yy, [(2030, 11.0), (2035, steady), (2046, steady)]) - follow * (lerp(2031, road) - lerp(yy, road))
        profit = kg * ((price.get(y, norm(yy)) - .6 - cost) * f + 0.2015031675 * f) + 3 * f     # 成本里含的利息加回来，再加其他业务
        tax = 4 * f + .02 * max(0, profit)
        wear = lerp(yy, [(2027, 150), (2035, 100), (2046, 100)]) * f
        left = profit - tax + wear - keep * f - (kg * 2.5 * f - wc); wc = kg * 2.5 * f
        if y < 2047: pv += left / (1 + discount) ** (y - 2026)
        else: pv += left / (discount - infl) / (1 + discount) ** 20      # 2046 年以后，只跟着物价涨
    return (pv - DEBT - .16) / SHARE

CASE = [('猪价慢慢降，一年修 100 亿', dict(road=FALL)), ('猪价慢慢降，一年修 80 亿', dict(road=FALL, keep=80, steady=11.0, follow=.6)),
        ('猪价长期 13，一年修 100 亿', dict()), ('猪价长期 13，一年修 80 亿', dict(keep=80, steady=11.0, follow=.6))]
def back(stock, **k):
    lo, hi = -10., 20.
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if value(up=mid, **k) < stock else (lo, mid)
    return lo

if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('--stock', type=float, default=41.28); a.add_argument('--discount', type=float, default=.10)
    o = a.parse_args()
    print('一、速算：猪价 → 一公斤留下 → 一股一年 → 乘 12 倍再减每股 11.6 元的债')
    for p in (12, 13, 14.2): print('  {:5.1f} 元 → {:5.2f} → {:5.2f} → {:6.1f}'.format(p, *quick(p)))
    print(f'  倒过来：股价 {o.stock} 元，长期猪价要到 {quick_back(o.stock):.1f} 元左右')
    print(f'\n二、逐年算（每年要赚 {o.discount:.0%}）')
    for n, k in CASE:
        u = back(o.stock, discount=o.discount, **k); end = lerp(2046, k.get('road', FLAT)) + u
        print(f'  {n}：每股 {value(discount=o.discount, **k):5.1f} 元；要撑住 {o.stock} 元，正常猪价要整体抬高 {u:.2f} 元，最后停在 {end:.2f} 元')
    print('\n三、换一个要求（猪价长期 13，一年修 80 亿）：', '，'.join(f'每年赚 {d:.0%} → {value(discount=d, **CASE[3][1]):.1f} 元' for d in (.08, .10, .12)))
