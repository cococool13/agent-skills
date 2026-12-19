"""Build a standalone HTML page in the Long Read v2 style from light markdown, driven by spec.json.

Usage:  python3 build_html.py input.md output.html [--no-smart] [--keep-numbers] [--fragment] [--local-fonts]

Zero third-party dependencies (stdlib Python only). All fonts, sizes, leading, margins, and colors
are generated dynamically from spec.json. --local-fonts embeds @font-face file:// rules pointing to
skill/fonts/ for deterministic offline PDF rendering.
"""
# /// script
# requires-python = ">=3.9"
# ///
import base64
import colorsys
import html
import os
import re
import sys
from html.parser import HTMLParser

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
import md_parser as bd

SPEC_DATA = bd.load_spec()
FONTS = SPEC_DATA["fonts"]
COLORS = SPEC_DATA["colors"]
PAGE = SPEC_DATA["page"]
STYLES = SPEC_DATA["styles"]
LIST_CFG = SPEC_DATA["list"]
TABLE_CFG = SPEC_DATA["table"]
FOOTER_CFG = SPEC_DATA["footer"]
PAGINATION = SPEC_DATA.get("pagination", {})


def _apply_preset(preset="long-read"):
    global SPEC_DATA, FONTS, COLORS, PAGE, STYLES, LIST_CFG, TABLE_CFG, FOOTER_CFG, PAGINATION
    SPEC_DATA = bd.load_spec(preset=preset)
    FONTS = SPEC_DATA["fonts"]
    COLORS = SPEC_DATA["colors"]
    PAGE = SPEC_DATA["page"]
    STYLES = SPEC_DATA["styles"]
    LIST_CFG = SPEC_DATA["list"]
    TABLE_CFG = SPEC_DATA["table"]
    FOOTER_CFG = SPEC_DATA["footer"]
    PAGINATION = SPEC_DATA.get("pagination", {})


def _font_stack(role):
    f = FONTS[role]
    return f"'{f['family']}',{f['fallback']}"


def _google_font_link():
    qs = "&".join("family=" + FONTS[r]["google_fonts_query"] for r in ("body", "heading", "mono"))
    return f'<link href="https://fonts.googleapis.com/css2?{qs}&display=swap" rel="stylesheet">'


def _local_font_css(inline_base64=False):
    fonts_dir = os.path.join(_HERE, "fonts")
    if not os.path.isdir(fonts_dir):
        return ""
    rules = []
    for role in ("body", "heading", "mono"):
        fam = FONTS[role]["family"]
        slug = re.sub(r"[^a-z0-9]+", "-", fam.lower()).strip("-")
        for key, (w, st) in (("400", (400, "normal")), ("700", (700, "normal")), ("400i", (400, "italic")), ("700i", (700, "italic"))):
            fp = os.path.join(fonts_dir, f"{slug}-{key}.ttf")
            if os.path.isfile(fp):
                if inline_base64:
                    b64 = base64.b64encode(open(fp, "rb").read()).decode("ascii")
                    src = f"url('data:font/ttf;base64,{b64}') format('truetype')"
                else:
                    src = f"url('file://{fp}') format('truetype')"
                rules.append(f"@font-face{{font-family:'{fam}';font-weight:{w};font-style:{st};src:{src};}}")
    return "\n".join(rules)


def _fmt_pt(v):
    return ("%g" % v) + "pt"


def _fmt_in(v):
    return ("%g" % v) + "in"


def build_css(local_fonts=False, self_contained=False, show_footer=True):
    nrm = STYLES["Normal"]
    t = STYLES["Title"]
    h1, h2, h3 = STYLES["Heading 1"], STYLES["Heading 2"], STYLES["Heading 3"]
    qt, cd = STYLES["Quote"], STYLES["Code"]
    m = PAGE["margin_in"]
    pad = TABLE_CFG["cell_pad_pt"]
    ink, grey, hair, acc = "#" + COLORS["ink"], "#" + COLORS["grey"], "#" + COLORS["hairline"], "#" + COLORS["accent"]
    body_stack = _font_stack("body")
    head_stack = _font_stack("heading")
    mono_stack = _font_stack("mono")

    prefix = (_local_font_css(inline_base64=self_contained) + "\n") if (local_fonts or self_contained) else ""
    footer_rule = (
        f";@bottom-right{{content:counter(page);font-family:{head_stack};font-size:{_fmt_pt(FOOTER_CFG['size_pt'])};color:{grey}}}"
        if show_footer else ""
    )
    return prefix + "\n".join([
        f"html,body{{margin:0;background:#{COLORS['background']}}}",
        f".long-read{{font-family:{body_stack};font-size:{_fmt_pt(nrm['size_pt'])};line-height:{nrm['leading']:g};color:{ink};text-align:left;max-width:{_fmt_in(PAGE['column_in'])};margin:0 auto;padding:{_fmt_in(m['top'])} 20px}}",
        f".long-read h1{{font-family:{head_stack};font-weight:{700 if t['bold'] else 400};font-size:{_fmt_pt(t['size_pt'])};line-height:{t['leading']:g};color:#{t['color']};margin-top:0;margin-bottom:{_fmt_pt(t['after_pt'])};break-after:avoid;page-break-after:avoid}}",
        f".long-read h2{{font-family:{head_stack};font-weight:{700 if h1['bold'] else 400};font-size:{_fmt_pt(h1['size_pt'])};line-height:{h1['leading']:g};color:#{h1['color']};margin:{_fmt_pt(h1['before_pt'])} 0 {_fmt_pt(h1['after_pt'])};break-after:avoid;page-break-after:avoid}}",
        f".long-read h3{{font-family:{head_stack};font-weight:{700 if h2['bold'] else 400};font-size:{_fmt_pt(h2['size_pt'])};line-height:{h2['leading']:g};color:#{h2['color']};margin:{_fmt_pt(h2['before_pt'])} 0 {_fmt_pt(h2['after_pt'])};break-after:avoid;page-break-after:avoid}}",
        f".long-read h4{{font-family:{head_stack};font-weight:{700 if h3['bold'] else 400};font-size:{_fmt_pt(h3['size_pt'])};line-height:{h3['leading']:g};color:#{h3['color']};margin:{_fmt_pt(h3['before_pt'])} 0 {_fmt_pt(h3['after_pt'])};break-after:avoid;page-break-after:avoid}}",
        f".long-read p{{margin-top:0;margin-bottom:{_fmt_pt(nrm['after_pt'])};orphans:3;widows:3}}",
        f".long-read ul,.long-read ol{{list-style:none;margin:0 0 {_fmt_pt(LIST_CFG['after_last_pt'])};padding:0}}",
        f".long-read ul li{{position:relative;padding-left:{_fmt_pt(LIST_CFG['bullet_indent_pt'])};margin-bottom:{_fmt_pt(STYLES['List Bullet']['after_pt'])};break-inside:avoid}}",
        f".long-read ul li::before{{content:\"\\2022\";position:absolute;left:{_fmt_pt(LIST_CFG['bullet_indent_pt'] - LIST_CFG['bullet_hanging_pt'])};color:{ink}}}",
        f".long-read ol li{{position:relative;padding-left:{_fmt_pt(LIST_CFG['number_indent_pt'])};margin-bottom:{_fmt_pt(STYLES['List Number']['after_pt'])};counter-increment:step;break-inside:avoid}}",
        f".long-read ol li::before{{content:counter(step) \".\";position:absolute;left:{_fmt_pt(LIST_CFG['number_indent_pt'] - LIST_CFG['number_hanging_pt'])}}}",
        f".long-read blockquote{{margin:{_fmt_pt(qt['before_pt'])} 0 {_fmt_pt(qt['after_pt'])};padding-left:14pt;border-left:1.5pt solid {ink};font-style:italic;break-inside:avoid}}",
        f".long-read pre{{margin:{_fmt_pt(cd['before_pt'])} 0 {_fmt_pt(cd['after_pt'])};padding:2pt 0 2pt 12pt;border-left:1.5pt solid {hair};font-family:{mono_stack};font-size:{_fmt_pt(cd['size_pt'])};line-height:{cd['leading']:g};white-space:pre-wrap;overflow-wrap:anywhere;font-variant-ligatures:none;font-feature-settings:\"liga\" 0,\"calt\" 0;break-inside:avoid}}",
        f".long-read code{{font-family:{mono_stack};font-size:{_fmt_pt(cd['size_pt'])};font-variant-ligatures:none;font-feature-settings:\"liga\" 0,\"calt\" 0}}",
        f".long-read table{{border-collapse:collapse;width:100%;margin:8pt 0 {_fmt_pt(TABLE_CFG['space_after_pt'])};border-top:{_fmt_pt(TABLE_CFG['rules']['outer_pt'])} solid {ink};border-bottom:{_fmt_pt(TABLE_CFG['rules']['outer_pt'])} solid {ink};font-family:{head_stack};font-variant-numeric:tabular-nums}}",
        ".long-read table.keep-together{break-inside:avoid;page-break-inside:avoid}",
        ".long-read thead{display:table-header-group}",
        ".long-read tr{break-inside:avoid;page-break-inside:avoid}",
        f".long-read th{{font-weight:{700 if TABLE_CFG['header_bold'] else 400};font-style:{'italic' if TABLE_CFG['header_italic'] else 'normal'};text-align:left;padding:{_fmt_pt(pad['top'])} {_fmt_pt(pad['right'])} {_fmt_pt(pad['bottom'])} {_fmt_pt(pad['left'])};border-bottom:{_fmt_pt(TABLE_CFG['rules']['inner_pt'])} solid {hair};font-size:{_fmt_pt(TABLE_CFG['size_pt'])};line-height:{TABLE_CFG['header_leading']:g}}}",
        f".long-read td{{padding:{_fmt_pt(pad['top'])} {_fmt_pt(pad['right'])} {_fmt_pt(pad['bottom'])} {_fmt_pt(pad['left'])};vertical-align:top;border-bottom:{_fmt_pt(TABLE_CFG['rules']['inner_pt'])} solid {hair};font-size:{_fmt_pt(TABLE_CFG['size_pt'])};line-height:{TABLE_CFG['body_leading']:g}}}",
        ".long-read tr:last-child td{border-bottom:0}",
        f".long-read td:first-child{{font-weight:{700 if TABLE_CFG['first_col_bold'] else 400}}}",
        ".long-read .num{text-align:right;white-space:nowrap}",
        f".long-read a{{color:{acc};text-decoration:underline;text-decoration-thickness:.5pt;text-underline-offset:2pt}}",
        f"@page{{size:{PAGE['size']};margin:{_fmt_in(m['top'])} {_fmt_in(m['left'])}{footer_rule}}}",
        "@media print{.long-read{max-width:none;padding:0}}",
    ])


FONT_LINK = _google_font_link()
CSS = build_css(local_fonts=False)

SMART = True
def sm(s): return bd.smarten(s) if SMART else s
def esc(s): return html.escape(sm(s), quote=False)


def inline(text):
    out = []
    for part in bd.INLINE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            out.append("<strong>" + inline(part[2:-2]) + "</strong>")
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            out.append("<em>" + inline(part[1:-1]) + "</em>")
        elif part.startswith("`") and part.endswith("`") and len(part) > 2:
            out.append("<code>" + html.escape(part[1:-1], quote=False) + "</code>")
        elif part.startswith("["):
            m = re.match(r"\[([^\]]+)\]\(([^)]+)\)", part)
            out.append('<a href="%s">%s</a>' % (html.escape(m.group(2)), esc(m.group(1))) if m else esc(part))
        elif part.startswith("http"):
            out.append('<a href="%s">%s</a>' % (html.escape(part), html.escape(bd.host_of(part))))
        else:
            out.append("<br>".join(esc(seg) for seg in part.split("\x00")))
    return "".join(out)


def table(rows):
    rows = bd.table_rows(rows)
    head, body = rows[0], rows[1:]
    n = len(head)
    widths = bd.table_widths(rows, total=PAGE["column_in"], font_pt=TABLE_CFG["size_pt"])
    total = sum(widths)
    numeric = {
        c for c in range(n)
        if body and all(bd.is_numeric_cell(r[c]) for r in body if c < len(r) and r[c].strip())
        and any(r[c].strip() for r in body if c < len(r))
    }
    cls = lambda c: ' class="num"' if c in numeric else ""
    keep_cls = ' class="keep-together"' if len(body) <= PAGINATION.get("keep_short_table_together_max_rows", 8) else ""
    out = [
        f"<table{keep_cls}>",
        "<colgroup>" + "".join('<col style="width:%.1f%%">' % (w / total * 100) for w in widths) + "</colgroup>",
        "<thead><tr>" + "".join("<th%s>%s</th>" % (cls(c), inline(head[c])) for c in range(n)) + "</tr></thead>",
        "<tbody>",
    ]
    for r in body:
        out.append("<tr>" + "".join("<td%s>%s</td>" % (cls(c), inline(r[c] if c < len(r) else "")) for c in range(n)) + "</tr>")
    return "\n".join(out + ["</tbody>", "</table>"])


def build(md, out=None, smart=True, keep_numbers=False, fragment=False, local_fonts=False, self_contained=False, preset="long-read", footer="auto"):
    """Returns (html, notes). Writes the page to `out` when given."""
    global SMART
    SMART = smart
    _apply_preset(preset)
    words = len(re.sub(r"[#*|`>\[\]()-]", " ", md).split())
    show_footer = (footer == "on") or (footer == "auto" and words >= FOOTER_CFG["min_words"])
    notes, parts, rows, lst, title = [], [], [], None, ""

    def close():
        nonlocal rows, lst
        if rows:
            parts.append(table(rows))
            rows = []
        if lst:
            parts.append("</%s>" % lst)
            lst = None

    for it in bd.parse(md):
        kind = it[0]
        if kind == "row":
            if lst:
                close()
            rows.append(it[1])
            continue
        if kind in ("bullet", "num"):
            tag = "ul" if kind == "bullet" else "ol"
            if rows or lst != tag:
                close()
                lst = tag
                parts.append("<ul>" if tag == "ul" else '<ol style="counter-reset:step %d">' % (it[2] - 1))
            if kind == "bullet" and it[2] >= 2:
                notes.append("nested list item flattened: " + it[1][:40])
            parts.append("<li>%s</li>" % inline(it[1]))
            continue
        close()
        if kind == "h1":
            title = it[1]
            parts.append("<h1>%s</h1>" % inline(it[1]))
        elif kind in ("h2", "h3", "h4"):
            t = it[1]
            if not keep_numbers and re.match(bd.NUMBERED, t):
                t = re.sub(bd.NUMBERED, "", t)
                notes.append("numbered heading stripped: " + t)
            parts.append("<%s>%s</%s>" % (kind, inline(t), kind))
        elif kind == "quote":
            parts.append("<blockquote>%s</blockquote>" % inline(it[1]))
        elif kind == "code":
            parts.append("<pre><code>%s</code></pre>" % html.escape(it[1], quote=False))
        else:
            parts.append("<p>%s</p>" % inline(it[1]))
    close()
    css_text = build_css(local_fonts=local_fonts, self_contained=self_contained, show_footer=show_footer)
    head_link = "" if (local_fonts or self_contained) else (FONT_LINK + "\n")
    body = head_link + "<style>\n" + css_text + '\n</style>\n<article class="long-read">\n' + "\n".join(parts) + "\n</article>\n"
    page = body if fragment else (
        '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        "<title>%s</title>\n</head>\n<body>\n%s</body>\n</html>\n" % (html.escape(sm(re.sub(r"[*`]", "", title))), body)
    )
    if out:
        open(out, "w", encoding="utf-8").write(page)
    return page, notes


# ---------------------------------------------------------------- reading a page back (for check_doc.py)
BLOCKS = {"h1": "# ", "h2": "## ", "h3": "### ", "h4": "#### ", "h5": "#### ", "h6": "#### "}


class _ToMd(HTMLParser):
    """HTML to the builder's markdown. Text styled bold or italic through a class keeps that as ** or *."""

    def __init__(self, cls_style):
        super().__init__(convert_charrefs=True)
        self.cls_style, self.out, self.buf, self.skip = cls_style, [], [], 0
        self.lists, self.row, self.cell, self.marks, self.findings, self.href = [], None, None, [], [], None
        self.in_pre = False
        self.pre_buf = []

    def emit(self, prefix=""):
        t = re.sub(r"[ \t\r\n]+", " ", "".join(self.buf)).replace(" \x00 ", "\x00").replace("\x00 ", "\x00").replace(" \x00", "\x00").strip()
        self.buf = []
        if t:
            self.out.append(prefix + t.replace("\x00", "  \n") + "\n")

    def wrap(self, tag, attrs):
        c = set((dict(attrs).get("class") or "").split())
        st = (dict(attrs).get("style") or "").lower()
        b = tag in ("strong", "b") or any("bold" in self.cls_style.get(x, ()) for x in c) or bool(re.search(r"font-weight:\s*(bold|[6-9]00)", st))
        i = tag in ("em", "i") or any("italic" in self.cls_style.get(x, ()) for x in c) or "font-style:italic" in st.replace(" ", "")
        if tag in BLOCKS or tag in ("th", "td", "pre", "code"):
            b = i = False
        if tag == "code" and not self.in_pre:
            return "`"
        return ("**" if b else "") + ("*" if i else "")

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "head", "title", "svg", "noscript"):
            self.skip += 1
            return
        if self.skip:
            return
        if tag == "pre":
            if self.cell is None:
                self.emit(self.prefix())
            self.in_pre = True
            self.pre_buf = []
            return
        if self.in_pre:
            return
        if tag == "br":
            self.buf.append(" \x00 ")
            return
        if tag == "hr":
            self.findings.append(("error", "rule", "horizontal rule (<hr>); use space instead"))
            return
        if tag in BLOCKS or tag in ("p", "blockquote", "li", "tr", "table", "ul", "ol", "div", "section", "article"):
            if self.cell is None and tag != "tr":
                self.emit(self.prefix())
        if tag in ("ul", "ol"):
            if self.lists:
                self.findings.append(("error", "nested-bullets", "nested list; one level only"))
            self.lists.append([tag, int(dict(attrs).get("start") or 1)])
        elif tag == "tr":
            self.row = []
        elif tag in ("th", "td"):
            self.cell = len(self.buf)
        elif tag == "a":
            self.href = dict(attrs).get("href") or "#"
            self.buf.append("\x01")
        self.block = tag if tag in BLOCKS or tag in ("p", "li", "blockquote") else getattr(self, "block", "p")
        m = self.wrap(tag, attrs)
        self.marks.append((tag, m))
        self.buf.append(m)

    def prefix(self):
        b = getattr(self, "block", "p")
        if b == "li" and self.lists:
            l = self.lists[-1]
            if l[0] == "ol":
                l[1] += 1
                return "%d. " % (l[1] - 1)
            return "- "
        return BLOCKS.get(b, "> " if b == "blockquote" else "")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "head", "title", "svg", "noscript"):
            self.skip = max(self.skip - 1, 0)
            return
        if self.skip:
            return
        if tag == "pre" and self.in_pre:
            code_txt = "".join(self.pre_buf).strip("\n")
            if code_txt:
                self.out.append("```\n" + code_txt + "\n```\n")
            self.in_pre = False
            self.pre_buf = []
            self.block = "p"
            return
        if self.in_pre or tag in ("br", "hr"):
            return
        for k in range(len(self.marks) - 1, -1, -1):
            if self.marks[k][0] == tag:
                self.buf.append(self.marks[k][1][::-1])
                del self.marks[k:]
                break
        if tag == "a" and self.href is not None:
            k = len(self.buf) - 1 - self.buf[::-1].index("\x01")
            text = "".join(self.buf[k + 1:]).strip()
            self.buf[k:] = ["[%s](%s)" % (text, self.href)] if text else []
            self.href = None
        elif tag in ("th", "td") and self.cell is not None:
            self.row.append(re.sub(r"\s+", " ", "".join(self.buf[self.cell:]).replace("\x00", " ")).strip().replace("|", "\\|"))
            del self.buf[self.cell:]
            self.cell = None
        elif tag == "tr" and self.row is not None:
            self.out.append("| " + " | ".join(self.row) + " |")
            self.row = None
        elif tag == "table":
            self.out.append("")
        elif tag in ("ul", "ol"):
            self.emit(self.prefix())
            if self.lists:
                self.lists.pop()
            self.block = "p"
        elif tag in BLOCKS or tag in ("p", "li", "blockquote", "div", "section", "article"):
            self.emit(self.prefix())
            if tag != "li":
                self.block = "p"

    def handle_data(self, data):
        if self.skip:
            return
        if self.in_pre:
            self.pre_buf.append(data)
        else:
            self.buf.append(data)


def _rules(page):
    """(selector, declarations) for every rule in the page's <style> blocks, media queries flattened."""
    css = re.sub(r"/\*.*?\*/", "", " ".join(re.findall(r"<style[^>]*>(.*?)</style>", page, re.S | re.I)), flags=re.S)
    css = re.sub(r"@font-face\s*\{[^}]*\}", "", css)
    css = re.sub(r"@(media|supports|page|bottom-right)[^{]*\{", "", css)
    return [(s.strip().strip("}").strip(), d) for s, d in re.findall(r"([^{}]+)\{([^{}]*)\}", css)]


def html_to_md(page):
    """Returns (markdown, findings) for a page: its text as the builder's markdown, plus what only the markup shows."""
    cls_style = {}
    for sel, decl in _rules(page):
        d = decl.lower().replace(" ", "")
        for last in [s.strip().split()[-1] for s in sel.split(",") if s.strip()]:
            m = re.fullmatch(r"(\w+)?\.([\w-]+)", last)
            if not m or m.group(1) in ("th", "td", "h1", "h2", "h3", "h4"):
                continue
            if "font-style:italic" in d:
                cls_style.setdefault(m.group(2), set()).add("italic")
            if re.search(r"font-weight:(bold|[6-9]00)", d):
                cls_style.setdefault(m.group(2), set()).add("bold")
    p = _ToMd(cls_style)
    p.feed(page)
    p.emit(p.prefix())
    md, prev = [], ""
    for line in p.out:
        both = lambda rx: re.match(rx, line) and re.match(rx, prev)
        if md and not (both(r"\|") or both(r"- ") or both(r"\d+\. ")):
            md.append("")
        md.append(line.rstrip("\n"))
        prev = line
    return "\n".join(md) + "\n", p.findings


PALETTE = set(SPEC_DATA["allowed_colors"]) - {"AUTO"}
ACCENT_HEX = COLORS["accent"].upper()
NAMED = {
    "white": "FFFFFF", "black": "000000", "red": "FF0000", "blue": "0000FF", "navy": "000080", "yellow": "FFFF00",
    "gold": "FFD700", "orange": "FFA500", "green": "008000", "purple": "800080", "gray": "808080", "grey": "808080",
    "silver": "C0C0C0", "teal": "008080", "pink": "FFC0CB", "indigo": "4B0082",
}
TAILWIND = re.compile(r"\b(?:text|bg|border|from|to|via|ring|decoration)-(?:blue|indigo|violet|purple|sky|cyan|yellow|amber|orange|red|green|emerald|teal|pink|rose|fuchsia|lime)-\d{2,3}\b")


def _colors(value):
    out = []
    for m in re.finditer(r"#([0-9a-f]{8}|[0-9a-f]{6}|[0-9a-f]{3,4})\b|rgba?\(\s*(\d+)[,\s]+(\d+)[,\s]+(\d+)([^)]*)\)|\b([a-z]+)\b", value, re.I):
        if m.group(1):
            h = m.group(1)
            h = "".join(c * 2 for c in h[:3]) if len(h) in (3, 4) else h[:6]
            out.append(h.upper())
        elif m.group(2):
            if re.search(r"[,/]\s*0(\.0+)?\s*$", m.group(5) or ""):
                continue
            out.append("%02X%02X%02X" % tuple(min(int(m.group(k)), 255) for k in (2, 3, 4)))
        elif m.group(6).lower() in NAMED:
            out.append(NAMED[m.group(6).lower()])
    return out


def lint_html(page, allow_fonts=(), allow_colors=()):
    """Style findings for a page, as (severity, rule, message), driven by spec.json."""
    out, fonts, colors, fills, accent, grid, align = [], {}, {}, set(), set(), set(), set()
    spec_fonts = {FONTS[r]["family"].lower() for r in ("body", "heading", "mono")}
    fonts_ok = spec_fonts | {f.lower() for f in allow_fonts}
    colors_ok = PALETTE | {c.upper() for c in allow_colors}
    rules = _rules(page) + [("<%s style>" % t, d) for t, d in re.findall(r"<(\w+)\b[^>]*?\sstyle\s*=\s*[\"']([^\"']*)[\"']", page, re.I)]
    for sel, decl in rules:
        linkish = bool(re.search(r"(^|[\s>,.])a([:.\s,\[]|$)|^<a style>$|link", sel, re.I))
        cell = bool(re.search(r"(^|[\s>,])(td|th)\b|^<(td|th) style>$", sel, re.I))
        for prop, val in re.findall(r"([\w-]+)\s*:\s*([^;]+)", decl):
            prop, v = prop.lower(), val.strip()
            if prop == "font-family" or (prop == "font" and re.search(r"['\",]|serif|sans", v)):
                fam = re.sub(r"^.*?\d(?:px|pt|em|rem|%)(?:/[\d.]+\w*)?\s+", "", v) if prop == "font" else v
                first = fam.split(",")[0].strip().strip("'\"").lower()
                if first and first not in fonts_ok and first not in ("inherit", "initial", "unset"):
                    fonts.setdefault(first, sel)
            if prop in (
                "color", "background", "background-color", "border", "border-top", "border-bottom", "border-left",
                "border-right", "border-color", "outline", "fill", "stroke", "text-decoration",
                "text-decoration-color", "box-shadow", "column-rule",
            ) or prop.startswith("border-"):
                if "gradient" in v:
                    fills.add("gradient in " + sel)
                for c in _colors(v):
                    if prop == "box-shadow":
                        continue
                    if c == ACCENT_HEX and (not linkish or prop.startswith(("background", "border", "fill"))):
                        accent.add(sel)
                    if c not in colors_ok:
                        colors.setdefault(c, sel)
                    if prop.startswith("background") and c != COLORS["background"].upper():
                        fills.add("#%s in %s" % (c, sel))
            if cell and (prop in ("border", "border-left", "border-right", "border-inline", "border-width", "border-style") and not re.match(r"(0|none|hidden)\b", v)):
                grid.add(sel)
            if prop == "text-align" and v.lower() in ("center", "justify"):
                align.add(v.lower())
    if re.search(r"<table[^>]*\sborder\s*=\s*[\"']?[1-9]", page, re.I):
        grid.add("<table border>")
    allowed_label = ", ".join(sorted(FONTS[r]["family"] for r in ("body", "heading", "mono")))
    for f, sel in sorted(fonts.items()):
        out.append(("error", "font", 'font "%s" is not allowed (in %s); only %s' % (f, sel[:50], allowed_label)))
    for c, sel in sorted(colors.items()):
        r, g, b = (int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))
        h, s, v = colorsys.rgb_to_hsv(r, g, b)
        d = h * 360
        hue = None if s < 0.18 or v < 0.12 else "blue" if 195 <= d < 265 else "purple" if 265 <= d < 330 else "yellow/gold" if 38 <= d < 75 else None
        out.append(("error", "color", "#%s (%s) in %s" % (c, hue + " is banned" if hue else "off palette", sel[:50])))
    tw = sorted(set(TAILWIND.findall(page)))
    if tw:
        out.append(("error", "color", "colour utility classes: %s; the palette is ink, grey, hairline and oxblood links" % ", ".join(tw[:6])))
    if fills:
        out.append(("error", "table-fill", "background fills: %s; the style has no fills" % "; ".join(sorted(fills)[:4])))
    if accent:
        out.append(("error", "accent", "oxblood #%s on something that is not a link (%s); the accent is for links only" % (ACCENT_HEX, ", ".join(sorted(accent))[:120])))
    if grid:
        out.append(("error", "table-grid", "table cells with side borders (%s); use hairlines above, below and between rows only" % ", ".join(sorted(grid))[:120]))
    if "center" in align:
        out.append(("warn", "centered", "centred text in the CSS; left-align anything people read"))
    if "justify" in align:
        out.append(("warn", "justified", "justified text in the CSS; the style is left-aligned, never justified"))
    ext = [h for h in re.findall(r"<link[^>]+rel=[\"']?stylesheet[^>]*>", page, re.I) if "fonts.googleapis.com" not in h]
    if ext:
        out.append(("warn", "stylesheet", "%d stylesheet(s) loaded from another file were not checked; inline them or check the rendered page" % len(ext)))
    body_fam = FONTS["body"]["family"]
    if not fonts and not re.search(r"font-family\s*:[^;]*" + re.escape(body_fam), page, re.I):
        out.append(("error", "font", "no %s font-family in the page's CSS" % body_fam))
    return out


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("output")
    ap.add_argument("--no-smart", action="store_true")
    ap.add_argument("--keep-numbers", action="store_true")
    ap.add_argument("--fragment", action="store_true")
    ap.add_argument("--local-fonts", action="store_true")
    ap.add_argument("--self-contained", action="store_true", help="embed base64 TTF fonts directly in CSS for fully offline single-file HTML")
    ap.add_argument("--preset", choices=["long-read", "brief", "spec"], default="long-read")
    ap.add_argument("--footer", choices=["auto", "on", "off"], default="auto")
    a = ap.parse_args()
    for n in build(open(a.input, encoding="utf-8").read(), a.output, not a.no_smart, a.keep_numbers, a.fragment, a.local_fonts, a.self_contained, a.preset, a.footer)[1]:
        print("note:", n, file=sys.stderr)
