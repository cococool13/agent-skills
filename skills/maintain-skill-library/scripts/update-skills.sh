#!/bin/bash
# Weekly skills update (LaunchAgent com.cococool.skills-update, Monday 10:00).
# 1. Writes a diff report to ~/Library/Logs/skills-update/<date>.md (locked vs upstream HEAD).
# 2. Updates all tracked lock entries to latest using `npx -y skills@latest` (no pinned CLI or ref).
# 3. Reapplies instruction overrides, then overlays. Overrides go first because
#    post-update-patches.py stops while emil-design-eng still has its
#    "Initial Response" section, and the override removes that section.
# 4. Audits the library.
# --dry-run: report and checks only; changes nothing in ~/.agents/skills.
set -euo pipefail

DRY_RUN=0
[ "${1:-}" = "--dry-run" ] && DRY_RUN=1

# Node comes from ~/.local/share/node-current (kept on the nvm default by sync-claude-skills.py).
NVM_NODE_BIN="${HOME}/.local/share/node-current/bin"
export PATH="${NVM_NODE_BIN:+$NVM_NODE_BIN:}/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"
export DO_NOT_TRACK=1 DISABLE_TELEMETRY=1

MAINTENANCE_DIR="${HOME}/Projects/Agent Skills/skills/maintain-skill-library/scripts"
LOCK="${HOME}/.agents/.skill-lock.json"
LOG="${HOME}/Library/Logs/skills-update.log"
REPORT="${HOME}/Library/Logs/skills-update/$(date +%Y-%m-%d).md"
mkdir -p "$(dirname "$LOG")" "$(dirname "$REPORT")"

run() {
  echo "==== $(date -u +%Y-%m-%dT%H:%M:%SZ) dry_run=${DRY_RUN} ===="
  echo "skills=$(npx -y skills@latest --version 2>/dev/null || echo latest) node=$(command -v node || true)"
  python3 "${MAINTENANCE_DIR}/skill-refs.py" report --out "$REPORT"

  update_status=0
  targets=()
  # react-view-transitions: folder name and frontmatter name differ, so `skills update`
  # always fails on it ("No matching skills found"). It is updated by hand.
  while IFS= read -r name; do targets+=("$name"); done < <(jq -r '.skills | to_entries[] | select(.key != "react-view-transitions") | .key' "$LOCK")
  echo "updating to latest: ${#targets[@]} tracked skill(s)"

  if [ "$DRY_RUN" -eq 1 ]; then
    python3 "${MAINTENANCE_DIR}/apply-instruction-overrides.py" --check
    python3 "${MAINTENANCE_DIR}/audit-context.py"
    echo "==== dry run done ===="
    return 0
  fi

  if [ "${#targets[@]}" -gt 0 ]; then
    npx -y skills@latest update -g "${targets[@]}" </dev/null || update_status=$?
  fi
  python3 "${MAINTENANCE_DIR}/sync-claude-skills.py"
  # Overrides first: the overlay stops if emil-design-eng still has "## Initial Response".
  python3 "${MAINTENANCE_DIR}/apply-instruction-overrides.py"
  python3 "${MAINTENANCE_DIR}/post-update-patches.py"
  python3 "${MAINTENANCE_DIR}/audit-context.py"
  python3 "${MAINTENANCE_DIR}/prune-cursor-scan-paths.py"
  if [ "$update_status" -ne 0 ]; then
    echo "skills update failed; local overlays restored"
    return "$update_status"
  fi
  echo "==== done ===="
}

if [ "$DRY_RUN" -eq 1 ]; then
  run 2>&1 | tee -a "$LOG"
  exit "${PIPESTATUS[0]}"
fi
run >>"$LOG" 2>&1
