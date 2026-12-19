---
name: stack-check
description: "Check that Stripe, RevenueCat, PostHog, and App Store Connect agree on plans, prices, entitlements, and events. Read-only. Do not use to edit prices, products, or billing setup."
context: fork
---

# Stack check

Read-only. Never create, update, refund, or publish anything. Report what disagrees and propose fixes; apply none without Cohen's yes.

## 1. Scope and discovery

Name the product and which services it uses. Discover product IDs, entitlement names, and event names in order:
1. Project `AGENTS.md` (primary source of truth).
2. Fallback discovery if missing or incomplete: project `CLAUDE.md`, `~/src/mecca/REPOS.md`, `~/src/licensing` (for Stripe web/Mac products), and local StoreKit/RevenueCat/analytics source constants.

Never read `.env*`, `.dev.vars`, or credential files.

## 2. Inventory each service (read-only)

- **Stripe MCP** (read tools only; web and Mac licensing via `~/src/licensing`): products, prices, payment links/checkout config, live vs test mode.
- **RevenueCat MCP**: products, entitlements, offerings, packages, and store state per product.
- **App Store Connect (`asc` CLI, read-only)**:
  - `asc apps list` (resolve app ID)
  - `asc subscriptions list --app <APP_ID>` and `asc subscriptions pricing prices list --subscription-id <SUB_ID> --resolved --territory USA`
  - `asc iap list --app <APP_ID>`
  - Project read-only `asc` helper scripts when present.
- **PostHog MCP**: purchase, trial, paywall, and churn events sent by the app, using a **14-day** lookback for active volume and a **30-day** lookback for low-volume or churn events (report last-seen timestamp and count).

## 3. Normalize and compare

- **Price normalization**: Compare prices in **USD on the US storefront** per billing period (monthly, annual, lifetime), noting introductory/trial terms and any tax-inclusive vs tax-exclusive discrepancy.
- **Entitlement mapping**: Every active store product maps to one RevenueCat product granting the expected entitlement inside the active offering.
- **Analytics parity**: Every live purchase path fires the expected PostHog event, with recent events present for live products.
- **Environment hygiene**: Nothing live points to an archived, sandbox, or test product or key.

## 4. Report

Output one table with columns: `Item | Stripe | RevenueCat | App Store Connect | PostHog | Status | Proposed Fix`.

Use only these status values:
- `OK` — all applicable services agree and were directly verified.
- `MISMATCH` — services disagree, or a live reference points to archived/test state.
- `UNVERIFIED` — a service or tool was unavailable or lacked auth (list what could not be read).
- `N/A` — service does not apply to this product (e.g., web-only product has no App Store Connect).
