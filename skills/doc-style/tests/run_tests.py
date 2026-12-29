#!/usr/bin/env python3
"""Regression tests for the doc-style v2 checker, builders, and spec.json single source of truth.

Usage:  python3 tests/run_tests.py [-v] [--update]
"""
from concurrent.futures import ThreadPoolExecutor
import json
import os
import re
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.dirname(HERE)
sys.path.insert(0, SK)
from md_parser import load_spec

SPEC = load_spec()
verbose = "-v" in sys.argv
update = "--update" in sys.argv


def run(cmd):
    return subprocess.run([sys.executable] + cmd, capture_output=True, text=True)


def to_docx(path, tmp, build_args, via="docx"):
    if not path.endswith(".md"):
        return path
    out = os.path.join(tmp, os.path.basename(path)[:-3] + "." + via)
    r = run([f"{SK}/build_{via}.py", path, out] + build_args)
    if r.returncode:
        raise SystemExit(f"build failed for {path}:\n{r.stderr}")
    return out


def check_case(c):
    # Some cases build the same fixture with different arguments.
    with tempfile.TemporaryDirectory() as tmp:
        f = f"{HERE}/fixtures/{c['file']}"
        d = to_docx(f, tmp, c.get("build", []), c.get("via", "docx"))
        args = [f"{SK}/check_doc.py", d, "--json"] + c.get("check", [])
        if c.get("original"):
            args += ["--original", f"{HERE}/fixtures/{c['original']}"]
        return json.loads(run(args).stdout)


cases = json.load(open(f"{HERE}/cases.json"))
failed = 0
with ThreadPoolExecutor(max_workers=8) as pool:
    for c, j in zip(cases, pool.map(check_case, cases), strict=True):
        sev = lambda s: sorted({x["rule"] for x in j["findings"] if x["severity"] == s})
        errs, warns, allr = sev("error"), sev("warn"), {x["rule"] for x in j["findings"]}
        problems = []
        if "pass" in c and j["summary"]["pass"] != c["pass"]:
            problems.append(f"pass={j['summary']['pass']}, expected {c['pass']}")
        problems += [f"missing error {x}" for x in c.get("errors", []) if x not in errs]
        problems += [f"unexpected error {x}" for x in c.get("no_errors", []) if x in errs]
        problems += [f"unexpected finding {x}" for x in c.get("no_findings", []) if x in allr]
        problems += [f"missing warning {x}" for x in c.get("warns", []) if x not in warns]
        if "max_errors" in c and j["summary"]["errors"] > c["max_errors"]:
            problems.append(f"{j['summary']['errors']} errors, max {c['max_errors']}")
        status = "ok  " if not problems else "FAIL"
        failed += bool(problems)
        print(f"{status} {c['name']}" + ("" if not problems else ": " + "; ".join(problems)))
        if verbose or update or problems:
            print(f"       errors {errs} | warns {warns} | words {j['summary']['words']}")

with tempfile.TemporaryDirectory() as tmp:
    # ---- builder & v2 spec invariants (driven directly by spec.json)
    md = os.path.join(tmp, "b.md")
    out = os.path.join(tmp, "b.docx")
    open(md, "w").write(
        "# Plan\n\n"
        "First paragraph with `inline_code(\"Il1O0\")`.\n\n"
        "## 2026 budget\n\n"
        "Body.\n\n"
        "```\n"
        "def check(x: str) -> bool:\n"
        "    return x != \"Il1O0\"\n"
        "```\n\n"
        "## 1. Overview\n\n"
        "- One.\n"
        "- Two.\n\n"
        "| Item | Cost |\n"
        "| --- | --- |\n"
        "| Room | 40 |\n"
        "| Host | 25 |\n\n"
        "Last, with a link to https://example.com/x.\n"
    )
    r = run([f"{SK}/build_docx.py", md, out])
    z = zipfile.ZipFile(out) if not r.returncode else None
    doc = z.read("word/document.xml").decode() if z else ""
    sty = z.read("word/styles.xml").decode() if z else ""
    num = z.read("word/numbering.xml").decode() if z else ""
    ft = z.read("word/fontTable.xml").decode() if (z and "word/fontTable.xml" in z.namelist()) else ""
    stgs = z.read("word/settings.xml").decode() if (z and "word/settings.xml" in z.namelist()) else ""
    odttfs = [n for n in (z.namelist() if z else []) if n.startswith("word/fonts/") and n.endswith(".odttf")]

    para = lambda text: next((p for p in re.findall(r"<w:p>.*?</w:p>", doc) if text in p), "")
    h1 = re.search(r'w:styleId="Heading1".*?</w:style>', sty, re.S)
    nrm = re.search(r'w:styleId="Normal".*?</w:style>', sty, re.S)
    code_st = re.search(r'w:styleId="Code".*?</w:style>', sty, re.S)

    body_fam = SPEC["fonts"]["body"]["family"]
    head_fam = SPEC["fonts"]["heading"]["family"]
    mono_fam = SPEC["fonts"]["mono"]["family"]
    h1_cfg = SPEC["styles"]["Heading 1"]
    nrm_cfg = SPEC["styles"]["Normal"]
    m_cfg = SPEC["page"]["margin_in"]
    nrm_mult_240 = int(round((nrm_cfg["leading"] / SPEC["fonts"]["body"]["natural_lh"]) * 240))

    checks = [
        ("a year in a heading is kept", "2026 budget" in doc),
        ("a heading number is stripped", ">Overview<" in doc and "1. Overview" not in doc),
        ("one-sided gap: paragraph above heading leaves 0 pt", 'w:after="0"' in para("First paragraph")),
        (
            f"Heading 1 uses {head_fam} {h1_cfg['size_pt']:g} pt with {h1_cfg['before_pt']} pt above and {h1_cfg['after_pt']} below",
            bool(h1) and all(x in h1.group(0) for x in (
                head_fam,
                f'w:before="{h1_cfg["before_pt"] * 20}"',
                f'w:after="{h1_cfg["after_pt"] * 20}"',
                f'<w:sz w:val="{int(h1_cfg["size_pt"] * 2)}"/>',
            )),
        ),
        (
            f"body uses {body_fam} {nrm_cfg['size_pt']:g} pt on {nrm_cfg['leading']:g} em leading",
            bool(nrm) and all(x in nrm.group(0) for x in (
                body_fam,
                f'<w:sz w:val="{int(nrm_cfg["size_pt"] * 2)}"/>',
                f'w:line="{nrm_mult_240}"',
            )),
        ),
        (
            f"Code style uses {mono_fam} and preserves literal quotes/arrows without smartening",
            bool(code_st) and mono_fam in code_st.group(0) and ('return x != &quot;Il1O0&quot;' in doc or 'return x != "Il1O0"' in doc),
        ),
        (
            f"inline code uses {mono_fam} without smartening",
            mono_fam in para("inline_code") and ('inline_code("Il1O0")' in doc or 'inline_code(&quot;Il1O0&quot;)' in doc),
        ),
        (
            "OOXML embedded fonts present for all 3 families",
            len(odttfs) >= 6 and "<w:embedTrueTypeFonts" in stgs and all(f in ft for f in (body_fam, head_fam, mono_fam)),
        ),
        ("the last list item leaves 14 pt", f'w:after="{SPEC["list"]["after_last_pt"] * 20}"' in para("Two.")),
        ("the paragraph after a table gets 18 pt above", f'w:before="{SPEC["table"]["space_after_pt"] * 20}"' in para("Last, with")),
        (
            f"the bullet is a round one in {body_fam}",
            bool(re.search(r'<w:lvlText w:val="\u2022"/>.*?w:left="400" w:hanging="300".*?' + re.escape(body_fam), num, re.S)),
        ),
        (
            f"page is Letter with {m_cfg['left']:g} in sides and {m_cfg['top']:g} in top/bottom",
            all(x in doc for x in (
                'w:w="12240"',
                f'w:left="{int(round(m_cfg["left"] * 1440))}"',
                f'w:right="{int(round(m_cfg["right"] * 1440))}"',
                f'w:top="{int(round(m_cfg["top"] * 1440))}"',
                f'w:bottom="{int(round(m_cfg["bottom"] * 1440))}"',
            )),
        ),
        (
            "table rules: 0.75 pt ink top/bottom, 0.5 pt hairline between, none vertical",
            all(x in doc for x in (
                f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{SPEC["colors"]["ink"]}"/>',
                f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{SPEC["colors"]["hairline"]}"/>',
                '<w:insideV w:val="nil"',
            )),
        ),
        ("a numeric column is right-aligned", 'w:val="right"' in para(">40<")),
        ("a bare URL becomes a link labelled with its domain", ">example.com<" in doc and "https://example.com/x<" not in doc),
        ("pair kerning is on", '<w:kern w:val="1"/>' in sty),
    ]

    # HTML parity checks
    page = os.path.join(tmp, "b.html")
    r2 = run([f"{SK}/build_html.py", md, page])
    h = open(page).read() if not r2.returncode else ""
    checks += [
        (
            "the .html page carries the exact spec.json type scale & fonts",
            all(x in h for x in (
                f"font-family:'{body_fam}'",
                f"font-family:'{head_fam}'",
                f"font-family:'{mono_fam}'",
                f"font-size:{nrm_cfg['size_pt']:g}pt;line-height:{nrm_cfg['leading']:g};color:#{SPEC['colors']['ink']}",
                f"font-size:{SPEC['styles']['Title']['size_pt']:g}pt;line-height:{SPEC['styles']['Title']['leading']:g}",
                f"font-size:{h1_cfg['size_pt']:g}pt;line-height:{h1_cfg['leading']:g}",
                f"@page{{size:Letter;margin:{m_cfg['top']:g}in {m_cfg['left']:g}in",
            )),
        ),
        ("the .html page keeps the year and strips the number", "<h2>2026 budget</h2>" in h and "<h2>Overview</h2>" in h),
        ("the .html page renders <pre><code> without smartening", '<pre><code>def check(x: str) -&gt; bool:' in h),
        (
            "zero duplicated font-family literals in Python scripts",
            all(
                not any(fam in open(os.path.join(SK, py), encoding="utf-8").read() for fam in (body_fam, head_fam, mono_fam, "EB Garamond"))
                for py in ("build_docx.py", "build_html.py", "check_doc.py", "md_parser.py", "doc_ship.py")
            ),
        ),
        (
            "docx pagination physics: widowControl, tblHeader, cantSplit, and keepNext on short table",
            all(x in sty + doc for x in ("<w:widowControl", "<w:tblHeader", "<w:cantSplit", "<w:keepNext")),
        ),
        (
            "html print pagination CSS: break-after:avoid, break-inside:avoid, orphans:3, keep-together",
            all(x in h for x in ("break-after:avoid", "break-inside:avoid", "orphans:3;widows:3", 'class="keep-together"')),
        ),
    ]

    # v2.1 preset, self-contained HTML, --fix, --outline, and cognitive-check tests
    brief_md = os.path.join(tmp, "brief.md")
    open(brief_md, "w").write(
        "# Quarterly Capacity Brief\n\n"
        "Regional caching cut median latency from 32 ms to 18 ms across all six clusters in October 2026. "
        "Monthly transit spend dropped from $48,200 to $31,600 without adding bare metal.\n\n"
        "## Hardware utilization stays below 70 percent\n\n"
        "All 24 production nodes have enough RAM and NVMe headroom to handle 18 percent quarterly traffic growth through Q3 2028. "
        "Finance verified these figures against Equinix invoices on November 4, 2026.\n"
    )
    brief_docx = os.path.join(tmp, "brief.docx")
    brief_html = os.path.join(tmp, "brief.html")
    run([f"{SK}/build_docx.py", brief_md, brief_docx, "--preset", "brief"])
    run([f"{SK}/build_html.py", brief_md, brief_html, "--preset", "brief", "--self-contained"])
    bh = open(brief_html).read()
    bz = zipfile.ZipFile(brief_docx)
    bsty = bz.read("word/styles.xml").decode()
    brief_spec = load_spec(preset="brief")
    checks += [
        ("brief preset applies 10.5 pt body in docx", f'<w:sz w:val="{int(brief_spec["styles"]["Normal"]["size_pt"] * 2)}"/>' in bsty),
        ("self-contained HTML embeds base64 TTF fonts without Google Fonts link", "data:font/ttf;base64," in bh and "fonts.googleapis.com" not in bh),
        ("brief preset passes check_doc.py --preset brief", run([f"{SK}/check_doc.py", brief_docx, "--preset", "brief"]).returncode == 0),
    ]

    # --fix deterministic markdown auto-repair
    messy_md = os.path.join(tmp, "messy.md")
    fixed_md = os.path.join(tmp, "fixed.md")
    open(messy_md, "w").write(
        '# "Title"\n\n---\n\n## 1. Overview\n\nLatency dropped 30-45 ms...  See https://example.com/a and `keep_raw("Il1O0")`.\n\n```\nraw_code = "30-45"\n```\n'
    )
    run([f"{SK}/check_doc.py", messy_md, "--fix", "--out", fixed_md])
    fx = open(fixed_md).read()
    checks += [
        ("--fix strips horizontal rules and numbered headings", "---" not in fx and "## Overview" in fx and "## 1. Overview" not in fx),
        ("--fix smartens prose quotes/ranges/ellipsis/nbsp/URLs", "\u201cTitle\u201d" in fx and "30\u201345\u00a0ms\u2026" in fx and "[example.com](https://example.com/a)" in fx),
        ("--fix leaves inline and fenced code untouched", '`keep_raw("Il1O0")`' in fx and 'raw_code = "30-45"' in fx),
    ]

    # --outline and cognitive checks (generic-heading, fk_grade, passive_pct)
    gen_md = os.path.join(tmp, "generic.md")
    open(gen_md, "w").write(
        "# Project Update\n\n## Overview\n\nThe report was written by the team and the system was reviewed by auditors.\n\n## Background\n\nThe budget was approved by finance and the schedule was updated by operations.\n"
    )
    r_out = run([f"{SK}/check_doc.py", gen_md, "--outline"])
    r_cog = json.loads(run([f"{SK}/check_doc.py", gen_md, "--json"]).stdout)
    cog_warns = {x["rule"] for x in r_cog["findings"] if x["severity"] == "warn"}
    checks += [
        ("--outline prints layer-cake skeleton and flags generic headings", "Layer-Cake Outline:" in r_out.stdout and "[generic]" in r_out.stdout),
        ("cognitive checks flag generic-heading and expose fk_grade & passive_pct", "generic-heading" in cog_warns and "fk_grade" in r_cog["summary"]["metrics"] and "passive_pct" in r_cog["summary"]["metrics"]),
    ]

    # Min-token table width floor prevents short IDs like IAD-01 from wrapping mid-token
    from md_parser import table_widths
    tw = table_widths([["Region", "Shard ID", "July 2026 p95 (ms)", "October 2026 p95 (ms)", "Monthly Transit ($)"],
                       ["US-East (Ashburn)", "IAD-01", "142.4", "84.2", "9,400"]])
    checks += [
        ("min-token table width gives Shard ID >= 0.75 in so IAD-01 never splits", tw[1] >= 0.75),
    ]
    for name, ok in checks:
        failed += not ok
        print(f"{'ok  ' if ok else 'FAIL'} builder: {name}")

total = len(cases) + len(checks)
print(f"\n{total - failed}/{total} passed")
sys.exit(1 if failed else 0)
