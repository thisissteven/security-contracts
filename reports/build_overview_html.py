# -*- coding: utf-8 -*-
"""Render a project-overview markdown file as a standalone HTML page.

The mermaid diagrams are rendered once, at build time, with headless Chrome,
and the resulting SVG is written into the page. The finished file therefore
has no scripts and no external files: it opens offline, prints, and can be
sent to anyone as it is.

    python build_overview_html.py                    # both overview files
    python build_overview_html.py project-overview.md project-overview.html

Needs mermaid.min.js at build time. By default the script looks for it beside
itself, then in the temporary build folder used for the Chinese PDF. Pass a
path as the third argument to override.
"""

import html
import json
import pathlib
import re
import subprocess
import sys
import tempfile

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
HERE = pathlib.Path(__file__).resolve().parent
MERMAID_CANDIDATES = [
    HERE / "mermaid.min.js",
    pathlib.Path(r"C:\Users\Steven\AppData\Local\Temp\opencode\pdf-zh\mermaid.min.js"),
]

CSS = """
*{box-sizing:border-box}
html{color-scheme:light}
body{
  margin:0;background:#fff;color:#1f2328;
  font:16px/1.7 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;
}
main{max-width:800px;margin:0 auto;padding:56px 28px 80px}
h1{font-size:2rem;line-height:1.25;font-weight:600;margin:0 0 6px}
h2{font-size:1.35rem;line-height:1.3;font-weight:600;margin:42px 0 12px;padding-top:20px;border-top:1px solid #d8dee4}
p{margin:0 0 12px}
ul{margin:0 0 14px;padding-left:1.4em}
li{margin:6px 0}
strong{font-weight:600}
code{font-family:ui-monospace,SFMono-Regular,Consolas,"Liberation Mono",Menlo,monospace;font-size:.86em;
     background:#f6f8fa;border:1px solid #eaeef2;border-radius:3px;padding:0 4px;white-space:nowrap}
.toc{margin:26px 0 6px;padding:12px 18px;border:1px solid #d8dee4;border-radius:6px}
.toc ol{margin:0;columns:2;column-gap:32px;font-size:.9rem;padding-left:1.3em}
.toc li{margin:2px 0}
.toc a{color:#1f2328;text-decoration:none}
.toc a:hover{color:#0969da;text-decoration:underline}
figure{margin:20px 0 24px;padding:18px 14px;border:1px solid #d8dee4;border-radius:6px;background:#fbfcfd}
figure svg{display:block;max-width:100%;height:auto;margin:0 auto}
footer{margin-top:44px;padding-top:16px;border-top:1px solid #d8dee4;color:#57606a;font-size:.82rem}
footer p{margin:0 0 4px}
@media (max-width:720px){
  main{padding:36px 18px 56px}
  .toc ol{columns:1}
}
@media print{
  @page{size:A4;margin:18mm 16mm}
  body{font-size:10.6pt;line-height:1.65}
  main{max-width:none;padding:0}
  h1{font-size:20pt}
  h2{font-size:12.5pt;margin-top:20pt;page-break-after:avoid}
  figure{page-break-inside:avoid;background:none;border-color:#d8dee4}
  figure svg{max-height:232mm}
  code{white-space:normal}
}
"""

ZH_FONT = '"Microsoft YaHei","PingFang SC","Segoe UI",sans-serif'
EN_FONT = '"Segoe UI","Helvetica Neue",Arial,sans-serif'


def inline(text):
    text = html.escape(text, quote=False)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"`(.+?)`", r"<code>\1</code>", text)
    return text


def parse(md, lang):
    """Return (body_html, toc_entries, diagram_count)."""
    lines = md.split("\n")
    out = []
    toc = []
    para = []
    in_list = False
    in_code = False
    buf = []
    lang_tag = ""
    diagrams = 0
    heading_id = 0

    def flush_para():
        nonlocal para
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>")
            para = []

    def close_list():
        nonlocal in_list
        if in_list:
            out.append("</ul>")
            in_list = False

    for line in lines:
        if line.startswith("```"):
            if not in_code:
                flush_para()
                close_list()
                in_code = True
                lang_tag = line[3:].strip()
                buf = []
            else:
                in_code = False
                body = "\n".join(buf)
                if lang_tag == "mermaid":
                    body = body.replace("&", "&amp;")
                    out.append(
                        '<pre class="mermaid" data-fig="%d">%s</pre>' % (diagrams, body)
                    )
                    diagrams += 1
                else:
                    out.append("<pre><code>" + html.escape(body) + "</code></pre>")
            continue

        if in_code:
            buf.append(line)
            continue

        if not line.strip():
            flush_para()
            close_list()
            continue

        if line.startswith("# "):
            flush_para()
            close_list()
            out.append("<h1>" + inline(line[2:].strip()) + "</h1>")
            continue

        if line.startswith("## "):
            flush_para()
            close_list()
            heading_id += 1
            hid = "s%d" % heading_id
            title = line[3:].strip()
            toc.append((hid, title))
            out.append('<h2 id="%s">%s</h2>' % (hid, inline(title)))
            continue

        if line.startswith("- "):
            flush_para()
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append("<li>" + inline(line[2:].strip()) + "</li>")
            continue

        para.append(line.strip())

    flush_para()
    close_list()
    return "\n".join(out), toc, diagrams


def render_diagrams(sources, lang):
    """Render mermaid sources to SVG with headless Chrome. Returns list of SVG."""
    mermaid = next((p for p in MERMAID_CANDIDATES if p.exists()), None)
    if mermaid is None:
        sys.exit("mermaid.min.js not found; pass its path as the third argument")

    font = ZH_FONT if lang == "zh" else EN_FONT
    blocks = "\n".join('<pre class="mermaid">%s</pre>' % s for s in sources)
    page = """<!doctype html><html><head><meta charset="utf-8">
<script>%s</script>
<script>mermaid.initialize({startOnLoad:true,theme:"neutral",securityLevel:"loose",
  themeVariables:{fontFamily:%s,fontSize:"15px"},
  flowchart:{htmlLabels:false,useMaxWidth:true}});</script>
</head><body>%s</body></html>""" % (
        mermaid.read_text(encoding="utf-8"),
        json.dumps(font),
        blocks,
    )

    with tempfile.TemporaryDirectory() as tmp:
        src = pathlib.Path(tmp) / "diagrams.html"
        dump = pathlib.Path(tmp) / "dom.html"
        src.write_text(page, encoding="utf-8")
        with open(dump, "wb") as fh:
            subprocess.run(
                [
                    CHROME,
                    "--headless=new",
                    "--disable-gpu",
                    "--no-first-run",
                    "--hide-scrollbars",
                    "--virtual-time-budget=8000",
                    "--dump-dom",
                    src.as_uri(),
                ],
                stdout=fh,
                stderr=subprocess.DEVNULL,
                check=True,
            )
        dom = dump.read_text(encoding="utf-8", errors="replace")

    # The inlined mermaid source can contain the string "<svg"; drop scripts
    # before looking for the rendered diagrams.
    dom = re.sub(r"<script\b[^>]*>.*?</script>", "", dom, flags=re.S)

    svgs = re.findall(r"(<svg[^>]*>.*?</svg>)", dom, re.S)
    if len(svgs) != len(sources):
        sys.exit("expected %d rendered diagrams, found %d" % (len(sources), len(svgs)))

    cleaned = []
    for svg in svgs:
        # mermaid adds an invisible accessibility rect; it is noise here.
        svg = re.sub(r'<rect[^>]*width="0"[^>]*height="0"[^>]*/?>', "", svg)
        svg = svg.replace('aria-roledescription="flowchart-v2"', "")
        cleaned.append(svg)
    return cleaned


def namespace_svg(svg, i):
    """Give one diagram's internal ids a per-diagram prefix.

    Each rendered diagram carries its own <defs> and edge ids; without this,
    three diagrams on one page would produce duplicate ids.
    """
    ids = sorted(set(re.findall(r'id="([^"]+)"', svg)), key=len, reverse=True)

    def fix_style(m):
        css = m.group(1)
        for old in ids:
            css = re.sub(
                r"(?<![\w-])#%s(?![\w-])" % re.escape(old),
                "#f%d-%s" % (i, old),
                css,
            )
        return "<style>" + css + "</style>"

    svg = re.sub(r"<style>(.*?)</style>", fix_style, svg, flags=re.S)
    for old in ids:
        new = "f%d-%s" % (i, old)
        svg = svg.replace('id="%s"' % old, 'id="%s"' % new)
        svg = svg.replace("url(#%s)" % old, "url(#%s)" % new)
        svg = svg.replace('href="#%s"' % old, 'href="#%s"' % new)
    return svg


def build(src, dst, lang):
    md = src.read_text(encoding="utf-8")
    body, toc, count = parse(md, lang)

    sources = re.findall(
        r'<pre class="mermaid" data-fig="\d+">(.*?)</pre>', body, re.S
    )
    svgs = render_diagrams(sources, lang) if sources else []

    def swap(m):
        i = int(m.group(1))
        return '<figure class="diagram">%s</figure>' % namespace_svg(svgs[i], i)

    body = re.sub(r'<pre class="mermaid" data-fig="(\d+)">.*?</pre>', swap, body, flags=re.S)

    toc_html = "\n".join(
        '    <li><a href="#%s">%s</a></li>' % (hid, html.escape(title)) for hid, title in toc
    )
    kind = "项目概览" if lang == "zh" else "Project overview"
    lang_attr = "zh-CN" if lang == "zh" else "en"
    font = ZH_FONT if lang == "zh" else EN_FONT
    title = "项目概览" if lang == "zh" else "Project overview"

    page = """<!doctype html>
<html lang="%s">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s</title>
<style>%s
body{font-family:%s}
</style>
</head>
<body>
<main>

%s

<nav class="toc" aria-label="%s">
  <ol>
%s
  </ol>
</nav>

%s

<footer>
  <p>%s</p>
</footer>

</main>
</body>
</html>
""" % (
        lang_attr,
        title,
        CSS,
        font,
        re.search(r"<h1>.*?</h1>", body).group(0),
        "目录" if lang == "zh" else "Contents",
        toc_html,
        body[body.index("</h1>") + 5:].strip(),
        "这是项目概览的网页版本，由 "
        "<code>project-overview.zh.md</code> 生成。"
        if lang == "zh"
        else "Web version of the project overview, generated from "
        "<code>project-overview.md</code>.",
    )
    dst.write_text(page, encoding="utf-8")
    print("wrote %s (%d bytes, %d diagrams)" % (dst.name, len(page.encode("utf-8")), count))


if __name__ == "__main__":
    if len(sys.argv) >= 3:
        args = [(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]))]
    else:
        args = [
            (HERE / "project-overview.md", HERE / "project-overview.html"),
            (HERE / "project-overview.zh.md", HERE / "project-overview.zh.html"),
        ]
    for src, dst in args:
        build(src, dst, "zh" if ".zh" in src.name else "en")
