"""成本差估值法：与网站计算器（docs/app.js 的 value 函数）同一算法。
用法：python3 tools/value.py            # 跑示例
      在下面 EXAMPLE 里改成你自己算的参数即可。
"""

EXAMPLE = dict(
    H=8190, W=126.18,              # 正常化年出栏（万头）、均重（kg）
    cost=10.95, disc=0.0,          # 稳态完全成本、卖价折价（元/kg）
    book=765, minority=3,          # 归母净资产（亿元）、少数股东占利润（%）
    shares=56.998, price=43.0,     # 总股本（亿股）、当前股价（元）
    anchors={2028: 13.6, 2031: 13.2, 2040: 12.7, 2050: 12.2},  # 长期猪价路径
    trough=0.5, loss=-1.0, peak=1.5,  # 低谷年数、低谷每公斤盈亏、低谷后高位每公斤多赚
    r=10.0, g=1.0,                 # 要求年回报、长期增长（%）
    pi=0.0,                        # 长期通胀（%）：猪价和成本都按 2026 年不变价填，这里统一乘上通胀
    debt=0.0,                      # 要另外偿还的有息负债（亿元），全部由股东承担
)


def interp(anc, y):
    ks = sorted(anc)
    if y <= ks[0]:
        return anc[ks[0]]
    for a, b in zip(ks, ks[1:]):
        if y <= b:
            return anc[a] + (anc[b] - anc[a]) * (y - a) / (b - a)
    return anc[ks[-1]]


def value(p, r=None, N=80):
    r = (p["r"] if r is None else r) / 100
    g = p["g"] / 100
    pi = p.get("pi", 0) / 100
    inf = lambda t: (1 + pi) ** t
    kg = p["H"] * 1e4 * p["W"]
    book, sh = p["book"] * 1e8, p["shares"] * 1e8
    m = lambda y: interp(p["anchors"], y) - p["disc"] - p["cost"]
    v, el = 0.0, 0.0
    while el < p["trough"] - 1e-9:
        du = min(1, p["trough"] - el)
        el += du
        v += kg * p["loss"] * du * inf(el) / (1 + r) ** el
    c = 0.0
    for t in range(1, N + 1):
        c = kg * m(2026 + p["trough"] + t) - g * book
        v += c * (1 + g) ** (t - 1) * inf(p["trough"] + t) / (1 + r) ** (p["trough"] + t)
    G = (1 + g) * (1 + pi) - 1
    v += c * (1 + g) ** (N - 1) * inf(p["trough"] + N) * (1 + G) / (r - G) / (1 + r) ** (p["trough"] + N)
    v += kg * p["peak"] * inf(p["trough"] + 1) / (1 + r) ** (p["trough"] + 1)
    return v * (1 - p["minority"] / 100) / sh - p.get("debt", 0) * 1e8 / sh


def implied_return(p):
    lo, hi = 1.5, 40.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if value(p, mid) > p["price"] else (lo, mid)
    return (lo + hi) / 2


if __name__ == "__main__":
    p = EXAMPLE
    print(f"每股内在价值（要求 {p['r']}%）：{value(p):.1f} 元")
    print(f"按 {p['price']} 元买入的预期年回报：{implied_return(p):.1f}%")
