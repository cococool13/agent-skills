---
name: new-build-recipe
description: "Use when starting a new product or app from scratch, or rebuilding one in a new repo: study a reference, pick design refs, build, add guardrails. Not for upgrading an existing repo (repo-upgrade)."
---

# New build recipe

Four phases, in order. Read the project's `AGENTS.md` first if one exists; it wins.

## 1. Study the reference (only when there is one)

Skip when the build has no existing product to learn from.

- Use `reverse-engineer-anything` (REA MCP) within legal scope (websites, public docs, network traffic of licensed software; decompile native binaries only where the license allows).
- Find the top 10 user complaints in reviews and forums for this product and its closest rivals, quoting users with source links (`web-research-routing` to pick the search tool).
- **Exit criteria:** `brief/findings.md` committed in the repo with features, flows, data shapes, and sourced complaints — zero copied code or assets.

## 2. Pick design references

Read `~/.agents/design-refs/DESIGN-PREFS.md`. Cohen's dislikes and the chosen mood win over skill defaults.

- Pick the mood, then query Stacks (`search_library`, `list_designs`, `plan_workflow`, `build_starter_kit`, `get_brief`).
- Pull real UI flows/screens via `mobbin-design` (Inspo when connected; `refero-design` secondary).
- Draft one canvas before writing application code, picking the first available tool in order: `Paper` → `Stitch` → Figma `use_figma` → `tesseract-design` → `canvas` (visualizing layout first catches hierarchy mistakes in minutes instead of after wiring state).
- Use `hallmark` for a new site/page, `redesign-existing-projects` for redesigning an existing site, or `appllama-app-design-skill` / `swiftui-expert-skill` for iPhone.
- **Exit criteria:** Mood, reference links/screens, and one canvas artifact chosen and approved before writing application code.

## 3. Build

- Use `be-delusional` when scoping ambitious targets before implementation.
- Build one vertical slice at a time against the approved canvas and verify it live before starting the next; name new project folders in kebab-case under `~/src/`.
- A Mac app installs with a double-click from a designed disk image: follow `~/src/mac-dmg/README.md` when you write its `scripts/package.sh`.
- Before committing, run `unslop` on UI surfaces, `code-review` on the diff, project tests/linters, and live UI verification via `agent-browsing` (Aside) or the built-in browser pane.
- **Exit criteria:** Core user flows work end to end in a real browser/device, all project tests and linters pass, and `unslop` + `code-review` report zero blocker/major findings.

## 4. Add guardrails

Initialize gitleaks allowlists and verify zero-config CI v2 detection (global hooks in `~/.config/ci/hooks` already enforce `ci check-fast` on commit and `ci check` on push):

```bash
bash ~/.agents/skills/gitleaks-preflight/scripts/init-config.sh .
ci detect
ci check
```

- Create a minimal `AGENTS.md` (commands, stack, deploy target, `ci check` / `ci ship` gate, key constraints).
- Add a minimal `ci.toml` only when the repo needs custom or path-scoped parallel stages beyond `ci detect` defaults (never add legacy `.ci/` kits or `lefthook` pre-push hooks).
- **Exit criteria:** `.gitleaks.toml` and `AGENTS.md` (plus `ci.toml` if customized) are committed, and `ci check-fast` + `ci check` pass on the first commit.
