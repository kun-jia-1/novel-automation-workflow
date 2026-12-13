#!/usr/bin/env python3
"""Generic standard-book PDF builder (A4, HTML -> render_audit -> PDF).

Usage:
  python3 build_book.py --meta META.json --md BOOK.md --out OUTDIR

META.json fields:
  title, subtitle, kicker, accent (dark hex), accent2 (gold hex), bg (light hex),
  disclaimer (HTML string, shown on copyright page and back page),
  about (HTML string for the back page; may be empty),
  slug (output pdf name without extension)

Design: typographic cover, copyright page, auto contents with page numbers,
flowed chapters chunked by estimated height, printable Toolkit appendix
(a normal "## Toolkit" section in the .md), "About this book" back page.
Image lines `![alt](path)` (path relative to the .md file) become captioned
figures: the photo at 120mm wide with caption "alt · 参考图".
No author attribution anywhere; imprint is StarlightSaga.
"""
import argparse, html, json, math, pathlib, re, sys

def inline(t):
    t = html.escape(t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<!\*)\*([^*]+?)\*(?!\*)", r"<em>\1</em>", t)
    return t

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--meta", required=True)
    ap.add_argument("--md", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    meta = json.loads(pathlib.Path(a.meta).read_text())
    src = pathlib.Path(a.md).read_text()
    out = pathlib.Path(a.out)
    (out / ".src").mkdir(parents=True, exist_ok=True)
    (out / ".src" / "validate").mkdir(parents=True, exist_ok=True)

    accent = meta.get("accent", "#2f5233")
    accent2 = meta.get("accent2", "#c9a86a")
    bg = meta.get("bg", "#f7f1e6")
    title = meta["title"]
    subtitle = meta.get("subtitle", "")
    kicker = meta.get("kicker", "STARLIGHTSAGA")
    slug = meta.get("slug", "book")
    disclaimer = meta.get("disclaimer", "")
    about = meta.get("about", "")

    lines = src.splitlines()
    # skip a leading title block up to the first --- (if it looks like one)
    start = 0
    for j, ln in enumerate(lines[:20]):
        if ln.strip() == "---":
            start = j + 1
            break
    if start:
        lines = lines[start:]
    # drop a leading "# Title" line if present
    while lines and lines[0].startswith("# "):
        lines = lines[1:]

    blocks = []  # (html, height_mm, kind, label)
    para, lst, quote = [], [], []
    def flush():
        nonlocal para, lst, quote
        if para:
            t = " ".join(para); para = []
            blocks.append((f"<p>{inline(t)}</p>", math.ceil(len(t)/92)*6.7+4, "p", ""))
        if lst:
            items = "".join(f"<li>{inline(x)}</li>" for x in lst)
            h = sum(math.ceil(len(x)/88)*6.7+2 for x in lst) + 4; lst = []
            blocks.append((f"<ul>{items}</ul>", h, "ul", ""))
        if quote:
            t = " ".join(quote); quote = []
            blocks.append((f'<div class="note">{inline(t)}</div>', math.ceil(len(t)/70)*6.4+14, "note", ""))
    for ln in lines:
        s = ln.strip()
        if s == "---":
            flush(); continue
        m = re.match(r"^!\[(.*?)\]\((.*?)\)\s*$", s)
        if m:
            flush()
            alt, src = m.group(1), m.group(2)
            if not src.startswith(("http://", "https://", "file://", "/")):
                src = (pathlib.Path(a.md).parent / src).resolve().as_uri()
            blocks.append((f'<figure class="fig"><img src="{html.escape(src, quote=True)}" alt="{html.escape(alt)}"><figcaption>{inline(alt)} · 参考图</figcaption></figure>', 106, "fig", ""))
            continue
        if s.startswith("# Part") or s.startswith("## Part"):
            flush(); label = re.sub(r"^#+ ", "", s)
            blocks.append((f'<div class="part">{inline(label)}</div>', 30, "part", label))
        elif s.startswith("# "):
            flush(); label = s[2:]
            blocks.append((f"<h2>{inline(label)}</h2>", 18+math.ceil(len(label)/38)*9, "h2", label))
        elif s.startswith("## "):
            flush(); label = s[3:]
            blocks.append((f"<h2>{inline(label)}</h2>", 18+math.ceil(len(label)/38)*9, "h2", label))
        elif s.startswith("### ") or s.startswith("#### "):
            flush(); txt = re.sub(r"^#+ ", "", s)
            blocks.append((f"<h3>{inline(txt)}</h3>", 14, "h3", ""))
        elif s.startswith("> "):
            if para:
                t = " ".join(para); para = []
                blocks.append((f"<p>{inline(t)}</p>", math.ceil(len(t)/92)*6.7+4, "p", ""))
            quote.append(s[2:])
        elif s.startswith("- "):
            if para: flush()
            lst.append(s[2:])
        elif re.match(r"^\d+\. ", s):
            if para: flush()
            lst.append(re.sub(r"^\d+\. ", "", s))
        elif s == "":
            flush()
        elif s.startswith("**") and s.endswith("**") and "\n" not in s and len(s) < 120:
            flush()
            blocks.append((f'<p class="call">{inline(s[2:-2])}</p>', 12, "p", ""))
        else:
            if lst or quote: flush()
            para.append(s)
    flush()
    blocks = [b for b in blocks if b[0].strip()]

    # chunk into pages, budget 248mm; part headings start a new page
    pages, cur, used = [], [], 0
    for b in blocks:
        h = b[1]
        if b[2] == "part" and cur:
            pages.append(cur); cur, used = [], 0
        if used + h > 254 and cur:
            pages.append(cur); cur, used = [], 0
        cur.append(b); used += h
    if cur: pages.append(cur)

    # contents: count rows, split across pages (~26 rows per contents page)
    toc_rows = []
    for b in blocks:
        if b[2] == "part":
            toc_rows.append(("part", b[3]))
        elif b[2] == "h2":
            toc_rows.append(("h2", b[3]))
    toc_pages = max(1, math.ceil(len(toc_rows) / 26))
    body_start = 3 + toc_pages  # cover=1, copyright=2, contents=3..2+toc_pages, body starts next
    chapter_page, p = {}, body_start
    for pg in pages:
        for b in pg:
            if b[2] in ("h2", "part"):
                chapter_page[b[3]] = p
        p += 1
    total_pages = body_start + len(pages)  # back page number = body_start + body pages

    toc_html = []
    for kind, label in toc_rows:
        if kind == "part":
            toc_html.append(f'<div class="toc-part">{inline(label)}</div>')
        else:
            toc_html.append(f'<div class="toc-row"><span>{inline(label)}</span><span>{chapter_page.get(label, "")}</span></div>')
    toc_chunks = [toc_html[i:i+26] for i in range(0, len(toc_html), 26)] or [[]]

    CSS = f"""@page{{size:A4;margin:0}}*{{box-sizing:border-box;print-color-adjust:exact;-webkit-print-color-adjust:exact}}
body{{margin:0;font-family:'Noto Serif',serif;color:#33291f;background:#fff}}
.page{{min-height:297mm;padding:20mm 19mm 18mm;position:relative;page-break-after:always}}
.cover{{background:{accent};text-align:center;padding-top:32mm;color:#f5f0e1;height:297mm}}  /* fixed height (not min-height): WeasyPrint misplaces the absolute imprint with min-height */
.cover .rule{{width:34mm;height:1.2mm;background:{accent2};margin:0 auto 10mm}}
.kicker{{font-family:'Liberation Sans',sans-serif;letter-spacing:.22em;font-size:9pt;color:{accent2};font-weight:700}}
.cover h1{{font-size:42pt;line-height:1.08;margin:8mm 0 5mm;color:#f5f0e1;font-weight:700}}
.cover .sub{{font-size:15pt;line-height:1.5;color:#ddd6c2;margin:0}}
.cover .imprint{{position:absolute;bottom:22mm;left:0;right:0;font-family:'Liberation Sans',sans-serif;letter-spacing:.3em;font-size:10pt;color:{accent2}}}
h2{{font-size:20pt;color:{accent};margin:2mm 0 5mm;line-height:1.25}}
h3{{font-size:13pt;color:{accent2};margin:6mm 0 3mm;font-family:'Liberation Sans',sans-serif}}
p,li{{font-size:11.5pt;line-height:1.65}}
p{{margin:0 0 4mm}}ul{{margin:0 0 4mm;padding-left:6mm}}li{{margin-bottom:2mm}}
.call{{font-family:'Liberation Sans',sans-serif;font-weight:700;color:{accent};font-size:12pt}}
.fig{{margin:3mm 0 4mm;text-align:center;page-break-inside:avoid}}
.fig img{{width:120mm;height:auto}}
.fig figcaption{{font-family:'Liberation Sans',sans-serif;font-size:9.5pt;color:#8a7a63;margin-top:2mm}}
.note{{background:{bg};border-left:3px solid {accent2};padding:5mm 6mm;font-size:11pt;line-height:1.6;margin:5mm 0}}
.part{{font-family:'Liberation Sans',sans-serif;font-size:22pt;font-weight:700;color:{accent2};letter-spacing:.04em;border-bottom:2px solid {accent2};padding-bottom:4mm;margin-bottom:8mm;line-height:1.3}}
.toc-part{{font-family:'Liberation Sans',sans-serif;font-weight:700;color:{accent2};font-size:11pt;letter-spacing:.08em;margin:6mm 0 2mm;text-transform:uppercase}}
.toc-row{{display:flex;justify-content:space-between;font-size:11.5pt;line-height:1.75;border-bottom:1px dotted #d8cbb0}}
.pnum{{position:absolute;bottom:10mm;right:19mm;font-family:'Liberation Sans',sans-serif;font-size:9pt;color:#a99a80}}
.back{{background:{bg}}}.back p{{font-size:12.5pt;line-height:1.75}}"""

    cover = (f'<section class="page cover"><div class="rule"></div>'
             f'<div class="kicker">{html.escape(kicker)}</div>'
             f'<h1>{html.escape(title)}</h1>'
             f'<p class="sub">{html.escape(subtitle)}</p>'
             f'<div class="imprint">STARLIGHTSAGA</div></section>')
    copy_disclaimer = f'<div class="note">{disclaimer}</div>' if disclaimer else ""
    copyright_pg = (f'<section class="page"><h2>Copyright</h2>'
                    f'<p>© 2026 StarlightSaga. All rights reserved.</p>'
                    f'<p>Published by StarlightSaga.</p>'
                    f'<p>No part of this book may be reproduced, stored in a retrieval system, or transmitted in any form or by any means — electronic, mechanical, photocopying, recording, or otherwise — without the prior written permission of the publisher.</p>'
                    f'{copy_disclaimer}<div class="pnum">2</div></section>')
    toc_secs = ""
    for ci, chunk in enumerate(toc_chunks):
        toc_secs += (f'<section class="page"><h2>Contents</h2>{"".join(chunk)}'
                     f'<div class="pnum">{3+ci}</div></section>')
    body = ""
    for n, pg in enumerate(pages, start=body_start):
        body += '<section class="page">' + "".join(b[0] for b in pg) + f'<div class="pnum">{n}</div></section>'
    back_disclaimer = f'<div class="note">{disclaimer}</div>' if disclaimer else ""
    back = (f'<section class="page back"><h2>About this book</h2>{about}'
            f'{back_disclaimer}<div class="pnum">{total_pages}</div></section>')
    doc = (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
           f'<meta name="viewport" content="width=device-width">'
           f'<title>{html.escape(title)}</title><style>{CSS}</style></head>'
           f'<body>{cover}{copyright_pg}{toc_secs}{body}{back}</body></html>')
    (out / ".src" / "index.html").write_text(doc)
    print(f"pages: {total_pages} (body {len(pages)}, toc {toc_pages}) blocks: {len(blocks)}")

if __name__ == "__main__":
    main()
