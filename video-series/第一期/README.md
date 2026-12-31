# 猪周期第一期｜猪价为什么总是暴涨暴跌

[![猪价为什么暴涨暴跌](封面.jpg)](https://www.bilibili.com/video/BV1jv2xzMERL)

看视频：[B站](https://www.bilibili.com/video/BV1jv2xzMERL) ｜ [抖音](https://www.douyin.com/video/7725400252731247891)

这一期用供需、成本和能繁母猪的数据，解释猪价为什么会一轮轮涨跌，并把 2027 年的几种情形算出来。

## 文件

- `报告/完整报告.md`、手机版和电脑版 PDF：完整分析报告，整个系列共用。报告里说的 `05_数据表`，就是这里的 `数据/`。与本期最相关的是第 1–5 章，供需、成本和中枢见第 1–3 章，2027 年逐月结果见第 5 章。第 7–9 章补充需求、猪企现金和扩减产，第 13 章写了哪些结论较弱。
- `数据/`：7 张表格逐工作表转成的 CSV。每张表的列名、单位、性质、来源、网址和日期见对应的 `__列说明.csv`。
- `算法/`：三个可独立运行的 Python 程序和所需 CSV。

## 自己算一遍

电脑有 Python 3.8 或更高版本即可，不需第三方库。在本目录运行：

```bash
python 算法/hog-price-model/scripts/price_model.py --check
python 算法/hog-firm-runway/scripts/runway.py --check
python 算法/muyuan-sell-check/scripts/sell_check.py --check
```

三个检查应分别显示 39 个、206 个和 22 个结果对上。要换数据，按各程序 `--help` 的参数说明操作。

## 链接

NNScholar链接：https://www.nnscholar.com/i/fd2r8mjx
<br>交流群：1138458917

## 说明

数据和报告是研究记录，不构成投资建议。作者持有牧原。2026 年 10–12 月的部分能繁母猪是估算，2027 年猪价是模型情形，不是预告。
