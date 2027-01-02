"""python3 tools/check_model.py 对照表.csv（需 Node 18+）"""
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / 'video-series/第一期/算法/hog-price-model'
CASES = [
    (None, []), (0.08, []), (0.25, []),
    *[(None, ['2026-12.' + s]) for s in ('能繁=3500', '能繁=3400', '出场价=9.5', '出场价=10.5')],
    (0.25, ['2026-12.能繁=3500', '2026-12.出场价=10.5', '2026-12.成本=12',
            '2026-09.产肉=1400', '2026-09.存栏=42000']),
    (None, ['2027-01.出场价=10', '2027-01.成本=12']),
    (None, ['2026-11.能繁=', '2026-10.能繁=']),
    (None, ['0999-01.能繁=3500']),
]
# 只填猪价、不填成本：（改动, 应该沿用的成本写全）。两种写法、两个程序，结果都要一样。
Q4 = ['2026-12.产肉=1560', '2026-12.存栏=41500']
CARRY = [
    (['2027-01.出场价=10.2'], ['2027-01.成本=12.6736']),
    (['2027-01.出场价=10.2', '2027-01.能繁=3440'], ['2027-01.成本=12.6736']),
    ([*Q4, *(f'2027-{m:02d}.出场价={9+m/5:.1f}' for m in range(1, 7))],
     [f'2027-{m:02d}.成本=12.6736' for m in range(1, 7)]),
    # 2 月有新成本时，1 月仍用 12 月的，3 月用 2 月的
    (['2027-01.出场价=10.2', '2027-02.出场价=9.6', '2027-02.成本=15', '2027-03.出场价=9.3'],
     ['2027-01.成本=12.6736', '2027-03.成本=15']),
]
# 该拒绝的：（传导系数, 改动, 两边的提示里都要有的话）
REJECT = [
    *[(None, [s], '月份不对') for s in ('2026-13.能繁=3500', '2026-00.出场价=99', '2026-13.成本=12', '2027-1.出场价=10')],
    *[(None, ['2027-01.出场价='+v], '数字不对') for v in ('nan', 'inf', '-5', '1.2.3', '9'*400)],
    *[(v, [], '传导系数须为数字') for v in ('nan', 'inf', '-inf')],
    (None, ['2027-01.成本=0'], '成本不能是 0'),
    (None, ['2027-01.体重=120'], '看不懂'),
    (None, ['2027-03.出场价=9.3'], '2027-01 缺出场价'),
    (None, ['2025-12.成本=', '2026-01.成本='], '2025-12 缺出场价，或者它和之前的月份都没有成本'),
]
# 直接在月度数据表里填错：（月份, 项目, 值, 提示）
BAD_TABLE = [('2026-13', '出场价', '10', '月份不对'), ('2027-01', '出场价', 'nan', '数字不对'),
             ('2027-01', '成本', 'inf', '数字不对'), ('2027-01', '出场价', '-5', '数字不对'),
             ('2027-01', '成本', '0', '成本不能是 0')]
NODE = """
global.window = {};
require('./docs/report-data.js');
require('./docs/price-model.js');
const [sets, link, extra] = JSON.parse(process.argv[1]);
const special = {nan: NaN, inf: Infinity, '-inf': -Infinity};
if (extra) window.REPORT.inputs.rows.push(extra);
try {
  console.log(JSON.stringify(window.hogPriceModel(sets, special[link] ?? link).lines));
} catch (e) { console.log(JSON.stringify({error: e.message})); }
"""


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def run_js(sets, link=None, extra=None):
    return json.loads(subprocess.check_output(['node', '-e', NODE, json.dumps([sets, link, extra])],
                                              cwd=ROOT, encoding='utf-8'))


def run_python(sets, link=None, *more):
    args = [f'--link={link}'] if link is not None else []
    return subprocess.run([sys.executable, MODEL / 'scripts/price_model.py', *more, *args,
                           *(f'--set={s}' for s in sets)], capture_output=True, encoding='utf-8')


def check_reject(case, py, js, word):
    assert py.returncode and not py.stdout and 'Traceback' not in py.stderr, (case, py.stdout, py.stderr)
    assert word in py.stderr and word in js.get('error', ''), (case, py.stderr, js)
    print('拒绝', case if len(case) < 60 else case[:30]+'…', '|', word)


def check_rules(tmp):
    for sets, cost in CARRY:
        for a, b in zip(run_js(sets).values(), run_js(sets+cost).values()):
            assert a == b, (sets, a, b)
        tables = []
        for s in (sets, sets+cost):
            py = run_python(s, None, '--out', tmp / 'carry.csv')
            assert not py.returncode, (s, py.stderr)
            tables.append(read(tmp / 'carry.csv'))
        assert tables[0] == tables[1], sets
    for link, sets, word in REJECT:
        check_reject(' '.join(sets) or f'传导={link}', run_python(sets, link), run_js(sets, link), word)
    source = MODEL / 'data/月度数据.csv'
    columns = {'出场价': '全国出场价_元每公斤', '成本': '行业成本_元每公斤'}
    for month, key, value, word in BAD_TABLE:
        rows = read(source)
        rows.append({'月份': month, columns[key]: value})
        with (tmp / '月度数据.csv').open('w', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, rows[0])
            w.writeheader()
            w.writerows(rows)
        py = run_python([], None, '--data', tmp / '月度数据.csv')
        js = run_js([], None, {'月份': month, columns[key]: float(value) if value.lstrip('-').isdigit() else value})
        check_reject(f'表格 {month}.{key}={value}', py, js, word)


def check(out, writer):
    expected = {r['线']: float(r['报告的数']) for r in read(MODEL / 'example/正确结果.csv')
                if r['月份'] == '全年'}
    assert len(expected) == 3
    for link, sets in CASES + [(None, s) for s, _ in CARRY]:
        args = ['--link', str(link)] if link is not None else []
        for s in sets:
            args.extend(['--set', s])
        case = ' '.join(args) or '默认'
        stdout = subprocess.check_output([sys.executable, MODEL / 'scripts/price_model.py',
                                          '--out', out, *args], encoding='utf-8')
        py = read(out)
        js = run_js(sets, link)
        annual = next(x for x in stdout.splitlines() if x.startswith('| 2027 全年平均')).split('|')[2:5]
        assert py and set(js) == set(expected)
        for name, avg in zip(list(py[0])[1:4], annual):
            rows = js[name]['rows']
            assert len(rows) == len(py)
            assert round(js[name]['annual'], 2) == float(avg), (case, name, avg)
            if not args:
                assert float(avg) == expected[name]
            for a, b in zip(py, rows):
                assert a['月份'] == b['月份']
                delta = abs(float(a[name])-b['猪价'])
                writer.writerow([case, name, a['月份'], a[name], b['猪价'], f'{delta:.10f}'])
                assert delta <= .01, (case, name, a, b)
                if '基准' in name:
                    for col, key in [('能繁母猪_万头_基准', '能繁'), ('供肉_万吨每年_基准', '供肉')]:
                        assert abs(float(a[col])-b[key]) <= .050001, (case, col, a, b)
        print(case, *annual)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp, open(sys.argv[1], 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['情景', '线', '月份', 'Python出场价', 'JS出场价', '绝对差（元/公斤）'])
        check(Path(tmp) / 'python.csv', writer)
        check_rules(Path(tmp))
