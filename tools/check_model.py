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
]
NODE = """
global.window = {};
require('./docs/report-data.js');
require('./docs/price-model.js');
console.log(JSON.stringify(window.hogPriceModel(...JSON.parse(process.argv[1])).lines));
"""


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def check(out, writer):
    expected = {r['线']: float(r['报告的数']) for r in read(MODEL / 'example/正确结果.csv')
                if r['月份'] == '全年'}
    assert len(expected) == 3
    for link, sets in CASES:
        args = ['--link', str(link)] if link is not None else []
        for s in sets:
            args.extend(['--set', s])
        case = ' '.join(args) or '默认'
        stdout = subprocess.check_output([sys.executable, MODEL / 'scripts/price_model.py',
                                          '--out', out, *args], encoding='utf-8')
        py = read(out)
        js = json.loads(subprocess.check_output(['node', '-e', NODE, json.dumps([sets, link])], cwd=ROOT))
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
