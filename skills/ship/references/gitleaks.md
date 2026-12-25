# Clear a gitleaks block

Never print a value, and never use `--no-verify`.

```bash
gitleaks git --staged --redact --no-banner -v .   # what a commit scans
gitleaks git --redact --no-banner -v .            # history
gitleaks dir --redact --no-banner -v .            # every file on disk, as Cursor does
```

Report only the rule, file and line.

| The hit is | Do |
| --- | --- |
| An ignored local file such as `.dev.vars` | Allow the path in `.gitleaks.toml`. No file yet? Copy [the template](../templates/gitleaks.toml) to the repo root. |
| A made-up test value | Allow that one finding by its fingerprint in `.gitleaksignore`. Never allow a whole rule. |
| A real secret, not pushed | Take it out of the commit and put it in `wrangler secret put <NAME>`, the Keychain or an ignored file. |
| A real secret, already pushed | Removing it is not enough. Tell Cohen which key to replace, then clean up. |

A secrets file that Git tracks is a leak even if the scan passes. List names with `git ls-files`, never contents.
