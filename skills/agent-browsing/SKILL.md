---
name: agent-browsing
description: "Use before reading or controlling web pages or native Mac apps. Route browsing and GUI automation through Aside (exec, repl, MCP or aside-computer-use) and follow its handoff rules."
---

# Agent browsing and computer use

Cohen's agents share one unified setup on this Mac: **Aside** (`aside`) comes first for both **web browsing** and **native macOS app automation**. If Aside can't connect after the retry in [If it's broken](#if-its-broken), say so and use the client's built-in browser pane for web pages. Search is Cohen's own browser and his default: never drive it, open tabs in it, run `open https://...` (which launches Search), or change the default.

## Pick the tool

| Job | Use | Skill / details |
| --- | --- | --- |
| Multi-step authenticated web task, SaaS workflow, or research | `aside exec "<prompt>"` or `aside` MCP `exec` | `aside-browser` (`aside guide`) |
| Direct DOM/screenshot inspection, deterministic QA, or scripted extraction | `aside repl` or `aside` MCP `repl` | `aside-browser` (`aside guide repl`) |
| Gmail, Docs, Sheets, Slack, Notion, LinkedIn, YouTube | Aside built-in site skills inside `aside repl` / `aside exec` | `aside skills list` |
| Native macOS app GUI automation | `aside-computer-use` MCP `repl` (`computer.getApp(...)`) | `aside-browser` |

- Public web search, scraping, docs, PDFs, or site crawls: use **`webd`** (`web_research`, `web_fetch`, `web_search`, `web_crawl`, `web_cache_query`) first — never `curl` or built-in fetch when `webd` is available.
- For any real web page (logged-in, interactive, JS-rendered, screenshots, DevTools/CDP), use **Aside** (`aside exec`, `aside repl`, or the `aside` MCP server).
- For any native Mac app GUI, use **Aside Computer Use** (`aside-computer-use` MCP).
- Do not use Ardia, `cua-driver`, ego lite (`ego-browser`), Lightpanda (`agent-browser`), OpenCode Browse (`browse`), Playwright, Chrome, `@playwright/mcp`, `chrome-devtools-mcp`, or Claude in Chrome unless Cohen explicitly asks for them.

## Finish cleanly and efficiently

Model turns dominate automation latency. Pack work into one `aside exec` prompt, one `aside repl` script, or one `aside-computer-use` `repl` call:

- GitHub: use `gh`, not the browser.
- Check `aside skills list` before driving Gmail, Docs, Sheets, Slack, Notion, LinkedIn, or YouTube through raw snapshots — many read without opening a tab.
- In `aside repl`, use `snapshot(page)` (`tree` first, then `diff` after actions) and `annotatedScreenshot(page)` for visual grounding. Never `.slice()` a snapshot.
- Use regex with `page.waitForURL(/\/path$/)` (not glob strings).
- In `aside-computer-use`, start with `var app = await computer.getApp('<name>')`, follow the per-app guidance it prints, and rely on `app.getAXState()` auto-diffing.
- Pass `--agent <client-id>` and `--title "<short task>"` so Cohen sees which agent is driving Aside.

## Stay out of Cohen's way & close what you open

- In `aside repl`, always open tabs with `openTab(url)` and close every tab you opened with `closeTab(tab)` before finishing (except tabs left open for an active handoff).
- Never use `page.context().newPage()` or `page.close()` in `aside repl`.
- Never bring Aside or target apps to the front unless a handoff needs Cohen to act.
- In `aside-computer-use`, quit any app you launched (`await app.quit()`) if it wasn't running before.

## Hand off to Cohen

Stop and hand the step to Cohen via `handOff(tab, { reason })` (or pause and report the app/window) for:

- sign-ins and passwords (unless piped via `aside repl --secret` / `secret()`),
- 2FA/SMS codes, passkeys, Touch ID, and CAPTCHAs,
- payments, checkouts, transfers, and anything that spends money,
- macOS permission prompts (Accessibility, Screen Recording, etc.) and Secure Input fields.

Never type a raw password, code, or card number into prompts, and never click Allow on a permission prompt.

## If it's broken

- Aside isn't running or reachable: launch it in the background (`open -g -a Aside`) and retry once.
- Check CLI auth/profile/settings: `aside account list`, `aside settings get`.
- Update the Aside CLI: `aside update`.
