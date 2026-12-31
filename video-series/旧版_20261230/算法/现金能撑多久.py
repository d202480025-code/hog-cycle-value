#!/usr/bin/env python3
"""第四期的压力测试：猪价一直停在某个价，银行只肯续几成，手里的现金会怎么走。
用法：
  python3 现金能撑多久.py                          片中那张表
  python3 现金能撑多久.py --price 9.5 --renew 0.9   自己换猪价和续贷比例
  python3 现金能撑多久.py --help                   所有能改的数
金额单位亿元。只看每个月底，不管月中哪天付款。负数是“那之前要另外找到的钱”，不是预测违约。
"""
import argparse
# 牧原的例子，从 2026 年 9 月底算起。第 1 个月是 10 月，第 11 个月是 2027 年 8 月。
BASE = dict(cash=200.70,      # 9 月底现金及现金等价物（三季报更正版第 11 页）
            kg=96.98,         # 一年卖多少亿公斤（1 到 11 月销售简报折成一年）
            cost=10.0,        # 现金成本，元/公斤（公司 12 月说法，约数）
            keep=65.0,        # 一年维修更新（公司说 60 到 70）
            interest=19.0,    # 一年常规利息（上半年借款和债券利息折成一年）
            lease=27.14,      # 一年租赁和长期应付款本金（半年报里一年内到期的那部分）
            due=607.41,       # 一年内到期的普通借款和债券（不含可转债、租赁）
            cb=102.11, cb_month=11)   # 可转债到期要付的现金，在第几个月
KNOWN = {2: 3, 4: 20, 7: 5, 8: 10, 10: 5}   # 查得到日子的公开债券本金；其余按 12 个月平均摊

def run(price, renew=1.0, cb_new=0.0, months=12, rate=0.03, **k):
    """renew：普通借款续几成。cb_new：可转债有几成能借新还旧，利率按 rate。返回每个月底的现金。"""
    b = {**BASE, **k}; out, c = [], b['cash']; even = (b['due'] - sum(KNOWN.values())) / 12
    for m in range(1, months + 1):
        c += b['kg'] * (price - b['cost']) / 12 - (b['keep'] + b['interest'] + b['lease']) / 12
        if m <= 12: c -= (even + KNOWN.get(m, 0)) * (1 - renew)
        if m == b['cb_month']: c -= b['cb'] * (1 - cb_new)
        if m > b['cb_month']: c -= b['cb'] * cb_new * rate / 12
        out.append(c)
    return out

if __name__ == '__main__':
    a = argparse.ArgumentParser(description='现金能撑多久')
    a.add_argument('--price', type=float, help='公司自己的卖价，元/公斤（不是全国价）')
    a.add_argument('--renew', type=float, default=1.0, help='普通借款续几成，0 到 1')
    a.add_argument('--cb-new', type=float, default=0.0, help='可转债几成能借新还旧，0 到 1')
    for n, v in BASE.items(): a.add_argument('--' + n.replace('_', '-'), type=type(v), default=v)
    o = vars(a.parse_args()); price = o.pop('price'); renew = o.pop('renew'); cb = o.pop('cb_new')
    if price is not None:
        r = run(price, renew, cb, **o); print('月底现金（亿元）：')
        for i, v in enumerate(r, 1): print(f'  第 {i:2d} 个月  {v:8.1f}' + ('   ← 要另外找钱' if v < 0 else ''))
    else:
        print('公司卖价   半年后   一年后      （借款全续，可转债用现金还）')
        for p in (9, 10, 11, 12):
            r = run(p); print(f'{p:4d} 元  {r[5]:7.0f}  {r[11]:7.0f}')
        print('\n卖价 10 元，只改银行的态度，一年后：')
        print(f'  借款只续九成          {run(10, .9)[11]:6.0f}\n  全部能续              {run(10)[11]:6.0f}\n  可转债也换成新债      {run(10, 1, 1)[11]:6.0f}')
