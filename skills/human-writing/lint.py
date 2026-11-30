#!/usr/bin/env python3
"""Local prose checker for the human-writing skill. Advisory: a hit is a candidate, not a verdict.

    python3 "$HOME/.agents/skills/human-writing/lint.py" draft.txt [--strong] [--json] [--channel email|dm|x|doc|app]
    python3 "$HOME/.agents/skills/human-writing/lint.py" --selftest

Reads ERROR words from ../doc-style/wordlist.txt when present (falling back to a bundled list)
with zero external dependencies. For .docx files and document layout use doc-style/check_doc.py.
Exit code 1 if any strong tell is found, else 0.
"""
import argparse
import json
import os
import re
import sys

S, W = "strong", "weak"

ERA = """additionally boasts bolstered crucial delve delves delving emphasizing enduring enhance fostering garner interplay intricate
intricacies meticulous meticulously pivotal showcase showcases showcasing tapestry testament underscore underscores vibrant multifaceted
leverage leverages leveraging dependable echoed quietly universally prioritize""".split()

FALLBACK_DOCSTYLE_WORDS = set(
    """best-in-class bolstered comprehensive crucial cutting-edge delve delves delving empower empowering empowers enduring
    fostering furthermore game-changer game-changing garner garnered holistic innovative interplay intricacies intricate
    leverage leveraged leverages leveraging meticulous meticulously moreover multifaceted myriad notably paradigm pivotal
    plethora revolutionary robust seamless seamlessly showcase showcases showcasing state-of-the-art streamline streamlined
    supercharge synergies synergy tapestry testament transformative underscore underscores unleash utilise utilize utilizes
    vibrant world-class""".split()
)

STRONG_WORDS = set(
    "delve delves delving tapestry testament pivotal showcasing multifaceted meticulous meticulously intricate interplay garner bolstered".split()
)

RULES = [  # (rule, severity, regex, hint)
    ("not-x-but-y", S, r"\bnot (?:just|only|merely)\b[^.!?]{1,80}\bbut\b|\b(?:it|this|that)(?:'|\u2019)?s not\b[^.!?]{1,60}[,;]\s*(?:it(?:'|\u2019)?s|but)\b|\b(?:isn|aren|wasn|doesn|don)(?:'|\u2019)t (?:just |only |merely |about )[^.!?]{1,60}[,;.]\s*(?:it|they|that|this)(?:'|\u2019)?s?\b|\bmore than just\b", "state the point directly"),
    ("closer", S, r"(?:^|\n\n)\s*(?:that(?:'|\u2019)?s (?:the|what|why)[^.\n]{0,30}\.|let that sink in\.?|read that again\.?|that matters\.|full stop\.|period\.|and that(?:'|\u2019)?s (?:okay|fine)\.)", "cut the one-line closer"),
    ("run-up", S, r"(?:^|[.!?]\s+)(?:here(?:'|\u2019)?s (?:the thing|what|why|how)|honestly\?|look,|let(?:'|\u2019)?s (?:dive|break|unpack|explore)|let me be (?:clear|honest)|to be (?:clear|honest|fair),|make no mistake|the (?:hard|real|uncomfortable) (?:part|truth|question) is|worth (?:stating|noting|saying))", "make the point"),
    ("announced-importance", S, r"\bthis matters because\b|\bwhy [\w ]{1,25} matters\b|\bthe (?:stakes|implications|consequences) are (?:high|significant|real)\b|\bat (?:its|the) core\b|\bwhat really matters\b", "name the specific thing"),
    ("arguing-with-no-one", S, r"\b(?:i(?:'|\u2019)?m not saying|don(?:'|\u2019)t get me wrong|this is not to say|a tempting approach|you might think)\b", "state the claim, drop the defense"),
    ("ing-tail", S, r",\s+(?:highlighting|underscoring|showcasing|reflecting|ensuring|emphasi[sz]ing|fostering|cultivating|symbolizing|encompassing|contributing to)\b", "end the sentence after the fact"),
    ("significance", S, r"\b(?:a testament to|stands as|serves as|pivotal moment|plays an? (?:key|crucial|vital|pivotal) role|evolving landscape|indelible mark|setting the stage|despite (?:these|its|the) challenges|the future (?:looks|is) bright|marks a (?:shift|milestone|new chapter)|underscores? (?:its|the) importance|rich tapestry)\b", "give the fact, drop the significance"),
    ("copula-dodge", S, r"\b(?:boasts|functions as|stands as|serves as|refers to|represents a)\b", "write is / has"),
    ("vague-authority", S, r"\b(?:experts (?:say|argue|believe|agree)|studies show|industry (?:reports|experts|observers)|observers (?:have )?(?:note|cite)d?|some critics (?:argue|say))\b", "name who said it, or cut"),
    ("sales-language", S, r"\b(?:breathtaking|nestled|in the heart of|groundbreaking|renowned|diverse array|must-visit|game[- ]chang(?:er|ing)|revolutioni[sz]e|cutting[- ]edge|best[- ]in[- ]class|world[- ]class|seamless(?:ly)?|supercharge|unlock the)\b", "say what it is"),
    ("chatbot", S, r"\b(?:i hope this helps|certainly!|of course!|great question|you(?:'|\u2019)re absolutely right|would you like|you (?:would|(?:'|\u2019)d) like me to|let me know if you (?:would|(?:'|\u2019)d) like|want me to\b[^.?]{0,40}\?|as an ai|happy to help)\b", "remove the wrapper, keep the content"),
    ("fake-enthusiasm", S, r"\b(?:excited to (?:announce|share)|thrilled|delighted to|can(?:'|\u2019)t wait to)\b", "state the news"),
    ("signoff-filler", S, r"\b(?:hope this (?:email |message )?finds you well|please don(?:'|\u2019)t hesitate|feel free to reach out|i wanted to reach out|looking forward to (?:hearing|connecting)|circl(?:e|ing) back|at your earliest convenience)\b", "ask plainly, give a date"),
    ("knowledge-limit", S, r"\b(?:as of my last|up to my last|while specific details are (?:limited|scarce)|based on (?:the )?available information|not (?:widely|publicly) (?:available|documented))\b", "say what the source doesn't show, or cut"),
    ("about-the-doc", S, r"\b(?:the table below|this section (?:is|covers)|in this (?:section|document)|as we(?:'|\u2019)ll see|the rest of this)\b", "write the content, not a tour of it"),
    ("bold-label-list", S, r"(?m)^\s*[-*]\s+\*\*[^*\n]+?:?\*\*:?\s", "turn into prose or drop the labels"),
    ("negation-then-correction", S, r"(?:^|[.!?]\s+)(?:this|that|it|they|these) (?:isn(?:'|\u2019)t|aren(?:'|\u2019)t|doesn(?:'|\u2019)t|does not|is not|are not|was not|wasn(?:'|\u2019)t)\b[^.!?]{0,60}[.!?]\s+(?:it(?:'|\u2019)s|it is|it means|they(?:'|\u2019)re|that(?:'|\u2019)s|the real|what matters)\b", "state the point; the negation names a claim nobody made"),
    ("stacked-hedge", W, r"\b(?:could|may|might) (?:potentially|possibly|arguably)\b|\bit(?:'|\u2019)?s (?:also )?possible that\b", "one 'may' at most"),
    ("rhetorical-self-answer", W, r"\b(?:the (?:result|catch|kicker|upshot)\?|what if\b[^.?]{1,60}\?|think about it:)", "make a statement"),
    ("hyphen-after-noun", W, r"\b(?:is|are|was|were) (?:high|well|long|real|client|user)-(?:quality|known|documented|term|time|facing|friendly)\b", "drop the hyphen after the noun"),
    ("filler-phrase", W, r"\b(?:in order to|due to the fact that|it is important to note|it(?:'|\u2019)?s worth noting|a wide range of|at the end of the day|when it comes to)\b", "plain version or delete"),
]


def load_docstyle_words():
    """Read ERROR words from ../doc-style/wordlist.txt directly; fall back to bundled list."""
    here = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(here, "..", "doc-style", "wordlist.txt"),
        os.path.expanduser("~/.agents/skills/doc-style/wordlist.txt"),
    ]
    for path in candidates:
        if os.path.isfile(path):
            try:
                with open(path, encoding="utf-8", errors="ignore") as f:
                    for line in f:
                        if line.startswith("ERROR words:"):
                            words = line.split(":", 1)[1].strip().split()
                            if words:
                                return set(w.lower() for w in words)
            except OSError:
                continue
    return set(FALLBACK_DOCSTYLE_WORDS)


def strip_markdown_noise(text):
    """Strip frontmatter, fenced code, inline code, markdown images, and link URLs."""
    body = re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S)
    body = re.sub(r"```.*?```", " ", body, flags=re.S)
    body = re.sub(r"`[^`\n]+`", " ", body)
    body = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", body)
    body = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", body)
    return body


def sentences(t):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n{2,}", t) if len(s.split()) >= 1]


def lint_text(text, channel=None, strong_only=False):
    body = strip_markdown_noise(text)
    words = re.findall(r"[A-Za-z0-9'\u2019-]+", body)
    n = max(len(words), 1)
    out = []

    def add(sev, rule, msg, sample=""):
        out.append({"severity": sev, "rule": rule, "message": msg, "sample": sample[:90]})

    for rule, sev, rx, hint in RULES:
        ms = [m for m in re.finditer(rx, body, flags=re.I)]
        if ms:
            add(sev, rule, f"{len(ms)} hit(s): {hint}", ms[0].group(0).strip())

    low = [w.lower().strip("'\u2019-") for w in words]
    banned = load_docstyle_words() | set(ERA)
    found = {}
    for w in low:
        if w in banned:
            found[w] = found.get(w, 0) + 1
    if found:
        strong = any(w in STRONG_WORDS for w in found)
        if strong or len(found) >= 3:
            add(
                S,
                "ai-vocabulary",
                "era words: "
                + ", ".join(f"{w} x{c}" for w, c in sorted(found.items(), key=lambda x: -x[1])[:8])
                + "; use the plain word",
            )
        else:
            add(W, "ai-vocabulary", "era word(s): " + ", ".join(found) + "; check in context")

    dashes = len(re.findall(r"\u2014|\u2013| -- ", body))
    if dashes:
        add(
            S if dashes / n * 1000 > 2 else W,
            "dash",
            f"{dashes} em/en dash(es); house rule is none. Rewrite the sentence, don't just swap in a comma",
        )

    excl = len(re.findall(r"!(?!=)", body))
    if excl:
        add(S if channel == "app" else W, "exclamation", f"{excl} exclamation mark(s)")

    if body.count(";") / n * 1000 > 3:
        add(W, "semicolons", f"{body.count(';')} semicolons; use a period")
    if re.search(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]", body):
        add(W, "emoji", "emoji present; remove unless the channel calls for it")
    if re.search(r"[\u201c\u201d\u2018\u2019]", body):
        add(W, "curly-quotes", "curly quotes; use straight quotes in house copy (weak: editors auto-curl)")

    heads = re.findall(r"(?m)^#{1,4}\s+(.+)$", body)
    tc = [
        h
        for h in heads
        if len(h.split()) >= 3 and sum(1 for x in h.split() if x[:1].isupper()) >= len(h.split()) - 1
    ]
    if tc:
        add(W, "title-case-heading", f"{len(tc)} Title Case heading(s), e.g. {tc[0][:50]!r}")

    ss = sentences(body)
    lens = [len(s.split()) for s in ss]
    max_words = 20 if channel == "app" else 25

    if ss:
        firsts = [re.sub(r"\W", "", s.split()[0].lower()) for s in ss if s.split()]
        run = best = 1
        for i in range(1, len(firsts)):
            run = run + 1 if firsts[i] == firsts[i - 1] else 1
            best = max(best, run)
        if best >= 3:
            add(W, "repeated-openers", f"{best} sentences in a row start with the same word")

        if channel != "x":
            st = mx = 0
            for l in lens:
                st = st + 1 if l <= 5 else 0
                mx = max(mx, st)
            if mx >= 3:
                add(W, "fragment-run", f"{mx} short sentences (5 words or fewer) in a row; merge into one claim")

        eq = sum(
            1
            for i in range(2, len(lens))
            if max(lens[i - 2 : i + 1]) - min(lens[i - 2 : i + 1]) <= 2 and lens[i] >= 6
        )
        if eq:
            add(W, "equal-length-run", f"{eq} run(s) of three sentences with near-equal length; merge or reorder (don't add fragments)")

        long_ss = [s for s in ss if len(s.split()) > max_words]
        if long_ss:
            add(W, "long-sentence", f"{len(long_ss)} sentence(s) over {max_words} words", long_ss[0])

    triads = len(re.findall(r"\b[\w-]+, [\w-]+,? (?:and|or) [\w-]+\b", body))
    if triads >= 3 or (triads and triads / n * 1000 > 8):
        add(W, "triads", f"{triads} three-item runs; keep only real threes")

    paras = [p for p in re.split(r"\n{2,}", body) if p.strip()]
    one_liners = []
    for i in range(1, len(paras)):
        if (
            4 <= len(paras[i].split()) <= 7
            and len(paras[i - 1].split()) >= 20
            and not re.search(r"\d|\?", paras[i])
            and not paras[i].lstrip().startswith(("#", "-", "*", ">"))
        ):
            one_liners.append(paras[i].strip())
    if one_liners:
        add(
            W,
            "one-line-paragraph",
            f"{len(one_liners)} one-line paragraph(s) after a long one; cut if they only restate",
            one_liners[0],
        )

    # Channel-specific checks
    if channel == "email":
        subj = re.search(r"(?im)^subject:\s*(.+)$", body)
        if subj and len(subj.group(1).strip()) > 50:
            add(W, "email-subject-long", f"subject is {len(subj.group(1).strip())} chars (limit 50)", subj.group(1).strip())
        if len(ss) > 6:
            add(W, "email-length", f"{len(ss)} sentences (email target is 2 to 6)")
    elif channel == "dm":
        if len(ss) > 4:
            add(W, "dm-length", f"{len(ss)} sentences (DM target is 1 to 4)")
    elif channel == "x":
        hashtags = re.findall(r"(?<!\w)#\w+", body)
        if len(hashtags) >= 2:
            add(S, "x-hashtag-stack", f"{len(hashtags)} hashtags; drop hashtag stacks")
        lines = [ln for ln in body.splitlines() if ln.strip()]
        if len(lines) > 8:
            add(W, "x-length", f"{len(lines)} non-empty lines (X target is 3 to 8)")
    elif channel == "app":
        if re.search(r"\boops\b", body, flags=re.I):
            add(S, "app-oops", "remove 'oops' from app copy; state what happened and what to do next")

    if strong_only:
        out = [o for o in out if o["severity"] == S]

    return {
        "words": n,
        "avg_sentence": round(sum(lens) / max(len(lens), 1)),
        "findings": out,
    }


def run_selftest():
    # 1. Wordlist loads without crashing or importing check_doc.py
    wl = load_docstyle_words()
    assert "delve" in wl and "seamless" in wl, f"wordlist missing expected words: {len(wl)}"

    # 2. Inline code, markdown images, and link URLs do not cause false positives
    clean_md = (
        "Check `delve != seamless!` in the parser and view ![delve chart](https://example.com/delve!seamless.png). "
        "Read [the release notes](https://example.com/delve/seamless) before shipping.\n"
    )
    r = lint_text(clean_md)
    rules = {f["rule"] for f in r["findings"]}
    assert "ai-vocabulary" not in rules, f"false positive ai-vocabulary: {r['findings']}"
    assert "exclamation" not in rules, f"false positive exclamation: {r['findings']}"
    assert "sales-language" not in rules, f"false positive sales-language: {r['findings']}"

    # 3. != in plain prose is not flagged as exclamation mark
    r_neq = lint_text("The check passes when status != 200 is handled.\n")
    assert all(f["rule"] != "exclamation" for f in r_neq["findings"]), f"!= flagged: {r_neq['findings']}"

    # 4. Real exclamation IS flagged (and strong in app channel)
    r_app = lint_text("Oops! Something broke.\n", channel="app")
    app_map = {f["rule"]: f["severity"] for f in r_app["findings"]}
    assert app_map.get("exclamation") == S, f"app exclamation should be strong: {r_app['findings']}"
    assert app_map.get("app-oops") == S, f"app-oops should be strong: {r_app['findings']}"

    # 5. Multiple one-line paragraphs are all counted (no early break)
    long_p = " ".join(["word"] * 22) + "."
    multi_one = f"{long_p}\n\nShort summary line here.\n\n{long_p}\n\nAnother short summary line.\n"
    r_one = lint_text(multi_one)
    one_hits = [f for f in r_one["findings"] if f["rule"] == "one-line-paragraph"]
    assert len(one_hits) == 1 and "2 one-line" in one_hits[0]["message"], f"expected 2 one-liners: {one_hits}"

    # 6. Channel checks: email subject + X hashtags
    r_email = lint_text("Subject: This is a very long email subject line that definitely exceeds fifty characters\n\nShip it Friday.\n", channel="email")
    assert any(f["rule"] == "email-subject-long" for f in r_email["findings"]), f"missed long subject: {r_email['findings']}"

    r_x = lint_text("Shipped v2 today.\nFast load.\nClean UI.\n#buildinpublic #indiehackers\n", channel="x")
    x_rules = {f["rule"] for f in r_x["findings"]}
    assert "x-hashtag-stack" in x_rules, f"missed x-hashtag-stack: {r_x['findings']}"
    assert "fragment-run" not in x_rules, f"x channel should allow short lines: {r_x['findings']}"

    # 7. Strong tell detection
    r_bad = lint_text("This isn't just a tool, it's a pivotal testament to seamless design.\n")
    assert any(f["severity"] == S for f in r_bad["findings"]), f"missed strong tells: {r_bad['findings']}"

    print("lint.py selftest: OK (7 checks passed)")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Advisory prose checker for the human-writing skill.")
    ap.add_argument("file", nargs="?", help="File to lint (reads stdin if omitted)")
    ap.add_argument("--strong", action="store_true", help="Show strong tells only")
    ap.add_argument("--json", action="store_true", help="Emit JSON output")
    ap.add_argument("--channel", choices=["email", "dm", "x", "doc", "app"], help="Apply channel-specific checks")
    ap.add_argument("--selftest", action="store_true", help="Run built-in self-tests and exit")
    a = ap.parse_args()

    if a.selftest:
        sys.exit(run_selftest())

    text = open(a.file, encoding="utf-8", errors="ignore").read() if a.file else sys.stdin.read()
    res = lint_text(text, channel=a.channel, strong_only=a.strong)
    out = res["findings"]

    if a.json:
        print(json.dumps({"words": res["words"], "findings": out}, indent=1))
    else:
        print(f"{res['words']} words, avg sentence {res['avg_sentence']} words")
        for o in sorted(out, key=lambda o: o["severity"] != S):
            print(f"[{o['severity']}] {o['rule']}: {o['message']}" + (f"  <- {o['sample']!r}" if o["sample"] else ""))
        if not out:
            print("No tells found.")
    sys.exit(1 if any(o["severity"] == S for o in out) else 0)


if __name__ == "__main__":
    main()
