---
name: web-research-routing
description: "Route web research across webd, Exa, Parallel, Firecrawl, and treg or write a sourced research report. Not for quick built-in lookups or interactive web tasks (agent-browsing)."
---

# Web research routing

Use the cheapest tool that fits. Never print, echo, or log API keys; reference them only as env vars.

This skill is for reading and research. Interactive tasks on a website (search fares, check an order, book, buy, fill a form) use `agent-browsing` (Aside). Firecrawl's own MCP instructions say to use it first; this order wins.

| Order | Tool | Use for | Cost / key |
|---|---|---|---|
| 1 | `webd` MCP/CLI (`web_research`, `web_fetch`, `web_search`, `web_crawl`, `web_cache_query`); built-in search/fetch; `grokbot-handoff` / `xapi` for live X | Default fast path: 1-turn compound search + parallel stealth scrape (L0 SQLite FTS5 cache → L1 `curl_cffi` Chrome JA4 + `Accept: text/markdown` + GitHub/HN/npm/Reddit/PDF fast paths → L2 warm Patchright) + BM25 focus compression. Uses Exa, Parallel, and Monid `sft` free social tier (Reddit/TikTok/YouTube, 50/hr, 200/day) automatically. | Free / free-tier keys loaded by `com.cohen.webd` from `~/.config/webd/keys.env` (never open/print) |
| 2 | Host browser read as text (`agent-browsing` / Aside, or built-in browser pane) | Logged-in SaaS, hard CAPTCHA/handoff, or interactive pages `webd` cannot read | Free |
| 3 | Exa (`scripts/research_api.py exa-search` / `exa-similar`) | High-accuracy or semantic search, "find pages like X", search with contents | Free tier, \$10/mo credit; `EXA_API_KEY` |
| 4 | Parallel (`scripts/research_api.py parallel-run`) | Multi-source deep research tasks, bulk extraction, FindAll lists | \$5/mo free; `PARALLEL_API_KEY` |
| 5 | Firecrawl MCP (`firecrawl_crawl`, `firecrawl_map`, `firecrawl_scrape`) | Whole-site crawls/maps when `webd`'s `web_crawl` is not enough | Free locally; 1,000 free cloud credits/mo; never upgrade |
| 6 | `treg` skill / MCP | One-off specialty paid APIs: SEO, social, company/contact enrichment, finance | Pay-per-call; check cost first |

## Rules
- Escalate only when the cheaper tool fails, returns empty/blocked results, or cannot cover the source type — never jump straight to paid APIs because free tools fail fast and preserve monthly credits.
- **Parallel cost guard:** default to `lite`, `base`, or `fast`. Use `pro` or `ultra` only when Cohen explicitly asks (`--confirm-expensive`).
- **Missing keys:** if `EXA_API_KEY` or `PARALLEL_API_KEY` is missing, say so and stop; never search for or read key files. Use steps 1, 2, and 5 instead.
- **Firecrawl out of credits:** do not retry with other parameters. Fall back to step 2 and include the billing line Firecrawl returned.
- **Dropped tools (never suggest):** Context7, Arc, Tavily, SerpAPI, Perplexity.

## Research report contract

For any question that needs a written research note:
1. **Answer first:** state the conclusion or recommendation in the opening 2–3 sentences.
2. **Primary sources:** cite every non-obvious claim with its primary source URL and date (official docs, source code, specs, first-party APIs).
3. **Explicit gaps:** list what could not be verified or where sources conflicted in a dedicated `Unverified / gaps` section.
4. **Save location:** write one Markdown file where the repo keeps notes (or state the chosen path) and run in the current session unless background work was requested.

## Calling Exa and Parallel

Use [scripts/research_api.py](scripts/research_api.py) (zero dependencies, upfront env check without printing keys, proper JSON encoding, Parallel cost guard, and polling with timeout):

```bash
# Exa semantic search with page text
python3 "$HOME/.agents/skills/web-research-routing/scripts/research_api.py" exa-search "companies like Linear building issue trackers" --num-results 5

# Exa similar pages
python3 "$HOME/.agents/skills/web-research-routing/scripts/research_api.py" exa-similar "https://example.com" --num-results 5

# Parallel deep research (defaults to --processor base; polls until done or --timeout)
python3 "$HOME/.agents/skills/web-research-routing/scripts/research_api.py" parallel-run "Summarize the 2026 pricing of the top 3 vector databases" --processor base --timeout 180
```
