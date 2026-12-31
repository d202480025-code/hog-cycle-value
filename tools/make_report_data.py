"""单独生成第一期静态数据。仅用标准库。"""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'video-series/第一期'
DATE = '2026-12-31'
# 只在正文里的指标，按所在节和连续原文定位。
NOTES = [
    ('全补回', 11.91, '元/公斤', '一页结论', '差价全补回 11.91，全不补 10.35'),
    ('全不补', 10.35, '元/公斤', '一页结论', '差价全补回 11.91，全不补 10.35'),
    ('全年八成范围', '9.4—13.2', '元/公斤', '一页结论', '八成范围 9.4—13.2；差价全补回 11.91，全不补 10.35'),
    ('需求范围', '3% 到 6.5%', '跌幅', '1.1 三个式子', '大致在 3% 到 6.5% 之间'),
    ('期货加价', 0.94, '元/公斤', '5. 2027 年逐月走势', '期货折全国价是加上历史平均差 0.94 元'),
    ('一直拿着', 24.1, '倍', '12. 牧原什么时候该卖', '2014 年 3 月到现在是 24.1 倍，按这个信号卖、下轮亏损再买回是 9.3 倍'),
    ('按信号', 9.3, '倍', '12. 牧原什么时候该卖', '按这个信号卖、下轮亏损再买回是 9.3 倍'),
    ('命中', '卖出后一年内跌超 25%', '定义', '12.2 四个信号，历史上中了几次', '“命中”指卖出后一年内跌超 25%'),
    ('出栏占比', 1.3, '%', '8. 猪企能撑多久', '查不到够用资金的是天邦和东瑞，合占全国出栏 1.3%'),
    ('设备上档', 100, '亿元/年', '一页结论', '更新设备如果每年花 100 亿元而不是 65 亿元，借款全续也缺 14 亿元'),
    ('设备缺口', 14, '亿元', '一页结论', '借款全续也缺 14 亿元'),
    ('回测起点', '2014 年 3 月', '年月', '12.3 照着做，结果怎样', '牧原从 2014 年 3 月 18 日开盘买入'),
    ('供肉变化', '1%', '比例', '1.1 三个式子', '意思是供肉多 1%，猪价约跌 5.8%'),
    ('估价误差', 0.08, '元/公斤', '3. 12 月猪价，我们自己估多少', '和整月实数的误差约 0.08 元'),
    ('模型一年平均误差', 2.25, '元/公斤', '一页结论', '供需模型往后看一年的平均误差是 2.25 元，期货是 1.91 元，目前期货更准。'),
    ('期货一年平均误差', 1.91, '元/公斤', '一页结论', '供需模型往后看一年的平均误差是 2.25 元，期货是 1.91 元，目前期货更准。'),
    ('人均供肉多1%时猪价变化', -5.8, '%', '1.1 三个式子', '意思是供肉多 1%，猪价约跌 5.8%，大致在 3% 到 6.5% 之间。'),
    ('信号②', '连续两个月增加，或一个季度转增', '能繁母猪', '12.2 四个信号，历史上中了几次', '② 能繁母猪连续两个月增加，或一个季度转增'),
]
GROUPS = {
    'farm': ('猪价和期货__近期每周出场价', '元/公斤', '事实'),
    'sensitivity': ('供肉和需求__换系数重算', '系数、元/公斤', '估算'),
    'funds': ('猪企现金__十家公司的输入', '见单位列', '事实、估算（见列说明）'),
    'peaks': ('牧原和卖出信号__2027等不等得到', '元/头、元/公斤', '估算'),
    'center': ('成本和中枢__中枢逐年', '元/公斤', '估算'),
    'monthly': ('2027三条线__结果_逐月', '元/公斤、万头、万吨/年', '估算'),
    'futures': ('猪价和期货__期货_12月29日', '元/公斤', '事实'),
    'value': ('牧原和卖出信号__每股价值_粗算', '元/股', '估算'),
    'cash': ('猪企现金__结果', '亿元、年月', '估算'),
    'history': ('牧原和卖出信号__四个信号的历史', '次', '估算'),
    'weekly': ('牧原和卖出信号__最近四周', '元/公斤、元/头', '转引'),
    'thresholds': ('牧原和卖出信号__信号门槛', '见单位列', '估算'),
    'sows': ('能繁母猪__我们用的数', '万头', '事实、估算（见性质列）'),
    'inputs': ('2027三条线__月度数据', '万头、元/公斤、万吨', '事实、估算（见两列“怎么来的”）'),
    'coefficients': ('2027三条线__系数', '见单位列', '估算'),
}


def read(name, skip=0):
    with (BASE / '数据' / (name + '.csv')).open(encoding='utf-8-sig', newline='') as f:
        for _ in range(skip):
            next(f)
        return list(csv.DictReader(f))


def cell(x):
    if x == '':
        return None
    return float(x) if re.fullmatch(r'-?\d+(?:\.\d+)?(?:[Ee][+-]?\d+)?', x) else x


def build():
    data = {}
    for key, (name, unit, kind) in GROUPS.items():
        book, sheet = name.split('__')
        columns = [{k: r[k] for k in ('列名', '单位', '性质', '数据或发布日期')}
                   for r in read(book + '__列说明', 4) if r['工作表'] == sheet]
        if key in ('inputs', 'sows'):
            for col in columns:
                if col['列名'] in ('能繁母猪_万头', '全国出场价_元每公斤', '能繁万头', '下限', '上限'):
                    col['性质'] = '事实、估算（逐行区分）'
        rows = [{k: cell(x) for k, x in r.items()} for r in read(name)]
        if not columns or not rows:
            raise ValueError(name)
        data[key] = dict(source=name + '.csv', unit=unit, kind=kind, columns=columns,
                         date=rows[0]['交易日'] if key == 'futures' else DATE, rows=rows)
    md = (BASE / '报告/完整报告.md').read_text(encoding='utf-8')
    notes = []
    for name, value, unit, section, quote in NOTES:
        part = re.search(r'^#+ ' + re.escape(section) + r'\n(.*?)(?=^#|\Z)', md, re.M | re.S)
        if not part or quote not in part[1] or str(value).lstrip("-") not in quote:
            raise ValueError(f'完整报告.md {section} 原文不符：{quote}')
        notes.append(dict(name=name, value=value, unit=unit, section=section, quote=quote))
    data['notes'] = dict(source='完整报告.md', unit='见各项', date=DATE, kind='估算', rows=notes)
    # 同期周价与信号判定见配套算法的年末算例。验页另跑原程序对照。
    example = '算法/muyuan-sell-check/example/例子.md'
    source = (BASE / example).read_text(encoding='utf-8')
    date = re.search(r'检查日期：(\d{4}-\d{2}-\d{2})', source)[1]
    checks = []
    for line in source.split('三种要重新考虑的情况')[0].splitlines():
        if line.startswith('| ') and '**' in line:
            signal, status, reason = [x.strip(' *') for x in line.strip('|').split('|')]
            checks.append(dict(信号=signal, 结果=status, 依据=reason, 检查日=date))
    assert len(checks) == 4
    data['current'] = dict(source=example, date=date, kind='估算', unit='见依据', rows=checks)
    # 整表转入，保留第十三章原话和原有顺序。
    for key, section, count in [('risks', '13.1', 11), ('calendar', '13.2', 8)]:
        body = md.split('### ' + section + ' ', 1)[1].split('\n##', 1)[0]
        table = [[c.strip() for c in line.strip('|').split('|')]
                 for line in body.splitlines() if line.startswith('|')]
        assert len(table) == count + 2 and all(len(r) == 3 for r in table)
        data[key] = dict(source='完整报告.md ' + section, unit='见原文', date=DATE,
                         kind='判断', rows=[dict(zip(table[0], row)) for row in table[2:]])
    out = ROOT / 'docs/report-data'
    body = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(',', ':'))
    out.with_suffix('.json').write_text(body + '\n', encoding='utf-8')
    out.with_suffix('.js').write_text('window.REPORT=' + body + ';\n', encoding='utf-8')


if __name__ == '__main__':
    build()
