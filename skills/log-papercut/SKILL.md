---
name: log-papercut
description: "Use when a check, hook, build, test, or deploy step wastes time, flakes, or fails for an infra reason so it gets logged and fixed at the source. Not for product bugs or feature requests."
user-invocable: true
metadata:
  short-description: "Record CI/shipping friction at the source"
---

# Log Papercut

Use this habit whenever a check, hook, build, test, or deploy step wastes time, flakes, or fails for an infrastructure reason.

Run the bundled logger (or `.ci/bin/log-papercut` if the repo provides one):

```bash
python3 ~/.agents/skills/log-papercut/scripts/log_papercut.py \
  --category <ci-slow|flake|hook|deploy|e2e|tooling> \
  --summary "<one-line description>" \
  --impact "<time lost or failure mode>" \
  --cause "<suspected root cause>" \
  --fix "<suggested source-level fix>"
```

Appends one JSON line to `~/Projects/_ops/reports/papercuts.jsonl` (override with `--log` or `$PAPERCUTS_LOG`).

Rules:
- Log once per distinct root cause; do not spam duplicate lines in a retry loop.
- Never include secrets, tokens, or private user data in any field.
- Fix small papercuts in the same PR when in scope; otherwise log and keep moving.
