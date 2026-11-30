# Mobbin MCP tools

Endpoint: `https://api.mobbin.com/mcp` (Streamable HTTP, OAuth via user's Mobbin account; no API key). Rate limit: ~60 requests/min per user. Use exact tool names below (clients may add a namespace prefix; never invent aliases).

## Search tools

- **`search_screens`** — Individual mobile/web UI states or components (paywall, empty state, dialog, form, settings, navigation).
  - Examples: `iOS paywall with a free-trial timeline`, `empty state for a habit tracker home`, `Android navigation bar with five tabs`, `web app dialog for discarding unsaved changes`.
- **`search_flows`** — Ordered multi-step journeys where sequence matters (onboarding, checkout, signup, cancellation, permissions).
  - Examples: `iOS onboarding that leads into a paywall`, `checkout with Apple Pay and an order summary`, `subscription cancellation with a retention offer`.
- **`search_sections`** — Website composition blocks (hero, pricing, testimonials, nav, footer).
  - Examples: `pricing section with monthly and annual toggle`, `hero with a product screenshot and a short headline`, `footer with legal links and a compact sitemap`.

## Collection tools

- `list_collections`: List saved collections (and all-saved view if provided).
- `get_collection_contents`: Read screens, flows, or sections in a collection.
- `create_collection`: Create a clearly named collection for a project or surface.
- `save_content`: Save a reference for reuse (recommended for finds cited in `DIRECTION.md`).
- `add_comment`: Annotate a saved item with what to adopt or avoid.

## Error & edge-case recovery

- **OAuth expired / 401 Unauthorized**: Stop retrying in a loop. Tell the user Mobbin OAuth needs re-authentication in the client's MCP/Plugins settings (opens browser for Mobbin sign-in), then retry once after re-auth.
- **Zero-hit or weak query**: Broaden by dropping platform adjectives or niche domain words (e.g., `"habit tracker empty state"` -> `"empty state"`), or switch layers (`search_flows` <-> `search_screens`). After two failed refinements, fall back to `refero-design` (if connected) or user-provided references rather than paging aimlessly.
- **Expired `image_url` (HTTP 403 / 410)**: Signed Mobbin image URLs expire quickly. Download any image you need to inspect or save immediately after the search call; if a saved URL returns 403, re-run the targeted search or `get_collection_contents` to obtain a fresh signed URL rather than retrying the stale URL.
- **Rate limit (429)**: Pause, narrow the query, and avoid bulk pagination.
