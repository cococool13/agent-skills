#!/usr/bin/env python3
"""Advisory prose, anti-AI stiffness, and Voice DNA checker for human-writing.

Usage:
    python3 lint.py [file] [--channel email|dm|x|essay|doc|app] [--strong] [--json]
    python3 lint.py [file] --match-profile voice.json [--channel essay]
    python3 lint.py --profile sample1.txt [sample2.txt ...] [--out voice.json]
    python3 lint.py --selftest

Zero external dependencies. Reads ERROR words from ../doc-style/wordlist.txt when available
(fallback list bundled). Exits 1 if any Strong (S) tell is found, 0 otherwise.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import re
import statistics
import sys
from typing import Any

S, W = "S", "W"

# Fallback copy of doc-style ERROR words (used only if ../doc-style/wordlist.txt is absent)
FALLBACK_DOCSTYLE_WORDS = {
    "best-in-class", "bolstered", "comprehensive", "crucial", "cutting-edge",
    "delve", "delves", "delving", "empower", "empowering", "empowers", "enduring",
    "fostering", "furthermore", "game-changer", "game-changing", "garner", "garnered",
    "holistic", "innovative", "interplay", "intricacies", "intricate", "leverage",
    "leveraged", "leverages", "leveraging", "meticulous", "meticulously", "moreover",
    "multifaceted", "myriad", "notably", "paradigm", "pivotal", "plethora",
    "revolutionary", "robust", "seamless", "seamlessly", "showcase", "showcases",
    "showcasing", "state-of-the-art", "streamline", "streamlined", "supercharge",
    "synergies", "synergy", "tapestry", "testament", "transformative", "underscore",
    "underscores", "unleash", "utilise", "utilize", "utilizes", "vibrant", "world-class",
}

ERA = [
    "delve", "delves", "delving", "tapestry", "testament", "pivotal", "crucial",
    "underscore", "underscores", "highlighting", "showcasing", "fostering", "bolstered",
    "garner", "garnered", "intricate", "interplay", "vibrant", "meticulously", "landscape",
    "leverage", "leveraging", "utilize", "utilizes", "seamless", "seamlessly", "robust",
    "empower", "empowering", "unlock", "supercharge", "game-changer", "game-changing",
    "revolutionary", "world-class", "cutting-edge", "best-in-class", "multifaceted",
    "dependable", "echoed", "quietly", "universally",
]
STRONG_WORDS = {
    "delve", "delves", "delving", "tapestry", "testament", "game-changer", "game-changing",
    "world-class", "cutting-edge", "best-in-class", "supercharge", "seamless", "seamlessly",
    "leverage", "leveraging", "utilize", "utilizes", "pivotal", "multifaceted", "synergy",
}

RULES: list[tuple[str, str, str, str]] = [  # (rule, severity, regex, hint)
    ("not-x-but-y", S, r"\bnot (?:just|only|merely)\b[^.!?]{1,80}\bbut\b|\b(?:it|this|that)(?:'|\u2019)?s not\b[^.!?]{1,60}[,;]\s*(?:it(?:'|\u2019)?s|but)\b|\b(?:isn|aren|wasn|doesn|don)(?:'|\u2019)t (?:just |only |merely |about )[^.!?]{1,60}[,;.]\s*(?:it|they|that|this)(?:'|\u2019)?s?\b|\bmore than just\b", "state the point directly"),
    ("closer", S, r"(?:^|\n\n)\s*(?:that(?:'|\u2019)?s (?:the|what|why)[^.\n]{0,30}\.|let that sink in\.?|read that again\.?|that matters\.|full stop\.|period\.|and that(?:'|\u2019)?s (?:okay|fine)\.)", "cut the bow-wrapping closer"),
    ("run-up", S, r"(?:^|[.!?]\s+)(?:here(?:'|\u2019)?s (?:the thing|what|why|how|the kicker)|honestly\?|look,|let(?:'|\u2019)?s (?:dive|break|unpack|explore|be real)|let me be (?:clear|honest)|to be (?:clear|honest|fair),|make no mistake|the (?:hard|real|uncomfortable) (?:part|truth|question) is|worth (?:stating|noting|saying)|unpopular opinion:|plot twist:|in (?:an era|a world) (?:where|of)\b|in today(?:'|\u2019)?s (?:fast[- ]paced|rapidly|modern|digital)\b)", "open straight on the point"),
    ("announced-importance", S, r"\bthis matters because\b|\bwhy [\w ]{1,25} matters\b|\bthe (?:stakes|implications|consequences) are (?:high|significant|real)\b|\bat (?:its|the) core\b|\bwhat really matters\b", "name the concrete consequence"),
    ("arguing-with-no-one", S, r"\b(?:i(?:'|\u2019)?m not saying|don(?:'|\u2019)t get me wrong|this is not to say|a tempting approach|you might think)\b", "drop the strawman defense and state the claim"),
    ("ing-tail", S, r",\s+(?:(?:thereby|seamlessly|effectively|ultimately|further|quietly|actively|directly|indirectly|continually|consistently)\s+)?(?:highlighting|underscoring|showcasing|reflecting|ensuring|emphasi[sz]ing|fostering|cultivating|symbolizing|encompassing|contributing to)\b", "end the sentence on the fact, or move the result into the main clause"),
    ("significance", S, r"\b(?:a testament to|pivotal moment|plays an? (?:key|crucial|vital|pivotal) role|evolving landscape|indelible mark|setting the stage|despite (?:these|its|the) challenges|the future (?:looks|is) bright|marks a (?:shift|milestone|new chapter)|underscores? (?:its|the) importance|rich tapestry)\b", "give the fact and stop"),
    ("copula-dodge", S, r"\b(?:boasts|functions as|stands as|serves as|refers to|represents a)\b", "write is / has"),
    ("vague-authority", S, r"\b(?:experts (?:say|argue|believe|agree)|studies show|industry (?:reports|experts|observers)|observers (?:have )?(?:note|cite)d?|some critics (?:argue|say))\b", "name the source, or cut"),
    ("sales-language", S, r"\b(?:breathtaking|nestled|in the heart of|groundbreaking|renowned|diverse array|must-visit|game[- ]chang(?:er|ing)|revolutioni[sz]e|cutting[- ]edge|best[- ]in[- ]class|world[- ]class|seamless(?:ly)?|supercharge|unlock the)\b", "say what it actually does"),
    ("chatbot", S, r"\b(?:i hope this helps|certainly!|of course!|great question|you(?:'|\u2019)re absolutely right|would you like|you (?:would|(?:'|\u2019)d) like me to|let me know if you (?:would|(?:'|\u2019)d) like|want me to\b[^.?]{0,40}\?|as an ai|happy to help)\b", "remove chat wrapper, keep the content"),
    ("fake-enthusiasm", S, r"\b(?:excited to (?:announce|share)|thrilled|delighted to|can(?:'|\u2019)t wait to)\b", "state the news plainly"),
    ("signoff-filler", S, r"\b(?:hope this (?:email |message )?finds you well|please don(?:'|\u2019)t hesitate|feel free to reach out|i wanted to reach out|looking forward to (?:hearing|connecting)|circl(?:e|ing) back|at your earliest convenience)\b", "lead with the ask and a date"),
    ("knowledge-limit", S, r"\b(?:as of my last|up to my last|while specific details are (?:limited|scarce)|based on (?:the )?available information|not (?:widely|publicly) (?:available|documented))\b", "say what the source doesn't show, or cut"),
    ("about-the-doc", S, r"\b(?:the table below|this section (?:is|covers)|in this (?:section|document)|as we(?:'|\u2019)ll see|the rest of this)\b", "give the content directly, not a tour of it"),
    ("bold-label-list", S, r"(?m)^\s*[-*]\s+\*\*[^*\n]+?:?\*\*:?\s", "turn into prose or drop the bold labels"),
    ("negation-then-correction", S, r"(?:^|[.!?]\s+)(?:this|that|it|they|these) (?:isn(?:'|\u2019)t|aren(?:'|\u2019)t|doesn(?:'|\u2019)t|does not|is not|are not|was not|wasn(?:'|\u2019)t)\b[^.!?]{0,60}[.!?]\s+(?:it(?:'|\u2019)s|it is|it means|they(?:'|\u2019)re|that(?:'|\u2019)s|the real|what matters)\b", "state the claim directly; skip the strawman negation"),
    ("symmetric-hedge", W, r"\bwhile\b[^.!?]{5,80},\s*(?:it|they|this|that)\s+also\s+(?:introduces?|presents?|brings?|creates?|requires?|struggles?|fails?|lacks?|faces?|misses?|comes? with|falls? short)\b|\bon (?:the )?one hand\b[^.!?]{5,100}\bon the other hand\b", "commit to the judgment first; add only a decision-changing caveat"),
    ("dead-metaphor", W, r"\b(?:north star|flywheel|load[- ]bearing|a dial worth turning|the wedge|scaffolding|substrate)\b", "replace dead abstract metaphor with the concrete mechanism"),
    ("stacked-hedge", W, r"\b(?:could|may|might) (?:potentially|possibly|arguably)\b|\bit(?:'|\u2019)?s (?:also )?possible that\b", "one 'may' at most"),
    ("rhetorical-self-answer", W, r"\b(?:the (?:result|catch|kicker|upshot|truth|secret|lesson|reality|problem|reason)\?|what if\b[^.?]{1,60}\?|think about it:)", "make a direct statement"),
    ("filler-transition", W, r"(?:^|[.!?]\s+)(?:ultimately|overall|additionally|moreover|furthermore|importantly|interestingly|notably),", "cut the transition word and start with the point"),
    ("hyphen-after-noun", W, r"\b(?:is|are|was|were) (?:high|well|long|real|client|user)-(?:quality|known|documented|term|time|facing|friendly)\b", "drop the hyphen after the noun"),
    ("filler-phrase", W, r"\b(?:in order to|due to the fact that|it is important to note|it(?:'|\u2019)?s worth noting|a wide range of|at the end of the day|when it comes to)\b", "plain version or delete"),
]

CONTRACTIONS_RE = re.compile(
    r"\b(?:i|you|we|they|he|she|it|that|there|here|who|what|where|when|why|how|don|doesn|didn|won|wouldn|shouldn|couldn|can|isn|aren|wasn|weren|hasn|haven|hadn|let)(?:'|\u2019)(?:m|re|ve|ll|d|s|t)\b",
    re.I,
)
UNCONTRACTED_RE = re.compile(
    r"\b(?:do not|does not|did not|will not|would not|should not|could not|cannot|is not|are not|was not|were not|have not|has not|it is|that is|we are|you are|they are|i am)\b",
    re.I,
)


def load_docstyle_words() -> set[str]:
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
                                return {w.lower() for w in words}
            except OSError:
                continue
    return set(FALLBACK_DOCSTYLE_WORDS)


def strip_markdown_noise(text: str) -> str:
    """Strip frontmatter, fenced code, inline code, markdown images, and link URLs."""
    body = re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S)
    body = re.sub(r"```.*?```", " ", body, flags=re.S)
    body = re.sub(r"`[^`\n]+`", " ", body)
    body = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", body)
    body = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", body)
    return body


def split_sentences(t: str) -> list[str]:
    # Protect common abbreviations from false splits
    abbr = ("e.g.", "i.e.", "vs.", "Mr.", "Mrs.", "Ms.", "Dr.", "U.S.", "a.m.", "p.m.", "etc.")
    masked = t
    for idx, a in enumerate(abbr):
        masked = masked.replace(a, f"\x01{idx}\x02")
    raw = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n{2,}", masked) if len(s.split()) >= 1]
    out = []
    for s in raw:
        for idx, a in enumerate(abbr):
            s = s.replace(f"\x01{idx}\x02", a)
        out.append(s)
    return out


def _percentile(sorted_vals: list[int], p: float) -> float:
    if not sorted_vals:
        return 0.0
    k = (len(sorted_vals) - 1) * p
    f = int(k)
    c = min(f + 1, len(sorted_vals) - 1)
    return round(sorted_vals[f] + (sorted_vals[c] - sorted_vals[f]) * (k - f), 1)


def compute_metrics(text: str) -> dict[str, Any]:
    """Compute quantitative stylometric Voice DNA metrics for a text or corpus."""
    body = strip_markdown_noise(text)
    words = re.findall(r"[A-Za-z0-9'\u2019-]+", body)
    n = max(len(words), 1)
    ss = split_sentences(body)
    lens = [len(s.split()) for s in ss]
    sorted_lens = sorted(lens)
    avg_s = round(sum(lens) / max(len(lens), 1), 1)
    cv = round(statistics.pstdev(lens) / (sum(lens) / len(lens)), 2) if len(lens) >= 3 and sum(lens) else 0.0

    paras = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip() and not p.strip().startswith("#")]
    para_sent_counts = [len(split_sentences(p)) for p in paras]
    avg_para_s = round(sum(para_sent_counts) / max(len(para_sent_counts), 1), 1)

    contractions = len(CONTRACTIONS_RE.findall(body))
    uncontracted = len(UNCONTRACTED_RE.findall(body))
    dashes = len(re.findall(r"\u2014|\u2013| -- ", body))
    parens = body.count("(")
    questions = body.count("?")
    excl = len(re.findall(r"!(?!=)", body))
    commas = body.count(",")
    colons = body.count(":")
    semis = body.count(";")

    openers = collections.Counter(
        re.sub(r"^[^A-Za-z]+", "", s.split()[0]).lower()
        for s in ss
        if s.split() and re.sub(r"^[^A-Za-z]+", "", s.split()[0])
    )
    top_openers = [w for w, _ in openers.most_common(6)]

    return {
        "words": len(words),
        "sentences": len(ss),
        "avg_sentence": avg_s,
        "sentence_cv": cv,
        "p25_sentence": _percentile(sorted_lens, 0.25),
        "p75_sentence": _percentile(sorted_lens, 0.75),
        "short_sentence_pct": round(100 * sum(1 for x in lens if x <= 8) / max(len(lens), 1), 1),
        "long_sentence_pct": round(100 * sum(1 for x in lens if x >= 25) / max(len(lens), 1), 1),
        "contraction_per_100w": round(contractions / n * 100, 2),
        "uncontracted_count": uncontracted,
        "em_dash_per_1k": round(dashes / n * 1000, 2),
        "paren_per_1k": round(parens / n * 1000, 2),
        "question_per_1k": round(questions / n * 1000, 2),
        "exclam_per_1k": round(excl / n * 1000, 2),
        "comma_per_1k": round(commas / n * 1000, 2),
        "varied_punct_count": parens + questions + colons + semis + dashes,
        "avg_para_sentences": avg_para_s,
        "top_openers": top_openers,
    }


def extract_profile(texts: list[str]) -> dict[str, Any]:
    """Build a Voice DNA profile from one or more real writing samples."""
    joined = "\n\n".join(t.strip() for t in texts if t.strip())
    metrics = compute_metrics(joined)
    metrics["sample_count"] = len(texts)
    return metrics


def compare_profile(draft: dict[str, Any], profile: dict[str, Any]) -> list[dict[str, str]]:
    """Detect meaningful voice drift between a draft and an extracted Voice DNA profile."""
    findings: list[dict[str, str]] = []
    if draft["words"] < 50 or profile.get("words", 0) < 50:
        return findings

    p_avg = float(profile.get("avg_sentence", 16.0))
    if abs(draft["avg_sentence"] - p_avg) > max(6.0, p_avg * 0.4):
        findings.append({
            "severity": W,
            "rule": "voice-length-drift",
            "message": f"avg sentence {draft['avg_sentence']}w vs author profile {p_avg}w",
            "sample": "",
        })

    p_cv = float(profile.get("sentence_cv", 0.45))
    if draft["sentences"] >= 6 and p_cv >= 0.35 and draft["sentence_cv"] < p_cv - 0.18:
        findings.append({
            "severity": W,
            "rule": "voice-rhythm-drift",
            "message": f"sentence rhythm CV {draft['sentence_cv']} is flatter than author profile {p_cv}",
            "sample": "",
        })

    p_c = float(profile.get("contraction_per_100w", 0.0))
    if p_c >= 1.5 and draft["contraction_per_100w"] == 0 and draft["uncontracted_count"] >= 2:
        findings.append({
            "severity": W,
            "rule": "voice-contraction-drift",
            "message": f"0 contractions vs author profile {p_c}/100w; draft sounds stiff",
            "sample": "",
        })

    return findings


def lint_text(
    text: str,
    channel: str | None = None,
    strong_only: bool = False,
    profile: dict[str, Any] | None = None,
) -> dict[str, Any]:
    body = strip_markdown_noise(text)
    words = re.findall(r"[A-Za-z0-9'\u2019-]+", body)
    n = max(len(words), 1)
    metrics = compute_metrics(text)
    out: list[dict[str, str]] = []

    def add(sev: str, rule: str, msg: str, sample: str = "") -> None:
        out.append({"severity": sev, "rule": rule, "message": msg, "sample": sample[:90]})

    for rule, sev, rx, hint in RULES:
        ms = [m for m in re.finditer(rx, body, flags=re.I)]
        if ms:
            add(sev, rule, f"{len(ms)} hit(s): {hint}", ms[0].group(0).strip())

    # AI vocabulary clusters
    low = [w.lower().strip("'\u2019-") for w in words]
    banned = load_docstyle_words() | set(ERA)
    found: dict[str, int] = {}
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

    # Punctuation: respect voice profile if supplied; otherwise apply house defaults
    dashes = len(re.findall(r"\u2014|\u2013| -- ", body))
    profile_uses_dashes = bool(profile and float(profile.get("em_dash_per_1k", 0)) >= 1.5)
    if dashes and not profile_uses_dashes:
        add(
            S if dashes / n * 1000 > 2 else W,
            "dash",
            f"{dashes} em/en dash(es); rewrite the clause or use parentheses instead of swapping in a comma",
        )

    excl = len(re.findall(r"!(?!=)", body))
    profile_uses_excl = bool(profile and float(profile.get("exclam_per_1k", 0)) >= 2.0)
    if excl and not profile_uses_excl:
        add(S if channel == "app" else W, "exclamation", f"{excl} exclamation mark(s)")

    if body.count(";") / n * 1000 > 2:
        add(W, "semicolons", f"{body.count(';')} semicolons; use a period")
    if re.search(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]", body):
        add(W, "emoji", "emoji present; remove unless the channel calls for it")

    heads = re.findall(r"(?m)^#{1,4}\s+(.+)$", body)
    tc = [
        h
        for h in heads
        if len(h.split()) >= 3 and sum(1 for x in h.split() if x[:1].isupper()) >= len(h.split()) - 1
    ]
    if tc:
        add(W, "title-case-heading", f"{len(tc)} Title Case heading(s), e.g. {tc[0][:50]!r}")

    ss = split_sentences(body)
    lens = [len(s.split()) for s in ss]

    # Parataxis chain (fake-casual bro-poetry: 3+ consecutive <=5-word sentences)
    run_short = 0
    for idx, length in enumerate(lens):
        if length <= 5:
            run_short += 1
            if run_short == 3:
                sample_chain = " ".join(ss[idx - 2 : idx + 1])
                add(S, "parataxis-chain", "3+ consecutive micro-sentences (AI bro-poetry cadence); merge into natural syntax", sample_chain)
                break
        else:
            run_short = 0

    # Sentence length: strict 20w cap ONLY for app microcopy; sprawling >45w warning elsewhere
    if channel == "app":
        long_s = [s for s in ss if len(s.split()) > 20]
        if long_s:
            add(W, "long-sentence", f"{len(long_s)} sentence(s) over 20-word app microcopy cap", long_s[0])
    else:
        sprawl = [s for s in ss if len(s.split()) > 45]
        if sprawl:
            add(W, "sprawling-sentence", f"{len(sprawl)} sentence(s) over 45 words; check readability", sprawl[0])

    # Anti-"anti-AI" stiffness checks
    if len(lens) >= 6 and metrics["sentence_cv"] < 0.28:
        add(
            W,
            "metronome-rhythm",
            f"sentence lengths are too uniform (CV {metrics['sentence_cv']}); reads like stiff anti-AI prose",
        )

    if (
        channel in ("email", "dm", "x", "essay")
        and metrics["words"] >= 60
        and metrics["contraction_per_100w"] == 0
        and metrics["uncontracted_count"] >= 2
        and not (profile and float(profile.get("contraction_per_100w", 1.0)) < 0.5)
    ):
        add(
            W,
            "no-contractions",
            f"0 contractions with {metrics['uncontracted_count']} expandable form(s) in {channel}; reads stiff",
        )

    if metrics["words"] >= 120 and metrics["comma_per_1k"] > 75 and metrics["varied_punct_count"] == 0:
        add(
            W,
            "comma-flatness",
            "comma-only prose with zero punctuation variety; break or restructure clauses",
        )

    # Repeated openers
    openers = [s.split()[0].lower() for s in ss if s.split()]
    for i in range(len(openers) - 2):
        if openers[i] == openers[i + 1] == openers[i + 2] and openers[i].isalpha():
            add(W, "repeated-opener", f"3 sentences in a row start with {openers[i]!r}", ss[i])
            break

    # Forced triads
    triads = re.findall(r"\b[a-z]{3,16},\s+[a-z]{3,16},?\s+and\s+[a-z]{3,16}\b", body, flags=re.I)
    if len(triads) >= 2:
        add(W, "triad", f"{len(triads)} three-item lists; keep only real threes", triads[0])

    # Standalone one-line paragraph after a long paragraph
    paras = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip() and not p.strip().startswith("#")]
    one_liners = [
        paras[i]
        for i in range(1, len(paras))
        if len(paras[i].split()) <= 10 and len(paras[i - 1].split()) >= 25
    ]
    if one_liners:
        add(
            W,
            "one-line-paragraph",
            f"{len(one_liners)} one-line paragraph(s) after a long one; cut if it only restates",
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
    elif channel == "doc":
        long_heads = [h for h in heads if len(h.split()) > 8]
        if long_heads:
            add(W, "doc-heading-long", f"{len(long_heads)} heading(s) over 8 words", long_heads[0])
    elif channel == "app":
        if re.search(r"\boops\b", body, flags=re.I):
            add(S, "app-oops", "remove 'oops' from app copy; state what happened and what to do next")

    # Voice DNA profile drift checks
    if profile:
        out.extend(compare_profile(metrics, profile))

    if strong_only:
        out = [o for o in out if o["severity"] == S]

    return {
        "words": metrics["words"],
        "avg_sentence": round(metrics["avg_sentence"]),
        "metrics": metrics,
        "findings": out,
    }


def run_selftest() -> int:
    # 1. Wordlist loads without crashing
    wl = load_docstyle_words()
    assert "delve" in wl and "tapestry" in wl, "wordlist missing core words"

    # 2. Classic AI slop triggers Strong findings
    slop = (
        "Here's the thing: our platform isn't just fast, it's transformative. "
        "It leverages cutting-edge automation, seamlessly underscoring our commitment to excellence. "
        "That's the real win.\n\nI hope this helps!"
    )
    r_slop = lint_text(slop)
    rules_slop = {f["rule"] for f in r_slop["findings"]}
    assert {"not-x-but-y", "run-up", "ing-tail", "ai-vocabulary", "chatbot"}.issubset(rules_slop), rules_slop

    # 3. Real human prose with varied rhythm (including a 32-word sentence!) passes with 0 Strong findings
    clean_essay = (
        "Almost every early-stage team that agonizes over database choice ends up in the same place two years later: "
        "wishing they'd just picked Postgres on day one and spent the saved month talking to users. "
        "That's the whole lesson. "
        "Yes, you'll eventually learn how vacuuming and connection pooling work (probably right when you can afford someone who enjoys that)."
    )
    r_clean = lint_text(clean_essay, channel="essay")
    strong_clean = [f for f in r_clean["findings"] if f["severity"] == S]
    assert not strong_clean, f"unexpected strong tells on clean essay: {strong_clean}"
    assert "long-sentence" not in {f["rule"] for f in r_clean["findings"]}, "essay should not enforce 25w STE cap"

    # 4. Parataxis bro-poetry chain caught as Strong
    bro = "No fluff. No noise. Just signal. Ship faster today."
    r_bro = lint_text(bro, channel="x")
    assert "parataxis-chain" in {f["rule"] for f in r_bro["findings"]}, r_bro

    # 5. Stiff anti-AI metronome + zero contractions caught
    stiff = (
        "We checked the server logs after the morning outage on Tuesday. "
        "We found that the worker process did not release its database lock. "
        "It is clear that we cannot ship this patch before the weekend. "
        "We are going to add a short timeout to the worker queue. "
        "We do not expect any downtime during the next rolling deploy cycle. "
        "You are welcome to review the pull request before noon on Friday."
    )
    r_stiff = lint_text(stiff, channel="email")
    stiff_rules = {f["rule"] for f in r_stiff["findings"]}
    assert "metronome-rhythm" in stiff_rules, f"missed metronome-rhythm: {stiff_rules}"
    assert "no-contractions" in stiff_rules, f"missed no-contractions: {stiff_rules}"

    # 6. Markdown code blocks & links stripped before linting
    md = "Check [the guide](https://example.com/delve-landscape) and run `delve --seamless`.\n```python\n# It's not just x, it's y\n```\n"
    r_md = lint_text(md)
    assert not r_md["findings"], f"markdown noise leaked into lint: {r_md['findings']}"

    # 7. Channel checks (email, x, app, doc)
    r_email = lint_text("Subject: This email subject line is way longer than fifty characters in total\n\nHi.", channel="email")
    assert "email-subject-long" in {f["rule"] for f in r_email["findings"]}
    r_x = lint_text("Shipped v2 today. #buildinpublic #indiehackers", channel="x")
    assert "x-hashtag-stack" in {f["rule"] for f in r_x["findings"]}
    r_app = lint_text("Oops! Something went wrong!", channel="app")
    assert {"app-oops", "exclamation"}.issubset({f["rule"] for f in r_app["findings"]})
    r_doc = lint_text("# This heading has way too many words for a clean document\n\nBody text.", channel="doc")
    assert "doc-heading-long" in {f["rule"] for f in r_doc["findings"]}

    # 8. Voice DNA profile extraction & matching (respects author's em-dash style & catches drift)
    author_samples = [
        "I don't buy the usual advice here—most teams don't have a tooling problem, they've got a taste problem. "
        "When we ripped out half our dashboard last month, support tickets dropped 40% in ten days. "
        "Nobody missed the extra toggles. Honestly, I'm still surprised how fast people adapted—we didn't even get one complaint.",
        "If you're spending three hours debating folder structure on a 400-line script, stop. "
        "Ship the ugly version first—then refactor the parts that actually hurt when real traffic hits. "
        "We've learned that the hard way twice this year.",
    ]
    prof = extract_profile(author_samples)
    assert prof["contraction_per_100w"] > 1.5 and prof["em_dash_per_1k"] > 1.5, prof
    # Draft with one em dash should NOT trigger dash warning when matched to this author's profile
    r_author = lint_text("We don't need a new framework—just cut the slow step and measure again.", profile=prof)
    assert "dash" not in {f["rule"] for f in r_author["findings"]}, r_author
    # Stiff zero-contraction draft SHOULD trigger voice-contraction-drift against this author's profile
    r_drift = lint_text(stiff, channel="essay", profile=prof)
    assert "voice-contraction-drift" in {f["rule"] for f in r_drift["findings"]}, r_drift

    # 9. --strong filter suppresses weak findings
    r_weak = lint_text("This is high-quality work.", strong_only=True)
    assert not r_weak["findings"], r_weak

    print("lint.py selftest: OK (9 checks passed)")
    return 0


def main() -> None:
    ap = argparse.ArgumentParser(description="Advisory prose, anti-AI stiffness, and Voice DNA checker.")
    ap.add_argument("files", nargs="*", help="File(s) to lint or profile (reads stdin if omitted)")
    ap.add_argument("--strong", action="store_true", help="Show strong tells only")
    ap.add_argument("--json", action="store_true", help="Emit JSON output")
    ap.add_argument("--channel", choices=["email", "dm", "x", "essay", "doc", "app"], help="Apply channel-specific checks")
    ap.add_argument("--profile", action="store_true", help="Extract a Voice DNA JSON profile from input file(s)")
    ap.add_argument("--out", help="Write --profile JSON to this file instead of stdout")
    ap.add_argument("--match-profile", help="Path to a Voice DNA JSON profile to check voice drift")
    ap.add_argument("--selftest", action="store_true", help="Run built-in self-tests and exit")
    a = ap.parse_args()

    if a.selftest:
        sys.exit(run_selftest())

    if a.profile:
        if a.files:
            texts = []
            for p in a.files:
                with open(p, encoding="utf-8", errors="ignore") as f:
                    texts.append(f.read())
        else:
            texts = [sys.stdin.read()]
        prof = extract_profile(texts)
        payload = json.dumps(prof, indent=2)
        if a.out:
            with open(a.out, "w", encoding="utf-8") as f:
                f.write(payload + "\n")
        else:
            print(payload)
        sys.exit(0)

    if a.files:
        with open(a.files[0], encoding="utf-8", errors="ignore") as f:
            text = f.read()
    else:
        text = sys.stdin.read()

    prof_data: dict[str, Any] | None = None
    if a.match_profile:
        with open(a.match_profile, encoding="utf-8") as f:
            prof_data = json.load(f)

    res = lint_text(text, channel=a.channel, strong_only=a.strong, profile=prof_data)
    out = res["findings"]

    if a.json:
        print(json.dumps({
            "words": res["words"],
            "avg_sentence": res["avg_sentence"],
            "metrics": res["metrics"],
            "findings": out,
        }, indent=2))
    else:
        m = res["metrics"]
        print(f"{res['words']} words, avg sentence {m['avg_sentence']}w (CV {m['sentence_cv']}, contractions {m['contraction_per_100w']}/100w)")
        for o in sorted(out, key=lambda o: o["severity"] != S):
            print(f"[{o['severity']}] {o['rule']}: {o['message']}" + (f"  <- {o['sample']!r}" if o["sample"] else ""))
        if not out:
            print("No tells found.")
    sys.exit(1 if any(o["severity"] == S for o in out) else 0)


if __name__ == "__main__":
    main()
