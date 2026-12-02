# TBP Microsoft 365 — Handoff pack

**Org:** BACKPACK PROJECT INC / The Backpack Project, Inc.  
**Tenant:** thebackpackproject.onmicrosoft.com  
**Nonprofit:** Microsoft Elevate approved 2026-10-01  
**SKU:** Microsoft 365 Business Basic (Nonprofit Staff Pricing) — claim order `4d2ff46c-a9a3-4c22-967c-d10d27c933e7`  
**Admin centers:** https://admin.microsoft.com · https://nonprofit.microsoft.com · https://entra.microsoft.com  

## Break-glass
- Global Admin: `admin@thebackpackproject.onmicrosoft.com` (MFA enrolled 2026-10-02)
- Day-to-day: `cohen@thebackpackproject.onmicrosoft.com` (to be Global Admin + Basic)

## Clean mailbox map (target)
| Address | Type | Purpose |
| --- | --- | --- |
| admin@…onmicrosoft.com | User | Break-glass only; MFA; no day-to-day mail |
| cohen@…onmicrosoft.com | User | Cohen daily M365 / Teams |
| info@…onmicrosoft.com | Shared (prefer) | Public org inbox |
| hello@…onmicrosoft.com | Shared (prefer) | Friendly public / volunteers |

**MX already points to Microsoft 365** (public DoH + Cloudflare API, 2026-10-02). Prior “don’t move MX / keep Google MX” dual-mail guidance is **obsolete for MX**. Keep Google Workspace **account** alive until mail is proven and Cohen approves retirement (G4NP consult Oct 28 still relevant for Workspace decision / export — not for MX).

## Mail plan (post-MX cut)
1. Public MX is Exchange Online (`thebackpackproject-org.mail.protection.outlook.com`).
2. Finish DKIM + optional primary SMTP @org + send/receive tests on TBP mailboxes only.
3. Google Workspace: do **not** delete without export; Cohen decides retirement after mail proven.
4. Never invent DKIM selector CNAMEs.

## Operator checklist (new volunteer / board handoff)
1. Sign in admin.microsoft.com as Global Admin.
2. Billing → Your products → Business Basic Active / $0.
3. Users → Active users → who has Global Admin.
4. Shared mailboxes → info / hello members.
5. Entra → Security defaults / MFA status.
6. Teams → TBP Ops team membership.
7. Nonprofit Hub → grants still valid; Azure $2k optional claim within window.

## Do not without Cohen yes
- Paid SKUs (Business Premium, Copilot, E3/E5)
- Changing MX / removing live mail DNS on thebackpackproject.org or .ngo (MX already Microsoft; don’t revert without plan)
- Inventing DKIM selector CNAMEs
- Deleting admin@ break-glass
- Removing MFA / security defaults

## Setup status 2026-10-02 ~9:12 ET
- Order: 4d2ff46c-a9a3-4c22-967c-d10d27c933e7
- Business Basic Active / Free; initially 1 seat (cohen assigned); renews 2027-10-02
- cohen@thebackpackproject.onmicrosoft.com created (Basic); first-sign-in password change required — temp relayed to Cohen in chat once
- admin@ Global Administrator, initially unlicensed
- Shared mailboxes + GA for cohen + TBP Ops Teams: in progress (seat bump)
- Google MX for thebackpackproject.org: unchanged

## Setup status 2026-10-02 ~9:19 ET
- Business Basic: 10 seats free/active; 2 assigned (cohen@, admin@)
- Global Admin: admin@ + cohen@ (Entra)
- Teams: TBP Ops exists; cohen@ owner
- Shared mailboxes info@ / hello@: blocked by Microsoft UI/API errors — retry later or create user mailboxes as interim
- DNS/MX: unchanged; no paid SKUs

## Mailboxes 2026-10-02 ~9:22 ET
| UPN | Role | Notes |
| --- | --- | --- |
| admin@thebackpackproject.onmicrosoft.com | Global Admin + Basic | Break-glass |
| cohen@thebackpackproject.onmicrosoft.com | Global Admin + Basic | Day-to-day |
| info@thebackpackproject.onmicrosoft.com | Basic (interim user) | Public inbox until shared mail works |
| hello@thebackpackproject.onmicrosoft.com | Basic (interim user) | Friendly public until shared mail works |
Seats: 10 purchased free; 4 assigned; 6 available.
Temp passwords for info/hello/cohen were relayed once in owner chat — rotate on first login; do not store in this file.

## Domain cutover progress (2026-10-02 ~10:25 ET)
- Cloudflare account: The Backpack Project; zone DNS OK.
- TXT verify `MS=ms11953108` added and M365 verification **succeeded**.
- Domain is Default but Incomplete setup.
- Wizard “Add your own DNS records” errored; MX/SPF/DKIM not yet captured. Google MX still live — do not cut until Microsoft records applied + mail tested.

## Domain cutover progress (2026-10-02 ~10:38 ET)
- Cloudflare DNS: MX `thebackpackproject-org.mail.protection.outlook.com` pri 0; SPF TXT; Autodiscover CNAME; verify TXT `MS=ms11953108`. Google DoH sees MX; Cloudflare DoH lagged earlier.
- M365: domain verified, **Default**, still **Incomplete setup** (wizard “An error occurred” — no Check health). Mail DNS applied manually per Learn standards.
- Alias: `cohen@thebackpackproject.org` added on cohen@…onmicrosoft.com. Remaining admin/info/hello aliases in progress.
- DKIM: deferred (portal blank). Google Workspace MX already absent from public DNS before Microsoft MX added.
