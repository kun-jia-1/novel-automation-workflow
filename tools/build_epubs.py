#!/usr/bin/env python3
"""Build EPUB 3 files for the 3 parenting books from their markdown sources.

No pandoc on this VM, so EPUBs are assembled directly with zipfile,
mirroring the structure of the pandoc-built payhip EPUBs (EPUB 3,
nav.xhtml + toc.ncx + cover.xhtml + title page + chapter files).
Covers are the 1600x2560 JPGs in ~/workspace/whop/kdp/covers/.
Output: ~/workspace/whop/kdp/epubs/<slug>.epub
"""
import html, re, uuid, zipfile
from datetime import datetime, timezone
from pathlib import Path

WS = Path("./workspace")
COVERS = WS / "whop/kdp/covers"
OUT = WS / "whop/kdp/epubs"
OUT.mkdir(parents=True, exist_ok=True)

BOOKS = [
    dict(slug="good-habits-from-day-one",
         md=WS / "whop/parenting-books/01-good-habits-from-day-one.md",
         title="Good Habits from Day One",
         subtitle="A Parent's Guide to Sleep, Meals, Toilet Training & Manners (Ages 0\u20133)",
         cover="kdp-good-habits-from-day-one-cover.jpg"),
    dict(slug="your-babys-first-year",
         md=WS / "whop/parenting-books/02-your-babys-first-year.md",
         title="Your Baby's First Year",
         subtitle="A Calm, Practical Survival Guide for New Parents",
         cover="kdp-your-babys-first-year-cover.jpg"),
    dict(slug="raising-good-humans",
         md=WS / "whop/parenting-books/03-raising-good-humans.md",
         title="Raising Good Humans",
         subtitle="A Modern Parenting Playbook",
         cover="kdp-raising-good-humans-cover.jpg"),
]

CSS = """body { font-family: serif; line-height: 1.5; margin: 5%; }
h1 { font-size: 1.5em; text-align: center; line-height: 1.3; margin: 1em 0; }
h2 { font-size: 1.2em; margin: 1.2em 0 0.5em; }
h3 { font-size: 1.05em; margin: 1em 0 0.4em; }
p { margin: 0 0 0.8em; text-align: justify; }
blockquote { margin: 1em 1.5em; font-style: italic; }
ul, ol { margin: 0 0 0.8em 1.2em; }
li { margin-bottom: 0.3em; }
.call { font-weight: bold; text-align: center; }
.title { text-align: center; font-size: 2em; margin-top: 30%; }
.subtitle { text-align: center; font-size: 1.2em; font-style: italic; }
.author { text-align: center; font-size: 1.1em; margin-top: 2em; }
.copy { text-align: center; }
"""

def esc(t):
    return html.escape(t, quote=False)

def inline(t):
    t = esc(t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<!\*)\*([^*]+?)\*(?!\*)", r"<em>\1</em>", t)
    return t

def md_to_blocks(lines):
    """Yield (kind, html) blocks. kind: p, h2, h3, ul, ol, quote, hr, call."""
    para, lst, olst, quote = [], [], [], []
    def flush():
        nonlocal para, lst, olst, quote
        if para:
            yield ("p", "<p>" + inline(" ".join(para)) + "</p>")
            para = []
        if lst:
            yield ("ul", "<ul>" + "".join("<li>" + inline(x) + "</li>" for x in lst) + "</ul>")
            lst = []
        if olst:
            yield ("ol", "<ol>" + "".join("<li>" + inline(x) + "</li>" for x in olst) + "</ol>")
            olst = []
        if quote:
            yield ("quote", "<blockquote>" + inline(" ".join(quote)) + "</blockquote>")
            quote = []
    for ln in lines:
        s = ln.rstrip()
        st = s.strip()
        if not st:
            yield from flush()
            continue
        if st == "---":
            yield from flush()
            yield ("hr", "<hr/>")
            continue
        if st.startswith("## "):
            yield from flush()
            yield ("h2", st[3:].strip())
            continue
        if st.startswith("### "):
            yield from flush()
            yield ("h3", st[4:].strip())
            continue
        if st.startswith("#### "):
            yield from flush()
            yield ("h3", st[5:].strip())
            continue
        if st.startswith("> "):
            if para or lst or olst:
                yield from flush()
            quote.append(re.sub(r"^\*\*(.+?)\*\*$", r"\1", st[2:].strip()))
            continue
        if st.startswith("- "):
            if para or quote:
                yield from flush()
            item = re.sub(r"^\[.\]\s*", "", st[2:].strip())
            lst.append(item)
            continue
        m = re.match(r"^\d+\.\s+(.*)", st)
        if m:
            if para or quote:
                yield from flush()
            olst.append(m.group(1))
            continue
        if st.startswith("**") and st.endswith("**") and len(st) < 160:
            yield from flush()
            yield ("call", "<p class=\"call\">" + inline(st[2:-2]) + "</p>")
            continue
        if lst or olst or quote:
            yield from flush()
        para.append(st)
    yield from flush()

def xhtml_doc(title, body, extra_head=""):
    return ('<?xml version="1.0" encoding="utf-8"?>\n'
            '<!DOCTYPE html>\n<html xmlns="http://www.w3.org/1999/xhtml" '
            'xmlns:epub="http://www.idpf.org/2007/ops" lang="en-US" xml:lang="en-US">\n'
            "<head><meta charset=\"utf-8\"/><title>" + esc(title) + "</title>" + extra_head +
            '<link rel="stylesheet" type="text/css" href="../styles/stylesheet.css"/></head>\n'
            "<body>\n" + body + "\n</body>\n</html>")

def build(book):
    src = book["md"].read_text(encoding="utf-8")
    lines = src.splitlines()
    # drop leading "# Title" + "### subtitle" + first "---"
    start = 0
    for j, ln in enumerate(lines[:10]):
        if ln.strip() == "---":
            start = j + 1
            break
    lines = lines[start:]
    while lines and lines[0].startswith("# "):
        lines = lines[1:]
    words = len(src.split())

    # split into files: front note (before first ##) then one file per ## heading
    files = []  # (nav_title, filename, [(kind, html)])
    cur_title, cur_blocks = None, []
    def close():
        nonlocal cur_title, cur_blocks
        if cur_title is not None and cur_blocks:
            files.append((cur_title, cur_blocks))
        cur_title, cur_blocks = None, []
    for kind, content in md_to_blocks(lines):
        if kind == "h2":
            close()
            cur_title = content
        else:
            if cur_title is None:
                cur_title = "A Note Before You Begin"
            cur_blocks.append((kind, content))
    close()

    uid = str(uuid.uuid4())
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    title, subtitle = book["title"], book["subtitle"]
    cover_name = book["slug"] + "_cover.jpg"

    toc_items = []
    chapter_docs = {}
    for i, (ctitle, blocks) in enumerate(files, start=1):
        fn = f"text/ch{i:03d}.xhtml"
        body = f"<h1>{inline(ctitle)}</h1>\n"
        for kind, content in blocks:
            if kind == "h2":
                body += f"<h2>{inline(content)}</h2>\n"
            elif kind == "h3":
                body += f"<h2>{inline(content)}</h2>\n"
            else:
                body += content + "\n"
        chapter_docs[fn] = xhtml_doc(title, body)
        toc_items.append((ctitle, fn))

    cover_xhtml = xhtml_doc(title, (
        '<div><svg xmlns="http://www.w3.org/2000/svg" height="100%" width="100%" '
        'version="1.1" viewBox="0 0 1600 2560">'
        f'<image width="1600" height="2560" xlink:href="../media/{cover_name}" '
        'xmlns:xlink="http://www.w3.org/1999/xlink"/></svg></div>'),
        extra_head="")
    title_page = xhtml_doc(title, (
        f'<h1 class="title">{esc(title)}</h1>\n'
        f'<p class="subtitle">{esc(subtitle)}</p>\n'
        '<p class="author">StarlightSaga</p>'))
    copyright_page = xhtml_doc(title, (
        "<h1>Copyright</h1>\n"
        "<p class=\"copy\">\u00a9 2026 StarlightSaga. All rights reserved.</p>\n"
        "<p class=\"copy\">Published by StarlightSaga.</p>\n"
        "<p>This book offers general parenting guidance. It is not medical advice. "
        "Always follow the guidance of your child's pediatrician, especially for "
        "feeding, sleep, illness, and development concerns.</p>"))

    nav_items = "".join(
        f'<li><a href="{fn}">{esc(t)}</a></li>' for t, fn in toc_items)
    nav = xhtml_doc(title, (
        f'<nav epub:type="toc" id="toc"><h1>{esc(title)}</h1><ol>'
        f'<li><a href="text/title_page.xhtml">Title Page</a></li>'
        f'<li><a href="text/copyright.xhtml">Copyright</a></li>'
        + nav_items + "</ol></nav>"))
    ncx_points = "".join(
        f'<navPoint id="np{i}" playOrder="{i}"><navLabel><text>{esc(t)}</text></navLabel>'
        f'<content src="{fn}"/></navPoint>'
        for i, (t, fn) in enumerate(
            [("Title Page", "text/title_page.xhtml"),
             ("Copyright", "text/copyright.xhtml")] + toc_items, start=1))
    ncx = ('<?xml version="1.0" encoding="utf-8"?>\n'
           '<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">'
           "<head><meta name=\"dtb:uid\" content=\"urn:uuid:" + uid + "\"/>"
           '<meta name="dtb:depth" content="1"/>'
           '<meta name="dtb:totalPageCount" content="0"/>'
           '<meta name="dtb:maxPageNumber" content="0"/></head>'
           f'<docTitle><text>{esc(title)}</text></docTitle><navMap>{ncx_points}</navMap></ncx>')

    manifest_items, spine_refs = [], []
    manifest_items.append('<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>')
    manifest_items.append('<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>')
    manifest_items.append('<item id="css" href="styles/stylesheet.css" media-type="text/css"/>')
    manifest_items.append('<item id="cover_xhtml" href="text/cover.xhtml" media-type="application/xhtml+xml" properties="svg"/>')
    manifest_items.append('<item id="title_page" href="text/title_page.xhtml" media-type="application/xhtml+xml"/>')
    manifest_items.append('<item id="copyright" href="text/copyright.xhtml" media-type="application/xhtml+xml"/>')
    for i, (t, fn) in enumerate(toc_items, start=1):
        manifest_items.append(f'<item id="ch{i:03d}" href="{fn}" media-type="application/xhtml+xml"/>')
    manifest_items.append(f'<item id="cover_img" href="media/{cover_name}" media-type="image/jpeg" properties="cover-image"/>')
    spine_refs.append('<itemref idref="cover_xhtml"/>')
    spine_refs.append('<itemref idref="title_page"/>')
    spine_refs.append('<itemref idref="copyright"/>')
    spine_refs.append('<itemref idref="nav"/>')
    for i in range(1, len(toc_items) + 1):
        spine_refs.append(f'<itemref idref="ch{i:03d}"/>')
    opf = ('<?xml version="1.0" encoding="utf-8"?>\n'
           '<package version="3.0" xmlns="http://www.idpf.org/2007/opf" unique-identifier="epub-id">\n'
           '  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">\n'
           f'    <dc:identifier id="epub-id">urn:uuid:{uid}</dc:identifier>\n'
           f'    <dc:title>{esc(title)}</dc:title>\n'
           f'    <dc:language>en-US</dc:language>\n'
           f'    <dc:creator>StarlightSaga</dc:creator>\n'
           f'    <dc:date>{now[:10]}</dc:date>\n'
           f'    <meta property="dcterms:modified">{now}</meta>\n'
           '    <meta name="cover" content="cover_img"/>\n'
           '  </metadata>\n  <manifest>\n    ' + "\n    ".join(manifest_items) +
           '\n  </manifest>\n  <spine toc="ncx">\n    ' + "\n    ".join(spine_refs) +
           '\n  </spine>\n</package>')
    container = ('<?xml version="1.0" encoding="utf-8"?>\n'
                 '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
                 '<rootfiles><rootfile full-path="EPUB/content.opf" '
                 'media-type="application/oebps-package+xml"/></rootfiles></container>')
    ibooks = ('<?xml version="1.0" encoding="utf-8"?>\n'
              '<display-options><platform name="*"><option name="specified-fonts">true</option>'
              '</platform></display-options>')

    out = OUT / (book["slug"] + ".epub")
    cover_bytes = (COVERS / book["cover"]).read_bytes()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml", container, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("META-INF/com.apple.ibooks.display-options.xml", ibooks, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("EPUB/content.opf", opf, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("EPUB/toc.ncx", ncx, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("EPUB/nav.xhtml", nav, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("EPUB/text/cover.xhtml", cover_xhtml, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("EPUB/text/title_page.xhtml", title_page, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("EPUB/text/copyright.xhtml", copyright_page, compress_type=zipfile.ZIP_DEFLATED)
        for fn, doc in chapter_docs.items():
            z.writestr("EPUB/" + fn, doc, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("EPUB/styles/stylesheet.css", CSS, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("EPUB/media/" + cover_name, cover_bytes, compress_type=zipfile.ZIP_DEFLATED)
    size = out.stat().st_size
    print(f"OK {book['slug']}: {len(files)} chapters, {words:,} words, "
          f"epub={size:,} B ({size/1048576:.2f} MB)")
    return out, size, len(files), words

if __name__ == "__main__":
    for b in BOOKS:
        build(b)
