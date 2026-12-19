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
unavail = os.environ.get("MOCK_UNAVAIL_UDIDS", "").split()
devs = [{"udid": u, "state": "Shutdown", "isAvailable": True} for u in udids]
devs += [{"udid": u, "state": "Shutdown", "isAvailable": False} for u in unavail]
print(json.dumps({"devices": {"runtime": devs}}))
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
export SIM_POOL_WARM_SECONDS=0
export SIM_POOL_AUTO_HEAL=0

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

# 9. Non-zero command exit code is preserved while slot is still wiped and released
set +e
/bin/bash "$sim_pool" run -- /bin/bash -c 'exit 42' 2>/dev/null
rc=$?
set -e
[[ "$rc" -eq 42 ]] || fail "expected exit code 42, got: $rc"
[[ ! -d "$cache_dir/sim-pool/slot-1" ]] || fail "slot-1 leaked after non-zero command"

# 10. Externally busy pool sim (UDID1) is skipped rather than stolen
echo "$UDID1" >"$mock_state/booted.txt"
/bin/bash -c "sleep 30; : $UDID1" &
ext_pid=$!
sleep 0.05
ext_out="$(/bin/bash "$sim_pool" run -- /bin/bash -c 'echo "$SIM_UDID"')"
kill "$ext_pid" 2>/dev/null || true
wait "$ext_pid" 2>/dev/null || true
: >"$mock_state/booted.txt"
[[ "$ext_out" == "$UDID2" ]] || fail "expected acquire to skip externally busy UDID1 and pick UDID2, got: $ext_out"

# 11. Contended callers respect SIM_POOL_CAP=1 and hand off fast
SIM_POOL_CAP=1 /bin/bash "$sim_pool" run -- /bin/bash -c 'sleep 0.3; echo "first:$SIM_UDID"' >"$tmpdir/c1.out" 2>/dev/null &
c1=$!
sleep 0.1
SIM_POOL_CAP=1 /bin/bash "$sim_pool" run -- /bin/bash -c 'echo "second:$SIM_UDID"' >"$tmpdir/c2.out" 2>/dev/null &
c2=$!
wait "$c1" "$c2"
[[ "$(cat "$tmpdir/c1.out")" == "first:$UDID1" ]] || fail "unexpected c1: $(cat "$tmpdir/c1.out")"
[[ "$(cat "$tmpdir/c2.out")" == "second:$UDID1" ]] || fail "unexpected c2: $(cat "$tmpdir/c2.out")"

# 12. release cleans up a stale (dead-PID) slot and shuts down its sim
echo "$UDID1" >"$mock_state/booted.txt"
mkdir -p "$cache_dir/sim-pool/slot-1"
echo 999999 >"$cache_dir/sim-pool/slot-1/pid"
echo "$UDID1" >"$cache_dir/sim-pool/slot-1/udid"
echo "dead: hold" >"$cache_dir/sim-pool/slot-1/what"
: >"$mock_state/log.txt"
/bin/bash "$sim_pool" release "$UDID1"
[[ ! -d "$cache_dir/sim-pool/slot-1" ]] || fail "release did not remove stale slot-1"
grep -q "shutdown $UDID1" "$mock_state/log.txt" || fail "release did not shut down stale sim"

# 13. hold + release leaves no orphan sleep process behind
/bin/bash "$sim_pool" hold 777 >"$tmpdir/hold2.out" 2>"$tmpdir/hold2.err" &
hold2_pid=$!
for _ in $(seq 1 50); do
  grep -q "^SIM_UDID=" "$tmpdir/hold2.out" && break
  sleep 0.1
done
held2_udid="$(sed -n 's/^SIM_UDID=//p' "$tmpdir/hold2.out")"
/bin/bash "$sim_pool" release "$held2_udid"
if ps -axo command= | grep -F "sleep 46620" | grep -v grep >/dev/null; then
  fail "orphan sleep process leaked after hold release"
fi

# 14. Input validation & lowercase/duplicate pool deduplication
if SIM_POOL_CAP=0 /bin/bash "$sim_pool" status 2>/dev/null; then
  fail "SIM_POOL_CAP=0 should fail"
fi
if /bin/bash "$sim_pool" hold 0 2>/dev/null; then
  fail "hold 0 should fail"
fi
if /bin/bash "$sim_pool" hold abc 2>/dev/null; then
  fail "hold abc should fail"
fi
cat >"$tmpdir/pool-dup.txt" <<EOF
$(printf '%s' "$UDID1" | tr '[:upper:]' '[:lower:]')  lowercase
$UDID1  duplicate
EOF
dup_out="$(SIM_POOL_FILE="$tmpdir/pool-dup.txt" /bin/bash "$sim_pool" doctor)"
[[ "$dup_out" == *"1 pool simulators"* ]] || fail "expected deduplicated 1 pool sim, got: $dup_out"

# 15. sweep shuts down leftovers while sparing externally busy sims
printf '%s\n%s\n' "$UDID1" "$UDID2" >"$mock_state/booted.txt"
/bin/bash -c "sleep 30; : $UDID2" &
busy_pid=$!
sleep 0.05
: >"$mock_state/log.txt"
/bin/bash "$sim_pool" sweep 2>/dev/null
kill "$busy_pid" 2>/dev/null || true
wait "$busy_pid" 2>/dev/null || true
grep -q "shutdown $UDID1" "$mock_state/log.txt" || fail "sweep did not shut down leftover UDID1"
if grep -q "shutdown $UDID2" "$mock_state/log.txt"; then
  fail "sweep shut down externally busy UDID2"
fi
: >"$mock_state/booted.txt"

# 16. doctor flags simulators with isAvailable: false
if MOCK_AVAIL_UDIDS="$UDID1" MOCK_UNAVAIL_UDIDS="$UDID2" /bin/bash "$sim_pool" doctor 2>"$tmpdir/err"; then
  fail "doctor should fail when pool sim has isAvailable=false"
fi
grep -q "$UDID2" "$tmpdir/err" || fail "doctor error missing unavailable UDID2"

# 17. Warm-pool mode keeps sim booted across runs, skips simslim boot on hit, and sweep --all shuts it down
: >"$mock_state/log.txt"
: >"$mock_state/booted.txt"
SIM_POOL_WARM_SECONDS=300 /bin/bash "$sim_pool" run -- /bin/bash -c 'echo "$SIM_UDID"' >/dev/null 2>"$tmpdir/w1.err"
grep -q "simslim boot $UDID1" "$mock_state/log.txt" || fail "first warm run should boot UDID1"
grep -q "uninstall $UDID1 com.example.user" "$mock_state/log.txt" || fail "warm wipe should still uninstall apps"
if grep -q "shutdown $UDID1" "$mock_state/log.txt"; then
  fail "warm run should not shut down UDID1 immediately"
fi
warm_status="$(SIM_POOL_WARM_SECONDS=300 /bin/bash "$sim_pool" status)"
[[ "$warm_status" == *"warm: $UDID1"* ]] || fail "expected status to report warm UDID1, got: $warm_status"
: >"$mock_state/log.txt"
SIM_POOL_WARM_SECONDS=300 /bin/bash "$sim_pool" run -- /bin/bash -c 'echo "$SIM_UDID"' >/dev/null 2>"$tmpdir/w2.err"
if grep -q "simslim boot" "$mock_state/log.txt"; then
  fail "second warm run should skip simslim boot"
fi
grep -q "(warm)" "$tmpdir/w2.err" || fail "expected (warm) log on warm hit"
SIM_POOL_WARM_SECONDS=300 /bin/bash "$sim_pool" sweep 2>/dev/null
grep -Fxq "$UDID1" "$mock_state/booted.txt" || fail "default sweep should spare fresh warm sim"
SIM_POOL_WARM_SECONDS=300 /bin/bash "$sim_pool" sweep --all 2>/dev/null
grep -q "shutdown $UDID1" "$mock_state/log.txt" || fail "sweep --all should shut down warm sim"

# 18. Warm-first selection picks already-booted UDID2 over cold UDID1
: >"$mock_state/log.txt"
echo "$UDID2" >"$mock_state/booted.txt"
now_ts="$(date +%s)"
printf '%s %s\n' "$now_ts" "$((now_ts + 300))" >"$cache_dir/sim-pool/warm-$UDID2"
pick_out="$(SIM_POOL_WARM_SECONDS=300 /bin/bash "$sim_pool" run -- /bin/bash -c 'echo "$SIM_UDID"' 2>/dev/null)"
[[ "$pick_out" == "$UDID2" ]] || fail "expected warm-first to pick UDID2, got: $pick_out"
if grep -q "simslim boot" "$mock_state/log.txt"; then
  fail "warm-first pick should not boot"
fi
SIM_POOL_WARM_SECONDS=300 /bin/bash "$sim_pool" sweep --all 2>/dev/null

# 19. release --shutdown forces immediate shutdown even in warm mode
: >"$mock_state/log.txt"
SIM_POOL_WARM_SECONDS=300 /bin/bash "$sim_pool" hold 5 >"$tmpdir/hold3.out" 2>"$tmpdir/hold3.err" &
for _ in $(seq 1 50); do
  grep -q "^SIM_UDID=" "$tmpdir/hold3.out" && break
  sleep 0.1
done
held3_udid="$(sed -n 's/^SIM_UDID=//p' "$tmpdir/hold3.out")"
SIM_POOL_WARM_SECONDS=300 /bin/bash "$sim_pool" release "$held3_udid" --shutdown
grep -q "shutdown $held3_udid" "$mock_state/log.txt" || fail "release --shutdown did not shut down $held3_udid"

# 20. Idle reaper shuts down expired warm sim automatically and exits
: >"$mock_state/log.txt"
: >"$mock_state/booted.txt"
SIM_POOL_WARM_SECONDS=1 /bin/bash "$sim_pool" run -- true 2>/dev/null
for _ in $(seq 1 40); do
  grep -q "shutdown $UDID1" "$mock_state/log.txt" && break
  sleep 0.1
done
grep -q "shutdown $UDID1" "$mock_state/log.txt" || fail "idle reaper did not shut down expired warm sim"

echo "test_sim_pool.sh: all 20 tests passed"
