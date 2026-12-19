#!/bin/zsh
# Create or check a SimSlim simulator (defaults to nano.json: all 16 optional categories off, ~0.7 GB RAM).
#   slim-sim.sh create [name] [device-type] [runtime]   new sim -> slim -> disk-clean -> verify -> measure -> shutdown
#   slim-sim.sh check  <udid>                            boot if needed, verify profile, measure (shuts down if it booted it)
# Override profile with SLIM_SIM_PROFILE=/path/to/profile.json (e.g. profile.json for full features).
set -euo pipefail
DIR=${0:A:h}
PROFILE="${SLIM_SIM_PROFILE:-$DIR/nano.json}"

wait_ready() {
  local u=$1 timeout=${2:-120} elapsed=0
  while (( elapsed < timeout )); do
    if simslim list --booted 2>/dev/null | grep -Fq "$u" && \
       xcrun simctl spawn "$u" launchctl print system >/dev/null 2>&1; then
      return 0
    fi
    sleep 2
    elapsed=$((elapsed + 2))
  done
  echo "slim-sim: simulator $u did not become ready within ${timeout}s" >&2
  return 1
}

latest_ios_runtime() {
  xcrun simctl list runtimes -j | python3 -c '
import json, re, sys
runtimes = [
    x for x in json.load(sys.stdin).get("runtimes", [])
    if x.get("isAvailable") and (
        x.get("platform") == "iOS"
        or x.get("identifier", "").startswith("com.apple.CoreSimulator.SimRuntime.iOS-")
    )
]
if not runtimes:
    sys.stderr.write("slim-sim: no available iOS simulator runtimes found. Install one in Xcode Settings > Components.\n")
    sys.exit(1)
# Prefer standard multi-device iOS runtimes over single-device specialized ones (e.g. iPhone19-4)
standard = [x for x in runtimes if re.fullmatch(r"com\.apple\.CoreSimulator\.SimRuntime\.iOS-\d+-\d+", x["identifier"])]
pool = standard or runtimes
best = sorted(pool, key=lambda x: ([int(p) for p in x["version"].split(".")], len(x.get("supportedDeviceTypes", []))))[-1]
print(best["identifier"])
'
}

check() {
  local u=$1 was_booted=0 rc=0
  if simslim list --booted 2>/dev/null | grep -Fq "$u"; then
    was_booted=1
  else
    simslim boot "$u"
    if ! wait_ready "$u" 120; then
      xcrun simctl shutdown "$u" 2>/dev/null || true
      return 1
    fi
  fi
  {
    simslim verify "$u" --profile "$PROFILE"
    simslim measure "$u"
  } || rc=$?
  if (( ! was_booted )); then
    xcrun simctl shutdown "$u" 2>/dev/null || true
  fi
  return $rc
}

case ${1:-} in
  create)
    name=${2:-"Pool iPhone 17"}; type=${3:-com.apple.CoreSimulator.SimDeviceType.iPhone-17}
    rt=${4:-$(latest_ios_runtime)}
    u=$(xcrun simctl create "$name" "$type" "$rt"); echo "created $name $u ($rt)"
    trap 'xcrun simctl shutdown "$u" 2>/dev/null || true' EXIT
    simslim boot "$u"
    wait_ready "$u" 120
    echo "stock: $(simslim measure "$u")"
    simslim on "$u" --profile "$PROFILE"
    wait_ready "$u" 120
    check "$u"
    trap - EXIT
    xcrun simctl shutdown "$u" 2>/dev/null || true
    simslim disk-clean "$u" --confirm >/dev/null 2>&1 || true ;;
  check) check "${2:?udid}" ;;
  latest-runtime) latest_ios_runtime ;;
  *) sed -n 2,5p "$0"; exit 1 ;;
esac
