"""Render one round of findings to Markdown and to a web page."""
import html, shutil
from pathlib import Path
R = Path(__file__).parents[1]


def render(name, out, title, hero, intro, search, X, FAIL, NOTES, TABLE=None, HEAD=("方向", "理論", "結果", "證據"), CAPTION="所有方向的總表"):
    md = [f"# {title}\n", f"{intro}\n"]
    for i, (f, t, s, w, n, c) in enumerate(X, 1):
        md.append(f"## {i}. {t}\n\n{s}\n\n![{t}](../figures/{f}.png)\n\n- **為什麼在乎：** {w}\n- **樣本：** {n}\n- **最可能的反駁：** {c}\n")
    md.append("## 失敗或沒把握的方向\n"); md += [f"- **{a}：** {b}" for a, b in FAIL]; md.append("\n## 資料和定義\n"); md += [f"- {n}" for n in NOTES]
    if TABLE: md += [f"\n## {CAPTION}\n", "| " + " | ".join(HEAD) + " |", "|---|---|---|---|"] + ["| " + " | ".join(t) + " |" for t in TABLE]
    (R / f"findings/{name}.md").write_text("\n".join(md) + "\n")
    e = html.escape; site = R / out; site.mkdir(exist_ok=True, parents=True)
    for f, *_ in X: shutil.copy(R / f"figures/{f}.png", site / f"{f}.png")
    def item(i, x):
        f, t, s, w, n, c = x
        return f'<section><div class="txt"><h2><span>{i}</span>{e(t)}</h2><p class="lead">{e(s)}</p><dl><dt>為什麼在乎</dt><dd>{e(w)}</dd><dt>樣本</dt><dd>{e(n)}</dd><dt>最可能的反駁</dt><dd>{e(c)}</dd></dl></div><img src="{f}.png" alt="{e(t)}。{e(s)}" loading="lazy"></section>'
    table = "" if not TABLE else f"<div class=all><h2>{CAPTION}</h2><table class=stack><thead><tr>" + "".join(f"<th>{h}" for h in HEAD) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f'<td data-l="{h}">{e(c)}</td>' for h, c in zip(HEAD, t)) + "</tr>" for t in TABLE) + "</tbody></table></div>"
    page = f'''<!DOCTYPE html><html lang="zh-Hant"><head><meta charset="utf-8"><title>{e(title)}</title>
    <meta name="claude:search" content="{e(search)}">
    <meta name="viewport" content="width=device-width,initial-scale=1"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans+TC:wght@400;700;900&display=swap"><style>
    :root{{color-scheme:light dark;--bg:light-dark(#fff,#14181d);--ink:light-dark(#14181d,#f0f1f2);--mute:light-dark(#575c63,#aab0b8);--line:light-dark(#dcdfe3,#333a43);--c:#eb6834}}
    :root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
    *{{box-sizing:border-box;min-width:0}}body{{margin:0;background:var(--bg);color:var(--ink);font:17px/1.7 "Noto Sans TC","PingFang TC",sans-serif;overflow-x:clip}}
    header{{background:#1b4f9c;color:#fff}}header>div,main{{max-width:1180px;margin:auto;padding-inline:max(16px,3vw)}}header>div{{padding-block:56px 44px}}
    h1{{font-size:clamp(32px,5vw,50px);line-height:1.15;font-weight:900;margin:0 0 16px;max-width:18em}}header p{{max-width:42em;margin:0}}
    section{{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,6fr);gap:36px;align-items:center;padding-block:44px;border-bottom:1px solid var(--line)}}
    h2{{font-size:26px;line-height:1.35;margin:0 0 12px;font-weight:900}}h2 span{{color:var(--c);margin-inline-end:.5em}}.lead{{margin:0 0 16px}}
    dl{{margin:0;font-size:15px}}dt{{font-weight:700}}dd{{margin:0 0 10px;color:var(--mute)}}img{{width:100%;height:auto;border-radius:6px;display:block}}
    .end{{padding-block:44px;display:grid;grid-template-columns:minmax(0,3fr) minmax(0,2fr);gap:44px}}ul{{margin:0;padding-inline-start:1.2em}}li{{margin-bottom:10px;font-size:16px}}
    .all{{padding-block:44px;border-bottom:1px solid var(--line)}}table{{width:100%;border-collapse:collapse;font-size:15px;line-height:1.5}}th,td{{text-align:start;vertical-align:top;padding:9px 14px 9px 0;border-bottom:1px solid var(--line)}}th{{color:var(--mute)}}td:first-child{{font-weight:700}}td:last-child{{white-space:nowrap}}
    @media(max-width:600px){{.stack thead{{display:none}}.stack tr{{display:block;padding-block:10px;border-bottom:1px solid var(--line)}}.stack td{{display:block;border:0;padding:2px 0}}.stack td:nth-child(n+2)::before{{content:attr(data-l)"：";color:var(--mute)}}}}
    @media(max-width:820px){{section,.end{{grid-template-columns:minmax(0,1fr);gap:20px}}}}</style></head><body>
    <header><div><h1>{e(hero)}</h1><p>{e(intro)}</p></div></header>
    <main>{"".join(item(i, x) for i, x in enumerate(X, 1))}
    {table}<div class="end"><div><h2>失敗或沒把握的方向</h2><ul>{"".join(f"<li><b>{e(a)}：</b>{e(b)}</li>" for a, b in FAIL)}</ul></div><div><h2>資料和定義</h2><ul>{"".join(f"<li>{e(n)}</li>" for n in NOTES)}</ul></div></div></main></body></html>'''
    (site / "index.html").write_text(page)
