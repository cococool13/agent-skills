"""Pure-Python markdown parser, spec loader, and typography helpers shared by build_docx.py, build_html.py, and check_doc.py.

Zero third-party dependencies so build_html.py runs directly under stdlib python3 without uv/python-docx.
"""
import json
import os
import re

_HERE = os.path.dirname(os.path.abspath(__file__))


def load_spec(path=None, preset="long-read"):
    """Load the single-source-of-truth typographic spec from spec.json, applying an optional preset."""
    import copy
    p = path or os.path.join(_HERE, "spec.json")
    with open(p, encoding="utf-8") as f:
        data = json.load(f)
    presets = data.get("presets") or {}
    if preset and preset in presets:
        ov = presets[preset]
        data = copy.deepcopy(data)
        if "page" in ov:
            for k, v in ov["page"].items():
                if k == "margin_in":
                    data["page"]["margin_in"].update(v)
                else:
                    data["page"][k] = v
        if "styles" in ov:
            for sname, svals in ov["styles"].items():
                if sname in data["styles"]:
                    data["styles"][sname].update(svals)
            # Keep list & quote body sizes/leading in sync with Normal
            nrm = data["styles"]["Normal"]
            for derived in ("List Bullet", "List Number", "Quote"):
                data["styles"][derived]["size_pt"] = nrm["size_pt"]
                data["styles"][derived]["leading"] = nrm["leading"]
        if "table" in ov:
            for k, v in ov["table"].items():
                if k == "cell_pad_pt":
                    data["table"]["cell_pad_pt"].update(v)
                else:
                    data["table"][k] = v
    return data


def rel_luminance(hex_color):
    """WCAG 2.2 relative luminance for a 6-digit hex RGB string."""
    r, g, b = (int(hex_color[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    lin = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast_ratio(hex1, hex2="FFFFFF"):
    """WCAG 2.2 contrast ratio between two 6-digit hex RGB colors."""
    l1, l2 = sorted((rel_luminance(hex1), rel_luminance(hex2)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


# ---------------------------------------------------------------- typography
NBSP = "\u00a0"
UNITS = r"AM|PM|am|pm|a\.m\.|p\.m\.|GB|MB|KB|TB|kg|km|mi|ft|lb|oz|min|mins|hr|hrs|sec|ms|px|pt|mph|seats|people|guests|days|weeks|months|years|hours|minutes|percent"
MONTHS = r"Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec|January|February|March|April|June|July|August|September|October|November|December"
PROTECT = re.compile(r"(https?://\S+|\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b|\b[\w-]+(?:\.[\w-]+)*\.(?:com|org|edu|net|io|ai|app|gov|ngo)(?:/\S*)?\b)")


def smarten(s):
    parts = PROTECT.split(s)
    for i in range(0, len(parts), 2):  # even parts are ordinary text
        t = parts[i]
        t = t.replace("...", "\u2026")
        t = re.sub(r"(?<![\d-])(\d{1,4})-(\d{1,4})(?![\d-])", "\\1\u2013\\2", t)
        t = re.sub(r'(^|[\s(\[{\u2014\u2013-])"', "\\1\u201c", t)
        t = t.replace('"', "\u201d")
        t = re.sub(r"(^|[\s(\[{\u2014\u2013-])'(?=\w)", "\\1\u2018", t)
        t = t.replace("'", "\u2019")
        t = re.sub(r"(\d) (%s)\b" % UNITS, "\\1" + NBSP + "\\2", t)
        t = re.sub(r"\b(%s)\.? (\d)" % MONTHS, lambda m: m.group(0).replace(" ", NBSP), t)
        t = re.sub(r"\b(Week|Section|Step|Table|Figure|No\.|Version|v) (\d)", lambda m: m.group(1) + NBSP + m.group(2), t)
        parts[i] = t
    return "".join(parts)


# ---------------------------------------------------------------- inline
INLINE = re.compile(r"(\*\*[^*]+\*\*|(?<![\w*])\*[^*\s][^*]*\*(?![\w*])|`[^`]+`|\[[^\]]+\]\([^)]+\)|https?://[^\s)\x00]+)")


def host_of(url):
    m = re.match(r"https?://(?:www\.)?([^/?#]+)", url)
    return m.group(1) if m else url


# ---------------------------------------------------------------- tables & blocks
NUMERIC = re.compile(r"^[\s$\u20ac\u00a3~\u2248+\u2212-]*[\d.,]+\s*(%|x|[KMB]|k|billion|million|thousand)?\s*$")


def is_numeric_cell(s):
    return bool(NUMERIC.match(s.strip())) and any(c.isdigit() for c in s)


def table_widths(rows, total=None, font_pt=None):
    spec = load_spec()
    if total is None:
        total = spec["page"]["column_in"]
    if font_pt is None:
        font_pt = spec["table"]["size_pt"]
    pad_in = (spec["table"]["cell_pad_pt"]["right"] + spec["table"]["cell_pad_pt"]["left"]) / 72.0
    n = len(rows[0])
    if n == 2 and max(len(r[0]) for r in rows) <= 24:
        return (total * 0.24, total * 0.76)

    clean = lambda s: re.sub(r"\]\([^)]*\)", "", s).replace("[", "").replace("`", "").replace("*", "")
    lens = [max(len(clean(r[i] if i < len(r) else "")) for r in rows) for i in range(n)]
    # Minimum width floor so short unbroken tokens (e.g. IAD-01, 142.4, $9,400) never split mid-token
    char_in = (font_pt * 0.60) / 72.0
    min_w = []
    for i in range(n):
        max_tok = 4
        for r in rows:
            cell = clean(r[i] if i < len(r) else "")
            for tok in cell.split():
                if len(tok) <= 14:
                    max_tok = max(max_tok, len(tok))
        min_w.append(min(total * 0.35, max_tok * char_in + pad_in + 0.08))

    if sum(min_w) >= total * 0.92:
        scale = (total * 0.92) / sum(min_w)
        min_w = [x * scale for x in min_w]

    rem = max(0.0, total - sum(min_w))
    raw = [max(4, min(l, 90)) ** 0.75 for l in lens]
    rw_sum = sum(raw) or 1.0
    return tuple(min_w[i] + rem * (raw[i] / rw_sum) for i in range(n))


NUMBERED = r"^(\d+[.)]|\d+(\.\d+)+[.)]?)\s+(?=\S)"


def split_row(line):
    line = line.strip().strip("|")
    cells = re.split(r"(?<!\\)\|", line)
    return [c.replace("\\|", "|").replace("<br>", " ").replace("<br/>", " ").strip() for c in cells]


def parse(md):
    """Markdown to a flat list of blocks: ("h1".."h4", text), ("p", text), ("bullet", text, indent),
    ("num", text, n), ("quote", text), ("code", text), ("row", [cells])."""
    lines = md.replace("\r\n", "\n").split("\n")
    items, para_buf, code_buf, in_code = [], [], [], False

    def flush_para():
        nonlocal para_buf
        if para_buf:
            text = ""
            for k, (t, hard) in enumerate(para_buf):
                text += t + ("" if k == len(para_buf) - 1 else ("\x00" if hard else " "))
            items.append(("p", text))
            para_buf = []

    def flush_code():
        nonlocal code_buf
        if code_buf:
            items.append(("code", "\n".join(code_buf)))
            code_buf = []

    for line in lines:
        s_ = line.strip()
        if s_.startswith("```"):
            flush_para()
            if in_code:
                flush_code()
            in_code = not in_code
            continue
        if in_code:
            code_buf.append(line.rstrip())
            continue
        if not s_:
            flush_para()
            continue
        if re.fullmatch(r"(-{3,}|\*{3,}|_{3,}|={3,})", s_):
            flush_para()
            continue
        if s_.startswith("|"):
            flush_para()
            items.append(("row", split_row(s_)))
            continue
        m = re.match(r"^(#{1,4})\s+(.*)$", s_)
        if m:
            flush_para()
            items.append(("h" + str(len(m.group(1))), m.group(2).strip()))
            continue
        m = re.match(r"^(\s*)([-*+])\s+(?:\[[ xX]\]\s+)?(.*)$", line)
        if m:
            flush_para()
            items.append(("bullet", m.group(3).strip(), len(m.group(1))))
            continue
        m = re.match(r"^(\s*)(\d+)[.)]\s+(.*)$", line)
        if m:
            flush_para()
            items.append(("num", m.group(3).strip(), int(m.group(2))))
            continue
        if s_.startswith(">"):
            flush_para()
            items.append(("quote", s_.lstrip("> ").strip()))
            continue
        if line.startswith("  ") and not para_buf and items and items[-1][0] in ("bullet", "num"):
            last = items[-1]
            items[-1] = (last[0], last[1] + " " + s_) + tuple(last[2:])
            continue
        para_buf.append((s_.rstrip("\\").rstrip() if s_.endswith("\\") else s_, line.endswith("  ") or s_.endswith("\\")))
    flush_para()
    if in_code:
        flush_code()
    return items


def table_rows(rows):
    return [r for r in rows if not all(re.fullmatch(r":?-{2,}:?", c.strip()) for c in r)]
