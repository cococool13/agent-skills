---
name: launch-qa-five-personas
description: "Run 5 first-time-visitor browser QA passes on a deployed or preview URL and return ranked pass/fail findings. Not for copy/positioning review (preship-four-personas) or code edits."
context: fork
argument-hint: "<live or preview URL> [success goal]"
---

# Launch QA: five first-time visitors

Adapted from RoundtableSpace's 5-persona QA pattern: evidence required, blockers gate `/ship`, nothing real gets submitted.

## Inputs

- **URL:** the real deployed or preview URL (Cloudflare preview or production). Never a local mock, static screenshot, or source code alone.
- **First success:** the one thing a new visitor came to do (e.g., claim an offer, start test-mode checkout, sign up, download the app). Take it from the project's `AGENTS.md` / brief, or state your pick in one line.
- **Browser:** use `agent-browsing` (Aside) first, or the built-in browser pane if Aside is unavailable. If no browser connects, stop and report `"Launch QA did not run: no browser"`. Do not judge from code.

## Preflight (1 command before launching personas)

Verify the URL responds cleanly and legal routes exist before spending browser turns:

```bash
BASE="<URL>"; BASE="${BASE%/}"
for p in "" "/privacy" "/terms"; do printf "%-10s " "${p:-/}"; curl -sSL -o /dev/null -w "%{http_code} -> %{url_effective}\n" "${BASE}${p}"; done
```

Also check for Workers preview vs production mismatches (wrong checkout/API host, stale preview links, or missing env config) when testing a preview URL.

## Guardrails

- Never submit a real payment. Use Stripe test mode, a preview with test keys, or stop at checkout and confirm it loads with the right product and price.
- Never submit a form that emails a person, writes to a production list, or messages a sponsor or customer. Fill the form, check validation, and stop before submit (submit only on a preview with a test inbox, or when Cohen says so).
- No new accounts on third-party services. No real personal data (`test+qa@example.com`-style values only).
- No invented results. Every finding has evidence. If a check could not run, mark it `"not run"` with the reason.
- Read-only toward production data and repo files. Do not fix code during the run; fixes come after the report.

## The five visitors

Run each visitor in a fresh browser context (no cookies, no cache). If the client supports subagents (`context: fork`), run in parallel; otherwise run all five sequentially in one session. Each starts at the landing page and goes for the first success.

| # | Visitor | Mission | What they try | Fail when |
|---|---------|---------|---------------|-----------|
| 1 | **Impatient** | Reach the first success as fast as possible. | Skims. Clicks the first button they see. Ignores body copy. Quits at the first error or dead end. | Main action not obvious within 5 s. First success needs >3 clicks or >60 s. Any error, spinner >3 s, or dead link on the path. |
| 2 | **Skeptic (live trust)** | Verify live trust and billing mechanics before signing up or paying (copy/claim critique belongs in `preship-four-personas`). | Opens `/pricing`, `/terms`, `/privacy`, checkout, and contact links. Compares displayed prices against live checkout and checks preview vs production hosts. | Broken or missing `/privacy` or `/terms` page. Renewal/cancellation terms absent next to the live subscribe action. Price or plan differs between landing page and checkout, or preview points to wrong host. |
| 3 | **Mobile** | Complete the flow on a phone. | 375 × 667 viewport, touch, throttled to Slow 3G (or closest preset). | Horizontal scroll. Text <14 px or cut off. Tap targets <44 px or overlapping. Sticky bars covering the CTA. LCP >4 s on Slow 3G. Mouse-only steps. |
| 4 | **Non-native English speaker** | Finish using only literal UI labels. | Follows labels word by word. Does not guess idioms, puns, or icon-only buttons. | Label needs hidden context. Idiom or slang on the path. Icon-only action with no accessible name. Error message does not say what to do next. |
| 5 | **Breaker** | Make the site fail. | Pastes junk (emoji, 5,000 chars, `<script>`, SQL quotes, spaces only) into every field. Leaves required fields empty. Double-clicks submit. Hits Back and Refresh mid-flow. Opens flow in two tabs. Disables JS once on public marketing/SSR pages only (skip JS-off for authenticated SPAs). | 500 or blank page. Junk accepted without clear error. Bad input does not return 4xx on API routes. Double-click creates duplicate records/charges. Back/Refresh loses state silently. Unescaped input rendered. Public marketing/SSR content invisible with JS off. |

All five also record console errors/warnings, failed network requests (4xx/5xx), and timings (LCP and time to first success).

## Evidence per finding

- Screenshot at the moment of confusion or failure saved under `/tmp/launch-qa/<repo>-<YYYY-MM-DD>/<visitor>/` (never inside `docs/qa/` so the repo stays clean before `/ship`).
- URL, viewport, and exact step.
- Console error text or failed request (method, path, status).
- Timing in seconds for speed findings.
- One line: expected vs actual.

## Output

Write `/tmp/launch-qa/<repo>-<YYYY-MM-DD>/launch-qa.md` and return the path plus the verdict in your reply.

1. **Verdict:** `PASS` or `FAIL` in line one (`FAIL` when any blocker is open).
2. **Ranked findings table**, sorted by severity, then by how many visitors hit it:

| Rank | Severity | Finding | Visitors who hit it | Evidence | Suggested fix |
|------|----------|---------|---------------------|----------|---------------|

3. **Severity:**
   - **Blocker:** cannot reach first success; payment, signup, or legal page broken/missing; data loss, double charge, security issue, 500, console error on path; broken mobile layout on path; preview/prod host mismatch.
   - **Major:** first success reached with real friction (confusing label, slow step, missing error message).
   - **Nit:** polish, spacing, or off-path issue.
4. **Not run:** each check that could not run, and why.

## After the report

When Cohen or the build prompt says to fix: fix every blocker and major in one pass, redeploy the preview, then rerun all five visitors on the new build. Ship only when the rerun verdict is `PASS`.
