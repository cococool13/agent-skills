#!/usr/bin/env python3
"""Regression tests for the doc-style checker and builder.

Usage:  python3 tests/run_tests.py [-v] [--update]

Each case in cases.json names a fixture, how to build it, how to check it, and what must hold:
  via          "html" builds the .md fixture with build_html.py and checks that page (default: build_docx.py)
  pass         true or false: the checker's verdict
  errors       rule names that must appear as errors (every one of them)
  no_errors    rule names that must NOT appear as errors (guards against false positives)
  no_findings  rule names that must not appear at all, at any severity
  warns        rule names that must appear as warnings
  max_errors   upper bound on the error count
Run it after any change to check_doc.py or build_docx.py. --update prints the observed results as JSON
so you can paste them into a new case; it never rewrites cases.json."""
import json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); SK = os.path.dirname(HERE)
verbose = "-v" in sys.argv; update = "--update" in sys.argv

def run(cmd):
    r = subprocess.run([sys.executable] + cmd, capture_output=True, text=True)
    return r

def to_docx(path, tmp, build_args, via="docx"):
    if not path.endswith(".md"): return path
    out = os.path.join(tmp, os.path.basename(path)[:-3] + "." + via)
    r = run([f"{SK}/build_{via}.py", path, out] + build_args)
    if r.returncode: raise SystemExit(f"build failed for {path}:\n{r.stderr}")
    return out

cases = json.load(open(f"{HERE}/cases.json")); failed = 0
with tempfile.TemporaryDirectory() as tmp:
    for c in cases:
        f = f"{HERE}/fixtures/{c['file']}"; d = to_docx(f, tmp, c.get("build", []), c.get("via", "docx"))
        args = [f"{SK}/check_doc.py", d, "--json"] + c.get("check", [])
        if c.get("original"): args += ["--original", f"{HERE}/fixtures/{c['original']}"]
        r = run(args); j = json.loads(r.stdout)
        sev = lambda s: sorted({x["rule"] for x in j["findings"] if x["severity"] == s})
        errs, warns, allr = sev("error"), sev("warn"), {x["rule"] for x in j["findings"]}
        problems = []
        if "pass" in c and j["summary"]["pass"] != c["pass"]: problems.append(f"pass={j['summary']['pass']}, expected {c['pass']}")
        problems += [f"missing error {x}" for x in c.get("errors", []) if x not in errs]
        problems += [f"unexpected error {x}" for x in c.get("no_errors", []) if x in errs]
        problems += [f"unexpected finding {x}" for x in c.get("no_findings", []) if x in allr]
        problems += [f"missing warning {x}" for x in c.get("warns", []) if x not in warns]
        if "max_errors" in c and j["summary"]["errors"] > c["max_errors"]: problems.append(f"{j['summary']['errors']} errors, max {c['max_errors']}")
        status = "ok  " if not problems else "FAIL"; failed += bool(problems)
        print(f"{status} {c['name']}" + ("" if not problems else ": " + "; ".join(problems)))
        if verbose or update or problems:
            print(f"       errors {errs} | warns {warns} | words {j['summary']['words']}")
    # ---- the builder itself: what the checker cannot see from the outside
    import re, zipfile
    md = os.path.join(tmp, "b.md"); out = os.path.join(tmp, "b.docx")
    open(md, "w").write("# Plan\n\nFirst paragraph.\n\n## 2026 budget\n\nBody.\n\n## 1. Overview\n\n- One.\n- Two.\n\n| Item | Cost |\n| --- | --- |\n| Room | 40 |\n| Host | 25 |\n\nLast, with a link to https://example.com/x.\n")
    r = run([f"{SK}/build_docx.py", md, out]); z = zipfile.ZipFile(out) if not r.returncode else None
    doc = z.read("word/document.xml").decode() if z else ""; sty = z.read("word/styles.xml").decode() if z else ""; num = z.read("word/numbering.xml").decode() if z else ""
    para = lambda text: next((p for p in re.findall(r"<w:p>.*?</w:p>", doc) if text in p), "")
    h1 = re.search(r'w:styleId="Heading1".*?</w:style>', sty, re.S); nrm = re.search(r'w:styleId="Normal".*?</w:style>', sty, re.S)
    checks = [
        ("a year in a heading is kept", "2026 budget" in doc),
        ("a heading number is stripped", ">Overview<" in doc and "1. Overview" not in doc),
        ("the paragraph above a heading leaves 0 pt, so adding and taking the larger give the same gap", 'w:after="0"' in para("First paragraph.")),
        ("Heading 1 is 20 pt with 28 pt above and 8 below", bool(h1) and all(x in h1.group(0) for x in ('w:before="560"', 'w:after="160"', '<w:sz w:val="40"/>'))),
        ("body is 12.5 pt on 1.4 em leading (multiple 1.073)", bool(nrm) and '<w:sz w:val="25"/>' in nrm.group(0) and 'w:line="258"' in nrm.group(0)),
        ("the last list item leaves 14 pt", 'w:after="280"' in para("Two.")),
        ("the paragraph after a table gets 18 pt above", 'w:before="360"' in para("Last, with")),
        ("the bullet is a round one in EB Garamond at 5 and 20 pt", bool(re.search(r'<w:lvlText w:val="\u2022"/>.*?w:left="400" w:hanging="300".*?EB Garamond', num, re.S))),
        ("page is Letter with 1.25 in sides and 1 in top and bottom", all(x in doc for x in ('w:w="12240"', 'w:left="1800"', 'w:right="1800"', 'w:top="1440"', 'w:bottom="1440"'))),
        ("table rules: 0.75 pt ink top and bottom, 0.5 pt hairline between, none vertical", all(x in doc for x in ('<w:top w:val="single" w:sz="6" w:space="0" w:color="141414"/>', '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="D8D8D4"/>', '<w:insideV w:val="nil"'))),
        ("a numeric column is right-aligned", 'w:val="right"' in para(">40<")),
        ("a bare URL becomes a link labelled with its domain", ">example.com<" in doc and "https://example.com/x<" not in doc),
        ("pair kerning is on", '<w:kern w:val="1"/>' in sty),
    ]
    page = os.path.join(tmp, "b.html"); r2 = run([f"{SK}/build_html.py", md, page]); h = open(page).read() if not r2.returncode else ""
    checks += [("the .html page carries the same type scale", all(x in h for x in ("font-size:12.5pt;line-height:1.4;color:#141414", "font-size:34pt;line-height:1.1", "font-weight:700;font-size:20pt;line-height:1.2;margin:28pt 0 8pt", "@page{size:Letter;margin:1in 1.25in}"))),
               ("the .html page keeps the year and strips the number", "<h2>2026 budget</h2>" in h and "<h2>Overview</h2>" in h)]
    for name, ok in checks:
        failed += not ok; print(f"{'ok  ' if ok else 'FAIL'} builder: {name}")
total = len(cases) + len(checks)
print(f"\n{total - failed}/{total} passed"); sys.exit(1 if failed else 0)
