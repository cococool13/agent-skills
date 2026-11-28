"""Build a standalone HTML page in the Long Read style (EB Garamond) from light markdown.

Usage:  python3 build_html.py input.md output.html [--no-smart] [--keep-numbers] [--fragment]

Same input syntax and typography as build_docx.py (it shares that parser). The page is one centred
6 in column on white and prints on Letter with 1.25 in side margins, so Chrome's "Save as PDF" gives
the same page as the .docx. EB Garamond comes from Google Fonts, or from the machine when it is installed.
--fragment writes the <link>, <style> and <article> only, for pasting into a page or an Artifact.

check_doc.py reads .html through html_to_md() and lint_html() below: the first turns a page back into
the markdown the copy rules run on, the second reads the page's CSS for fonts, colours, fills and grids.
"""
# /// script
# requires-python = ">=3.9"
# dependencies = ["python-docx", "lxml"]
# ///
import os, re, sys, html, colorsys
from html.parser import HTMLParser
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_docx as bd   # runs itself under uv when python-docx is missing

FONT_LINK = '<link href="https://fonts.googleapis.com/css2?family=EB+Garamond:ital,wght@0,400;0,700;1,400;1,700&display=swap" rel="stylesheet">'
# The numbers are GUIDE.md section 4. Margins collapse in CSS, so each block states its full gap.
CSS = """
html,body{margin:0;background:#fff}
.long-read{font-family:'EB Garamond',serif;font-size:12.5pt;line-height:1.4;color:#141414;text-align:left;max-width:6in;margin:0 auto;padding:1in 20px}
.long-read h1{font-weight:400;font-size:34pt;line-height:1.1;margin-top:0;margin-bottom:12pt}
.long-read h2{font-weight:700;font-size:20pt;line-height:1.2;margin:28pt 0 8pt}
.long-read h3{font-weight:700;font-size:15pt;line-height:1.2;margin:20pt 0 6pt}
.long-read h4{font-weight:400;font-style:italic;font-size:13pt;line-height:1.2;margin:16pt 0 4pt}
.long-read p{margin-top:0;margin-bottom:10pt}
.long-read ul,.long-read ol{list-style:none;margin:0 0 14pt;padding:0}
.long-read ul li{position:relative;padding-left:20pt;margin-bottom:4pt}
.long-read ul li::before{content:"\\2022";position:absolute;left:5pt;color:#141414}
.long-read ol li{position:relative;padding-left:22pt;margin-bottom:4pt;counter-increment:step}
.long-read ol li::before{content:counter(step) ".";position:absolute;left:6pt}
.long-read blockquote{margin:14pt 0 10pt;padding-left:14pt;border-left:1.5pt solid #141414;font-style:italic}
.long-read table{border-collapse:collapse;width:100%;margin:8pt 0 18pt;border-top:.75pt solid #141414;border-bottom:.75pt solid #141414}
.long-read th{font-weight:400;font-style:italic;text-align:left;padding:7pt 12pt 7pt 0;border-bottom:.5pt solid #D8D8D4;font-size:12pt}
.long-read td{padding:7pt 14pt 7pt 0;vertical-align:top;border-bottom:.5pt solid #D8D8D4;font-size:12pt;line-height:1.35}
.long-read tr:last-child td{border-bottom:0}
.long-read td:first-child{font-weight:700}
.long-read .num{text-align:right}
.long-read a{color:#7B2D26;text-decoration:underline;text-decoration-thickness:.5pt;text-underline-offset:2pt}
@page{size:Letter;margin:1in 1.25in}
@media print{.long-read{max-width:none;padding:0}}
""".strip()

SMART = True
def sm(s): return bd.smarten(s) if SMART else s
def esc(s): return html.escape(sm(s), quote=False)

def inline(text):
    out = []
    for part in bd.INLINE.split(text):
        if not part: continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4: out.append("<strong>" + inline(part[2:-2]) + "</strong>")
        elif part.startswith("*") and part.endswith("*") and len(part) > 2: out.append("<em>" + inline(part[1:-1]) + "</em>")
        elif part.startswith("`"): out.append(esc(part[1:-1]))
        elif part.startswith("["):
            m = re.match(r"\[([^\]]+)\]\(([^)]+)\)", part)
            out.append('<a href="%s">%s</a>' % (html.escape(m.group(2)), esc(m.group(1))) if m else esc(part))
        elif part.startswith("http"): out.append('<a href="%s">%s</a>' % (html.escape(part), html.escape(bd.host_of(part))))
        else: out.append("<br>".join(esc(seg) for seg in part.split("\x00")))
    return "".join(out)

def table(rows):
    rows = bd.table_rows(rows); head, body = rows[0], rows[1:]; n = len(head)
    widths = bd.table_widths(rows); total = sum(widths)
    numeric = {c for c in range(n) if body and all(bd.is_numeric_cell(r[c]) for r in body if c < len(r) and r[c].strip()) and any(r[c].strip() for r in body if c < len(r))}
    cls = lambda c: ' class="num"' if c in numeric else ""
    out = ["<table>", "<colgroup>" + "".join('<col style="width:%.1f%%">' % (w / total * 100) for w in widths) + "</colgroup>",
           "<thead><tr>" + "".join("<th%s>%s</th>" % (cls(c), inline(head[c])) for c in range(n)) + "</tr></thead>", "<tbody>"]
    for r in body: out.append("<tr>" + "".join("<td%s>%s</td>" % (cls(c), inline(r[c] if c < len(r) else "")) for c in range(n)) + "</tr>")
    return "\n".join(out + ["</tbody>", "</table>"])

def build(md, out=None, smart=True, keep_numbers=False, fragment=False):
    """Returns (html, notes). Writes the page to `out` when given."""
    global SMART; SMART = bd.SMART = smart
    notes, parts, rows, lst, title = [], [], [], None, ""
    def close():
        nonlocal rows, lst
        if rows: parts.append(table(rows)); rows = []
        if lst: parts.append("</%s>" % lst); lst = None
    for it in bd.parse(md):
        kind = it[0]
        if kind == "row":
            if lst: close()
            rows.append(it[1]); continue
        if kind in ("bullet", "num"):
            tag = "ul" if kind == "bullet" else "ol"
            if rows or lst != tag:
                close(); lst = tag
                parts.append("<ul>" if tag == "ul" else '<ol style="counter-reset:step %d">' % (it[2] - 1))
            if kind == "bullet" and it[2] >= 2: notes.append("nested list item flattened: " + it[1][:40])
            parts.append("<li>%s</li>" % inline(it[1])); continue
        close()
        if kind == "h1": title = it[1]; parts.append("<h1>%s</h1>" % inline(it[1]))
        elif kind in ("h2", "h3", "h4"):
            t = it[1]
            if not keep_numbers and re.match(bd.NUMBERED, t): t = re.sub(bd.NUMBERED, "", t); notes.append("numbered heading stripped: " + t)
            parts.append("<%s>%s</%s>" % (kind, inline(t), kind))
        elif kind == "quote": parts.append("<blockquote>%s</blockquote>" % inline(it[1]))
        else: parts.append("<p>%s</p>" % inline(it[1]))
    close()
    body = FONT_LINK + "\n<style>\n" + CSS + '\n</style>\n<article class="long-read">\n' + "\n".join(parts) + "\n</article>\n"
    page = body if fragment else ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n'
                                  "<title>%s</title>\n</head>\n<body>\n%s</body>\n</html>\n" % (html.escape(sm(re.sub(r"[*`]", "", title))), body))
    if out: open(out, "w", encoding="utf-8").write(page)
    return page, notes

# ---------------------------------------------------------------- reading a page back (for check_doc.py)
BLOCKS = {"h1": "# ", "h2": "## ", "h3": "### ", "h4": "#### ", "h5": "#### ", "h6": "#### "}
class _ToMd(HTMLParser):
    """HTML to the builder's markdown. Text styled bold or italic through a class keeps that as ** or *."""
    def __init__(self, cls_style):
        super().__init__(convert_charrefs=True)
        self.cls_style, self.out, self.buf, self.skip = cls_style, [], [], 0
        self.lists, self.row, self.cell, self.marks, self.findings, self.href = [], None, None, [], [], None
    def emit(self, prefix=""):
        t = re.sub(r"[ \t\r\n]+", " ", "".join(self.buf)).replace(" \x00 ", "\x00").replace("\x00 ", "\x00").replace(" \x00", "\x00").strip(); self.buf = []
        if t: self.out.append(prefix + t.replace("\x00", "  \n") + "\n")
    def wrap(self, tag, attrs):
        c = set((dict(attrs).get("class") or "").split()); st = (dict(attrs).get("style") or "").lower()
        b = tag in ("strong", "b") or any("bold" in self.cls_style.get(x, ()) for x in c) or bool(re.search(r"font-weight:\s*(bold|[6-9]00)", st))
        i = tag in ("em", "i") or any("italic" in self.cls_style.get(x, ()) for x in c) or "font-style:italic" in st.replace(" ", "")
        if tag in BLOCKS or tag in ("th", "td"): b = i = False   # headings and table cells carry their own weight
        return ("**" if b else "") + ("*" if i else "")
    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "head", "title", "svg", "noscript"): self.skip += 1; return
        if self.skip: return
        if tag == "br": self.buf.append(" \x00 "); return
        if tag == "hr": self.findings.append(("error", "rule", "horizontal rule (<hr>); use space instead")); return
        if tag in BLOCKS or tag in ("p", "blockquote", "li", "tr", "table", "ul", "ol", "div", "section", "article"):
            if self.cell is None and tag != "tr": self.emit(self.prefix())
        if tag in ("ul", "ol"):
            if self.lists: self.findings.append(("error", "nested-bullets", "nested list; one level only"))
            self.lists.append([tag, int(dict(attrs).get("start") or 1)])
        elif tag == "tr": self.row = []
        elif tag in ("th", "td"): self.cell = len(self.buf)
        elif tag == "a": self.href = dict(attrs).get("href") or "#"; self.buf.append("\x01")
        self.block = tag if tag in BLOCKS or tag in ("p", "li", "blockquote") else getattr(self, "block", "p")
        m = self.wrap(tag, attrs); self.marks.append((tag, m)); self.buf.append(m)
    def prefix(self):
        b = getattr(self, "block", "p")
        if b == "li" and self.lists:
            l = self.lists[-1]
            if l[0] == "ol": l[1] += 1; return "%d. " % (l[1] - 1)
            return "- "
        return BLOCKS.get(b, "> " if b == "blockquote" else "")
    def handle_endtag(self, tag):
        if tag in ("script", "style", "head", "title", "svg", "noscript"): self.skip = max(self.skip - 1, 0); return
        if self.skip or tag in ("br", "hr"): return
        for k in range(len(self.marks) - 1, -1, -1):
            if self.marks[k][0] == tag: self.buf.append(self.marks[k][1][::-1]); del self.marks[k:]; break
        if tag == "a" and self.href is not None:
            k = len(self.buf) - 1 - self.buf[::-1].index("\x01"); text = "".join(self.buf[k + 1:]).strip()
            self.buf[k:] = ["[%s](%s)" % (text, self.href)] if text else []; self.href = None
        elif tag in ("th", "td") and self.cell is not None:
            self.row.append(re.sub(r"\s+", " ", "".join(self.buf[self.cell:]).replace("\x00", " ")).strip().replace("|", "\\|")); del self.buf[self.cell:]; self.cell = None
        elif tag == "tr" and self.row is not None:
            self.out.append("| " + " | ".join(self.row) + " |"); self.row = None
        elif tag == "table": self.out.append("")
        elif tag in ("ul", "ol"):
            self.emit(self.prefix())
            if self.lists: self.lists.pop()
            self.block = "p"
        elif tag in BLOCKS or tag in ("p", "li", "blockquote", "div", "section", "article"):
            self.emit(self.prefix())
            if tag != "li": self.block = "p"
    def handle_data(self, data):
        if not self.skip: self.buf.append(data)

def _rules(page):
    """(selector, declarations) for every rule in the page's <style> blocks, media queries flattened."""
    css = re.sub(r"/\*.*?\*/", "", " ".join(re.findall(r"<style[^>]*>(.*?)</style>", page, re.S | re.I)), flags=re.S)
    css = re.sub(r"@(media|supports)[^{]*\{", "", css)
    return [(s.strip().strip("}").strip(), d) for s, d in re.findall(r"([^{}]+)\{([^{}]*)\}", css)]

def html_to_md(page):
    """Returns (markdown, findings) for a page: its text as the builder's markdown, plus what only the markup shows."""
    cls_style = {}
    for sel, decl in _rules(page):
        d = decl.lower().replace(" ", "")
        for last in [s.strip().split()[-1] for s in sel.split(",") if s.strip()]:
            m = re.fullmatch(r"(\w+)?\.([\w-]+)", last)
            if not m or m.group(1) in ("th", "td", "h1", "h2", "h3", "h4"): continue
            if "font-style:italic" in d: cls_style.setdefault(m.group(2), set()).add("italic")
            if re.search(r"font-weight:(bold|[6-9]00)", d): cls_style.setdefault(m.group(2), set()).add("bold")
    p = _ToMd(cls_style); p.feed(page); p.emit(p.prefix())
    md, prev = [], ""
    for line in p.out:      # a blank line between blocks, none between table rows or list items
        both = lambda rx: re.match(rx, line) and re.match(rx, prev)
        if md and not (both(r"\|") or both(r"- ") or both(r"\d+\. ")): md.append("")
        md.append(line.rstrip("\n")); prev = line
    return "\n".join(md) + "\n", p.findings

PALETTE = {"141414", "1A1A1A", "58554F", "7B2D26", "D8D8D4", "FFFFFF", "000000"}
NAMED = {"white": "FFFFFF", "black": "000000", "red": "FF0000", "blue": "0000FF", "navy": "000080", "yellow": "FFFF00", "gold": "FFD700", "orange": "FFA500",
         "green": "008000", "purple": "800080", "gray": "808080", "grey": "808080", "silver": "C0C0C0", "teal": "008080", "pink": "FFC0CB", "indigo": "4B0082"}
TAILWIND = re.compile(r"\b(?:text|bg|border|from|to|via|ring|decoration)-(?:blue|indigo|violet|purple|sky|cyan|yellow|amber|orange|red|green|emerald|teal|pink|rose|fuchsia|lime)-\d{2,3}\b")
def _colors(value):
    out = []
    for m in re.finditer(r"#([0-9a-f]{8}|[0-9a-f]{6}|[0-9a-f]{3,4})\b|rgba?\(\s*(\d+)[,\s]+(\d+)[,\s]+(\d+)([^)]*)\)|\b([a-z]+)\b", value, re.I):
        if m.group(1):
            h = m.group(1); h = "".join(c * 2 for c in h[:3]) if len(h) in (3, 4) else h[:6]; out.append(h.upper())
        elif m.group(2):
            if re.search(r"[,/]\s*0(\.0+)?\s*$", m.group(5) or ""): continue     # fully transparent
            out.append("%02X%02X%02X" % tuple(min(int(m.group(k)), 255) for k in (2, 3, 4)))
        elif m.group(6).lower() in NAMED: out.append(NAMED[m.group(6).lower()])
    return out

def lint_html(page, allow_fonts=(), allow_colors=()):
    """Style findings for a page, as (severity, rule, message). Reads <style> blocks and style attributes;
    a stylesheet loaded from another file is reported as unchecked."""
    out, fonts, colors, fills, accent, grid, align = [], {}, {}, set(), set(), set(), set()
    fonts_ok = {"eb garamond"} | {f.lower() for f in allow_fonts}; colors_ok = PALETTE | {c.upper() for c in allow_colors}
    rules = _rules(page) + [("<%s style>" % t, d) for t, d in re.findall(r"<(\w+)\b[^>]*?\sstyle\s*=\s*[\"']([^\"']*)[\"']", page, re.I)]
    for sel, decl in rules:
        linkish = bool(re.search(r"(^|[\s>,.])a([:.\s,\[]|$)|^<a style>$|link", sel, re.I))
        cell = bool(re.search(r"(^|[\s>,])(td|th)\b|^<(td|th) style>$", sel, re.I))
        for prop, val in re.findall(r"([\w-]+)\s*:\s*([^;]+)", decl):
            prop, v = prop.lower(), val.strip()
            if prop == "font-family" or (prop == "font" and re.search(r"['\",]|serif|sans", v)):
                fam = re.sub(r"^.*?\d(?:px|pt|em|rem|%)(?:/[\d.]+\w*)?\s+", "", v) if prop == "font" else v
                first = fam.split(",")[0].strip().strip("'\"").lower()
                if first and first not in fonts_ok and first not in ("inherit", "initial", "unset"): fonts.setdefault(first, sel)
            if prop in ("color", "background", "background-color", "border", "border-top", "border-bottom", "border-left", "border-right", "border-color",
                        "outline", "fill", "stroke", "text-decoration", "text-decoration-color", "box-shadow", "column-rule") or prop.startswith("border-"):
                if "gradient" in v: fills.add("gradient in " + sel)
                for c in _colors(v):
                    if prop == "box-shadow": continue
                    if c == "7B2D26" and (not linkish or prop.startswith(("background", "border", "fill"))): accent.add(sel)
                    if c not in colors_ok: colors.setdefault(c, sel)
                    if prop.startswith("background") and c != "FFFFFF": fills.add("#%s in %s" % (c, sel))
            if cell and (prop in ("border", "border-left", "border-right", "border-inline", "border-width", "border-style") and not re.match(r"(0|none|hidden)\b", v)): grid.add(sel)
            if prop == "text-align" and v.lower() in ("center", "justify"): align.add(v.lower())
    if re.search(r"<table[^>]*\sborder\s*=\s*[\"']?[1-9]", page, re.I): grid.add("<table border>")
    for f, sel in sorted(fonts.items()): out.append(("error", "font", 'font "%s" is not allowed (in %s); only EB Garamond' % (f, sel[:50])))
    for c, sel in sorted(colors.items()):
        r, g, b = (int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)); h, s, v = colorsys.rgb_to_hsv(r, g, b); d = h * 360
        hue = None if s < 0.18 or v < 0.12 else "blue" if 195 <= d < 265 else "purple" if 265 <= d < 330 else "yellow/gold" if 38 <= d < 75 else None
        out.append(("error", "color", "#%s (%s) in %s" % (c, hue + " is banned" if hue else "off palette", sel[:50])))
    tw = sorted(set(TAILWIND.findall(page)))
    if tw: out.append(("error", "color", "colour utility classes: %s; the palette is ink, grey, hairline and oxblood links" % ", ".join(tw[:6])))
    if fills: out.append(("error", "table-fill", "background fills: %s; the style has no fills" % "; ".join(sorted(fills)[:4])))
    if accent: out.append(("error", "accent", "oxblood #7B2D26 on something that is not a link (%s); the accent is for links only" % ", ".join(sorted(accent))[:120]))
    if grid: out.append(("error", "table-grid", "table cells with side borders (%s); use hairlines above, below and between rows only" % ", ".join(sorted(grid))[:120]))
    if "center" in align: out.append(("warn", "centered", "centred text in the CSS; left-align anything people read"))
    if "justify" in align: out.append(("warn", "justified", "justified text in the CSS; the style is left-aligned, never justified"))
    ext = [h for h in re.findall(r"<link[^>]+rel=[\"']?stylesheet[^>]*>", page, re.I) if "fonts.googleapis.com" not in h]
    if ext: out.append(("warn", "stylesheet", "%d stylesheet(s) loaded from another file were not checked; inline them or check the rendered page" % len(ext)))
    if not fonts and not re.search(r"font-family\s*:[^;]*eb garamond", page, re.I): out.append(("error", "font", "no EB Garamond font-family in the page's CSS"))
    return out

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("input"); ap.add_argument("output")
    ap.add_argument("--no-smart", action="store_true"); ap.add_argument("--keep-numbers", action="store_true"); ap.add_argument("--fragment", action="store_true")
    a = ap.parse_args()
    for n in build(open(a.input, encoding="utf-8").read(), a.output, not a.no_smart, a.keep_numbers, a.fragment)[1]: print("note:", n, file=sys.stderr)
