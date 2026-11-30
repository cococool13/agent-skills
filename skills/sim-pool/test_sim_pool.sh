#!/usr/bin/env bash
# Lightweight unit tests for sim-pool using mocked xcrun, simslim, plutil, and memory_pressure.
set -euo pipefail

script_dir="$(cd "$(dirname "$0")" && pwd)"
sim_pool="$script_dir/sim-pool"

tmpdir="$(mktemp -d)"
trap 'rm -rf "$tmpdir"' EXIT

mock_bin="$tmpdir/bin"
mock_state="$tmpdir/mock"
cache_dir="$tmpdir/cache"
mkdir -p "$mock_bin" "$mock_state" "$cache_dir"

UDID1="11111111-1111-1111-1111-111111111111"
UDID2="22222222-2222-2222-2222-222222222222"
STALE_UDID="99999999-9999-9999-9999-999999999999"

cat >"$tmpdir/pool.txt" <<EOF
$UDID1  Mock Sim 1 (slot 1)
$UDID2  Mock Sim 2 (slot 2)
EOF

cat >"$tmpdir/pool-stale.txt" <<EOF
$UDID1  Mock Sim 1 (slot 1)
$STALE_UDID  Missing Sim (slot 2)
EOF

cat >"$mock_bin/xcrun" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
# Mock xcrun simctl ...
shift # simctl
sub="$1"; shift
log="$MOCK_STATE/log.txt"
booted_file="$MOCK_STATE/booted.txt"
touch "$booted_file"

case "$sub" in
  list)
    # xcrun simctl list devices [booted] -j
    if [[ "$*" == *"booted"* ]]; then
      python3 - "$booted_file" <<'PY'
import json, sys
udids = [l.strip() for l in open(sys.argv[1]) if l.strip()]
print(json.dumps({"devices": {"runtime": [{"udid": u, "state": "Booted", "isAvailable": True} for u in udids]}}))
PY
    else
      python3 - "$MOCK_STATE" <<'PY'
import json, os, sys
udids = os.environ.get("MOCK_AVAIL_UDIDS", "").split()
print(json.dumps({"devices": {"runtime": [{"udid": u, "state": "Shutdown", "isAvailable": True} for u in udids]}}))
PY
    fi
    ;;
  shutdown)
    u="$1"
    echo "shutdown $u" >>"$log"
    grep -Fxv "$u" "$booted_file" >"$booted_file.tmp" || true
    mv "$booted_file.tmp" "$booted_file"
    ;;
  listapps)
    if [[ "${MOCK_FAIL_LISTAPPS:-0}" == "1" ]]; then
      exit 1
    fi
    echo '{"com.example.user":{"ApplicationType":"User"}}'
    ;;
  terminate)
    echo "terminate $1 $2" >>"$log"
    ;;
  uninstall)
    echo "uninstall $1 $2" >>"$log"
    ;;
  keychain)
    echo "keychain $1 $2" >>"$log"
    ;;
esac
EOF
chmod +x "$mock_bin/xcrun"

cat >"$mock_bin/simslim" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
sub="$1"; u="$2"
echo "simslim $sub $u" >>"$MOCK_STATE/log.txt"
if [[ "$sub" == "boot" ]]; then
  echo "$u" >>"$MOCK_STATE/booted.txt"
fi
EOF
chmod +x "$mock_bin/simslim"

cat >"$mock_bin/plutil" <<'EOF'
#!/usr/bin/env bash
cat
EOF
chmod +x "$mock_bin/plutil"

cat >"$mock_bin/memory_pressure" <<'EOF'
#!/usr/bin/env bash
echo "System-wide memory free percentage: 55%"
EOF
chmod +x "$mock_bin/memory_pressure"

export PATH="$mock_bin:$PATH"
export MOCK_STATE="$mock_state"
export MOCK_AVAIL_UDIDS="$UDID1 $UDID2"
export XDG_CACHE_HOME="$cache_dir"
export SIM_POOL_FILE="$tmpdir/pool.txt"

fail() { echo "FAIL: $*" >&2; exit 1; }

# 1. Verify macOS /bin/bash syntax & doctor OK
out="$(/bin/bash "$sim_pool" doctor)"
[[ "$out" == *"doctor ok"* ]] || fail "expected doctor ok, got: $out"

# 2. Doctor detects stale UDIDs
if SIM_POOL_FILE="$tmpdir/pool-stale.txt" /bin/bash "$sim_pool" doctor 2>"$tmpdir/err"; then
  fail "doctor should fail for stale UDID"
fi
grep -q "$STALE_UDID" "$tmpdir/err" || fail "doctor error missing stale UDID"

# 3. Preflight in run rejects stale pool fast
if SIM_POOL_FILE="$tmpdir/pool-stale.txt" /bin/bash "$sim_pool" run -- true 2>"$tmpdir/err"; then
  fail "run should fail fast for stale pool"
fi
grep -q "$STALE_UDID" "$tmpdir/err" || fail "run preflight missing stale UDID"

# 4. status works with empty slot dir (nullglob)
status_out="$(/bin/bash "$sim_pool" status)"
[[ "$status_out" == *"in use 0/2"* ]] || fail "unexpected status: $status_out"

# 5. run sets SIM_UDID, does not set WAIVE_SIM_ID, boots, wipes, and removes slot
: >"$mock_state/log.txt"
run_out="$(/bin/bash "$sim_pool" run -- /bin/bash -c 'echo "SIM=$SIM_UDID WAIVE=${WAIVE_SIM_ID:-unset}"')"
[[ "$run_out" == "SIM=$UDID1 WAIVE=unset" ]] || fail "unexpected run output: $run_out"
[[ ! -d "$cache_dir/sim-pool/slot-1" ]] || fail "slot-1 not cleaned up after run"
grep -q "simslim boot $UDID1" "$mock_state/log.txt" || fail "expected simslim boot"
grep -q "uninstall $UDID1 com.example.user" "$mock_state/log.txt" || fail "expected user app uninstall"
grep -q "shutdown $UDID1" "$mock_state/log.txt" || fail "expected shutdown"

# 6. EXIT trap still removes slot even when wipe fails
MOCK_FAIL_LISTAPPS=1 /bin/bash "$sim_pool" run -- true
[[ ! -d "$cache_dir/sim-pool/slot-1" ]] || fail "slot-1 leaked when wipe failed"

# 7. hold + release waits for holder to exit and cleans up slot
/bin/bash "$sim_pool" hold 5 >"$tmpdir/hold.out" 2>"$tmpdir/hold.err" &
hold_pid=$!
for _ in $(seq 1 50); do
  grep -q "^SIM_UDID=" "$tmpdir/hold.out" && break
  sleep 0.1
done
held_udid="$(sed -n 's/^SIM_UDID=//p' "$tmpdir/hold.out")"
[[ "$held_udid" == "$UDID1" ]] || fail "expected hold UDID1, got: $held_udid"
/bin/bash "$sim_pool" release "$held_udid"
! kill -0 "$hold_pid" 2>/dev/null || fail "holder process still running after release"
[[ ! -d "$cache_dir/sim-pool/slot-1" ]] || fail "slot-1 still exists after release"

# 8. Stale slot with dead PID is reclaimed outside mutex
mkdir -p "$cache_dir/sim-pool/slot-1"
echo 999999 >"$cache_dir/sim-pool/slot-1/pid"
echo "$UDID1" >"$cache_dir/sim-pool/slot-1/udid"
echo "dead: job" >"$cache_dir/sim-pool/slot-1/what"
reclaim_out="$(/bin/bash "$sim_pool" run -- /bin/bash -c 'echo "$SIM_UDID"')"
[[ "$reclaim_out" == "$UDID1" ]] || fail "failed to reclaim stale slot: $reclaim_out"
[[ ! -d "$cache_dir/sim-pool/slot-1" ]] || fail "slot-1 leaked after reclaim"

echo "test_sim_pool.sh: all 8 tests passed"
