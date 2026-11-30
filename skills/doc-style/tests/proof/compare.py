"""Compare two PDFs line by line (baseline, indent, size, font, colour, rules) and, with --css, two
stylesheets rule by rule. Used by render_proof.sh. Needs pymupdf:  uv run --with pymupdf python3 compare.py a.pdf b.pdf"""
import re, sys

def read(path):
    import pymupdf
    pg = pymupdf.open(path)[0]; lines, rules = [], []
    for b in pg.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            sp = [s for s in l["spans"] if s["text"].strip()]
            if sp: lines.append(dict(y=sp[0]["origin"][1], x=sp[0]["origin"][0], size=sp[0]["size"], font=sp[0]["font"], color="%06X" % sp[0]["color"],
                                     text="".join(s["text"] for s in sp).strip(), x1=max(s["bbox"][2] for s in sp)))
    for d in pg.get_drawings():
        r = d["rect"]
        if r.width > 20 and r.height < 3:
            col = d.get("color") or d.get("fill")
            rule = dict(y=(r.y0 + r.y1) / 2, x0=r.x0, x1=r.x1, w=d.get("width") if d.get("color") else r.height, color="%02X%02X%02X" % tuple(round(c * 255) for c in col))
            if rules and abs(rules[-1]["y"] - rule["y"]) < 0.1 and abs(rules[-1]["x1"] - rule["x0"]) < 1: rules[-1]["x1"] = rule["x1"]   # one line drawn cell by cell
            else: rules.append(rule)
    return sorted(lines, key=lambda d: (round(d["y"]), d["x"])), sorted(rules, key=lambda d: d["y"]), pg.rect

def pdfs(a, b):
    la, ra, pa = read(a); lb, rb, pb = read(b); bad = 0
    print(f"page {pa.width:g} x {pa.height:g} pt | {pb.width:g} x {pb.height:g} pt")
    print(f"{'line':34} {'y a':>7} {'y b':>7} {'dy':>6} {'dx':>5}  size a/b     colour a/b      same text")
    for x, y in zip(la, lb):
        same = x["text"] == y["text"]; dy = x["y"] - y["y"]
        if abs(dy) > 1 or abs(x["x"] - y["x"]) > 0.5 or abs(x["size"] - y["size"]) > 0.05 or x["color"] != y["color"] or not same: bad += 1
        print(f"{x['text'][:34]:34} {x['y']:7.2f} {y['y']:7.2f} {dy:6.2f} {x['x'] - y['x']:5.2f}  {x['size']:5.2f}/{y['size']:5.2f}  #{x['color']}/#{y['color']}  {'yes' if same else 'NO: ' + y['text'][:30]}")
    print(f"left edge {min(l['x'] for l in la):.1f} | {min(l['x'] for l in lb):.1f} pt, right edge of text {max(l['x1'] for l in la):.1f} | {max(l['x1'] for l in lb):.1f} pt")
    for x, y in zip(ra, rb):
        print(f"rule y {x['y']:7.2f} | {y['y']:7.2f}  x {x['x0']:.1f}-{x['x1']:.1f} | {y['x0']:.1f}-{y['x1']:.1f}  weight {x['w']:.2f} | {y['w']:.2f}  #{x['color']} | #{y['color']}")
    print(f"fonts a: {sorted({l['font'] for l in la})}")
    print(f"{len(la)} | {len(lb)} lines, {len(ra)} | {len(rb)} rules, {bad} line(s) off by more than 1 pt, 0.5 pt of indent, size, colour or wording")
    return bad or len(la) != len(lb) or len(ra) != len(rb)

def css_rules(text, prefix):
    out = {}
    for sel, decl in re.findall(r"([^{}]+)\{([^{}]*)\}", re.sub(r"@media[^{]*\{|/\*.*?\*/", "", text)):
        for s in sel.split(","):
            s = re.sub(r"\s+", " ", s.strip()).replace("::before", ":before")
            if not s.startswith(prefix): continue
            out.setdefault(s[len(prefix):].strip() or "(body text)", {}).update({k.strip(): re.sub(r"\s+", " ", v.strip().replace('"', "'")) for k, v in re.findall(r"([\w-]+)\s*:\s*([^;]+)", decl)})
    return out

def css(mock_html, mine_html):
    grab = lambda p: " ".join(re.findall(r"<style[^>]*>(.*?)</style>", open(p, encoding="utf-8").read(), re.S))
    m, n = css_rules(grab(mock_html), ".doc"), css_rules(grab(mine_html), ".long-read"); diffs = 0
    for sel in sorted(m):
        for k, v in sorted(m[sel].items()):
            got = n.get(sel, {}).get(k)
            if got != v: diffs += 1; print(f"  {sel:22} {k:26} mockup: {v:32} page: {got}")
    print(f"{diffs} declaration(s) differ out of {sum(len(v) for v in m.values())} in the mockup's document rules")

if __name__ == "__main__":
    if sys.argv[1] == "--css": css(sys.argv[2], sys.argv[3])
    else: sys.exit(1 if pdfs(sys.argv[1], sys.argv[2]) else 0)
