"""Pure-Python markdown parser and typography helpers shared by build_docx.py and build_html.py.

Zero third-party dependencies so build_html.py runs directly under stdlib python3 without uv/python-docx.
"""
import re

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


def table_widths(rows):
    n = len(rows[0])
    total = 6.0
    if n == 2 and max(len(r[0]) for r in rows) <= 24:
        return (total * 0.22, total * 0.78)  # label and value: the mockup's 22 percent
    lens = [max(len(re.sub(r"\]\([^)]*\)", "", r[i] if i < len(r) else "")) for r in rows) for i in range(n)]
    w = [max(8, min(l, 90)) ** 0.75 for l in lens]
    k = total / sum(w)
    return tuple(x * k for x in w)


NUMBERED = r"^(\d+[.)]|\d+(\.\d+)+[.)]?)\s+(?=\S)"


def split_row(line):
    line = line.strip().strip("|")
    cells = re.split(r"(?<!\\)\|", line)
    return [c.replace("\\|", "|").replace("<br>", " ").replace("<br/>", " ").strip() for c in cells]


def parse(md):
    """Markdown to a flat list of blocks: ("h1".."h4", text), ("p", text), ("bullet", text, indent),
    ("num", text, n), ("quote", text), ("row", [cells]). build_docx.py and build_html.py share this."""
    lines = md.replace("\r\n", "\n").split("\n")
    items, para_buf, in_code = [], [], False

    def flush_para():
        nonlocal para_buf
        if para_buf:
            text = ""
            for k, (t, hard) in enumerate(para_buf):
                text += t + ("" if k == len(para_buf) - 1 else ("\x00" if hard else " "))
            items.append(("p", text))
            para_buf = []

    for line in lines:
        s_ = line.strip()
        if s_.startswith("```"):
            flush_para()
            in_code = not in_code
            continue
        if in_code:
            if s_:
                items.append(("quote", s_))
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
    return items


def table_rows(rows):
    return [r for r in rows if not all(re.fullmatch(r":?-{2,}:?", c.strip()) for c in r)]
