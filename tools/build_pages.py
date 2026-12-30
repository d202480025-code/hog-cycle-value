"""生成 docs/ 下的静态页面：python3 tools/build_pages.py
文字内容都在本文件里；数字由 docs/data.json（每日脚本生成）在浏览器里填入。
"""
import html, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
REPO = "https://github.com/d202480025-code/hog-cycle-value"   # 仓库建好后改成实际地址
REPORT = REPO + "/blob/main/REPORT.md"
LATEST = REPO + "/tree/main/video-series"
DIFF = REPO + "/blob/main/video-series/README.md#%E5%92%8C%E4%BB%93%E5%BA%93%E9%87%8C%E6%97%A9%E5%85%88%E9%82%A3%E4%BB%BD%E6%9C%89%E4%BB%80%E4%B9%88%E4%B8%8D%E5%90%8C"
# 早期版本的提示。写在这里，重新生成网页时不会丢；每日更新只动 docs/data*，不碰网页。
OLD = f"""<div class="old"><b>这是 2026 年 12 月 7 日的早期版本。</b>后来重新算过，结论有变化，最新的看<a href="{LATEST}" target=_blank rel=noopener>这里 ↗</a>，差在哪里看<a href="{DIFF}" target=_blank rel=noopener>这一节 ↗</a>。数据图表每天还在更新。</div>"""

T = {
 "marshall": ("马歇尔《经济学原理》(1890)：长期正常价格", "https://www.econlib.org/library/Marshall/marP.html"),
 "ricardo": ("李嘉图《政治经济学及赋税原理》(1817)：级差地租", "https://www.econlib.org/library/Ricardo/ricP.html"),
 "ezekiel": ("Ezekiel (1938) The Cobweb Theorem：蛛网模型", "https://doi.org/10.2307/1881734"),
 "cobweb": ("蛛网理论综述（Journal of the History of Economic Thought）", "https://cambridge.org/core/services/aop-cambridge-core/content/view/EF014F2F0378CB5CE259E12E5CDD5C2D/S1053837222000116a.pdf/cobweb_theory_market_stability_and_price_expectations.pdf"),
 "williams": ("Williams《投资价值理论》(1938)：现金流折现", None),
 "gordon": ("Gordon (1959) Dividends, Earnings, and Stock Prices：永续增长模型", "https://doi.org/10.2307/1927792"),
 "buffett": ("巴菲特 1986 年致股东信：所有者盈余", "https://www.berkshirehathaway.com/letters/1986.html"),
 "damodaran": ("Damodaran：周期与大宗商品公司估值", "https://pages.stern.nyu.edu/~adamodar/New_Home_Page/littlebook/commodityvaluedrivers.htm"),
 "mckinsey": ("McKinsey：How to value cyclical companies", "https://www.mckinsey.com/capabilities/strategy-and-corporate-finance/our-insights/how-to-value-cyclical-companies"),
 "greenwald": ("Greenwald & Kahn《竞争优势：透视企业护城河》(2005)", None),
 "dixit": ("Dixit & Pindyck《不确定条件下的投资》(1994)：期权思维", None),
 "usda": ("美国农业部经济研究局：美国养猪业规模化与生产率", "https://ers.usda.gov/amber-waves/2008/april/technology-larger-farm-size-increased-productivity-on-u-s-hog-farms"),
}
D = {
 "yb": ("《全国饲养业产品成本与收益》2009–2017", "https://www.pwsannong.com/booklib/yearData/excel?ID=12003&SiteID=123"),
 "hb21": ("《全国农产品成本收益资料汇编 2021》散养生猪表", "https://www.zgtjcbs.com/data/attachement/pdf/site2/20211111/1636611914406.pdf"),
 "ndrc06": ("国家发改委价格司：规模生猪成本 2006–2008", "https://www.ndrc.gov.cn/fzggw/jgsj/jgs/sjdt/201005/t20100525_1109740.html"),
 "moa": ("农业农村部等五部门：生猪生产月度数据", "https://www.moa.gov.cn/ztzl/szcpxx/jdsj/"),
 "stats": ("国家统计局：2026 年前三季度生猪生产", "https://www.stats.gov.cn/sj/zxfbhjd/202610/t20261019_1965646.html"),
 "ndrcw": ("国家发改委价格监测中心：出场价与猪粮比", "https://www.jgjcndrc.org.cn/"),
 "dce": ("大连商品交易所：生猪期货", "https://www.dce.com.cn/"),
 "mq": ("MaxQuant 猪周期研究台：观测数据（带原表链接）", "https://maxquantlab.github.io/HogCycleResearch/observations.csv"),
 "plan": ("“十五五”生猪产业规划报道（新华网）", "https://www.news.cn/20260929/cff0c89bfe6d43148a5d7e5c0e7992c0/c.html"),
 "genus": ("Genus（种猪公司 PIC 母公司）2025 年报", "https://www.genusplc.com/media/glah32tg/genus-annual-report-2025.pdf"),
 "csv_center": ("本站：年度价格与成本中枢（CSV）", "data/annual_cost_center.csv"),
 "csv_price": ("本站：月度活猪价（CSV）", "data/monthly_hog_price.csv"),
 "csv_sows": ("本站：能繁母猪（CSV）", "data/sows.csv"),
 "report": ("文字研究报告：每个参数怎么算", REPORT),
}

C = [
 dict(id="c1", t="长期看，猪价等于“最贵那批必需产能”的完全成本",
  one="2010–2017 年两轮周期，平均猪价 ÷ 散户完全成本 = 0.99；2021–2025 年 = 1.01（另一套数据核对为 1.03）。",
  th=["marshall", "ricardo"], da=["yb", "hb21", "moa", "mq", "csv_center"],
  a=["市场里养殖户足够多，谁都不能单独决定价格。", "长期赚钱就会有人进来，长期亏钱就会有人退出。", "散户（农户散养）是成本最高、但目前仍然必需的那批产能。"],
  k="""<p>如果猪价长期高于散户成本，散户会多养、新人会进来，供给变多，价格被压低；反过来，散户退出、供给变少，价格被抬高。所以一个完整周期平均下来，价格只能停在“最后一批必需产能”刚好不赚不亏的地方。这批产能叫<b>边际产能</b>，它的完全成本就是长期价格的中枢。这是马歇尔“长期正常价格”的思路。</p>
<p>“完全成本”包括散户给自己算的工钱（年鉴叫“家庭用工折价”，每公斤约 4 元）。他不付给自己，但如果长期连这份工钱都挣不回来，他就会去打工。</p>""",
  n="""<table><tr><th>时段</th><th>平均猪价 ÷ 散户完全成本</th><th>散户 ÷ 规模场成本</th></tr>
<tr><td>2010–2017</td><td><b>0.99</b></td><td>1.13</td></tr><tr><td>2021-04 至 2025-08</td><td><b>1.01</b></td><td>1.02–1.07</td></tr>
<tr><td>交叉核对：MaxQuant 数据 2021-08 至 2025-08</td><td>1.03</td><td>1.04</td></tr></table>
<p>单年会偏离 ±15%，这就是周期；平均下来落在 1 附近。见“价格与中枢”页的图。</p>""",
  r=["2019–2020 年非洲猪瘟属于极端事件，不在平均里。", "仔猪费随周期涨跌。在低谷年测出的成本会偏低，所以要用一个完整周期的平均。"]),
 dict(id="c2", t="猪企赚的是“成本差”，不是猪价",
  one="每公斤赚的钱 m = 长期猪价 − 卖价折价 − 公司完全成本。猪价是全行业共享的，成本差才是公司自己的。",
  th=["ricardo", "greenwald"], da=["moa", "report"],
  a=["公司卖价和市场价的差（卖价折价）可以从公司月度销售简报和市场价对比得到。", "粮价变动时所有人的成本一起变，m 基本不变（例外见结论 6 的粮价期权）。"],
  k="""<p>李嘉图讲地租：肥地和瘦地种出的小麦卖一样的价，肥地成本低，多出来的就是级差地租。养猪一样：价格由最贵的边际产能决定，成本低的公司拿走中间的差。</p>
<p>所以估一家猪企的价值，不用猜明年猪价，只需要回答：边际成本是多少、这家公司成本是多少、两者的差会怎么变。前两项是全行业共用的，本站给出；第三项要使用者自己算，方法见文字报告。</p>""",
  n="""<table><tr><th>项目</th><th>谁来定</th></tr><tr><td>长期猪价（边际成本）路径</td><td>本站给出默认值，可改</td></tr>
<tr><td>公司稳态完全成本、卖价折价、出栏、股本、净资产</td><td>使用者按文字报告自己算</td></tr></table>""",
  r=["龙头在高位不一定多赚：2022 年高价年，某头部猪企每公斤净利 2.06，低于规模场平均 3.44（扩张期折旧利息高、卖价折价大）。"]),
 dict(id="c3", t="成本差会慢慢变小：长期猪价从 13.6 逐步降到 12.2",
  one="散户退出、技术扩散，边际成本下移；政策要保中小规模场，所以不会降到美国那样龙头几乎不赚。",
  th=["greenwald", "usda"], da=["moa", "plan", "stats"],
  a=["散户占比每年下降 2.5–3 个百分点，约 2031 年降到一成以下。", "低豆粕配方、育种、AI 管理工具向中小场扩散。", "政策要求“规模猪场保有量 13 万个以上”，托住中小场。", "全部按 2026 年粮价计。"],
  k="""<p>没有壁垒的成本优势会被追平。养猪的壁垒（育种、防疫、管理）是真的，但会被慢慢学走。美国规模化以后，龙头和行业平均的成本差变得很小；中国政策不鼓励过度集中，所以取中间路径。</p>""",
  n="""<table><tr><th>年份</th><th>长期猪价（元/kg）</th><th>依据</th></tr>
<tr><td>2028</td><td>13.6</td><td>2026 年边际成本约 13.9，散户在本轮深亏中继续退出，下移 0.3</td></tr>
<tr><td>2031</td><td>13.2</td><td>散户降到一成以下，边际变成中小规模场；配方、种猪扩散</td></tr>
<tr><td>2040</td><td>12.7</td><td>中小场里较贵的一部分让位，AI 和防疫扩散</td></tr>
<tr><td>2050 以后</td><td>12.2</td><td>政策托住中小场，不再降</td></tr></table>
<p>计算器里可以切换“慢 / 基准 / 快”三条路径。用中国过去十年头部与行业成本差的收窄速度（相对差每年约 −3.3%）外推，和基准路径几乎重合。</p>""",
  r=["2026 年的边际成本是在低谷年测的，仔猪便宜，可能偏低 0.5–1.0 元。按周期平均重算前，先保守使用。", "政策放开集中度，路径会更快；再收紧，则更慢。"]),
 dict(id="c4", t="公司稳态成本：从最新成本出发，只扣真实能省下的钱",
  one="最新完全成本 − 利息节省 − 折旧到期的净节余（扣维持性开支）− 闲置产能恢复。会计上的节省不等于真省钱。",
  th=["buffett"], da=["report"],
  a=["降负债要有现金流支撑，按经营现金流能还多少算。", "设备提完折旧还要换新，只算扣除维持性开支后的净节余。", "闲置场是否重启，看政策和公司公告。"],
  k="""<p>巴菲特讲“所有者盈余”：会计折旧提完了，利润表好看了，但如果设备必须换新，钱还是要花。所以不能把“折旧到期”全算作降本。</p>
<p>示例（某头部猪企）：2026 年 10 月 11.40 → 折旧净节余 −0.22~0.25 → 闲置场重启 −0.09~0.12 → 稳态约 11.11。利息不扣：扣利息节省等于假设拿现金还债，还债的钱也得从价值里扣，两种做法只能选一种，示例选“利息留在成本里”。</p>""",
  n="""<p>敏感性：长期成本每高 0.1 元/kg，示例公司每股价值约少 2.5 元。这是全部参数里影响最大的一项。</p>""",
  r=["历史上头部猪企的成本在扩张期和疫病期间到过 15.7；另一家大型猪企在 2021 年成本失控，一年亏损 134 亿元。所以要逐年核对。"]),
 dict(id="c5", t="周期：先扣眼前的低谷，再加低谷之后的高位",
  one="长期平均里本来就包含高点和低点。站在底部估值，只扣低、不加高，结果会系统性偏低。",
  th=["ezekiel", "cobweb", "mckinsey"], da=["dce", "ndrcw", "stats", "csv_sows"],
  a=["低谷还剩多久，参照期货曲线（市场报价，不是预测）。", "高位溢价参照历史：正常周期高点年的年均价约为行业成本的 1.15–1.31 倍，但高价只维持 5–6 个月。"],
  k="""<p>蛛网模型：母猪从配种到肥猪出栏约 10 个月。价高时大家多留母猪，10 个月后供给涌出、价格下跌；价低时大家淘汰母猪，10 个月后供给不足、价格上涨。所以猪价来回摆动。</p>
<p>2026 年 11 月的期货报价：2027 年 1 月 9.95，5 月 10.78，7 月 11.85。按此，低谷约再持续半年（每公斤亏约 1.0）；之后第一个正常年份按每公斤多赚 1.0–2.0 计（默认 1.5）。</p>""",
  n="""<p>示例公司（其余参数不变）：低谷半年，每股 41.8 元；1 年，38.8 元；1.5 年，35.9 元。低谷每多拖半年，每股约少 3 元。计算器里可以改低谷长度和亏损。</p>""",
  r=["供给收缩还没兑现：2026 年三季度末能繁母猪同比 −10.7%，但前三季度出栏仍 +1.4%、猪肉产量 +3.2%。低谷可能比期货报价更长。", "如果 2027 年下半年到 2028 年上半年，猪价始终没有明显高于周期平均，就撤掉高位溢价。"]),
 dict(id="c6", t="折现：要求 10% 年回报，长期增长 1%",
  one="内在价值 = 未来每年能拿走的钱，按你要求的回报率折回今天再加总。很远的年份用永续增长公式一次加完。",
  th=["williams", "gordon", "damodaran", "mckinsey"], da=["report"],
  a=["10% 是投资者要求的回报，用来和指数基金等其他选择比较。", "长期实际增长 1%，每年按 1% 的净资产作再投入；另按 2% 长期通胀，因为猪价和成本按不变价填、要求回报是名义的。", "养殖业免所得税；子公司少数股东的利润要扣掉。"],
  k="""<p>今天的 100 元和十年后的 100 元不一样。要求每年 10% 回报时，十年后的 100 元今天只值 100 ÷ 1.1<sup>10</sup> ≈ 38.6 元。把公司未来每一年的钱都这样折回今天再加起来，就是它对你值多少钱。</p>
<p>永续部分用 Gordon 公式：价值 = 下一年的钱 ÷（要求回报 − 增长率）。周期公司的利润忽高忽低，所以先把利润“正常化”（结论 2、3），再单独处理眼前的低谷和高位（结论 5）。</p>""",
  n="""<p>示例公司的价值约 35% 来自 2031 年以前，约 76% 来自 2040 年以前。真正要紧的是 2028–2040 年 m 降得多快。</p>""",
  r=["要求回报从 10% 改到 8%，示例公司每股价值约从 41.8 升到 54.3；改到 12%，约降到 34.3。"]),
 dict(id="c7", t="不确定的价值单独列出，不放进基准",
  one="停建产能、疫病冲击、粮价回归、基因与海外业务都有价值，但不确定。单列出来，由读者自己判断。",
  th=["dixit"], da=["genus", "plan"],
  a=["期权的意思是：发生了有收益，不发生损失有限。", "每一项都已扣掉需要的投入，或者打了折。"],
  k="""<p>把可能发生的好事直接算进基准，估值会被乐观假设撑高；完全不算，又会漏掉真实价值。所以单列。</p>""",
  n="""<table><tr><th>期权（示例公司）</th><th>每股（元）</th><th>说明</th></tr>
<tr><td>停建产能完工</td><td>约 +2.7</td><td>已扣投入；能否复工看产能集中度调控</td></tr>
<tr><td>疫病冲击</td><td>+2 ~ +5</td><td>同行减产时自己保住产量就多赚；已打对折，因为疫病也可能击穿自己</td></tr>
<tr><td>粮价回归</td><td>0 ~ +3</td><td>料肉比低、豆粕用得少的公司，粮价涨时成本差扩大</td></tr>
<tr><td>基因与海外</td><td>0 ~ +2</td><td>上限参照全球最大种猪公司 PIC，年经营利润约 10 亿元</td></tr></table>""",
  r=["疫病是双向的：上一次非洲猪瘟，防疫好的公司大赚，防疫失守的公司反而巨亏。"]),
]

FIELDS = [
 ("行业参数（本站给出默认值）", [
   ("a2028", "长期猪价 2028 年（元/kg）", "p-price"), ("a2031", "长期猪价 2031 年", "p-price"),
   ("a2040", "长期猪价 2040 年", "p-price"), ("a2050", "长期猪价 2050 年及以后", "p-price"),
   ("trough", "低谷还剩多久（年）", "p-trough"), ("loss", "低谷每公斤盈亏（元）", "p-trough"),
   ("peak", "低谷后高位：第一年每公斤多赚（元）", "p-peak")]),
 ("公司参数（你自己算）", [
   ("H", "正常化年出栏（万头）", "p-output"), ("W", "出栏均重（kg/头）", "p-output"),
   ("cost", "稳态完全成本（元/kg）", "p-cost"), ("disc", "卖价折价（元/kg）", "p-disc"),
   ("book", "归母净资产（亿元）", "p-book"), ("minority", "少数股东占利润（%）", "p-minority"),
   ("shares", "总股本（亿股，扣库存股）", "p-shares"), ("price", "当前股价（元）", "p-shares"),
   ("debt", "要另外偿还的有息负债（亿元）", "p-debt"), ("cash", "可动用现金 + 未用授信（亿元，选填）", "p-debt")]),
 ("你的要求", [("r", "要求年回报（%）", "p-rate"), ("g", "长期增长（%）", "p-rate"), ("pi", "长期通胀（%）", "p-rate")]),
]

CSS = (ROOT / "tools" / "style.css").read_text(encoding="utf-8")


def a(item):
    name, url = item
    if not url:
        return html.escape(name)
    ext = url.startswith("http")
    return f'<a href="{html.escape(url)}"{" target=_blank rel=noopener" if ext else ""}>{html.escape(name)}{" ↗" if ext else ""}</a>'


NAV = [("dash", "周期看板"), ("center", "价格与中枢"), ("calc-tab", "估值计算器"), ("sell", "卖点预估"), ("theory", "理论与结论"), ("sources", "数据与来源")]


def shell(title, body, prefix="", spa=False):
    nav = "".join(f'<a href="{"" if spa else prefix + "index.html"}#{k}">{v}</a>' for k, v in NAV)
    js = '<script src="data.js"></script><script src="app.js"></script>' if spa else ""
    return f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title><link rel="stylesheet" href="{prefix}style.css"></head><body>
<header><div class="bar"><a class="brand" href="{prefix}index.html"><span class="logo">◐</span><span><b>猪周期估值台</b><small>开源研究 · 成本差估值法</small></span></a><nav>{nav}</nav></div></header>
<main>{OLD}{body}</main>
<footer>研究记录，不构成投资建议。<b>持股声明</b>：截至 2026 年 12 月 7 日，作者持有文中示例公司（某头部猪企）的股票。本研究可能存在利益冲突，请读者独立判断。配套文字报告：{a(("REPORT.md", REPORT))}。数据每日自动更新，最近一次：<span id="updated">—</span>。</footer>{js}</body></html>"""


def build():
    (DOCS / "style.css").write_text(CSS, encoding="utf-8")
    (DOCS / "claims").mkdir(exist_ok=True)
    cards = []
    for i, c in enumerate(C, 1):
        th = " · ".join(a(T[k]) for k in c["th"])
        da = " · ".join(a(D[k]) for k in c["da"])
        cards.append(f"""<div class="panel card"><div class="n">{i:02d}</div><h3>{html.escape(c['t'])}</h3><p>{html.escape(c['one'])}</p>
<div class="links"><div><b>理论</b>{th}</div><div><b>数据</b>{da}</div><div><b>推理</b><a href="claims/{c['id']}.html">假设、思路与可能的错误 →</a></div></div></div>""")
        rel = lambda it: (it[0], "../" + it[1]) if it[1] and not it[1].startswith("http") else it
        src = "".join(f'<li><span class="t">理论</span>{a(T[k])}</li>' for k in c["th"]) + "".join(f'<li><span class="t">数据</span>{a(rel(D[k]))}</li>' for k in c["da"])
        body = f"""<div class="art"><p class="eyebrow">结论 {i:02d} · 假设与推理</p><h1>{html.escape(c['t'])}</h1><p class="lead">{html.escape(c['one'])}</p>
<div class="panel"><p class="eyebrow">假设</p><ul>{''.join(f'<li>{html.escape(x)}</li>' for x in c['a'])}</ul></div>
<div class="panel"><p class="eyebrow">怎么想的</p>{c['k']}</div>
<div class="panel"><p class="eyebrow">数字</p>{c['n']}</div>
<div class="panel"><p class="eyebrow">可能错在哪</p><ul>{''.join(f'<li>{html.escape(x)}</li>' for x in c['r'])}</ul></div>
<div class="panel"><p class="eyebrow">理论与数据</p><ul class="src">{src}</ul></div>
<p><a href="../index.html#theory">← 返回理论与结论</a></p></div>"""
        (DOCS / "claims" / f"{c['id']}.html").write_text(shell(c["t"], body, "../"), encoding="utf-8")

    form = ""
    for g, fs in FIELDS:
        form += f'<fieldset><legend>{g}</legend>' + "".join(
            f'<label><span>{lab}<a class="how" href="{REPORT}#{anchor}" target=_blank rel=noopener>怎么算</a></span><input name="{n}" type="number" step="any"></label>' for n, lab, anchor in fs) + "</fieldset>"

    dash = """<section id="dash"><p class="eyebrow">周期看板 · 数据每日更新</p><h1>现在处在猪周期的哪里？</h1>
<p class="lead">看四个数：猪价、猪粮比、能繁母猪、仔猪价。能繁母猪领先肥猪出栏约 10 个月，仔猪价格反映养殖户对未来的预期。</p>
<div class="kpis"><div class="kpi"><label>全国活猪价（集贸）</label><div class="v"><span id="k-price">—</span><small>元/kg</small></div><div class="s" id="k-price-t"></div></div>
<div class="kpi"><label>猪粮比</label><div class="v"><span id="k-ratio">—</span><small>: 1</small></div><div class="s" id="k-ratio-t"></div></div>
<div class="kpi"><label>能繁母猪存栏</label><div class="v"><span id="k-sows">—</span><small>万头</small></div><div class="s" id="k-sows-t"></div></div>
<div class="kpi"><label>仔猪价格（集贸）</label><div class="v"><span id="k-piglet">—</span><small>元/kg</small></div><div class="s" id="k-piglet-t"></div></div></div>
<div class="panel"><p class="eyebrow">能繁母猪 · 领先约 10 个月 · 国家调控区间</p><div id="chart-sows" class="chart"></div>
<p class="note">深绿线是农业农村部定的“正常保有量”，浅绿是绿区（正常波动），黄是黄区（大幅波动，启动调控），淡红是红区（过度波动）。这条线是动态调整的，三版方案各不相同：
<a href="https://fgs.moa.gov.cn/flfg/202109/t20210923_6377327.htm" target=_blank rel=noopener>2021 年 9 月</a> 定 4,100 万头，绿区 95%–105%，黄区 90%–110%；
<a href="https://xmsyj.moa.gov.cn/gzdt/202402/t20240229_6449331.htm" target=_blank rel=noopener>2024 年 2 月</a> 改为 3,900 万头，绿区 92%–105%，黄区 85%–110%；
<a href="https://www.agri.cn/zx/hxgg/202605/t20260514_8836581.htm" target=_blank rel=noopener>2026 年 5 月</a> 改为 3,750 万头，绿区 92%–103%，黄区 88%–106%。
2021 年 9 月以前没有调控方案，不画区间。2021 年以前只有年末、季末数，来自统计年鉴和国家统计局（每点出处见 <a href="data/sows_before_2021.csv">CSV</a>），横轴压缩；2021 年以后是月度数，横轴放大，季末点标了数值。</p>
<p class="eyebrow" style="margin-top:14px">三版方案的区间（万头）</p>
<table><tr><th>适用时间</th><th>正常保有量</th><th>绿区</th><th>黄区</th><th>红区</th></tr><tbody id="sow-zones"></tbody></table>
<p class="eyebrow" style="margin-top:14px">各区间的调控手段（三版大体相同，以现行 2026 年版为准）</p>
<table><tr><th>区间</th><th>母猪偏少时</th><th>母猪偏多时</th></tr>
<tr><td>绿区<br><span class="note">正常波动</span></td><td colspan="2">以市场调节为主，原则上不启动调控；常态化监测，定期发布信息。</td></tr>
<tr><td>黄区<br><span class="note">大幅波动</span></td><td>加密发布预警、引导预期；农业农村部引导大型养殖企业合理增产，地方督促产能调控场减缓淘汰母猪、增加补栏；向降幅较大的省份发预警函。</td><td>加密发布预警、引导调减；大型企业作出产能调减承诺并接受窗口指导（2026 年版新增），调控场延迟补栏、加快淘汰低产母猪；向增幅较大的省份发预警函。</td></tr>
<tr><td>红区<br><span class="note">过度波动</span></td><td>向调控不力的省份发预警函，督促采取补贴、信贷、贴息等政策，尽快恢复存栏。</td><td>向调控不力的省份发预警函，全面强化调减：加大低产母猪淘汰，暂缓补栏和新建、扩建猪场。</td></tr></table>
<p class="note">原文见上面三个链接的第三部分（2026 年版为第二部分）。2021 年版的黄、红区措施由省市县政府督促，2024 年起改为各级农业农村部门。</p></div>
<div class="panel" style="margin-top:16px"><p class="eyebrow">猪粮比 · 低于 5:1 触发收储</p><div id="chart-ratio" class="chart"></div>
<p class="note">2004 年底至 2021 年 3 月取自农业农村部每月《全国畜产品和饲料价格情况》和《农产品供需形势分析月报》原文（集贸口径：活猪价 ÷ 玉米价）；个别月份由次月报告里的“比上月升降几个点”回算，或用当月周报的活猪价 ÷ 玉米价，每行的算法和原文链接见 <a href="data/hog_grain_ratio_2005-2021.csv">CSV</a>。原文缺的月份和与另一份整理对不上的 5 个月，用 <a href="https://maxquantlab.github.io/HogCycleResearch/" target=_blank rel=noopener>MaxQuant 研究台</a>整理的同口径数补；2008 年 4 月至 2009 年 10 月等约 30 个月两边都没有，图上断开。2021 年 4 月起为发改委口径（生猪出场价 ÷ 玉米批发价），两个口径数值相近但不完全相同。预警线按现行预案；早年月报用的盈亏平衡点不同（如 2006 年月报写 5.5:1）。</p></div>
<div class="panel" style="margin-top:16px"><p class="eyebrow">怎么读</p><ol class="steps">
<li>能繁母猪减少，约 10 个月后肥猪供给才减少。所以母猪降了、猪价还在跌，并不矛盾。</li>
<li>猪粮比低于 5:1 时，国家会启动收储，这相当于给低谷价格托个底。它影响低谷有多深，不影响长期平均。</li>
<li>高价通常只维持 5–6 个月，近两轮比以前更短。</li></ol></div></section>"""
    center = """<section id="center"><p class="eyebrow">价格与中枢</p><h1>猪价围着散户完全成本上下摆动</h1>
<p class="lead">蓝线是每月猪价，橙线是当年散户的完全成本（含自家劳动的工钱）。单年偏离很大，但一个完整周期平均下来，价格正好落在橙线上。这就是“长期价格中枢”。</p>
<div class="panel"><div class="btns"><span class="note">价格口径：</span><button type="button" data-real="1">扣除通胀（按最近一年物价）</button><button type="button" data-real="0">当年价</button></div>
<div id="chart-center" class="chart"></div>
<p class="note">二十年里物价涨了约一半，直接比较 2006 年和今天的猪价会失真。默认按国家统计局 CPI（<a href="https://data.worldbank.org/indicator/FP.CPI.TOTL.ZG?locations=CN" target=_blank rel=noopener>世界银行转列</a>，<a href="data/cpi_annual.csv">CSV</a>）把每年价格换算成最近一年的物价。同一年的猪价和成本一起换算，所以“猪价 ÷ 成本”的比值不受影响。红色虚线是估值计算器默认的长期猪价路径，按 2026 年物价表示，不含未来通胀。</p></div>
<div class="grid2" style="margin-top:16px"><div class="panel"><p class="eyebrow">周期平均：猪价 ÷ 散户完全成本</p>
<table><tr><th>时段</th><th>平均猪价</th><th>散户完全成本</th><th>比值</th></tr><tbody id="center-table"></tbody></table>
<p class="note">单位：<span id="center-unit"></span>。</p>
<p class="note">2019–2020 年非洲猪瘟属于极端事件，不计入。2021 年只有 4–12 月数据，2025 年只有 1–8 月。</p></div>
<div class="panel"><p class="eyebrow">历次周期高低点</p><table>
<tr><th>轮次</th><th>低点</th><th>高点月</th><th>高点 ÷ 当年成本</th></tr>
<tr><td>2010–2014</td><td>9.53（2010-04）</td><td>19.68（2011-09）</td><td>1.51</td></tr>
<tr><td>2014–2018</td><td>11.12（2014-04）</td><td>20.45（2016-05）</td><td>1.36</td></tr>
<tr><td>2018–2021 非瘟</td><td>10.57（2018-05）</td><td>37.15（2020-08）</td><td>1.76</td></tr>
<tr><td>2022–2023</td><td>12.76（2022-03）</td><td>26.64（2022-10）</td><td>约 1.71</td></tr>
<tr><td>2023–</td><td>14.35（2023-07）</td><td>20.35（2024-08）</td><td>约 1.37</td></tr></table>
<p class="note">月均价，元/kg，当年价。高于成本 1.2 倍的月份：第三轮 16 个月，近两轮只有 5–6 个月。</p></div></div></section>"""
    calc = f"""<section id="calc-tab"><p class="eyebrow">估值计算器</p><h1>用成本差估一家猪企值多少钱</h1>
<p class="lead">行业参数本站给出默认值；公司参数需要你自己从年报里算，每一项点“怎么算”可以看到文字报告里的方法和依据。默认填的是示例：某头部猪企。</p>
<div class="old"><b>计算器里默认填的，是 2026 年 12 月 7 日的假设。</b>其中卖价折价填的是 0。最新那份按每公斤 0.6 元算，单把这一项改成 0.6，示例的每股价值就从 41.8 元降到约 27 元。<a href="{LATEST}" target=_blank rel=noopener>最新的看这里 ↗</a></div>
<div class="calc-wrap"><form id="calc" class="panel" onsubmit="return false">
<div class="btns"><button type="button" data-preset="example">示例：某头部猪企</button><button type="button" data-preset="blank">清空公司参数</button></div>
<div class="btns"><span class="note">长期猪价路径：</span><button type="button" data-path="slow">慢</button><button type="button" data-path="base">基准</button><button type="button" data-path="fast">快</button></div>
{form}</form><div class="panel" id="out"></div></div>
<p class="note">算法：每公斤赚的钱 m =（长期猪价 − 卖价折价 − 公司成本），锚点之间按直线连接；每年利润 = m × 年出栏公斤数，扣 g × 净资产作再投入，按要求回报折现 80 年再加永续值；再加低谷和高位两段，扣少数股东，除以总股本。与文字报告里的 Python 版本是同一算法。</p></section>"""
    sell = """<section id="sell"><p class="eyebrow">卖点预估</p><h1>什么时候卖：敬请期待</h1>
<p class="lead">本站目前只回答“什么价格买入划算”。周期高点怎么判断、分几档卖，是下一阶段的研究，完成后会放在这里，并同步更新文字报告。</p>
<div class="panel"><p>敬请期待。</p></div></section>"""
    theory = f"""<section id="theory"><p class="eyebrow">理论与结论</p><h1>七条结论，每一条都能点开核对</h1>
<p class="lead">理论：出自哪本书、哪篇论文。数据：原始出处。推理：依赖什么假设、怎么想的、可能错在哪。</p>
<div class="grid3">{''.join(cards)}</div>
<div class="panel note-box"><p class="eyebrow">只谈买点</p><p>这套方法回答的是“什么价格买入划算”。猪价高点时股价往往也在高位，如果在周期高点卖出，收益可能不错，但卖出需要另一套方法，见“<a href=\"#sell\">卖点预估</a>”（研究中）。</p></div></section>"""
    allsrc = "".join(f'<li><span class="t">理论</span>{a(v)}</li>' for v in T.values()) + "".join(f'<li><span class="t">数据</span>{a(v)}</li>' for v in D.values())
    sources = f"""<section id="sources"><p class="eyebrow">数据与来源</p><h1>全部出处，可下载、可复算</h1>
<p class="lead">本站 CSV 的每一行都带官方原表链接。每日更新脚本只拉取公开数据、重算图表，不改结论文字。</p>
<div class="panel"><ul class="src">{allsrc}</ul></div></section>"""
    (DOCS / "index.html").write_text(shell("猪周期估值台", dash + center + calc + sell + theory + sources, spa=True), encoding="utf-8")


if __name__ == "__main__":
    build()
    print("pages ok")
