#!/usr/bin/env bash
# Repo-scoped gitleaks check: staged, git history, working tree, and tracked secret files.
# Never prints secret values; emits count, rule ID, file, and line only.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

summarize_json() {
  local label="$1"
  python3 -c '
import json, sys

label = sys.argv[1]
raw = sys.stdin.read().strip()
if not raw:
    print(f"  {label}: LEAKS (no JSON findings emitted)", file=sys.stderr)
    sys.exit(0)
try:
    data = json.loads(raw)
except ValueError:
    print(f"  {label}: LEAKS (unparseable scanner report; raw output withheld)", file=sys.stderr)
    sys.exit(0)
if not isinstance(data, list):
    data = []
print(f"  {label}: {len(data)} finding(s)", file=sys.stderr)
for item in data:
    rule = item.get("RuleID") or item.get("ruleID") or "unknown"
    path = item.get("File") or item.get("file") or "unknown"
    line = item.get("StartLine") or item.get("startLine") or 0
    print(f"    - {rule} {path}:{line}", file=sys.stderr)
' "$label"
}

check_tracked_secrets() {
  local repo="$1"
  python3 - "$repo" <<'PY'
import re, subprocess, sys

repo = sys.argv[1]
res = subprocess.run(["git", "-C", repo, "ls-files", "-z"], capture_output=True, text=True)
if res.returncode != 0:
    sys.exit(0)
files = [f for f in res.stdout.split("\0") if f]
secret_re = re.compile(
    r"(?:^|/)\.env(?:$|\.)|(?:^|/)\.dev\.vars$|(?:^|/)Secrets\.(?:swift|xcconfig)$|(?:^|/)LocalSecrets\.plist$|(?:^|/)credentials\.json$|\.pem$|\.key$",
    re.I,
)
example_re = re.compile(r"(?:^|/)\.env(?:\.[^/]+)*\.(?:example|sample|template)$", re.I)
bad = [f for f in files if secret_re.search(f) and not example_re.search(f)]
if bad:
    print(f"  tracked-secrets: {len(bad)} forbidden file(s) tracked in git:", file=sys.stderr)
    for path in bad:
        print(f"    - {path}", file=sys.stderr)
    sys.exit(1)
print("  tracked-secrets: clean", file=sys.stderr)
sys.exit(0)
PY
}

run_preflight() {
  local repo="$1"
  repo="$(cd "$repo" && pwd)"
  cd "$repo"

  if ! command -v gitleaks >/dev/null 2>&1; then
    echo "gitleaks: not installed (brew install gitleaks)" >&2
    return 2
  fi

  local CONFIG=()
  if [[ -f "$repo/.gitleaks.toml" ]]; then
    CONFIG=(--config "$repo/.gitleaks.toml")
  elif [[ -f "$HOME/.config/gitleaks/config.toml" ]]; then
    CONFIG=(--config "$HOME/.config/gitleaks/config.toml")
  fi

  echo "gitleaks preflight: $repo" >&2

  local fail=0
  local is_git=0
  if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    is_git=1
  fi

  run_mode() {
    local label="$1"
    shift
    local report rc=0
    report="$(gitleaks "$@" ${CONFIG[@]+"${CONFIG[@]}"} --redact --no-banner --log-level error --report-format json --report-path - --exit-code 1 . 2>/dev/null)" || rc=$?
    if [[ "$rc" -eq 0 ]]; then
      echo "  $label: clean" >&2
    elif [[ "$rc" -eq 1 ]]; then
      printf '%s' "$report" | summarize_json "$label"
      fail=1
    else
      echo "  $label: scanner error (exit $rc)" >&2
      fail=1
    fi
  }

  if [[ "$is_git" -eq 1 ]]; then
    echo "→ staged changes" >&2
    run_mode "staged" git --staged

    echo "→ git history" >&2
    run_mode "git" git
  fi

  echo "→ working tree" >&2
  run_mode "dir" dir

  if [[ "$is_git" -eq 1 ]]; then
    echo "→ tracked secret files" >&2
    if ! check_tracked_secrets "$repo"; then
      fail=1
    fi
  fi

  if [[ "$fail" -eq 0 ]]; then
    echo "gitleaks: clean"
    return 0
  fi
  return 1
}

selftest() {
  if ! command -v gitleaks >/dev/null 2>&1; then
    echo "selftest skipped: gitleaks not installed" >&2
    return 2
  fi

  local tmp
  tmp="$(mktemp -d)"
  trap 'rm -rf "$tmp"' RETURN

  local fake_token
  fake_token="$(printf '%s_%s%s' 'ghp' 'Zq7Rk2Lm9Xw4Tb8Nc1' 'Vd6Hf3Jg5Ps0Ya2Ue7Wi')"
  local repo="$tmp/repo"
  mkdir -p "$repo"
  git -C "$repo" init -q -b main
  git -C "$repo" config user.name "Test"
  git -C "$repo" config user.email "test@example.invalid"
  git -C "$repo" config commit.gpgsign false

  # 1. Clean baseline + .env.example passes
  printf 'KEY=\n' > "$repo/.env.example"
  git -C "$repo" add .env.example
  git -C "$repo" commit -q -m "init"
  if ! out="$(run_preflight "$repo" 2>&1)"; then
    echo "selftest FAIL: clean repo failed: $out" >&2
    return 1
  fi

  # 2. Fake secret fails and value is NEVER printed
  printf 'token = "%s"\n' "$fake_token" > "$repo/leak.txt"
  local rc=0
  out="$(run_preflight "$repo" 2>&1)" || rc=$?
  if [[ "$rc" -ne 1 ]]; then
    echo "selftest FAIL: expected exit 1 for fake secret, got $rc" >&2
    return 1
  fi
  if [[ "$out" == *"$fake_token"* ]]; then
    echo "selftest FAIL: secret value leaked into output" >&2
    return 1
  fi
  if [[ "$out" != *"leak.txt"* ]]; then
    echo "selftest FAIL: expected filename in report, got: $out" >&2
    return 1
  fi
  rm -f "$repo/leak.txt"

  # 3. Tracked .env fails even without a high-entropy secret
  printf 'FOO=bar\n' > "$repo/.env"
  git -C "$repo" add -f .env
  rc=0
  out="$(run_preflight "$repo" 2>&1)" || rc=$?
  if [[ "$rc" -ne 1 ]] || [[ "$out" != *"tracked-secrets"* ]]; then
    echo "selftest FAIL: expected tracked .env failure, got rc=$rc out=$out" >&2
    return 1
  fi
  git -C "$repo" rm -q -f --cached .env
  rm -f "$repo/.env"

  # 4. .next/ allowlist via init-config.sh passes
  bash "$SCRIPT_DIR/init-config.sh" "$repo" >/dev/null
  mkdir -p "$repo/.next/cache"
  printf 'token = "%s"\n' "$fake_token" > "$repo/.next/cache/bundle.js"
  if ! out="$(run_preflight "$repo" 2>&1)"; then
    echo "selftest FAIL: .next/ allowlist did not pass: $out" >&2
    return 1
  fi

  echo "gitleaks-preflight selftest: ok"
  return 0
}

if [[ "${1:-}" == "--selftest" ]]; then
  selftest
  exit $?
fi

run_preflight "${1:-.}"
exit $?
