# 猪周期估值台

> **最新的资料在这里：[六期猪周期视频的数据、算法和分析报告](video-series/)**（2026 年 12 月 30 日）
>
> 下面的网站和文字报告，是 2026 年 12 月 7 日的早期版本，后来重新算过，结论有变化。[差在哪里](video-series/README.md#和仓库里早先那份有什么不同)。旧内容没有删。网站上的数据图表每天还在更新。

用“成本差”给猪企估值的开源研究。

网站：https://d202480025-code.github.io/hog-cycle-value/


- **网站**（`docs/`）：周期看板、价格与中枢图、估值计算器、七条结论的理论与推理。
- **文字报告**（[REPORT.md](REPORT.md)）：方法、每个参数怎么算、依据是什么、可能错在哪。

## 本地使用

直接用浏览器打开 `docs/index.html`。要复算，运行 `python3 tools/value.py`。

## 每日更新

`tools/update.py` 只用 Python 标准库：拉取公开数据 → 运行 `tools/make_data.py` 重建 `docs/data.json` → 有变化就提交并推送。不调用大模型。

```
20 7 * * * cd ~/hog-cycle-value && /usr/bin/python3 tools/update.py >> ~/hog-cycle-value-update.log 2>&1
```

修改结论文字：编辑 `tools/build_pages.py`，再运行 `python3 tools/build_pages.py`。

研究记录，不构成投资建议。
