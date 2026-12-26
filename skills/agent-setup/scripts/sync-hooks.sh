#!/bin/bash
# Build the shared hooks (agent-hooks, one Rust binary with several names), test them,
# then install them into ~/.agents/hooks. With --check, build and test only.
# Installed hooks are mode 500 and immutable (chflags uchg); this script lifts and restores that flag.
set -euo pipefail

SCRIPTS_DIR="$(cd "$(dirname "$0")" && pwd)"
SRC="$SCRIPTS_DIR/hooks"
DEST="${HOME}/.agents/hooks"
HOOKS=(guard-shell.py deny-env-read.py session-budget.py stop-check.py lint-dirty.py)
FILES=(agent-hooks "${HOOKS[@]}" test_guard.py)
RETIRED=(approve-once.py)

check=no
[[ "${1:-}" != --check ]] || check=yes

# Build output stays out of the repo: it is 100 MB and skills are copied around.
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/.cache/agent-hooks-target}"
cargo build --quiet --locked --release --manifest-path "$SRC/agent-hooks/Cargo.toml"

unlocked=no
STAGE=
cleanup() {
  [[ -z "$STAGE" ]] || rm -rf "$STAGE"
  if [[ "$unlocked" == yes && -f "$DEST/agent-hooks" ]]; then chflags uchg "$DEST/agent-hooks"; fi
}
trap cleanup EXIT
if [[ "$check" == yes ]]; then
  STAGE="$(mktemp -d)"
else
  mkdir -p "$DEST"
  chmod 700 "$DEST"
  STAGE="$(mktemp -d "$DEST/.stage.XXXXXX")" # same volume, so installing is a rename
fi
cp "$CARGO_TARGET_DIR/release/agent-hooks" "$SRC/test_guard.py" "$STAGE/"
chmod 500 "$STAGE/agent-hooks" "$STAGE/test_guard.py"
for f in "${HOOKS[@]}"; do ln "$STAGE/agent-hooks" "$STAGE/$f"; done

verify_hooks() {
  /usr/bin/python3 "$1/test_guard.py" "$1"
  HOOKS_DIR="$1" /usr/bin/python3 "$SCRIPTS_DIR/test_shared_hooks.py"
  "$1/session-budget.py" --selftest
  "$1/stop-check.py" --selftest
  "$1/lint-dirty.py" --selftest
}
verify_hooks "$STAGE"
if [[ "$check" == yes ]]; then exit 0; fi

for f in "${FILES[@]}"; do
  if [[ -L "$DEST/$f" || -d "$DEST/$f" ]]; then
    echo "Unexpected hook destination: $DEST/$f" >&2
    exit 1
  fi
done
unlocked=yes
for f in "${FILES[@]}"; do
  if [[ -f "$DEST/$f" ]]; then chflags nouchg "$DEST/$f"; fi
  mv -f "$STAGE/$f" "$DEST/$f"
done
for f in "${RETIRED[@]}"; do
  if [[ -f "$DEST/$f" ]]; then chflags nouchg "$DEST/$f"; rm -f "$DEST/$f"; fi
done
chflags uchg "$DEST/agent-hooks" # every hook name shares this file
unlocked=no
verify_hooks "$DEST"
echo "synced ${#HOOKS[@]} hooks to $DEST"
