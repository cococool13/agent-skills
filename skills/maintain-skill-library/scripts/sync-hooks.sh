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
LOCKED=(agent-hooks guard-shell.py deny-env-read.py approve-once.py lint-dirty.py)

if command -v cargo >/dev/null 2>&1 && [ -f "$CRATE/Cargo.toml" ]; then
  cargo build --release --manifest-path "$CRATE/Cargo.toml"
  BIN="$CRATE/target/release/agent-hooks"

  STAGE="$(mktemp -d "${TMPDIR:-/tmp}/agent-hooks-stage.XXXXXX")"
  trap 'rm -rf "$STAGE"' EXIT
  cp "$BIN" "$STAGE/agent-hooks"
  chmod 500 "$STAGE/agent-hooks"
  for f in "${NATIVE_HOOKS[@]}"; do
    ln "$STAGE/agent-hooks" "$STAGE/$f"
  done

  /usr/bin/python3 "$SRC/test_guard.py" "$STAGE"
  HOOKS_DIR="$STAGE" /usr/bin/python3 -m unittest discover -s "$SCRIPTS_DIR" -p test_shared_hooks.py
  "$STAGE/session-budget.py" --selftest
  "$STAGE/stop-check.py" --selftest
  "$STAGE/lint-dirty.py" --selftest

  mkdir -p "$DEST"
  chmod 700 "$DEST"
  for f in agent-hooks "${NATIVE_HOOKS[@]}" "${EXTRA_FILES[@]}"; do
    if [ -e "$DEST/$f" ] || [ -L "$DEST/$f" ]; then
      chflags nouchg "$DEST/$f" 2>/dev/null || true
      chmod 700 "$DEST/$f" 2>/dev/null || true
      rm -f "$DEST/$f"
    fi
  done

  cp "$BIN" "$DEST/agent-hooks"
  chmod 500 "$DEST/agent-hooks"
  for f in "${NATIVE_HOOKS[@]}"; do
    ln "$DEST/agent-hooks" "$DEST/$f"
  done
  for f in "${EXTRA_FILES[@]}"; do
    cp "$SRC/$f" "$DEST/$f"
    chmod 500 "$DEST/$f"
  done
  for f in "${LOCKED[@]}"; do
    chflags uchg "$DEST/$f"
  done

  /usr/bin/python3 "$DEST/test_guard.py" "$DEST"
  HOOKS_DIR="$DEST" /usr/bin/python3 -m unittest discover -s "$SCRIPTS_DIR" -p test_shared_hooks.py
  "$DEST/session-budget.py" --selftest
  "$DEST/stop-check.py" --selftest
  "$DEST/lint-dirty.py" --selftest
  echo "synced native agent-hooks (${#NATIVE_HOOKS[@]} hooks + ${#EXTRA_FILES[@]} extras) to $DEST"
else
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
