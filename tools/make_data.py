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
    last_ratio = max(ratio) if ratio else ""
    for k, (v, _, _) in mq_series(mq, "ratio_mara").items():
        if k > last_ratio:
            ratio[k] = v

    piglet = mq_series(mq, "piglet")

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
    if piglet:
        gk, (gv, _, _) = latest(piglet)
        kp["piglet"] = [gk, gv]

    out = {
        "updated": datetime.date.today().isoformat(),
        "price": sorted([k, v] for k, v in price.items()),
        "sows": sorted([k, v[0]] for k, v in sows.items() if v[0]),
        "ratio": sorted([k, v] for k, v in ratio.items()),
        "annual": annual,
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
