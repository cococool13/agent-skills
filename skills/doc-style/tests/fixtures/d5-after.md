# TBP Microsoft 365 handoff

The Backpack Project, Inc. runs Microsoft 365 Business Basic at nonprofit staff pricing on the tenant thebackpackproject.onmicrosoft.com, approved through Microsoft Elevate on 2026-10-01. The claim order is 4d2ff46c-a9a3-4c22-967c-d10d27c933e7. The admin centers are the [Microsoft 365 admin center](https://admin.microsoft.com), the [Nonprofit Hub](https://nonprofit.microsoft.com) and [Entra](https://entra.microsoft.com).

## Accounts

| Address | Role | Notes |
| --- | --- | --- |
| admin@thebackpackproject.onmicrosoft.com | Global Admin, Basic | Break-glass only. MFA enrolled 2026-10-02. No day-to-day mail. |
| cohen@thebackpackproject.onmicrosoft.com | Global Admin, Basic | Day-to-day account. |
| info@thebackpackproject.onmicrosoft.com | Basic, interim user | Public org inbox until shared mailboxes work. |
| hello@thebackpackproject.onmicrosoft.com | Basic, interim user | Volunteer-facing inbox, same arrangement. |

Business Basic is active at $0 and renews 2027-10-02. Of 10 free seats, 4 are assigned and 6 are available. Temporary passwords for info, hello and cohen were relayed once in the owner chat. Rotate them on first login and never store them in this file.

## Mail and domain

Public MX already points to Microsoft 365 (thebackpackproject-org.mail.protection.outlook.com, priority 0), confirmed through public DoH and the Cloudflare API on 2026-10-02. Earlier guidance to keep Google MX is obsolete for MX. Keep the Google Workspace account until mail is proven and Cohen approves retirement, and never delete it without an export. The October 28 G4NP consult still applies to that decision, not to MX.

The domain is verified (TXT MS=ms11953108) and set as Default, but Microsoft still shows "Incomplete setup" because the wizard errors out and offers no Check health. The mail records were applied by hand in Cloudflare per Microsoft Learn: MX, SPF TXT and an Autodiscover CNAME. Google's MX was already gone from public DNS before Microsoft's was added. The alias cohen@thebackpackproject.org is added; the admin, info and hello aliases are in progress.

Still open: DKIM is deferred because the portal was blank, so don't invent selector CNAMEs. Add an optional primary SMTP address on the org domain and run send and receive tests on TBP mailboxes only. Shared mailboxes for info and hello were blocked by Microsoft UI and API errors; retry later or keep the interim users.

## Operator checklist

1. Sign in to the admin center as Global Admin.
2. Billing, Your products: Business Basic shows Active at $0.
3. Users, Active users: check who has Global Admin.
4. Shared mailboxes: check the info and hello members.
5. Entra: check Security defaults and MFA status.
6. Teams: check TBP Ops team membership.
7. Nonprofit Hub: confirm the grants are still valid and the optional $2k Azure claim is inside its window.

## Do not without Cohen's yes

- Buy paid SKUs (Business Premium, Copilot, E3, E5).
- Change MX or remove live mail DNS on thebackpackproject.org or .ngo. MX is already Microsoft; don't revert it without a plan.
- Invent DKIM selector CNAMEs.
- Delete the admin@ break-glass account.
- Remove MFA or security defaults.
