#!/bin/bash
# Build and install the native Rust multi-call guard binary (agent-hooks) from this repo
# into ~/.agents/hooks, only after all contract tests pass. Falls back to the Python
# reference scripts only when cargo is unavailable.
# The installed guards are mode 500 and immutable (chflags uchg); this script lifts and restores that flag.
set -euo pipefail

SCRIPTS_DIR="$(cd "$(dirname "$0")" && pwd)"
SRC="$SCRIPTS_DIR/hooks"
CRATE="$SRC/agent-hooks"
DEST="${HOME}/.agents/hooks"
NATIVE_HOOKS=(guard-shell.py deny-env-read.py approve-once.py session-budget.py stop-check.py lint-dirty.py)
EXTRA_FILES=(test_guard.py)
NATIVE_FILES=(agent-hooks "${NATIVE_HOOKS[@]}")

if command -v cargo >/dev/null 2>&1 && [ -f "$CRATE/Cargo.toml" ]; then
  cargo build --locked --release --manifest-path "$CRATE/Cargo.toml"
  BIN="$CRATE/target/release/agent-hooks"

  mkdir -p "$DEST"
  chmod 700 "$DEST"
  STAGE="$(mktemp -d "$DEST/.stage.XXXXXX")"
  cleanup() {
    rm -rf "$STAGE"
    if [[ "$unlocked" == yes ]]; then
      for f in "${NATIVE_FILES[@]}"; do
        if [[ -f "$DEST/$f" ]]; then chflags uchg "$DEST/$f"; fi
      done
    fi
  }
  unlocked=no
  trap cleanup EXIT
  cp "$BIN" "$STAGE/agent-hooks"
  chmod 500 "$STAGE/agent-hooks"
  for f in "${NATIVE_HOOKS[@]}"; do
    ln "$STAGE/agent-hooks" "$STAGE/$f"
  done

  for f in "${EXTRA_FILES[@]}"; do
    cp "$SRC/$f" "$STAGE/$f"
    chmod 500 "$STAGE/$f"
  done

  verify_hooks() {
    /usr/bin/python3 "$1/test_guard.py" "$1"
    HOOKS_DIR="$1" /usr/bin/python3 -m unittest discover -s "$SCRIPTS_DIR" -p test_shared_hooks.py
    "$1/session-budget.py" --selftest
    "$1/stop-check.py" --selftest
    "$1/lint-dirty.py" --selftest
  }
  verify_hooks "$STAGE"

  # Same-volume renames keep each entry executable throughout the update.
  for f in "${NATIVE_FILES[@]}" "${EXTRA_FILES[@]}"; do
    if [[ -L "$DEST/$f" || -d "$DEST/$f" ]]; then
      echo "Unexpected hook destination: $DEST/$f" >&2
      exit 1
    fi
  done
  unlocked=yes
  for f in "${NATIVE_FILES[@]}" "${EXTRA_FILES[@]}"; do
    if [[ -f "$DEST/$f" ]]; then chflags nouchg "$DEST/$f"; fi
    mv -f "$STAGE/$f" "$DEST/$f"
  done
  # All native names share this inode.
  chflags uchg "$DEST/agent-hooks"
  unlocked=no
  verify_hooks "$DEST"
  echo "synced native agent-hooks (${#NATIVE_HOOKS[@]} hooks + ${#EXTRA_FILES[@]} extras) to $DEST"
else
  if [[ -f "$DEST/agent-hooks" ]]; then
    echo "Native hooks already installed. Restore Cargo and the crate before syncing." >&2
    exit 1
  fi
  FILES=(guard-shell.py deny-env-read.py approve-once.py session-budget.py lint-dirty.py stop-check.py test_guard.py)
  PY_LOCKED=(guard-shell.py deny-env-read.py approve-once.py lint-dirty.py)

  /usr/bin/python3 "$SRC/test_guard.py" "$SRC"
  /usr/bin/python3 "$SRC/session-budget.py" --selftest
  /usr/bin/python3 "$SRC/lint-dirty.py" --selftest
  /usr/bin/python3 "$SRC/stop-check.py" --selftest

  mkdir -p "$DEST"
  chmod 700 "$DEST"
  for f in "${FILES[@]}"; do
    if [ -e "$DEST/$f" ] || [ -L "$DEST/$f" ]; then
      chflags nouchg "$DEST/$f" 2>/dev/null || true
      chmod 700 "$DEST/$f" 2>/dev/null || true
      rm -f "$DEST/$f"
    fi
    cp "$SRC/$f" "$DEST/$f"
    chmod 500 "$DEST/$f"
  done
  for f in "${PY_LOCKED[@]}"; do
    chflags uchg "$DEST/$f"
  done

  /usr/bin/python3 "$DEST/test_guard.py" "$DEST"
  echo "synced ${#FILES[@]} Python hook files to $DEST"
fi
