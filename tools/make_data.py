"""把 data/ 下的 CSV 合并成网页用的 docs/data.json。只用 Python 标准库。

数据优先级：本项目整理的官方序列（data/*.csv，每行带出处）> MaxQuant 研究台的观测（data/mq_observations.csv，
只用来补本项目序列之后的新月份）。
"""
import csv, json, datetime, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"


def read(name):
    p = DATA / name
    if not p.exists():
        return []
    return list(csv.DictReader(open(p, encoding="utf-8-sig")))


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def mq_series(rows, code):
    out = {}
    for r in rows:
        if r.get("指标代码") == code and num(r.get("值")) is not None:
            out[r["统计期"]] = (num(r["值"]), r.get("原表同比", ""), r.get("来源链接", ""))
    return out


def build():
    mq = read("mq_observations.csv")

    price = {r["month"]: num(r["hog_price_yuan_per_kg"]) for r in read("monthly_hog_price.csv")
             if num(r["hog_price_yuan_per_kg"]) is not None}
    last_own = max(price)
    for k, (v, _, _) in mq_series(mq, "hog").items():
        if k > last_own:
            price[k] = v

    sows = {r["month"]: (num(r["sows_10k_head"]), r["yoy_pct"], r["source_url"]) for r in read("sows.csv")}
    for k, v in mq_series(mq, "sows").items():
        if k not in sows:
            sows[k] = v

    ratio = {}
    for r in read("hog_grain_ratio.csv"):
        v = num(r["ratio_ndrc"]) or num(r["ratio_market"])
        if v is not None:
            ratio[r["month"]] = v
    first_ratio = min(ratio) if ratio else ""
    # 2004–2021：农业农村部月报原文（集贸口径），见 data/hog_grain_ratio_2005-2021.csv；和研究台观测冲突的 5 个月已删，由研究台补
    for r in read("hog_grain_ratio_2005-2021.csv"):
        if r["month"] not in ratio and num(r["ratio_market"]) is not None:
            ratio[r["month"]] = num(r["ratio_market"])
    for k, (v, _, _) in mq_series(mq, "ratio_mara").items():
        if k not in ratio:      # 2021-04 以前和本项目序列之后的月份，用农业农村部集贸口径补
            ratio[k] = v

    # 仔猪：官方集贸月均（data/monthly_piglet_price.csv）为主，MaxQuant 只补之后的新月份；周价只用于看板最新值
    piglet_m = {r["month"]: num(r["piglet_yuan_per_kg"]) for r in read("monthly_piglet_price.csv")
                if num(r["piglet_yuan_per_kg"]) is not None}
    last_pg = max(piglet_m) if piglet_m else ""
    for k, (v, _, _) in mq_series(mq, "piglet").items():
        if k > last_pg:
            piglet_m[k] = v
    piglet_w = {}
    for r in read("mq_weekly.csv"):
        if r.get("指标代码") == "piglet" and num(r.get("数值")) is not None:
            piglet_w[r["采集日/期间末"]] = num(r["数值"])

    # 能繁母猪：2021 年以前的年末/季末数（data/sows_before_2021.csv）接上月度序列
    for r in read("sows_before_2021.csv"):
        if r["month"] not in sows and num(r["sows_10k_head"]) is not None:
            sows[r["month"]] = (num(r["sows_10k_head"]), "", r["source_url"])

    # CPI：把各年价格换算成最近一年的物价水平（最新一年还没有全年 CPI 时，按上一年计）
    cpi = {int(r["year"]): num(r["cpi_yoy_pct"]) for r in read("cpi_annual.csv") if num(r["cpi_yoy_pct"]) is not None}
    idx, base_year = {}, None
    if cpi:
        y0 = min(cpi) - 1
        idx[y0] = 1.0
        for y in sorted(cpi):
            idx[y] = idx[y - 1] * (1 + cpi[y] / 100)
        base_year = max(idx)
        idx = {y: v / idx[base_year] for y, v in idx.items()}

    annual = []
    for r in read("annual_cost_center.csv"):
        annual.append({"year": int(r["year"]), "price": num(r["avg_hog_price"]),
                       "scale": num(r["scale_farm_full_cost"]), "backyard": num(r["backyard_full_cost"]),
                       "months": int(r["months_covered"] or 12)})

    def latest(d):
        k = max(d)
        return k, d[k]

    pk, pv = latest(price)
    sk, (sv, syoy, _) = latest(sows)
    rk, rv = latest(ratio)
    kp = {"price": [pk, pv], "sows": [sk, sv, syoy], "ratio": [rk, rv]}
    if piglet_m:
        gk, gv = latest(piglet_m)
        kp["piglet"] = [gk + " 月均", gv]
        if piglet_w and max(piglet_w)[:7] > gk:
            wk = max(piglet_w)
            kp["piglet"] = [wk + " 周价", piglet_w[wk]]

    out = {
        "updated": datetime.date.today().isoformat(),
        "price": sorted([k, v] for k, v in price.items()),
        "sows": sorted([k, v[0]] for k, v in sows.items() if v[0]),
        "ratio": sorted([k, v] for k, v in ratio.items()),
        "annual": annual,
        "piglet": sorted([k, v] for k, v in piglet_m.items()),
        "ratio_switch": first_ratio,
        "cpi_index": {str(y): round(v, 4) for y, v in idx.items()},
        "cpi_base_year": base_year,
        # 能繁母猪正常保有量与绿/黄区间（农业农村部生猪产能调控方案，三版）
        "sow_regimes": [
            {"from": "2021-09", "to": "2024-02", "normal": 4100, "green": [95, 105], "yellow": [90, 110],
             "src": "https://fgs.moa.gov.cn/flfg/202109/t20210923_6377327.htm"},
            {"from": "2024-03", "to": "2026-04", "normal": 3900, "green": [92, 105], "yellow": [85, 110],
             "src": "https://xmsyj.moa.gov.cn/gzdt/202402/t20240229_6449331.htm"},
            {"from": "2026-05", "to": None, "normal": 3750, "green": [92, 103], "yellow": [88, 106],
             "src": "https://www.agri.cn/zx/hxgg/202605/t20260514_8836581.htm"},
        ],
        "kpi": kp,
    }
    import shutil
    (ROOT / "docs" / "data").mkdir(exist_ok=True)
    for f in DATA.glob("*.csv"):
        shutil.copy(f, ROOT / "docs" / "data" / f.name)
    (ROOT / "docs" / "data.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    (ROOT / "docs" / "data.js").write_text("window.DATA=" + json.dumps(out, ensure_ascii=False) + ";", encoding="utf-8")
    return out


if __name__ == "__main__":
    o = build()
    print("data.json:", o["updated"], "最新猪价", o["kpi"]["price"], "能繁", o["kpi"]["sows"])
