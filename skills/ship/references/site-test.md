# First-visitor test

Three strangers try to reach one goal on a deployed preview or the live site, in a real browser. No code changes during the run.

Name the goal first: the one thing a new visitor came to do.

| Visitor | Tries | Fails on |
| --- | --- | --- |
| **Trust** | Pricing, terms, privacy, contact, checkout | A missing legal page; no renewal terms by the buy button; a different price at checkout; a preview that calls the wrong host |
| **Phone** | The whole path at 375 × 667, by touch, on slow 3G | Sideways scroll; text under 14 px; targets under 44 px; a covered main button; largest paint over 4 s |
| **Breaker** | Emoji, 5,000 characters, `<script>` and blanks in each field; double submit; Back and Refresh midway; two tabs; public pages without JavaScript | A 500 or blank page; junk accepted; two charges; lost input; code shown or run |

Measure sizes, overflow and paint with one script in `aside repl`, not by eye. Aside's tab stays desktop-wide: load the page in a 375 × 667 iframe for true phone layout.

Never pay for real, send a form that emails someone, or use personal data. Stop at checkout once the right product and price load.

Answer `PASS` or `FAIL` first. A blocker fails it: the goal cannot be reached, a broken payment, signup or legal page, lost data, or a broken phone layout. Then list findings by severity with the URL, step, expected and actual, and what you could not run.

Asked to fix? Fix every blocker and major issue in one pass, redeploy the preview and test again.
