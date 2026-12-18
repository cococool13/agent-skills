"""Build a .docx in the Long Read v2 style from light markdown, driven by spec.json.

Usage:  python3 build_docx.py input.md output.docx [--no-smart] [--footer auto|on|off] [--keep-numbers] [--no-embed]

All typographic constants (fonts, sizes, leading, margins, colors, rules) come from spec.json.
By default, embeds the bundled TTF fonts (skill/fonts/) into the .docx per ISO/IEC 29500-2 §14.2.1
so Word and LibreOffice render the exact typefaces even when they are not installed locally.
"""
# /// script
# requires-python = ">=3.9"
# dependencies = ["python-docx", "lxml"]
# ///
import os
import shutil
import sys

try:
    import docx, lxml  # noqa: F401
except ModuleNotFoundError:
    _uv = shutil.which("uv")
    if not _uv or os.environ.get("DOC_STYLE_UV"):
        sys.exit("doc-style needs python-docx and lxml: install uv, or run pip install python-docx lxml")
    if not os.path.isfile(sys.argv[0]):
        sys.exit("doc-style needs python-docx and lxml: run the script file itself, or pip install python-docx lxml")
    os.environ["DOC_STYLE_UV"] = "1"
    os.execv(_uv, [_uv, "run", "--quiet", "--script", os.path.abspath(sys.argv[0])] + sys.argv[1:])

import re
import uuid
import zipfile
from lxml import etree  # ty: ignore[import-not-found]

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
from md_parser import (  # ty: ignore[import-not-found]
    INLINE, NUMBERED, host_of, is_numeric_cell, load_spec, parse,
    smarten, table_rows, table_widths,
)
from docx import Document  # ty: ignore[import-not-found]
from docx.enum.style import WD_STYLE_TYPE  # ty: ignore[import-not-found]
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING  # ty: ignore[import-not-found]
from docx.oxml import OxmlElement  # ty: ignore[import-not-found]
from docx.oxml.ns import qn  # ty: ignore[import-not-found]
from docx.shared import Inches, Pt, RGBColor  # ty: ignore[import-not-found]

SPEC_DATA = load_spec()
FONTS = SPEC_DATA["fonts"]
COLORS = SPEC_DATA["colors"]
PAGE = SPEC_DATA["page"]
STYLES = SPEC_DATA["styles"]
LIST_CFG = SPEC_DATA["list"]
TABLE_CFG = SPEC_DATA["table"]
FOOTER_CFG = SPEC_DATA["footer"]
PAGINATION = SPEC_DATA.get("pagination", {})

INK = COLORS["ink"]
GREY = COLORS["grey"]
HAIR = COLORS["hairline"]
ACCENT = COLORS["accent"]


def _apply_preset(preset="long-read"):
    global SPEC_DATA, FONTS, COLORS, PAGE, STYLES, LIST_CFG, TABLE_CFG, FOOTER_CFG, PAGINATION, INK, GREY, HAIR, ACCENT
    SPEC_DATA = load_spec(preset=preset)
    FONTS = SPEC_DATA["fonts"]
    COLORS = SPEC_DATA["colors"]
    PAGE = SPEC_DATA["page"]
    STYLES = SPEC_DATA["styles"]
    LIST_CFG = SPEC_DATA["list"]
    TABLE_CFG = SPEC_DATA["table"]
    FOOTER_CFG = SPEC_DATA["footer"]
    PAGINATION = SPEC_DATA.get("pagination", {})
    INK, GREY, HAIR, ACCENT = COLORS["ink"], COLORS["grey"], COLORS["hairline"], COLORS["accent"]


def font_for(role):
    return FONTS[role]["family"]


def mult(leading_em, role="body"):
    return round(leading_em / FONTS[role]["natural_lh"], 3)


def set_fonts(rpr, name=None):
    name = name or font_for("body")
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.insert(0, rf)
    for a in list(rf.attrib):
        del rf.attrib[a]
    for a in ("ascii", "hAnsi", "cs", "eastAsia"):
        rf.set(qn("w:" + a), name)


def style_it(doc, name):
    cfg = STYLES[name]
    if name in doc.styles:
        st = doc.styles[name]
    else:
        st = doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        st.base_style = doc.styles["Normal"]
    role = cfg["role"]
    st.font.size = Pt(cfg["size_pt"])
    st.font.bold = cfg["bold"]
    st.font.italic = cfg["italic"]
    st.font.color.rgb = RGBColor.from_string(cfg["color"])
    set_fonts(st.element.get_or_add_rPr(), font_for(role))
    pf = st.paragraph_format
    pf.space_before, pf.space_after = Pt(cfg["before_pt"]), Pt(cfg["after_pt"])
    pf.line_spacing = mult(cfg["leading"], role)
    pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    pf.keep_with_next = name.startswith(("Heading", "Title"))
    pf.widow_control = bool(PAGINATION.get("widow_control", True))
    ppr = st.element.get_or_add_pPr()
    for b in ppr.findall(qn("w:pBdr")) + ppr.findall(qn("w:contextualSpacing")):
        ppr.remove(b)
    rpr = st.element.get_or_add_rPr()
    for tag in ("w:spacing", "w:kern", "w:szCs"):
        for e in rpr.findall(qn(tag)):
            rpr.remove(e)
    pf.alignment = 0


def setup(doc):
    sec = doc.sections[0]
    sec.page_width = Inches(PAGE["width_in"])
    sec.page_height = Inches(PAGE["height_in"])
    m = PAGE["margin_in"]
    sec.left_margin, sec.right_margin = Inches(m["left"]), Inches(m["right"])
    sec.top_margin, sec.bottom_margin = Inches(m["top"]), Inches(m["bottom"])

    # Document defaults: body font everywhere unless overridden by style
    dd = doc.styles.element.find(qn("w:docDefaults"))
    rpr = dd.find(qn("w:rPrDefault")).find(qn("w:rPr"))
    set_fonts(rpr, font_for("body"))
    kern = OxmlElement("w:kern")
    kern.set(qn("w:val"), "1")
    later = [e for e in rpr if e.tag in {qn("w:" + t) for t in ("position", "sz", "szCs", "highlight", "u", "effect", "vertAlign", "lang")}]
    later[0].addprevious(kern) if later else rpr.append(kern)

    for n in STYLES:
        style_it(doc, n)
    for n in ("Title", "Heading 1", "Heading 2", "Heading 3", "Code"):
        doc.styles[n].base_style = doc.styles["Normal"]

    # List indents
    lb = doc.styles["List Bullet"].paragraph_format
    lb.left_indent, lb.first_line_indent = Pt(LIST_CFG["bullet_indent_pt"]), Pt(-LIST_CFG["bullet_hanging_pt"])
    ln = doc.styles["List Number"].paragraph_format
    ln.left_indent, ln.first_line_indent = Pt(LIST_CFG["number_indent_pt"]), Pt(-LIST_CFG["number_hanging_pt"])

    # Bullets in body font (not Symbol)
    num = _numbering(doc)
    for lvl in num.iter(qn("w:lvl")):
        for ps in lvl.findall(qn("w:pStyle")):
            if ps.get(qn("w:val")) == "ListBullet":
                lvl.remove(ps)
    ab = _abstract(num, 91, "bullet", "\u2022", LIST_CFG["bullet_indent_pt"] * 20, LIST_CFG["bullet_hanging_pt"] * 20)
    ps = OxmlElement("w:pStyle")
    ps.set(qn("w:val"), "ListBullet")
    ab.find(qn("w:lvl")).find(qn("w:start")).addnext(ps)
    doc.styles["List Bullet"].element.pPr.find(qn("w:numPr")).find(qn("w:numId")).set(qn("w:val"), str(_new_num(num, 91)))

    # Quote: ink left rule, no fill
    q_st = doc.styles["Quote"]
    q_st.paragraph_format.left_indent = Pt(14)
    ppr = q_st.element.get_or_add_pPr()
    bd = OxmlElement("w:pBdr")
    l_el = OxmlElement("w:left")
    for k, v in (("val", "single"), ("sz", "12"), ("space", "10"), ("color", INK)):
        l_el.set(qn("w:" + k), v)
    bd.append(l_el)
    ppr.append(bd)

    # Code block: hairline left rule, monospace, no fill
    c_st = doc.styles["Code"]
    c_st.paragraph_format.left_indent = Pt(12)
    cppr = c_st.element.get_or_add_pPr()
    cbd = OxmlElement("w:pBdr")
    cl_el = OxmlElement("w:left")
    for k, v in (("val", "single"), ("sz", "12"), ("space", "10"), ("color", HAIR)):
        cl_el.set(qn("w:" + k), v)
    cbd.append(cl_el)
    cppr.append(cbd)


def add_link(par, text, url, font_role="body"):
    rid = par.part.relate_to(url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink", is_external=True)
    h = OxmlElement("w:hyperlink")
    h.set(qn("r:id"), rid)
    r = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    set_fonts(rpr, font_for(font_role))
    c = OxmlElement("w:color")
    c.set(qn("w:val"), ACCENT)
    rpr.append(c)
    u = OxmlElement("w:u")
    u.set(qn("w:val"), "single")
    rpr.append(u)
    r.append(rpr)
    t = OxmlElement("w:t")
    t.text = text
    t.set(qn("xml:space"), "preserve")
    r.append(t)
    h.append(r)
    par._p.append(h)


def border(el, side, val, sz=0, color="auto"):
    b = OxmlElement("w:" + side)
    b.set(qn("w:val"), val)
    b.set(qn("w:sz"), str(sz))
    b.set(qn("w:space"), "0")
    b.set(qn("w:color"), color)
    el.append(b)


# ---------------------------------------------------------------- typography
SMART = True
LINKIFY = True


def sm(s):
    return smarten(s) if SMART else s


# ---------------------------------------------------------------- inline
def add_inline(p, text, base_bold=False, base_italic=False, font_role="body"):
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            add_inline(p, part[2:-2], True, base_italic, font_role)
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            add_inline(p, part[1:-1], base_bold, True, font_role)
        elif part.startswith("`") and part.endswith("`") and len(part) > 2:
            # Inline code: monospace, never smartened, optically matched size from spec.json
            r = p.add_run(part[1:-1])
            r.bold = base_bold or None
            r.italic = base_italic or None
            r.font.size = Pt(STYLES["Code"]["size_pt"])
            set_fonts(r._r.get_or_add_rPr(), font_for("mono"))
        elif part.startswith("["):
            m = re.match(r"\[([^\]]+)\]\(([^)]+)\)", part)
            if m:
                add_link(p, sm(m.group(1)), m.group(2), font_role)
            else:
                r = p.add_run(sm(part))
                if font_role != "body":
                    set_fonts(r._r.get_or_add_rPr(), font_for(font_role))
        elif part.startswith("http") and LINKIFY:
            add_link(p, host_of(part), part, font_role)
        else:
            segs = part.split("\x00")
            for k, seg in enumerate(segs):
                if k:
                    p.add_run().add_break()
                r = p.add_run(sm(seg))
                r.bold = base_bold or None
                r.italic = base_italic or None
                if font_role != "body":
                    set_fonts(r._r.get_or_add_rPr(), font_for(font_role))


def para(doc, text, style="Normal"):
    p = doc.add_paragraph(style=style)
    role = STYLES[style]["role"]
    add_inline(p, text, font_role=role)
    return p


# ---------------------------------------------------------------- numbering
def _numbering(doc):
    return doc.part.numbering_part.element


def _abstract(num, ab_id, fmt, text, left, hanging):
    for a in num.findall(qn("w:abstractNum")):
        if a.get(qn("w:abstractNumId")) == str(ab_id):
            return a
    ab = OxmlElement("w:abstractNum")
    ab.set(qn("w:abstractNumId"), str(ab_id))
    ml = OxmlElement("w:multiLevelType")
    ml.set(qn("w:val"), "singleLevel")
    ab.append(ml)
    lvl = OxmlElement("w:lvl")
    lvl.set(qn("w:ilvl"), "0")
    for tag, val in (("start", "1"), ("numFmt", fmt), ("lvlText", text), ("lvlJc", "left")):
        e = OxmlElement("w:" + tag)
        e.set(qn("w:val"), val)
        lvl.append(e)
    ppr = OxmlElement("w:pPr")
    ind = OxmlElement("w:ind")
    ind.set(qn("w:left"), str(left))
    ind.set(qn("w:hanging"), str(hanging))
    ppr.append(ind)
    lvl.append(ppr)
    rpr = OxmlElement("w:rPr")
    set_fonts(rpr, font_for("body"))
    c = OxmlElement("w:color")
    c.set(qn("w:val"), INK)
    rpr.append(c)
    lvl.append(rpr)
    ab.append(lvl)
    first_num = num.find(qn("w:num"))
    if first_num is not None:
        first_num.addprevious(ab)
    else:
        num.append(ab)
    return ab


def _new_num(num, ab_id, start=None):
    nid = max([int(n.get(qn("w:numId"))) for n in num.findall(qn("w:num"))] or [0]) + 1
    n = OxmlElement("w:num")
    n.set(qn("w:numId"), str(nid))
    a = OxmlElement("w:abstractNumId")
    a.set(qn("w:val"), str(ab_id))
    n.append(a)
    if start is not None:
        ov = OxmlElement("w:lvlOverride")
        ov.set(qn("w:ilvl"), "0")
        so = OxmlElement("w:startOverride")
        so.set(qn("w:val"), str(start))
        ov.append(so)
        n.append(ov)
    num.append(n)
    return nid


def numbered_list_id(doc, start):
    num = _numbering(doc)
    _abstract(num, 90, "decimal", "%1.", LIST_CFG["number_indent_pt"] * 20, LIST_CFG["number_hanging_pt"] * 20)
    return _new_num(num, 90, start)


def set_num(p, nid):
    ppr = p._p.get_or_add_pPr()
    np_ = OxmlElement("w:numPr")
    il = OxmlElement("w:ilvl")
    il.set(qn("w:val"), "0")
    ni = OxmlElement("w:numId")
    ni.set(qn("w:val"), str(nid))
    np_.append(il)
    np_.append(ni)
    ppr.append(np_)


# ---------------------------------------------------------------- footer
def page_footer(doc):
    sec = doc.sections[0]
    fp = sec.footer.paragraphs[0]
    fp.style = doc.styles["Normal"]
    fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    fp.paragraph_format.space_after = Pt(0)
    f_sz = Pt(FOOTER_CFG["size_pt"])
    f_col = RGBColor.from_string(FOOTER_CFG["color"])
    f_font = font_for(FOOTER_CFG["role"])

    def fld(kind, text=None):
        r = fp.add_run()
        r.font.size = f_sz
        r.font.color.rgb = f_col
        set_fonts(r._r.get_or_add_rPr(), f_font)
        if kind in ("begin", "end"):
            e = OxmlElement("w:fldChar")
            e.set(qn("w:fldCharType"), kind)
            r._r.append(e)
        else:
            e = OxmlElement("w:instrText")
            e.set(qn("xml:space"), "preserve")
            e.text = text
            r._r.append(e)

    fld("begin")
    fld("instr", " PAGE ")
    sep = fp.add_run()
    sep.font.size = f_sz
    set_fonts(sep._r.get_or_add_rPr(), f_font)
    e = OxmlElement("w:fldChar")
    e.set(qn("w:fldCharType"), "separate")
    sep._r.append(e)
    num = fp.add_run("1")
    num.font.size = f_sz
    num.font.color.rgb = f_col
    set_fonts(num._r.get_or_add_rPr(), f_font)
    fld("end")
    sec.footer_distance = Inches(0.5)


# ---------------------------------------------------------------- tables
def add_table(doc, header, rows, widths):
    t = doc.add_table(rows=1 + len(rows), cols=len(header))
    t.autofit = False
    tblPr = t._tbl.tblPr
    for x in tblPr.findall(qn("w:tblStyle")):
        tblPr.remove(x)
    outer_sz = int(round(TABLE_CFG["rules"]["outer_pt"] * 8))
    inner_sz = int(round(TABLE_CFG["rules"]["inner_pt"] * 8))
    tb = OxmlElement("w:tblBorders")
    border(tb, "top", "single", outer_sz, INK)
    border(tb, "left", "nil")
    border(tb, "bottom", "single", outer_sz, INK)
    border(tb, "right", "nil")
    border(tb, "insideH", "single", inner_sz, HAIR)
    border(tb, "insideV", "nil")
    tblPr.append(tb)

    pad = TABLE_CFG["cell_pad_pt"]
    cm = OxmlElement("w:tblCellMar")
    for side in ("top", "left", "bottom", "right"):
        e = OxmlElement("w:" + side)
        e.set(qn("w:w"), str(int(pad[side] * 20)))
        e.set(qn("w:type"), "dxa")
        cm.append(e)
    tblPr.append(cm)

    numeric_cols = {
        ci for ci in range(len(header))
        if rows and all(is_numeric_cell(r[ci]) for r in rows if ci < len(r) and r[ci].strip())
        and any(r[ci].strip() for r in rows if ci < len(r))
    }
    t_role = TABLE_CFG["role"]
    t_sz = Pt(TABLE_CFG["size_pt"])
    keep_short = len(rows) <= PAGINATION.get("keep_short_table_together_max_rows", 8)
    for ri, row in enumerate([header] + rows):
        trPr = t.rows[ri]._tr.get_or_add_trPr()
        if PAGINATION.get("table_row_cant_split", True):
            trPr.append(OxmlElement("w:cantSplit"))
        if ri == 0 and PAGINATION.get("table_repeat_header", True):
            trPr.append(OxmlElement("w:tblHeader"))
        for ci in range(len(header)):
            text = row[ci] if ci < len(row) else ""
            cell = t.cell(ri, ci)
            cell.width = Inches(widths[ci])
            p = cell.paragraphs[0]
            p.style = doc.styles["Normal"]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = mult(
                TABLE_CFG["header_leading"] if ri == 0 else TABLE_CFG["body_leading"], t_role
            )
            if keep_short and ri < len(rows):
                p.paragraph_format.keep_with_next = True
            if ci in numeric_cols:
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            add_inline(
                p, text,
                base_bold=(TABLE_CFG["header_bold"] if ri == 0 else (TABLE_CFG["first_col_bold"] and ci == 0)),
                base_italic=(TABLE_CFG["header_italic"] if ri == 0 else False),
                font_role=t_role,
            )
            for r in p.runs:
                if r.font.size is None:
                    r.font.size = t_sz
    lay = OxmlElement("w:tblLayout")
    lay.set(qn("w:type"), "fixed")
    tblPr.append(lay)
    for gc, w in zip(t._tbl.tblGrid.findall(qn("w:gridCol")), widths):
        gc.set(qn("w:w"), str(int(w * 1440)))
    return t


# ---------------------------------------------------------------- OOXML font embedding
def _obfuscate_odttf(ttf_bytes: bytes, guid_str: str) -> bytes:
    """ISO/IEC 29500-2 §14.2.1 font obfuscation: XOR bytes 0..31 with reversed GUID bytes."""
    hex_str = guid_str.strip("{}").replace("-", "")
    key = bytes.fromhex(hex_str)[::-1]
    head = bytes(ttf_bytes[i] ^ key[i % 16] for i in range(min(32, len(ttf_bytes))))
    return head + ttf_bytes[32:]


def embed_fonts_in_docx(docx_path: str):
    """Embed Regular/Bold/Italic/BoldItalic TTFs from skill/fonts/ into the saved .docx."""
    fonts_dir = os.path.join(_HERE, "fonts")
    if not os.path.isdir(fonts_dir):
        return []

    family_map = []
    for role in ("body", "heading", "mono"):
        fam = FONTS[role]["family"]
        slug = re.sub(r"[^a-z0-9]+", "-", fam.lower()).strip("-")
        variants = {}
        for key, tag in (("400", "embedRegular"), ("700", "embedBold"), ("400i", "embedItalic"), ("700i", "embedBoldItalic")):
            fp = os.path.join(fonts_dir, f"{slug}-{key}.ttf")
            if os.path.isfile(fp):
                variants[tag] = fp
        if variants:
            family_map.append((fam, role, variants))
    if not family_map:
        return []

    W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
    CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"

    with zipfile.ZipFile(docx_path, "r") as zin:
        items = {n: zin.read(n) for n in zin.namelist()}

    # 1. [Content_Types].xml
    ct = etree.fromstring(items["[Content_Types].xml"])
    existing_parts = {el.get("PartName") for el in ct.findall(f"{{{CT_NS}}}Override")}
    if not any(el.get("Extension") == "odttf" for el in ct.findall(f"{{{CT_NS}}}Default")):
        d = etree.SubElement(ct, f"{{{CT_NS}}}Default")
        d.set("Extension", "odttf")
        d.set("ContentType", "application/vnd.openxmlformats-officedocument.obfuscatedFont")

    # 2. word/fontTable.xml & word/_rels/fontTable.xml.rels
    if "word/fontTable.xml" in items:
        ft = etree.fromstring(items["word/fontTable.xml"])
    else:
        ft = etree.Element(f"{{{W_NS}}}fonts", nsmap={"w": W_NS, "r": R_NS})

    if "word/_rels/fontTable.xml.rels" in items:
        ft_rels = etree.fromstring(items["word/_rels/fontTable.xml.rels"])
    else:
        ft_rels = etree.Element(f"{{{REL_NS}}}Relationships")

    # Ensure word/_rels/document.xml.rels links fontTable.xml
    doc_rels = etree.fromstring(items["word/_rels/document.xml.rels"])
    ft_rel_type = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/fontTable"
    if not any(el.get("Type") == ft_rel_type for el in doc_rels):
        max_id = max([int(re.sub(r"\D", "", el.get("Id") or "0") or 0) for el in doc_rels] + [0])
        rel = etree.SubElement(doc_rels, f"{{{REL_NS}}}Relationship")
        rel.set("Id", f"rId{max_id + 1}")
        rel.set("Type", ft_rel_type)
        rel.set("Target", "fontTable.xml")
    if "/word/fontTable.xml" not in existing_parts:
        ov = etree.SubElement(ct, f"{{{CT_NS}}}Override")
        ov.set("PartName", "/word/fontTable.xml")
        ov.set("ContentType", "application/vnd.openxmlformats-officedocument.wordprocessingml.fontTable+xml")

    # Remove any existing <w:font> entries for our target families so we write clean ones
    target_names = {fam for fam, _, _ in family_map}
    for old in list(ft.findall(f"{{{W_NS}}}font")):
        if old.get(f"{{{W_NS}}}name") in target_names:
            ft.remove(old)

    font_idx = 1
    embedded_names = []
    for fam, role, variants in family_map:
        f_el = etree.SubElement(ft, f"{{{W_NS}}}font")
        f_el.set(f"{{{W_NS}}}name", fam)
        cs = etree.SubElement(f_el, f"{{{W_NS}}}charset")
        cs.set(f"{{{W_NS}}}val", "00")
        fm = etree.SubElement(f_el, f"{{{W_NS}}}family")
        fm.set(f"{{{W_NS}}}val", {"body": "roman", "heading": "swiss", "mono": "modern"}[role])
        pt = etree.SubElement(f_el, f"{{{W_NS}}}pitch")
        pt.set(f"{{{W_NS}}}val", "fixed" if role == "mono" else "variable")
        for tag, fp in variants.items():
            guid = "{" + str(uuid.uuid4()).upper() + "}"
            part = f"word/fonts/font{font_idx}.odttf"
            rid = f"rIdFont{font_idx}"
            font_idx += 1
            raw = open(fp, "rb").read()
            items[part] = _obfuscate_odttf(raw, guid)

            rel = etree.SubElement(ft_rels, f"{{{REL_NS}}}Relationship")
            rel.set("Id", rid)
            rel.set("Type", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/font")
            rel.set("Target", f"fonts/font{font_idx - 1}.odttf")

            emb = etree.SubElement(f_el, f"{{{W_NS}}}{tag}")
            emb.set(f"{{{R_NS}}}id", rid)
            emb.set(f"{{{W_NS}}}fontKey", guid)
        embedded_names.append(fam)

    # 3. word/settings.xml -> <w:embedTrueTypeFonts/>
    if "word/settings.xml" in items:
        st_xml = etree.fromstring(items["word/settings.xml"])
        if st_xml.find(f"{{{W_NS}}}embedTrueTypeFonts") is None:
            etree.SubElement(st_xml, f"{{{W_NS}}}embedTrueTypeFonts")
        items["word/settings.xml"] = etree.tostring(st_xml, xml_declaration=True, encoding="UTF-8", standalone=True)

    items["[Content_Types].xml"] = etree.tostring(ct, xml_declaration=True, encoding="UTF-8", standalone=True)
    items["word/fontTable.xml"] = etree.tostring(ft, xml_declaration=True, encoding="UTF-8", standalone=True)
    items["word/_rels/fontTable.xml.rels"] = etree.tostring(ft_rels, xml_declaration=True, encoding="UTF-8", standalone=True)
    items["word/_rels/document.xml.rels"] = etree.tostring(doc_rels, xml_declaration=True, encoding="UTF-8", standalone=True)

    tmp_path = docx_path + ".tmp"
    with zipfile.ZipFile(tmp_path, "w", zipfile.ZIP_DEFLATED) as zout:
        for name, data in items.items():
            zout.writestr(name, data)
    os.replace(tmp_path, docx_path)
    return embedded_names


# ---------------------------------------------------------------- build
def build(md, out, smart=True, footer="auto", keep_numbers=False, linkify=True, embed_fonts=True, preset="long-read"):
    global SMART, LINKIFY
    SMART, LINKIFY = smart, linkify
    _apply_preset(preset)
    doc = Document()
    setup(doc)
    doc.core_properties.author = ""
    words = len(re.sub(r"[#*|`>\[\]()-]", " ", md).split())
    notes = []
    items = parse(md)
    prev_kind, rows, num_id, last_num = None, [], None, None
    prev_p, prev_after = None, None
    list_end = LIST_CFG["after_last_pt"]
    table_after = TABLE_CFG["space_after_pt"]

    def flush_rows():
        nonlocal rows
        if rows:
            rows2 = table_rows(rows)
            add_table(doc, tuple(rows2[0]), [tuple(r) for r in rows2[1:]], widths=table_widths(rows2, total=PAGE["column_in"], font_pt=TABLE_CFG["size_pt"]))
            rows = []
            return True
        return False

    for it in items:
        kind = it[0]
        if prev_kind in ("bullet", "num") and kind != prev_kind and prev_p is not None:
            prev_p.paragraph_format.space_after = Pt(list_end)
            prev_after = list_end
        if kind == "row":
            rows.append(it[1])
            prev_kind, prev_p = "row", None
            continue
        had_table = flush_rows()
        if kind != "num":
            num_id = None
        if kind == "p":
            p = para(doc, it[1], "Normal")
        elif kind == "h1":
            doc.core_properties.title = it[1]
            p = para(doc, it[1], "Title")
        elif kind in ("h2", "h3", "h4"):
            t = it[1]
            if not keep_numbers and re.match(NUMBERED, t):
                t = re.sub(NUMBERED, "", t)
                notes.append("numbered heading stripped: " + t)
            p = para(doc, t, {"h2": "Heading 1", "h3": "Heading 2", "h4": "Heading 3"}[kind])
        elif kind == "bullet":
            if it[2] >= 2:
                notes.append("nested list item flattened: " + it[1][:40])
            p = para(doc, it[1], "List Bullet")
        elif kind == "num":
            if num_id is None or (last_num is not None and it[2] != last_num + 1 and it[2] == 1):
                num_id = numbered_list_id(doc, it[2])
            last_num = it[2]
            p = para(doc, it[1], "List Number")
            set_num(p, num_id)
        elif kind == "quote":
            p = para(doc, it[1], "Quote")
        elif kind == "code":
            p = doc.add_paragraph(style="Code")
            code_lines = it[1].split("\n")
            if len(code_lines) <= PAGINATION.get("keep_code_block_together_max_lines", 20):
                p.paragraph_format.keep_together = True
            for k, cl in enumerate(code_lines):
                if k:
                    p.add_run().add_break()
                r = p.add_run(cl)
                set_fonts(r._r.get_or_add_rPr(), font_for("mono"))
        else:
            continue

        st_cfg = STYLES[p.style.name]
        gap, after = st_cfg["before_pt"], st_cfg["after_pt"]
        if prev_after is None:
            want = 0
        elif had_table:
            want = max(table_after, gap)
        elif gap:
            want = max(gap, prev_after)
            prev_p.paragraph_format.space_after = Pt(0)
        else:
            want = 0
        if want != gap:
            p.paragraph_format.space_before = Pt(want)
        prev_p, prev_kind, prev_after = p, kind, after

    flush_rows()
    if footer == "on" or (footer == "auto" and words >= FOOTER_CFG["min_words"]):
        page_footer(doc)
    doc.save(out)
    if embed_fonts:
        embed_fonts_in_docx(out)
    return notes


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("output")
    ap.add_argument("--no-smart", action="store_true")
    ap.add_argument("--keep-numbers", action="store_true")
    ap.add_argument("--no-embed", action="store_true")
    ap.add_argument("--preset", choices=["long-read", "brief", "spec"], default="long-read")
    ap.add_argument("--footer", choices=["auto", "on", "off"], default="auto")
    a = ap.parse_args()
    for n in build(
        open(a.input, encoding="utf-8").read(), a.output,
        not a.no_smart, a.footer, a.keep_numbers, True, not a.no_embed, a.preset
    ):
        print("note:", n, file=sys.stderr)
