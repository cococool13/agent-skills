#!/usr/bin/env python3
"""Pre-handoff checker for the Long Read house style.

Reads a .docx (a Word file, or a Google Doc downloaded as .docx), a .md draft or an .html page and
flags anything that breaks the style. Exit code 0 = no errors, 1 = at least one error.

    python3 check_doc.py path/to/doc.docx|.md|.html [--json] [--allow-font "Name"] [--allow-color RRGGBB]

A .md draft is built through build_docx.py first, so the copy rules apply before styling. An .html page
gets the same copy rules on its text, and its CSS (style blocks and style attributes) is read for fonts,
colours, fills, table grids and alignment. Options:
    --original before.docx|.md   report the cut ratio against the type's target
    --type narrative|reference|auto   the cut target and heading budget depend on it (default auto)
    --brand                      the document must keep another organisation's brand: skip font, color, fill,
                                 table-grid and margin rules, keep every copy rule
    --allow-word WORD            allow a banned word that is used in its literal, technical sense
    --candidates                 list the paragraphs most worth cutting, with the reason for each
    --copy-skip-tables           ignore table text for copy checks (prompts or quotes held in boxes)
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
import re, json, zipfile, colorsys, argparse, os, tempfile, statistics
from lxml import etree

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
from md_parser import load_spec, contrast_ratio, smarten, host_of, NUMBERED  # ty: ignore[import-not-found]

SPEC_DATA = load_spec()
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS = {"w": W}
q = lambda t: "{%s}%s" % (W, t)

ALLOWED_FONTS = {SPEC_DATA["fonts"][r]["family"] for r in ("body", "heading", "mono")}
ACCENT = SPEC_DATA["colors"]["accent"].upper()   # links only
SIZES = {
    "body": SPEC_DATA["styles"]["Normal"]["size_pt"],
    "title": SPEC_DATA["styles"]["Title"]["size_pt"],
    1: SPEC_DATA["styles"]["Heading 1"]["size_pt"],
    2: SPEC_DATA["styles"]["Heading 2"]["size_pt"],
    3: SPEC_DATA["styles"]["Heading 3"]["size_pt"],
}
ALLOWED_COLORS = {c.upper() for c in SPEC_DATA["allowed_colors"]}

GENERIC_HEADINGS = {
    "overview", "background", "introduction", "intro", "summary", "conclusion",
    "details", "context", "next steps", "discussion", "notes", "misc", "other",
    "general", "information", "results", "findings", "analysis", "methodology",
}
PASSIVE_RE = re.compile(r"\b(?:is|are|was|were|be|been|being)\s+(?:[a-z]+ly\s+)?[a-z]{3,}(?:ed|en|wn|ht|pt|lt)\b", re.I)


def _syllables(word):
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 0
    if len(w) <= 3:
        return 1
    w = re.sub(r"(?:es|ed|e)$", "", w)
    groups = re.findall(r"[aeiouy]+", w)
    return max(1, len(groups))


def flesch_kincaid_grade(text, n_sents):
    words = re.findall(r"[A-Za-z]+", text)
    if not words or not n_sents:
        return 0.0
    syls = sum(_syllables(w) for w in words)
    return round(0.39 * (len(words) / n_sents) + 11.8 * (syls / len(words)) - 15.59, 1)


def fix_markdown(md_text):
    """Deterministically repair mechanical typography & structure in Markdown outside code."""
    lines = md_text.replace("\r\n", "\n").split("\n")
    out, in_code, fixes = [], False, 0
    bare_url_re = re.compile(r"(?<!\]\()(?<!<)(https?://[^\s)>]+)")
    for line in lines:
        s = line.strip()
        if s.startswith("```"):
            in_code = not in_code
            out.append(line)
            continue
        if in_code:
            out.append(line)
            continue
        if re.fullmatch(r"(-{3,}|\*{3,}|_{3,}|={3,})", s):
            fixes += 1
            continue
        # Strip numbered headings ("## 1. Overview" -> "## Overview"), keep years ("## 2026 budget")
        hm = re.match(r"^(#{2,4}\s+)(.*)$", line)
        if hm and re.match(NUMBERED, hm.group(2)):
            line = hm.group(1) + re.sub(NUMBERED, "", hm.group(2))
            fixes += 1
        # Split on inline code spans so code is never touched
        parts = re.split(r"(`[^`]+`)", line)
        for i in range(0, len(parts), 2):
            seg = parts[i]
            new_seg = bare_url_re.sub(lambda m: f"[{host_of(m.group(1))}]({m.group(1)})", seg)
            new_seg = re.sub(r"(?<=\S)  +(?=\S)", " ", new_seg)
            new_seg = smarten(new_seg)
            if new_seg != seg:
                fixes += 1
                parts[i] = new_seg
        out.append("".join(parts))
    fixed = re.sub(r"\n{3,}", "\n\n", "\n".join(out)).rstrip() + "\n"
    return fixed, fixes
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u260F\u2613-\u27BF\u2B50\u2B06\u2705\u274C\u2728\u2764\uFE0F\u200D]")
CHECKBOX = re.compile("[\u2610-\u2612]")
LABEL_END = re.compile(r"[:.\u2014-]\s*$")

# ---- copy rules (data). Words are matched whole-word, case-insensitive.
# Tier 1: always an error (AI-frequency words, hollow marketing words).
BANNED_WORDS = """delve delves delving tapestry testament seamless seamlessly robust leverage leverages leveraged leveraging
utilize utilizes utilise holistic synergy synergies paradigm empower empowers empowering unleash supercharge
fostering showcase showcases showcasing underscore underscores pivotal crucial comprehensive cutting-edge
game-changer game-changing revolutionary transformative vibrant intricate intricacies meticulous meticulously multifaceted
myriad plethora notably moreover furthermore innovative streamline streamlined best-in-class world-class
state-of-the-art interplay garner garnered enduring bolstered""".split()
# Words with a real literal sense (unlock a phone, harness a horse, elevate privileges): a warning, not an error.
LITERAL_WORDS = "unlock unlocks harness harnessing elevate elevates navigate navigates landscape realm foster fosters showcase".split()
# Tier 2: ordinary words that AI text overuses together. Flagged when 4 or more distinct ones appear.
CLUSTER_WORDS = """additionally align enhance enhances highlight highlights highlighting valuable insights ensure ensures ensuring
facilitate facilitates dependable steady quietly prioritize prioritizes practical matters echoed underpin underpins ecosystem
journey beacon cornerstone nuanced""".split()
FILLER_WORDS = "truly incredibly really very quite actually simply essentially basically honestly arguably genuinely literally extremely highly deeply".split()
HEDGES = ["perhaps", "somewhat", "relatively", "fairly", "might want to", "it seems", "it appears", "tends to", "in many cases", "to some extent", "generally speaking", "more or less", "sort of", "kind of"]
BANNED_PHRASES = [
    r"it['\u2019]?s (worth|important to) (noting|note)", r"it is (worth|important to) (noting|note)", r"it bears mentioning",
    r"here['\u2019]?s (the thing|what|why|how|a breakdown)", r"let['\u2019]?s (dive|break|unpack|explore|look)", r"\bdive into\b", r"\bdeep dive\b",
    r"in today['\u2019]?s", r"ever-evolving", r"at the end of the day", r"when it comes to", r"needless to say", r"it goes without saying",
    r"\bin (conclusion|summary|a nutshell)\b", r"\bto (summari[sz]e|sum up)\b", r"\bthe bottom line\b", r"\bin essence\b",
    r"\b(serves|stands|acts) as (a|an|the)\b", r"\bboasts\b", r"plays an? (crucial|vital|key|pivotal|important) role",
    r"\bnot (just|only|merely) [^.;:]{1,60},? but\b", r"\bit['\u2019]?s not (just |only |about )?[^.;:]{1,50}[,.;] (it['\u2019]?s|but)\b",
    r"\b(this|that) isn['\u2019]?t (just |only )?(about )?[^.;:]{1,40}\.", r"\bwhether you['\u2019]?re (a|an)\b",
    r"i hope this helps", r"let me know if", r"\bfeel free to\b", r"\bgreat question\b",
    r",\s+(highlighting|underscoring|showcasing|reflecting|ensuring|enabling|fostering|demonstrating|emphasi[sz]ing|contributing to)\b",
    r"\b(could|may|might) potentially\b", r"\bexperts (say|believe|agree)\b", r"\bstudies show\b", r"\bmany believe\b",
    r"\b(ultimately|overall),", r"\bthe (result|catch|kicker|truth)\?", r"\bthe (kicker|truth|reality|catch) is\b",
    # significance inflation, outline conclusions, vague attribution, chatbot artefacts (Wikipedia "Signs of AI writing", avoid-ai-writing)
    r"\ba testament to\b", r"\b(turning point|watershed moment|pivotal moment)\b", r"\brich (tapestry|history|heritage)\b",
    r"\b(lasting|enduring) (impact|legacy)\b", r"\bbroader (trends|implications|landscape)\b", r"\bdespite (these|its|the) challenges\b",
    r"\bfuture (prospects|outlook)\b", r"\blooking ahead\b", r"\bthe future (looks|is) bright\b", r"\bindustry (experts|reports|observers)\b",
    r"\bit is widely (believed|known|recognized)\b", r"\bsome (critics|observers|experts) (argue|say|believe)\b",
    r"\bas an ai\b", r"^certainly[!,]", r"\bmarks a (shift|milestone|new chapter)\b", r"\brefers to\b", r"\bmeet [A-Z]\w+, your\b",
    r"\byour new (favorite|go-to)\b", r"\bthink [A-Z]\w+ meets [A-Z]\w+\b", r"\bfrom [\w ]{3,25} to [\w ]{3,25}, (and|or) everything in between\b",
    r"\b(real|actual) (value|impact|difference|results)\b",
]
# transitions that add nothing at the start of a sentence
FILLER_TRANSITIONS = re.compile(r"(?:^|(?<=[.?!]\s))(additionally|moreover|furthermore|in addition|that said|with that said|importantly|interestingly|notably|essentially|basically|ultimately)\b,?", re.I)
# openers that announce a section instead of starting it
INTRO_RE = re.compile(r"^(this|the following) (section|document|brief|doc|page|report|memo)\b|^(below|here) (is|are)\b|^the following\b|^in this (section|document|brief|doc|memo)\b|^(what follows|as (mentioned|noted|discussed))\b", re.I)

def hue_name(hexv):
    r, g, b = (int(hexv[i:i + 2], 16) / 255 for i in (0, 2, 4))
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    if s < 0.18 or v < 0.12: return None
    d = h * 360
    if 195 <= d < 265: return "blue"
    if 265 <= d < 330: return "purple"
    if 38 <= d < 75: return "yellow/gold"
    return None

def load(zf, name):
    try: return etree.fromstring(zf.read(name))
    except KeyError: return None

def real_border(e):
    """True if a w:top/bottom/left/right/... border element actually draws a line."""
    return e is not None and e.get(q("val")) not in (None, "nil", "none") and e.get(q("sz"), "1") != "0"

def text_of(el):
    out = []
    for n in el.iter(q("t"), q("br"), q("tab")):
        out.append((n.text or "") if n.tag == q("t") else " ")
    return "".join(out)

def run_flag(r, tag):
    rpr = r.find(q("rPr"))
    if rpr is None: return False
    e = rpr.find(q(tag))
    return e is not None and e.get(q("val"), "1") not in ("0", "false", "off")

HTML_FINDINGS = []   # what only the page's markup and CSS can show, filled by as_docx()
def as_docx(path, a=None):
    """A .md draft is built through build_docx.py so the same checks run on copy before styling.
    An .html page is read back into markdown for the copy rules; its CSS is linted for the style rules."""
    low = path.lower()
    if not low.endswith((".md", ".markdown", ".txt", ".html", ".htm")): return path
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import build_docx
    text = open(path, encoding="utf-8").read(); smart = True
    if low.endswith((".html", ".htm")):
        import build_html
        text, found = build_html.html_to_md(text); smart = False   # check the page as written: its quotes, heading numbers and bare URLs
        if a is not None: HTML_FINDINGS.extend(found + ([] if a.brand else build_html.lint_html(open(path, encoding="utf-8").read(), a.allow_font, a.allow_color)))
    out = os.path.join(tempfile.mkdtemp(), os.path.basename(path) + ".docx")
    preset = getattr(a, "preset", "long-read") if a is not None else "long-read"
    build_docx.build(text, out, smart=smart, keep_numbers=not smart, linkify=smart, preset=preset)
    return out

def main():
    global SPEC_DATA, SIZES
    ap = argparse.ArgumentParser()
    ap.add_argument("docx", nargs="?"); ap.add_argument("--json", action="store_true")
    ap.add_argument("--list-words", action="store_true", help="print every banned word, stock word and phrase the checker knows, then exit")
    ap.add_argument("--copy-skip-tables", action="store_true", help="ignore text inside tables for the copy checks (e.g. prompts quoted in boxes)")
    ap.add_argument("--original", help="the document before the cut pass (.docx or .md), to report the cut ratio")
    ap.add_argument("--type", choices=["narrative", "reference", "auto"], default="auto")
    ap.add_argument("--preset", choices=["long-read", "brief", "spec"], default="long-read", help="typographic preset from spec.json")
    ap.add_argument("--outline", action="store_true", help="print only the NN/G layer-cake outline (Title + headings + section word counts)")
    ap.add_argument("--fix", action="store_true", help="deterministically auto-fix mechanical typography/structure in a .md file")
    ap.add_argument("--out", help="output path for --fix (defaults to stdout)")
    ap.add_argument("--brand", action="store_true", help="keep another organisation's brand: skip font, color, fill, table-grid and margin rules")
    ap.add_argument("--allow-word", action="append", default=[], help="a banned word used in its literal, technical sense")
    ap.add_argument("--candidates", action="store_true", help="list the paragraphs most worth cutting")
    ap.add_argument("--allow-font", action="append", default=[]); ap.add_argument("--allow-color", action="append", default=[])
    a = ap.parse_args()
    SPEC_DATA = load_spec(preset=a.preset)
    SIZES = {
        "body": SPEC_DATA["styles"]["Normal"]["size_pt"],
        "title": SPEC_DATA["styles"]["Title"]["size_pt"],
        1: SPEC_DATA["styles"]["Heading 1"]["size_pt"],
        2: SPEC_DATA["styles"]["Heading 2"]["size_pt"],
        3: SPEC_DATA["styles"]["Heading 3"]["size_pt"],
    }
    if a.list_words:
        print("ERROR words:", " ".join(sorted(BANNED_WORDS)))
        print("\nWARN, literal sense allowed (pass --allow-word):", " ".join(LITERAL_WORDS))
        print("\nWARN when 4 or more appear together:", " ".join(sorted(CLUSTER_WORDS)))
        print("\nWARN filler adverbs:", " ".join(FILLER_WORDS))
        print("\nWARN hedges:", "; ".join(HEDGES))
        print("\nERROR phrases (regex):"); [print("  ", r if isinstance(r, str) else r[0]) for r in BANNED_PHRASES]
        return 0
    if not a.docx: ap.error("a .docx, .md or .html file is required")
    if a.fix:
        if not a.docx.lower().endswith((".md", ".markdown", ".txt")):
            sys.exit("--fix operates on .md/.txt drafts")
        fixed, nfix = fix_markdown(open(a.docx, encoding="utf-8").read())
        if a.out:
            open(a.out, "w", encoding="utf-8").write(fixed)
            print(f"Applied {nfix} mechanical fix(es) -> {a.out}", file=sys.stderr)
        else:
            sys.stdout.write(fixed)
        return 0
    fonts_ok = ALLOWED_FONTS | set(a.allow_font); colors_ok = ALLOWED_COLORS | {c.upper() for c in a.allow_color}
    shown = a.docx
    a.docx = as_docx(a.docx, a)
    if a.original: a.original = as_docx(a.original)
    zf = zipfile.ZipFile(a.docx)
    doc, sty = load(zf, "word/document.xml"), load(zf, "word/styles.xml")
    body = doc.find(q("body"))
    out = []  # (severity, rule, message)
    def add(sev, rule, msg): out.append({"severity": sev, "rule": rule, "message": msg})
    for f in HTML_FINDINGS: add(*f)

    # style bookkeeping
    styles = {}
    if sty is not None:
        for s in sty.findall(q("style")):
            styles[s.get(q("styleId"))] = s
    used = {e.get(q("val")) for e in doc.iter(q("pStyle"), q("rStyle"), q("tblStyle"))} | {"Normal"}

    def style_name(sid):
        s = styles.get(sid); n = s.find(q("name")).get(q("val")) if s is not None and s.find(q("name")) is not None else sid
        return n or sid

    # ---- fonts
    fonts = {}
    theme = load(zf, "word/theme/theme1.xml"); theme_font = {}
    if theme is not None:   # a default Word file names its fonts only through the theme (Calibri, Cambria)
        A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
        for kind in ("major", "minor"):
            e = theme.find(f".//{A}{kind}Font/{A}latin")
            if e is not None and e.get("typeface"): theme_font[kind] = e.get("typeface")
    def note_font(el, where):
        for rf in el.iter(q("rFonts")):
            for k in ("ascii", "hAnsi", "cs", "eastAsia"):
                v = rf.get(q(k))
                if not v and k in ("ascii", "hAnsi"): v = theme_font.get((rf.get(q(k + "Theme")) or "")[:5])
                if v: fonts.setdefault(v, set()).add(where)
    note_font(doc, "text")
    if sty is not None:
        dd = sty.find(q("docDefaults"))
        if dd is not None: note_font(dd, "defaults")
        for sid in used:
            if sid in styles: note_font(styles[sid], "style " + style_name(sid))
    bad = {} if a.brand else {f: w for f, w in fonts.items() if f not in fonts_ok}
    if not fonts and not a.brand: add("error", "font", f"no font is set anywhere, so the file opens in the app default; only {', '.join(sorted(ALLOWED_FONTS))}")
    for f, w in sorted(bad.items()):
        add("error", "font", f"font \"{f}\" is not allowed (used in {', '.join(sorted(w))[:80]}); only {', '.join(sorted(fonts_ok))}")
    # embedded fonts check (for real .docx deliverables; warns if missing so Google Docs exports still pass)
    if not a.brand and shown.lower().endswith(".docx"):
        ft_xml = load(zf, "word/fontTable.xml")
        has_embed = ft_xml is not None and any(
            ft_xml.find(f".//w:{tag}", NS) is not None
            for tag in ("embedRegular", "embedBold", "embedItalic", "embedBoldItalic")
        )
        if not has_embed:
            add("warn", "embedded-fonts", "no embedded fonts in word/fontTable.xml; rebuild with build_docx.py (without --no-embed) for portable Word/LibreOffice rendering")

    # ---- colors
    cols = {}
    def note_color(el, where):
        for e in el.iter(q("color")):
            v = e.get(q("val"));
            if v: cols.setdefault(v.upper(), set()).add(where)
        for e in el.iter(q("shd")):
            v = e.get(q("fill"));
            if v and v.lower() != "auto": cols.setdefault(v.upper(), set()).add(where + " (fill)")
        for e in el.iter(q("highlight")):
            cols.setdefault("HIGHLIGHT:" + e.get(q("val")), set()).add(where)
        for tag in ("top", "left", "bottom", "right", "insideH", "insideV"):
            for e in el.iter(q(tag)):
                v = e.get(q("color"))
                if v and v.lower() != "auto" and e.get(q("val")) not in ("nil", "none"): cols.setdefault(v.upper(), set()).add(where + " (border)")
    note_color(doc, "text")
    if sty is not None:
        for sid in used:
            if sid in styles: note_color(styles[sid], "style " + style_name(sid))
    for c, w in sorted({} if a.brand else cols.items()):
        if c.startswith("HIGHLIGHT:"):
            add("error", "color", f"highlight {c[10:]} used ({', '.join(sorted(w))[:60]})"); continue
        # WCAG 2.2 SC 1.4.3 contrast floor (>= 4.5:1) for any text color on white background
        is_text_color = any("(border)" not in x and "(fill)" not in x for x in w)
        if is_text_color and re.fullmatch(r"[0-9A-F]{6}", c) and c != SPEC_DATA["colors"]["background"].upper():
            cr = contrast_ratio(c, SPEC_DATA["colors"]["background"].upper())
            if cr < SPEC_DATA["wcag_contrast_min"]:
                add("error", "contrast", f"#{c} has contrast {cr:.2f}:1 on white (WCAG 2.2 AA requires >= {SPEC_DATA['wcag_contrast_min']}:1) in {', '.join(sorted(w))[:60]}")
        if c in colors_ok: continue
        hn = hue_name(c) if re.fullmatch(r"[0-9A-F]{6}", c) else None
        sev, extra = ("error", f" ({hn} is banned)") if hn else ("error", " (off palette)")
        add(sev, "color", f"#{c}{extra} in {', '.join(sorted(w))[:80]}")
    if not a.brand:
        def linkish(r):
            rs = r.find("w:rPr/w:rStyle", NS)
            return any(x.tag in (q("hyperlink"), q("fldSimple")) for x in r.iterancestors()) or (rs is not None and "link" in style_name(rs.get(q("val"))).lower())
        acc = [text_of(r).strip()[:40] for r in body.iter(q("r")) if text_of(r).strip() and r.find("w:rPr/w:color", NS) is not None
               and (r.find("w:rPr/w:color", NS).get(q("val")) or "").upper() == ACCENT and not linkish(r)]
        acc += ["style " + style_name(sid) for sid in sorted(used) if sid in styles and "link" not in style_name(sid).lower()
                and any((e.get(q("val")) or "").upper() == ACCENT for e in styles[sid].iter(q("color")))]
        acc += [w_ for w_ in sorted(cols.get(ACCENT, ())) if "(border)" in w_ or "(fill)" in w_]
        if acc: add("error", "accent", f"oxblood #{ACCENT} on {len(acc)} thing(s) that are not links, e.g. \"{acc[0]}\"; the accent is for links only")
    fills = [c for c, w in cols.items() if any("(fill)" in x for x in w) and c not in ("FFFFFF",)]
    if fills and not a.brand: add("error", "table-fill", "shaded cells or text backgrounds: " + ", ".join("#" + f for f in sorted(fills)) + "; the style has no fills")

    # ---- paragraphs
    paras = list(body.iter(q("p")))
    def in_table(p):
        x = p.getparent()
        while x is not None:
            if x.tag == q("tc"): return True
            x = x.getparent()
        return False
    def pstyle(p):
        e = p.find(q("pPr")); e = e.find(q("pStyle")) if e is not None else None
        return e.get(q("val")) if e is not None else "Normal"
    def level(p):
        n = style_name(pstyle(p)).lower().replace(" ", "")
        m = re.fullmatch(r"heading(\d)", n); return int(m.group(1)) if m else None

    def is_list(p):
        if p.find("w:pPr/w:numPr", NS) is not None: return True
        s = styles.get(pstyle(p)); hops = 0
        while s is not None and hops < 8:   # List Bullet carries its numbering in the style
            if s.find("w:pPr/w:numPr", NS) is not None: return True
            b = s.find(q("basedOn")); s = styles.get(b.get(q("val"))) if b is not None else None; hops += 1
        return False
    total_words = sum(len(text_of(p).split()) for p in paras)
    levels = sorted({level(p) for p in paras if level(p)})
    if len(levels) > 3: add("error", "headings", f"{len(levels)} heading levels used ({', '.join('H'+str(l) for l in levels)}); use at most 3, ideally 2")
    elif len(levels) == 3: add("warn", "headings", "3 heading levels used; two is better")
    heads = [p for p in paras if level(p)]
    numbered, bare = [], []
    for p in heads:
        t = text_of(p).strip()
        if re.match(r"^(\d+[.)]|\d+(\.\d+)+[.)]?|[IVX]+\.)\s", t): numbered.append(t)
        elif re.match(r"^\d{1,2}\s+\S", t): bare.append(t)
        if "\u2014" in t: add("error", "em-dash", f"em dash in heading: \"{t[:60]}\"")
        if t.isupper() and len(t) > 3: add("warn", "caps-heading", f"all-caps heading: \"{t[:60]}\"")
    if len(bare) >= 2 and [int(t.split()[0]) for t in bare] == list(range(1, len(bare) + 1)): numbered += bare
    if numbered: add("error", "numbered-heading", f"{len(numbered)} numbered heading(s), e.g. \"{numbered[0][:60]}\"; number only a real sequence")
    # eyebrow labels: short ALL CAPS paragraph right before a heading/title
    for i, p in enumerate(paras[:-1]):
        t = text_of(p).strip()
        if t and t.isupper() and len(t.split()) <= 4 and not in_table(p) and (level(paras[i + 1]) or "title" in style_name(pstyle(paras[i + 1])).lower()):
            add("error", "eyebrow", f"eyebrow label above a heading: \"{t}\"")
        if t and t.isupper() and len(t.split()) <= 4 and not in_table(p) and not level(p) and i + 1 < len(paras) and level(paras[i-1] if i else p):
            add("warn", "eyebrow", f"all-caps label under a heading: \"{t}\"")

    # empty paragraphs
    empties = 0
    for i, p in enumerate(paras):
        if in_table(p) or i == len(paras) - 1: continue
        if text_of(p).strip() == "" and not list(p.iter(q("drawing"), q("pict"), q("br"), q("sectPr"))): empties += 1
    if empties: add("error", "empty-paragraph", f"{empties} empty paragraph(s) used as spacing; use paragraph spacing instead")

    # bold lead-ins and bold density
    lead, soft_lead, bold_words = [], [], 0
    for p in paras:
        if level(p) or "title" in style_name(pstyle(p)).lower(): continue
        runs = [r for r in p.iter(q("r")) if (text_of(r)).strip()]
        if not runs: continue
        tcell = in_table(p)
        bw = sum(len(text_of(r).split()) for r in runs if run_flag(r, "b"))
        if not tcell: bold_words += bw
        if run_flag(runs[0], "b") and not all(run_flag(r, "b") for r in runs) and not tcell:
            k = next(i for i, r in enumerate(runs) if not run_flag(r, "b"))
            span = "".join(text_of(r) for r in runs[:k]).strip(); after = text_of(runs[k]).lstrip()
            if LABEL_END.search(span) or after[:1] in (":", "\u2014", "\u2013"): lead.append(text_of(p).strip()[:50])
            elif len(span.split()) <= 8: soft_lead.append((is_list(p), text_of(p).strip()[:50]))
    if len(soft_lead) >= 2 or any(l for l, _ in soft_lead): lead += [t for _, t in soft_lead]
    if lead: add("error", "bold-lead", f"{len(lead)} paragraph(s) start with a bold lead-in, e.g. \"{lead[0]}...\"")
    if total_words and bold_words / total_words > 0.03: add("warn", "bold-density", f"bold is {bold_words/total_words:.0%} of body words; keep it to a phrase or two")
    # italic+bold together
    both = sum(1 for r in body.iter(q("r")) if run_flag(r, "b") and run_flag(r, "i") and text_of(r).strip())
    if both: add("warn", "bold-italic", f"{both} run(s) are bold and italic together")

    # emoji
    em = EMOJI.findall("".join(text_of(p) for p in paras))
    if em: add("error", "emoji", f"{len(em)} emoji/symbol character(s): {''.join(sorted(set(em)))[:20]}")
    cb = CHECKBOX.findall("".join(text_of(p) for p in paras))
    if cb: add("warn", "checkbox", f"{len(cb)} checkbox glyph(s); use a numbered list for steps")

    # em dashes
    txt = " ".join(text_of(p) for p in paras)
    dashes = txt.count("\u2014") + len(re.findall(r"\s--\s", txt))
    if total_words and dashes:
        rate = dashes / total_words * 1000
        if rate > 2: add("error", "em-dash", f"{dashes} em dashes in {total_words} words ({rate:.1f} per 1,000); keep it under 2 per 1,000")
        else: add("info", "em-dash", f"{dashes} em dash(es), {rate:.1f} per 1,000 words")

    # rules between sections, centered text, nested bullets, underline
    rules = 0
    for p in paras:
        ppr = p.find(q("pPr")); b = ppr.find(q("pBdr")) if ppr is not None else None
        if b is not None and (real_border(b.find(q("top"))) or real_border(b.find(q("bottom")))): rules += 1
        elif re.fullmatch(r"\s*[-_\u2014=*]{3,}\s*", text_of(p)): rules += 1
    for sid in used:
        s = styles.get(sid)
        if s is not None and (real_border(s.find(".//w:pBdr/w:bottom", NS)) or real_border(s.find(".//w:pBdr/w:top", NS))):
            add("error", "rule", f"style \"{style_name(sid)}\" draws a horizontal rule")
    if rules: add("error", "rule", f"{rules} horizontal rule(s) between blocks; use space instead")
    cen = sum(1 for p in paras if not in_table(p) and p.find("w:pPr/w:jc", NS) is not None and p.find("w:pPr/w:jc", NS).get(q("val")) == "center")
    if cen: add("warn", "centered", f"{cen} centered paragraph(s); left-align anything people read")
    def jc_of(p):
        e = p.find("w:pPr/w:jc", NS)
        if e is None and pstyle(p) in styles: e = styles[pstyle(p)].find("w:pPr/w:jc", NS)
        return e.get(q("val")) if e is not None else None
    just = sum(1 for p in paras if text_of(p).strip() and jc_of(p) in ("both", "distribute"))
    if just: add("warn", "justified", f"{just} justified paragraph(s); the style is left-aligned, never justified")
    nest = sum(1 for p in paras if (p.find("w:pPr/w:numPr/w:ilvl", NS) is not None and p.find("w:pPr/w:numPr/w:ilvl", NS).get(q("val")) not in ("0", None)))
    if nest: add("error", "nested-bullets", f"{nest} nested list item(s); one level only")
    ul = sum(1 for r in body.iter(q("r")) if r.find("w:rPr/w:u", NS) is not None and r.find("w:rPr/w:u", NS).get(q("val")) not in ("none",) and r.getparent().tag != q("hyperlink") and text_of(r).strip() and r.find("w:rPr/w:color", NS) is None)
    # tables
    tables = list(body.iter(q("tbl")))
    gridded, boxes, big = [], 0, []
    for ti, t in enumerate(tables, 1):
        tb = t.find("w:tblPr/w:tblBorders", NS)
        if tb is None:   # borders that come from the table style, e.g. Word's Table Grid
            ts = t.find("w:tblPr/w:tblStyle", NS); s = styles.get(ts.get(q("val"))) if ts is not None else None; hops = 0
            while s is not None and tb is None and hops < 8:
                tb = s.find("w:tblPr/w:tblBorders", NS)
                b = s.find(q("basedOn")); s = styles.get(b.get(q("val"))) if b is not None else None; hops += 1
        def vis(el, side):
            e = el.find("w:" + side, NS) if el is not None else None
            return e is not None and e.get(q("val")) not in ("nil", "none") and e.get(q("sz"), "1") not in ("0",)
        cells = list(t.iter(q("tc"))); boxed = 0
        for c in cells:
            tcb = c.find("w:tcPr/w:tcBorders", NS)
            sides = {s: (vis(tcb, s) if tcb is not None and tcb.find("w:" + s, NS) is not None else vis(tb, s)) for s in ("top", "bottom", "left", "right")}
            if tcb is None and tb is not None:
                sides["left"] = sides["left"] or vis(tb, "insideV"); sides["right"] = sides["right"] or vis(tb, "insideV")
            if sides["left"] and sides["right"]: boxed += 1
        if len(cells) == 1:
            boxes += 1
        elif cells and boxed / len(cells) > 0.5:
            gridded.append(ti)
        if len(t.findall(q("tr"))) > 12: big.append(ti)
    if gridded and not a.brand: add("error", "table-grid", f"{len(gridded)} of {len(tables)} tables have full cell borders (tables {', '.join(map(str, gridded[:6]))}{'...' if len(gridded) > 6 else ''}); use hairlines above, below and between rows only, no vertical lines")
    if boxes: add("warn", "boxed-text", f"{boxes} single-cell table(s) used as a box; use an indented quote paragraph with a thin left rule")
    if big: add("warn", "table-size", f"{len(big)} table(s) with more than 12 rows; consider a list or splitting it")
    if len(tables) > 4: add("warn", "table-count", f"{len(tables)} tables; a table is for comparing, not for storing prose")

    # page margins (driven by spec.json)
    sp = body.find(".//w:sectPr/w:pgMar", NS)
    if sp is not None and not a.brand:
        m_cfg = SPEC_DATA["page"]["margin_in"]
        for k in ("top", "bottom", "left", "right"):
            v = sp.get(q(k)); want = int(round(m_cfg[k] * 1440))
            if v and abs(int(v) - want) > 120: add("warn", "margins", f"{k} margin is {int(v)/1440:.2f} in; the style uses {want/1440:.2f} in"); break

    # heading spacing asymmetry (more space above than below for Gestalt proximity)
    if sty is not None and not a.brand:
        for hid in ("Heading1", "Heading2", "Heading3"):
            hs = styles.get(hid)
            if hs is None: continue
            spc = hs.find("w:pPr/w:spacing", NS)
            if spc is not None:
                bef = int(spc.get(q("before"), "0"))
                aft = int(spc.get(q("after"), "0"))
                if bef <= aft:
                    add("warn", "heading-spacing", f"{style_name(hid)} has space_before ({bef/20:g} pt) <= space_after ({aft/20:g} pt); headings need more space above than below")

    # type sizes (from spec.json)
    if not a.brand:
        dflt = next((sid for sid, s in styles.items() if s.get(q("type")) == "paragraph" and s.get(q("default")) in ("1", "true")), "Normal")
        dd_sz = sty.find("w:docDefaults/w:rPrDefault/w:rPr/w:sz", NS) if sty is not None else None
        base_sz = int(dd_sz.get(q("val"))) / 2 if dd_sz is not None else 10.0
        def style_sz(sid):
            s = styles.get(sid); hops = 0
            while s is not None and hops < 8:
                e = s.find("w:rPr/w:sz", NS)
                if e is not None: return int(e.get(q("val"))) / 2
                b = s.find(q("basedOn")); s = styles.get(b.get(q("val"))) if b is not None else None; hops += 1
            return None
        def run_sz(r, p):
            e = r.find("w:rPr/w:sz", NS)
            if e is not None: return int(e.get(q("val"))) / 2
            rs, pe = r.find("w:rPr/w:rStyle", NS), p.find("w:pPr/w:pStyle", NS)
            return (style_sz(rs.get(q("val"))) if rs is not None else None) or style_sz(pe.get(q("val")) if pe is not None else dflt) or base_sz
        def tally_sz(ps):   # words set in each size
            out_ = {}
            for p in ps:
                for r in p.iter(q("r")):
                    n = len(text_of(r).split())
                    if n: z = run_sz(r, p); out_[z] = out_.get(z, 0) + n
            return out_
        is_title = lambda p: "title" in style_name(pstyle(p)).lower() and "subtitle" not in style_name(pstyle(p)).lower()
        is_code_p = lambda p: style_name(pstyle(p)).lower() == "code"
        bt = tally_sz([p for p in paras if not in_table(p) and not level(p) and not is_title(p) and not is_code_p(p)])
        if bt:
            dom = max(bt, key=bt.get)
            if dom != SIZES["body"]: add("error", "size", f"body text is {dom:g} pt; the style sets {SIZES['body']:g} pt")
        off = []
        for p in paras:
            want = SIZES["title"] if is_title(p) else SIZES.get(level(p))
            got = tally_sz([p])
            if want and got and max(got, key=got.get) != want: off.append(f"\"{text_of(p).strip()[:30]}\" is {max(got, key=got.get):g} pt, not {want:g}")
        if off: add("warn", "size", f"{len(off)} heading(s) off the type scale, e.g. {off[0]}")


    # ================= COPY CHECKS =================
    body_paras = [p for p in paras if not in_table(p) and not level(p) and "title" not in style_name(pstyle(p)).lower() and text_of(p).strip()]
    body_text = " ".join(text_of(p) for p in body_paras)
    all_text = " ".join(text_of(p) for p in paras if not (a.copy_skip_tables and in_table(p)))

    # banned words
    allow = {w.lower() for w in a.allow_word}
    def count_word(w): return len(re.findall(r"(?<![\w-])" + re.escape(w) + r"(?![\w-])", all_text, re.I))
    hits = {w: n for w in BANNED_WORDS if w not in allow and (n := count_word(w))}
    if hits:
        add("error", "banned-word", f"{sum(hits.values())} banned word(s): " + ", ".join(f"{w} x{n}" for w, n in sorted(hits.items(), key=lambda x: -x[1])[:10]))
    lit = {w: n for w in LITERAL_WORDS if w not in allow and (n := count_word(w))}
    if lit: add("warn", "literal-word", f"{sum(lit.values())} word(s) that are often AI filler but can be literal: " + ", ".join(f"{w} x{n}" for w, n in lit.items()) + "; rewrite, or pass --allow-word if the sense is literal")
    clus = {w: n for w in CLUSTER_WORDS if w not in allow and (n := count_word(w))}
    if len(clus) >= 4 or sum(clus.values()) >= max(6, total_words * 0.01):
        add("warn", "word-cluster", f"{len(clus)} stock words that AI text overuses together: " + ", ".join(f"{w} x{n}" for w, n in sorted(clus.items(), key=lambda x: -x[1])[:8]))
    # banned phrases and structures
    ph = []
    for rx in BANNED_PHRASES:
        for m in re.finditer(rx, all_text, re.I | re.M):
            ph.append(m.group(0).strip()[:50])
    if ph: add("error", "banned-phrase", f"{len(ph)} banned phrase/structure(s), e.g. " + "; ".join(f"\"{x}\"" for x in ph[:5]))
    fill = {w: len(re.findall(r"\b" + w + r"\b", all_text, re.I)) for w in FILLER_WORDS}
    fill = {w: n for w, n in fill.items() if n}
    if sum(fill.values()) >= 3: add("warn", "filler", f"{sum(fill.values())} filler adverbs: " + ", ".join(f"{w} x{n}" for w, n in fill.items()))
    ft = FILLER_TRANSITIONS.findall(all_text)
    if len(ft) >= 2: add("warn", "filler-transition", f"{len(ft)} sentences open with a filler transition ({', '.join(sorted({x.lower() for x in ft}))}); start with the point")
    hed = sum(len(re.findall(re.escape(h), all_text, re.I)) for h in HEDGES)
    if total_words and hed / total_words * 1000 > 3: add("warn", "hedges", f"{hed} hedges ({hed / total_words * 1000:.1f} per 1,000 words); commit, or say once what is uncertain and why")
    if "!" in all_text: add("error", "exclamation", f"{all_text.count('!')} exclamation mark(s)")
    semis = all_text.count(";")
    if total_words and semis / total_words * 1000 > 3: add("warn", "semicolons", f"{semis} semicolons; use a period")

    # headings followed by a subtitle, tagline, or section intro
    subtitles, intros = [], []
    for i, p in enumerate(paras[:-1]):
        sname = style_name(pstyle(p)).lower()
        if not (level(p) or "title" in sname): continue
        nxt = paras[i + 1]
        if in_table(nxt) or level(nxt) or text_of(nxt).strip() == "": continue
        t = text_of(nxt).strip(); nw = len(t.split()); ns = style_name(pstyle(nxt)).lower()
        t_nocite = re.sub(r"(\s*\[[^\]]{1,20}\])+\s*$", "", t).rstrip("\u201d\u2019\"')]")
        if re.match(r"^(to|from|cc|bcc|subject|re|date):\s", t, re.I): continue
        runs = [r for r in nxt.iter(q("r")) if text_of(r).strip()]
        all_italic = bool(runs) and all(run_flag(r, "i") for r in runs)
        if "subtitle" in ns or (nw <= 14 and not t_nocite.endswith((".", "?", "!", ":")) and not is_list(nxt)) or (all_italic and nw <= 40 and not is_list(nxt)):
            subtitles.append(f"{text_of(p).strip()[:30]} / {t[:40]}")
        elif INTRO_RE.search(t):
            intros.append(f"{text_of(p).strip()[:30]} / {t[:40]}")
    if subtitles: add("error", "subtitle", f"{len(subtitles)} heading(s) followed by a subtitle, tagline or italic line, e.g. \"{subtitles[0]}\"; delete it or fold the fact into the first sentence")
    if intros: add("error", "section-intro", f"{len(intros)} section intro(s) that announce instead of say, e.g. \"{intros[0]}\"")
    if any(text_of(p).strip() for p in paras if "subtitle" in style_name(pstyle(p)).lower()): add("error", "subtitle", "document uses the Subtitle style; the style has none")

    META_LABEL = re.compile(r"^(prepared (by|for)|status|date|author|version|owner|updated|last updated|created|written)\b[^.]{0,30}:", re.I)
    _MON = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|mon|tue|wed|thu|fri|sat|sun)[a-z]*\.?"
    META_SHORT = re.compile(r"^(?:(?:prepared|written|compiled|drafted|created|updated|last updated)\s+(?:by|for|on|as of|\d|%s\s)" % _MON +
                            r"|draft\b\s*(?:$|[.,:;(\u2014\u2013-]|for\b|v\d|version\b|\d|as of\b|only\b|copy\b)" +
                            r"|(?:version|v)\s*\d[\d.]*\s*(?:$|[,;:(|\u2014\u2013-]))", re.I)
    META_FROM = re.compile(r"^From [A-Z][\w.'\u2019-]+(?: [A-Z][\w.'\u2019-]+){1,2},")   # "From Cohen Coolidge, outgoing treasurer"
    metas = []
    for p in body_paras[:3]:
        t = text_of(p).strip(); nw = len(t.split())
        if META_LABEL.match(t) or ((META_SHORT.match(t) or META_FROM.match(t)) and nw <= 30): metas.append(t[:50])
    if metas: add("error", "meta-line", f"meta/status line at the top, e.g. \"{metas[0]}\"; the reader does not need it")
    # label: value lines and thin sections
    labels = [text_of(p).strip()[:40] for p in body_paras if not is_list(p) and re.match(r"^[A-Z][\w&/'\u2019-]*(?: [\w&/'\u2019-]+){0,2}:\s+\S", text_of(p).strip()) and not re.match(r"^(To|From|Cc|Bcc|Subject|Re|Date|Note|Source|Sources):", text_of(p).strip()) and len(text_of(p).split()) < 40]
    if labels: add("warn", "label-line", f"{len(labels)} \"Label: value\" line(s), e.g. \"{labels[0]}\"; write a sentence or use a table")
    thin, cur, cur_h, cur_has_table = [], 0, None, False
    for p in paras:
        if level(p):
            if cur_h is not None and cur < 30 and not cur_has_table: thin.append(cur_h)
            cur_h, cur, cur_has_table = text_of(p).strip()[:40], 0, False
        elif cur_h is not None:
            cur += len(text_of(p).split())
            if in_table(p): cur_has_table = True
    if cur_h is not None and cur < 30 and not cur_has_table: thin.append(cur_h)
    if thin: add("warn", "thin-section", f"{len(thin)} section(s) under 30 words, e.g. \"{thin[0]}\"; merge into the neighbour")

    # rhythm and triples
    sents = [x for x in re.split(r"(?<=[.?!])\s+", body_text) if len(x.split()) > 1]
    if len(sents) >= 15:
        import statistics
        lens = [len(x.split()) for x in sents]; cv = statistics.pstdev(lens) / (sum(lens) / len(lens))
        if cv < 0.38: add("warn", "rhythm", f"sentence lengths are uniform (variation {cv:.2f}); mix short and long")
    triples = len(re.findall(r"\b[\w'-]+(?: [\w'-]+)?, [\w'-]+(?: [\w'-]+)?,? and [\w'-]+\b", body_text))
    if total_words and triples / max(total_words, 1) * 1000 > 6: add("warn", "triples", f"{triples} three-item runs; the rule of three is a tell")
    nums = len(re.findall(r"\d", body_text))
    if total_words > 300 and nums < total_words / 120: add("warn", "concrete", "very few numbers or dates; add the figure or cut the claim")
    # ================= RUBRIC (cut), TYPOGRAPHY, PAGE FURNITURE =================
    ABBR = ["U.S.", "e.g.", "i.e.", "vs.", "Mr.", "Mrs.", "Ms.", "Dr.", "St.", "No.", "Inc.", "approx.", "etc.", "a.m.", "p.m.", "Jr.", "Sr.", "D.C."]
    def sentences(t):
        for i, ab in enumerate(ABBR): t = t.replace(ab, f"\x01{i}\x02")
        parts = re.split(r"(?<=[.?!])[\"\u201d\u2019')\]]*\s+(?=[A-Z\u201c\"(\[0-9$])", t.strip())
        out = []
        for x in parts:
            x = re.sub(r"\x01(\d+)\x02", lambda m: ABBR[int(m.group(1))], x)
            if x.strip(): out.append(x.strip())
        return out
    STOP = set("the a an of and or to in on for with by at from as is are was were be it its this that these those your our their".split())
    def toks(t): return [w for w in re.findall(r"[a-z0-9']+", t.lower()) if w not in STOP]
    prose = [p for p in body_paras if not is_list(p)]
    items = [p for p in body_paras if is_list(p)]
    prose_text = " ".join(text_of(p) for p in prose)
    all_sents = [(p, x) for p in prose for x in sentences(text_of(p))]
    slens = [len(x.split()) for _, x in all_sents]
    avg_s = (sum(slens) / len(slens)) if slens else 0
    long_s = [x for _, x in all_sents if len(x.split()) > 40]
    cand = {}   # paragraph element -> [reasons]
    def flag(p, why): cand.setdefault(id(p), [p, []])[1].append(why)

    # --- type: dense reference documents get a gentler cut target and a bigger heading budget
    digits = len(re.findall(r"\d", all_text)); tbl_words = sum(len(text_of(p).split()) for p in paras if in_table(p))
    d100 = digits / max(total_words, 1) * 100
    nlinks = len(list(body.iter(q("hyperlink")))); list_share = len(items) / max(len(body_paras), 1)
    dense = d100 >= 15.0 or list_share >= 0.4 or nlinks / max(total_words, 1) * 500 >= 5 or tbl_words / max(total_words, 1) >= 0.30 or len(tables) >= 6
    doc_type = a.type if a.type != "auto" else ("reference" if dense else "narrative")

    # --- sentence and paragraph limits
    if avg_s > 22: add("warn", "sentence-length", f"average sentence is {avg_s:.0f} words; aim for 12 to 20")
    if len(long_s) >= 1 and (len(long_s) >= 3 or any(len(x.split()) > 55 for x in long_s)):
        add("warn", "long-sentence", f"{len(long_s)} sentence(s) over 40 words, e.g. \"{long_s[0][:60]}...\"; split it")
    longp = []
    for p in prose:
        t = text_of(p); ns = len(sentences(t)); nw = len(t.split())
        if ns > 5 or nw > 120: longp.append(t[:50]); flag(p, f"long paragraph ({ns} sentences, {nw} words)")
    if longp: add("warn", "paragraph-length", f"{len(longp)} paragraph(s) over 5 sentences or 120 words, e.g. \"{longp[0]}...\"; one idea per paragraph")
    if len(slens) >= 20:
        flat = sum(1 for n in slens if 8 <= n <= 20) / len(slens)
        if flat >= 0.85: add("warn", "flat-rhythm", f"{flat:.0%} of sentences are 8 to 20 words; add a very short one and a longer one")

    # --- heading budget per 500 words
    nheads = len([p for p in heads if "title" not in style_name(pstyle(p)).lower()])
    if total_words >= 200:
        per500 = nheads / total_words * 500; budget = 5.0 if doc_type == "reference" else 3.0
        if nheads <= 4: pass
        elif per500 > budget * 2: add("error", "heading-budget", f"{nheads} headings in {total_words} words ({per500:.1f} per 500; budget {budget:.0f} for a {doc_type} document); merge sections")
        elif per500 > budget: add("warn", "heading-budget", f"{nheads} headings in {total_words} words ({per500:.1f} per 500; budget {budget:.0f} for a {doc_type} document); merge sections")
    tcase = []
    for p in heads:
        words = [w for w in re.findall(r"[A-Za-z][A-Za-z'-]*", text_of(p))]
        content = [w for w in words[1:] if w.lower() not in STOP and len(w) > 2 and not w.isupper()]
        if len(words) >= 3 and len(content) >= 2 and "," not in text_of(p) and sum(1 for w in content if w[0].isupper()) / len(content) >= 0.75: tcase.append(text_of(p).strip()[:50])
    if len(tcase) >= 2 or (tcase and len(tcase) == len(heads)): add("warn", "title-case-heading", f"{len(tcase)} Title Case heading(s), e.g. \"{tcase[0]}\"; use sentence case")

    # --- lead-sentence test, heading echo, repeats, vague paragraphs
    WEAK = re.compile(r"^(so|and|but|also|plus|now|well|basically|honestly|overall|however|additionally|furthermore|moreover|in addition|first of all|okay|ok|here|below|above|as (we|you|i|mentioned|noted|discussed|a result)|it (is|\u2019s|'s) (important|worth|clear|no secret)|there (is|are) (many|several|a number|various|some)|when it comes)\b", re.I)
    weak = []
    for p in prose:
        ss = sentences(text_of(p))
        if ss and (WEAK.match(ss[0]) or ss[0].endswith("?")): weak.append(ss[0][:50]); flag(p, "weak lead sentence: " + ss[0][:50])
    if weak: add("warn", "weak-lead", f"{len(weak)} paragraph(s) open with a filler, a question or a connective, e.g. \"{weak[0]}\"; lead with the claim")
    echoes, cur_head = [], None
    for i, p in enumerate(paras):
        if level(p): cur_head = (text_of(p).strip(), True); continue
        if cur_head and cur_head[1] and not in_table(p) and text_of(p).strip():
            h = toks(cur_head[0]); ss = sentences(text_of(p)); first = ss[0] if ss else ""
            ft = toks(first)
            if h and ft and (re.sub(r"\W+", " ", first.lower()).startswith(re.sub(r"\W+", " ", cur_head[0].lower()).strip()) or (len(ft) <= 12 and len(set(h) & set(ft)) / len(set(h) | set(ft)) >= 0.6)):
                echoes.append(cur_head[0][:30]); flag(p, "first sentence restates the heading")
            cur_head = (cur_head[0], False)
    if echoes: add("warn", "heading-echo", f"{len(echoes)} section(s) whose first sentence restates the heading, e.g. \"{echoes[0]}\"; start with new information")
    seen, repeats = {}, []
    norm = [(re.sub(r"[^a-z0-9 ]", "", x.lower()), x) for _, x in all_sents if len(x.split()) >= 8]
    for k, x in norm:
        if k in seen: repeats.append(x[:60])
        seen[k] = x
    if len(norm) <= 1200:
        sets = [(set(k.split()), x) for k, x in norm]
        for i in range(len(sets)):
            for j in range(i + 1, len(sets)):
                a1, a2 = sets[i][0], sets[j][0]
                if sets[i][1] != sets[j][1] and len(a1 & a2) / max(len(a1 | a2), 1) >= 0.7: repeats.append(sets[j][1][:60])
    if repeats: add("warn", "repeat", f"{len(repeats)} sentence(s) say what another already said, e.g. \"{repeats[0]}...\"; keep the first")
    vague = []
    for p in prose:
        t = text_of(p); nw = len(t.split())
        if nw >= 25 and not re.search(r"\d", t) and len(re.findall(r"(?<![.?!]\s)(?<!^)\b[A-Z][a-z]{2,}", t)) <= 1:
            vague.append((p, t[:50]))
    if len(vague) >= 3 and len(vague) / max(len(prose), 1) >= 0.25:
        for vp, _ in vague: flag(vp, "no number, name or date: would the reader miss it?")
        add("warn", "vague", f"{len(vague)} of {len(prose)} paragraphs have no number, name or date; add the specific or cut")
    for p in prose:
        t = text_of(p)
        if len(re.findall(r"\b(%s)\b" % "|".join(FILLER_WORDS), t, re.I)) >= 2: flag(p, "filler words")
        if INTRO_RE.search(t.strip()): flag(p, "announces instead of says")
    nominal = len(re.findall(r"\b\w{5,}(?:tion|sion|ment|ness|ity|ance|ence)s?\b", prose_text, re.I)); nwp = max(len(prose_text.split()), 1)
    if nwp > 300 and nominal / nwp > 0.06: add("warn", "noun-chains", f"{nominal / nwp:.0%} of words are abstract nouns (-tion, -ment, -ity); use verbs")

    # --- lists
    ilens = [len(text_of(p).split()) for p in items]
    if any(n > 45 for n in ilens): add("warn", "long-list-item", f"{sum(1 for n in ilens if n > 45)} list item(s) over 45 words; make them paragraphs")
    if len(items) >= 4 and sum(1 for n in ilens if n <= 4) / len(ilens) >= 0.8 and not any(re.search(r"\d", text_of(p)) for p in items):
        add("warn", "bare-list", "list of bare phrases; write full sentences or cut the list")
    if re.search(r"(?<!\w)#[A-Za-z]\w+", all_text): add("warn", "hashtag", "hashtags in a document")

    # --- typography Docs can do (skip Code paragraphs and inline mono runs)
    mono_fam = SPEC_DATA["fonts"]["mono"]["family"]
    def code_like(p):
        sn = style_name(pstyle(p)).lower()
        return sn == "code" or ("quote" in sn and bool(re.search(r"\{|^\s*(python3?|soffice|\$) |^\s*[a-z_]+:\s", text_of(p))))
    def non_code_text(p):
        out_r = []
        for r in p.iter(q("r")):
            rf = r.find("w:rPr/w:rFonts", NS)
            if rf is not None and (rf.get(q("ascii")) == mono_fam or rf.get(q("hAnsi")) == mono_fam):
                out_r.append("CODE")
                continue
            out_r.append(text_of(r))
        return "".join(out_r)
    plain = " ".join(non_code_text(p) for p in paras if not code_like(p))
    sq = plain.count('"') + len(re.findall(r"(?<=\w)'|'(?=\w)", plain)) + plain.count("'")
    if sq: add("error" if sq >= 3 else "warn", "straight-quotes", f"{sq} straight quote/apostrophe mark(s); use curly quotes (\u201c \u201d \u2019)")
    rng = re.findall(r"(?<![\d\-/.:])\d{1,4}-\d{1,4}(?![\d\-/.:])", plain)
    if rng: add("warn", "en-dash", f"{len(rng)} number range(s) with a hyphen, e.g. \"{rng[0]}\"; use an en dash (\u2013)")
    sp_h = re.findall(r"\s(?:-|--)\s", plain)
    if sp_h: add("warn", "dash", f"{len(sp_h)} spaced hyphen(s) used as a dash; use a comma, a period or an en dash in a range")
    if "..." in plain: add("warn", "ellipsis", "three dots; use the ellipsis character (\u2026) or cut")
    nb = re.findall(r"\d (?:AM|PM|am|pm|GB|MB|KB|TB|kg|km|mi|ft|lb|oz|min|hrs?|sec|ms|px|pt|mph)\b", plain)
    if nb: add("warn", "nbsp", f"{len(nb)} number(s) separated from the unit by a normal space, e.g. \"{nb[0]}\"; use a non-breaking space")
    if re.search(r"[^\S\n]{2,}", plain): add("warn", "double-space", "double spaces; use one")
    raw = re.findall(r"https?://\S+|\bwww\.\S+", plain)
    if raw: add("error", "raw-url", f"{len(raw)} raw URL(s) in the text, e.g. \"{raw[0][:50]}\"; show a descriptive link label (the domain name at minimum)")
    generic = [text_of(h).strip() for h in body.iter(q("hyperlink")) if text_of(h).strip().lower() in ("here", "link", "this", "click here", "this link", "read more", "more", "source", "website")]
    if generic: add("warn", "link-text", f"{len(generic)} link(s) labelled \"{generic[0]}\"; name the destination")
    def tab_rows(t): return [[c for c in r.findall(q("tc"))] for r in t.findall(q("tr"))]
    NUMC = re.compile(r"^[\s$\u20ac\u00a3~\u2248+\u2212-]*[\d.,]+\s*(%|x|[KMB]|k|billion|million|thousand)?\s*$")
    misal = 0
    for t in tables:
        rws = tab_rows(t)
        if len(rws) < 3: continue
        for ci in range(len(rws[0])):
            col = [text_of(r[ci]).strip() for r in rws[1:] if ci < len(r)]
            col = [c for c in col if c]
            if len(col) >= 2 and all(NUMC.match(c) and re.search(r"\d", c) for c in col):
                jcs = [(r[ci].find(".//" + q("jc")).get(q("val")) if r[ci].find(".//" + q("jc")) is not None else "left") for r in rws[1:] if ci < len(r) and text_of(r[ci]).strip()]
                if any(j not in ("right", "end") for j in jcs): misal += 1
    if misal: add("warn", "table-align", f"{misal} numeric table column(s) not right-aligned")

    # --- page furniture
    names = zf.namelist()
    has_pagenum = any(re.search(r"instrText[^>]*>[^<]*PAGE|fldSimple[^>]*PAGE|fldCode[^>]*PAGE", zf.read(n).decode("utf8", "ignore")) for n in names if n.startswith("word/footer"))
    if total_words >= SPEC_DATA["footer"]["min_words"] and not has_pagenum and not a.brand: add("warn", "page-number", "no page number in the footer; a document this long needs one")
    for n in names:
        if n.startswith("word/header"):
            ht = "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", zf.read(n).decode("utf8", "ignore"))).strip()
            if ht: add("warn", "running-header", f"running header \"{ht[:40]}\"; the style has none"); break
    for p in paras[:6]:
        if p.find(".//" + q("br")) is not None and any(b.get(q("type")) == "page" for b in p.iter(q("br"))) or p.find("w:pPr/w:pageBreakBefore", NS) is not None:
            add("warn", "cover-page", "page break near the top; no cover page, the title starts the first page"); break
    if any(re.fullmatch(r"(table of )?contents", text_of(h).strip().lower()) for h in heads) and total_words < 6000: add("warn", "toc", "table of contents in a short document; Docs shows an outline already")
    titles = [p for p in paras if "title" in style_name(pstyle(p)).lower() and text_of(p).strip()]
    if not titles and total_words >= 300: add("warn", "no-title", "no Title-style paragraph; the first line should be the title")
    for t in titles[:1]:
        tt = text_of(t).strip()
        if len(tt.split()) > 10: add("warn", "long-title", f"title is {len(tt.split())} words; keep it under 10")
        if tt.endswith("."): add("warn", "title-period", "title ends with a period")
    sec = body.find(".//w:sectPr", NS)
    if sec is not None and not a.brand:
        pw, pg = sec.find("w:pgSz", NS), sec.find("w:pgMar", NS)
        nsz = None
        if sty is not None:
            ns_ = styles.get("Normal"); e = ns_.find(".//w:sz", NS) if ns_ is not None else None
            dd = sty.find(".//w:docDefaults//w:sz", NS)
            nsz = int((e if e is not None else dd).get(q("val"))) / 2 if (e is not None or dd is not None) else None
        if pw is not None and pg is not None and nsz:
            width_pt = (int(pw.get(q("w"))) - int(pg.get(q("left"), 0)) - int(pg.get(q("right"), 0))) / 20
            cpl = width_pt / (nsz * SPEC_DATA["fonts"]["body"]["avg_char_em"])
            lo_cpl, hi_cpl = SPEC_DATA["page"]["cpl_warn_min"], SPEC_DATA["page"]["cpl_warn_max"]
            if cpl > hi_cpl or cpl < lo_cpl:
                add("warn", "measure", f"about {cpl:.0f} characters per line at {nsz:g} pt; aim for {lo_cpl} to {hi_cpl} (side margins of {SPEC_DATA['page']['margin_in']['left']:g} in at {SIZES['body']:g} pt)")

    # --- facts kept (needs --original)
    NUM = re.compile(r"\$?\d[\d,]*(?:\.\d+)?%?")
    def facts(zdoc):
        pt = " ".join(text_of(x) for x in zdoc.iter(q("p"))).replace("\u00a0", " ")
        nums = {m.group(0).replace(",", "").lstrip("$").rstrip("%") for m in NUM.finditer(pt)}
        names = {m.group(0) for m in re.finditer(r"(?<![.?!]\s)(?<!^)\b[A-Z][a-z]{3,}\b", pt)}
        return nums, names
    cut_info = None
    if a.original:
        try:
            ozf = zipfile.ZipFile(a.original); odoc = etree.fromstring(ozf.read("word/document.xml"))
            ow = sum(len(text_of(p).split()) for p in odoc.iter(q("p")))
            ow_tbl = sum(len(text_of(p).split()) for p in odoc.iter(q("p")) if (lambda x: any(y.tag == q("tc") for y in x.iterancestors()))(p))
            cut = 1 - total_words / ow if ow else 0
            lo, hi = (0.30, 0.50) if doc_type == "narrative" else (0.10, 0.30)
            cut_info = {"original_words": ow, "words": total_words, "cut": round(cut, 3), "type": doc_type, "target": [lo, hi]}
            msg = f"{ow} -> {total_words} words, cut {cut:.0%} (target for a {doc_type} document is {lo:.0%} to {hi:.0%})"
            if cut < lo: add("warn", "cut-ratio", msg + "; check what else can go")
            elif cut > hi + 0.20: add("warn", "cut-ratio", msg + "; this is a deep cut, confirm no facts were lost")
            else: add("info", "cut-ratio", msg)
            on, oc = facts(odoc); nn, nc = facts(doc)
            miss_n = sorted(on - nn, key=lambda x: (len(x), x)); miss_c = sorted(oc - nc)
            cut_info["figures_dropped"] = len(miss_n); cut_info["names_dropped"] = len(miss_c)
            if miss_n: add("warn", "facts-dropped", f"{len(miss_n)} figure(s) in the original are not in this version: " + ", ".join(miss_n[:12]) + "; confirm each cut was deliberate")
            if miss_c: add("info", "names-dropped", f"{len(miss_c)} capitalised name(s) in the original are not in this version: " + ", ".join(miss_c[:12]))
        except Exception as e:
            add("warn", "cut-ratio", f"could not read original: {e}")
    # --- cognitive & layer-cake comprehension checks (NN/G, readability, passive voice, BLUF)
    generic_h = [text_of(h).strip() for h in heads if re.sub(r"[^a-z ]", "", text_of(h).strip().lower()).strip() in GENERIC_HEADINGS]
    if len(generic_h) >= 2:
        add("warn", "generic-heading", f"{len(generic_h)} generic topic-label heading(s), e.g. \"{generic_h[0]}\"; use descriptive claim headings for layer-cake scanning")
    fk_grade = flesch_kincaid_grade(prose_text, len(all_sents))
    if doc_type == "narrative" and total_words >= 200 and fk_grade > 14.5:
        add("warn", "readability", f"Flesch-Kincaid grade is {fk_grade} (dense prose); aim for 9 to 13 on narrative docs")
    passive_sents = sum(1 for _, s in all_sents if PASSIVE_RE.search(s))
    passive_pct = round(passive_sents / max(len(all_sents), 1) * 100, 1)
    if len(all_sents) >= 10 and passive_pct > 22.0:
        add("warn", "passive-voice", f"{passive_pct:.0f}% of sentences use passive voice ({passive_sents}/{len(all_sents)}); name the actor")
    if a.outline:
        print(f"Layer-Cake Outline: {shown} ({total_words} words, FK grade {fk_grade})")
        cur_w = 0
        sections = []
        for p in paras:
            if "title" in style_name(pstyle(p)).lower() and text_of(p).strip():
                sections.append((0, text_of(p).strip(), 0))
            elif level(p):
                if sections:
                    sections[-1] = (sections[-1][0], sections[-1][1], cur_w)
                cur_w = 0
                sections.append((level(p), text_of(p).strip(), 0))
            else:
                cur_w += len(text_of(p).split())
        if sections:
            sections[-1] = (sections[-1][0], sections[-1][1], cur_w)
        for lvl, txt, wc in sections:
            prefix = "TITLE: " if lvl == 0 else ("  " * (lvl - 1) + f"H{lvl}: ")
            flag_g = "  [generic]" if lvl > 0 and re.sub(r"[^a-z ]", "", txt.lower()).strip() in GENERIC_HEADINGS else ""
            print(f"  {prefix}{txt} ({wc}w){flag_g}")
        return 0

    metrics = {"type": doc_type, "headings_per_500": round(nheads / max(total_words, 1) * 500, 1), "avg_sentence": round(avg_s, 1),
               "longest_sentence": max(slens) if slens else 0, "fk_grade": fk_grade, "passive_pct": passive_pct,
               "digits_per_100_words": round(d100, 1), "table_share": round(tbl_words / max(total_words, 1), 2), "links_per_500": round(nlinks / max(total_words, 1) * 500, 1), "list_share": round(list_share, 2)}
    add("info", "word-count", f"{total_words} words")
    add("info", "metrics", ", ".join(f"{k} {v}" for k, v in metrics.items()))

    errors = [o for o in out if o["severity"] == "error"]; warns = [o for o in out if o["severity"] == "warn"]
    summary = {"file": shown, "words": total_words, "paragraphs": len(paras), "tables": len(tables), "heading_levels": levels,
               "errors": len(errors), "warnings": len(warns), "pass": not errors, "cut": cut_info, "metrics": metrics}
    if a.json:
        print(json.dumps({"summary": summary, "findings": out}, indent=2))
    else:
        print(f"{shown}: {total_words} words, {len(paras)} paragraphs, {len(tables)} tables, heading levels {levels or 'none'}")
        for o in sorted(out, key=lambda o: ("error", "warn", "info").index(o["severity"])):
            print(f"  {o['severity'].upper():5} {o['rule']:16} {o['message']}")
        if a.candidates and cand:
            print("  candidates to cut or rewrite:")
            for pp, why in list(cand.values())[:25]: print(f"    - {text_of(pp).strip()[:70]!r}: {'; '.join(dict.fromkeys(why))}")
        print(f"  => {'PASS' if not errors else 'FAIL'}: {len(errors)} error(s), {len(warns)} warning(s)")
    sys.exit(1 if errors else 0)

if __name__ == "__main__":
    main()
