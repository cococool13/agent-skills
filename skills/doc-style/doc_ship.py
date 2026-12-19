#!/usr/bin/env python3
"""Compile once, verify visually, ship everywhere for doc-style v2.

Usage:
    python3 doc_ship.py draft.md --out-dir ./dist [--preset long-read|brief|spec]
                        [--self-contained] [--gdocs] [--fix] [--footer auto|on|off]

Builds .docx (with OOXML-embedded fonts + pagination physics), .html, and print-ready .pdf,
then runs check_doc.py, pdffonts zero-fallback verification, trailing-widow-page visual QA,
preset page-budget checks (e.g. 1-page brief), and WCAG 2.2 SC 1.4.12 text-spacing overflow checks.
"""
# /// script
# requires-python = ">=3.10"
# dependencies = ["python-docx", "lxml", "pillow"]
# ///
import os
import shutil
import sys

try:
    import docx  # noqa: F401  # ty: ignore[import-not-found]
    import lxml  # noqa: F401  # ty: ignore[import-not-found]
    from PIL import Image as _PILImage  # noqa: F401  # ty: ignore[import-not-found]
except ModuleNotFoundError:
    _uv = shutil.which("uv")
    if _uv and not os.environ.get("DOC_STYLE_UV") and os.path.isfile(sys.argv[0]):
        os.environ["DOC_STYLE_UV"] = "1"
        os.execv(_uv, [_uv, "run", "--quiet", "--script", os.path.abspath(sys.argv[0])] + sys.argv[1:])

import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
from md_parser import load_spec  # ty: ignore[import-not-found]


def find_chrome() -> str | None:
    candidates = [
        shutil.which("google-chrome"),
        shutil.which("chromium"),
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    ]
    pw_cache = Path.home() / "Library" / "Caches" / "ms-playwright"
    if pw_cache.is_dir():
        for p in sorted(pw_cache.glob("chromium_headless_shell-*/chrome-headless-shell-*/chrome-headless-shell"), reverse=True):
            candidates.append(str(p))
        for p in sorted(pw_cache.glob("chromium-*/chrome-*/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"), reverse=True):
            candidates.append(str(p))
    for c in candidates:
        if c and os.path.isfile(c) and os.access(c, os.X_OK):
            return c
    return None


def run_py(script: Path, args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(script)] + args, capture_output=True, text=True)


def check_pdffonts(pdf_path: Path, spec: dict) -> dict:
    if not shutil.which("pdffonts"):
        return {"checked": False, "reason": "pdffonts not installed"}
    r = subprocess.run(["pdffonts", str(pdf_path)], capture_output=True, text=True)
    if r.returncode != 0:
        return {"checked": False, "reason": r.stderr.strip()}
    allowed_tokens = {
        re.sub(r"\s+", "", spec["fonts"][role]["family"]).lower()
        for role in ("body", "heading", "mono")
    }
    found, unexpected = [], []
    for line in r.stdout.splitlines()[2:]:
        parts = line.split()
        if not parts:
            continue
        raw_name = parts[0]
        clean_name = raw_name.split("+", 1)[-1]
        found.append(clean_name)
        base = clean_name.split("-")[0].lower()
        if not any(tok in base for tok in allowed_tokens):
            unexpected.append(clean_name)
    return {"checked": True, "fonts": found, "unexpected": unexpected, "pass": len(unexpected) == 0}


def check_pdf_pages_visual(pdf_path: Path, max_pages: int | None, min_trailing_ratio: float) -> dict:
    if not shutil.which("pdftoppm"):
        return {"checked": False, "reason": "pdftoppm not installed"}
    with tempfile.TemporaryDirectory() as tmp:
        prefix = Path(tmp) / "p"
        subprocess.run(["pdftoppm", "-png", "-r", "96", str(pdf_path), str(prefix)], check=True, capture_output=True)
        pngs = sorted(Path(tmp).glob("p-*.png"), key=lambda x: int(x.stem.split("-")[-1]))
        page_count = len(pngs)
        ink_ratios = []
        try:
            from PIL import Image  # ty: ignore[import-not-found]
            for p in pngs:
                im = Image.open(p).convert("L")
                px = list(im.get_flattened_data() if hasattr(im, "get_flattened_data") else im.getdata())
                dark = sum(1 for v in px if v < 235)
                ink_ratios.append(round(dark / max(len(px), 1), 4))
        except Exception:
            ink_ratios = []

        warnings = []
        if max_pages is not None and page_count > max_pages:
            warnings.append(f"page budget exceeded: {page_count} pages (max {max_pages} for this preset)")
        if len(ink_ratios) >= 2:
            med = sorted(ink_ratios[:-1])[len(ink_ratios[:-1]) // 2]
            if med > 0 and (ink_ratios[-1] / med) < min_trailing_ratio:
                warnings.append(
                    f"trailing widow page: page {page_count} has {ink_ratios[-1]/med:.0%} of median page ink; trim 2–3 lines"
                )
        return {
            "checked": True,
            "pages": page_count,
            "ink_ratios": ink_ratios,
            "warnings": warnings,
            "pass": (max_pages is None or page_count <= max_pages),
        }


def check_wcag_spacing(chrome: str, local_html: Path) -> dict:
    html = local_html.read_text(encoding="utf-8")
    wcag_inject = """
<style>
  * { line-height: 1.5 !important; letter-spacing: 0.12em !important; word-spacing: 0.16em !important; }
  p { margin-bottom: 2em !important; }
</style>
<script>
window.addEventListener('load', () => {
  const doc = document.documentElement;
  const art = document.querySelector('.long-read');
  const overflowX = doc.scrollWidth > doc.clientWidth;
  const clipped = [];
  for (const el of art.querySelectorAll('p,h1,h2,h3,h4,li,td,th,pre,blockquote')) {
    const cs = getComputedStyle(el);
    if ((cs.overflow === 'hidden' || cs.overflowX === 'hidden') && el.scrollWidth > el.clientWidth + 1) clipped.push(el.tagName);
  }
  document.title = JSON.stringify({overflowX, scrollW: doc.scrollWidth, clientW: doc.clientWidth, clipped});
});
</script>
"""
    with tempfile.TemporaryDirectory() as tmp:
        stress = Path(tmp) / "stress.html"
        stress.write_text(html.replace("</head>", wcag_inject + "</head>"), encoding="utf-8")
        r = subprocess.run(
            [chrome, "--headless", "--disable-gpu", "--no-sandbox", "--window-size=900,1200", "--dump-dom", f"file://{stress}"],
            capture_output=True, text=True,
        )
        m = re.search(r"<title>(.*?)</title>", r.stdout, re.S)
        if not m:
            return {"checked": False, "reason": "could not read DOM verdict"}
        data = json.loads(m.group(1))
        data["checked"] = True
        data["pass"] = (not data["overflowX"]) and (len(data["clipped"]) == 0)
        return data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input", help="source .md file")
    ap.add_argument("--out-dir", required=True, help="output directory")
    ap.add_argument("--preset", choices=["long-read", "brief", "spec"], default="long-read")
    ap.add_argument("--footer", choices=["auto", "on", "off"], default="auto")
    ap.add_argument("--self-contained", action="store_true", help="embed base64 TTFs in output .html")
    ap.add_argument("--fix", action="store_true", help="run mechanical auto-fix on a copy before building")
    ap.add_argument("--gdocs", action="store_true", help="upload .docx as Google Doc and verify round-trip export")
    a = ap.parse_args()

    src = Path(a.input).resolve()
    out_dir = Path(a.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = src.stem
    spec = load_spec(preset=a.preset)

    md_path = src
    if a.fix:
        md_path = out_dir / f"{stem}_fixed.md"
        r_fix = run_py(_HERE / "check_doc.py", [str(src), "--fix", "--out", str(md_path)])
        if r_fix.returncode != 0:
            sys.exit(r_fix.stderr)

    docx_path = out_dir / f"{stem}.docx"
    html_path = out_dir / f"{stem}.html"
    pdf_path = out_dir / f"{stem}.pdf"

    # 1. Build .docx and .html
    r_d = run_py(_HERE / "build_docx.py", [str(md_path), str(docx_path), "--preset", a.preset, "--footer", a.footer])
    if r_d.returncode != 0:
        sys.exit(f"build_docx failed:\n{r_d.stderr}")
    html_args = [str(md_path), str(html_path), "--preset", a.preset, "--footer", a.footer]
    if a.self_contained:
        html_args.append("--self-contained")
    r_h = run_py(_HERE / "build_html.py", html_args)
    if r_h.returncode != 0:
        sys.exit(f"build_html failed:\n{r_h.stderr}")

    # 2. Build PDF via Chromium using local TTFs for 100% deterministic offline font rendering
    chrome = find_chrome()
    pdf_qa: dict[str, Any] = {"checked": False, "reason": "no headless Chromium found"}
    fonts_qa: dict[str, Any] = {"checked": False, "reason": "no PDF rendered"}
    wcag_qa: dict[str, Any] = {"checked": False, "reason": "no headless Chromium found"}
    if chrome:
        with tempfile.TemporaryDirectory() as tmp:
            local_html = Path(tmp) / f"{stem}_local.html"
            run_py(_HERE / "build_html.py", [str(md_path), str(local_html), "--preset", a.preset, "--footer", a.footer, "--local-fonts"])
            subprocess.run(
                [chrome, "--headless", "--disable-gpu", "--no-sandbox",
                 f"--print-to-pdf={pdf_path}", "--no-pdf-header-footer", f"file://{local_html}"],
                check=True, capture_output=True,
            )
            fonts_qa = check_pdffonts(pdf_path, spec)
            pdf_qa = check_pdf_pages_visual(
                pdf_path,
                spec["page"].get("max_pages"),
                spec.get("pagination", {}).get("min_trailing_page_fill_ratio", 0.12),
            )
            wcag_qa = check_wcag_spacing(chrome, local_html)

    # 3. Run check_doc.py on .docx and .html
    chk_docx = json.loads(run_py(_HERE / "check_doc.py", [str(docx_path), "--preset", a.preset, "--json"]).stdout)
    chk_html = json.loads(run_py(_HERE / "check_doc.py", [str(html_path), "--preset", a.preset, "--json"]).stdout)

    # 4. Optional Google Docs upload + round-trip verification
    gdocs_qa = None
    if a.gdocs and shutil.which("gdrive"):
        up = subprocess.run(
            ["gdrive", "mutate", "upload", str(docx_path), "--mime-type", "application/vnd.google-apps.document"],
            capture_output=True, text=True,
        )
        m_id = re.search(r"ID:\s*([A-Za-z0-9_-]+)", up.stdout)
        if m_id:
            fid = m_id.group(1)
            gd_pdf = out_dir / f"{stem}_gdocs.pdf"
            gd_docx = out_dir / f"{stem}_gdocs_roundtrip.docx"
            subprocess.run(["gdrive", "readonly", "export", fid, str(gd_pdf), "--format", "pdf"], check=True, capture_output=True)
            subprocess.run(["gdrive", "readonly", "export", fid, str(gd_docx), "--format", "docx"], check=True, capture_output=True)
            chk_gd = json.loads(run_py(_HERE / "check_doc.py", [str(gd_docx), "--preset", a.preset, "--json"]).stdout)
            gdocs_qa = {
                "file_id": fid,
                "url": f"https://docs.google.com/document/d/{fid}/edit",
                "check_pass": chk_gd["summary"]["pass"],
                "errors": chk_gd["summary"]["errors"],
                "warnings": chk_gd["summary"]["warnings"],
                "pdf_fonts": check_pdffonts(gd_pdf, spec),
            }

    report = {
        "preset": a.preset,
        "outputs": {
            "docx": str(docx_path),
            "html": str(html_path),
            "pdf": str(pdf_path) if pdf_path.exists() else None,
        },
        "check_docx": chk_docx["summary"],
        "check_html": chk_html["summary"],
        "pdf_fonts": fonts_qa,
        "pdf_visual": pdf_qa,
        "wcag_spacing": wcag_qa,
        "gdocs": gdocs_qa,
    }
    (out_dir / f"{stem}_qa.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    # Concise terminal scorecard
    print(f"doc_ship [{a.preset}] -> {out_dir}")
    print(f"  docx : {'PASS' if chk_docx['summary']['pass'] else 'FAIL'} ({chk_docx['summary']['errors']} err, {chk_docx['summary']['warnings']} warn, {chk_docx['summary']['words']} words)")
    print(f"  html : {'PASS' if chk_html['summary']['pass'] else 'FAIL'} ({chk_html['summary']['errors']} err, {chk_html['summary']['warnings']} warn)")
    if fonts_qa.get("checked"):
        print(f"  fonts: {'PASS' if fonts_qa['pass'] else 'FAIL'} ({len(fonts_qa['fonts'])} embedded, {len(fonts_qa['unexpected'])} unexpected)")
    if pdf_qa.get("checked"):
        print(f"  pages: {'PASS' if pdf_qa['pass'] else 'FAIL'} ({pdf_qa['pages']} page(s), ink={pdf_qa['ink_ratios']})")
        for w in pdf_qa.get("warnings", []):
            print(f"    WARN: {w}")
    if wcag_qa.get("checked"):
        print(f"  wcag : {'PASS' if wcag_qa['pass'] else 'FAIL'} (overflowX={wcag_qa['overflowX']}, clipped={len(wcag_qa['clipped'])})")
    if gdocs_qa:
        print(f"  gdocs: {'PASS' if gdocs_qa['check_pass'] else 'FAIL'} ({gdocs_qa['url']})")

    ok = (
        chk_docx["summary"]["pass"]
        and chk_html["summary"]["pass"]
        and fonts_qa.get("pass", True)
        and pdf_qa.get("pass", True)
        and wcag_qa.get("pass", True)
        and (gdocs_qa["check_pass"] if gdocs_qa else True)
    )
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
