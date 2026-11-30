---
name: agent-browsing
description: "Use before opening, reading, or acting on a web page or operating a Mac app; picks Ardia or cua-driver and enforces browser handoff rules. Skip for plain curl or API fetches without login."
---

# Agent browsing and computer use

Cohen's agents share one setup on this Mac. Ardia is the agents' browser. Search is Cohen's own browser and his default: never drive it, open tabs in it, run `open https://...` (which launches Search), or change the default.

## Pick the tool

| Job | Use | Skill with the details |
| --- | --- | --- |
| Read or act on a web page | `ardia browse` in Ardia | `ardia` (`ardia --skill` prints it) |
| A page `ardia browse` can't handle (it fails twice the same way, or you need handoff, demonstrate or tab recording) | OpenCode Browse MCP (`browse`) inside Ardia | its MCP tools, or `browse --help` |
| A native Mac app | cua-driver through `ardia computer` (CLI) or the `cua-driver` MCP server | `cua-driver` |

- Plain docs or an API with no login: `curl` or the client's web fetch is fine. Use Ardia when logins, JavaScript or the user's session matter.
- Don't use Playwright, Chrome, Claude in Chrome or the client's own computer-use tools for this unless Cohen names them.

## Stay in the background

- `ardia browse open <url>` opens a background tab of your own. Use `ardia browse here` or `tab active` only when Cohen asks about the page he is on.
- Never use `--show` or bring Ardia to the front unless a handoff needs Cohen to look.
- cua-driver acts on background windows by default. Don't take the screen, the pointer or the keyboard. If an app only takes foreground input, stop and say so.

## Close what you open

- End every task with `ardia browse close` (it closes only the tabs your session opened), except tabs left open for an active handoff.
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
