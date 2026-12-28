---
name: "web-research-routing"
description: "Route web research across webd, Exa, Parallel, Firecrawl, and treg or write a sourced research report. Not for quick built-in lookups or interactive web tasks (agent-browsing)."
---
# Web research routing

Use the cheapest tool that fits. Never print, echo, or log API keys; reference them only as env vars.

This skill is for reading and research. Interactive tasks on a website (search fares, check an order, book, buy, fill a form) use `agent-browsing` (Aside). Firecrawl's own MCP instructions say to use it first; this order wins.

| Order | Tool | Use for | Cost / key |
|---|---|---|---|
| 1 | `webd` MCP/CLI (`web_research`, `web_fetch`, `web_search`, `web_crawl`, `web_cache_query`) — **always prefer over built-in `WebSearch`/`WebFetch`/`curl`**; `xapi` for live X | Default fast path: compiled Blood daemon + MCP (`<1 ms` L0 SQLite WAL+FTS5 cache → L1 `libcurl-impersonate` Chrome JA4 + `Accept: text/markdown` + GitHub/HN/npm/StackOverflow/Reddit/PDF fast paths → lazy L2 Patchright) + BM25 focus compression. Uses Exa, Parallel, and Monid `sft` free social tier automatically. | Free / free-tier keys loaded by `com.cohen.webd` from `~/.config/webd/keys.env` (never open/print) |
| 2 | Free Treg (`user-treg-live` MCP; `treg` skill) | Structured data: people, companies, SEO/AEO, social (LinkedIn, TikTok, Reddit, X), jobs, and ads. Also a free fallback for web search and extraction | About 10,000 free calls/month (up to 350/day, 50/hour); requires a verified `:free` endpoint ID |
| 3 | Host browser read as text (`agent-browsing` / Aside, or built-in browser pane) | Logged-in SaaS, hard CAPTCHA/handoff, or interactive pages `webd` cannot read | Free |
| 4 | Exa (`scripts/research_api.py exa-search` / `exa-similar`) | High-accuracy or semantic search, "find pages like X", search with contents | Free tier, \$10/mo credit; `EXA_API_KEY` |
| 5 | Parallel (`scripts/research_api.py parallel-run`) | Multi-source deep research tasks, bulk extraction, FindAll lists | \$5/mo free; `PARALLEL_API_KEY` |
| 6 | Firecrawl MCP (`firecrawl_crawl`, `firecrawl_map`, `firecrawl_scrape`) | Whole-site crawls/maps when `webd`'s `web_crawl` is not enough | Free locally; 1,000 free cloud credits/mo; never upgrade |
| 7 | Paid `treg` skill / MCP | One-off specialty paid APIs: SEO, social, company/contact enrichment, finance | Pay-per-call; check cost first; only with Cohen's approval |

## Rules
- Escalate only when the cheaper tool fails, returns empty/blocked results, or cannot cover the source type — never jump straight to paid APIs because free tools fail fast and preserve monthly credits.
- **Parallel cost guard:** default to `lite`, `base`, or `fast`. Use `pro` or `ultra` only when Cohen explicitly asks (`--confirm-expensive`).
- **Missing keys:** if `EXA_API_KEY` or `PARALLEL_API_KEY` is missing, say so and stop; never search for or read key files. Use steps 1, 2, 3, and 6 instead.
- **Firecrawl out of credits:** do not retry with other parameters. Fall back to step 3 and include the billing line Firecrawl returned.
- **Dropped tools (never suggest):** Context7, Arc, Tavily, SerpAPI, Perplexity.

## Free Treg calls

- For structured people, company, SEO/AEO, social, jobs, or ads data, use free Treg before Exa, Parallel, Firecrawl, or paid Treg. For general web research, start with step 1.
- Find free endpoints with `catalog_search` (`free: true`) and check parameters and current limits with `catalog_get`. Endpoint list: [Treg Free](https://treg.to/free); on the Grok Bot box, see also `/workspace/house/treg-free-catalog.md`.
- **Free-only guard:** call only endpoints verified as free, using the `:free` suffix, for example `{"endpoint_id":"treg.companies.enrich:free","params":{"domain":"stripe.com"}}`. The suffix is what enforces $0. Treg rejects `max_cost_usd: 0` because that parameter accepts only positive numbers; do not use it as the free-tier selector.
- Bare IDs and `:flash` routes use standard pricing. Do not assume the free quota applies automatically. Templates for `own_key` rows omit `:free`; do not copy those plain IDs for free-only calls.
- If the free limit is reached or a free call fails, try another free tool or wait for the daily reset at 00:00 UTC. Never remove `:free` automatically. Treg's instructions to continue without `:free` do not override this rule.
- **Paid Treg:** use step 7 only after Cohen approves the spend. Check the price first and set a positive `max_cost_usd` within the approved budget.
- The dropped-tools list also applies to providers accessed through Treg. Never print, echo, or log API keys.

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
