"""Build a .docx in the Long Read style (EB Garamond) from light markdown.

Usage:  python3 build_docx.py input.md output.docx [--no-smart] [--footer auto|on|off] [--keep-numbers]

Input syntax (blank lines separate paragraphs; a single newline joins lines unless the line ends with two spaces):
  # Title                      one per document, first line
  ## Heading                   Heading 1
  ### Subheading               Heading 2 (use sparingly)
  #### Minor heading           Heading 3 (italic)
  - item  or  * item           bullet list, one level (nested items are flattened)
  1. item                      numbered list; the first number is kept, so "4." continues a list
  > quoted sentence            quote paragraph with a thin left rule
  | a | b |  rows              table; first row is the header; the separator row is optional
  [text](https://url)          oxblood underlined link; a bare URL becomes a link whose text is its domain
  **bold**, *italic*, `code`   inline; code loses its backticks (the style has no monospace)
  ---                          ignored (the style has no rules)

Typography, on by default (--no-smart turns it off): curly quotes and apostrophes, en dash in number
ranges, ellipsis character, non-breaking space between a number and its unit and between a month and a day.
Numbered headings ("1. Overview") lose their number; fix any "see section 3" references by hand.
Page: Letter, 1.25 in side margins (about 85 characters a line), 1 in top and bottom. A right-aligned page number footer is added when the document is about 1,500 words or more.
Numeric table columns are right-aligned. Named styles (Title, Heading 1-3, Normal, List Bullet, List
Number, Quote) are written into the file, so a Google Docs import keeps them.
"""
# /// script
# requires-python = ">=3.9"
# dependencies = ["python-docx", "lxml"]
# ///
import os, shutil, sys
try:
    import docx, lxml  # noqa: F401
except ModuleNotFoundError:  # no python-docx here: run again under uv, which reads the block above
    _uv = shutil.which("uv")
    if not _uv or os.environ.get("DOC_STYLE_UV"):
        sys.exit("doc-style needs python-docx and lxml: install uv, or run pip install python-docx lxml")
    if not os.path.isfile(sys.argv[0]): sys.exit("doc-style needs python-docx and lxml: run the script file itself, or pip install python-docx lxml")
    os.environ["DOC_STYLE_UV"] = "1"
    os.execv(_uv, [_uv, "run", "--quiet", "--script", os.path.abspath(sys.argv[0])] + sys.argv[1:])
import re, copy
from docx import Document
from docx.shared import Pt, Inches, RGBColor, Emu
from docx.enum.text import WD_LINE_SPACING, WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

FONT = "EB Garamond"
INK, GREY, HAIR, ACCENT = "141414", "58554F", "D8D8D4", "7B2D26"
SPEC = {  # name: (size pt, bold, italic, color, gap above pt, space after pt, leading em)
    "Normal":     (12.5, False, False, INK,  0, 10, 1.4),
    "Title":      (34,   False, False, INK,  0, 12, 1.1),
    "Heading 1":  (20,   True,  False, INK, 28,  8, 1.2),
    "Heading 2":  (15,   True,  False, INK, 20,  6, 1.2),
    "Heading 3":  (13,   False, True,  INK, 16,  4, 1.2),
    "List Bullet":(12.5, False, False, INK,  0,  4, 1.4),
    "List Number":(12.5, False, False, INK,  0,  4, 1.4),
    "Quote":      (12.5, False, True,  INK, 14, 10, 1.4),
}
# Word and Docs set line spacing as a multiple of the font's own line height. EB Garamond's is 1.305 em
# (hhea ascent 1007 + descent 298 over 1000 units), so a leading of 1.4 em is a multiple of 1.073.
NATURAL = 1.305
# The mockup is CSS, where the gap between two blocks is the larger of their two margins. Word and
# LibreOffice do the same with space-after and space-before, but Google Docs adds them. build() therefore
# keeps every gap on one side: under a block with a gap above it, the block before gets 0 pt after.
LIST_END, TABLE_AFTER, CELL_LEADING = 14, 18, 1.35
def mult(leading_em): return round(leading_em / NATURAL, 3)

def set_fonts(rpr, name=FONT):
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts"); rpr.insert(0, rf)
    for a in list(rf.attrib): del rf.attrib[a]
    for a in ("ascii", "hAnsi", "cs", "eastAsia"): rf.set(qn("w:" + a), name)

def style_it(doc, name):
    size, bold, italic, color, gap, after, leading = SPEC[name]
    st = doc.styles[name]
    st.font.size = Pt(size); st.font.bold = bold; st.font.italic = italic
    st.font.color.rgb = RGBColor.from_string(color)
    set_fonts(st.element.get_or_add_rPr())
    pf = st.paragraph_format
    pf.space_before, pf.space_after = Pt(gap), Pt(after)
    pf.line_spacing = mult(leading)
    pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    pf.keep_with_next = name.startswith(("Heading", "Title"))
    ppr = st.element.get_or_add_pPr()
    for b in ppr.findall(qn("w:pBdr")) + ppr.findall(qn("w:contextualSpacing")): ppr.remove(b)   # no rules; keep the 4 pt between list items
    rpr = st.element.get_or_add_rPr()
    for tag in ("w:spacing", "w:kern", "w:szCs"):          # the template tracks its Title out by 0.25 pt and kerns it only from 14 pt
        for e in rpr.findall(qn(tag)): rpr.remove(e)
    pf.alignment = 0

def setup(doc):
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.5), Inches(11)
    for m in ("left_margin", "right_margin"): setattr(sec, m, Inches(1.25))
    for m in ("top_margin", "bottom_margin"): setattr(sec, m, Inches(1))
    # document defaults: no Arial/Calibri fallback
    dd = doc.styles.element.find(qn("w:docDefaults"))
    rpr = dd.find(qn("w:rPrDefault")).find(qn("w:rPr")); set_fonts(rpr)
    # pair kerning at every size, as a browser sets the mockup; without it Word and LibreOffice set lines about 1.5 percent wider
    kern = OxmlElement("w:kern"); kern.set(qn("w:val"), "1")
    later = [e for e in rpr if e.tag in {qn("w:" + t) for t in ("position", "sz", "szCs", "highlight", "u", "effect", "vertAlign", "lang")}]
    later[0].addprevious(kern) if later else rpr.append(kern)
    for n in SPEC: style_it(doc, n)
    for n in ("Title", "Heading 1", "Heading 2", "Heading 3"):
        st = doc.styles[n]; st.base_style = doc.styles["Normal"]
    # list indent
    for ln, left, hang in (("List Bullet", 20, 15), ("List Number", 22, 16)):
        lb = doc.styles[ln].paragraph_format
        lb.left_indent, lb.first_line_indent = Pt(left), Pt(-hang)
    # bullets: a round bullet in EB Garamond at 5 pt, text at 20 pt (the template's bullet is a Symbol glyph)
    num = _numbering(doc)
    for lvl in num.iter(qn("w:lvl")):
        for ps in lvl.findall(qn("w:pStyle")):
            if ps.get(qn("w:val")) == "ListBullet": lvl.remove(ps)
    ab = _abstract(num, 91, "bullet", "\u2022", 400, 300); ps = OxmlElement("w:pStyle"); ps.set(qn("w:val"), "ListBullet")
    ab.find(qn("w:lvl")).find(qn("w:start")).addnext(ps)
    doc.styles["List Bullet"].element.pPr.find(qn("w:numPr")).find(qn("w:numId")).set(qn("w:val"), str(_new_num(num, 91)))
    # Quote: left rule only, no fill
    q = doc.styles["Quote"]; q.paragraph_format.left_indent = Pt(14)
    ppr = q.element.get_or_add_pPr(); bd = OxmlElement("w:pBdr"); l = OxmlElement("w:left")
    for k, v in (("val", "single"), ("sz", "12"), ("space", "10"), ("color", INK)): l.set(qn("w:" + k), v)
    bd.append(l); ppr.append(bd)

def add_link(par, text, url):
    rid = par.part.relate_to(url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink", is_external=True)
    h = OxmlElement("w:hyperlink"); h.set(qn("r:id"), rid)
    r = OxmlElement("w:r"); rpr = OxmlElement("w:rPr")
    set_fonts(rpr)
    c = OxmlElement("w:color"); c.set(qn("w:val"), ACCENT); rpr.append(c)
    u = OxmlElement("w:u"); u.set(qn("w:val"), "single"); rpr.append(u)
    r.append(rpr); t = OxmlElement("w:t"); t.text = text; t.set(qn("xml:space"), "preserve"); r.append(t)
    h.append(r); par._p.append(h)

def border(el, side, val, sz=0, color="auto"):
    b = OxmlElement("w:" + side); b.set(qn("w:val"), val); b.set(qn("w:sz"), str(sz)); b.set(qn("w:space"), "0"); b.set(qn("w:color"), color); el.append(b)


# ---------------------------------------------------------------- typography
NBSP = "\u00a0"
UNITS = r"AM|PM|am|pm|a\.m\.|p\.m\.|GB|MB|KB|TB|kg|km|mi|ft|lb|oz|min|mins|hr|hrs|sec|ms|px|pt|mph|seats|people|guests|days|weeks|months|years|hours|minutes|percent"
MONTHS = r"Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec|January|February|March|April|June|July|August|September|October|November|December"
PROTECT = re.compile(r"(https?://\S+|\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b|\b[\w-]+(?:\.[\w-]+)*\.(?:com|org|edu|net|io|ai|app|gov|ngo)(?:/\S*)?\b)")

def smarten(s):
    parts = PROTECT.split(s)
    for i in range(0, len(parts), 2):          # even parts are ordinary text
        t = parts[i]
        t = t.replace("...", "\u2026")
        t = re.sub(r"(?<![\d-])(\d{1,4})-(\d{1,4})(?![\d-])", "\\1\u2013\\2", t)
        t = re.sub(r'(^|[\s(\[{\u2014\u2013-])"', "\\1\u201c", t); t = t.replace('"', "\u201d")
        t = re.sub(r"(^|[\s(\[{\u2014\u2013-])'(?=\w)", "\\1\u2018", t); t = t.replace("'", "\u2019")
        t = re.sub(r"(\d) (%s)\b" % UNITS, "\\1" + NBSP + "\\2", t)
        t = re.sub(r"\b(%s)\.? (\d)" % MONTHS, lambda m: m.group(0).replace(" ", NBSP), t)
        t = re.sub(r"\b(Week|Section|Step|Table|Figure|No\.|Version|v) (\d)", lambda m: m.group(1) + NBSP + m.group(2), t)
        parts[i] = t
    return "".join(parts)

SMART = True
LINKIFY = True    # a bare URL becomes a link labelled with its domain; check_doc.py turns this off to see the page as written
def sm(s): return smarten(s) if SMART else s

# ---------------------------------------------------------------- inline
INLINE = re.compile(r"(\*\*[^*]+\*\*|(?<![\w*])\*[^*\s][^*]*\*(?![\w*])|`[^`]+`|\[[^\]]+\]\([^)]+\)|https?://[^\s)\x00]+)")

def host_of(url):
    m = re.match(r"https?://(?:www\.)?([^/?#]+)", url); return m.group(1) if m else url

def add_inline(p, text, base_bold=False, base_italic=False):
    for part in INLINE.split(text):
        if not part: continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            add_inline(p, part[2:-2], True, base_italic)
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            add_inline(p, part[1:-1], base_bold, True)
        elif part.startswith("`"):
            r = p.add_run(sm(part[1:-1])); r.bold = base_bold or None; r.italic = base_italic or None
        elif part.startswith("["):
            m = re.match(r"\[([^\]]+)\]\(([^)]+)\)", part)
            if m: add_link(p, sm(m.group(1)), m.group(2))
            else: p.add_run(sm(part))
        elif part.startswith("http") and LINKIFY:
            add_link(p, host_of(part), part)
        else:
            segs = part.split("\x00")
            for k, seg in enumerate(segs):
                if k: p.add_run().add_break()
                r = p.add_run(sm(seg)); r.bold = base_bold or None; r.italic = base_italic or None

def para(doc, text, style="Normal"):
    p = doc.add_paragraph(style=style); add_inline(p, text); return p

# ---------------------------------------------------------------- numbering
def _numbering(doc): return doc.part.numbering_part.element

def _abstract(num, ab_id, fmt, text, left, hanging):
    """The one-level abstractNum with this id, made on first use. Indents are in twentieths of a point."""
    for a in num.findall(qn("w:abstractNum")):
        if a.get(qn("w:abstractNumId")) == str(ab_id): return a
    ab = OxmlElement("w:abstractNum"); ab.set(qn("w:abstractNumId"), str(ab_id))
    ml = OxmlElement("w:multiLevelType"); ml.set(qn("w:val"), "singleLevel"); ab.append(ml)
    lvl = OxmlElement("w:lvl"); lvl.set(qn("w:ilvl"), "0")
    for tag, val in (("start", "1"), ("numFmt", fmt), ("lvlText", text), ("lvlJc", "left")):
        e = OxmlElement("w:" + tag); e.set(qn("w:val"), val); lvl.append(e)
    ppr = OxmlElement("w:pPr"); ind = OxmlElement("w:ind"); ind.set(qn("w:left"), str(left)); ind.set(qn("w:hanging"), str(hanging)); ppr.append(ind); lvl.append(ppr)
    rpr = OxmlElement("w:rPr"); set_fonts(rpr); c = OxmlElement("w:color"); c.set(qn("w:val"), INK); rpr.append(c); lvl.append(rpr)
    ab.append(lvl)
    first_num = num.find(qn("w:num"))
    if first_num is not None: first_num.addprevious(ab)
    else: num.append(ab)
    return ab

def _new_num(num, ab_id, start=None):
    nid = max([int(n.get(qn("w:numId"))) for n in num.findall(qn("w:num"))] or [0]) + 1
    n = OxmlElement("w:num"); n.set(qn("w:numId"), str(nid))
    a = OxmlElement("w:abstractNumId"); a.set(qn("w:val"), str(ab_id)); n.append(a)
    if start is not None:
        ov = OxmlElement("w:lvlOverride"); ov.set(qn("w:ilvl"), "0")
        so = OxmlElement("w:startOverride"); so.set(qn("w:val"), str(start)); ov.append(so); n.append(ov)
    num.append(n); return nid

def numbered_list_id(doc, start):
    """A fresh w:num that starts at `start`, on a decimal abstractNum with a hanging indent."""
    num = _numbering(doc); _abstract(num, 90, "decimal", "%1.", 440, 320)
    return _new_num(num, 90, start)

def set_num(p, nid):
    ppr = p._p.get_or_add_pPr(); np_ = OxmlElement("w:numPr")
    il = OxmlElement("w:ilvl"); il.set(qn("w:val"), "0"); ni = OxmlElement("w:numId"); ni.set(qn("w:val"), str(nid))
    np_.append(il); np_.append(ni); ppr.append(np_)

# ---------------------------------------------------------------- footer
def page_footer(doc):
    sec = doc.sections[0]; fp = sec.footer.paragraphs[0]; fp.style = doc.styles["Normal"]
    fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT; fp.paragraph_format.space_after = Pt(0)
    def fld(kind, text=None):
        r = fp.add_run(); r.font.size = Pt(10); r.font.color.rgb = RGBColor.from_string(GREY)
        if kind in ("begin", "end"):
            e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), kind); r._r.append(e)
        else:
            e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = text; r._r.append(e)
    fld("begin"); fld("instr", " PAGE ");
    sep = fp.add_run(); sep.font.size = Pt(10)
    e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), "separate"); sep._r.append(e)
    num = fp.add_run("1"); num.font.size = Pt(10); num.font.color.rgb = RGBColor.from_string(GREY)
    fld("end")
    sec.footer_distance = Inches(0.5)

# ---------------------------------------------------------------- tables
NUMERIC = re.compile(r"^[\s$\u20ac\u00a3~\u2248+\u2212-]*[\d.,]+\s*(%|x|[KMB]|k|billion|million|thousand)?\s*$")
def is_numeric_cell(s): return bool(NUMERIC.match(s.strip())) and any(c.isdigit() for c in s)

def add_table(doc, header, rows, widths=(1.4, 5.1)):
    t = doc.add_table(rows=1 + len(rows), cols=len(header))
    t.autofit = False
    tblPr = t._tbl.tblPr
    for x in tblPr.findall(qn("w:tblStyle")): tblPr.remove(x)
    tb = OxmlElement("w:tblBorders")
    border(tb, "top", "single", 6, INK); border(tb, "left", "nil"); border(tb, "bottom", "single", 6, INK)
    border(tb, "right", "nil"); border(tb, "insideH", "single", 4, HAIR); border(tb, "insideV", "nil")
    tblPr.append(tb)
    cm = OxmlElement("w:tblCellMar")
    for side, w in (("top", 140), ("left", 0), ("bottom", 140), ("right", 280)):
        e = OxmlElement("w:" + side); e.set(qn("w:w"), str(w)); e.set(qn("w:type"), "dxa"); cm.append(e)
    tblPr.append(cm)
    numeric_cols = {ci for ci in range(len(header)) if rows and all(is_numeric_cell(r[ci]) for r in rows if ci < len(r) and r[ci].strip()) and any(r[ci].strip() for r in rows if ci < len(r))}
    for ri, row in enumerate([header] + rows):
        for ci in range(len(header)):
            text = row[ci] if ci < len(row) else ""
            cell = t.cell(ri, ci); cell.width = Inches(widths[ci])
            p = cell.paragraphs[0]; p.style = doc.styles["Normal"]
            p.paragraph_format.space_after = Pt(0); p.paragraph_format.line_spacing = mult(SPEC["Normal"][6] if ri == 0 else CELL_LEADING)
            if ri == 0:   # header cells: 12 pt to the right, body cells 14
                mar = OxmlElement("w:tcMar"); e = OxmlElement("w:right"); e.set(qn("w:w"), "240"); e.set(qn("w:type"), "dxa"); mar.append(e); cell._tc.get_or_add_tcPr().append(mar)
            if ci in numeric_cols: p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            add_inline(p, text, base_bold=(ri > 0 and ci == 0), base_italic=(ri == 0))
            for r in p.runs: r.font.size = Pt(12)
    lay = OxmlElement("w:tblLayout"); lay.set(qn("w:type"), "fixed"); tblPr.append(lay)
    for gc, w in zip(t._tbl.tblGrid.findall(qn("w:gridCol")), widths): gc.set(qn("w:w"), str(int(w * 1440)))
    return t

def table_widths(rows):
    n = len(rows[0]); total = 6.0
    if n == 2 and max(len(r[0]) for r in rows) <= 24: return (total * 0.22, total * 0.78)   # label and value: the mockup's 22 percent
    lens = [max(len(re.sub(r"\]\([^)]*\)", "", r[i] if i < len(r) else "")) for r in rows) for i in range(n)]
    w = [max(8, min(l, 90)) ** 0.75 for l in lens]; k = total / sum(w)
    return tuple(x * k for x in w)

NUMBERED = r"^(\d+[.)]|\d+(\.\d+)+[.)]?)\s+(?=\S)"

def split_row(line):
    line = line.strip().strip("|")
    cells = re.split(r"(?<!\\)\|", line)
    return [c.replace("\\|", "|").replace("<br>", " ").replace("<br/>", " ").strip() for c in cells]

# ---------------------------------------------------------------- build
def parse(md):
    """Markdown to a flat list of blocks: ("h1".."h4", text), ("p", text), ("bullet", text, indent),
    ("num", text, n), ("quote", text), ("row", [cells]). build_html.py reads the same list."""
    lines = md.replace("\r\n", "\n").split("\n")
    items, para_buf, in_code = [], [], False
    def flush_para():
        nonlocal para_buf
        if para_buf:
            text = ""
            for k, (t, hard) in enumerate(para_buf):
                text += t + ("" if k == len(para_buf) - 1 else ("\x00" if hard else " "))
            items.append(("p", text)); para_buf = []
    for line in lines:
        s_ = line.strip()
        if s_.startswith("```"): flush_para(); in_code = not in_code; continue
        if in_code:
            if s_: items.append(("quote", s_))
            continue
        if not s_: flush_para(); continue
        if re.fullmatch(r"(-{3,}|\*{3,}|_{3,}|={3,})", s_): flush_para(); continue
        if s_.startswith("|"): flush_para(); items.append(("row", split_row(s_))); continue
        m = re.match(r"^(#{1,4})\s+(.*)$", s_)
        if m: flush_para(); items.append(("h" + str(len(m.group(1))), m.group(2).strip())); continue
        m = re.match(r"^(\s*)([-*+])\s+(?:\[[ xX]\]\s+)?(.*)$", line)
        if m: flush_para(); items.append(("bullet", m.group(3).strip(), len(m.group(1)))); continue
        m = re.match(r"^(\s*)(\d+)[.)]\s+(.*)$", line)
        if m: flush_para(); items.append(("num", m.group(3).strip(), int(m.group(2)))); continue
        if s_.startswith(">"): flush_para(); items.append(("quote", s_.lstrip("> ").strip())); continue
        if line.startswith("  ") and not para_buf and items and items[-1][0] in ("bullet", "num"):
            last = items[-1]; items[-1] = (last[0], last[1] + " " + s_) + tuple(last[2:]); continue
        para_buf.append((s_.rstrip("\\").rstrip() if s_.endswith("\\") else s_, line.endswith("  ") or s_.endswith("\\")))
    flush_para()
    return items

def table_rows(rows): return [r for r in rows if not all(re.fullmatch(r":?-{2,}:?", c.strip()) for c in r)]

def build(md, out, smart=True, footer="auto", keep_numbers=False, linkify=True):
    global SMART, LINKIFY; SMART, LINKIFY = smart, linkify
    doc = Document(); setup(doc); doc.core_properties.author = ""
    words = len(re.sub(r"[#*|`>\[\]()-]", " ", md).split())
    notes = []
    items = parse(md)
    prev_kind, rows, num_id, last_num = None, [], None, None
    prev_p, prev_after = None, None      # the paragraph above (None after a table) and the space it leaves
    def flush_rows():
        nonlocal rows
        if rows:
            rows2 = table_rows(rows)
            add_table(doc, tuple(rows2[0]), [tuple(r) for r in rows2[1:]], widths=table_widths(rows2)); rows = []
            return True
        return False
    for it in items:
        kind = it[0]
        if prev_kind in ("bullet", "num") and kind != prev_kind:      # the list ends here
            prev_p.paragraph_format.space_after = Pt(LIST_END); prev_after = LIST_END
        if kind == "row": rows.append(it[1]); prev_kind, prev_p = "row", None; continue
        had_table = flush_rows()
        if kind != "num": num_id = None
        if kind == "p":
            p = doc.add_paragraph(style="Normal"); add_inline(p, it[1])
        elif kind == "h1":
            doc.core_properties.title = it[1]; p = para(doc, it[1], "Title")
        elif kind in ("h2", "h3", "h4"):
            t = it[1]
            if not keep_numbers and re.match(NUMBERED, t):   # "1. Overview" and "1.2 Scope", never "2026 budget"
                t = re.sub(NUMBERED, "", t); notes.append("numbered heading stripped: " + t)
            p = para(doc, t, {"h2": "Heading 1", "h3": "Heading 2", "h4": "Heading 3"}[kind])
        elif kind == "bullet":
            if it[2] >= 2: notes.append("nested list item flattened: " + it[1][:40])
            p = para(doc, it[1], "List Bullet")
        elif kind == "num":
            if num_id is None or (last_num is not None and it[2] != last_num + 1 and it[2] == 1):
                num_id = numbered_list_id(doc, it[2])
            last_num = it[2]
            p = para(doc, it[1], "List Number"); set_num(p, num_id)
        elif kind == "quote":
            p = para(doc, it[1], "Quote")
        gap, after = SPEC[p.style.name][4], SPEC[p.style.name][5]
        if prev_after is None: want = 0                       # top of the page
        elif had_table: want = max(TABLE_AFTER, gap)         # a table carries no spacing of its own
        elif gap:                                            # one side only, so adding and taking the larger agree
            want = max(gap, prev_after); prev_p.paragraph_format.space_after = Pt(0)
        else: want = 0
        if want != gap: p.paragraph_format.space_before = Pt(want)
        prev_p, prev_kind, prev_after = p, kind, after
    flush_rows()
    if footer == "on" or (footer == "auto" and words >= 1500): page_footer(doc)
    doc.save(out)
    return notes

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("input"); ap.add_argument("output")
    ap.add_argument("--no-smart", action="store_true"); ap.add_argument("--keep-numbers", action="store_true")
    ap.add_argument("--footer", choices=["auto", "on", "off"], default="auto")
    a = ap.parse_args()
    for n in build(open(a.input, encoding="utf-8").read(), a.output, not a.no_smart, a.footer, a.keep_numbers): print("note:", n, file=sys.stderr)
