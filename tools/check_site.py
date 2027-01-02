"""python tools/check_site.py [截图目录]，需 playwright 及 Chromium。仅访问本地静态文件。"""
import csv
import json
import re
import subprocess
import sys
import tempfile
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from urllib.parse import unquote, urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / 'docs'
MODEL = ROOT / 'video-series/第一期/算法/hog-price-model/scripts/price_model.py'
HOME = (DOCS / 'index.html').as_uri()
REPORT = json.loads((DOCS / 'report-data.json').read_text(encoding='utf-8'))
DATA = json.loads((DOCS / 'data.json').read_text(encoding='utf-8'))
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else None
if OUT:
    OUT.mkdir(parents=True, exist_ok=True)


def rows(key):
    return REPORT[key]['rows']


def display(value, dp):
    if value is None:
        return '暂无'
    if isinstance(value, float) and dp == '':
        return str(int(value)) if value.is_integer() else str(value)
    if dp == '':
        return str(value)
    return str(Decimal.from_float(float(value)).quantize(Decimal(1).scaleb(-int(dp)), rounding=ROUND_HALF_UP))


def verify_refs(page, selector='[data-ref]'):
    refs = page.locator(selector).evaluate_all(
        'els=>els.map(e=>[e.dataset.ref,e.dataset.dp,e.textContent])')
    for path, dp, text in refs:
        key, row, col = path.split('/')
        value = rows(key)[int(row)][col]
        assert text == display(value, dp), (path, text, value)
    return len(refs)


def fit(page):
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), page.url
    assert not re.search('NaN|undefined|Infinity', page.locator('body').inner_text())
    overlaps = page.evaluate("""() => [...document.querySelectorAll('.plot')].flatMap(svg=>{
      const a=[...svg.querySelectorAll('text')], outer=svg.getBoundingClientRect();
      return a.filter((t,i)=>{
        const r=t.getBoundingClientRect();
        return r.x<outer.left-1 || r.right>outer.right+1 || a.slice(i+1).some(other=>{
          const s=other.getBoundingClientRect();
          return Math.min(s.right,r.right)-Math.max(s.left,r.left)>1 &&
                 Math.min(s.bottom,r.bottom)-Math.max(s.top,r.top)>1;
        })
      }).map(t=>[svg.parentNode.id,t.textContent])
    })""")
    assert not overlaps, overlaps


def numbers(page):
    assert page.evaluate('window.REPORT') == REPORT
    assert page.evaluate('window.DATA') == DATA
    count = verify_refs(page)
    assert page.locator('.plot').count() == 6
    # 正文余下的阿拉伯数字只能是从同一份数据取出的年份或日期。
    plain = page.evaluate("""() => {
        const root=document.querySelector('main').cloneNode(true);
        root.querySelectorAll('[data-ref],.plot,.kpis,.readout,#results,#sources,#updated,#zone').forEach(e=>e.remove());
        return root.textContent;
    }""")
    permitted = {REPORT['monthly']['date'],rows('monthly')[0]['月份'][:4]}
    sow_month = rows('sows')[-1]['月份']
    if sow_month.endswith('-12'):
        permitted.add(sow_month[:4])
        assert sow_month[:4]+' 年底能繁母猪' in page.locator('#summary').inner_text()
    else:
        assert sow_month+' 月底能繁母猪' in page.locator('#summary').inner_text()
    assert set(re.findall(r'\d{4}-\d{2}-\d{2}|\d+(?:\.\d+)?',plain)) == permitted
    assert DATA['updated'] in page.locator('#updated').inner_text()
    zone = DATA['sow_regimes'][-1]
    for bound in zone['green']:
        assert display(zone['normal']*bound/100,1) in page.locator('#zone').inner_text()
    assert page.locator('#date').inner_text() == REPORT['monthly']['date']
    assert page.locator('#hero-year').inner_text().strip() == rows('monthly')[0]['月份'][:4]
    for key, n in [('cash',10), ('value',3), ('history',4), ('risks',11), ('calendar',8)]:
        assert page.locator('#'+key+' tbody tr').count() == n
        assert all(x.strip() for x in page.locator('#'+key+' td').all_text_contents()), key
    assert page.locator('#value td [data-ref]').count() == 12
    assert page.locator('#cash td [data-ref]').count() == 20
    assert page.locator('#history td [data-ref^="history/"]').count() == 8
    assert page.locator('#risks td [data-ref]').count() == 33
    signal_check = ROOT/'video-series/第一期/算法/muyuan-sell-check/scripts/sell_check.py'
    output = subprocess.check_output([sys.executable,signal_check], encoding='utf-8')
    assert page.locator('#history [data-ref^="current/"]').count() == 9
    for r in rows('current'):
        assert r['检查日'] in output and f"| {r['信号']} | **{r['结果']}** | {r['依据']} |" in output
    for i, key in enumerate(('price','ratio','sows','piglet')):
        date, v, *_ = DATA.get('kpi',{}).get(key, [None,None])
        text = page.locator('.kpis>div').nth(i).inner_text()
        assert (date or '暂无') in text and display(v,0 if key=='sows' else 2) in text, text
    inputs = rows('inputs')[-1]
    defaults = [inputs[c] for c in ('能繁母猪_万头','全国出场价_元每公斤','行业成本_元每公斤')]
    defaults.append(next(c['值'] for c in rows('coefficients') if c['代号']=='b'))
    for i, v in enumerate(defaults):
        for name in ('field','bar'):
            assert float(page.locator(f'#{name}{i}').input_value()) == v
    # 按键逐月、逐年读取图上的全部线及上下界，检查选中行与图中数值。
    for key, field, cols in [('monthly','月份',6), ('center','年份',3)]:
        plot = page.locator('#'+key+' svg')
        plot.focus()
        for _ in rows(key):
            page.keyboard.press('ArrowLeft')
        for i, row in enumerate(rows(key)):
            if i:
                page.keyboard.press('ArrowRight')
            selector = f'#{key} .readout [data-ref^="{key}/{i}/"]'
            assert verify_refs(page,selector) == cols+1, row
            count += cols+1
    print(f'核对报告字段 {count} 处（含图表逐月读数），四项实际值和默认输入通过')


def calculator(page):
    sets = [('能繁','3500'),('出场价','9.5'),('成本','12'),('传导','0.08')]
    cases = [[],[0],[1],[2],[0,1,2,3],[3]]
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / 'model.csv'
        for case in cases:
            page.locator('#reset').click()
            args = []
            for i in case:
                key, value = sets[i]
                page.locator(f'#field{i}').fill(value)
                assert float(page.locator(f'#bar{i}').input_value()) == float(value)
                args += ['--link',value] if i==3 else ['--set',f'2026-12.{key}={value}']
            stdout = subprocess.check_output([sys.executable,MODEL,'--out',out,*args],encoding='utf-8')
            avg = float(next(s for s in stdout.splitlines() if s.startswith('| 2027 全年平均')).split('|')[3])
            got = float(page.locator('#average').inner_text())
            assert abs(got-avg) <= .010001, (case,got,avg)
            with out.open(encoding='utf-8-sig') as f:
                prices = list(csv.DictReader(f))
            low = min(prices,key=lambda r:float(r['基准（补一半）']))
            assert str(int(low['月份'][-2:]))+' 月最低' in page.locator('#results').inner_text()
            print(args or '默认', '网页',got, 'Python',avg)
            if OUT and case == [3]:
                page.mouse.move(1,1)
                page.locator('#calc').screenshot(path=OUT/'计算器-传导0.08.png')
            plot = page.locator('#scenario svg')
            for _ in prices:
                plot.press('ArrowLeft')
            for i,r in enumerate(prices):
                if i:
                    plot.press('ArrowRight')
                actual = page.locator('#scenario .readout span').first.inner_text()
                assert abs(float(actual.split()[-1])-float(r['基准（补一半）'])) <= .01
    for value in ('','-2','100'):
        page.locator('#field3').fill(value)
        assert page.locator('#error').inner_text() and not page.locator('#average').count()
        fit(page)
    page.locator('#reset').click()
    page.locator('#bar3').press('Home')
    assert float(page.locator('#field3').input_value()) == 0
    page.locator('#reset').click()
    assert page.locator('#average').inner_text() == display(rows('sensitivity')[3]['2027全年'],2)


def links(page):
    ids, targets, images = {}, set(), 0
    for src in DOCS.rglob('*.html'):
        page.goto(src.as_uri())
        if src.parent == DOCS/'claims':
            page.wait_for_url('**/v20261207/claims/'+src.name, timeout=4000)
            continue
        ids[src] = set(page.locator('[id]').evaluate_all('a=>a.map(e=>e.id)'))
        assert page.evaluate('[...document.images].every(e=>e.complete && e.naturalWidth>0)'), src
        images += page.locator('img').count()
        for url in page.locator('[href],[src]').evaluate_all('a=>a.map(e=>e.href||e.src)'):
            u = urlsplit(url)
            if u.scheme == 'file':
                targets.add((Path(unquote(u.path)),unquote(u.fragment)))
            elif u.path.endswith('.pdf') and u.netloc=='github.com' and '/blob/main/' in u.path:
                assert (ROOT/unquote(u.path.split('/blob/main/')[1])).is_file()
    for path, anchor in targets:
        assert path.is_file(),path
        if anchor:
            assert anchor in ids[path],(path,anchor)
    print('站内目标与锚点',len(targets),'图片',images,'旧地址跳转通过')


def missing(browser, watch):
    # 故意置空，验证局部降级。只在测试页中变更内存数据。
    cost = '行业成本_元每公斤'
    last = rows('inputs')[-1]['月份']
    known = [r['月份'] for r in rows('inputs')[:-1] if r[cost]][-1]
    stdout = subprocess.check_output([sys.executable,MODEL,'--set',f'{last}.成本='],encoding='utf-8')
    avg = next(s for s in stdout.splitlines() if s.startswith('| 2027 全年平均')).split('|')[3].strip()
    for every in (False,True):
        page = browser.new_page()
        watch(page)
        page.add_init_script("""for (const key of ['DATA','REPORT']) {
          Object.defineProperty(window,key,{configurable:true,set(v){
            if(key==='DATA'){ v.kpi.price[1]=null; v.sows.at(-1)[1]=null; v.kpi.piglet=null; }
            else { v.inputs.rows.slice(EVERY?0:-1).forEach(r=>{r.行业成本_元每公斤=null;}); v.monthly.rows[3]['基准（补一半）']=null; }
            Object.defineProperty(window,key,{value:v});
          }});
        }""".replace('EVERY',str(every).lower()))
        page.goto(HOME)
        fit(page)
        assert page.locator('.kpis').inner_text().count('暂无')>=2
        assert page.locator('#value td [data-ref]').count()==12
        controls = page.locator('#controls').inner_text()
        if every:
            # 所有月份都没有成本，没有数可借，才显示“暂无”。
            assert controls.strip() == '暂无' and page.locator('#reset').is_disabled()
            assert not page.locator('#average').count()
        else:
            # 只缺最新月，用之前最近一个有成本的月份，照常算。
            notes = page.locator('.control small').all_inner_texts()
            assert [f'这个月还没公布，先用 {known} 月的数。' in x for x in notes] == [False,False,True,False]
            assert '暂无' not in controls and not page.locator('#error').inner_text()
            assert page.locator('#average').inner_text() == avg
        page.close()
    print('缺最新月成本：先用',known,'月的数，网页与 Python 均为',avg,'；所有月份都缺成本：暂无')


def main():
    errors = []
    def watch(page):
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
        page.on('requestfailed',lambda r:errors.append(r.url+' '+str(r.failure)))
        page.set_default_timeout(4000)
    with sync_playwright() as api:
        browser = api.chromium.launch()
        page = browser.new_page(has_touch=True)
        watch(page)
        for width in (320,390,768,1440):
            page.set_viewport_size(dict(width=width,height=900))
            for theme in ('light','dark'):
                page.emulate_media(color_scheme=theme)
                page.goto(HOME)
                fit(page)
                assert page.locator('html').get_attribute('data-theme') == theme
                if OUT and width in (390,1440):
                    page.screenshot(path=OUT/f'首页-{width}-{theme}.png',full_page=True)
                if width==390 and theme=='dark':
                    page.locator('#monthly svg').tap(position={'x':32,'y':80})
                    assert rows('monthly')[0]['月份'] in page.locator('#monthly .readout').inner_text()
                    page.goto((DOCS/'report/index.html').as_uri())
                    fit(page)
                    assert page.locator('html').get_attribute('data-theme') == 'dark'
                    if OUT:
                        page.screenshot(path=OUT/'报告-390-dark.png')
        page.locator('#sow-toggle').click()
        fit(page)
        years = [int(x) for x in page.locator('#sows svg text').all_text_contents() if re.fullmatch(r'20\d\d', x)]
        first = int(DATA['sows'][0][0][:4])
        assert years and first <= min(years) <= first+4
        page.locator('#sow-toggle').click()
        numbers(page)
        calculator(page)
        page.locator('#theme').click()
        assert page.locator('html').get_attribute('data-theme') == 'light'
        links(page)
        missing(browser,watch)
        browser.close()
    assert not errors,errors
    print('明暗、宽度、输入异常、缺值和控制台通过')


if __name__ == '__main__':
    main()
