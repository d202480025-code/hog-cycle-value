"""仅重建报告时需 python3 -m pip install markdown-it-py==3.0.0"""
import shutil
from html import escape
from pathlib import Path
from urllib.parse import quote, unquote

from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'video-series/第一期/报告'
DEST = ROOT / 'docs/report'
REMOTE = 'https://github.com/d202480025-code/hog-cycle-value/blob/main/'


def build():
    DEST.mkdir(exist_ok=True)
    (DEST / '图').mkdir(exist_ok=True)
    source = (SRC / '完整报告.md').read_text(encoding='utf-8')
    source = source.replace('`03_三个Skill/hog-price-model`', '仓库中 `算法/hog-price-model`')
    md = MarkdownIt('commonmark', {'html': False}).enable('table')
    tokens = md.parse(source)
    toc = []
    for i, token in enumerate(tokens):
        if token.type == 'heading_open':
            anchor = f'section-{len(toc)+1}'
            token.attrSet('id', anchor)
            label = escape(tokens[i+1].content)
            toc.append(f'<a class="{token.tag}" href="#{anchor}">{label}</a>')
        for child in token.children or ():
            if child.type == 'image':
                name = unquote(child.attrGet('src'))
                shutil.copyfile(SRC / name, DEST / name)
    body = md.renderer.render(tokens, md.options, {})
    body = body.replace('<table>', '<div class="scroll"><table>').replace('</table>', '</table></div>')
    pdf = []
    for version in ('手机版', '电脑版'):
        path = SRC / f'完整报告_{version}.pdf'
        if not path.is_file():
            raise FileNotFoundError(path.name)
        pdf.append(f'<a href="{REMOTE}{quote(path.relative_to(ROOT).as_posix())}">{version} PDF</a>')
    page = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(tokens[1].content)}</title>
<script src="../theme.js"></script><style>
#theme{{font:inherit;color:inherit;background:none;border:0;cursor:pointer;margin-left:auto}}
[data-theme=dark]{{background:#121d20;color-scheme:dark}}
[data-theme=dark] body{{color:#e2eae9}}
[data-theme=dark] :is(a,summary){{color:#7be2cf}}
[data-theme=dark] :is(details,pre,blockquote,tr:nth-child(even)){{background:#1b2a2e}}
[data-theme=dark] th{{background:#294047}}
[data-theme=dark] :is(th,td,h2,hr){{border-color:#456067}}
@media(max-width:600px){{
nav{{font-size:14px;gap:.6rem!important;align-items:center}}
body{{padding:.8rem!important}}
main .scroll:first-of-type :is(th,td):first-child{{min-width:1.3em;width:1.3em;padding:.4rem .2rem;text-align:center}}
main .scroll:first-of-type :is(th,td):nth-child(2){{min-width:8em}}
main .scroll:first-of-type :is(th,td):nth-child(3){{min-width:6em}}
main .scroll:first-of-type :is(th,td){{padding:.4rem;font-size:14px}}
}}
body{{margin:auto;max-width:56rem;padding:1rem;color:#1d3237;font:17px/1.85 system-ui,sans-serif;overflow-wrap:anywhere}}
a,summary{{color:#096966;text-underline-offset:.2em;cursor:pointer}}
nav{{display:flex;gap:1rem;flex-wrap:wrap}}
details,pre,blockquote{{background:#f2f7f6;padding:.8rem 1rem;margin:1rem 0}}
details a{{display:block}}.h3{{margin-left:1.3rem;font-size:.92em}}
h1,h2,h3{{text-wrap:balance;line-height:1.4;scroll-margin-top:1rem}}h1{{font-size:clamp(1.55rem,4vw,2.2rem)}}
h2{{margin-top:2em;border-bottom:2px solid #aacbc4;padding-bottom:.4em}}
img{{display:block;max-width:100%;margin:auto;height:auto}}
.scroll,pre{{overflow:auto}}table{{border-collapse:collapse;width:100%;font-size:.88em}}
th,td{{padding:.45rem .65rem;border:1px solid #ccdcd9;min-width:4em;vertical-align:top;overflow-wrap:normal}}
th{{background:#dfefeb}}tr:nth-child(even){{background:#f6f9f8}}
pre{{font-size:.9em}}hr{{border:0;border-top:1px solid #ccdcd9}}
</style></head><body>
<nav><a href="../index.html">首页</a>{' '.join(pdf)}<button id="theme">配色</button></nav>
<details id="contents"><summary>目录</summary>{''.join(toc)}</details>
<main>{body}</main><a href="#contents">返回目录 ↑</a></body></html>
"""
    (DEST / 'index.html').write_text(page, encoding='utf-8')


if __name__ == '__main__':
    build()
