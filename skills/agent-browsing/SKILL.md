---
name: agent-browsing
description: "Use before opening, reading, or acting on a web page or Mac app; routes across Ardia, agent-browser (Lightpanda), OpenCode Browse, and cua-driver with handoff rules."
---

# Agent browsing and computer use

Cohen's agents share one setup on this Mac. Ardia is the agents' primary browser, with `agent-browser` (Lightpanda) for low-RAM parallel public reads. Search is Cohen's own browser and his default: never drive it, open tabs in it, run `open https://...` (which launches Search), or change the default.

## Pick the tool

| Job | Use | Skill / details |
| --- | --- | --- |
| Read, debug, or act on a web page (logged-in, interactive, JS, DevTools) | `ardia browse` in Ardia | `ardia` (`ardia --skill` prints it) |
| Unauthenticated bulk / parallel / same-directory subagent reads (low RAM) | `agent-browser --session <id>` (defaults to Lightpanda via `~/.agent-browser/config.json`) | `agent-browser --help` |
| A page `ardia browse` can't handle (fails twice the same way, or needs handoff, demonstrate, or tab recording) | OpenCode Browse MCP (`browse`) inside Ardia | its MCP tools, or `browse --help` |
| A native Mac app | cua-driver through `ardia computer` (CLI) or the `cua-driver` MCP server | `cua-driver` |

- Plain static docs or an API with no login: `curl` or the client's web fetch is fine. Use `agent-browser` (Lightpanda) when parallel JS-rendered public reads need low RAM or `--session <id>` isolation in the same working directory. Use Ardia when logins, full Chromium rendering, DevTools (`errors`, `network`, `react`, `perf`, `logpoint`, `cdp`), or the user's session matter.
- **Lightpanda escalation rule:** Lightpanda has no GPU/WebGL renderer and cannot pass Cloudflare Turnstile or anti-bot checks. If `agent-browser` returns HTTP 403, a challenge page, or an empty DOM, **never retry on Lightpanda** — escalate immediately to `ardia browse`.
- Don't use Playwright, Chrome, `@playwright/mcp`, `chrome-devtools-mcp`, Claude in Chrome, or the client's own computer-use tools unless Cohen names them (e.g., on-demand `playwright-cli --browser webkit` for Safari parity or `chrome-devtools-mcp` for WebMCP testing).

## Finish in one call

Model turns, not the browser, are most of a browsing task's time (about 80% when measured). Aim for one tool call that opens, waits on a page signal, extracts and closes.

- GitHub: use `gh`, not the browser.
- `scripts/abx` (in this skill's folder) does the common jobs in one call and prints JSON. It closes its own tabs and never signs in, submits, sends or buys:
  - `abx pages <url>... --grep '<regex>' [--slider <volume>]`: text of several pages at once (pricing, docs, comparisons).
  - `abx form <url> --fill 'label:title=…' --fill 'label:description=line1\nline2'`: fills up to the submit button, reads the fields back, reports the button, never clicks it.
  - `abx mac read <bundle-id> [--url <deep-link>] [--query <text>]`: a Mac app window as text, no screenshot. It reports `was_running`; quit the app if that is false.
  - `abx cf get <api-v4-path>`: a Cloudflare API read through the signed-in dashboard.
  - `--out <file>` writes the answer in the same call. Results are final: don't re-check them in the browser.
- Anything else: one `ardia browse read <url>…` or one `ardia browse script`. Wait with `page.wait('<selector>')` or `page.wait({fn})`, never `wait <ms>` or reload-and-hope. Read text (`read`, `query`, `form`), don't screenshot.

## Stay in the background

- `ardia browse open <url>` opens a background tab of your own. Use `ardia browse here` or `tab active` only when Cohen asks about the page he is on.
- Never use `--show` or bring Ardia to the front unless a handoff needs Cohen to look.
- cua-driver acts on background windows by default. Don't take the screen, the pointer or the keyboard. If an app only takes foreground input, stop and say so.

## Close what you open

- End every Ardia task with `ardia browse close` (it closes only the tabs your session opened), except tabs left open for an active handoff.
- End every `agent-browser` task with `agent-browser --session <id> close` so no background Lightpanda daemon lingers.
- OpenCode Browse: close your tabs with its `tabs` MCP tool (there is no `browse tabs close` CLI subcommand), or close Ardia session tabs with `ardia browse close`—again, except tabs left open for an active handoff.
- cua-driver: quit only apps you launched, and only if they weren't already running.

## Hand off to Cohen

Stop and hand the step to Cohen for:

- sign-ins and passwords,
- 2FA codes, passkeys and CAPTCHAs,
- payments, checkouts, transfers and anything that spends money,
- macOS permission prompts (Accessibility, Screen Recording and the like).

How:

- In Ardia: leave the tab open and tell Cohen its title and URL, or use OpenCode Browse's `handoff` tool, which shows him a card and waits for Continue.
- In a Mac app: say which app and window need him and what to do, then wait.
- Never type a password, code or card number, and never click Allow on a permission prompt.

## If it's broken

- `ardia browse` says it can't reach Ardia: launch Ardia in the background (`open -g -a Ardia`) and retry once. Command line control must be on (`Settings > "Let the ardia command control Ardia"`).
- OpenCode Browse not paired: run `browse status`. If it isn't paired, ask Cohen to run `browse pair` and enter the code in the extension's Options in Ardia.
- cua-driver permission errors: run `cua-driver permissions status`. If a grant is missing, ask Cohen to run `ardia computer permissions grant` and switch CuaDriver on in System Settings.
