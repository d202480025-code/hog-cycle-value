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
    ('模型一年平均误差', 2.25, '元/公斤', '一页结论', '供需模型往后看一年的平均误差是 2.25 元，期货是 1.91 元，目前期货更准。'),
    ('期货一年平均误差', 1.91, '元/公斤', '一页结论', '供需模型往后看一年的平均误差是 2.25 元，期货是 1.91 元，目前期货更准。'),
    ('人均供肉多1%时猪价变化', -5.8, '%', '1.1 三个式子', '意思是供肉多 1%，猪价约跌 5.8%，大致在 3% 到 6.5% 之间。'),
    ('信号②', '连续两个月增加，或一个季度转增', '能繁母猪', '12.2 四个信号，历史上中了几次', '② 能繁母猪连续两个月增加，或一个季度转增'),
]
GROUPS = {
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
        if not part or quote not in part[1]:
            raise ValueError(f'完整报告.md {section} 原文不符：{quote}')
        notes.append(dict(name=name, value=value, unit=unit, section=section, quote=quote))
    data['notes'] = dict(source='完整报告.md', unit='见各项', date=DATE, kind='估算', rows=notes)
    out = ROOT / 'docs/report-data'
    body = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(',', ':'))
    out.with_suffix('.json').write_text(body + '\n', encoding='utf-8')
    out.with_suffix('.js').write_text('window.REPORT=' + body + ';\n', encoding='utf-8')


if __name__ == '__main__':
    build()
